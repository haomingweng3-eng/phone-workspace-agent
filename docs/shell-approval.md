# Lima 沙盒 Shell：审批到成果交付

2026-12-08。真实 Flutter 页面（390×844触控布局）已跑通：拒绝命令不执行，重新提出相同命令并批准后，Lima 内 SRT 执行脚本，生成 ZIP 并回传文件卡片。下载件与虚拟机文件逐字节一致；页面运行错误为零。

![批准前：展示实际命令，前一轮拒绝未生成产物](assets/shell-approval-mobile.png)

![批准后：真实结果包与核对结论](assets/shell-delivered-mobile.png)

## 实际任务与证据

输入六项费用，其中五项已知、一项待确认，预算1200元。正式文档工具写入CSV及Python脚本，Shell审批展示 `python3 预算分析.py`。拒绝后结果包不存在；再次请求后，在批准前仍不存在；批准后生成包含明细CSV、汇总JSON、待办Markdown的ZIP。

脚本得到已知1250元、已超预算50元，备用电源待确认，最终总额尚未确认。没有把缺失金额当成零。

- [结果记录](assets/shell-approval-result.json)
- [实际生成的结果包](assets/预算分析结果.zip)：649字节，SHA-256 `ba32e4e07be4b0e59c4a84a2ca90f3b19872582918d84066c4e8b83625239da9`
- [闭环脚本](../experiments/probe_shell_approval_ui.py)：显式测试规划输入驱动正式工具与真实页面；不是模型泛化评测，未调用模型API，未使用实体手机。

## 执行接线

主文件模式演示保留不动。本轮另开18872端口、私有数据目录和配对配置，后端 `run_demo.py --sandbox --node device` 暴露Shell；节点 `start_lima_device.py --sandbox --browser --config <私有配置>` 强制SRT且外网白名单为空。账号开启 `confirm_shell`；新增账号默认也开启。已有显式偏好不被覆盖。

SRT 0.0.83 与专用bwrap位于root拥有的 `/opt/orca-srt`，保留全局AppArmor；专用执行器profile见 `experiments/srt-linux/orca-srt-bwrap.profile`。bwrap必须是独立复制的可执行文件，不能软链接回 `/usr/bin/bwrap`。

原节点Python环境在HOME内，而策略隐藏HOME，正式文件工具会连解释器一起被遮住。本轮把设备运行环境移到root拥有的 `/opt/orca-device/.venv`。启动器在沙盒模式自动切换到该解释器，不扩大HOME读取权限。准备设备时，在VM内停止该设备进程后，用root复制其已安装SDK依赖的venv到上述路径并设为root所有，再启动节点。SDK必须以非editable方式安装到该venv的site-packages，不能保留指向HOME源码的`.pth`。用该解释器检查 `work_agent_sdk.__file__` 应位于 `/opt/orca-device/.venv` 内。云部署的SDK与venv直接安装在 `/opt/orca/WorkAgentSDK`，同样位于服务HOME之外。

复现页面脚本需要单独的沙盒服务、空结果目录、对应配对设备，以及私有 `/tmp/orca-sandbox/session.json`（email/password/token）和planner.db。它不会创建账号或覆盖现有会话；账号、配对token与数据库不进入仓库。脚本固定测试环境入口，迁移时按实际端口和工作目录调整。

## 迁移范围

[Ubuntu24.04部署](cloud-vm-deployment.md)默认开发协作规划、非root服务账号、审批开启、空Shell网络白名单。云脚本已做Bash语法、生成systemd参数检查；PATH选取专用bwrap已在当前Lima实际执行通过。Ubuntu24.04云机尚未部署验收；当前Lima测试环境为Ubuntu26 ARM，不能替代目标系统测试。
