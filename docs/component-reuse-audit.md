# 现成组件核查与下一条展示主线

核查日期：2026-12-08。项目基于 `d5600ae`，SDK固定上游 `b6185c674266d7d755330583a1297efa284feeb6` 加项目补丁。本轮为源码核查和官方资料调研，没有安装新增MCP、授权邮箱、发信或切换模型。以下接入顺序为建议，不表示新增能力已完成。

产品层面以 [成熟产品完整体验核查](mature-product-experience-audit.md) 为先。本页回答组件能否复用，不作为完整产品设计或接入顺序的最终依据。

## 结论

优先复用现有SDK的运行时、调度、工具协议和交互请求。下一条演示建议围绕“测试邮件→网页核对→图表/清单→日程确认→邮件发送确认”，优先评估真实邮件连接器。地图、知识图谱记忆和并行子Agent按任务需要再接，不用组件数量代表产品完成度。

## 对建议逐项核查

| 建议 | 当前源码与实际差距 | 建议 |
| --- | --- | --- |
| MCP一行接入跨应用且自带凭据隔离 | `work_agent_sdk/mcp/config.py`、`oauth.py`、`store.py`确实存在。当前OpenMuse `agent.py`没有挂MCP；`main.py`创建Runner未传secret_key。OAuth代码明确无密钥时token仅驻内存，重启需重新授权。示例 `examples/apps/mcp_oauth/app.py`另外实现授权回调与撤销；OpenMuse没有该回调接线。MCP默认运行在runner，不能推定自动进入Lima沙盒。 | 复用SDK传输与授权实现，补应用授权入口、回调、持久凭据配置和动作审批。单用户先做一个连接器。 |
| Scheduler零开发实现手机推送 | `openmuse/agent.py`已经挂载Scheduler；`schedules/service.py`启动调度循环，到点向会话enqueue。OpenMuse有活动列表、事件通知。未查到移动系统推送/Web Push接线。开发协作规划时，触发任务仍需开发助手处理规划队列。 | 先实测一次定时触发、页面关闭后完成、重开可查结果。锁屏系统推送另验收。不要重复造调度器。 |
| Memory MCP零代码获得Muse式记忆 | 官方参考服务器是可持久化知识图谱，提供实体、关系、检索和删除；记什么、何时检索、纠正过期偏好仍由产品与规划器定义。官方仓库明确参考实现不是生产成品。 | 第二阶段用“记住日程偏好→新会话生效→纠正→忘记后不再使用”验证。先固定版本与独立存储路径。 |
| Skills与Subagents直接让任务更快 | SDK确有两个toolset和示例，当前OpenMuse没有挂载它们。是否加速取决于任务可并行性、模型调用开销和资源争用；技能脚本也要维护输入/输出及失败条件。 | 先完成单Agent核心流程，再对可独立的资料查询做有无并行的端到端对照。 |
| 装matplotlib就能聊天预览图表 | 可复用图表库生成PNG。当前 `share_file`发布 `openmuse.file`，Flutter `notices.dart`统一走文件卡；`notices.dart`的文件卡已有按image MIME内联预览，之前仅检查message_bubble导致漏判。缺的是实际图表产物闭环与ICS摘要。 | 复用已有图片预览、原图打开与下载；ICS展示时间/地点并可下载，不能把ICS下载称为已写入第三方日历。 |
| Mac未装Flutter所以界面改不了 | 实际找到 `research-sources/flutter-sdk/bin/flutter`，本轮运行报告Flutter3.50.2、Dart3.14.2。 | 可以直接改源码并重编，不应继续用缺SDK解释前端未精修。 |
| 切api就彻底自主 | 启动入口确实区分assisted与api，但模型工具调用、图片输入、审批暂停/续跑和错误恢复未做真实供应商验收。现有 `model_api=openai`也走OpenAICompatible，不等于原生Computer Use模型的全部协议。 | 先跑一条真实模型多步工具任务，再测完整流程；移除协作标记必须以实际规划方式为准。 |

上述为当前代码检查，不将“模块存在”写作端到端成功。

## 邮件连接器：优先官方，保留明确替代路线

