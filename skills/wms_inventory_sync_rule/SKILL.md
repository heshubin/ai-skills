---
name: wms_inventory_sync_rule
description: 修改 wh_inventory_transaction 或 wh_lot_inventory、选择 FIFO/FEFO/Allocated 查询方法、处理库存两表同步时使用。触发词：库存同步, wh_inventory_transaction, wh_lot_inventory, allocated_qty, FIFO, FEFO, queryAvailableLots, queryAllocatedLots, 预占, 拣货
---
# WMS 库存同步规则（核心）

两套库存表（聚合库存 `wh_inventory_transaction` 与批次库存 `wh_lot_inventory`）必须同步的铁律、字段对应关系、SQL 方法职责、日志正负号规则。完整原文在 `references/wms_inventory_sync_rule.md`。

## 四条铁律

1. 凡是 `wh_inventory_transaction` 变化的地方，`wh_lot_inventory` 必须同步。
2. 库存转移日志必须带 `lot_id`。
3. 查询方法按语义选：FIFO/FEFO 分配用 `queryAvailableLots`，预占用 `queryAllocatedLots`，不得混用。
4. 日志 quantity 正负号按方向规则，不得靠调用方约定。

## 使用方式

1. 改任何库存增减代码前，先 Read `references/wms_inventory_sync_rule.md` 的「两套库存的字段对应关系」和「SQL 方法职责对照表」。
2. 涉及批次扣减、预占、OOS 时，配合 `bug_pattern_registry` 技能做历史 bug 自查。
3. 涉及日志字段缺失或 lot_id 为空时，按「已发现的问题与教训」逐条比对。

## 章节索引

- 铁律：凡是 wh_inventory_transaction 变化的地方，wh_lot_inventory 必须同步
- 两套库存的字段对应关系
- SQL 方法职责对照表（严格遵守）
- 日志 quantity 正负号规则
- 库存转移日志必须带 lot_id（铁律）
- 库存变更的所有入口
- 批次库存（Lot Inventory）核心方法速查
- 前台库存分析注意事项
- 已发现的问题与教训
- OOS（Out of Stock）流程与批次追踪
