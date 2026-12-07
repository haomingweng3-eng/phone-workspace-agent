# 语指事成：手机与电脑协同的个人 AI 助手

我们正在探索一款以对话为入口的 Android 助手。用户可以用文字提出目标、分享手机里的内容，助手选择手机系统能力或持续运行的电脑工作区处理任务，再把进度和结果带回对话。

产品体验参考 Grok Bot 和 Muse。项目仍处于研发阶段，本仓库用于交流产品构想、技术方案与验证计划。

**第二阶段成果：[Gemini 审查交接](docs/GEMINI_REVIEW_HANDOFF.md)**。已经跑通“上传两份材料 → 生成清单和邮件草稿 → 继续修改并另存 → 下载”，以及刷新后继续等待、取消任务、手机触控布局接管真实电脑。当前由开发助手逐轮规划，执行与文件都是真实的，尚未接独立模型 API。

## 产品定位

手机里有一个像普通 AI 聊天软件一样简洁的助手，背后同时有手机操作能力和一台能持续工作的电脑。

例如，用户说“把老师发的实验通知整理好，生成准备清单，再写一封邮件草稿”，助手需要理解上下文，选择手机或电脑执行，在对话里展示进度，最后交付文档和草稿。遇到登录、验证码或需要检查的内容时，用户可以接管。

## 借鉴的成熟产品

### Grok Bot

- 云端电脑持续保存文件和浏览器登录状态，可浏览网页、运行命令和处理文件。
- 可以连接邮箱、Notion、Slack 等服务，也能通过浏览器操作网站。
- 关闭手机或电脑应用后，云端任务继续执行。
- 用户可以在手机上查看电脑画面，在密码或验证码等环节接管，再把控制权交还给 Bot。
- 支持不同职责的 Bot、定时任务和协作，也支持在授权范围内调用手机或用户自己的电脑能力。

来源：[电脑与应用说明](https://docs.grok.com/grok-bot/computer-and-apps)，[移动端说明](https://docs.grok.com/grok-bot/mobile)。

### Muse

- 官方介绍中，每位用户拥有独立的 Secure VM 和浏览器，处理用户授权的跨应用任务。
- 支持邮件、旅行安排和长期目标计划，能够记住用户偏好，用户可以要求它忘记特定信息。
- 用户选择连接的应用和访问权限。官方说明中，发送邮件和购买等敏感操作需要确认。
- 提供操作记录，官方还介绍了独立安全组件与凭据保护机制。

来源：[Meta Muse 官方介绍](https://about.fb.com/news/2026/09/introducing-muse-personal-ai-agent/)。

## 流畅度是核心要求

不少开源项目展示了电脑或手机自动操作，但真实任务可能存在等待长、反复截图和点击、登录中断或失败恢复困难等问题。我们不会仅凭项目介绍判断它好用。

选型时要在同一设备、网络与任务条件下，记录用户发出指令到结果可用的完整耗时、成功率、操作步骤、模型调用次数和失败原因。对比原生接口、服务连接器、浏览器操作与 GUI 操作，并分别记录首次执行和重复任务的表现。数值只使用实际测量结果。

## 我们希望用户能够做什么

- 从其他应用分享通知，让助手提取时间、地点和事项，经用户确认后写入日历。
- 用手机交代整理资料、生成文档等长任务，离开应用后仍可查看进度并收到结果。
- 在用户授权的电脑工作区中保持浏览器登录，让助手操作网页、准备邮件草稿，并在需要时由用户接管。
- 在简洁的聊天界面里查看任务、文件和待确认操作。

## 架构构想

```text
Android 对话、分享与文件入口
        ↓
任务理解与编排
   ├─ 手机原生 API / Intent
   ├─ 已授权的手机界面操作
   └─ 持久电脑工作区
        ├─ 浏览器会话与人工登录
        ├─ 网页与文档任务
        ├─ 屏幕查看与用户接管
        └─ 文件和结果回传
```

端侧能力优先处理可本地完成的意图识别、信息提取和手机操作。复杂推理可以接入模型 API，长任务交给工作区。原生系统接口优先，界面操作用于没有合适接口的场景。需要外部发送的操作由用户检查和确认。

## 计划中的演示

分享一条课程通知 → 手机提取日程并确认写入日历 → 工作区根据通知生成准备文档 → 手机收到完成通知 → 在测试邮箱准备邮件草稿 → 用户检查并发送。

## 当前状态

当前运行Flutter对话界面、FastAPI、Runner/Relay、SQLite与本地Lima Linux执行节点。原生文档工具与工作区开关已经进入正式工具层，界面有原创几何头像、会话摘要、文件卡片和接管入口。最新路线继续使用本机Mac＋Lima，不租云主机；Lima SRT Shell审批与ZIP交付已实测，日历审批与ICS由协作方实现并纳入源码。实体手机、独立API规划和真实邮箱服务仍待验收；原Android端侧模型原型尚未与新界面统一。

## 技术依据与验证

- [本机版完整场景：记忆、联网、图表、日历与后台提醒](docs/local-product-demo.md)
- [成熟产品完整体验与项目差距（Muse / Grok Bot）](docs/mature-product-experience-audit.md)
- [现成组件核查：MCP、邮件、记忆与下一条演示主线](docs/component-reuse-audit.md)
- [Shell审批到ZIP交付实测](docs/shell-approval.md)
- [云虚拟机一键部署指南（Ubuntu + Caddy HTTPS + SRT 沙盒）](docs/cloud-vm-deployment.md)
- [退出、重启、页面自动重连与任务续接](docs/restart-recovery.md)

- [真实网页到文档任务及浏览器接管修复](docs/browser-handoff-and-research.md)

- [前端方向：简洁对话、手机布局与几何角色](docs/frontend-design-direction.md)
- [虚拟机控制链路、实测结果与模型 API 边界](docs/vm-control-runtime.md)
- [聊天附件到 Linux 工作区再交付文件的真实联调](docs/chat-file-delivery-probe.md)
- [单用户 Demo 的源码选型与复现入口](docs/single-user-code-selection.md)
- [本机与虚拟机部署决策及真实测试](docs/workspace-deployment-decision.md)
- [OpenMuse 客户端与工作区的本机复现步骤](docs/openmuse-local-reproduction.md)
- [Muse 与 Grok Bot 实现研究及 Demo 工程架构](docs/product-architecture-research.md)
- [详细技术方案与实验计划](docs/technical-plan.md)
- [Google FunctionGemma 文档](https://ai.google.dev/gemma/docs/functiongemma)
- [Android 日历接口](https://developer.android.com/identity/providers/calendar-provider)
- [AndroidWorld 论文](https://arxiv.org/abs/2405.14573)
- [MobileUse 论文](https://arxiv.org/abs/2507.16853)
- [MobileWorld 论文](https://aclanthology.org/2026.acl-long.278/)

欢迎通过 Issue 讨论需求、技术选择和实验设计。
