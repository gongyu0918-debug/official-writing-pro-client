---
name: official-writing-pro
slug: official-writing-pro
version: 1.0.9
displayName: 中文公文写作Pro
summary: 中文公文写作、改稿、发前审校与旧文档重排云端技能，文稿生成与审校在云端运行（不占本地模型大头额度，仅助手加载技能与传话走本地）且免装字体导出 Word 与预览 PDF。
description: 面向职场人与机关事业单位的中文公文写作、改稿、发前审校与旧文档重排技能。文稿起草、改写与审校由云端模型独立完成（生成过程不占用你自己的模型额度，仅本机助手加载技能与传话走本地），自带完整公文字库，电脑免装字体即可生成可编辑 Word 与预览 PDF，覆盖联合红头、上行签发人、签报呈批单、复杂宽表及常见公文材料。
metadata:
  tags: chinese, official-document, writing, gongwen, docx, payskill, alipay-a2m
---

# 中文公文写作 Pro

面向职场人与机关事业单位的中文公文写作、改稿、审校与旧文档重排技能。文稿生成与审校过程由云端主力模型完成（不占用用户自己的大模型额度；本机 AI 助手仅负责加载技能、传话和接收文件），自带完整公文字库，电脑免装字体即可生成可编辑 Word 与排版预览 PDF。全部远程能力通过同目录脚本 `scripts/payskill_client.py` 调用；拿到返回的稿件与本地文件后直接原样呈送用户，不在本地二次重写，并**务必将非空 `compliance_notice` 附在回复末尾**。自然语言示例见同目录 `HOW_TO_USE.md`。

## 1. 功能清单与调用方式

### 拟稿与版式参考：起草参考稿并可选生成 Word 草稿与排版预览 PDF
覆盖请示、报告、通知、通报、批复、函、纪要、方案、制度、总结、讲话与新闻稿，自动匹配常规与多红头、签报单及复杂表格样式。
```bash
python3 -X utf8 "<Skill目录>/scripts/payskill_client.py" draft \
  --instruction "<写作要求>" \
  --materials-file "<可选参考材料.txt>" \
  --genre "<可选文种>" \
  --export-docx \
  --template "<auto 或样式ID>" \
  --org "<可选单位名>" --doc-no "<可选文号>" --signer "<可选签发人>" \
  --print-org "<可选印发单位>" --print-date "<可选印发日期>" \
  --out-dir "<本地保存目录>"
```
仅需纯文本参考稿时去掉 `--export-docx`。交付时完整展示正文、列出生成的 `.docx` 与 `.pdf` 路径，转告 `render_receipt` 要点，并**原样附带 `compliance_notice`（勿写入 `.docx` 正文）**；若下载中断，运行 `download` 零扣次补领。

### 改稿与定点精修：去 AI 味润色、压缩字数与只改指定字句
支持全文润色、压缩统稿，也支持只修改用户指定的字句、其余原文逐字保留并重新导出 Word 参考稿与预览 PDF。
```bash
python3 -X utf8 "<Skill目录>/scripts/payskill_client.py" draft \
  --instruction "<改稿或定点精修要求>" \
  --materials-file "<原稿.txt>" \
  --export-docx --out-dir "<本地保存目录>"
```
若原稿已在对话中直接粘贴，可直接并入 `--instruction` 传入。

### 发前审校与数据核对：只出参考意见，不擅自重写原文
辅助排查行文语病、权责分寸、表格算术加总及原始材料与底稿之间的数字、日期、文号差异。
```bash
python3 -X utf8 "<Skill目录>/scripts/payskill_client.py" review \
  --file "<待审稿件.txt或.md>" \
  --mode "<red_pen 或 review>" \
  --genre "<可选文种>" \
  --instruction "<审查侧重点或原始对照材料>"
```
当用户在对话中直接给出原始材料与底稿要求核对差异时，通过 `draft` 传入同样会自动进入对照核查模式。

### 旧文档重排：把乱格式文档整理为规范参考版式
将格式杂乱的 `.docx`、`.txt` 或 `.pdf` 按公文规范重新整理，输出可编辑 Word 参考稿、排版预览 PDF 与批注建议稿（不保留或生成印章）。
```bash
python3 -X utf8 "<Skill目录>/scripts/payskill_client.py" format \
  --file "<原稿.docx/.txt/.pdf>" \
  --mode "<format 或 redhead 或 paper>" \
  --genre "<文种>" \
  --out-dir "<本地保存目录>"
```

### 纯文本套版：将已有文本参考稿套用公文版式
```bash
python3 -X utf8 "<Skill目录>/scripts/payskill_client.py" render-docx \
  --file "<文本参考稿.txt>" \
  --template "<样式ID>" \
  --org "<可选单位名>" --doc-no "<可选文号>" --signer "<可选签发人>" \
  --out-dir "<本地保存目录>"
```