Google现在提供[官方Gmail MCP配置指南](https://developers.google.com/workspace/gmail/api/guides/configure-mcp-server)，入口 `https://gmailmcp.googleapis.com/mcp/v1`。文档包含个人单账号的Personal mode授权步骤；仍需Google Cloud项目、OAuth客户端和本地配置，不是匿名服务。个人模式的实际可达性与账号权限需用演示测试账户验证。

官方[send_message说明](https://developers.google.com/workspace/gmail/api/reference/mcp/tools_list/send_message)明确这是立即发送工具，并返回message id、thread id及可用时的view URL。不能先调用它再在页面问同意。

官方还规定[服务端form elicitation审批](https://developers.google.com/workspace/guides/mcp-elicitation)：可能返回 `input_required`、`inputRequests`、`requestState`；客户端显示确认，携带用户决定与原参数续调。当前SDK MCP连接处理仅查到工具列表变化通知，未查到这些结果与OpenMuse审批卡的桥接；因此官方MCP是优先兼容性验证对象，尚未确认当前版本直接可用。不能用功能受限的fallback入口假装完成发信审批。

如果该协议接线明显拖慢展示交付，替代路线是复用Google官方REST客户端，通过小型应用工具执行“读信/草稿/发送”，在工具入口使用现有Approval，沿用OAuth；无需另写SMTP/IMAP协议。[Gmail发送API](https://developers.google.com/workspace/gmail/api/guides/sending)和[权限范围](https://developers.google.com/workspace/gmail/api/auth/scopes)均有官方文档。REST路线仍要完成自身审批和发送结果核对。

社区备选为MIT许可的 [taylorwilsdon/google_workspace_mcp](https://github.com/taylorwilsdon/google_workspace_mcp)，涵盖Gmail和Calendar；作者明确其不是Google官方项目。先评估依赖、授权与指定工具，不直接启用全套写工具，也不因为Star数就认定可用。

接入验收仅保留高信号闭环：读到测试邮件→生成答复与附件→审批卡展示确定的收件人/正文/附件→拒绝后不发→另一次批准后真实发送→核对发送记录及测试收件箱。发信网络中断时不得盲目重试以“证明成功”。本轮没有测试邮箱授权和指定收件人，不实际发送。

## 记忆与地图为何暂缓

官方 [Memory README](https://github.com/modelcontextprotocol/servers/blob/main/src/memory/README.md)提供知识图谱工具和JSONL存储，当前main要求Node24+；我们的云脚本固定安装Node22，因此不能直接复制不锁版本的 `npx -y @modelcontextprotocol/server-memory`。应选择经验证版本或独立运行环境，不为一个后续组件先改变已验证SRT环境。还须明确文件放在持久数据目录，避免放进npx缓存。

[官方参考服务器仓库](https://github.com/modelcontextprotocol/servers)明确这些是参考实现，不是生产就绪产品。图谱存储也不等于自动建立正确的用户长期记忆。

[高德官方MCP](https://developer.amap.com/api/mcp-server/summary)覆盖地点、路线、天气等位置服务，需要创建应用/Key。可用于后续出行场景，但不是手机上自动订车、支付或跨App点击的替代品。当前展示主线是学习/活动材料协作，邮件连接器的价值更直接。

## 体验精修的具体范围

1. 审批标题、按钮、步骤条中文化；用户拒绝是正常控制结果，应显示“已拒绝”，不与真正执行错误混成同一个红色failed。
2. Shell卡片先说明用户可理解的动作和产物，同时可展开查看实际命令；不把真实执行内容藏掉。图表内联预览，保留原始数据与ZIP作为下载附件。
3. 浏览器执行时展示最近一帧和观察时间；点击进入现有接管。只在相关任务展示，暂停/断线时明确状态，不用循环动画冒充实时操作。初版按事件取帧，先测开销，不把全帧流常驻到每个聊天。
4. 在设置/会话状态清楚标注开发协作规划。是否出现重复说明可以优化；仍由开发助手规划时不得改成“AI已自主执行”。

## 建议推进顺序与完成标准

- 界面与产物：中文审批、区分拒绝/错误、PNG预览、ICS摘要，重编后亲自查看真实画面。
- 真API小闭环：同一模型自主读文件→选择工具→发起审批→继续→交付；分别记录首次响应、首次工具开始、整任务到可打开产物的耗时，不用单次点击耗时代替体验。
- 真实邮件：优先验证官方MCP授权和审批协议，按上述条件决定官方REST替代；限测试账户和明确收件人。
- 定时任务：复用Scheduler验证触发、关闭页面继续、恢复查看与取消；系统推送单列能力。

比赛演示建议：一封活动通知与预算表→读取邮件→浏览器核对公开信息（需要登录时手机接管）→生成预算图表和准备清单→确认日程→检查并批准把结果发回指定测试邮箱。当前基础工具可复用；真实邮箱、自主模型和完整新展示仍需实现与实测，不能以本报告代替完成证据。
