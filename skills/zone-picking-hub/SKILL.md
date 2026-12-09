---
name: zone-picking-hub
description: WMS Zone Picking（分区拣货）二期开发的知识导航与一期踩坑清单。开始二期需求、写 spec、改跨 Zone 拣货/合并/转运/OOS 代码、补测试、UAT 联调时使用。触发词：zone picking, Zone Picking, 二期, 分区拣货, 跨 Zone, Zone1, Zone2, Main_Zone, Secondary_Zone, 合并, consolidation, 格口, tote, cart, Zone_Task, OP-37299
---
# Zone Picking 二期 · 知识导航

本技能只做导航与红线提炼，完整原文在 `references/zone-picking-hub.md`（约 100KB）。**先按问题定位章节，再用 Read 定点读取对应片段，不要一次通读。**

## 使用方式

1. 明确当前问题属于哪一类：权威文档定位 / 关联规则 / 关联技能 / 一期踩坑。
2. 在本文件找到对应条目，再 Read `references/zone-picking-hub.md` 的对应小节（可用 Grep 按标题关键字定位行号）。
3. 涉及代码改动时，先看「一、权威源」确认 spec 与 HANDOFF，再看「四、踩坑清单」的业务红线与高危耦合点。

## 章节索引（references/zone-picking-hub.md）

- 一、一期交接文档与权威源（HANDOFF、REMAINING-TEST-WORK、specs、PRD 快照、DDL）
- 二、相关规则（zone-picking-code-rules、wms-zone-oos-arch、wms-pw-sorting-arch 等）
- 三、相关技能（wms-database-guide、wms-batch-priority-guide、wms-picking-task-rollback 等）
- 四、一期关键踩坑清单（业务红线、高危耦合点、格口校验层级、判定口径）

## 三条业务红线（原文见「四、一期关键踩坑清单」）

1. 约束 26：Zone Picking 只上 002 仓，001/101 行为必须与上线前一致；所有 Zone 逻辑放在 `ZonePickingSwitchGuard.isDisabled(...)` 短路之后。
2. 代码与 spec 冲突不自行选边，交用户裁决；改实现必须同步 spec（tasks 变更记录 + design 追加 D31+）。
3. 禁止为了让测试变绿回退实现；一期剩余失败多为断言过时，先读 tasks.md 确认新口径。
