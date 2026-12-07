# 直接使用自己的 Mac 执行任务

2026-12-07。本轮实际运行了第二个执行节点：macOS，不依赖虚拟机处理本轮任务。无需租服务器。已有 Linux 节点保留用于隔离测试，两者属于各自独立的测试账号，未替换或覆盖已有账号。

## 已完成的链路

在对话任务服务提交网页研究要求 → 当前开发助手逐轮选择正式浏览器工具 → Mac 专用 Chromium 浏览器读取 Muse 官方安全文章 → 正式 `save_document` 保存并读回2474字节文件 → `share_file` 交付 → 实际 Flutter 手机尺寸页面打开会话并下载 → 与 Mac 上文件逐字节核对一致。页面异常0。

![本机执行后的真实聊天和文件卡片](assets/native-computer-mobile.png)

[结果记录](assets/native-computer-result.json) · [实际生成的方案](assets/native-computer-plan.md) · `experiments/probe_native_computer_ui.py` 核对既有任务的页面与下载。任务提交通过已认证API，文件下载通过真实页面；没有把API提交写成手机输入。规划来自当前开发助手，不是固定回复脚本，也未调用独立模型API。该人工协作耗时不能充当产品独立运行的延迟结果。

## 为什么可以替换

FastAPI与Runner按用户寻找执行节点。工具仍是同一套 `browser_navigate`、`browser_get_page_text`、`save_document`、`share_file`；节点报告自身OS和权限。文件路径在执行机器解析，浏览器也由该机器启动。本轮节点报告 `os=macos`、`browser=true`、`screen=false`。

本轮仅暴露新的 `~/orca-workspace` 工作目录和SDK专用浏览器配置。没有暴露Shell、整机截图或整机键鼠。独立浏览器配置不使用日常Chrome登录态；同一macOS用户下的目录与工具约束不等于虚拟机隔离。现有Linux节点仍用于已有测试，其存在不代表本轮任务由它执行。

## 启动条件

后端仍使用 `experiments/run_demo.py`。在界面为本机测试账号生成配对码，正式 `/api/device/claim` 返回节点名称、令牌和连接地址；令牌只保存在本机私有配置或环境中，不写进命令行参数或仓库。

SDK已经安装的本机Python可运行已有节点CLI：

```sh
/path/to/WorkAgentSDK/.venv/bin/python -m work_agent_sdk.cli device \
  --name NODE_NAME \
  --url ws://127.0.0.1:18870/work_agent_sdk/nodes \
  --workspace "$HOME/orca-workspace" \
  --browser \
  --audit-log /private/path/native-audit.jsonl
```

启动环境需设置该账号配对返回的 `WORK_AGENT_DEVICE_TOKEN`；可设置 `WORK_AGENT_DEVICE_RECONNECT_MAX_DELAY=3`。`--workspace`必须与后端资源配置的路径一致。示例没有 `--sandbox` 或 `--screen`，因此不开放命令与整机控制。若在另一台电脑运行，连接地址应使用那台电脑能访问的服务地址；`127.0.0.1`只适用于同一台Mac。

后续若演示任意桌面软件操作，需要单独验证macOS屏幕录制、辅助功能授权及真实输入控制。不能依据网页工具已成功就宣布整机桌面控制完成。实体手机提交、手机网络切换和独立API仍待验收。
