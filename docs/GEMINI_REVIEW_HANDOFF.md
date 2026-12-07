# 第二阶段审查：语指事成的连续任务 Demo

交付更新：2026-12-08。终局是手机里简洁的对话助手，背后连接用户的工作电脑，能持续处理任务、交付文件，必要时让用户接管。当前开发演示由本聊天里的助手逐轮提供规划，软件执行真实工具；未接独立模型 API，按最新目标使用本机Mac＋Lima，不租云主机。

本机版新增完整场景与中文界面见 [本轮交付](local-product-demo.md)，使用官方Memory/Fetch MCP；图表、日历与后台触发已串联。真API按用户要求后置。

## 先看成果

新增[约2分钟连续演示](complete-demo-story.md)：三份中文材料上传、冲突与预算核对、两份文件下载、续改91字短版及原稿保留。原始录像未剪接或加速；规划为当前开发助手协作，完整时间含操作者等待。

![桌面端实际运行画面](assets/showcase-desktop.png)

[手机界面](assets/showcase-mobile.png) · [首次生成两份文件](assets/assisted-task-mobile.png) · [续改](assets/followup-mobile.png) · [手机触控布局接管电脑](assets/mobile-control-saved.png)。都是实际运行截图，手机画面来自390×844触控模拟，实体手机尚未接入。

已跑通一条连续使用流程：上传两份模拟课程材料 → 根据材料识别截止时间、责任缺口和考试冲突 → 在 Linux 工作区生成准备清单与邮件草稿 → 回传并下载 → 继续要求缩成100字以内 → 保留原稿、另存72字简短版 → 下载。规划期间刷新，仍保留同一个待处理请求。随后通过页面停止另一条任务，取消后的迟到回复被拒绝。

两份首轮产物分别1792、805字节，简短版331字节；下载件与VM文件逐字节一致，原稿哈希未变。邮件没有发送。这验证开发协作规划与真实执行，不是独立模型评测或商业产品速度对照。

后续已补上[真实网页任务与浏览器接管修复](browser-handoff-and-research.md)：通过原生浏览器读取两份官方说明，生成带来源的笔记并下载；同时修复人工接管期间Agent仍可导航的缺陷。执行层现在互斥，并在归还后拒绝旧计划、要求重新观察。

已完成[退出与重启恢复实测](restart-recovery.md)：修复Python 3.14长连接退出卡住，验证页面不刷新续接原任务，原文件仍可下载。当前单用户服务使用HTTP/1.1，实际测试页面与服务端均无错误。

已补上[本机电脑执行实测](native-computer-execution.md)：同一套正式工具直接在Mac浏览网页、保存和交付2474字节文件，下载与本机文件一致；未开启整机控制。

已完成[Mac浏览器接管触点修复](native-browser-takeover.md)：修复Web无障碍导致点击落在画面中心的问题，真实点击后页面跳转、归还，并由助手重新读取新页面。

已补上[PDF与Word读取](document-formats.md)：同一正式文档工具支持PDF文本层和DOCX正文表格，分页和扫描件不能读取的情况明确标注，实际上传到下载闭环已通过。

阶段A已完成[真实Shell审批与ZIP交付](shell-approval.md)：拒绝无产物，批准后Lima SRT执行脚本，下载与VM文件一致。Antigravity的应用内日历审批、冲突检测、幂等写入、读回与ICS导出已接入，截图见 `assets/calendar-approval-mobile.png`、`assets/calendar-delivered-mobile.png`；不是第三方日历账户同步。当前继续开发协作规划，[云部署准备](cloud-vm-deployment.md)默认同样如此。

## 实际架构

```text
Flutter 对话界面
  → FastAPI：账号、会话、文件、事件、控制接口
  → Runner / Relay + SQLite：运行生命周期、历史、实时事件
  → 可替换规划器：当前 AssistedPlanner；以后模型 API
  → 工具层：文档读写 / 文件交付 / 浏览器 / 桌面
  → 执行节点：已验证 Mac 原生节点和 Mac 内的 Lima Linux 节点
```

