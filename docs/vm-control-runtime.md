# 虚拟机控制：第一条真实链路

实测日期：2026-12-07。开发阶段由当前对话中的助手查看画面、编排测试动作，通过开发工具执行；应用自己的模型 API 尚未接入。这是执行层验证，不能称为自主 Agent 整体成功率测试。

## 当前真实环境与链路

- Lima 2.3.0，macOS M2 上使用 VZ，Linux 为 Ubuntu 26.04.1 LTS / aarch64。
- 虚拟机名 `orca-workspace`，2 核、2 GiB 内存、12 GiB 虚拟磁盘，不挂载宿主主目录，也不需要嵌套虚拟化。
- Linux 内运行 Xvfb、Openbox 与自建 Tk 测试窗口；画面尺寸 1024×768。
- Mac 上运行 OpenMuse FastAPI，使用 device 模式。虚拟机中的 WorkAgentSDK 设备程序完成配对并主动连接后端。
- 实际输入路径：鉴权 `/api/control?target=computer` WebSocket → SDK 的远程设备连接 → Linux X11 输入 → GUI 保存文件。实际画面沿相反路径返回。
- 测试账号、配对凭据在本地私有文件中保存，不放入仓库；宿主测试会话文件权限为 0600。

第一轮设备状态为 `online=true, os=linux, screen=true, browser=false`。后续已启用虚拟机浏览器，当前为 `browser=true`，见下文追加记录；宿主 Chrome 与 Linux 浏览器实测分别记录。

## 已跑通的真实操作

先启动测试窗口，再通过应用控制接口获取画面。根据实际画面选择坐标，点击输入框、输入测试文字、点击 Save note，最后用 SSH 读取虚拟机磁盘中的 `~/orca-workspace/fixture-note.txt`。

第一轮三条输入事件，回读内容完全一致。从建立控制连接到动作执行、文件回读与结果画面收集约 4089 ms。初次单独查看画面的连接到首帧约 154 ms。

后续增加键盘选区替换与旧结果检查。Tk/Linux 中 Ctrl+A 的行为没有达到预期的全选，实际回读发现新旧文本拼接，测试明确失败；改用 Home、Shift+End 选区后重新执行，回读 `Orca VM keyboard replacement verified`，流程约 1743 ms。脚本要求使用新的预期文字，避免旧文件造成假成功。

这些是少量开发观测，任务范围不同，不构成性能对照；计时不包含创建/启动 VM、安装依赖、模型等待、手机操作或真实业务流程。测试窗口是实验夹具，不是邮件客户端或已完成的产品场景。

![经过应用控制接口操作的真实 Linux 测试窗口](assets/orca-vm-control.jpg)

## 为什么不能只靠换一个模型

