# HELIX live experiment BOOT identity policy

生效日：2026-09-23
適用平台：ZCU208 SD boot + bare-metal runtime

## Authority model

已完成 deployment verification 且由 operator 確認的 BOOT，後續 live
checkpoint 使用 **session-level BOOT authority**，不在每個 checkpoint 重複建立
artifact SHA、SD readback 或 MMIO build-marker gate。

每次 cold power-on 且 UART 正常完成 bare-metal boot 後，由 operator 宣告：

```text
ACTIVE_BOOT = <boot name>
```

該聲明建立一個 boot session。一般 RF、RX 或 runtime-status checkpoint 只記錄：

```text
session_id
operator_attested_boot
boot_timestamp
power_cycle_since_session_start = false
jtag_reprogram_since_session_start = false
```

同一 session 內直接繼承 `ACTIVE_BOOT`，不得再要求 BOOT SHA readback、
不存在的 MMIO build marker、SD `/BOOT.bin` 重新 hash 或 BOOT approval receipt，
除非 checkpoint 本身的研究目的就是 artifact provenance。

## Session termination

下列任一事件發生時，原 session 立即失效；下一個 live experiment 必須建立新
session：

- power-cycle 或 reboot
- SD card 更換
- SD `/BOOT.bin` 更換
- JTAG 或 debugger 重新 program PL

## BOOT SHA boundary

BOOT SHA 只在下列工作需要：

- 新 BOOT 第一次生成
- SD deployment 或 replacement
- rollback
- formal reproducibility 或 artifact qualification

一般 RF、RX 與 runtime-status experiment 不以 BOOT SHA 作為逐 checkpoint gate。

## Permanently invalid identity gate

`0xB000D030` 已證明不是有效的 deployed build identity register，永久禁止作為
BOOT identity gate。既有 read receipts 可作歷史 raw evidence 保留，但其值不得用來
確認、否定或切換 `ACTIVE_BOOT`。

## Current session

```text
session_id = FRESH016_RX6_ATOMIC_COLD_BOOT_01
operator_attested_boot = Fresh016
boot_timestamp = 2026-09-22T19:44:31+08:00
power_cycle_since_session_start = false
jtag_reprogram_since_session_start = false
```

`boot_timestamp` 使用既有 Fresh016 cold-boot no-TX receipt 的第一個 recorded
post-boot timestamp；不是另一次 power-cycle，也不是精確的上電瞬間量測。Operator
已於 2026-09-23 再次明確確認目前為 SD boot bare-metal Fresh016 session，期間沒有
更換 SD、修改 `/BOOT.bin`、JTAG reprogram、reboot 或 power-cycle。

此 policy 只簡化 provenance；不放寬 TX/RX、SD 寫入、reboot、JTAG、部署或
production source modification 的授權邊界。
