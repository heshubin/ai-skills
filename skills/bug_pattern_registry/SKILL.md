---
name: bug_pattern_registry
description: 修改或排查 WMS 批次/库存相关代码、写入库存日志、预占/拣货扣减、需要回顾历史 bug 模式自查时使用。触发词：批次, lot_id, LOT_LEGACY, wh_lot_inventory, 库存日志, inventory_transaction_log, 预占, 拣货扣减, UnexpectedRollbackException, REQUIRES_NEW, bug 自查, BUG-
---
# Bug 模式注册表

修改批次 / 库存相关代码前的自查清单，以及 45 条历史 bug 模式的完整记录。完整原文在 `references/bug_pattern_registry.md`。

## 使用方式

1. 动手写批次、库存日志、预占、拣货扣减相关代码前，先看本文件的自查清单。
2. 怀疑命中某类问题时，用 Grep 在 `references/bug_pattern_registry.md` 里按 `BUG-0xx` 或表名（`wh_lot_inventory`、`wh_inventory_transaction`、`wh_order_lot_consumption`）定位条目。
3. 新增一条 bug 模式时，按 `BUG-编号: 一句话现象` 的标题格式追加到 references 文末，并在自查清单补一行。

## 全文结构

- 自查清单（每次写代码前过一遍）
- BUG-001 ~ BUG-045（含 027b、037b 等变体），覆盖：库存日志缺 lot_id、二次预占 lotId=null、allocated_qty 扣减失败、直接 INSERT 漏 lot_id、盘亏跨批次数量算错、RMA 收货查不到批次、LOT_LEGACY(lot_id=1) 被 FIFO 过滤、OOS 取消预占未释放、调拨/上架/PIC 转移取错批次、事务传播导致整单回滚、生产上架 UnexpectedRollbackException、MIGRATION_JOB 重复数据、wh_order_lot_consumption 字段类型错误、MQ siteCode 恒为 us、Job ClassCastException 等
