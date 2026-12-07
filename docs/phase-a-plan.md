# 阶段A：开发协作规划、隔离执行与真实审批

日期：2026-12-08。继续使用AssistedPlanner，由当前开发对话提供规划；服务端负责状态、工具、审批、执行与结果验证。暂不新增模型API调用，本地Lima先完成执行验证，随后迁移到已决定租用的Ubuntu24.04云主机（尚未部署）。

## 先纠正当前状态

- `FILES_ONLY=true`只隐藏Shell，正式浏览器与接管仍然存在（`openmuse/agent.py`中的工具注册）。此前已完成实际浏览器跳转和人工接管，不能说只剩读写文档。
- `_Approval`前端卡片和后端 `ctx.wait_for(Approval(...))`已存在，命令与检测出的表单提交可请求确认；应用内日历审批、持久化、读回与ICS已由Antigravity接入；真实邮箱服务仍待实现。现有卡片不能直接等同于Muse的Sentinel安全系统。
- Shell同时取决于应用暴露工具和执行节点授权。原Mac节点未允许命令，不能只改后端一个开关就宣布Shell可用。
- 不使用“已完成60%”“API成本几分钱”“100%无缝迁移”作为结论：这些需要功能清单、模型与实际任务评测支撑。

## 第一条完整场景

手机给出活动通知与材料 → 规划器解释任务并选工具 → 在Linux工作区用真实脚本处理材料与生成成果 → 需要时人工接管浏览器登录 → 展示具体待写入的日程或待发送邮件 → 用户批准 → 执行服务写入 → 读取服务端记录并回传结果。

首条写入链路采用应用内日历（已接入）；第三方日历账户和真实邮箱另行授权接入。服务授权在本机配置，不在聊天中收集密码。邮件演示还必须明确收件地址；没有授权和具体目标时不实际发送。当前阶段的脚本审批可以先独立验收，不依赖外部账号。

## 软件与模型的分工

```text
手机对话
  → 任务运行时：消息、状态、取消、工具路由、审批与结果索引
  ↔ 可替换规划器：当前开发对话；后续模型API
  → 执行节点：浏览器、工作目录、受限Shell、明确授权的服务连接器
  → 结果读回与文件交付
```

软件定义可用能力和执行规则，规划器负责理解与动态决策；不为每种用户话术写固定流程。重复计算、文件转换等交给脚本，页面变化或执行失败时再观察和规划。API切换保留这些边界，但工具协议、图片输入、流式调用和实际质量仍需单独测试。

## Linux沙箱本轮已完成的准备

- 已在现有本地Ubuntu ARM VM安装socat和ripgrep，复用项目已验证的SRT 0.0.83及Node 22运行条件；依赖放入root拥有的 `/opt/orca-srt`，不覆盖Mac的同名工具。
- 首次严格执行实际失败，错误为 `apply-seccomp` 无法写入setgroups。内核日志对应 `unpriv_bwrap` 的 `sys_admin`拒绝，与上游[问题#429](https://github.com/anthropics/sandbox-runtime/issues/429)一致。
- 对专用的 `/opt/orca-srt/bin/bwrap`配置任务级AppArmor profile，文件见 `experiments/srt-linux/orca-srt-bwrap.profile`。它允许该执行器创建用户命名空间，隔离依旧由SRT的namespaces/seccomp实施；没有关闭全局AppArmor，没有使用弱化nested模式。此例外仅针对本地测试VM，尚未经过独立安全审计，不能宣称与商业Secure VM等价。
- `probe_lima_srt.py`实际验证：工作区写入成功；隐藏的目录外标记不可读取；可见的 `/var/tmp` 目录外写入被只读挂载拒绝；直接外网TCP和Unix socket创建均被拒绝。[结果](assets/srt-linux-preflight-result.json)

预检后已在独立应用配置接入Lima节点，真实页面验证拒绝不执行、批准生成ZIP并下载一致，见 [Shell闭环](shell-approval.md)。原Mac文件模式保留。

SRT的限制机制和研究预览定位见[官方仓库](https://github.com/anthropics/sandbox-runtime)。复现需要安装固定的 `@anthropic-ai/sandbox-runtime@0.0.83`及其依赖、Linux bubblewrap/socat/ripgrep，将根目录内的CLI和bwrap作为root拥有的可信运行时配置；记录配置与版本后运行 `python3 experiments/probe_lima_srt.py`。仓库与审查包不包含node_modules。

## 审批按真实动作验收

1. 卡片展示确定的日历、时间、时区或邮件收件人、主题、正文与附件摘要。
2. 拒绝后服务端不得出现写入；批准后执行原先展示的具体参数。参数变化需要重新确认。
3. 完成后读取实际服务记录。界面显示完成不是唯一证据。
4. 核对重复点击、任务恢复与取消是否导致重复动作，避免通过再次发送来验证第一次是否成功。

当前通用浏览器审批依赖页面提交检测，且检测异常时会继续执行；因此日历和邮件写工具要在工具本身明确请求审批，不能仅依赖浏览器猜测按钮含义。应用内日历已按上述契约实现；真实邮箱仍需按相同契约接入。

## 公开架构资料的证据分级

Grok Bot官方[电脑与应用文档](https://docs.grok.com/grok-bot/computer-and-apps)说明了持久电脑、连接器与人工接管，也明确有连接器时优先使用结构化服务能力。`sand-host`、`exec-daemon`及Anysphere包名等细节还见于公开运行观察和第三方逆向重建；例如[运行观察](https://forum.cursor.com/t/grok-bot-shared-computer-at-12-of-16-gb-ram-right-after-restart-platform-processes-overnight-crash-and-connectors-logged-out/174574)。这些观察不等于官方架构保证，也不是本项目所使用代码的官方来源。

租云主机只改变部署与可用性条件，不自动补齐规划、连接器、审批和运维。当前常驻任务依赖自有执行主机保持开机；已决定迁移Ubuntu24.04独立主机，部署与验收步骤见 [云部署准备](cloud-vm-deployment.md)。比赛演示应明确标注开发协作规划；产品独立运行需可常驻的模型服务，API或本地模型均需真实验收。
