# Android真机接入与验收

2026-12-08。当前 `adb devices -l` 没有设备。以下将实体手机连接作为明确的剩余验收，不把手机尺寸浏览器预检写成真机成功。

## 接入路径

本轮先验收Android浏览器中的助手界面。USB通过ADB reverse把手机的回环端口转到Mac现有服务，复用当前聊天、附件与控制接口，不需要租机器，也不用为本轮接入新打APK。端口转发依据[Android ADB官方手册](https://android.googlesource.com/platform/packages/modules/adb/+/refs/tags/aml_swc_341513600/docs/user/adb.1.md)。

1. 用数据线连接Android手机；开启USB调试，在手机确认授权。
2. `adb devices -l` 应显示状态 `device`。`unauthorized`需要在手机确认；如果有多台设备，对后续命令加 `-s SERIAL`，不任意选择手机。
3. Mac端当前已有演示服务时，先检查 `http://127.0.0.1:18870/api/health`，不要启动第二份共享同一数据目录的后端。
4. 创建对应端口转发并打开手机浏览器：

```sh
adb reverse tcp:18870 tcp:18870
adb reverse --list
adb shell am start -a android.intent.action.VIEW -d http://127.0.0.1:18870
```

5. 使用已准备的本地测试账号登录，检查执行电脑在线。测试凭据只在本机私有文件中，不写进仓库、链接或录像。
6. 测试完成后，如需解除本项目转发，只执行 `adb reverse --remove tcp:18870`，不清除所有应用的转发。

`127.0.0.1`在手机上仍指手机自身，ADB负责把该端口请求带到Mac。同一入口同时处理Web、API、事件与控制连接。回环地址的安全上下文规则见[MDN说明](https://developer.mozilla.org/en-US/docs/Web/Security/Defenses/Secure_Contexts)；本机Chrome已实测 `isSecureContext=true`、Web Crypto可用，具体手机浏览器仍须实测。

## 已完成的接入预检

使用实际Flutter页面访问上述HTTP回环入口：登录、历史和文件下载正常，2474字节下载件与Mac文件一致；实时接管浏览器收到画面，触点传到远端并触发真实网页跳转，归还后回到聊天。页面异常0。浏览器、服务器及执行节点均为真实运行，但客户端是Mac上的390×844触控浏览器。

[预检结果](assets/usb-entry-preflight-result.json)。其中明确记录 `usb_reverse_executed=false`、`physical_phone_tested=false`。没有通过虚拟设备或伪造ADB输出越过真机验收。

## 真机必须完成的检查

| 环节 | 必须保留的实际证据 |
| --- | --- |
| 手机进入助手 | 手机上的真实页面截图，登录成功、电脑在线 |
| 指令与附件 | 从手机提交材料和自然语言要求，记录对应任务 |
| 真实执行与下载 | Mac产生文件；手机文件管理能找到下载件，并与Mac内容核对 |
| 连续对话 | 手机继续提出修改，短版生成，原稿保留 |
| 接管与归还 | 手机实际点击远端网页，远端状态变化，归还后重新观察 |
| 后台恢复 | 切到手机时钟再回来，原任务和进度仍可查看 |
| 全过程用时 | 按用户此前要求，用手机时钟秒表从提交前开始、成果可下载时停止；记录开发助手等待，不把工具耗时当整段时间 |

这轮通过后才记录“实体Android浏览器验收通过”。原生Android系统操作与Kotlin/Flutter统一属于另一项产品集成；独立API也要另测，当前开发协作规划不能当成常驻API。
