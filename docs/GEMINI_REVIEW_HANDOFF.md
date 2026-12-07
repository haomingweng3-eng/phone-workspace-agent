# 交给 Gemini：语指事成第一阶段审查包

交付日期：2026-12-07。阶段名称：执行与文件交付基础版。目标产品仍是手机对话入口、持久工作电脑、任务执行、人工接管与成果物回传；本阶段不代表这个产品已全部完成。

## 先看实际成果

![真实桌面浏览器上传、执行与文件交付](assets/file-delivery-desktop.png)

[手机宽度](assets/file-delivery-mobile.png) · [刷新后恢复](assets/file-delivery-restored.png) · [Linux 桌面控制](assets/orca-vm-control.jpg) · [Linux 浏览器画面](assets/orca-vm-browser-live.png)。截图都来自真实本地运行，不是设计稿。UI 为第三方 OpenMuse 复现；我们尚未完成自有角色和界面改版。

2026-12-07 的最后一轮 UI 实验：真实网页登录已配对测试账号，点击新建与附件入口，调用系统文件选择流程上传随机 UTF-8 文本，填写带联调标记的指令并发送。后端把附件写到 Linux VM，固定工具计划调用现有 `share_file`，SSE 产生文件卡片。刷新网页并重新选择会话后，文件卡片仍可恢复；390×844 页面点击卡片实际触发浏览器下载。

下载为 59 字节，与本轮上传的字节完全相等。SHA-256：`887fb47a78f8f71404a258773e24b267182fa546b3ccb7983e273accce9951d3`。从发送按钮开始到下载、包含截图/刷新/选会话/切换尺寸等测试步骤约 2028 ms；这是一次开发流程观测，不是模型任务速度。页面脚本异常为零。

## 证据对应关系

| 能力 | 当前证据 | 限制 |
| --- | --- | --- |
| 软件聊天入口 | Flutter 网页实际登录、附件选择、输入与发送 | Android 真机未测；未完成自有 UI |
| 任务到文件回传 | UI → HTTP → guest 目录 → 真实工具 → SSE 文件卡片 → UI 下载字节一致 | 固定计划原样回传，未分析内容或生成文档 |
| 会话结果保存 | 刷新后重新选择会话，卡片和文件可用 | 未验证任务执行中的进程崩溃恢复 |
| 基础下载鉴权 | 早一轮 HTTP 实验拒绝无凭据下载 | 未做完整安全审计 |
| VM 桌面操作 | 应用控制接口点击、输入、保存，SSH 回读真实文件 | 测试窗口；未验证真实业务应用与并发接管 |
| VM 浏览器 | Chromium 实际网页导航、标题与清晰实时 PNG 帧 | 测试域名；真实邮箱登录仍未测 |
| 端侧模型 | 没有本轮证据 | 不能把规则或固定计划称为模型泛化 |
| 模型 API | 未调用 | 目前不具备软件内自主理解和规划能力 |

## 必须知道的实现边界

上游 WorkAgentSDK / OpenMuse 固定 revision：`b6185c674266d7d755330583a1297efa284feeb6`，Apache-2.0。不是 Meta Muse 或 Grok Bot 的内部源码。产品研究来源见 `product-architecture-research.md`，官方声明不等于我们完成了性能复现。

本阶段实际运行 FastAPI、SDK Runner/Relay、SQLite 与远程设备程序。没有部署独立租约 Worker、PostgreSQL 集群、多用户 VM 调度或商业凭据服务。它们不能写成已经实现的架构。

`experiments/file_delivery_probe_server.py` 只用于联调，替换模型为固定工具计划。界面回复明确标注未接 API。文件操作通过 `NoSandbox` 直达设备限制的工作目录，guest 命令执行仍关闭。此配置不适合用来宣称支持任意代码运行或已经达到生产隔离。

UI 自动化发现附件弹层可见，但当前 Flutter 可访问性树只暴露遮罩；本轮按真实截图坐标点击 Files，尚未修复可访问性问题。刷新能恢复历史，但不保证自动选回当前会话。源示例欢迎页仍有超出当前固定计划的能力文案，正式展示前需要清理。