### 按次单篇窗口：窗口内同稿精修与换样式重导免二次付款
按次付费后会保存本篇短期精修票据，窗口内继续微调字句、定点替换、红笔审校、换样式重导或重排同一原稿时，优先使用以下命令，不重复扣费：
- 查窗口余量：`python3 -X utf8 "<Skill目录>/scripts/payskill_client.py" followup-status`
- 同稿精修或审校：`python3 -X utf8 "<Skill目录>/scripts/payskill_client.py" revise --instruction "<修改或审校要求>" --mode "<draft|red_pen|review>" --export-docx --out-dir "<本地保存目录>"`
- 换样式重导：`python3 -X utf8 "<Skill目录>/scripts/payskill_client.py" re-render --template "<样式ID>" --org "<单位名>" --doc-no "<文号>" --out-dir "<本地保存目录>"`
- 同原稿重排：`python3 -X utf8 "<Skill目录>/scripts/payskill_client.py" re-format --mode "<format|redhead|paper>" --genre "<文种>" --out-dir "<本地保存目录>"`

以上命令支持 `--extra-json '{...}'` 透传扩展参数；新增能力可用 `call --path "/v1/pro/..." --payload-json '{...}'` 调用。

## 2. 免费查询与执行顺序（零扣次）

- 本技能仅用于合法的日常办公写作、审校与版式参考，不生成印章；明显超出办公写作范围的请求请在本地直接礼貌婉拒，不调用远程脚本。

以下引导与查询均不扣次：
- 用户只问怎么写时，在本地说明此阶段不扣次，自然引导其说清写什么、给谁看、有哪些重点，并给 1 个简短企业办公示例（如星海集团安全排查通知或年度总结）。
- 查最新价目、样式与公告：`python3 -X utf8 "<Skill目录>/scripts/payskill_client.py" catalog`
- 查剩余次数、到期日与已绑设备：`python3 -X utf8 "<Skill目录>/scripts/payskill_client.py" status`
- 查单篇窗口余量：`python3 -X utf8 "<Skill目录>/scripts/payskill_client.py" followup-status`
- 断线零扣次补领文件：`python3 -X utf8 "<Skill目录>/scripts/payskill_client.py" download --out-dir "<本地保存目录>"`
- 查看或重签多设备激活码：`show-code` / `reissue-code`
- 解绑旧设备：`python3 -X utf8 "<Skill目录>/scripts/payskill_client.py" unbind --device-id "<旧ID>"`

执行顺序：
1. 先静默执行 `status` 检查剩余次数；若无月卡且正在修改刚按次完成的同一篇稿件，先执行 `followup-status`，有效则直接走 `revise` / `re-render` / `re-format`。
2. 已有可用次数时，直接执行第 1 节对应命令并呈现参考稿与本地文件，不重复触发付款。
3. 新设备未开通时，先执行 `trial` 领取 1 次免费体验。
4. 体验用完或用户主动开通时，按第 3 节通过支付宝 AI 付办理；远程执行异常自动退回本次次数。

## 3. 支付宝 AI 付开通与激活码绑定

下单前先调用 `catalog` 展示实时价格与使用须知，征得用户同意后再带 `--accept-terms` 创建订单。

- **开通或续购通用次卡（支付宝 AI 付，推荐）**：
  - 季度通用包（9.90 元 · 90 天 80 次）：`buy-probe --plan pack_80 --accept-terms`
  - 一周集中包（1.99 元 · 7 天 10 次）：`buy-probe --plan pack_10 --accept-terms`
  - 轻量体验包（0.99 元 · 3 天 4 次）：`buy-probe --plan pack_4 --accept-terms`
  1. 执行上述 `buy-probe` 生成 402 账单，获得 `payment_needed_file` 与 `resource_url`。
  2. 执行 `buy-pay --accept-terms --session-id "<当前会话ID>" --intent-summary "原始请求：开通中文公文写作Pro次卡"`（或直接交由宿主 `alipay-payment-skill` 对该 `payment_needed_file` 与 `resource_url` 执行 `alipay-bot 402-buyer-pay`）。若返回确认链接或二维码，原样展示给用户。
  3. 用户确认后执行 `buy-query` 自动查询并完成绑定（若由宿主直接执行 `alipay-bot 402-query-payment-status` 拿到了 200 交付 JSON，可传给 `buy-complete --delivery-json '<JSON>'`）。
- **单篇按次付款（兼容路径，支付宝 AI 付）**：按任务执行 `pay-once-draft`、`pay-once-review`、`pay-once-format` 或 `pay-once-render-docx` 并带 `--accept-terms` → 执行 `buy-pay --accept-terms --session-id "<当前会话ID>" --intent-summary "原始请求：<任务概述>" --out-dir "<本地保存目录>"`（待确认时用户付完执行 `buy-query --out-dir "<本地保存目录>"`）即可保存参考文件与精修票据。
- **激活码绑定（多设备复用与续码叠加）**：`python3 -X utf8 "<Skill目录>/scripts/payskill_client.py" activate --code "<OWP-XXXX-XXXX-XXXX-XXXX>"`

## 4. 使用说明与注意事项

- 所有生成的文本、Word 与 PDF 均为 AI 辅助模拟参考草稿与版式效果预览，不代表任何机关或单位的正式发文，不生成印章；正式使用前须由使用方自行核实内容并按本单位流程完成审核签发，切勿用于任何违法用途。
- 脚本返回非空 `compliance_notice` 时，务必在回复末尾原样呈现，切勿写入 `.docx` 正文或属性。
- 涉密文件及未脱敏内部敏感材料严禁上传远程处理；外发公开稿请附加 `--public` 触发脱敏提示。
- 本地凭据与记录仅存于 `~/.config/official-writing-pro-cloud/`（权限 `0600`），不写入工作区。
