#!/usr/bin/env python3
"""
Transparent zero-dependency SkillHub PaySkill client for Chinese Official Writing Pro (v1.0.9).
Uses Python 3 standard library only.
Supports:
  1. Primary channel: SkillHub Alipay A2M HTTP 402 Monthly Pass & Per-Document Checkout
     with bounded per-document follow-up revision/re-render/re-format windows (SPEC-003).
  2. Free first trial per device (trial).
  3. Multi-device activation code binding, code display/reissue & self-service unbind.
  4. Multi-order ledger, origin-pinned SHA-256 atomic downloads & zero-credit offline recovery.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import mimetypes
import os
import platform
import re
import secrets
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path
from typing import Any

CLIENT_VERSION = "1.0.9"
USER_AGENT = f"owp-payskill-client/{CLIENT_VERSION}"
DEFAULT_BASE_URL = os.environ.get(
    "OWP_CLOUD_BASE_URL", "https://format.publishguard.com/payskill"
).rstrip("/")

_WIN_RESERVED_NAMES = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}
_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9_.-]{4,128}$")


class ClientError(RuntimeError):
    def __init__(self, code: str, detail: str, status: int = 400) -> None:
        super().__init__(detail)
        self.code = code
        self.detail = detail
        self.status = status


def _config_dir() -> Path:
    custom = os.environ.get("OWP_CLOUD_CONFIG_DIR", "").strip()
    if custom:
        return Path(custom).expanduser()
    xdg = os.environ.get("XDG_CONFIG_HOME", "").strip()
    if xdg:
        return Path(xdg).expanduser() / "official-writing-pro-cloud"
    return Path.home() / ".config" / "official-writing-pro-cloud"


def _session_path() -> Path:
    return _config_dir() / "session.json"


def _legacy_pending_order_path() -> Path:
    return _config_dir() / "pending_a2m_order.json"


def _legacy_payment_needed_path() -> Path:
    return _config_dir() / "pending_payment_needed.txt"


def _orders_dir() -> Path:
    return _config_dir() / "orders"


def _followups_dir() -> Path:
    return _config_dir() / "followups"


def _last_delivery_path() -> Path:
    return _config_dir() / "last_delivery.json"


def _atomic_write_private(path: Path, raw_bytes: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(path.parent, 0o700)
    except OSError:
        pass
    tmp_path = path.parent / f".{path.name}.tmp.{secrets.token_hex(6)}"
    try:
        flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC
        fd = os.open(str(tmp_path), flags, 0o600)
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(raw_bytes)
                f.flush()
        except Exception:
            try:
                os.close(fd)
            except OSError:
                pass
            raise
        try:
            os.chmod(tmp_path, 0o600)
        except OSError:
            pass
        os.replace(tmp_path, path)
    finally:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass


def _save_text_private(path: Path, text: str) -> None:
    _atomic_write_private(path, text.encode("utf-8"))


def _save_json_private(path: Path, data: dict[str, Any]) -> None:
    _atomic_write_private(path, json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8"))


def sanitize_local_filename(name: str, *, fallback: str = "document") -> str:
    raw = str(name or "").strip()
    # Replace Windows/POSIX illegal filename chars while keeping clean extension
    base = Path(raw.replace("\\", "/")).name
    stem = Path(base).stem
    suffix = Path(base).suffix
    clean_stem = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "_", stem).strip(" .")
    clean_ext_body = re.sub(r'[^A-Za-z0-9]+', "", suffix.lstrip("."))[:16]
    clean_suffix = f".{clean_ext_body}" if clean_ext_body else ""
    if not clean_stem:
        clean_stem = fallback
    if clean_stem.upper() in _WIN_RESERVED_NAMES:
        clean_stem = f"_{clean_stem}"
    if len(clean_stem) > 120:
        clean_stem = clean_stem[:120].rstrip(" .") or fallback
    return f"{clean_stem}{clean_suffix}" if clean_suffix else clean_stem


def mask_activation_code(code: str) -> str:
    raw = (code or "").strip()
    parts = raw.split("-")
    if len(parts) >= 4:
        return f"{parts[0]}-{parts[1]}-****-{parts[-1]}"
    if len(raw) >= 8:
        return f"{raw[:4]}****{raw[-4:]}"
    return "****"


def _classify_proxy_or_net_hint(text: str) -> str:
    combined = text or ""
    if "PROXY_TARGET_BLOCKED" in combined or "198.18." in combined:
        return (
            "检测到本机代理 Fake-IP 将域名解析为保留网段（如 198.18.x.x），触发了安全校验。"
            "请临时关闭代理 TUN/Fake-IP，或将 format.publishguard.com 加入代理 Fake-IP 放行列表后重试。"
        )
    if any(k in combined for k in ("ProxyError", "Tunnel connection failed", "127.0.0.1:789", "Connection refused")):
        return "检测到本机网络代理连接异常，请检查代理节点状态或将 format.publishguard.com 设为直连后重试。"
    return ""


# =========================================================================
# Multi-order ledger (`orders/<task_id>.json` + `orders/latest.json`)
# =========================================================================

def _order_file(task_id: str) -> Path:
    safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", task_id.strip())
    return _orders_dir() / f"{safe}.json"


def _payment_needed_file_for(task_id: str) -> Path:
    safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", task_id.strip())
    return _orders_dir() / f"{safe}.payment_needed.txt"


def _orders_latest_path() -> Path:
    return _orders_dir() / "latest.json"


def _save_order(order: dict[str, Any], *, make_latest: bool = True) -> Path:
    task_id = str(order["task_id"])
    order["updated_at"] = time.time()
    path = _order_file(task_id)
    _save_json_private(path, order)
    if make_latest:
        _save_json_private(_orders_latest_path(), {"latest_task_id": task_id, "updated_at": time.time()})
    return path


def _load_order(task_id: str = "") -> dict[str, Any] | None:
    tid = (task_id or "").strip()
    if tid:
        p = _order_file(tid)
        if p.is_file():
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                return data if isinstance(data, dict) else None
            except (OSError, json.JSONDecodeError):
                return None
    latest_p = _orders_latest_path()
    if latest_p.is_file():
        try:
            meta = json.loads(latest_p.read_text(encoding="utf-8"))
            ltid = str(meta.get("latest_task_id") or "").strip()
            if ltid:
                p = _order_file(ltid)
                if p.is_file():
                    data = json.loads(p.read_text(encoding="utf-8"))
                    if isinstance(data, dict):
                        return data
        except (OSError, json.JSONDecodeError):
            pass
    # Smooth migration fallback from v1.0.5 single-file pending order
    legacy = _legacy_pending_order_path()
    if legacy.is_file():
        try:
            data = json.loads(legacy.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("task_id"):
                return data
        except (OSError, json.JSONDecodeError):
            pass
    return None


def _find_reusable_pending_order(*, action: str, request_hash: str, ttl_s: int = 1500) -> dict[str, Any] | None:
    odir = _orders_dir()
    if not odir.is_dir():
        return None
    now = time.time()
    best: dict[str, Any] | None = None
    best_ts = 0.0
    for p in odir.glob("*.json"):
        if p.name == "latest.json":
            continue
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(data, dict):
            continue
        if data.get("action") != action or data.get("request_hash") != request_hash:
            continue
        if data.get("state") not in {"CREATED", "PENDING_PAYMENT"}:
            continue
        created_at = float(data.get("created_at") or 0.0)
        if now - created_at > ttl_s:
            continue
        if created_at >= best_ts:
            best = data
            best_ts = created_at
    return best


def _mark_order_state(task_id: str, state: str, *, extra: dict[str, Any] | None = None) -> None:
    if not task_id:
        return
    order = _load_order(task_id)
    if order and str(order.get("task_id") or "") == task_id:
        order["state"] = state
        if extra:
            order.update(extra)
        _save_order(order, make_latest=False)
        if state in {"DELIVERED", "EXPIRED"}:
            pn = _payment_needed_file_for(task_id)
            if pn.is_file():
                try:
                    pn.unlink()
                except OSError:
                    pass
    # Clean legacy single-file state only if it matches this task_id
    legacy = _legacy_pending_order_path()
    if legacy.is_file():
        try:
            ldata = json.loads(legacy.read_text(encoding="utf-8"))
            if isinstance(ldata, dict) and str(ldata.get("task_id") or "") == task_id and state == "DELIVERED":
                legacy.unlink()
                if _legacy_payment_needed_path().is_file():
                    _legacy_payment_needed_path().unlink()
        except (OSError, json.JSONDecodeError):
            pass


# =========================================================================
# Isolated Follow-Up Ticket Store (`followups/<parent_task_id>.json`)
# Strictly isolated from `session.json` (never touches monthly_60 pass!)
# =========================================================================

def _followup_file(parent_task_id: str) -> Path:
    safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", parent_task_id.strip())
    return _followups_dir() / f"{safe}.json"


def _followup_latest_path() -> Path:
    return _followups_dir() / "latest.json"


def _cleanup_old_followups(*, max_age_s: int = 48 * 3600) -> None:
    fdir = _followups_dir()
    if not fdir.is_dir():
        return
    now = time.time()
    for p in fdir.glob("*.json"):
        if p.name == "latest.json":
            continue
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            exp = float(data.get("expires_at") or 0.0)
            if exp and now > exp + max_age_s:
                p.unlink()
        except (OSError, json.JSONDecodeError, ValueError):
            continue


def _save_followup_ticket(ticket: dict[str, Any], *, base_url: str) -> Path:
    _cleanup_old_followups()
    parent_tid = str(ticket.get("parent_task_id") or ticket.get("followup_id") or "latest")
    rec = dict(ticket)
    rec["base_url"] = base_url
    rec["saved_at"] = time.time()
    path = _followup_file(parent_tid)
    _save_json_private(path, rec)
    _save_json_private(_followup_latest_path(), {"latest_parent_task_id": parent_tid, "updated_at": time.time()})
    return path


def _load_followup_ticket(task_id: str = "") -> dict[str, Any] | None:
    tid = (task_id or "").strip()
    if tid:
        p = _followup_file(tid)
        if p.is_file():
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                return data if isinstance(data, dict) else None
            except (OSError, json.JSONDecodeError):
                return None
    latest_p = _followup_latest_path()
    if latest_p.is_file():
        try:
            meta = json.loads(latest_p.read_text(encoding="utf-8"))
            ltid = str(meta.get("latest_parent_task_id") or "").strip()
            if ltid:
                p = _followup_file(ltid)
                if p.is_file():
                    data = json.loads(p.read_text(encoding="utf-8"))
                    if isinstance(data, dict):
                        return data
        except (OSError, json.JSONDecodeError):
            pass
    return None


def _update_followup_ticket_fields(parent_task_id: str, updated_ticket: dict[str, Any], *, base_url: str) -> None:
    existing = _load_followup_ticket(parent_task_id)
    if not existing:
        return
    token = existing.get("followup_token")
    merged = dict(existing)
    merged.update(updated_ticket)
    if token and not merged.get("followup_token"):
        merged["followup_token"] = token
    _save_followup_ticket(merged, base_url=base_url)


def _find_alipay_bot() -> str | None:
    found = shutil.which("alipay-bot")
    if found:
        return found
    for cand in (
        Path.home() / ".local" / "bin" / "alipay-bot",
        Path.home() / ".local" / "bin" / "alipay-bot.exe",
    ):
        if cand.is_file():
            return str(cand)
    return None


def _is_owp_delivery_obj(obj: Any) -> bool:
    if not isinstance(obj, dict):
        return False
    if isinstance(obj.get("content"), dict) and (obj.get("task_id") or obj.get("trade_no") or obj.get("download_token")):
        return True
    if obj.get("access_token") and obj.get("license_id"):
        return True
    return False


def _unwrap_delivery_obj(obj: Any, depth: int = 0) -> dict[str, Any] | None:
    if depth > 4:
        return None
    if isinstance(obj, str):
        s = obj.strip()
        if s.startswith("{"):
            try:
                return _unwrap_delivery_obj(json.loads(s), depth + 1)
            except json.JSONDecodeError:
                return None
        return None
    if not isinstance(obj, dict):
        return None
    if _is_owp_delivery_obj(obj):
        return obj
    for key in ("body", "responseBody", "resourceBody", "resource_body", "resource", "data", "result", "payload"):
        if key in obj:
            found = _unwrap_delivery_obj(obj[key], depth + 1)
            if found is not None:
                return found
    return None


def _extract_delivery_payload(text: str) -> dict[str, Any] | None:
    raw = (text or "").strip()
    if not raw:
        return None
    try:
        top = json.loads(raw)
        found = _unwrap_delivery_obj(top)
        if found is not None:
            return found
    except json.JSONDecodeError:
        pass
    decoder = json.JSONDecoder()
    idx = 0
    while True:
        pos = raw.find("{", idx)
        if pos < 0:
            break
        try:
            obj, end = decoder.raw_decode(raw, pos)
            found = _unwrap_delivery_obj(obj)
            if found is not None:
                return found
            idx = max(pos + 1, end)
        except json.JSONDecodeError:
            idx = pos + 1
    return None


def _extract_alipay_query_handles(text: str) -> tuple[str, str]:
    raw = text or ""
    out_shake_no = ""
    trade_no = ""
    try:
        parsed = json.loads(raw.strip())
        if isinstance(parsed, dict):
            for k in ("outShakeNo", "out_shake_no"):
                v = str(parsed.get(k) or "").strip()
                if re.fullmatch(r"\d{10}8282\d{18}", v):
                    out_shake_no = v
                    break
            for k in ("tradeNo", "trade_no"):
                v = str(parsed.get(k) or "").strip()
                if re.fullmatch(r"[A-Za-z0-9_.-]{8,128}", v):
                    trade_no = v
                    break
    except json.JSONDecodeError:
        pass
    if not out_shake_no:
        m = re.search(r"(?:订单号|查询单号)\**\s*[：:]\s*`?(\d{10}8282\d{18})`?", raw)
        if m:
            out_shake_no = m.group(1)
    if not trade_no:
        m = re.search(r"交易号\**\s*[：:]\s*`?([A-Za-z0-9_.-]{8,128})`?", raw)
        if m:
            trade_no = m.group(1)
    return out_shake_no, trade_no


def _load_session() -> dict[str, Any]:
    path = _session_path()
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ClientError(
            "SESSION_CORRUPTED",
            f"本地通行证配置文件损坏无法解析（{path}）：{exc}。为保护你的已购权益，程序已拒绝静默覆盖，请检查或备份修复该文件后再试。",
            status=500,
        ) from exc
    if not isinstance(data, dict):
        raise ClientError(
            "SESSION_CORRUPTED",
            f"本地通行证配置格式异常（{path} 不是 JSON 对象），已中止写入以避免覆盖身份。",
            status=500,
        )
    return data


def _stable_machine_fingerprint() -> str:
    """Derive a stable per-machine device identifier without random salt or subprocesses."""
    parts = [
        platform.system(),
        platform.machine(),
        platform.node(),
        str(uuid.getnode()),
        str(Path.home()),
    ]
    for mid_path in ("/etc/machine-id", "/var/lib/dbus/machine-id"):
        try:
            p = Path(mid_path)
            if p.is_file():
                val = p.read_text(encoding="utf-8", errors="ignore").strip()
                if val:
                    parts.append(val)
                    break
        except OSError:
            pass
    seed = "|".join(parts)
    return "dev_" + hashlib.sha256(f"owp-device-v2|{seed}".encode("utf-8")).hexdigest()[:32]


def _ensure_device_id(session: dict[str, Any]) -> tuple[str, str]:
    device_id = str(session.get("device_id") or "").strip()
    if len(device_id) < 16:
        device_id = _stable_machine_fingerprint()
        session["device_id"] = device_id
        _save_json_private(_session_path(), session)
    label = f"{platform.system()}-{platform.node()}"[:64]
    return device_id, label


def _http_json(
    method: str,
    url: str,
    *,
    payload: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    timeout: float = 210.0,
) -> tuple[int, dict[str, Any], dict[str, str]]:
    req_headers = {"Accept": "application/json", "User-Agent": USER_AGENT}
    if headers:
        req_headers.update(headers)
    data: bytes | None = None
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req_headers["Content-Type"] = "application/json; charset=utf-8"

    req = urllib.request.Request(url, data=data, headers=req_headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            resp_headers = {k.lower(): v for k, v in resp.headers.items()}
            if not raw:
                return resp.status, {}, resp_headers
            try:
                return resp.status, json.loads(raw), resp_headers
            except json.JSONDecodeError:
                return 502, {
                    "ok": False,
                    "code": "INVALID_JSON_RESPONSE",
                    "detail": "云端返回了非 JSON 响应（可能是网络代理拦截或服务维护页），请稍后重试。",
                    "snippet": raw[:300],
                }, resp_headers
    except urllib.error.HTTPError as err:
        raw = err.read().decode("utf-8", errors="replace")
        resp_headers = {k.lower(): v for k, v in err.headers.items()}
        try:
            body = json.loads(raw) if raw else {"ok": False, "detail": f"HTTP {err.code}"}
        except json.JSONDecodeError:
            body = {"ok": False, "code": f"HTTP_{err.code}", "detail": raw[:400] or f"HTTP {err.code}"}
        return err.code, body, resp_headers
    except (TimeoutError, socket.timeout):
        return 504, {"ok": False, "code": "REQUEST_TIMEOUT", "detail": "请求云端超时，请检查网络连接后重试。"}, {}
    except urllib.error.URLError as err:
        reason = str(err.reason)
        out: dict[str, Any] = {"ok": False, "code": "NETWORK_ERROR", "detail": f"网络连接失败：{reason}"}
        hint = _classify_proxy_or_net_hint(reason)
        if hint:
            out["hint"] = hint
        return 0, out, {}


def _http_multipart(
    url: str,
    *,
    fields: dict[str, str],
    file_field: str,
    file_path: Path,
    headers: dict[str, str] | None = None,
    timeout: float = 240.0,
) -> tuple[int, dict[str, Any], dict[str, str]]:
    boundary = "----OWPPaySkillBoundary" + secrets.token_hex(12)
    chunks: list[bytes] = []
    for key, val in fields.items():
        chunks.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n{val}\r\n'.encode("utf-8")
        )
    safe_up_name = sanitize_local_filename(file_path.name, fallback="upload.docx")
    mime = mimetypes.guess_type(safe_up_name)[0] or "application/octet-stream"
    chunks.append(
        f'--{boundary}\r\nContent-Disposition: form-data; name="{file_field}"; filename="{safe_up_name}"\r\n'
        f"Content-Type: {mime}\r\n\r\n".encode("utf-8")
    )
    chunks.append(file_path.read_bytes())
    chunks.append(f"\r\n--{boundary}--\r\n".encode("utf-8"))
    body_bytes = b"".join(chunks)

    req_headers = {
        "Accept": "application/json",
        "Content-Type": f"multipart/form-data; boundary={boundary}",
        "User-Agent": USER_AGENT,
    }
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, data=body_bytes, headers=req_headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            resp_headers = {k.lower(): v for k, v in resp.headers.items()}
            if not raw:
                return resp.status, {}, resp_headers
            try:
                return resp.status, json.loads(raw), resp_headers
            except json.JSONDecodeError:
                return 502, {
                    "ok": False,
                    "code": "INVALID_JSON_RESPONSE",
                    "detail": "云端返回了非 JSON 响应（可能是网络代理拦截或服务维护页），请稍后重试。",
                    "snippet": raw[:300],
                }, resp_headers
    except urllib.error.HTTPError as err:
        raw = err.read().decode("utf-8", errors="replace")
        try:
            body = json.loads(raw) if raw else {"ok": False, "detail": f"HTTP {err.code}"}
        except json.JSONDecodeError:
            body = {"ok": False, "code": f"HTTP_{err.code}", "detail": raw[:400] or f"HTTP {err.code}"}
        return err.code, body, {k.lower(): v for k, v in err.headers.items()}
    except (TimeoutError, socket.timeout):
        return 504, {"ok": False, "code": "REQUEST_TIMEOUT", "detail": "上传或等待重排超时，请检查网络连接后重试。"}, {}
    except urllib.error.URLError as err:
        reason = str(err.reason)
        out: dict[str, Any] = {"ok": False, "code": "NETWORK_ERROR", "detail": f"网络连接失败：{reason}"}
        hint = _classify_proxy_or_net_hint(reason)
        if hint:
            out["hint"] = hint
        return 0, out, {}


def _decode_b64url_json(encoded: str) -> dict[str, Any]:
    padded = encoded.strip() + "=" * ((-len(encoded.strip())) % 4)
    return json.loads(base64.urlsafe_b64decode(padded).decode("utf-8"))


def _trusted_artifact_url(*, base_url: str, artifact_id: str, is_a2m: bool) -> str:
    """Origin-pinning: ALWAYS build download URL from trusted `base_url`; NEVER send credentials to external URLs."""
    art_id = (artifact_id or "").strip()
    if not _SAFE_ID_RE.fullmatch(art_id):
        raise ValueError(f"非法产物标识：{art_id!r}")
    prefix = "/v1/a2m/artifacts" if is_a2m else "/v1/artifacts"
    return f"{base_url.rstrip('/')}{prefix}/{art_id}"


def _persist_last_delivery(
    *,
    base_url: str,
    is_a2m: bool,
    artifacts: list[dict[str, Any]],
    out_dir: Path,
    download_token: str = "",
    followup_parent_task_id: str = "",
    summary_text: str = "",
) -> Path:
    manifest = {
        "saved_at": time.time(),
        "base_url": base_url,
        "is_a2m": bool(is_a2m),
        "out_dir": str(out_dir.resolve()),
        "download_token": download_token,
        "followup_parent_task_id": followup_parent_task_id,
        "artifacts": artifacts,
        "summary_excerpt": summary_text[:500] if summary_text else "",
    }
    p = _last_delivery_path()
    _save_json_private(p, manifest)
    return p


def _download_artifacts(
    *,
    base_url: str,
    artifacts: list[dict[str, Any]],
    out_dir: Path,
    auth_headers: dict[str, str],
    is_a2m: bool = False,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """
    Origin-pinned atomic download with `.part` staging + byte-size & SHA-256 verification.
    Never raises on individual download failure so caller ALWAYS preserves already-delivered draft text.
    """
    if not artifacts:
        return [], []
    out_dir.mkdir(parents=True, exist_ok=True)
    saved: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    for item in artifacts:
        art_id = str(item.get("artifact_id") or "").strip()
        raw_filename = str(item.get("filename") or f"{art_id}.bin")
        filename = sanitize_local_filename(raw_filename, fallback=art_id or "document")
        expected_sha = str(item.get("sha256") or "").strip().lower()
        expected_size = item.get("size_bytes")
        try:
            url = _trusted_artifact_url(base_url=base_url, artifact_id=art_id, is_a2m=is_a2m)
            req = urllib.request.Request(url, headers={**auth_headers, "User-Agent": USER_AGENT})
            target = out_dir / filename
            if target.exists():
                target = out_dir / sanitize_local_filename(f"{target.stem}_{art_id[-6:]}{target.suffix}")
            part_path = out_dir / f".{target.name}.part.{secrets.token_hex(4)}"
            try:
                with urllib.request.urlopen(req, timeout=90.0) as resp:
                    data = resp.read()
                actual_sha = hashlib.sha256(data).hexdigest().lower()
                if expected_size is not None and int(expected_size) > 0 and len(data) != int(expected_size):
                    raise ValueError(f"文件长度校验失败（预期 {expected_size}B，实收 {len(data)}B）")
                if expected_sha and actual_sha != expected_sha:
                    raise ValueError("文件 SHA-256 完整性校验失败，已拒绝落盘。")
                part_path.write_bytes(data)
                os.replace(part_path, target)
            finally:
                if part_path.exists():
                    try:
                        part_path.unlink()
                    except OSError:
                        pass
            saved.append(
                {
                    "artifact_id": art_id,
                    "filename": target.name,
                    "local_path": str(target.resolve()),
                    "size_bytes": len(data),
                    "sha256": actual_sha,
                    "verified": True,
                }
            )
        except Exception as exc:
            err_msg = str(exc)
            entry: dict[str, Any] = {
                "artifact_id": art_id,
                "filename": filename,
                "error": err_msg,
            }
            hint = _classify_proxy_or_net_hint(err_msg)
            if hint:
                entry["hint"] = hint
            errors.append(entry)
    return saved, errors


def _attach_downloads(
    *,
    container: dict[str, Any],
    base_url: str,
    artifacts: list[dict[str, Any]],
    out_dir: Path,
    auth_headers: dict[str, str],
    is_a2m: bool = False,
    download_token: str = "",
    followup_parent_task_id: str = "",
) -> None:
    if not artifacts:
        return
    manifest_path = _persist_last_delivery(
        base_url=base_url,
        is_a2m=is_a2m,
        artifacts=artifacts,
        out_dir=out_dir,
        download_token=download_token,
        followup_parent_task_id=followup_parent_task_id,
        summary_text=str(container.get("draft") or container.get("review_report") or ""),
    )
    saved, errors = _download_artifacts(
        base_url=base_url,
        artifacts=artifacts,
        out_dir=out_dir,
        auth_headers=auth_headers,
        is_a2m=is_a2m,
    )
    container["downloaded_files"] = saved
    container["delivery_manifest"] = str(manifest_path)
    if errors:
        container["download_errors"] = errors
        container["download_recovery_hint"] = (
            f"部分成品文件下载中断（正文已完整保存，无需重新生成或扣次），"
            f"请执行补领命令：python3 -X utf8 \"{Path(__file__).resolve()}\" download "
            f"--delivery-file \"{manifest_path}\" --out-dir \"{out_dir.resolve()}\""
        )


def _auth_headers(session: dict[str, Any], device_id: str) -> dict[str, str]:
    token = str(session.get("access_token") or "").strip()
    if not token:
        return {}
    return {"Authorization": f"Bearer {token}", "X-Device-Id": device_id}


def _emit(code: int, payload: dict[str, Any]) -> int:
    if isinstance(payload, dict) and not payload.get("compliance_notice"):
        rr = payload.get("render_receipt")
        res = payload.get("result")
        notice = ""
        if isinstance(rr, dict) and rr.get("compliance_notice"):
            notice = str(rr["compliance_notice"]).strip()
        elif isinstance(res, dict):
            notice = str(
                res.get("compliance_notice")
                or (res.get("render_receipt") or {}).get("compliance_notice")
                or ""
            ).strip()
        if notice:
            payload = {**payload, "compliance_notice": notice}
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if 200 <= code < 300 else (2 if code == 402 else 1)


def _add_docx_option_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--template", default="auto")
    p.add_argument("--title", default="")
    p.add_argument("--org", default="")
    p.add_argument("--doc-no", default="")
    p.add_argument("--signer", default="")
    p.add_argument("--addressee", default="")
    p.add_argument("--signature", default="")
    p.add_argument("--date", default="")
    p.add_argument("--cc", default="")
    p.add_argument("--print-org", default="")
    p.add_argument("--print-date", default="")
    p.add_argument("--contact", default="")


def _docx_options_from_args(args: argparse.Namespace) -> dict[str, str]:
    return {
        "template": getattr(args, "template", "auto"),
        "title": getattr(args, "title", ""),
        "org": getattr(args, "org", ""),
        "doc_no": getattr(args, "doc_no", ""),
        "signer": getattr(args, "signer", ""),
        "addressee": getattr(args, "addressee", ""),
        "signature": getattr(args, "signature", ""),
        "date": getattr(args, "date", ""),
        "cc": getattr(args, "cc", ""),
        "print_org": getattr(args, "print_org", ""),
        "print_date": getattr(args, "print_date", ""),
        "contact": getattr(args, "contact", ""),
    }


def _run_subprocess_utf8(cmd: list[str], *, timeout: int = 240) -> tuple[int, str, str, bool]:
    """Run subprocess with explicit UTF-8 decoding (fixes Windows GBK crash) and TimeoutExpired guard."""
    try:
        proc = subprocess.run(
            cmd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
        return proc.returncode, (proc.stdout or "").strip(), (proc.stderr or "").strip(), False
    except subprocess.TimeoutExpired as exc:
        out_s = (exc.stdout.decode("utf-8", errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")).strip()
        err_s = (exc.stderr.decode("utf-8", errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")).strip()
        return -1, out_s, err_s, True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=f"中文公文写作 Pro 辅助技能脚本（v{CLIENT_VERSION}）")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL, help="服务端接口基地址")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("catalog", help="零扣次查看云端实时版本、价目、最新模板与公告")
    sub.add_parser("info", help="catalog 别名：零扣次拉取云端实时能力清单与公告")
    sub.add_parser("status", help="零扣次查看当前设备通行证余额、有效期与已绑设备")
    sub.add_parser("trial", help="领取新设备 1 次免费体验")
    sub.add_parser("show-code", help="零扣次查看本机已保存的多设备激活码（OWP-...）")
    sub.add_parser("reissue-code", help="已鉴权主设备重新签发多设备绑定激活码（零扣次）")

    p_probe = sub.add_parser("buy-probe", help="创建 SkillHub A2M 402 通用次卡订单（pack_80: 9.90元90天80次 / pack_10: 1.99元7天10次 / pack_4: 0.99元3天4次）并获取账单")
    p_probe.add_argument("--plan", default="pack_80", choices=["pack_80", "pack_10", "pack_4", "week_10", "week_4"], help="次卡档位：pack_80（9.90元90天80次，默认）/ pack_10（1.99元7天10次）/ pack_4（0.99元3天4次）")
    p_probe.add_argument("--accept-terms", action="store_true", help="确认用户已明确知晓价格并同意购买")
    p_probe.add_argument("--idempotency-key", default="", help="可选幂等键")
    p_probe.add_argument("--new-pass", action="store_true", help="强制签发独立新通行证，不续入当前本机通行证")
    p_probe.add_argument("--force-new", action="store_true", help="强制创建新账单，不复用未过期同类待付单")

    p_odraft = sub.add_parser("pay-once-draft", help="兼容按次付费（1.99元单篇写审）：首稿+24h内3次精修审校+5次重排导出")
    p_odraft.add_argument("--accept-terms", action="store_true")
    p_odraft.add_argument("--idempotency-key", default="")
    p_odraft.add_argument("--force-new", action="store_true")
    p_odraft.add_argument("--instruction", required=True)
    p_odraft.add_argument("--materials", default="")
    p_odraft.add_argument("--materials-file", default="")
    p_odraft.add_argument("--genre", default="")
    p_odraft.add_argument("--public", action="store_true")
    p_odraft.add_argument("--export-docx", action="store_true")
    p_odraft.add_argument("--no-pdf", action="store_true")
    _add_docx_option_args(p_odraft)

    p_orev = sub.add_parser("pay-once-review", help="兼容按次付费（1.99元单篇写审）：首审+24h内3次同稿改稿复审+5次套版导出")
    p_orev.add_argument("--accept-terms", action="store_true")
    p_orev.add_argument("--idempotency-key", default="")
    p_orev.add_argument("--force-new", action="store_true")
    p_orev.add_argument("--file", default="")
    p_orev.add_argument("--content", default="")
    p_orev.add_argument("--instruction", default="")
    p_orev.add_argument("--genre", default="")
    p_orev.add_argument("--mode", default="red_pen")
    p_orev.add_argument("--public", action="store_true")

    p_ofmt = sub.add_parser("pay-once-format", help="兼容按次付费（0.99元单篇重排）：首排+2h内2次同文件调参重排")
    p_ofmt.add_argument("--accept-terms", action="store_true")
    p_ofmt.add_argument("--idempotency-key", default="")
    p_ofmt.add_argument("--force-new", action="store_true")
    p_ofmt.add_argument("--file", required=True)
    p_ofmt.add_argument("--mode", default="format")
    p_ofmt.add_argument("--genre", default="请示")
    p_ofmt.add_argument("--format-id", default="national")
    p_ofmt.add_argument("--number", default="")
    p_ofmt.add_argument("--imprint", action="store_true")
    p_ofmt.add_argument("--no-pdf", action="store_true")
    p_ofmt.add_argument("--no-annotations", action="store_true")

    p_oren = sub.add_parser("pay-once-render-docx", help="兼容按次付费（0.99元单篇套版）：首导+2h内5次换模板改参数重导")
    p_oren.add_argument("--accept-terms", action="store_true")
    p_oren.add_argument("--idempotency-key", default="")
    p_oren.add_argument("--force-new", action="store_true")
    p_oren.add_argument("--file", required=True)
    p_oren.add_argument("--genre", default="请示")
    p_oren.add_argument("--no-pdf", action="store_true")
    _add_docx_option_args(p_oren)

    p_pay = sub.add_parser("buy-pay", help="调用宿主官方 alipay-bot 402-buyer-pay 发起付款")
    p_pay.add_argument("--accept-terms", action="store_true", help="确认用户已同意本次付款")
    p_pay.add_argument("--task-id", default="", help="指定待付订单 task_id（缺省取最近一笔）")
    p_pay.add_argument("--session-id", default="", help="宿主当前会话 ID（缺省时读取 AIPAY_SESSION_ID）")
    p_pay.add_argument("--intent-summary", default="原始请求：开通中文公文写作Pro扩展技能")
    p_pay.add_argument("--out-dir", default=".", help="若当场扣款成功，成品本地保存目录")

    p_query = sub.add_parser("buy-query", help="调用官方 alipay-bot 402-query-payment-status 查询支付状态并自动激活或下载成品")
    p_query.add_argument("--task-id", default="", help="指定订单 task_id（缺省取最近一笔）")
    p_query.add_argument("--out-shake-no", default="", help="显式订单号/查询单号（优先于本地缓存）")
    p_query.add_argument("--trade-no", default="", help="显式交易号（优先于本地缓存）")
    p_query.add_argument("--resource-url", default="", help="付费资源 URL")
    p_query.add_argument("--out-dir", default=".", help="按次直付交付物本地保存目录")

    p_comp = sub.add_parser("buy-complete", help="写入官方 402 交付 JSON（或旧式 Payment-Proof）完成自动激活或下载成品")
    p_comp.add_argument("--task-id", default="", help="目标订单 task_id")
    p_comp.add_argument("--payment-proof", default="", help="支付宝返回的 Payment-Proof 请求头（兼容模式）")
    p_comp.add_argument("--delivery-file", default="", help="官方 402 返回的 200 JSON 路径")
    p_comp.add_argument("--delivery-json", default="", help="官方 402 返回的 200 JSON 字符串")
    p_comp.add_argument("--out-dir", default=".", help="按次直付交付物本地保存目录")

    p_dl = sub.add_parser("download", help="断线补领已生成的 Word/PDF 成品（零扣次、不重跑）")
    p_dl.add_argument("--delivery-file", default="", help="交付清单路径（默认读取本机 last_delivery.json）")
    p_dl.add_argument("--artifact-id", default="", help="可选仅补领指定 artifact_id")
    p_dl.add_argument("--out-dir", default="", help="保存目录（默认使用原交付目录或当前目录）")

    # SPEC-003 follow-up subcommands (zero extra payment inside bounded window)
    p_fstat = sub.add_parser("followup-status", help="零扣次查看单篇按次办结权益剩余精修/重排次数与有效期")
    p_fstat.add_argument("--task-id", default="", help="可选指定首单 parent_task_id（缺省取最近一篇）")

    p_frev = sub.add_parser("revise", help="使用单篇办结精修窗口对当前稿件继续精修、精确替换或红笔审校（免二次付款）")
    p_frev.add_argument("--task-id", default="", help="可选指定首单 parent_task_id（缺省取最近一篇）")
    p_frev.add_argument("--instruction", required=True, help="修改、精确替换或审校指令")
    p_frev.add_argument("--supplement", default="", help="可选少量补充事实要点")
    p_frev.add_argument("--supplement-file", default="", help="可选补充要点文本文件")
    p_frev.add_argument("--mode", default="draft", choices=["draft", "review", "red_pen"])
    p_frev.add_argument("--genre", default="")
    p_frev.add_argument("--public", action="store_true")
    p_frev.add_argument("--export-docx", action="store_true")
    p_frev.add_argument("--no-pdf", action="store_true")
    _add_docx_option_args(p_frev)
    p_frev.add_argument("--out-dir", default=".")

    p_fren = sub.add_parser("re-render", help="使用单篇办结重排窗口更换模板、文号或版头参数重导 Word/PDF（免二次付款）")
    p_fren.add_argument("--task-id", default="", help="可选指定首单 parent_task_id（缺省取最近一篇）")
    p_fren.add_argument("--file", default="", help="可选更新后正文文件（缺省直接复用云端最新一版参考稿）")
    p_fren.add_argument("--genre", default="")
    p_fren.add_argument("--no-pdf", action="store_true")
    _add_docx_option_args(p_fren)
    p_fren.add_argument("--out-dir", default=".")

    p_ffmt = sub.add_parser("re-format", help="使用单篇重排短期窗口调整参数重排同一原稿（免重传、免二次付款）")
    p_ffmt.add_argument("--task-id", default="", help="可选指定首单 parent_task_id（缺省取最近一篇）")
    p_ffmt.add_argument("--mode", default="format", choices=["format", "redhead", "paper"])
    p_ffmt.add_argument("--genre", default="请示")
    p_ffmt.add_argument("--format-id", default="national")
    p_ffmt.add_argument("--number", default="")
    p_ffmt.add_argument("--imprint", action="store_true")
    p_ffmt.add_argument("--no-pdf", action="store_true")
    p_ffmt.add_argument("--no-annotations", action="store_true")
    p_ffmt.add_argument("--out-dir", default=".")

    p_act = sub.add_parser("activate", help="绑定 OWP-... 激活码（多设备复用 / 续费叠加）")
    p_act.add_argument("--code", required=True)
    p_act.add_argument("--new-pass", action="store_true", help="强制作为独立通行证激活，不叠加入当前本机通行证")

    p_unbind = sub.add_parser("unbind", help="自助解绑旧设备")
    p_unbind.add_argument("--device-id", required=True)

    p_draft = sub.add_parser("draft", help="辅助起草/改稿，同步生成可编辑 Word 参考稿与排版预览 PDF")
    p_draft.add_argument("--instruction", required=True)
    p_draft.add_argument("--materials", default="")
    p_draft.add_argument("--materials-file", default="")
    p_draft.add_argument("--genre", default="")
    p_draft.add_argument("--public", action="store_true")
    p_draft.add_argument("--export-docx", action="store_true")
    p_draft.add_argument("--no-pdf", action="store_true")
    _add_docx_option_args(p_draft)
    p_draft.add_argument("--extra-json", default="", help="前向兼容云端扩展参数 JSON 字符串")
    p_draft.add_argument("--out-dir", default=".")

    p_rev = sub.add_parser("review", help="云端 Pro 深度审校或接稿人红笔预审")
    p_rev.add_argument("--file", default="")
    p_rev.add_argument("--content", default="")
    p_rev.add_argument("--instruction", default="")
    p_rev.add_argument("--genre", default="")
    p_rev.add_argument("--mode", default="review", help="默认 review 或 red_pen")
    p_rev.add_argument("--public", action="store_true")
    p_rev.add_argument("--extra-json", default="", help="前向兼容云端扩展参数 JSON 字符串")

    p_fmt = sub.add_parser("format", help="既有乱格式 Word/TXT/PDF 重新排版与批注参考")
    p_fmt.add_argument("--file", required=True)
    p_fmt.add_argument("--mode", default="format", help="默认 format / redhead / paper")
    p_fmt.add_argument("--genre", default="请示")
    p_fmt.add_argument("--format-id", default="national")
    p_fmt.add_argument("--number", default="")
    p_fmt.add_argument("--imprint", action="store_true")
    p_fmt.add_argument("--no-pdf", action="store_true")
    p_fmt.add_argument("--no-annotations", action="store_true")
    p_fmt.add_argument("--extra-json", default="", help="前向兼容云端扩展表单字段 JSON")
    p_fmt.add_argument("--out-dir", default=".")

    p_ren = sub.add_parser("render-docx", help="纯文本参考稿套版输出 Word 参考稿与排版预览 PDF")
    p_ren.add_argument("--file", required=True)
    p_ren.add_argument("--genre", default="请示")
    _add_docx_option_args(p_ren)
    p_ren.add_argument("--no-pdf", action="store_true")
    p_ren.add_argument("--extra-json", default="", help="前向兼容云端扩展参数 JSON 字符串")
    p_ren.add_argument("--out-dir", default=".")

    p_call = sub.add_parser("call", help="前向兼容调用云端新增 /v1/pro/* 能力接口（免更新客户端）")
    p_call.add_argument("--path", required=True, help="必须以 /v1/pro/ 开头的云端相对路径")
    p_call.add_argument("--payload-json", default="{}", help="请求体 JSON 字符串")
    p_call.add_argument("--payload-file", default="", help="可选请求体 JSON 文件路径")
    p_call.add_argument("--out-dir", default=".")

    args = parser.parse_args(argv)
    base_url = args.base_url.rstrip("/")
    try:
        session = _load_session()
    except ClientError as exc:
        return _emit(exc.status, {"ok": False, "code": exc.code, "detail": exc.detail})
    device_id, device_label = _ensure_device_id(session)

    if args.cmd in {"catalog", "info"}:
        sb, bb, _ = _http_json("GET", f"{base_url}/v1/bootstrap", timeout=20.0)
        if sb == 200 and isinstance(bb, dict) and bb.get("ok"):
            return _emit(200, bb)
        s1, b1, _ = _http_json("GET", f"{base_url}/v1/a2m/catalog", timeout=20.0)
        s2, b2, _ = _http_json("GET", f"{base_url}/v1/catalog", timeout=20.0)
        return _emit(s1, {"ok": s1 == 200, "a2m": b1, "catalog": b2 if s2 == 200 else None})

    if args.cmd == "show-code":
        saved_code = str(session.get("activation_code") or "").strip()
        if not saved_code:
            return _emit(
                404,
                {
                    "ok": False,
                    "code": "ACTIVATION_CODE_NOT_SAVED",
                    "detail": "本机尚未保存激活码（若本机已是已激活的主设备，可运行 `reissue-code` 重新签发一张多设备绑定激活码）。",
                },
            )
        return _emit(
            200,
            {
                "ok": True,
                "license_id": session.get("license_id"),
                "plan_id": session.get("plan_id"),
                "activation_code": saved_code,
                "usage_hint": f'在另一台电脑运行：activate --code "{saved_code}"',
            },
        )

    if args.cmd == "download":
        manifest_path = Path(args.delivery_file).expanduser() if args.delivery_file else _last_delivery_path()
        if not manifest_path.is_file():
            return _emit(404, {"ok": False, "code": "DELIVERY_MANIFEST_NOT_FOUND", "detail": f"未找到可补领的交付清单：{manifest_path}"})
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            return _emit(400, {"ok": False, "code": "MANIFEST_INVALID", "detail": f"交付清单解析失败：{exc}"})
        eff_base = str(manifest.get("base_url") or base_url).rstrip("/")
        is_a2m = bool(manifest.get("is_a2m", False))
        artifacts = manifest.get("artifacts") or []
        if args.artifact_id.strip():
            artifacts = [a for a in artifacts if str(a.get("artifact_id") or "") == args.artifact_id.strip()]
            if not artifacts:
                artifacts = [{"artifact_id": args.artifact_id.strip(), "filename": f"{args.artifact_id.strip()}.bin"}]
        dl_headers: dict[str, str] = {}
        if is_a2m and manifest.get("download_token"):
            dl_headers = {"X-Download-Token": str(manifest["download_token"])}
        elif manifest.get("followup_parent_task_id"):
            fup = _load_followup_ticket(str(manifest["followup_parent_task_id"]))
            if fup and fup.get("followup_token"):
                dl_headers = {"X-Followup-Token": str(fup["followup_token"]), "X-Device-Id": device_id}
        if not dl_headers:
            dl_headers = _auth_headers(session, device_id)
        if not dl_headers:
            return _emit(401, {"ok": False, "code": "AUTH_REQUIRED", "detail": "缺少有效下载凭据，无法补领。"})
        target_dir = Path(args.out_dir).expanduser() if args.out_dir.strip() else Path(str(manifest.get("out_dir") or "."))
        saved, errors = _download_artifacts(
            base_url=eff_base,
            artifacts=artifacts,
            out_dir=target_dir,
            auth_headers=dl_headers,
            is_a2m=is_a2m,
        )
        ok = bool(saved) and not errors
        return _emit(
            200 if ok else 502,
            {
                "ok": ok,
                "downloaded_files": saved,
                "download_errors": errors,
                "zero_credit_recovery": True,
            },
        )

    if args.cmd == "trial":
        status, body, _ = _http_json(
            "POST",
            f"{base_url}/v1/trial/claim",
            payload={"device_id": device_id, "device_label": device_label},
            timeout=20.0,
        )
        if status == 200 and body.get("access_token"):
            session.update(
                {
                    "access_token": body["access_token"],
                    "license_id": body.get("license_id"),
                    "plan_id": body.get("plan_id"),
                    "base_url": base_url,
                }
            )
            _save_json_private(_session_path(), session)
            safe_out = {k: v for k, v in body.items() if k != "access_token"}
            safe_out["saved_to"] = str(_session_path())
            return _emit(status, safe_out)
        return _emit(status, body)

    def _apply_a2m_delivery(
        delivered: dict[str, Any],
        *,
        out_dir: Path,
        status: int = 200,
        expected_order: dict[str, Any] | None = None,
    ) -> int:
        if not isinstance(delivered, dict) or delivered.get("ok") is False:
            return _emit(status if status >= 400 else 502, delivered if isinstance(delivered, dict) else {"ok": False, "detail": "交付响应无效"})
        deliv_tid = str(delivered.get("task_id") or "").strip()
        deliv_otn = str(delivered.get("out_trade_no") or "").strip()
        if expected_order:
            exp_tid = str(expected_order.get("task_id") or "").strip()
            exp_otn = str(expected_order.get("out_trade_no") or "").strip()
            if exp_tid and deliv_tid and exp_tid != deliv_tid:
                return _emit(
                    409,
                    {
                        "ok": False,
                        "code": "ORDER_TASK_MISMATCH",
                        "detail": f"交付结果 task_id ({deliv_tid}) 与目标订单 ({exp_tid}) 不一致，已中止清理待付单以防串单。",
                    },
                )
            if exp_otn and deliv_otn and exp_otn != deliv_otn:
                return _emit(
                    409,
                    {
                        "ok": False,
                        "code": "ORDER_OUT_TRADE_NO_MISMATCH",
                        "detail": f"交付结果商户单号 ({deliv_otn}) 与目标订单 ({exp_otn}) 不一致。",
                    },
                )

        content = delivered.get("content") if isinstance(delivered.get("content"), dict) else delivered
        out_payload: dict[str, Any] = dict(delivered)

        # 1. Always download artifacts first (never skipped even if credentials/tickets are also present!)
        dl_token = str(delivered.get("download_token") or "").strip()
        if isinstance(content, dict) and content.get("artifacts") and dl_token:
            content_copy = dict(content)
            _attach_downloads(
                container=content_copy,
                base_url=base_url,
                artifacts=content_copy["artifacts"],
                out_dir=out_dir,
                auth_headers={"X-Download-Token": dl_token},
                is_a2m=True,
                download_token=dl_token,
            )
            content = content_copy
            if isinstance(out_payload.get("content"), dict):
                out_payload["content"] = content_copy

        # 2. Save scoped SPEC-003 per-doc follow-up ticket independently (NEVER touches session.json!)
        fup_ticket = delivered.get("followup_ticket")
        if isinstance(fup_ticket, dict) and fup_ticket.get("followup_token"):
            fup_path = _save_followup_ticket(fup_ticket, base_url=base_url)
            safe_fup = {k: v for k, v in fup_ticket.items() if k != "followup_token"}
            safe_fup["saved_to"] = str(fup_path)
            out_payload["followup_ticket"] = safe_fup

        # 3. Save pass credentials & activation_code (buy_pass) with masked stdout output
        if isinstance(content, dict) and content.get("access_token"):
            session.update(
                {
                    "access_token": content["access_token"],
                    "license_id": content.get("license_id"),
                    "plan_id": content.get("plan_id"),
                    "base_url": base_url,
                }
            )
            raw_act_code = str(content.get("activation_code") or "").strip()
            if raw_act_code:
                session["activation_code"] = raw_act_code
            _save_json_private(_session_path(), session)
            _mark_order_state(deliv_tid or str((expected_order or {}).get("task_id") or ""), "DELIVERED", extra={"trade_no": delivered.get("trade_no")})
            safe_content = {k: v for k, v in content.items() if k not in {"access_token", "activation_code"}}
            if raw_act_code:
                safe_content["activation_code_masked"] = mask_activation_code(raw_act_code)
                safe_content["activation_code_hint"] = "激活码已安全保存到本机 session.json（权限 0600）；绑定其他电脑请运行 `show-code` 查看完整激活码。"
            return _emit(
                200,
                {
                    "ok": True,
                    "activated": True,
                    "trade_no": delivered.get("trade_no"),
                    "already_fulfilled": delivered.get("already_fulfilled", False),
                    "saved_to": str(_session_path()),
                    **safe_content,
                },
            )

        _mark_order_state(deliv_tid or str((expected_order or {}).get("task_id") or ""), "DELIVERED", extra={"trade_no": delivered.get("trade_no")})
        return _emit(status, out_payload)

    def _probe_and_save_a2m(
        created_body: dict[str, Any],
        *,
        request_hash: str,
        idempotency_key: str,
    ) -> int:
        task_id = str(created_body["task_id"])
        res_url = f"{base_url}/v1/a2m/payments/resources/{task_id}"
        s_402, b_402, h_402 = _http_json("GET", res_url, timeout=20.0)
        if s_402 != 402 or "payment-needed" not in h_402:
            return _emit(s_402, {"ok": False, "detail": "未收到预期 HTTP 402 Payment-Needed 账单。", "response": b_402})
        raw_pn = h_402["payment-needed"].strip()
        bill = _decode_b64url_json(raw_pn)
        pn_file = _payment_needed_file_for(task_id)
        _save_text_private(pn_file, raw_pn)
        order_state = {
            "task_id": task_id,
            "action": created_body.get("action", ""),
            "state": "PENDING_PAYMENT",
            "idempotency_key": idempotency_key,
            "request_hash": request_hash,
            "created_at": time.time(),
            "resource_url": res_url,
            "out_trade_no": created_body["out_trade_no"],
            "resource_id": created_body["resource_id"],
            "amount": created_body["amount"],
            "currency": created_body["currency"],
            "runtime_mode": created_body["runtime_mode"],
            "payment_needed": raw_pn,
            "payment_needed_file": str(pn_file),
            "bill": bill,
        }
        order_file = _save_order(order_state, make_latest=True)
        return _emit(
            200,
            {
                "ok": True,
                "status": "PAYMENT_REQUIRED",
                "action": created_body.get("action", ""),
                "runtime_mode": created_body["runtime_mode"],
                "task_id": task_id,
                "resource_url": res_url,
                "out_trade_no": created_body["out_trade_no"],
                "amount": created_body["amount"],
                "currency": created_body["currency"],
                "goods_name": bill["method"]["goods_name"],
                "payment_needed": raw_pn,
                "payment_needed_file": str(pn_file),
                "order_file": str(order_file),
            },
        )

    def _emit_reused_order(order: dict[str, Any]) -> int:
        pn_file = Path(str(order.get("payment_needed_file") or _payment_needed_file_for(str(order["task_id"]))))
        if not pn_file.is_file() and order.get("payment_needed"):
            _save_text_private(pn_file, str(order["payment_needed"]))
        _save_order(order, make_latest=True)
        bill = order.get("bill") if isinstance(order.get("bill"), dict) else {}
        return _emit(
            200,
            {
                "ok": True,
                "status": "PAYMENT_REQUIRED",
                "reused_pending_order": True,
                "action": order.get("action", ""),
                "runtime_mode": order.get("runtime_mode", ""),
                "task_id": order["task_id"],
                "resource_url": order["resource_url"],
                "out_trade_no": order["out_trade_no"],
                "amount": order["amount"],
                "currency": order["currency"],
                "goods_name": (bill.get("method") or {}).get("goods_name", ""),
                "payment_needed": order.get("payment_needed", ""),
                "payment_needed_file": str(pn_file),
                "order_file": str(_order_file(str(order["task_id"]))),
            },
        )

    if args.cmd == "buy-probe":
        if not args.accept_terms:
            return _emit(400, {"ok": False, "code": "CONSENT_REQUIRED", "detail": "请先向用户明示价格与须知并取得同意，再传 --accept-terms 创建 402 账单。"})
        plan_id = str(getattr(args, "plan", "pack_80") or "pack_80").strip()
        req_hash = hashlib.sha256(f"buy_pass|{plan_id}|{device_id}|new={bool(args.new_pass)}".encode("utf-8")).hexdigest()[:24]
        if not args.force_new and not args.idempotency_key.strip():
            reused = _find_reusable_pending_order(action="buy_pass", request_hash=req_hash)
            if reused is not None:
                return _emit_reused_order(reused)
        idem = args.idempotency_key.strip() or f"pass-{plan_id}-{device_id}-{secrets.token_hex(6)}"
        req_headers = {} if args.new_pass else _auth_headers(session, device_id)
        s_create, b_create, _ = _http_json(
            "POST",
            f"{base_url}/v1/a2m/tasks",
            payload={
                "action": "buy_pass",
                "idempotency_key": idem,
                "buy_pass": {"device_id": device_id, "device_label": device_label, "plan_id": plan_id},
            },
            headers=req_headers,
            timeout=20.0,
        )
        if s_create not in {200, 201}:
            return _emit(s_create, b_create)
        return _probe_and_save_a2m(b_create, request_hash=req_hash, idempotency_key=idem)

    if args.cmd == "pay-once-draft":
        if not args.accept_terms:
            return _emit(400, {"ok": False, "code": "CONSENT_REQUIRED", "detail": "请先向用户明示单次价格（默认 1.99 元，或改选更划算的 1.99 元 7天10次 / 9.90 元 90天80次季度包）并取得同意，再传 --accept-terms。"})
        materials = Path(args.materials_file).read_text(encoding="utf-8") if args.materials_file else args.materials
        draft_obj = {
            "instruction": args.instruction,
            "materials": materials,
            "genre": args.genre,
            "public_release": bool(args.public),
            "export_docx": bool(args.export_docx),
            "verify_with_format_system": not bool(args.no_pdf),
            "docx_options": _docx_options_from_args(args),
        }
        req_hash = hashlib.sha256(json.dumps(draft_obj, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:24]
        if not args.force_new and not args.idempotency_key.strip():
            reused = _find_reusable_pending_order(action="draft", request_hash=req_hash)
            if reused is not None:
                return _emit_reused_order(reused)
        idem = args.idempotency_key.strip() or f"draft-{device_id}-{secrets.token_hex(6)}"
        s_create, b_create, _ = _http_json(
            "POST",
            f"{base_url}/v1/a2m/tasks",
            payload={"action": "draft", "idempotency_key": idem, "draft": draft_obj},
            headers={"X-Device-Id": device_id},
            timeout=20.0,
        )
        if s_create not in {200, 201}:
            return _emit(s_create, b_create)
        return _probe_and_save_a2m(b_create, request_hash=req_hash, idempotency_key=idem)

    if args.cmd == "pay-once-review":
        if not args.accept_terms:
            return _emit(400, {"ok": False, "code": "CONSENT_REQUIRED", "detail": "请先向用户明示单次价格（默认 1.99 元，或改选更划算的 1.99 元 7天10次 / 9.90 元 90天80次季度包）并取得同意，再传 --accept-terms。"})
        content = Path(args.file).read_text(encoding="utf-8") if args.file else args.content
        if not content.strip():
            return _emit(400, {"ok": False, "detail": "请通过 --file 或 --content 提供待审稿件。"})
        rev_obj = {
            "content": content,
            "instruction": args.instruction,
            "genre": args.genre,
            "mode": args.mode,
            "public_release": bool(args.public),
        }
        req_hash = hashlib.sha256(json.dumps(rev_obj, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:24]
        if not args.force_new and not args.idempotency_key.strip():
            reused = _find_reusable_pending_order(action="review", request_hash=req_hash)
            if reused is not None:
                return _emit_reused_order(reused)
        idem = args.idempotency_key.strip() or f"rev-{device_id}-{secrets.token_hex(6)}"
        s_create, b_create, _ = _http_json(
            "POST",
            f"{base_url}/v1/a2m/tasks",
            payload={"action": "review", "idempotency_key": idem, "review": rev_obj},
            headers={"X-Device-Id": device_id},
            timeout=20.0,
        )
        if s_create not in {200, 201}:
            return _emit(s_create, b_create)
        return _probe_and_save_a2m(b_create, request_hash=req_hash, idempotency_key=idem)

    if args.cmd == "pay-once-render-docx":
        if not args.accept_terms:
            return _emit(400, {"ok": False, "code": "CONSENT_REQUIRED", "detail": "请先向用户明示单次套版价格（默认 0.99 元，或改选更划算的 0.99 元 3天4次 / 9.90 元 90天80次季度包）并取得同意，再传 --accept-terms。"})
        file_path = Path(args.file)
        if not file_path.is_file():
            return _emit(400, {"ok": False, "detail": f"文件不存在：{file_path}"})
        draft_text = file_path.read_text(encoding="utf-8")
        ren_obj = {
            "draft_text": draft_text,
            "genre": args.genre,
            "verify_with_format_system": not bool(args.no_pdf),
            "docx_options": _docx_options_from_args(args),
        }
        req_hash = hashlib.sha256(json.dumps(ren_obj, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:24]
        if not args.force_new and not args.idempotency_key.strip():
            reused = _find_reusable_pending_order(action="render_docx", request_hash=req_hash)
            if reused is not None:
                return _emit_reused_order(reused)
        idem = args.idempotency_key.strip() or f"ren-{device_id}-{secrets.token_hex(6)}"
        s_create, b_create, _ = _http_json(
            "POST",
            f"{base_url}/v1/a2m/tasks",
            payload={"action": "render_docx", "idempotency_key": idem, "render_docx": ren_obj},
            headers={"X-Device-Id": device_id},
            timeout=20.0,
        )
        if s_create not in {200, 201}:
            return _emit(s_create, b_create)
        return _probe_and_save_a2m(b_create, request_hash=req_hash, idempotency_key=idem)

    if args.cmd == "pay-once-format":
        if not args.accept_terms:
            return _emit(400, {"ok": False, "code": "CONSENT_REQUIRED", "detail": "请先向用户明示单次重排价格（默认 0.99 元，或改选更划算的 0.99 元 3天4次 / 9.90 元 90天80次季度包）并取得同意，再传 --accept-terms。"})
        file_path = Path(args.file)
        if not file_path.is_file():
            return _emit(400, {"ok": False, "detail": f"文件不存在：{file_path}"})
        file_sha = hashlib.sha256(file_path.read_bytes()).hexdigest()[:24]
        fields = {
            "mode": args.mode,
            "genre": args.genre,
            "format_id": args.format_id,
            "number": args.number,
            "imprint_enabled": "true" if args.imprint else "false",
            "include_pdf": "false" if args.no_pdf else "true",
            "include_annotations": "false" if args.no_annotations else "true",
        }
        req_hash = hashlib.sha256((json.dumps(fields, sort_keys=True) + file_sha).encode("utf-8")).hexdigest()[:24]
        if not args.force_new and not args.idempotency_key.strip():
            reused = _find_reusable_pending_order(action="format", request_hash=req_hash)
            if reused is not None:
                return _emit_reused_order(reused)
        idem = args.idempotency_key.strip() or f"fmt-{device_id}-{secrets.token_hex(6)}"
        s_create, b_create, _ = _http_multipart(
            f"{base_url}/v1/a2m/tasks/format",
            fields={**fields, "idempotency_key": idem},
            file_field="file",
            file_path=file_path,
            headers={"X-Device-Id": device_id},
            timeout=60.0,
        )
        if s_create not in {200, 201}:
            return _emit(s_create, b_create)
        return _probe_and_save_a2m(b_create, request_hash=req_hash, idempotency_key=idem)

    if args.cmd == "buy-pay":
        if not args.accept_terms:
            return _emit(400, {"ok": False, "code": "CONSENT_REQUIRED", "detail": "缺少 --accept-terms 付款确认开关。"})
        order = _load_order(args.task_id)
        if not order:
            return _emit(400, {"ok": False, "detail": "未找到待支付订单，请先执行 buy-probe 或 pay-once-* --accept-terms。"})
        session_id = args.session_id.strip() or os.environ.get("AIPAY_SESSION_ID", "").strip()
        if not session_id:
            return _emit(400, {"ok": False, "code": "SESSION_ID_REQUIRED", "detail": "缺少 --session-id（宿主当前会话标识）。"})
        alipay_bot = _find_alipay_bot()
        pn_file = Path(str(order.get("payment_needed_file") or _payment_needed_file_for(str(order["task_id"]))))
        if not alipay_bot:
            return _emit(
                400,
                {
                    "ok": False,
                    "code": "ALIPAY_BOT_MISSING",
                    "detail": "本机未找到官方 alipay-bot CLI。请先在支持 SkillHub PaySkill 的宿主内授权支付宝支付，或使用 `activate --code OWP-...` 激活。",
                    "task_id": order["task_id"],
                    "resource_url": order["resource_url"],
                    "payment_needed_file": str(pn_file),
                },
            )
        if not pn_file.is_file():
            raw_pn = str(order.get("payment_needed") or "").strip()
            if not raw_pn:
                return _emit(400, {"ok": False, "detail": "待支付订单缺少 Payment-Needed 账单，请重新建单。"})
            _save_text_private(pn_file, raw_pn)
        intent_summary = args.intent_summary.strip() or "原始请求：支付中文公文写作Pro辅助技能"
        if not intent_summary.startswith("原始请求："):
            intent_summary = f"原始请求：{intent_summary}"
        rc, stdout_text, stderr_text, timed_out = _run_subprocess_utf8(
            [
                alipay_bot,
                "402-buyer-pay",
                "--session-id",
                session_id,
                "--file",
                str(pn_file),
                "--resource-url",
                order["resource_url"],
                "--intent-summary",
                intent_summary,
                "--method",
                "GET",
            ],
            timeout=240,
        )
        if timed_out:
            _mark_order_state(str(order["task_id"]), "PAID_AWAITING_DELIVERY")
            return _emit(
                504,
                {
                    "ok": False,
                    "code": "PAYMENT_STATUS_PENDING_CONFIRM",
                    "task_id": order["task_id"],
                    "detail": "支付调用响应超时，订单状态待确认。请先执行 `buy-query` 查单确认，切勿重复付款！",
                    "stdout": stdout_text[:500],
                    "stderr": stderr_text[:500],
                },
            )
        if rc == 0:
            delivered = _extract_delivery_payload(stdout_text)
            if delivered is not None:
                return _apply_a2m_delivery(delivered, out_dir=Path(args.out_dir), status=200, expected_order=order)
        out_shake_no, trade_no = _extract_alipay_query_handles(stdout_text)
        if out_shake_no or trade_no:
            extra_handles: dict[str, Any] = {}
            if out_shake_no:
                extra_handles["out_shake_no"] = out_shake_no
            if trade_no:
                extra_handles["trade_no"] = trade_no
            _mark_order_state(str(order["task_id"]), "PAID_AWAITING_DELIVERY", extra=extra_handles)
        combined = f"{stdout_text}\n{stderr_text}"
        hint = _classify_proxy_or_net_hint(combined)
        payload_out: dict[str, Any] = {
            "ok": rc == 0,
            "task_id": order["task_id"],
            "resource_url": order["resource_url"],
            "stdout": stdout_text,
            "stderr": stderr_text,
        }
        if out_shake_no:
            payload_out["out_shake_no"] = out_shake_no
        if trade_no:
            payload_out["trade_no"] = trade_no
        if hint:
            payload_out["hint"] = hint
        return _emit(200 if rc == 0 else 502, payload_out)

    if args.cmd == "buy-query":
        order = _load_order(args.task_id) or {}
        resource_url = args.resource_url.strip() or str(order.get("resource_url") or "").strip()
        # Explicit CLI --trade-no / --out-shake-no ALWAYS override cached order handles!
        explicit_shake = args.out_shake_no.strip()
        explicit_trade = args.trade_no.strip()
        if explicit_shake or explicit_trade:
            out_shake_no = explicit_shake
            trade_no = explicit_trade
        else:
            out_shake_no = str(order.get("out_shake_no") or "").strip()
            trade_no = str(order.get("trade_no") or "").strip()
        if not out_shake_no and not trade_no:
            return _emit(400, {"ok": False, "detail": "缺少查询单号，请传 --out-shake-no 或 --trade-no。"})
        if not resource_url:
            return _emit(400, {"ok": False, "detail": "缺少 --resource-url，且本地未找到待支付订单记录。"})
        alipay_bot = _find_alipay_bot()
        if not alipay_bot:
            return _emit(400, {"ok": False, "code": "ALIPAY_BOT_MISSING", "detail": "本机未找到官方 alipay-bot CLI。"})
        cmd = [alipay_bot, "402-query-payment-status"]
        if out_shake_no:
            cmd.extend(["--out-shake-no", out_shake_no])
        else:
            cmd.extend(["--trade-no", trade_no])
        cmd.extend(["--resource-url", resource_url, "--method", "GET"])
        rc, stdout_text, stderr_text, timed_out = _run_subprocess_utf8(cmd, timeout=240)
        if timed_out:
            return _emit(
                504,
                {
                    "ok": False,
                    "code": "QUERY_TIMEOUT",
                    "detail": "查单超时，请稍后再次执行 `buy-query` 查询，切勿重复付款。",
                    "out_shake_no": out_shake_no,
                    "trade_no": trade_no,
                },
            )
        if rc == 0:
            delivered = _extract_delivery_payload(stdout_text)
            if delivered is not None:
                exp = order if (order and not explicit_shake and not explicit_trade) else None
                return _apply_a2m_delivery(delivered, out_dir=Path(args.out_dir), status=200, expected_order=exp)
        out_q: dict[str, Any] = {
            "ok": rc == 0,
            "resource_url": resource_url,
            "out_shake_no": out_shake_no,
            "trade_no": trade_no,
            "stdout": stdout_text,
            "stderr": stderr_text,
        }
        hint = _classify_proxy_or_net_hint(f"{stdout_text}\n{stderr_text}")
        if hint:
            out_q["hint"] = hint
        return _emit(200 if rc == 0 else 502, out_q)

    if args.cmd == "buy-complete":
        explicit_tid = args.task_id.strip()
        order = _load_order(explicit_tid) if explicit_tid else None
        delivered: dict[str, Any]
        if args.delivery_json.strip():
            extracted = _extract_delivery_payload(args.delivery_json)
            if extracted is None:
                return _emit(400, {"ok": False, "detail": "--delivery-json 中未解析出有效的 402 交付 JSON。"})
            delivered = extracted
            status = 200
            if not explicit_tid and delivered.get("task_id"):
                order = _load_order(str(delivered["task_id"]))
        elif args.delivery_file:
            raw_text = sys.stdin.read() if args.delivery_file == "-" else Path(args.delivery_file).read_text(encoding="utf-8")
            extracted = _extract_delivery_payload(raw_text)
            try:
                delivered = extracted if extracted is not None else json.loads(raw_text)
            except json.JSONDecodeError as exc:
                return _emit(400, {"ok": False, "detail": f"--delivery-file 解析失败：{exc}"})
            status = 200
            if not explicit_tid and isinstance(delivered, dict) and delivered.get("task_id"):
                order = _load_order(str(delivered["task_id"]))
        else:
            order = order or _load_order("")
            task_id = explicit_tid or str((order or {}).get("task_id") or "")
            if not task_id or not args.payment_proof.strip():
                return _emit(400, {"ok": False, "detail": "请提供 --delivery-json / --delivery-file，或兼容模式下的 --task-id 与 --payment-proof。"})
            status, delivered = 0, {}
            for attempt in range(4):
                status, delivered, _ = _http_json(
                    "GET",
                    f"{base_url}/v1/a2m/payments/resources/{task_id}",
                    headers={"Payment-Proof": args.payment_proof.strip()},
                    timeout=210.0,
                )
                code_str = str(delivered.get("code") or "") if isinstance(delivered, dict) else ""
                if status in {409, 502} and code_str in {"FULFILLMENT_IN_PROGRESS", "FULFILLMENT_CONFIRM_FAILED"} and attempt < 3:
                    time.sleep(3.0)
                    continue
                break
            if status != 200:
                return _emit(status, delivered)
        return _apply_a2m_delivery(delivered, out_dir=Path(args.out_dir), status=status, expected_order=order)

    # =========================================================================
    # SPEC-003 Per-Document Follow-Up Commands (`followup-status` / `revise` / `re-render` / `re-format`)
    # =========================================================================
    if args.cmd in {"followup-status", "revise", "re-render", "re-format"}:
        fup = _load_followup_ticket(getattr(args, "task_id", ""))
        if not fup or not fup.get("followup_token"):
            return _emit(
                404,
                {
                    "ok": False,
                    "code": "FOLLOWUP_TICKET_NOT_FOUND",
                    "detail": "本机未找到有效的单篇办结精修票据（若你已开通月卡，请直接用 draft/review/format/render-docx）。",
                },
            )
        fup_headers = {
            "X-Followup-Token": str(fup["followup_token"]),
            "X-Device-Id": device_id,
        }
        parent_tid = str(fup.get("parent_task_id") or "")
        eff_base = str(fup.get("base_url") or base_url).rstrip("/")

        if args.cmd == "followup-status":
            status, body, _ = _http_json("GET", f"{eff_base}/v1/pro/followup/status", headers=fup_headers, timeout=20.0)
            if status == 200 and isinstance(body.get("followup"), dict):
                _update_followup_ticket_fields(parent_tid, body["followup"], base_url=eff_base)
            return _emit(status, body)

        if args.cmd == "revise":
            supplement = Path(args.supplement_file).read_text(encoding="utf-8") if args.supplement_file else args.supplement
            payload = {
                "instruction": args.instruction,
                "supplement_materials": supplement,
                "mode": args.mode,
                "genre": args.genre,
                "public_release": bool(args.public),
                "export_docx": bool(args.export_docx),
                "verify_with_format_system": not bool(args.no_pdf),
                "docx_options": _docx_options_from_args(args),
            }
            status, body, _ = _http_json("POST", f"{eff_base}/v1/pro/followup/revise", payload=payload, headers=fup_headers, timeout=210.0)
            if status == 200:
                if isinstance(body.get("followup"), dict):
                    _update_followup_ticket_fields(parent_tid, body["followup"], base_url=eff_base)
                if body.get("artifacts"):
                    _attach_downloads(
                        container=body,
                        base_url=eff_base,
                        artifacts=body["artifacts"],
                        out_dir=Path(args.out_dir),
                        auth_headers=fup_headers,
                        is_a2m=False,
                        followup_parent_task_id=parent_tid,
                    )
            return _emit(status, body)

        if args.cmd == "re-render":
            draft_text = Path(args.file).read_text(encoding="utf-8") if args.file else ""
            payload = {
                "draft_text": draft_text,
                "genre": args.genre,
                "verify_with_format_system": not bool(args.no_pdf),
                "docx_options": _docx_options_from_args(args),
            }
            status, body, _ = _http_json("POST", f"{eff_base}/v1/pro/followup/render-docx", payload=payload, headers=fup_headers, timeout=210.0)
            if status == 200:
                if isinstance(body.get("followup"), dict):
                    _update_followup_ticket_fields(parent_tid, body["followup"], base_url=eff_base)
                if body.get("artifacts"):
                    _attach_downloads(
                        container=body,
                        base_url=eff_base,
                        artifacts=body["artifacts"],
                        out_dir=Path(args.out_dir),
                        auth_headers=fup_headers,
                        is_a2m=False,
                        followup_parent_task_id=parent_tid,
                    )
            return _emit(status, body)

        if args.cmd == "re-format":
            payload = {
                "mode": args.mode,
                "genre": args.genre,
                "format_id": args.format_id,
                "number": args.number,
                "imprint_enabled": bool(args.imprint),
                "include_pdf": not bool(args.no_pdf),
                "include_annotations": not bool(args.no_annotations),
            }
            status, body, _ = _http_json("POST", f"{eff_base}/v1/pro/followup/format", payload=payload, headers=fup_headers, timeout=240.0)
            if status == 200:
                if isinstance(body.get("followup"), dict):
                    _update_followup_ticket_fields(parent_tid, body["followup"], base_url=eff_base)
                if body.get("artifacts"):
                    _attach_downloads(
                        container=body,
                        base_url=eff_base,
                        artifacts=body["artifacts"],
                        out_dir=Path(args.out_dir),
                        auth_headers=fup_headers,
                        is_a2m=False,
                        followup_parent_task_id=parent_tid,
                    )
            return _emit(status, body)

    if args.cmd == "activate":
        req_headers = {} if args.new_pass else _auth_headers(session, device_id)
        status, body, _ = _http_json(
            "POST",
            f"{base_url}/v1/activate",
            payload={"activation_code": args.code, "device_id": device_id, "device_label": device_label},
            headers=req_headers,
            timeout=20.0,
        )
        if status == 200 and body.get("access_token"):
            session.update(
                {
                    "access_token": body["access_token"],
                    "license_id": body.get("license_id"),
                    "plan_id": body.get("plan_id"),
                    "base_url": base_url,
                }
            )
            if not body.get("stacked"):
                session["activation_code"] = args.code.strip()
            _save_json_private(_session_path(), session)
            safe_out = {k: v for k, v in body.items() if k != "access_token"}
            safe_out["saved_to"] = str(_session_path())
            return _emit(status, safe_out)
        return _emit(status, body)

    headers = _auth_headers(session, device_id)
    if not headers:
        return _emit(
            401,
            {
                "ok": False,
                "code": "NOT_ACTIVATED",
                "detail": "当前设备尚未开通通行证。新设备可先运行 `trial` 领取 1 次免费体验，或运行 `buy-probe --accept-terms` 一次开通月卡通行证，或按次直付（含同稿精修窗口），或 `activate --code OWP-...`。",
                "device_id": device_id,
            },
        )

    if args.cmd == "status":
        status, body, _ = _http_json("GET", f"{base_url}/v1/me", headers=headers, timeout=20.0)
        return _emit(status, body)

    if args.cmd == "reissue-code":
        status, body, _ = _http_json("POST", f"{base_url}/v1/devices/reissue-code", payload={}, headers=headers, timeout=20.0)
        if status == 200 and body.get("activation_code"):
            raw_code = str(body["activation_code"]).strip()
            session["activation_code"] = raw_code
            _save_json_private(_session_path(), session)
            safe_out = {k: v for k, v in body.items() if k != "activation_code"}
            safe_out["activation_code_masked"] = mask_activation_code(raw_code)
            safe_out["saved_to"] = str(_session_path())
            safe_out["hint"] = "新激活码已保存至本机，查看完整码请运行 `show-code`。"
            return _emit(status, safe_out)
        return _emit(status, body)

    if args.cmd == "unbind":
        status, body, _ = _http_json(
            "POST",
            f"{base_url}/v1/devices/unbind",
            payload={"target_device_id": args.device_id},
            headers=headers,
            timeout=20.0,
        )
        return _emit(status, body)

    def _parse_extra(raw_json: str) -> dict[str, Any]:
        if not raw_json or not raw_json.strip():
            return {}
        parsed = json.loads(raw_json)
        if not isinstance(parsed, dict):
            raise ValueError("--extra-json 必须是 JSON 对象")
        return parsed

    if args.cmd == "draft":
        materials = Path(args.materials_file).read_text(encoding="utf-8") if args.materials_file else args.materials
        try:
            extra_options = _parse_extra(args.extra_json)
        except (ValueError, json.JSONDecodeError) as exc:
            return _emit(400, {"ok": False, "detail": f"--extra-json 格式错误：{exc}"})
        payload = {
            "instruction": args.instruction,
            "materials": materials,
            "genre": args.genre,
            "public_release": bool(args.public),
            "export_docx": bool(args.export_docx),
            "verify_with_format_system": not bool(args.no_pdf),
            "docx_options": _docx_options_from_args(args),
            "extra_options": extra_options,
        }
        status, body, _ = _http_json("POST", f"{base_url}/v1/pro/draft", payload=payload, headers=headers, timeout=210.0)
        if status == 200 and body.get("artifacts"):
            _attach_downloads(
                container=body,
                base_url=base_url,
                artifacts=body["artifacts"],
                out_dir=Path(args.out_dir),
                auth_headers=headers,
                is_a2m=False,
            )
        return _emit(status, body)

    if args.cmd == "review":
        content = Path(args.file).read_text(encoding="utf-8") if args.file else args.content
        if not content.strip():
            return _emit(400, {"ok": False, "detail": "请通过 --file 或 --content 提供待审稿件。"})
        try:
            extra_options = _parse_extra(args.extra_json)
        except (ValueError, json.JSONDecodeError) as exc:
            return _emit(400, {"ok": False, "detail": f"--extra-json 格式错误：{exc}"})
        payload = {
            "content": content,
            "instruction": args.instruction,
            "genre": args.genre,
            "mode": args.mode,
            "public_release": bool(args.public),
            "extra_options": extra_options,
        }
        status, body, _ = _http_json("POST", f"{base_url}/v1/pro/review", payload=payload, headers=headers, timeout=180.0)
        return _emit(status, body)

    if args.cmd == "format":
        file_path = Path(args.file)
        if not file_path.is_file():
            return _emit(400, {"ok": False, "detail": f"文件不存在：{file_path}"})
        try:
            extra_fields = {str(k): str(v) for k, v in _parse_extra(args.extra_json).items()}
        except (ValueError, json.JSONDecodeError) as exc:
            return _emit(400, {"ok": False, "detail": f"--extra-json 格式错误：{exc}"})
        fields = {
            "mode": args.mode,
            "genre": args.genre,
            "format_id": args.format_id,
            "number": args.number,
            "imprint_enabled": "true" if args.imprint else "false",
            "include_pdf": "false" if args.no_pdf else "true",
            "include_annotations": "false" if args.no_annotations else "true",
            **extra_fields,
        }
        status, body, _ = _http_multipart(
            f"{base_url}/v1/pro/format",
            fields=fields,
            file_field="file",
            file_path=file_path,
            headers=headers,
            timeout=240.0,
        )
        if status == 200 and body.get("artifacts"):
            _attach_downloads(
                container=body,
                base_url=base_url,
                artifacts=body["artifacts"],
                out_dir=Path(args.out_dir),
                auth_headers=headers,
                is_a2m=False,
            )
        return _emit(status, body)

    if args.cmd == "render-docx":
        draft_text = Path(args.file).read_text(encoding="utf-8")
        try:
            extra_options = _parse_extra(args.extra_json)
        except (ValueError, json.JSONDecodeError) as exc:
            return _emit(400, {"ok": False, "detail": f"--extra-json 格式错误：{exc}"})
        payload = {
            "draft_text": draft_text,
            "genre": args.genre,
            "verify_with_format_system": not bool(args.no_pdf),
            "docx_options": _docx_options_from_args(args),
            "extra_options": extra_options,
        }
        status, body, _ = _http_json("POST", f"{base_url}/v1/pro/render-docx", payload=payload, headers=headers, timeout=210.0)
        if status == 200 and body.get("artifacts"):
            _attach_downloads(
                container=body,
                base_url=base_url,
                artifacts=body["artifacts"],
                out_dir=Path(args.out_dir),
                auth_headers=headers,
                is_a2m=False,
            )
        return _emit(status, body)

    if args.cmd == "call":
        rel_path = "/" + args.path.lstrip("/")
        if not rel_path.startswith("/v1/pro/"):
            return _emit(400, {"ok": False, "detail": "--path 仅允许调用 /v1/pro/ 开头的云端业务接口。"})
        try:
            raw_text = Path(args.payload_file).read_text(encoding="utf-8") if args.payload_file else args.payload_json
            payload = json.loads(raw_text)
            if not isinstance(payload, dict):
                raise ValueError("请求体必须是 JSON 对象")
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            return _emit(400, {"ok": False, "detail": f"请求体解析失败：{exc}"})
        status, body, _ = _http_json("POST", f"{base_url}{rel_path}", payload=payload, headers=headers, timeout=210.0)
        if status == 200 and body.get("artifacts"):
            _attach_downloads(
                container=body,
                base_url=base_url,
                artifacts=body["artifacts"],
                out_dir=Path(args.out_dir),
                auth_headers=headers,
                is_a2m=False,
            )
        return _emit(status, body)

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