Web/API/SSE/WSS使用同一个HTTPS入口。文档工具已进入正式 `openmuse/document_tools.py`，由原有 workspace Gate 控制，不依赖演示规划器。`OPENMUSE_FILES_ONLY=true` 提供原生文档能力并移除Shell工具；默认正常沙箱模式保留。关闭工作区后，读写与交付工具均不再暴露给规划器，已经过实际Agent请求验证。

这是有明确模块与权限边界的单用户研发架构，当前没有部署独立Worker、PostgreSQL集群、多用户VM调度或商业凭据服务。采用的第三方源码是Apache-2.0 WorkAgentSDK/OpenMuse，固定版本 `b6185c674266d7d755330583a1297efa284feeb6`；不是Meta Muse/Grok Bot内部源码。

## 审查入口

| 关注点 | 源码/证据 |
| --- | --- |
| 实时开发规划，取消与迟到回复 | `experiments/assisted_planner.py`、`probe_cancel_ui.py` |
| 原生文档工具、工作区开关、命令模式 | 上游 `openmuse/document_tools.py`、`agent.py`、`resources.py`、`probe_native_documents.py` |
| 连续上下文、刷新、文件下载 | `probe_assisted_ui.py`、`probe_followup_ui.py`、`assets/followup-result.json` |
| 真实桌面输入与保存 | `probe_mobile_control.py`、`assets/mobile-control-result.json` |
| 源码可复现性 | 12份补丁、`assets/source-reproduction-result.json`：包含完整日历新文件、多模型配置与默认Shell审批；干净上游逐字节复现结果见该记录 |
| 产品与商业实现研究 | [Muse/Grok Bot研究](product-architecture-research.md)、[开发协作说明](development-assisted-demo.md) |

## 启动与复现

第二阶段ZIP包含项目文档、脚本、补丁、带Apache-2.0许可证的上游源码快照及预构建Web。没有账号数据库、密钥、浏览器登录态、VM磁盘、Python环境或Node依赖。

在SDK目录建立`.venv`，安装SDK本身、`examples/showcase/openmuse/server/requirements.txt`及项目的`experiments/requirements-demo.txt`。已有预构建Web可直接使用；从源码构建用Flutter `build web --release`，不写死`OPENMUSE_SERVER`。后端提供同源页面。

在项目目录运行（路径按解压位置修改）：

```sh
python3 experiments/run_demo.py \
  --sdk /absolute/path/WorkAgentSDK \
  --data-dir /private/path/orca-demo \
  --planner assisted
```

本机打开 `http://127.0.0.1:18870` 注册账号、配对执行设备。已有数据目录与设备正在运行时不要再启动同一份服务。Mac本地VM的启动和配对见 [运行环境](vm-control-runtime.md)。TLS参数和局域网绑定见 `run_demo.py --help`；正式手机访问需可信证书或USB转发。开发自签证书只保存在本机 `/tmp/orca-demo-tls`。

真机连接步骤与验收项见[Android USB接入](android-usb-demo.md)。回环入口的实际页面和接管已预检，USB转发尚未执行。

开发助手用 `assisted_planner.py pending/read/answer` 处理队列，详见 [使用方式](development-assisted-demo.md)。关闭本聊天不会让开发助手变成常驻模型服务；独立运行需要接模型API。`--planner api`走原有供应商配置与同一套正式工具，真实供应商兼容性仍待实测。

## 仍影响最终产品的缺口

- 特定TLS连接关闭异常已复现并修复，通过默认30秒超时的实际服务检查；长期运行压测仍未完成，详见[TLS清理验证](tls-connection-cleanup.md)。

- 实体Android手机、原生手机操作与当前Flutter界面的统一还未验收。
- 真实邮箱草稿、登录接管和跨第三方服务任务尚未验证；当前交付的是邮件文本草稿。
- 独立API的规划质量与端到端延迟未知。当前已验证模型等待阶段的重启续接；外部操作执行中的恢复仍需单独验证。
- 本机持续离线后的恢复已测约2.4秒；实体手机网络切换与后台休眠的恢复尚未验证。

请Gemini重点审查：工具与权限边界是否成立；哪些现有组件能直接保留到独立API版本；如何把下一次真实手机展示压缩成一条最有说服力的复杂任务。请给具体文件与可验证的修改建议。
