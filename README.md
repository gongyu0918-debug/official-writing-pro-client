<p align="center">
  <img src="https://github.com/gongyu0918-debug/official-writing-pro-client/releases/download/v1.0.6/afdian-cover-16x9.png" alt="中文公文写作 Pro 云端版" width="100%" />
</p>

<h1 align="center">中文公文写作 Pro（云端版）</h1>

<p align="center">
  <a href="https://github.com/gongyu0918-debug/official-writing-pro-client/releases/tag/v1.0.6"><img src="https://img.shields.io/badge/版本-v1.0.6-2563eb" alt="Version" /></a>
  <a href="https://skillhub.cn/skills/user_f3d82da7/official-writing-pro"><img src="https://img.shields.io/badge/SkillHub-国内直连安装-16a34a" alt="SkillHub" /></a>
  <a href="https://afdian.com/a/dianzhihudie"><img src="https://img.shields.io/badge/爱发电-电纸蝴蝶-946ce6" alt="爱发电" /></a>
  <img src="https://img.shields.io/badge/红头模板-12套常用版式-dc2626" alt="Templates" />
</p>

<p align="center">
  <strong>懂分寸、好排版，写稿审稿和红头 Word / PDF 都在云端完成，不花你自己的 AI 额度，电脑也不用装字体。</strong><br/>
  <sub>本仓库存放云端版的轻量客户端（共 4 个文件）；需要本地免费开源版请看 <a href="https://github.com/gongyu0918-debug/chinese-official-writing-skill">chinese-official-writing-skill</a>。</sub>
</p>

---

## 为什么不只套格式模板？

很多公文工具只是把格式规则贴给 AI，写出来的稿子看着工整，真拿到单位用往往容易踩坑：

- **向上级请示经费**：普通 AI 容易写出“因今年指标加重，待经费到位后立即组织整修”，上级看着像在抱怨指标定高了，还带点“不给钱就不干活”的味儿。
- **对外发情况通报**：普通 AI 容易顺手写“目前原因尚不清楚，维护尚未开展”，推得太干净，公开出去反而容易挨骂。
- **电脑导出 Word 串页错版**：本机缺公文字体，标题换行奇怪、表格跨页断掉、红头和落款位置跑偏。

Pro 云端版把老笔杆子的行文分寸、多轮审稿和 12 套常用公文排版都放在云端完成，发完需求就能拿到可修改的 Word 和不串页的 PDF，电脑上不用装字体或排版软件，也不消耗你自己的 AI 额度。

---

## 真实导出效果

### 常用版式一览
正式单红头、多单位联合红头、套红签报单，以及宽表格自动横排分页：

