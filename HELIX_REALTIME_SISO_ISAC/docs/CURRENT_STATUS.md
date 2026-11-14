# HELIX 目前狀態

更新：2026-11-15T04:15:38.636203+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `9e5b7a74f1a555906ab8ac619c0fe02cc5f7d260`。
Checkpoint：`20261115T041538_e04a7784`；source pins：883。

Exact4.900GHz/30kHz continuous SISO ISAC：同SDK DMA0/HSC與fresh RTL三例通；接續DMA1/LBM非阻塞loader、SoC/firmware/physical，Live Video/RF/RD待驗。

## 已完成的驗收門檻

- Exact4.900GHz/30kHz continuous SISO ISAC仍ACTIVE；原P3額度0、BOOT UNKNOWN，無板卡/MMIO/RF/部署。既有fullFFT與七fault原資格保持。
- 同一HDB/XAxiDma＋原RX/TX/stop backend與SDK Busy/SimpleTransfer，單一Native library接fresh RTL HSC/PBM1/PFS/HMW/HWE/LWE與原MAC；沒有舊fixture libraries。
- Native12含18 init拒絕通；fresh4032與16400兩例RX4/6、TX3，bulk8192/8192/16重組相同，HWE retired1/LWE2、dropped0；下一命令等loader ready。
- RX SDK BTT每次8192，actual length→IOC W1C→invalidate8192；TX96/4/4與flush512，實際MAC bank成立但無IOC仍不退休，同frame sequence由原C核對。
- UDP stopped early PS IRQ在bank0時關閉RX5/TX6/HMS4再loader abort；同SDK image雙CR清RS，stop_calls1/HALTED3/isolated1。resume後immutable bank，upload全canary、loader未開始。
- device memory/MMIO/cache/loader/clock仍模型；fulltop三例FFT input/selected0，無新FFT/CRC/synth。舊HDB A53/layout保持，新增wire C A53 closure與完整firmware未驗。
- 首輪malformed read預設value42/strobe15實際BAD_REQUEST保持FAILED；明確0/0修正，以新root通過，production C未改、Native library不重編。
- Host1411020/1020；883source/1981registry terminal/owned0，舊qualified receipts/shared80/history6/protected3/license/P3/BSP保持。

## 前五個 blockers

1. DMA1/LBM非阻塞loader尚未接HSC；原loadLBM含SendPacketsDMA/sleep/START副作用，須先pin driver/GPIO/SM契約，再做bounded begin/poll/abort。ordinary handler仍stub。
2. PBM1仍UDP-domain logical CSR；PS AXI converter/base/GIC/IRQ CDC、CPU stalled-MMIO abort、MMU/startup/main/完整firmware未建立；B0020000未配置，HPM1 25targets/SM M03保持。
3. SDK+fresh RTL聯跑已通三例，但實體DMA0 IOC/cache/DDR allocation/clock-reset尚未驗；新fulltop physical OOC/I-O/CDC/INIT/PNR/timing未閉合。
4. 262144-byte/長時burst與更多fault phases、長時multi-grid/physical25ms/fresh MATLAB CB/TB CRC/JPEG、真camera與相干RD未驗。
5. Current BOOT/session UNKNOWN；continuous RF video/camera-phone/fan RD未驗收，P3兩MAC aliases UNKNOWN、DCP額度0；板卡/部署/RF/接線須當次明確授權。

## 下一個安全動作

從已保存tx_driver.c:loadLBM/SendPacketsDMA、DMA1與GPIO/SM來源建立exact契約，實作HSC可用的非阻塞begin/poll/abort與bounded stop，保持upload buffer ownership；先Native與freshRTL離線驗證，再接PS AXI/CDC/base/GIC/CPU abort/MMU/startup/main/完整firmware及physical。原P3不再開檔，無板卡/RF。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261115T041538_e04a7784/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
