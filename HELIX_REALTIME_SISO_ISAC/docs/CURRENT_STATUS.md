# HELIX 目前狀態

更新：2026-11-15T03:58:49.223585+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `8f22fd3c0536d21d5f8ac2e028893922b5fe0805`。
Checkpoint：`20261115T035849_81ee7362`；source pins：881。

Exact4.900GHz/30kHz continuous SISO ISAC：HDB同DMA0 SDK backend/HSC Native12＋A53/layout契約通；接續fresh RTL joint/loader/firmware/physical，Live Video/RF/RD待驗。

## 已完成的驗收門檻

- Exact4.900GHz/30kHz continuous SISO ISAC仍ACTIVE；原P3額度0、BOOT UNKNOWN，本輪無板卡/MMIO/RF/部署。既有fullFFT與七bounded faults保留。
- 新增production HDB joint bind：同一XAxiDma object接RX8192/TX512/stop，CPU與DMA三區獨立不重疊、64-aligned、low DDR；init無I/O，bind讀only/一次/fail sticky，view交同HSC。
- Native12/18 invalid-init子案例通；新單一library執行原RX/TX/stop backend與SDK Busy/SimpleTransfer內容，vendor struct不變，沒有舊fixture library symbol遮蔽。
- 真實SDK寫RX BTT8192/TX BTT4；IOC/actual BUFFLEN讀取後W1C，再invalidate8192；TX flush512且IOC/wire各自不退休ACK。4032/16400同HSC資料相同，8192 prefix後ERROR雙stop/尾不改。
- 兩A53 objects與既有RX/TX/SDK ET_REL partial閉合，舊public symbols保持/live undefined0；data-only linker fixture RX8192/TX512/upload262144正常、空間不足拒絕、entry0/無startup。
- linker .ld納入source pins。_001無gcc.real前檢查、_002舊TestCase/header-preimage metadata、_003 build-id NOTE FAILED保留；_004只重做layout，retain003 Native/A53，沒有重跑。
- Header I/O/cache與未用A53 clock為test overlay；wire/CSR/loader/clock/handler與device memory仍模型。本輪無fresh RTL actor，不把既有hbc RTL結果升級為SDK+RTL或physical資格。
- Host1401020/1020；881source/1942registry terminal/owned0，舊69qualified receipts SHA相同。shared80/history6/protected3/license/P3/BSP保持，0新FFT/XSim/synth/CRC。

## 前五個 blockers

1. HDB/SDK Native joint模型已通，但同SDK backend與fresh RTL actor尚未聯跑；實體DMA0 IOC/cache/DDR/MMU allocation、clock/reset與同一hardware engine仍未驗證。
2. DMA1/LBM非阻塞loader與handler/trigger實體副作用/bounded abort未接；ordinary handler仍stub。262144-byte/長時burst及更多fault phases未驗。
3. PBM1仍UDP-domain logical CSR，PS AXI converter/base/GIC/IRQ CDC、CPU stalled-MMIO abort、startup/main/完整firmware未建立；linker只是contract fixture，HPM1 25targets/SM M03保持、B0020000未配置。
4. 新fulltop未完成physical OOC/clock-reset-I/O/CDC/INIT/PNR/timing；長時multi-grid/physical25ms/fresh MATLAB CB/TB CRC/JPEG、真camera與相干RD未驗。
5. Current BOOT/session UNKNOWN，continuous RF video/camera-phone/fan RD未驗收；P3兩MAC aliases UNKNOWN、原DCP額度0。板卡/部署/RF/接線須當次明確授權。

## 下一個安全動作

將同一HDB/SDK library接到fresh RTL actor，串接實際S2MM words→device寄存器completion→原RX snapshot/cache→HSC，TX SDK submit→MM2S→HWE/LWE exact退休；先normal/4032/16400與stop，保持單一權威DMA register image及同driver。再接DMA1/LBM非阻塞loader、PS AXI/CDC/base/GIC/CPU abort/MMU/startup/main/firmware與physical。原P3不再開檔，板卡/RF須當次授權。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261115T035849_81ee7362/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