## 从哪里开始审代码

1. 本仓库 `experiments/file_delivery_probe_server.py`、`probe_chat_file_delivery.py`、`probe_ui_file_delivery.py`：核对真实链路与固定行为边界。
2. 上游 `examples/showcase/openmuse/server/openmuse/api/chats.py`、`agent.py`、`files.py`：附件复制、`share_file`、文件归属与下载。
3. 上游 `api/control.py`、`resources.py`、SDK `computer/service.py`：远程控制与接管；不要仅凭函数名认定互斥已经实测。
4. 上游 Flutter `lib/state/chat_store.dart`、`pages/home/home_page.dart`、`widgets/notices.dart`：事件流、历史与文件卡片。
5. 本仓库两个 `.patch`：代理假 IP 的显式域名例外、JPEG 编码异常的 PNG 兼容。默认仍拒绝私网；PNG 需带宽测量。

## 本机复现

已有工作目录：`/Users/mima0000/Documents/ChatGPT/手机端侧模型`。

运行前先检查已有 18870/18871 监听进程，避免启动两份。VM 状态用 `limactl list`，必要时启动 `orca-workspace`。guest 的配对、依赖与 X11 启动详见 `vm-control-runtime.md`；不要公开任何账号、token 或 `.openmuse/device.json`。

已有 SDK 目录为 `research-sources/WorkAgentSDK`，在此目录用 `.venv/bin/uvicorn file_delivery_probe_server:app --app-dir ../../agent-vision/experiments --host 127.0.0.1 --port 18870` 启动，配套环境变量见 `chat-file-delivery-probe.md`。注意该 `--app-dir` 应使用本机实际绝对路径，或从当前 SDK 目录使用 `../../agent-vision/experiments`；可先核对路径存在。

网页服务从上游 Flutter app 目录运行 `python3 -m http.server 18871 --bind 127.0.0.1 --directory build/web`。打开 `http://127.0.0.1:18871`。当前仅电脑本机可访问，不能把手机的 localhost 当作电脑地址。

测试网页登录凭据只在本机 `/tmp/orca-ui-probe-login.json`，文件权限 0600，本包不含凭据。这是虚构测试账号，不是用户邮箱账号。本轮通过修改专用 `/tmp/orca-vm-demo/openmuse.db` 中该测试账号的密码哈希准备 UI 登录，正式软件不应采用这种测试准备方式。真实操作仍走原始登录 API。

需要跨机器重现时，先按 `openmuse-local-reproduction.md`、`vm-control-runtime.md` 重建环境并注册/配对测试账号。压缩包没有 VM 磁盘、Python venv 或 Node 依赖，不能解压即视为已经部署。预编译网页可独立启动查看登录页，业务功能需要后端和设备节点。

## 给 Gemini 的审查任务

请像外部架构审查员一样检查本包，优先指出会影响最终产品的缺口，并附文件位置与理由。不要把固定计划误判成模型能力，也不要因为有绿色测试就判断工业成熟。

- 当前最快接入真实模型工具循环的方法是什么？是否能保留既有 UI、事件与设备协议？
- 取消、超时、重连、接管与任务恢复有哪些真实缺口，哪些值得下一轮优先做？
- 文件读写与下载授权、凭据、浏览器例外配置有哪些具体问题？
- 如果只剩一次比赛演示周期，下一条最有价值的真实任务应是什么，为什么？
- 端侧模型如何在手机原生操作中体现可测价值？避免为强调端侧而增加无用推理。
- 前端如何按用户给定的简洁聊天与几何角色改版，同时保持任务状态真实？

建议下一阶段：接入真实 API，在同一条聊天完成“上传资料 → 根据内容生成新文件 → 用户补充修改 → 下载成果”，再接真实测试邮箱草稿或手机原生能力。模型、文档内容正确性和总耗时都单独验收。
