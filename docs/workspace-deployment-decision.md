# 单用户工作电脑与虚拟机部署决策

日期：2026-12-07。目标是先让一个用户完成真实任务，保持以后迁移到独立 Linux 工作电脑的能力。

后续进展：已建立本地 ARM Linux 测试 VM，并通过应用的远程设备与控制接口验证截图、点击、输入和磁盘结果回读，详见 [虚拟机控制实测](vm-control-runtime.md)。下面的“没有安装或启动完整 VM”等描述保留为前一轮阶段记录，不能作为当前状态。

## 最新运行状态（2026-12-08）

已运行本地Lima Linux VM、Mac后端与Flutter聊天界面，并验证Mac原生执行节点。当前规划为AssistedPlanner，由本聊天中的开发助手逐轮提供工具决策，不是固定回复脚本；未接独立模型API。PDF/Word读取、文件交付、连续修改、浏览器接管与重启恢复已有实测。主应用仍为文件模式，浏览器保持可用；Linux SRT命令沙箱已单独预检，应用Shell与审批执行闭环待接入。实体手机未连接。最新阶段决策见[阶段A计划](phase-a-plan.md)。

以下为部署选择与早期验证的历史记录；最新结果以上述状态和链接为准。

## 当前决定

开发阶段使用本机 Mac 作为执行节点；运行独立测试浏览器与指定工作目录。该模式不是虚拟机，也不等于强隔离。完整桌面控制、命令沙箱和手机接管尚未联合验证。

展示阶段优先使用一台独立、持续开机的 Linux 工作电脑或云 VM，部署相同设备节点。无需为一个用户实现虚拟机调度平台。Mac 本地 UTM ARM64 Linux 是备选，先测资源与交互开销再决定是否启用。

当前实查：Mac14,7（M2），物理内存 8 GiB，可用磁盘约 24 GiB。暂不在该机器叠加 Android 模拟器、完整 Linux 桌面虚拟机与浏览器推理工作负载。这个判断来自资源限制，尚无本机 VM 性能数据。

## 软件边界

```text
手机聊天客户端
  → 后端：鉴权、对话、任务状态、产物索引
  → 执行节点：浏览器、文件处理、必要时桌面操作
  → 独立浏览器配置目录 + 工作文件目录
  ← 任务事件 / 文件 / 实时画面 / 人工接管
```

后端与执行节点可先在一台机器运行，通过现有设备配对与 Relay 协议保留拆分能力。客户端不应依赖执行节点是 Mac、Linux VM 还是远程物理机。模型接口独立配置；无模型时只验证预设工具流程，明确标记人工计划或模拟响应。

手机端侧模型的任务与 Linux 工作区分开：手机系统能力在真实 Android 上执行；网页、邮件草稿和文档任务优先工作区。Linux VM 不提供真实手机的通知、登录身份或系统权限。

## 开源依据

已读 WorkAgentSDK 固定版本 `b6185c674266d7d755330583a1297efa284feeb6`：

- `examples/showcase/openmuse/device/start-device.sh`：设备配对、workspace、sandbox-runtime、浏览器与桌面能力；macOS 桌面需辅助功能与屏幕录制权限，Linux 桌面路径依赖 X11 工具。
- `examples/showcase/openmuse/device/Dockerfile`：Debian、Chromium、Xvfb、Openbox、x11vnc/noVNC、bubblewrap，提供可复用桌面环境配方。Dockerfile 存在不代表本机已部署验证，也不等于 VM 隔离。
- `examples/showcase/openmuse/server/Dockerfile`：独立 FastAPI 服务与持久数据目录。
- 后续实测表明SDK可续接模型等待阶段，详见[重启验证](restart-recovery.md)；不能仅据展示表的interrupted更新判断运行时最终行为。

