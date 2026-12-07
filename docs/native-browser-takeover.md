# Mac浏览器接管：触点映射修复与归还实测

2026-12-07。实际Flutter网页、390×844触控浏览器、同源鉴权WSS、原生Mac执行节点。没有使用实体手机，也未接独立模型API。

## 真实发现及修复

进入Mac专用浏览器接管画面，点击官方文章右上角链接时，界面发出的远端坐标却是 `(378,207)`，恰好为756×413画面的中心。浏览器没有跳转。复查发现启用Web无障碍后，整个 `GestureDetector` 被作为一个语义点击目标；语义激活丢掉具体触点。

在 `_RemoteScreen` 的手势处理器设置 `excludeFromSemantics: true`，保留顶部关闭、键盘和底部地址栏等独立控件的无障碍语义。这让远程画面走实际触点输入，而不是激活整块画面的中心。属性用途见[Flutter官方文档](https://api.flutter.dev/flutter/widgets/GestureDetector/excludeFromSemantics.html)。没有禁用应用全部无障碍能力。

同一触点复测得到 `(688,31)`，Mac浏览器实际从说明文章跳到 `https://muse.ai/`。随后点击归还，页面回到聊天。当前开发助手收到新的用户消息后调用正式 `browser_read_page`，读取到Muse首页；工具同时报告用户此前操作过该标签页，说明后续观察针对的是归还后的实际页面。

## 证据

![接管中的Mac浏览器](assets/native-browser-takeover-before.png)

![手机尺寸页面点击后，Mac浏览器已切换到首页](assets/native-browser-takeover-after.png)

[结果记录](assets/native-browser-takeover-result.json)。修复后自动化回归通过：使用页面地址栏准备官方文章，真实触点点击链接，接收新地址与实时图像，再归还；页面异常0。`experiments/probe_native_browser_takeover.py`可在已配对的本机测试环境运行，坐标来自记录的390×844画面，不是适配任意网站的通用定位器。

本次没有登录网站、提交邮箱或发送信息。收到26个二进制画面包只证明本轮实时画面传输，不是帧率或延迟基准。已有浏览器互斥与旧计划失效机制见[接管修复](browser-handoff-and-research.md)。整机屏幕控制、实体手机触点和缩放后的输入仍需分别验证。
