<p align="center">
  <img src="https://github.com/gongyu0918-debug/official-writing-pro-client/releases/download/v1.0.6/afdian-cover-16x9.png" alt="中文公文写作 Pro 云端版" width="100%" />
</p>

<h1 align="center">中文公文写作 Pro（云端版）</h1>

<p align="center">
  <a href="https://github.com/gongyu0918-debug/official-writing-pro-client/releases/tag/v1.0.6"><img src="https://img.shields.io/badge/版本-v1.0.6-2563eb" alt="Version" /></a>
  <a href="https://skillhub.cn/skills/user_f3d82da7/official-writing-pro"><img src="https://img.shields.io/badge/SkillHub-国内直连安装-16a34a" alt="SkillHub" /></a>
  <a href="https://afdian.com/a/dianzhihudie"><img src="https://img.shields.io/badge/爱发电-电纸蝴蝶-946ce6" alt="爱发电" /></a>
  <img src="https://img.shields.io/badge/公文格式-12种常用样式-dc2626" alt="Templates" />
</p>

<p align="center">
  <strong>把需求用大白话发给 AI，云端帮你写稿、审稿、排成标准红头文件，直接给你可编辑的 Word 和发给别人不跑版的 PDF。电脑不用装字体，也不扣你自己的 AI 额度。</strong><br/>
  <sub>本仓库提供云端版轻量客户端（共 4 个文件）；需要本地免费开源版请看 <a href="https://github.com/gongyu0918-debug/chinese-official-writing-skill">chinese-official-writing-skill</a>。</sub>
</p>

---

## 为什么普通 AI 写的公文经常不能直接交？

很多工具只是把格式要求贴给 AI，写出来的稿子看着工整，真拿到单位交差往往容易踩坑：

- **向上级请示经费，写得像在“要挟”**：普通 AI 容易写出“因指标加重，待经费到位后立即整修”，领导看着像在抱怨指标定高了，还带点“不给钱就不干活”的味儿。
- **对外发情况通报，写得像在“甩锅”**：普通 AI 容易顺手写“目前原因尚不清楚，维护尚未开展”，推得太干净，发出去反而容易挨骂。
- **排好的 Word 一发给别人就乱版**：自己电脑缺公文字体，发给同事或打印店打开，标题换行乱了、表格跨页断成两截、落款和页码全跑偏。

Pro 云端版把公文的分寸把关、发前审稿和常见红头排版都放在云端完成，电脑不用装字体或排版软件，拿到的 Word 打开就能接着改，PDF 发给谁打开都不跑版、直接就能打印。

---

## 实际效果一看就懂

### 常见公文样式
单单位红头文件、多单位联合红头、签报呈批单，以及宽表格自动横向分页：