官方 [GPT-6.1 Terra 模型说明](https://developers.openai.com/api/docs/models/gpt-6.1-terra) 列出视觉推理与 Computer use 能力，并标注支持 Computer use。它可作为后续候选，但尚未实测本项目账号权限、工具兼容性、延迟和任务成功率。

模型负责根据目标与观察选择动作；执行器负责把动作落实到环境、返回画面或结构化结果，并核对结果。官方 Computer use 文档支持代码执行式集成，也支持结构化动作：执行动作后返回截图，保留环境以继续任务；动作可按顺序成组执行。[官方集成机制](https://developers.openai.com/api/docs/guides/tools-computer-use)。

因此我们的执行优先级仍是文件/服务接口、结构化浏览器操作，然后才是桌面点击。对页面变化明确的一小组动作合并执行，结果回读后再决定下一组；页面未知、发生异常或需要用户输入时重新观察。批量执行不是盲目预测后续点击。

WorkAgentSDK 固定版本 `b6185c674266d7d755330583a1297efa284feeb6` 已有相关源码：

- `work_agent_sdk/models/providers/openai.py`：`OpenAI` 默认走 Responses API，`native_tools=("computer",)` 时支持电脑动作批处理；这与示例默认的 Qwen 或兼容 Chat 路径不同。
- `work_agent_sdk/computer/service.py`：屏幕控制权与人工接管接口。
- `work_agent_sdk/host/screen/backends.py`：Linux X11 截图和输入后端。
- `examples/showcase/openmuse/server/openmuse/api/control.py`：鉴权、会话归属检查、画面推送、用户输入、接管与释放。

本轮复用了现有设备协议和控制接口，没有实现新的远程桌面协议。我们没有核验商业产品内部全部实现，不能把开源示例等同于 Muse/Grok Bot 内部源码。

## 复现入口

本仓库提供：

- `experiments/orca-workspace.lima.yaml`：固定 ARM 镜像与摘要、VM 资源、无共享目录、普通 SSH 转发。
- `experiments/provision_lima_guest.sh`：在已暂存 SDK 源码压缩包与脚本的 Ubuntu 内安装依赖。
- `experiments/start_lima_test_desktop.sh`、`lima_desktop_fixture.py`：测试桌面和窗口。
- `experiments/start_lima_device.py`：从 guest 私有配对配置启动设备程序，只开放指定工作目录与桌面，不开放 shell 命令能力。
- `experiments/probe_lima_remote_control.py`：测试账号配对、画面获取、输入事件和磁盘结果核对。使用宿主 WorkAgentSDK `.venv` 运行，需要 httpx 与 websockets。

创建与启动：

```sh
limactl create --name=orca-workspace --tty=false experiments/orca-workspace.lima.yaml
limactl start orca-workspace --tty=false
```

当前实例最初由 Lima 官方 ubuntu-lts 模板建立，资源与无挂载参数相同；首次启动的 vsock SSH 路径在本机产生重复错误。停止实例后设为 `ssh.overVsock: false`，再次启动成功。仓库配置已包含该设置。[官方字段与弃用变量说明](https://lima-vm.io/docs/config/environment-variables/)。

准备步骤：从固定 SDK checkout 将 `pyproject.toml`、`README.md`、`work_agent_sdk/` 打包为 `/tmp/orca-sdk.tar.gz`，排除 `__pycache__` 与 `.pyc`。用 `limactl copy` 将压缩包、fixture 放到 guest `/tmp/`，两个启动脚本放到 guest `/tmp/orca-demo-stage/`，再在 guest 执行 provision 脚本。宿主源码的 `.venv` 和 `.git` 不要复制进 guest。

后端使用 `OPENMUSE_NODE=device`、`OPENMUSE_DEVICE_WORKSPACE=~/orca-workspace`，以及供 guest 连接的 `OPENMUSE_PUBLIC_URL=http://host.lima.internal:18870`。仅在本机回环地址监听 18870。guest 连接此地址时需要绕过宿主网络代理；脚本已设置相应 NO_PROXY。

启动 guest 桌面、在宿主运行控制脚本 `--pair` 一次、然后在 guest 使用 SDK venv Python 启动 `start_lima_device.py`。设备运行后，不带参数运行控制脚本先保存截图；核对当前测试窗口与坐标后，通过 `--actions` 传入 JSON 输入事件数组，并用 `--expected-note` 指定本轮唯一的预期文字。不要把本实验坐标直接套到别的桌面。

## 还没有完成

真实模型自主循环、虚拟机浏览器与邮箱登录、中文输入、手机触控接管、后台任务跨进程恢复、重启后的桌面/设备自动启动，都未由本轮测试证明。当前控制接口进入了用户接管模式；尚未实测与同时运行的模型任务之间的互斥。

本地 http/ws 的实验部署不能直接公开到互联网；公网部署需要配置鉴权来源、TLS 与实际网络边界。本轮不是工业安全审计。后续先打通一个真实网页/文档任务，再把进度、文件和接管接到聊天客户端。

## 后续：浏览器控制已通过，停止扩建基础设施

同日安装 Playwright Chromium 159 / build 1255 与依赖，在 guest 启动设备程序时增加 `--browser`。设备曾在后端重启期间报告离线，随后自动重连；这证明设备重连，不代表中断业务任务自动续跑。

经过同一应用鉴权控制接口，打开公开示例网页，回读 URL 与标题，取得可读 PNG 实时画面。最后一次从建立控制连接到导航并取得页面帧约 2379 ms，不含模型、虚拟机启动或手机操作。尚未验证通用网站和真实账号登录。

![Linux 浏览器经应用接口返回的实时画面](assets/orca-vm-browser-live.png)

实际遇到并处理了三个环境问题：

- Ubuntu AppArmor 阻止下载版 Chromium 使用 user namespace。`experiments/configure_lima_browser.py` 按发行版已安装 chrome 配置与 Chromium 官方说明，只为这个可执行文件配置 userns。全局限制仍为 1，没有使用 `--no-sandbox`。[Chromium 官方说明](https://github.com/chromium/chromium/blob/main/docs/security/apparmor-userns-restrictions.md)。
- 当前宿主代理把 `example.com` 解析到 198.18 段，触发原有私网限制。测试后端显式设置 `OPENMUSE_BROWSER_PRIVATE_HOSTS=example.com`，仅用于该受信测试域名。默认设置保持关闭；127.0.0.1、元数据地址和相似域名仍被测试拒绝。不能把这个例外当成通用网络兼容方案。
- 本组合下 Chromium 的 JPEG 截图与实时帧有绿色条纹；同页 PNG 截图正常。关闭 GPU 没有修复，因此撤掉了该试验设置。增加 `WORK_AGENT_BROWSER_IMAGE_FORMAT=png` 选项，覆盖实时帧与模型截图路径，默认仍使用 JPEG。最终应用接口画面经实际查看正常。尚未测量 PNG 对大页面的带宽影响。

两个补丁保存在 `experiments/openmuse-browser-private-hosts.patch` 与 `experiments/workagent-browser-image-format.patch`，相对固定 SDK 版本；配套小检查是 `test_openmuse_browser_private_hosts.py` 和 `test_browser_image_format.py`。补丁应应用到固定 SDK checkout 后再运行后端。浏览器安装命令为 guest SDK venv 内 `pip install playwright`、`python -m playwright install --with-deps chromium`，随后运行配置脚本并使用 `start_lima_device.py --browser`。

按用户最新要求，不把虚拟化作为主项目：本机可继续承担工作电脑，现有 VM 留作已验证的备选执行环境；暂不租云机、不增加虚拟机调度设施。下一项重点是聊天到真实文件交付。图像与域名兼容检查通过，不等于整个产品或模型任务已完成。


## 手机界面接管与同源部署（2026-12-07 后续实测）

已从 Flutter 手机触控布局（390×844）进入连接面板、接管真实 Linux VM、点击输入框、通过页面键盘输入新内容、点击保存，并在 VM 文件系统读回完全一致的新内容；关闭接管后回到聊天。脚本 `experiments/probe_mobile_control.py`。回环 HTTPS 首次流程 2414 ms；使用 Mac 的局域网 IPv4 地址复测 2711 ms，5 帧实际桌面画面，零 pageerror。单次开发观测，不含模型规划，不作为产品成功率或 p95。

同源改动：Web 默认后端取 `Uri.base.origin`，保留 `OPENMUSE_SERVER` 编译覆盖；FastAPI 在设置 `OPENMUSE_WEB_DIR` 时提供构建页面。API、附件、SSE 和 WSS 共用 HTTPS 地址。补丁 `experiments/openmuse-same-origin-web.patch`，Flutter release 重新构建通过。TLS 下也重跑了附件上传、固定计划回传、刷新恢复与下载，字节完全一致。

当前同一个 Hypercorn 0.18.0 进程提供 HTTPS 18443 与仅本机可用的 HTTP 18870（给已配对的 Lima 客体使用），不运行两个共享数据库的 Agent 后端。双绑定依据 [Hypercorn 官方配置](https://hypercorn.readthedocs.io/en/latest/how_to_guides/configuring.html)。开发 TLS 证书放在 `/tmp/orca-demo-tls`，私钥权限 600，不随仓库或审查包交付；浏览器测试显式接受自签证书。真实手机正式使用仍需受信任证书或 USB 本机转发，不能把自动化的证书接受设置当成手机已配置。

局域网复测的浏览器仍运行在 Mac 上，证明服务地址不再写死 localhost；本轮 `adb devices -l` 为空，未声称实体手机实测完成。该链路为真实接管执行，当前聊天推理仍是明确标记的文件固定计划。下一项产品工作是开发演示规划桥：手机任务进入真实待办，由当前助手辅助规划并通过已有工具执行，结果与后续追问保留在同一对话。

![手机触控布局下操作真实 VM 并保存](assets/mobile-control-saved.png)

## 2026-12-08 更新：沙盒审批与云部署决策

前文“不租云机”和“不开放Shell”记录的是此前阶段。本轮已决定租Ubuntu24.04云主机，尚未部署；本地独立配置通过 `start_lima_device.py --sandbox --browser --config <私有配置>` 开放受SRT限制的Shell，不修改原Mac文件模式。真实页面拒绝/批准/ZIP交付已通过，运行环境与复现说明见 [Shell审批实测](shell-approval.md)。
