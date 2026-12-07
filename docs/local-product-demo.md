# 本机版个人助手：完整场景交付

2026-12-08。当前使用Mac作为控制端、Lima Linux作为隔离工作电脑；按用户最新要求不租云机，继续由开发助手通过AssistedPlanner提供规划。软件负责真实工具执行、审批、工作电脑接管、文件交付与后台触发。没有调用模型API。

## 这轮实际跑通的任务

成果展准备：保存“上海时区、下午优先”的偏好→从Memory MCP读回→通过Fetch MCP读取Python官方CSV说明→在Lima SRT中运行真实Python脚本→生成2160×1440的中文筹备图表与准备清单→手机尺寸页面查看并归还参考网页→确认彩排日程→服务端持久记录读回→交付ICS→创建一次性提醒→关闭页面→调度器到点触发新规划请求→开发助手处理请求→重开原对话看到提醒。

拒绝运行时图表不存在；用户重新要求继续后才再次请求批准并执行。分析保留“备用电源金额待确认”，没有把缺失金额算作零。已知费用1250元、预算1200元、超出50元。

浏览器接管本轮用于核对真实公开参考页，没有登录第三方账号或处理真实验证码。控制台和工作电脑仍遵守既有互斥接管。定时结果出现在原对话，尚未接操作系统锁屏推送。

![图表与清单在真实对话中交付](assets/product-artifacts-mobile.png)

![关闭页面后，提醒回到原对话](assets/product-background-reminder.png)

[Shell中文审批](assets/product-shell-approval.png) · [日历参数确认](assets/product-calendar-approval.png) · [真实浏览器接管](assets/product-browser-takeover.png) · [实际PNG](assets/chart.png) · [结果记录](assets/product-result.json)

页面为390×844手机尺寸触控浏览器，运行pageerror为零；adb当前无设备，不把它当作实体手机验收。开发协作的操作者等待不代表未来模型端到端速度。

## 已接入的现成能力

| SDK组件 | 本轮使用 |
| --- | --- |
| MCP / MCPService | 正式工具注册与原生stdio连接，非模拟接口 |
| Memory MCP 2.2.2 | Mac独立运行，按账户分存储；创建、查询、重连持久化、纠正、删除及账户隔离均经实测 |
| Fetch MCP 2026.11.27 | 真实读取官方网页；它按URL取正文，不是搜索引擎 |
| OAuth / MCPTokenStore | 已盘点可复用授权流程；本轮两个本地MCP无需OAuth；真实邮箱未接入，不声称完整凭据服务已完成 |
| Scheduler | 复用已有服务和会话队列；页面关闭后实际触发，结果回原对话。SDK默认约20秒轮询，提醒允许有该粒度延后 |
| Skills | SDK已有SKILL.md加载/脚本能力；本轮不重复造技能系统，也没有无需求地全开 |
| Subagents | SDK已有并发子任务工具；当前单用户开发协作流程暂不启用，避免多个规划请求失控 |
| SharedFolder | 已有共享目录路径映射；不会自动把Mac文件同步给Lima。当前沿用已授权workspace与文件接口，无需额外挂载主目录 |
| matplotlib / Pillow | 在Lima可信Python环境安装，SRT中真实执行；中文字体使用Noto CJK |

可选DDG MCP在本网络查询没有返回结果，未默认启用，不把“装了搜索库”当作搜索成功。需要搜索引擎的任务仍应接入经验证服务。

## 前端与审批

中文登录、对话操作、任务阶段、审批、步骤和接管已重编。用户拒绝以结构化错误/明确审批文案判定，普通权限错误仍显示为真实失败。图片复用现有预览器，使用contain避免截掉图表。日历卡读取实际ICS显示摘要并提供打开导入入口；UTC转换、TZID和浮动时间分别处理，不把非本地时间冒充本地时间。

Flutter release编译成功；两个审查发现（宽泛拒绝判断、TZID错时）已修复并复核，现有一份回归测试覆盖这些具体行为。没有增加新的边缘probe脚本。

## 本地复现

1. 使用带补丁的固定SDK和预构建Web；安装SDK、server requirements和 `experiments/requirements-demo.txt`。
2. Mac安装Node24或更新版本、uv，执行 `python3 experiments/setup_mcp_runtime.py --sdk /absolute/path/WorkAgentSDK`。默认独立目录 `~/.local/share/openmuse/mcp`，不改Lima的Node22/SRT。
3. 按 [Shell运行环境](shell-approval.md) 准备SRT、专用bwrap和AppArmor规则。`provision_lima_guest.sh`增加绘图库、Noto字体和HOME之外的可信venv；SDK以非editable方式安装。已有VM只需安装缺少的依赖，不要覆盖运行数据。
4. 使用私有data-dir/规划队列；打开Memory与Fetch配置，启动示例如下。注册账号后通过现有设备配对流程把Lima接入，再启动 `start_lima_device.py --sandbox --browser --config <私有配对文件>`。配对token、账号与数据目录不在审查包内。

```bash
export ORCA_PLANNER_QUEUE=/private/path/orca-product/planner.db
export OPENMUSE_MCP_MEMORY=true
export OPENMUSE_MCP_FETCH=true
export OPENMUSE_MCP_RUNTIME_DIR="$HOME/.local/share/openmuse/mcp"
export OPENMUSE_MCP_NODE=node
export OPENMUSE_SANDBOX_NETWORK=
python3 experiments/run_demo.py --sdk /absolute/path/WorkAgentSDK \
  --data-dir /private/path/orca-product/data --planner assisted \
  --sandbox --node device --workspace '~/orca-product-workspace'
```

Mac与Lima配对时需使用彼此可达的服务地址；上面默认仅回环监听。实际联调用18874独立入口，配对服务地址 `http://host.lima.internal:18874`，不改原18870演示。公网部署脚本本轮不执行。

当前Mac网络使用fake-IP，官方Fetch默认SSRF保护会拒绝198.18网段；开发联调显式设置 `OPENMUSE_MCP_FETCH_ALLOW_PRIVATE_IPS=true` 及非空 `OPENMUSE_MCP_FETCH_ALLOWED_HOSTS=docs.python.org,muse.ai`。默认不开启此例外。安装版本的robots、请求和重定向逐跳受域名限制；已实测跳转本地和metadata会在发出前被拒绝。不修改用户系统代理/DNS设置。

开发助手通过 `assisted_planner.py --queue <私有队列> pending/read/answer` 提供每轮决策；服务端调度器会生成后台任务，开发助手仍需处理其规划请求。本聊天不等于独立模型API。用户最后提供接口后，再按同一流程进行自主规划、工具与图片协议、整任务耗时和真机验收。
