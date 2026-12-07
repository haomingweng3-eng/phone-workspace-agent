# TLS连接关闭异常：复现与修复

2026-12-08。此前演示服务持续运行时出现 `SSL shutdown timed out`，来自Hypercorn 0.18的 `TCPServer._close()`，不是业务工具执行失败。实际客户端没有完成TLS关闭握手，Python在关闭超时后断开连接；Hypercorn仍在等待关闭结果，遗漏该异常处理。

## 依据与改动

Python运行时的 `asyncio/sslproto.py:_check_shutdown_timeout()`会强制关闭超时连接并携带 `TimeoutError`。上游[问题#202](https://github.com/pgjones/hypercorn/issues/202)及[修复提案#342](https://github.com/pgjones/hypercorn/pull/342)描述了相同路径；本次核对时PR仍为Open，对应提交 `1066939e30cda96decac5aedf3447402a2717e72`。没有把未合并提案当成已经发布的上游版本。

本项目在锁定的Hypercorn 0.18.0中，仅对writer关闭阶段的 `TimeoutError` 执行transport abort。修改由 `experiments/apply_runtime_fixes.py`自动应用，先核对依赖版本和原文件SHA-256；重复运行不重复修改。原有服务退出顺序修复仍保留。许可证见 `experiments/licenses/Hypercorn-LICENSE`。

没有增加日志过滤器、关闭错误日志、降低实际服务的TLS超时，也没有捕获整个应用的所有异常。

## 两层实际验证

1. `probe_tls_cleanup.py`启动真实TLS测试监听器，刻意让客户端不处理关闭握手；该测试监听器单独将关闭超时设为0.2秒。修复前稳定出现TimeoutError并断言失败；修复后三个真实连接回调全部结束，连接异常为零。随后正常请求返回200。刻意抛出的业务异常仍被记录并返回500，证明业务错误没有被隐藏。
2. `probe_live_tls_cleanup.py`直接访问实际演示服务18443端口，保留Python默认30秒关闭超时。不配合握手的连接在30101毫秒后清理完成，收到加密响应数据；随后健康请求200、Mac节点仍在线，本轮服务日志错误0。另用实际Flutter手机尺寸页面下载既有成果，内容与Mac文件一致，页面异常0。

[修复前结果](assets/tls-cleanup-before.json) · [定向测试结果](assets/tls-cleanup-result.json) · [实际服务结果](assets/tls-live-result.json)

这证明特定TLS关闭异常已修复，不等于完成长期运行压测，也不是AI任务耗时。实际连接仍按默认30秒等待握手关闭，30101毫秒不应被解释为聊天响应速度。

## 复现

先按原运行文档启动服务并准备本机私有证书，然后使用SDK的venv Python执行：

```sh
/path/to/SDK/.venv/bin/python experiments/apply_runtime_fixes.py
/path/to/SDK/.venv/bin/python experiments/probe_tls_cleanup.py
/path/to/SDK/.venv/bin/python experiments/probe_live_tls_cleanup.py
```

最后一条使用当前隔离测试账号和服务日志；证书、账号令牌与日志路径保存在本机临时目录，没有打包进仓库或审查包。
