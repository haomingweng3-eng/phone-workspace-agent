# OpenMuse 本机界面与执行链路复现

这是第三方 OpenMuse / WorkAgentSDK 的复现步骤，用于评估可复用部分；不是 Meta Muse 的源码，也不是本项目完整产品。

固定 SDK 源码版本：`b6185c674266d7d755330583a1297efa284feeb6`（Apache-2.0）。当前验证环境为 macOS M2、Flutter 3.50.2、Dart 3.14.2、SDK 独立 Python 3.14 venv。这里沿用已下载 SDK 源码树；新环境可从 [固定版本](https://github.com/nativefunc/WorkAgentSDK/tree/b6185c674266d7d755330583a1297efa284feeb6) 获取。

## 准备

在 WorkAgentSDK 根目录：

```sh
python3 -m venv .venv
.venv/bin/pip install -e . -r examples/showcase/openmuse/server/requirements.txt httpx
```

使用 Node.js 22.12 或更新版本，在单独目录安装命令沙箱，不覆盖系统里可能存在的同名字幕工具：

```sh
npm install --prefix ../runtime-deps @anthropic-ai/sandbox-runtime@0.0.83
```

以下 `flutter` 命令要求 Flutter SDK 的 `bin` 已在 PATH。进入 `examples/showcase/openmuse/app`：

```sh
flutter pub get
flutter create --platforms=web --no-pub .
flutter build web --release --dart-define=OPENMUSE_SERVER=http://127.0.0.1:18870
```

脚手架会额外生成一个计数器示例测试 `test/widget_test.dart`，其 `MyApp` 不属于 OpenMuse，不应拿它评估项目正确性。本次只删除了这个新生成的计数器测试，没有修改原有业务 Dart 源码。网页入口等生成文件目前在研究源码目录，本仓库保留复现命令。

## 启动

终端一，在 WorkAgentSDK 根目录，先把正确的 sandbox-runtime 可执行目录置于 PATH 前：

```sh
export PATH="$(cd ../runtime-deps/node_modules/.bin && pwd):$PATH"
OPENMUSE_DATA_DIR=/tmp/orca-openmuse-web-demo \
OPENMUSE_NODE=local \
OPENMUSE_DEVICE_WORKSPACE=/tmp/orca-openmuse-web-demo/workspace \
.venv/bin/uvicorn main:app --app-dir examples/showcase/openmuse/server \
  --host 127.0.0.1 --port 18870
```

终端二，在 Flutter app 目录：

```sh
python3 -m http.server 18871 --bind 127.0.0.1 --directory build/web
```

打开 `http://127.0.0.1:18871`，用本地测试账号注册。这里只监听回环地址，真实手机无法用手机自身的 127.0.0.1 连接 Mac。局域网接入需要另配服务器地址和鉴权来源，尚未验证。

测试数据放在 `/tmp` 仅用于本轮复现，可能被系统清理；实际产品应换为稳定的数据目录并备份。终端 Ctrl+C 关闭服务。

## 无模型测试

从 WorkAgentSDK 根目录，以本仓库实验脚本的实际绝对路径运行。下面将 `/path/to/agent-vision` 替换为实际仓库位置：

```sh
PYTHONPATH=. .venv/bin/python /path/to/agent-vision/experiments/probe_workagent_workspace.py
PYTHONPATH=. .venv/bin/python /path/to/agent-vision/experiments/probe_openmuse_web_ui.py
```

工作区脚本要求正确 sandbox-runtime 在 PATH。网页脚本要求两个服务已启动。网页及浏览器脚本使用本机 Chrome 路径；其他系统需要修改路径。网页脚本启用 Flutter 的可访问性树，等待焦点切换后填写真实输入控件，注册随机测试账号，核对请求中的输入没有丢字，验证刷新恢复和手机宽度截图，最后注销该测试登录。它会留下测试账号记录，但不输出密码或 token。

## 已验证与未验证

已验证：网页编译、实际登录页、真实注册与首页、刷新保持登录、手机宽度页面，以及 SRT 内固定 Python 程序生成并回读文档。

此段初次复现时未验证的内容包括模型任务、文件交付与 Linux VM。后续已有 Linux 桌面/浏览器与聊天附件真实回传的证据，见 [第一阶段审查交接](GEMINI_REVIEW_HANDOFF.md)。真实模型多轮任务、真实邮箱草稿、人工接管互斥、执行中任务重启恢复、Android 真机和云主机迁移仍待验证。

首页示例建议来自开源项目原有文案。没有配置 API 时，它们不能证明任务可执行。接入模型前，本轮操作仅验证界面和执行基础设施。
