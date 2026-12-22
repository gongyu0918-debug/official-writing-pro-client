<p align="center">
  <img src="https://github.com/gongyu0918-debug/official-writing-pro-client/releases/download/v1.0.6/afdian-cover-16x9.png" alt="中文公文写作 Pro — 纯云端国标公文写作与排版" width="100%" />
</p>

<h1 align="center">中文公文写作 Pro（纯云端版）</h1>

<p align="center">
  <a href="https://github.com/gongyu0918-debug/official-writing-pro-client/releases/tag/v1.0.6"><img src="https://img.shields.io/badge/client-v1.0.6-2563eb" alt="Client Version" /></a>
  <a href="https://skillhub.cn/skills/user_f3d82da7/official-writing-pro"><img src="https://img.shields.io/badge/SkillHub-已上架-16a34a" alt="SkillHub" /></a>
  <a href="https://afdian.com/a/dianzhihudie"><img src="https://img.shields.io/badge/爱发电-赞助支持开源-946ce6" alt="爱发电 · 赞助支持开源" /></a>
  <img src="https://img.shields.io/badge/排版标准-GB%2FT%209704%2012套模板-dc2626" alt="GB/T 9704" />
  <img src="https://img.shields.io/badge/本地Token消耗-0-0f172a" alt="Zero Local Token" />
</p>

<p align="center">
  <strong>懂权责 · 通分寸 · 纯云端算力 · 交付可报送的 GB/T 9704 国标红头 Word 与真字体分页 PDF</strong><br/>
  <sub>本仓库存放付费云端服务的官方客户端安装包（4 个轻量文件、零本地依赖）；需要免费本地 MIT 开源版请移步 <a href="https://github.com/gongyu0918-debug/chinese-official-writing-skill">chinese-official-writing-skill</a>。</sub>
</p>

---

## 为什么市面上很多公文工具，写出来的还是“假公文”？

大多数公文写作工具的做法很简单：喂给模型一套格式提示词，照着套出一篇像模像样的稿子。流程看着很顺，但在老笔杆子眼里，写出来的往往只是空壳——**因为它们忽略了权责边界，忽略了藏在公文里的“人情世故”**。

- **向上级请示经费**：普通模型顺手写出 *“因今年上级指标加重，我局经费紧张，待经费到位后立即组织整修”*——事实没错，但上级读起来像在怪指标定高了、甚至拿“不给钱不干活”要挟；
- **向公众发情况通报**：普通模型写出 *“目前尚不清楚事故原因，相关维护工作尚未开展”*——两手一摊推脱责任，极易引爆舆情；
- **交 Word 时串页错版**：本机缺 `方正小标宋简体` / `仿宋_GB2312`，标题折行怪异、表格跨页断裂、多机关红头排版错位、文号落款位置失真。

**中文公文写作 Pro** 把老笔杆子的行文分寸、双轮云端审校与经过视觉精校的 12 套 GB/T 9704 国标排版引擎全部托管在云端，**稿件起草、改写、审校、对账与真字体 PDF 渲染均由云端独立完成，不消耗你本地的大模型 Token**，本机无需安装任何字体、LibreOffice 或第三方依赖。

---

## 实拍成品展示

### 1. 五大典型正式版式实拍（单红头 · 多机关联合红头 · 套红签报 · 宽表附件自动横排）