[固定版本源码](https://github.com/nativefunc/WorkAgentSDK/tree/b6185c674266d7d755330583a1297efa284feeb6/examples/showcase/openmuse)。

本地 VM 若启用，应选 ARM64 Linux。UTM 文档说明硬件虚拟化要求客体架构与宿主匹配，Apple Silicon 对应 aarch64。[UTM 架构说明](https://docs.getutm.app/settings-qemu/system/)。Docker Desktop 的 Docker VMM 模式要求至少分配 4 GB；该要求针对这一模式，不能推广为所有虚拟化方案的最低内存。[Docker VMM 文档](https://docs.docker.com/desktop/features/vmm/)。

## 本轮真实测试

使用 SDK `.venv` 重跑仓库 `experiments/` 三个脚本，均退出 0：

| 验证 | 本轮结果 | 范围 |
| --- | --- | --- |
| 打开网页→读取结构→填写→点击→截图 | 按钮回读 Saved，截图 8492 字节，实时帧 7038 字节 | 本地 Chrome、无模型；navigate 到截图约 1562 ms，非用户指令总耗时 |
| 关闭并重新创建 Runner 后读取登录态 | 第二轮回读 authenticated | 本地测试 Cookie，未验证真实邮箱或跨机器迁移 |
| 应用鉴权 WebSocket 画面 | 收到 2158 字节 JPEG；首帧约 1558 ms；非法动作返回错误 | 进程内 TestClient、about:blank；未验证手机网络与接管输入 |

Flutter 3.50.2 / Dart 3.14.2 已初始化，OpenMuse 客户端依赖安装成功。初次 `flutter analyze` 返回退出码 1，报告 34 项 info，均为当前 Flutter 对 Material/Cupertino 导入的弃用提示；没有报告 error/warning。

后续在研究源码目录使用 `flutter create --platforms=web --no-pub .` 补齐网页入口，`flutter build web --release --dart-define=OPENMUSE_SERVER=http://127.0.0.1:18870` 成功。构建报告 Windows 上片段着色器的潜在兼容提示。本机 Chrome 已实际渲染登录页，无 pageerror；注册、完整聊天与手机界面仍在验证。脚手架自动生成的计数器示例测试已删除，它不适用于该应用。

随后完成真实网页注册（HTTP 200）、进入聊天首页、刷新后恢复登录，以及 390×844 手机宽度显示检查。后续严格输入核对版本从点击注册到聊天页截图约 684 ms，较早一轮约 2806 ms，均为本地开发观测值，不是正式性能对照或 AI 任务耗时。页面未出现脚本错误。截图为第三方 OpenMuse 客户端本机复现，不代表本项目原创界面或功能已全部实现。

自动化早期在 Flutter 完成焦点切换前输入，出现字符丢失。等待渲染帧后输入，并断言真实注册请求中的邮箱与密码都精确匹配预期，最后完整流程退出 0；同时断言无页面异常与注销成功。这只修正了测试时序，没有修改原项目输入组件，仍需真机键盘验证。

复现脚本为 `experiments/probe_openmuse_web_ui.py`，使用隔离的无头 Chrome 和随机本地测试账号。不会调用模型；刷新时取消旧事件流属于正常行为。测试结束后本轮账号登录 token 已从测试数据库撤销。此脚本只验证注册与首页恢复，不覆盖真实聊天回复、任务进度、附件交付、远程接管或手机真机操作。

![OpenMuse 本机复现聊天首页](assets/openmuse-local-chat.png)

[手机宽度截图](assets/openmuse-local-mobile.png)。这里是网页响应式检查，尚非 Android 安装包实测。

发现本机原有 `srt` 为同名字幕工具，不是 SDK 需要的命令沙箱。已在研究目录独立安装 `@anthropic-ai/sandbox-runtime@0.0.83`，通过调整执行进程 PATH 使用正确版本，没有覆盖原有工具。

使用 `experiments/probe_workagent_workspace.py` 实测：启动 Runner、创建 SRT 工作区、写入测试通知和人工编写的处理脚本、沙箱运行 Python、回读 Markdown、关闭会话与 Runner，总计约 1344 ms，进程退出 0。生成文件为 `/tmp/orca-workspace-preparation.md`。这是固定计划的执行链路，内容整理规则由人编写，没有模型理解、自然语言规划或邮件能力。

## 接下来需要的真实实验

1. 手机客户端连接后端，在同一对话中查看真实执行事件与文件。
2. 测试浏览器接管输入和自动执行互斥，再用测试账号验证真实登录保持。
3. 客户端离开、断网与后端重启分别测试；中断状态先如实显示，按步骤恢复时避免重复提交。
4. 对同一网页到文档任务记录从提交到可打开产物的完整耗时，分列模型等待、工具执行和人工介入；成功与失败都记录。
5. 需要不依赖 Mac 开机时，将设备节点迁移到独立 Linux 主机，重跑以上流程。手机关闭与执行主机睡眠是两种情况；本机模式无法保证主机睡眠后继续工作。

本轮没有安装或启动完整 VM，没有调用真实模型 API，没有发送邮件。
