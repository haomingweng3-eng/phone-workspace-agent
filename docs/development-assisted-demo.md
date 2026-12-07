# 开发协作演示：不接模型 API 的真实任务链路

当前助手临时承担规划器：手机聊天提交的上下文进入本机私有 SQLite 队列，开发助手逐轮读取请求，返回自然语言与结构化工具调用；WorkAgentSDK 负责真正执行、记录事件和回传成果。页面明确显示“开发协作模式”。没有调用 ChatGPT 私有接口，也不把当前对话伪装成可供 App 自主调用的 API。

## 已跑通场景

用两份模拟材料，通过实际 Flutter 页面上传并在390×844界面提交普通中文指令，要求合并课程展示通知和小组安排，找出截止时间、分工、冲突，生成清单与邮件草稿。开发助手逐轮选择了：

1. `read_document` 读取两份真实上传文件。
2. 理解重叠时间、缺失负责人和邮箱后，通过 `save_document` 在 Linux 工作区写入两份不同的文档，并读回核对。
3. `share_file` 将文档回传到原对话，页面下载成功。

下载件、VM 磁盘文件和规划器指定内容逐字节一致。清单1792字节、邮件草稿805字节；哈希见 `assets/assisted-task-result.json`。页面零 pageerror，邮件未发送。生成内容的理解和写作由当前开发助手完成；本实验不证明 App 已有独立推理或离开此聊天后仍能自动规划。该模式无需模型 API 费用，也未租用服务器。

第一轮保存接口使用了错误的方法名，真实工具报错；修正为 SDK 的 `ScopedFiles.write` 后，重新完整执行通过。失败轮次保留在本地开发记录中，不计作成功。

![手机界面中的两份真实成果](assets/assisted-task-mobile.png)

## 代码与操作

- `experiments/assisted_planner.py`：SDK Model 适配器、私有请求队列和本地 CLI。请求600秒未回复会失败，任务取消后不再接受对应回答。
- `experiments/assisted_demo_server.py`：接入原有 Agent/Runner/事件协议，选择开发协作规划器与文件模式。设备仍未允许任意命令；文件使用原有直接文件通道。
- `experiments/probe_assisted_ui.py`：上传两份模拟材料、手机宽度提交、等待两份成果、实际下载。此脚本需要开发助手实时回复队列，不是固定答案自动跑分。
- `experiments/fixtures/`：模拟材料，不能当作真实课程安排。

在 WorkAgentSDK 根目录使用其 `.venv` 运行后端，设置 `PYTHONPATH` 指向本仓库的 `experiments`，应用入口选择 `assisted_demo_server:app`。同源 Web 另设置 `OPENMUSE_WEB_DIR` 为 Flutter `build/web`；沿用已配对设备及其数据目录。TLS启动方式见 [接管部署实测](vm-control-runtime.md#手机界面接管与同源部署2026-12-07-后续实测)。

开发助手查询待办：

```sh
python experiments/assisted_planner.py pending
python experiments/assisted_planner.py read REQUEST_ID
python experiments/assisted_planner.py answer REQUEST_ID --response-file /private/path/response.json
```

回答格式：

```json
{"text":"已核对材料，开始生成文档。","tool_calls":[{"name":"save_document","args":{"path":"result.md","content":"实际生成的内容"}}]}
```

只回复文本表示本轮结束；调用工具后，读取下一条请求中的真实结果再决定下一步。不要仅根据工具已提交就声称成功。

队列默认 `/tmp/orca-assisted/planner.db`，文件权限600；它包含对话上下文，不提交仓库。客户端上下文和成果仍由原有会话数据库保存。后续已验证模型等待阶段的重启续接，并修复长连接下退出卡住；旧规划调用取消，新调用保留先前工具结果。详见[重启恢复](restart-recovery.md)。

## 接入独立 API 时保留什么

替换 `AssistedPlanner` 即可复用聊天、工具、文件、实时事件与接管界面。真正需要比较的是模型的工具调用、视觉理解、长任务执行和延迟，而不是重新搭一套远程桌面。文档工具现已迁入正式 Agent 的 files 工具集合，由 workspace Gate 控制；开发协作与 API 使用同一份实现。文件模式 `OPENMUSE_FILES_ONLY=true` 移除命令工具，开启原生读写和交付；正常沙箱模式的默认值保持不变。


后续验证：同一对话续改为72字邮件正文，另存331字节文件，原805字节稿哈希未变；规划期间刷新保留原请求。页面取消另一条任务后，队列状态为cancelled，拒绝迟到回答。证据见 `assets/followup-result.json`。重复开发模式提示已清理，界面保留首次模式说明。