![专业版实拍：正式单红头、多单位联合红头、套红签报单与横向宽表附件](https://github.com/gongyu0918-debug/official-writing-pro-client/releases/download/v1.0.6/demo-pro-capabilities-showcase.png)

### 红头请示双页效果
标准红头、正文字距行距、多列数据表、落款对齐和底部版记一次排齐：

![专业版双页效果：上行红头请示第1页与第2页表格版记](https://github.com/gongyu0918-debug/official-writing-pro-client/releases/download/v1.0.6/demo-gbt9704-qingshi-pro-calibrated.png)

<details>
<summary>查看这份示例怎么对 AI 说的</summary>

> 帮我写一份政务云异地灾备预算调整请示，市大数据中心报市政府办公厅，导出带红头和签发人的 Word 和 PDF。原预算 320 万元、拟调增 151 万元，其中存储扩容 82 万、链路改造 41 万、安全加固 28 万，从本年度信息化专项结余调剂，覆盖率从 20% 提到 35%，文号市数请〔2026〕14 号，签发人周明远，抄送市财政局、市审计局。不要写“经费到位才启动”这类话，也不要编没提到的依据。

</details>

### 和开源免费版的首页对比

![开源免费版与专业版第1页实拍对比](https://github.com/gongyu0918-debug/official-writing-pro-client/releases/download/v1.0.6/demo-free-vs-pro-page1-compare.png)

| 区别 | 开源免费版（本地运行） | Pro 云端版 |
| --- | --- | --- |
| **额度消耗** | 用你自己的 AI 额度 | 写稿审稿和排版都在云端跑，不占你自己的额度 |
| **字体与排版** | 依赖电脑本地字体 | 云端自带公文字库，直接给可编辑 Word + 不串页 PDF |
| **版式数量** | 常规单页与基础红头 | 12 套常用版式：单红头、联合红头、签发人红头、党政红星、信函、纪要、预印纸套打、抄告单、命令、套红签报单、工作简报、无红头 |
| **复杂表格** | 常规表格 | 支持合并单元格、多层表头、三线表、宽表自动横排，并自动核对加总数字 |
| **改稿与审稿** | 基础起草和审稿 | 云端多轮自查、红笔批注审稿、指定字句精准修改（其余一字不动）、对照底稿核对数字 |
| **旧文档整理** | 不支持 | 把格式混乱的 `.docx` / `.txt` / `.pdf` 直接重新排成规范 Word、PDF 和批注稿 |

---

## 安装与日常怎么用

支持 **Claude Code、Codex、Cursor、OpenClaw、Antigravity、WorkBuddy** 等常用 AI 工具，两步就能用上：

1. **安装客户端**
   - **国内直连一键装（推荐）**：打开 [SkillHub 商店](https://skillhub.cn/skills/user_f3d82da7/official-writing-pro) 直接安装。
   - **离线压缩包安装**：前往 [Releases 最新版](https://github.com/gongyu0918-debug/official-writing-pro-client/releases/latest) 下载压缩包，解压放到 AI 工具的 `skills/official-writing-pro/` 文件夹里。
2. **先免费试 1 次**
   - 装好后直接对 AI 说：**「帮我领取公文写作 Pro 新设备免费体验」**，就能免费试写或试审 1 篇，包含红头 Word 和 PDF。
   - 平时问怎么写、查模板、查剩余次数、重下文件和换电脑解绑都不扣次。

**平时怎么开口**：不用背命令，像发微信一样说清需求就行——
- **写公文**：*“帮我写一篇冬季消防排查通知，发各社区和物业，盯紧电动车充电、楼道堆物和用气安全，月底前报台账，导出红头 Word 和 PDF，不要自己加罚款条款。”*
- **只改几处字句**：*“只把原稿里的‘预算 380 万元’改成‘350 万元’、‘12 月 20 日’改成‘12 月 28 日’，其他一个字都别动，重新导出红头 Word 和 PDF。”*
- **发前审稿**：*“帮我审一下这篇请示初稿，指出语病、数字矛盾和容易得罪人的措辞，只提修改建议不要重写全文。”*
- **整理旧文档**：*“把这份乱格式的 `原稿.docx` 按正式通知格式重新排版，导出 Word 和 PDF，不要改原文内容。”*

---

## 额度说明与 Pro 激活码获取

> 云端模型和排版服务器都需要持续投入成本，出现异常时系统会自动退回本次次数，不会白扣。

| 方案 | 费用 | 说明 |
| --- | :---: | --- |
| **新设备首次体验** | **¥0** | 免费体验 1 次完整云端写稿、审稿或排版导出 |
| **单篇按次** | **¥1.99**（写稿/审稿）<br/>**¥0.99**（文档重排） | 单篇写审 24 小时内附带 3 次同稿精修和 5 次换版式重导；单篇重排 2 小时内附带 2 次调参重排 |
| **30 天月卡（常用推荐）** | **¥9.90** | 60 次通用次数，最多绑 3 台电脑；未激活前不计时，续码自动叠加次数 |
| **WorkBuddy 商店版** | **¥6**（推广期一次性买断） | 在 WorkBuddy 商店内运行，会消耗你自己的模型额度 |

### 获取 Pro 激活码与开通方式

- **方式一：爱发电获取月卡激活码（最省事）**
  前往 [爱发电 · 电纸蝴蝶](https://afdian.com/a/dianzhihudie) 选择 9.90 元月卡档位，站内私信会自动发来一枚 `OWP-...` 激活码（30 天 / 60 次，最多绑 3 台电脑，未激活不计时，续码自动叠加）。装好客户端后，直接对 AI 说 **「帮我激活公文写作 Pro 激活码 OWP-...」** 就能用。
- **方式二：对话内支付宝直付（`alipay-bot`）**
  本机已安装并授权支付宝官方 `alipay-bot` 的用户，可在对话内直接说 **「开通公文写作 Pro 月卡」** 或 **「这篇按次付款」** 完成结算并自动绑定。
- **方式三：WorkBuddy 商店版**
  前往 [WorkBuddy 商店 · 中文公文写作专业版](https://www.workbuddy.cn/share/asset?shareCode=P6htOumPguAcTUxFBkHF0y&sig=pHEnXmXt4NYWHRgR) 安装使用（推广期 6 元一次性买断，需注意该版本消耗你自身的模型额度）。

---

## 爱发电赞助

如果你也在用开源免费版《中文公文写作》，觉得这个项目帮到了你，欢迎在 [爱发电](https://afdian.com/a/dianzhihudie) 赞助支持作者持续维护更新。

---

## 安全提醒

- **涉密文件和未脱敏的内部敏感材料不要上传云端**；敏感内网材料请直接使用本地运行的开源免费版 [chinese-official-writing-skill](https://github.com/gongyu0918-debug/chinese-official-writing-skill)。
- 没提供的文号、金额、日期和姓名不会替你编造，会标成 `【待补：…】` 提醒你自己填。
- 正式报送或公开前，请务必自行核对事实、权责和保密要求。
- 本客户端受 [LICENSE](LICENSE) 协议约束；激活凭据仅保存在你本机 `~/.config/official-writing-pro-cloud/`，权限 `0600`。

---

## 使用反馈

欢迎在 SkillHub 评论区留言，或在 GitHub 提问题和建议：

- **SkillHub 评论区**：[中文公文写作 Pro](https://skillhub.cn/skills/user_f3d82da7/official-writing-pro)
- **GitHub 社区**：[Issues](https://github.com/gongyu0918-debug/official-writing-pro-client/issues)
