# 单用户 Demo 的源码选型

本轮已下载并阅读两个候选的实现。当前先复现一个人能正常使用的完整软件。可靠性要求覆盖消息保存、登录保持、后台执行和人工接管，部署规模为一个用户、一台电脑和一个后端进程。

## 当前首选

首个复现候选调整为 WorkAgentSDK 仓库内的 OpenMuse 示例。它提供 Flutter 客户端、FastAPI 后端和本机/远程设备程序，能减少自行拼接界面、流式事件和接管协议的工作。它是第三方开源项目，与 Meta Muse 的内部代码来源不同。此选择来自源码检查，速度和成功率尚未测量。

检查版本 `b6185c674266d7d755330583a1297efa284feeb6`，仓库许可证为 Apache-2.0。

| 能力 | 已检查源码 |
| --- | --- |
| 手机对话界面 | `examples/showcase/openmuse/app/lib/pages/home/home_page.dart` |
| 手机接管界面 | `examples/showcase/openmuse/app/lib/pages/remote/take_control_page.dart` |
| 服务启动、Runner、数据目录 | `examples/showcase/openmuse/server/main.py` |
| 模型和工具装配 | `examples/showcase/openmuse/server/openmuse/agent.py` |
| 登录和任务记录 | `examples/showcase/openmuse/server/openmuse/db.py` |
| 实时画面、输入与控制权 | `examples/showcase/openmuse/server/openmuse/api/control.py` |
| 浏览器配置生命周期 | `work_agent_sdk/browser/driver/contexts.py` |
| 本机或 Docker 工作设备 | `examples/showcase/openmuse/device/start-device.sh` |

