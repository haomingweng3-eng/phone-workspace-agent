# Ubuntu 24.04 云主机部署

2026-12-08：已决定租用一台独立Ubuntu24.04主机，先保留开发协作规划，体验稳定后再接真实模型API。当前未提供主机，以下为部署准备；脚本尚未在目标云机运行。当前本地Lima的Shell审批闭环见 [实测](shell-approval.md)。

单用户演示可先准备2核4GB、40GB磁盘；Chromium与并发任务的资源需要在目标机实测。公网入口用域名与可信HTTPS，SSH及80/443按云安全组配置；后端仅监听127.0.0.1:18870。无域名的HTTP入口只用于连通检查，不作为远程登录或手机接管的最终交付入口。

## 上传与启动

推荐使用审查包中的完整SDK快照，已经含日历和全部补丁，**无需再次应用补丁**。在云机解压后，将 `project` 放到 `/opt/orca/agent-vision`，`upstream/WorkAgentSDK` 放到 `/opt/orca/WorkAgentSDK`。保留 `build/web`。不要上传本机运行数据库、浏览器配置、账号和配对token。也可从干净固定上游按 [源码复现记录](assets/source-reproduction-result.json) 依次应用补丁并重新构建Web。

在已上传代码的Ubuntu24.04主机执行：

```bash
sudo ORCA_DOMAIN=agent.yourdomain.com bash /opt/orca/agent-vision/experiments/deploy_cloud_vm.sh
```

部署会安装Node22、固定SRT0.0.83、Chromium、SDK依赖、Caddy与systemd服务。专用bwrap为真实复制文件，使用作用于该路径的AppArmor规则；不关闭系统AppArmor。服务以 `orca` 账号运行，工作区 `/var/lib/orca/workspace`，私有状态与队列 `/var/lib/orca`，环境文件权限600。脚本适合首次安装，重新运行会重写服务环境及Caddy配置，已有配置需先保留。

默认 `ORCA_PLANNER=assisted`，不会调用模型API。浏览器与Shell可用，新账号默认Shell审批开启；登录后先检查工作区、浏览器、命令审批设置。Shell外网白名单默认空。现阶段日历是应用内持久记录与ICS导出，尚未接用户第三方日历账户。

## 开发协作与日后模型切换

开发助手通过SSH，在服务账号下访问持久队列：

```bash
sudo -u orca /opt/orca/WorkAgentSDK/.venv/bin/python \
  /opt/orca/agent-vision/experiments/assisted_planner.py \
  --queue /var/lib/orca/planner.db pending
```

同一CLI用 `read <request_id>` 读取，`answer <request_id> --response-file <response_file>` 提交结构化响应。具体格式见 [开发协作说明](development-assisted-demo.md)。云服务常驻并不意味着本聊天会自动常驻替它规划；开发演示仍需助手逐轮处理队列。

以后在云机本地编辑 `/var/lib/orca/.env`：将 `ORCA_PLANNER=api`，配置 `OPENMUSE_MODEL_API`、`OPENMUSE_MODEL`、兼容接口 `OPENMUSE_BASE_URL` 及 `OPENMUSE_API_KEY`，再重启服务。密钥不放到聊天、仓库或SSH命令行。供应商适配与工具调用能力须单独验收，不能由“兼容接口”推定可用。

## 目标机验收

```bash
systemctl status orca-agent --no-pager
journalctl -u orca-agent -f
curl --fail http://127.0.0.1:18870/api/health
```

用实体手机打开可信HTTPS，验证：登录与重连；浏览器登录接管后归还；拒绝Shell无产物、批准后实际执行并下载；日历拒绝零写入、批准读回与ICS；退出手机后服务任务仍保留。最后重启服务，核对会话、文件、浏览器登录态与待处理任务。完整Linux桌面显示/接管没有配置成独立桌面服务，不包含在本脚本的已验证范围内。
