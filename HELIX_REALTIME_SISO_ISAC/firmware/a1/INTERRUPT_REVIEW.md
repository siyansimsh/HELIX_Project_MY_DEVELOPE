# A1 interrupt registration review (legacy GIC instance → FreeRTOS port instance)

Date 2026-11-26. Scope: every GIC registration in the A1 application, from the source and from the linked ELFs
(`objdump` call sites of XScuGic_CfgInitialize / XScuGic_Connect / XScuGic_Enable / XScuGic_SetPriorityTriggerType /
xPortInstallInterruptHandler / vPortEnableInterrupt / Xil_ExceptionRegisterHandler), baseline (unchanged legacy source
on the c213540a BSP) versus A1.

## Findings

1. The legacy `udp_dma_driver.c` is the only legacy file that registers interrupts. `tx_dma_driver.c` runs the TX DMA
   in polling mode (`XAxiDma_IntrDisable`), and `intr_init()` in `main.c` is compiled only with `INTERRUPTS`, which is
   not defined. No BSP library registers interrupts at run time apart from the FreeRTOS port.
2. Baseline: `SetupIntrSystem` called `XScuGic_CfgInitialize` on a second instance. scugic v5.0 then runs
   `XScuGic_Stop` + `DistributorInit`, which disables every SPI including the FreeRTOS tick (ID 68), and overwrites
   every handler-table `CallBackRef` with the second instance. Confirmed on the QEMU ZynqMP GIC model:
   0 ticks in 500 ms after that call (`tests/qemu`, variant `legacy_gic`); with the A1 change the tick keeps running
   and the heartbeat toggles once per tick.
3. Handler dispatch is unaffected by the change: the FreeRTOS IRQ path (`vApplicationIRQHandler`) indexes
   `XScuGic_ConfigTable[0].HandlerTable`, the same table that `XScuGic_Connect` writes for either instance.

## Inventory

| GIC ID | Source | Handler (callback ref) | Priority / trigger | Baseline registration | A1 registration |
|---|---|---|---|---|---|
| 68 | TTC0 ch0, FreeRTOS tick | `FreeRTOS_Tick_Handler` (port) | port lowest / port | `FreeRTOS_SetupTickInterrupt` on the port instance `xInterruptController`; **disabled again** by the second `XScuGic_CfgInitialize` in `SetupIntrSystem` | same port registration; no longer disabled |
| 121 | ETH DMA MM2S `introut` (`pl_ps_irq0[0]`) | `TxIntrHandler` (`&AxiDma`), sets `TxDone` | 0xA0 / 0x3 rising edge | `SetupIntrSystem`: `XScuGic_Connect`/`Enable` on the second instance `Intc` | `SetupIntrSystem`: same calls, same priority/trigger, on `xInterruptController` |
| 122 | ETH DMA S2MM `introut` (`pl_ps_irq0[1]`) | `RxIntrHandler` (`&AxiDma`), sets `RxDone` | 0x00 / 0x3 rising edge | as 121 | as 121 |
| 136 | PFS1 `pfs_irq` (`pl_ps_irq1[0]`) | `pfs_irq` (A1): disables 136, `a1_wd_fatal(PFS_IRQ)` | 0xA0 / 0x1 level high | not registered | `a1_platform_boot`: `xPortInstallInterruptHandler` + `XScuGic_SetPriorityTriggerType` + `vPortEnableInterrupt` |

Exception vectors: the baseline `SetupIntrSystem` also called `Xil_ExceptionRegisterHandler(XIL_EXCEPTION_ID_INT, ...)`
for its own instance; under FreeRTOS the IRQ vector goes to the port handler, so that registration had no effect and
was removed. A1 registers `XIL_EXCEPTION_ID_SYNC_INT` and `XIL_EXCEPTION_ID_SERROR_ABORT_INT` (`a1_platform_early`).
`DisableIntrSystem` is unused in both builds.

Observation, unchanged by A1: the hwh declares `pl_ps_irq0` LEVEL_HIGH, while the legacy code configures 121/122 as
rising edge (0x3). This is how P3 ran; A1 keeps it.

## What QEMU cannot show → Stage 1 lab checks

| # | Check | How | PASS |
|---|---|---|---|
| I1 | 122 (S2MM) delivers: every command reception waits for `RxDone` from `RxIntrHandler` | any UDP command, e.g. `readReg` of PFS1 ID | reply `0x31534650` |
| I2 | 121 (MM2S) delivers: every reply waits for `TxDone` from `TxIntrHandler` | same command; also `wdStat 17` | reply arrives; `wdStat 17` = 12500000 |
| I3 | Sustained DMA both directions | RX capture `triggerRX`/split 8, 65536 bytes, three times | `received_bytes` = 65536 each time, no "Receive error"/"Transmit error" on UART |
| I4 | Tick alive on hardware (68) | `wdStat 2` twice, 1 s apart, after `wdArm` | toggle count increases by about 100 per second; `wdStat 1` (max gap) ≤ 20000 |
| I5 | PFS IRQ path (136) | only in the destructive last step (`wdPauseTest 150`) | UART `A1 FATAL` with reason 8 (PFS_IRQ) or 7 (PFS_STATUS, if the service saw it first); record which |