![专业版实拍：正式单红头、多机关联合红头、套红签报与复杂表格附件横排](https://github.com/gongyu0918-debug/official-writing-pro-client/releases/download/v1.0.6/demo-pro-capabilities-showcase.png)

### 2. 上行红头请示双页精校实拍（35mm 墨迹版头距 · 28 字/行微缩版心 · 落款中轴 · 底置版记）

![专业版双页校准实拍：上行红头请示第1页与第2页表格版记](https://github.com/gongyu0918-debug/official-writing-pro-client/releases/download/v1.0.6/demo-gbt9704-qingshi-pro-calibrated.png)

<details>
<summary>查看本篇实拍对应的自然语言指令示例</summary>

> 帮我写一份政务云异地灾备预算调整请示，市大数据中心报市政府办公厅，导出上行签发人红头 Word 和 PDF。原预算 320 万元、拟调增 151 万元（核心存储扩容 82 万、专网链路改造 41 万、等保安全加固 28 万，拟从本年度信息化专项结余统筹调剂），灾备覆盖率由 20% 提高至 35%，文号市数请〔2026〕14 号，签发人周明远，抄送市财政局、市审计局。不要写“经费到位才启动”这类要挟话，也不要编造未提及的文件依据。

</details>

### 3. 专业版 vs 开源免费版首页版式对比

![开源免费版与专业版第1页实拍对比](https://github.com/gongyu0918-debug/official-writing-pro-client/releases/download/v1.0.6/demo-free-vs-pro-page1-compare.png)

| 能力维度 | 开源免费版（MIT 本地运行） | 中文公文写作 Pro（纯云端版） |
| --- | --- | --- |
| **本地大模型 Token 消耗** | 消耗你自己的模型额度 | **稿件产出 0 本地 Token 消耗**（纯云端算力） |
| **本机环境与字体依赖** | 需本机字体/环境才能精准预览 | **零本地依赖**，云端完整国标字库直接交付 Word + 真字体分页 PDF |
| **国标模板覆盖** | 常规单页/基础红头 | **12 套精校国标模板**：单/多机关联合红头、上行签发人、党政红星、信函、会议纪要、套打预印纸、抄告单、命令、套红签报呈批单、工作简报、无红头 |
| **复杂表格与宽表排版** | 常规表格 | 支持**合并单元格、双层表头、三线表、键值申请表、宽表附件自动横排**与算术自动加总校验 |
| **审校与精改能力** | 基础起草与审校 | **双轮云端自审** + 接稿人红笔预审 + **局部精确替换（其余逐字零漂移）** + 素材底稿双向数据对账 |
| **既有乱格式文档洗版** | 不支持 | 上传乱格式 `.docx` / `.txt` / `.pdf` 一键国标洗版，交付成品 Word + 真字体 PDF + 原生批注体检稿 |
| **规则与模板更新** | 需手动升级本地 Skill | **云端实时热更新**，客户端装一次长期免折腾 |

---

## 五大核心能力（一句话用大白话就能驱动）

不用背任何命令，装好客户端后直接用自然语言跟你的 AI 助手说即可：

1. **公文起草与 12 套国标模板导出**
   > *“帮我写一篇冬季消防排查通知，发给各社区和物业公司，导出标准红头通知 Word 和 PDF。需求是盯紧电动车违规充电、楼道堆物和餐饮用气三件事，月底前报台账。不要自己加罚款条款，不要写长篇动员套话。”*
2. **改稿降 AI 味与局部精确替换**
   > *“只把下面原稿里的‘预算380万元’改成‘预算350万元’、‘12月20日’改成‘12月28日’，其余逐字保留一个字都不要改，按红头通知导出 Word 和 PDF。”*
3. **接稿人红笔预审与双向数据对账（只出意见不擅改原文）**
   > *“用上级和财政审稿人的红笔视角审一下这份请示初稿，重点查权责越界、数字加总矛盾和找骂措辞，只列问题与替代句式，不要重写全文。”*
4. **乱格式文档一键国标洗版**
   > *“把当前目录的 `原稿.docx` 按 GB/T 9704 国标洗成正式通知 Word、真字体 PDF 和带批注的体检稿，不要删改业务事实。”*
5. **纯文本定稿一键套版**
   > *“把这份 `定稿.txt` 套用上行签发人红头模板导出 Word 和 PDF，发文机关青岚市数据局，文号青数请〔2026〕19号，签发人周明远。”*

---

## 安装与开始使用

支持 **Claude Code、Codex、Cursor、OpenClaw、Antigravity、WorkBuddy** 等支持 Agent Skill 的主流客户端：

1. **获取客户端（任选一种）**：
   - **SkillHub 技能商店国内直连一键安装（推荐）**：[https://skillhub.cn/skills/user_f3d82da7/official-writing-pro](https://skillhub.cn/skills/user_f3d82da7/official-writing-pro)
   - **GitHub 离线安装包**：前往 [Releases 最新版](https://github.com/gongyu0918-debug/official-writing-pro-client/releases/latest) 下载 `official-writing-pro-payskill-v1.0.6.zip`，解压放入你 Agent 的 `skills/official-writing-pro/` 目录。
2. **先免费试 1 次（0 元验货）**：
   - 装好后直接对 AI 说：**「帮我领取公文写作 Pro 新设备免费体验」**，即可免费实测 1 次完整云端起草/审校与国标 Word + 真字体 PDF 导出。
   - 问怎么写、捋需求、查最新价目模板、查剩余次数、断线补领文件和换电脑解绑全部 **0 消耗**。

---

## 透明计费与获取方式

> 因为需要大量真实公文语料校准、持续视觉精校迭代以及纯云端模型与排版算力投入，专业版采用明码付费以平摊开发与服务器成本；执行异常自动退回本次额度，绝不白扣次。

| 方案 | 费用 | 权益说明 | 适用人群 |
| --- | :---: | --- | --- |
| **新设备首单体验** | **¥0** | 免费体验 1 次完整云端写审或国标排版导出 | 首次验货试成色 |
| **按次单篇办结** | **¥1.99**（写审）<br/>**¥0.99**（洗版） | 单篇写审 24 小时内附赠 **3 次同稿精修/红笔审校 + 5 次换模板改文号重导**；单篇洗版 2 小时内附赠 **2 次同文件调参重洗** | 偶尔应急办 1 篇急件（通过 `alipay-bot` 完成支付宝付款） |
| **30 天通用月卡（推荐）** | **¥9.90** | **60 次**通用额度（折合 ¥0.165/次），限绑 **3 台设备**；有效期内静默调用免反复扫码，未到期续购次数自动叠加（各笔独立按 30 天算有效期、优先消耗先到期批次） | 常写公文与材料的文字工作者 |
| **WorkBuddy 商店上架版** | **¥6**<br/>（推广期一次性买断） | 一次性买断长期使用；由 WorkBuddy 商店自助托管运行，**非零 Token 消耗，仍会消耗你的模型额度** | WorkBuddy 平台用户 |

- **对话内直付（`alipay-bot` 支付宝官方 AI 支付）**：按次单篇办结与开通 30 天月卡均通过支付宝官方 **`alipay-bot`**（配合支付宝 `alipay-payment-skill` / HTTP 402 协议）在对话内直接结算。无论使用 SkillHub 还是 Claude Code / Codex / Cursor / OpenClaw / Antigravity 等宿主，本机安装并完成 `alipay-bot` 授权后，对话内直接说 *“开通公文写作 Pro 月卡”* 或 *“这篇按次付款”* 即可发起支付宝结算，确认完成后自动激活本地通行证。
- **WorkBuddy 商店上架版（一次性买断，推广期 6 元）**：前往 [WorkBuddy 商店 · 中文公文写作专业版](https://www.workbuddy.cn/share/asset?shareCode=P6htOumPguAcTUxFBkHF0y&sig=pHEnXmXt4NYWHRgR) 购买安装；需注意该版本由 WorkBuddy 商店自助托管运行，**不是零 Token 消耗，仍会消耗你自身的模型额度**。

---

## 赞助开源创作（爱发电）

《中文公文写作》开源项目长期持续免费维护。如果你认可这个项目、愿意支持作者继续投入规则打磨与开源更新，欢迎前往 [爱发电 · 电纸蝴蝶主页](https://afdian.com/a/dianzhihudie)（或在爱发电站内搜索昵称 **`电纸蝴蝶`**）进行赞助。

- **赞助答谢**：爱发电赞助属于对开源创作的自愿支持，并非商品购买；作为作者的心意答谢，选择 9.90 元赞助方案的朋友，系统将通过爱发电私信**自动赠送一枚** `OWP-...` Pro 云端月卡激活码（30 天 / 60 次通用额度，限绑 3 台电脑，未激活前不开始计时；再次赞助获赠的新码可自动叠加次数）。
- **获赠激活码使用方法**：装好客户端后，直接对 AI 说 *“帮我激活公文写作 Pro 激活码 OWP-...”* 即可使用。

---

## 安全与使用边界

- **涉密文件及未经脱敏的敏感内部材料严禁上传公网云端**；涉及敏感内网材料请选用本地运行的开源免费版 [chinese-official-writing-skill](https://github.com/gongyu0918-debug/chinese-official-writing-skill)。
- 外发公开稿请注明“对外公开稿”以触发自动脱敏核查；未提供的文号、金额、日期与姓名绝不编造，统一以 `【待补：…】` 标出。
- 正式报送或公开前，请务必由使用方自行完成事实、权责、合规与保密终审。
- 本客户端软件与说明受 [LICENSE](LICENSE) 专有协议约束；用户通行证仅存于本机 `~/.config/official-writing-pro-cloud/`（权限 `0600`）。

---

## 使用反馈

欢迎在 SkillHub 评论区分享使用体验和改进建议，也欢迎在本仓库提交问题：

- **SkillHub 评论区**：[中文公文写作 Pro](https://skillhub.cn/skills/user_f3d82da7/official-writing-pro)
- **GitHub 社区**：[Issues](https://github.com/gongyu0918-debug/official-writing-pro-client/issues)