![专业版实拍：单单位红头文件、多单位联合红头、签报呈批单与横向宽表附件](https://github.com/gongyu0918-debug/official-writing-pro-client/releases/download/v1.0.6/demo-pro-capabilities-showcase.png)

### 一份完整的红头请示（第 1 页与第 2 页）
红头、标题、正文、数据表格、落款和页码一次排齐，打开就能打印：

![专业版双页效果：红头请示第1页与第2页](https://github.com/gongyu0918-debug/official-writing-pro-client/releases/download/v1.0.6/demo-gbt9704-qingshi-pro-calibrated.png)

<details>
<summary>点开看这份文件是怎么用一句话让 AI 写的</summary>

> 帮我写一份政务云异地灾备预算调整请示，市大数据中心报市政府办公厅，做成带红头和签发人的正式文件（Word 和 PDF）。原预算 320 万元、拟调增 151 万元，其中存储扩容 82 万、链路改造 41 万、安全加固 28 万，从本年度信息化专项结余调剂，覆盖率从 20% 提到 35%，文号市数请〔2026〕14 号，签发人周明远，抄送市财政局、市审计局。不要写“经费到位才启动”这类话，也不要编没提到的依据。

</details>

### 和开源免费版的首页效果对比

![开源免费版与专业版第1页效果对比](https://github.com/gongyu0918-debug/official-writing-pro-client/releases/download/v1.0.6/demo-free-vs-pro-page1-compare.png)

| 对比项 | 开源免费版（本地运行） | Pro 云端版 |
| --- | --- | --- |
| **是否扣自己的 AI 额度** | 扣你自己的 AI 额度 | 写稿、审稿、排版都在云端跑，不扣你的 AI 额度 |
| **字体与排版效果** | 依赖你电脑里装了哪些字体 | 云端自带全套公文字体，直接出可编辑 Word + 打印不跑版的 PDF |
| **支持的公文格式** | 常规基础排版 | 12 种常见样式（正式红头文件、联合发文、签发人请示、信函、会议纪要、签报单、工作简报、预印红头纸套打等） |
| **表格与审稿** | 基础表格与常规审稿 | 支持复杂合并表格、宽表自动横排、自动核对表格加总、红笔逐句提意见、只改指定字句不乱动全文 |
| **旧文档重新排版** | 不支持 | 把格式乱掉的 Word、TXT 或 PDF 直接重新排成标准公文，并附带修改建议稿 |

---

## 两步装好，怎么用

支持 **Claude Code、Codex、Cursor、OpenClaw、Antigravity、WorkBuddy** 等常用 AI 工具：

1. **安装客户端**
   - **国内直连一键装（推荐）**：打开 [SkillHub 商店](https://skillhub.cn/skills/user_f3d82da7/official-writing-pro) 直接安装。
   - **离线压缩包安装**：前往 [Releases 最新版](https://github.com/gongyu0918-debug/official-writing-pro-client/releases/latest) 下载压缩包，解压放到 AI 工具的 `skills/official-writing-pro/` 文件夹里。
2. **先免费试 1 篇**
   - 装好后直接对 AI 说：**「帮我领取公文写作 Pro 新设备免费体验」**，就能免费完整试 1 篇，包含可编辑 Word 和直接可打印的 PDF。
   - 平时问怎么写、查格式、查剩余次数、重新下载文件、换电脑解绑都不扣次。

**平时怎么提需求**：不用背命令，像发微信一样说清就行——
- **写一份红头文件**：*“帮我写一篇冬季消防排查通知，发各社区和物业，盯紧电动车充电、楼道堆物和用气安全，月底前报台账，做成带红头的 Word 和 PDF，不要自己加罚款条款。”*
- **只改几个数字，别动其他字**：*“只把原稿里的‘预算 380 万元’改成‘350 万元’、‘12 月 20 日’改成‘12 月 28 日’，其他一个字都别改，重新导成 Word 和 PDF。”*
- **交稿前先审一遍**：*“帮我审一下这篇请示初稿，指出语病、前后数字对不上的地方和容易得罪领导的措辞，只提修改建议不要重写全文。”*
- **乱格式旧文档重排**：*“把这份格式乱了的 `原稿.docx` 重新排成正式通知，导成 Word 和 PDF，别改原文内容。”*

---

## 费用说明与 Pro 激活码获取

> 云端模型和排版服务器都需要持续投入成本，系统出错时会自动退回本次次数，不会白扣。

| 方案 | 费用 | 说明 |
| --- | :---: | --- |
| **新设备首次体验** | **¥0** | 免费体验 1 次完整云端写稿、审稿或排版导出 |
| **单篇按次** | **¥1.99**（写稿/审稿）<br/>**¥0.99**（文档重排） | 单篇写审 24 小时内附带 3 次同稿精修和 5 次换样式重导；单篇重排 2 小时内附带 2 次重新调整排版 |
| **30 天月卡（常用推荐）** | **¥9.90** | 60 次通用次数，最多绑 3 台电脑；未激活前不计时，续码自动叠加次数 |
| **WorkBuddy 商店版** | **¥6**（推广期一次性买断） | 在 WorkBuddy 商店内运行，会扣你自己的模型额度 |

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

## 使用提醒

- **涉密文件和未脱敏的内部敏感材料不要上传云端**；敏感内网材料请直接使用本地运行的开源免费版 [chinese-official-writing-skill](https://github.com/gongyu0918-debug/chinese-official-writing-skill)。
- 没提供的文号、金额、日期和姓名不会替你编造，会标成 `【待补：…】` 提醒你自己填。
- 正式报送或公开前，请务必自行核对事实、权责和保密要求。
- 本客户端受 [LICENSE](LICENSE) 协议约束；激活凭据仅保存在你本机 `~/.config/official-writing-pro-cloud/`，权限 `0600`。

---

## 反馈建议

欢迎在 SkillHub 评论区留言，或在 GitHub 提问题和建议：

- **SkillHub 评论区**：[中文公文写作 Pro](https://skillhub.cn/skills/user_f3d82da7/official-writing-pro)
- **GitHub 社区**：[Issues](https://github.com/gongyu0918-debug/official-writing-pro-client/issues)
