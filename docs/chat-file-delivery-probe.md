# 聊天附件与真实文件交付联调

2026-12-07。在已配对的 ARM Linux 设备上验证：真实 HTTP 上传文本附件，原始 OpenMuse 消息接口将其写入 guest 工作目录；SDK 固定计划调用现有 `share_file`，原始 SSE 返回 `openmuse.file`；带鉴权下载并逐字节核对内容。

本轮随机测试文件 88 字节，上传至可核对下载约 81 ms；SHA-256 为 `3fde458fd397976209e6f7e83eba8753cfa3b17ae13cbb0bf5c230859b909628`。输出拥有不同于上传文件的新 ID。无鉴权请求被拒绝。此值是本地一次开发观测，不含模型推理、UI、文件分析或完整任务处理，不能宣传为 AI 任务速度。

联调服务明确输出“固定工具计划，未接模型 API”，只支持带 `[FILE_DELIVERY_PROBE]` 标记的附件原样返回。没有真实模型能力、文档生成或通用意图识别。脚本 `experiments/file_delivery_probe_server.py` 从固定 SDK checkout 导入原应用，替换模型适配器，保留原 API、Runner、真实工具与设备通道；不能用作正式 AI 服务。

设备本轮没有开放命令执行。原例使用 SRT 文件包装器，文件读写会调用命令，因此第一次附件提交返回 409。专用测试适配器把该工作区改为 `NoSandbox`，使用设备直接文件接口；设备根目录约束仍有效，命令能力仍为 false。这是传输测试配置，不能当成完成命令沙箱或生产隔离。实际运行程序的任务仍需配置受控执行环境。

第二次查明 SDK 的模型请求中包含转换后的环境上下文消息，固定适配器误选了最后一条 user 消息，未找到测试标记。适配器改为定位带标记的测试请求后，完整流程通过。原始业务接口未作修改。

复现：在固定 SDK 根目录用已安装依赖的 `.venv` 启动：

```sh
OPENMUSE_DATA_DIR=/tmp/orca-vm-demo \
OPENMUSE_NODE=device \
OPENMUSE_DEVICE_WORKSPACE='~/orca-workspace' \
OPENMUSE_PUBLIC_URL=http://host.lima.internal:18870 \
OPENMUSE_MODEL=fixed-file-delivery-probe \
.venv/bin/uvicorn file_delivery_probe_server:app \
  --app-dir /path/to/agent-vision/experiments --host 127.0.0.1 --port 18870
```

确认测试 guest 已重新连接，再从本仓库执行 `experiments/probe_chat_file_delivery.py`，使用 SDK `.venv` Python。要求前轮控制测试保存的私有账号文件 `/tmp/orca-vm-probe-session.json` 仍有效。脚本不会输出凭据；输出文件编号只写入本地 `/tmp/orca-file-delivery-probe-result.json`。

后续已通过 Flutter 实际附件选择/上传、消息发送、卡片显示、刷新后重新选择会话恢复、手机宽度卡片点击下载和字节核对，见 [第一阶段交接证据](GEMINI_REVIEW_HANDOFF.md)。模型 API 生成文件、中文内容分析、真实邮箱与后台执行中断恢复仍未覆盖。
