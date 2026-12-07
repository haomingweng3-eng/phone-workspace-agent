# 服务退出与重启恢复实测

2026-12-07。真实设备保持连接，文档读取和Chromium操作已经完成，任务正在等待下一轮规划；手机尺寸页面保持打开。随后停止后端、重新启动，并检查原任务是否继续、页面是否自动重连、原文件是否仍可下载。

## 结果

- 两次退出分别2597、2285 ms，退出码0，无需强制结束进程。
- 刻意保持离线至少18秒后，从重新启动服务到设备重连、历史与文件核对结束约2082 ms，页面恢复可用约2412 ms，全程未刷新。这是一次本机恢复观测，不是AI任务延迟。
- 原账号会话与对话历史保留，既有文件下载字节完全一致。
- 旧规划请求取消，SDK创建新规划请求；已有文档读取和浏览器导航结果都保留，没有重复执行这两步。
- 当前开发助手提供下一轮回答后，任务进入completed，页面不刷新也显示完成。页面异常0，服务端错误日志0。
- 本轮初次连接就绪1429 ms。先前记录曾因30秒退避等待约14.6秒；当前演示配置将设备及两条页面事件流的重试等待上限设为3秒，并在断线时更新标题。本轮未模拟丢包、无响应网络或手机后台休眠，不能将该结果推广成所有网络下的恢复时间。

![页面未刷新，重启后原任务继续完成](assets/restart-recovered-mobile.png)

证据：[结果记录](assets/restart-recovery-result.json)；复现脚本`experiments/probe_restart_recovery.py`。规划器回答为明确的实验输入，未调用独立模型API。已验证模型等待阶段的恢复，未据此宣称外部写入操作执行到一半也能安全续跑。

## 根因与选择

原Hypercorn 0.18在停止监听后先`await server.wait_closed()`。当前Python会等所有活动连接结束，执行设备的WebSocket却持续连接，因此后面的graceful_timeout与应用清理都无法开始。实际异步栈停在`hypercorn/asyncio/run.py:166 → asyncio.Server.wait_closed()`；停止测试设备连接后，原服务立即得以正常退出，进一步确认原因。

[Python官方文档](https://docs.python.org/3.13/library/asyncio-eventloop.html#asyncio.Server.wait_closed)说明了活动连接等待行为；[Hypercorn上游PR #388](https://github.com/pgjones/hypercorn/pull/388)给出对应修复。当前PR仍未合并，本项目只针对锁定的0.18.0版本应用最小兼容修复：先停止接收连接，让现有连接获得清理时间，随后有界等待关闭。对应提交`42c28dda3b0868cfe5d3431ecf229c2bbd379b24`。

修复由`experiments/apply_runtime_fixes.py`实现，并由`run_demo.py`自动调用。脚本核对固定版本与原文件SHA-256，不修改其他Python环境；重复启动不会重复改动。保留Hypercorn的MIT许可证，见`experiments/licenses/Hypercorn-LICENSE`。

保持页面SSE连接的实验又暴露了该固定版本HTTP/2路径在退出时向已关闭TaskGroup增加任务的异常。当前单用户Demo使用HTTP/1.1，HTTPS、SSE和WebSocket正常；已通过实际TLS协商及完整重启流程验证。没有通过隐藏错误日志来宣称修复。

## 恢复机制及边界

主应用的`interrupt_running()`先更新任务展示记录；SDK的`runtime/sessions.py:start()`随后恢复运行状态并唤醒会话。本次模型等待位置被续接，因此最终实际状态是恢复运行并完成，不能只依据前一条数据库更新就断言所有任务都会终止。

开发规划队列和SDK任务不是同一层：旧队列请求取消代表旧的模型调用已失效，任务可以带着已保存上下文发起新的调用。独立模型API的恢复、外部操作幂等和真实手机网络切换仍需分别验证。

## 重连配置与部署

`openmuse-reconnect.patch`修复状态通知并加入重连策略；SDK默认设备退避仍为30秒，演示通过`WORK_AGENT_DEVICE_RECONNECT_MAX_DELAY=3`覆盖。页面两条事件流共用3秒上限。

执行节点若使用普通`pip install .`，改工作副本不会更新已安装的包，必须重新安装补丁后的SDK；先在节点venv内查看`work_agent_sdk.device.server.__file__`，确认运行位置，再重启该节点。当前节点的实际安装文件和环境已核对，本轮实验复用同一个节点进程，未通过重启节点伪造快速重连。

![离线期间显示重新连接](assets/offline-reconnecting-mobile.png)
