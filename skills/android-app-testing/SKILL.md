---
name: android-app-testing
description: 打包安装或调试 WMS App/Picking App、装到手机或模拟器、模拟器联网检测、Metro 热更新、logcat、真机截图、Appium 自动登录时使用。触发词：启动 WMS, 启动 Picking, 打包, Release 包, Debug 包, 安装到设备, 装到手机, 装到虚拟机, 模拟器, 没有网络, Metro, 8081, adb, logcat, 真机, Appium, 安装 apk
---
# Android App 测试 SOP

WMS App / Picking App 的打包、安装、调试、截图、自动登录完整操作手册。完整原文在 `references/android-app-testing.md`，含可直接复制执行的命令。

## 使用方式

1. 先判断改动类型（JS 改动走 Metro 热更新；原生/配置改动才重新打包）。
2. 按目标场景 Read `references/android-app-testing.md` 的对应小节，复制命令执行。
3. 遇到模拟器断网、adb 卡死、端口占用，先看「常见问题」与文末踩坑记录。

## 章节索引

- APP 信息、拉代码/打包/安装的快速流程、模拟器联网检测、Windows 端口限制
- 一、改动类型判断
- 二、日常调试 — Metro 热更新（推荐）
- 三、打 Debug 包（有 console.log）
- 四、打 Release 包（生产包）
- 五、截图 & 读屏
- 六、日志监控（logcat）
- 七、环境切换（Picking App 专用）
- 八、常见问题
- 九、快速命令
- 十一、WMS App 自动登录（Appium 方案）
- 踩坑：本机模拟器启动、adb 服务卡死与恢复、WMS App 模拟器走查、模拟器/真机自动走查完整做法
