# 浏览器接管修复与真实网页任务

2026-12-07，首先复现了一个实际缺陷：用户已经通过应用的浏览器控制WebSocket收到了画面，但Agent的`browser_navigate`仍然成功执行。原示例仅在电脑桌面接管时取得控制权，浏览器路径没有对应互斥。

这与目标体验不符。Muse官方[安全架构说明](https://muse.ai/blog/security-and-safety-for-ai-agents-our-approach-with-muse)明确披露，用户接管浏览器时，浏览器Agent暂停。Grok Bot的[电脑与应用文档](https://docs.grok.com/grok-bot/computer-and-apps)也把敏感步骤交给用户完成，再交还任务。

## 修复

正式工具层使用`CoordinatedBrowserUse`，控制接口与Agent共享按用户划分的浏览器锁。用户接管时停止新的规划及浏览器工具；另一个客户端不能同时取得输入权。用户归还后推进状态版本，拒绝根据接管前计划提交的旧动作，要求重新观察页面。

```text
计划V0 → 人工接管 → 工具等待 → 归还V1
       → 拒绝旧动作 → 读取当前页面 → 新计划执行
```

核心代码为上游`openmuse/browser_handoff.py`，接入`agent.py`、`state.py`和`api/control.py`。互斥在执行层实施，不能靠提示词要求模型自行等待。本实现对应单后端进程，当前尚未验证多Worker和多个浏览器并行调度。

真实接口实验`probe_browser_handoff.py`验证了：收到实际Chromium画面、第二个控制客户端被拒绝、接管期间工具未完成、归还后旧动作返回`user_took_control`、随后读取当前页面并以新计划完成导航。首次未修复实验明确失败；修复后的完整流程退出0。证据见`assets/browser-handoff-result.json`。

## 真实网页到文档

通过Flutter手机触控布局提交普通文字研究任务，开发助手逐轮调用工作区的原生浏览器工具，实际访问Muse与Grok Bot官方技术页面、读取正文，再调用正式文档工具保存和交付。不是将浏览器外预制的报告直接返回。

Muse页面读取15242字节文本，Grok页面读取15073字节文本。原生截图返回186248字节PNG，已查看其实际画面。最终笔记1569字节，下载与Linux VM磁盘文件逐字节一致，页面零pageerror。笔记区分官方披露与本项目建议，来源链接齐全。规划仍由当前开发助手实时完成，未接独立模型API。

[下载的对照笔记](assets/muse-grok-notes.md) · [任务实际手机界面](assets/web-research-mobile.png) · [结果记录](assets/web-research-result.json)。原始网页正文只保存在本机私有调试队列，未随仓库发布。

## 当前网络环境

本机代理将上述公网域名解析成198.18段Fake-IP，触发SDK默认私网规则。本次只对`muse.ai`、`docs.grok.com`两个明确的官方域名配置例外，默认策略仍保持原样。Grok页面报告一个请求被URL规则拦截，正文读取成功；未声称所有子资源或登录流程都已兼容。此配置服务于当前环境，不等同于任意网站访问已验收。

ARM浏览器采用已实测的PNG兼容路径；SDK默认JPEG未更改。本次后端启动环境：

```sh
OPENMUSE_BROWSER_PRIVATE_HOSTS=muse.ai,docs.grok.com \
WORK_AGENT_BROWSER_IMAGE_FORMAT=png \
python3 experiments/run_demo.py --data-dir /private/path/orca-demo
```

HTTPS、数据目录和设备地址继续使用现有启动参数。本文验证浏览器执行与接管，没有验证真实账号登录、邮箱操作、全自动规划或实体手机。