[固定版本代码入口](https://github.com/nativefunc/WorkAgentSDK/tree/b6185c674266d7d755330583a1297efa284feeb6/examples/showcase/openmuse)

## 可以如何调用

客户端通过 API 发送消息、读取事件和提交审批。后端使用 `Runner` 管理 Agent 和 Session，`session.send()` 提交工作，`session.events()` 获取事件，`session.pending()` 读取待处理请求，`session.answer()` 提交用户回答。浏览器与电脑分别通过 `BrowserUse` 和 `ComputerUse` 提供工具。

`/api/control` WebSocket 在源码中检查用户身份和对话归属，然后推送画面并接收输入。电脑模式调用 `take_control` 和 `release_control`。浏览器模式的控制权与 Agent 输入互斥仍需要追踪底层实现并实测，不能仅凭页面按钮认定可靠。

模型支持 Qwen 与 OpenAICompatible 路径。兼容接口配置当前沿用 `DASHSCOPE_API_KEY` 变量命名，接入其他供应商时需要核对 base URL、工具调用和图片消息支持。代码存在模型适配层不代表任意模型都能稳定执行。

## 实现中已确认的限制

- 服务启动时 `db.interrupt_running()` 把运行中的应用任务标记为 interrupted。这个行为只能证明中断被记录，无法证明任务自动续跑。
- 原始应用 CORS 配置为通配来源。单用户局域网部署也需要限制实际客户端访问和验证鉴权，部署前修改。
- 图片传输采用受尺寸和帧率限制的截图，真实交互延迟需要测量。
- 持久浏览器的 profile 配置与人工登录跨任务保持需要端到端验证。
- macOS 桌面操作依赖系统授权。先验证独立浏览器操作，再测试必要的桌面能力。

## OpenBot 的用途

检查版本 `f0aa85c3bd0d2335f41681effa9dbe7b21e45a2c`，许可证 MIT。

已阅读 `packages/core/src/server.ts`、`packages/core/src/db.ts` 和部署说明。它使用 Node 服务、WebSocket、SQLite、Tauri 客户端及沙箱后端。SQLite 中包含对话、消息、审批和任务相关状态。可以参考其连续对话、模型网关和 VNC 界面。

仓库 README 要求其 Mac 上的 Firecracker 路径使用 M3 或更新机器。当前 M2 可以使用其本机模式，但这个限制降低了它作为我们第一复现对象的优先级。

[固定版本代码入口](https://github.com/jccrump/openbot/tree/f0aa85c3bd0d2335f41681effa9dbe7b21e45a2c)

## 第一轮验收

运行 OpenMuse 后端与客户端，接入模型 API，完成公开网页资料整理与真实文件交付。随后用测试账号验证人工登录、保持会话、第二个任务、画面查看和接管。测试期间关闭客户端，检查任务是否完成。再重启后端，检查历史、文件和中断任务的真实状态。

每次记录输入到可用结果的完整耗时、成功与失败、模型调用和人工介入。测试通过后决定直接改造 Flutter 客户端，或让现有 Kotlin 客户端接同一后端。当前两种客户端接入成本尚未比较。

## 本机复现记录 · 2026-12-07

在 M2 Mac 的独立 Python 3.14 虚拟环境中安装 SDK 与 OpenMuse 服务依赖成功。启动 FastAPI 后端并通过真实 HTTP 验证：健康检查 200、注册 200、创建对话 200、对话列表 200、未授权读取对话 401。服务正常关闭后直接查询 SQLite，用户与对话各保留一条。此检查证明基本启动、API 和落盘，不覆盖重启后的执行恢复。

使用的是自动生成的本地测试账号，凭据未发布。测试进程已正常关闭。设备接口报告未配对、离线，Flutter 工具当前不可用，模型任务及浏览器接管未测试。下一项真实实验为连接本机浏览器节点并接入模型，执行网页到文件的任务。

## 浏览器接口实测

通过 SDK 直接控制本机 Chrome，在本地 HTTP 测试网页完成 `navigate`、`get_page_text`、`read_page`、`form_input`、`user_input`、`screenshot` 和 `watch`。输入框真实出现 `hello from SDK`，按钮由 Save 变为 Saved，随后从实时画面接口获取 JPEG 帧。

第一次运行从打开浏览器到截图约 5.98 秒。第二次加入输入和点击后的同段流程约 1.07 秒。这是两次开发探测，计时范围不同，不能当作性能对照或正式延迟指标。测试没有调用模型，也没有经过手机网络或 WebSocket 接管页面。

复现脚本见 `experiments/probe_workagent_browser.py`。在固定版本 WorkAgentSDK 源码根目录，使用已安装 SDK 和 Playwright 的虚拟环境运行 `PYTHONPATH=. .venv/bin/python <脚本绝对路径>`。脚本使用独立临时数据目录和本地网页，默认 Chrome 路径适用于当前 macOS。测试账号登录保持、模型自主操作、手机点击到画面更新的完整耗时仍待实测。

## 接管接口与持久状态实测

使用 FastAPI TestClient 在应用生命周期内注册测试账号、创建对话，并以 Bearer token 连接 `/api/control` 浏览器 WebSocket。收到了真实 Chrome 的画面元数据和 2158 字节 JPEG，错误动作返回明确错误，done 正常结束。此实验经过应用路由和鉴权，但使用进程内客户端，页面为 about:blank，尚未覆盖真实手机网络、坐标输入及并发接管。

本地测试服务设置持久 Cookie 后，关闭 Session 与 Runner，再使用同一 profile 启动新 Runner，测试页面回读 authenticated。初次自动选择浏览器遇到页面超时，指定本机 Chrome 可执行路径后通过。后续部署应固定浏览器版本和路径，并重复测试启动可靠性。测试 Cookie 属于本地虚构账号，不能替代真实邮箱登录证据。

脚本为 `experiments/probe_openmuse_control.py` 与 `experiments/probe_workagent_persistence.py`。运行位置为 SDK 源码根目录，使用其 `.venv` 和 `PYTHONPATH=.`。持久状态脚本会在 SDK 的本机浏览器目录下创建独立 probe 配置。

此前环境未配置所检查的 DashScope、OpenAI、Anthropic、DeepSeek API Key。后续已初始化 Flutter 3.50.2 / Dart 3.14.2 并安装客户端依赖；静态分析报告 34 项弃用 info，退出码 1。真实模型规划任务尚未执行。最新测试与部署选择见 [工作区部署决策](workspace-deployment-decision.md)。
