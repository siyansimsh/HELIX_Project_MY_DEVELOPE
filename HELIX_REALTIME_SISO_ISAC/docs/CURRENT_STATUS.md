# HELIX 目前狀態

更新：2026-11-15T01:02:39.493472+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `b9927639909479dede80360c457b0965fadbaf93`。
Checkpoint：`20261115T010239_0f2f1199`；source pins：849。

Exact4.900GHz/30kHz continuous SISO ISAC：PBM1 bulk RX16RTL/OOC4BRAM2URAM/Host961通；接續完整top/同actor/firmware/SoC，Live Video/RF/RD待驗。

## 已完成的驗收門檻

- Exact4.900GHz/30kHz continuous SISO ISAC仍ACTIVE；SD-FEC/P3唯讀query已通、開檔額度0，本批板卡/RF/部署0，current BOOT UNKNOWN。
- 新增decoded PS/HRE→ETH S2MM common-clock bulk RX：PBM1一次stage/commit/readback，nonbulk ASCII127、bulk8192與32768-byte FIFO；life不暖reset採用，upload嚴格增加，enter要全路徑排空。
- 下一命令header在bulk資料收齊後暫存/背壓，LEAVE後依ASCII重播；HRE bulk時背壓。remaining_in/out與直接LAST counters封住假idle，stream delivery不等於DMA IOC/DDR或application完成。
- 16RTL通：4032/8192多包/ASCII128 drop-recover/deferred header/busy mode/錯誤/reset/缺LAST。4032發布實測507cycles；57360B案例背壓2859cycles。Warm reset停鐘時fault/life保留，無rearm。
- 獨立新packet store改單同步讀埠，原admission/RTL不改；新舊16份stream byte相同。OOC1265LUT/1211FF/4BRAM/2URAM/0blackboxes，7個指定VALID/mode INIT0，未PNR/physical。
- Units001/002 compileFAIL、003固定8-cycle觀察FAIL、004舊RAM與005新RAM PASS保留。OOC001 Vivado0但資源assertFAIL(LUTRAM/URAM)，002 mapped review worker0；CLI1為共用runner review狀態語意，不重跑。
- 兩PASS版本各將saved RTL4032/16400 frames交retained HSU C，4replay cases SHA相同；非concurrent actor，mode/ACK/loader仍fakes。Units005/OOC002848、current849 sealed，專屬QA在一般回歸後SHA不變。
- Host135961/961；1714registry terminal/owned0，保留2舊weaker witnesses；shared80/歷史6/protected3/11既有binaries/license/P3/BSP/23posthash保持。本輪2synth/3XSim、無IPgen/FFT/CRC/P3/板卡/RF。

## 前五個 blockers

1. 新PBM1/large FIFO尚未替換進完整legacy UDP/FFT/DMA頂層，舊PS127/FIFO512路徑保留。需derived raw PS/header接線與RX merge替換，保留原MAC/FFT/SM/reference ETH DMA stream clock；不能只換MAX_BYTES。
2. PBM1 C readback backend、同actor hfs/HSU ACK retirement/raw RX路由與reserved RX allocation仍缺；目前C為saved RTL replay，mode/ACK/loader為fakes。LEAVE只能證stream drained，軟體還需真實S2MM IOC/cache與DMA1/LBM完成/隔離。
3. CSR目前UDP-domain logical target，無PS AXI clock converter/base/GIC/IRQ CDC；CPU abort/stalled-MMIO、DDR/MMU/cache/startup/main/linker/firmware仍缺。HPM1既有25targets/SM M03保留，B0020000未配置。
4. OOC只有synthesis資源與7個INIT核對，未place/route或完整clock/reset/I-O/CDC/INIT資格；6.4ns僅model。長時多grid/physical25ms、fresh MATLAB CRC/JPEG/真實camera/相干RD仍未驗，RF slow-time不能由Host/modelclock替代。
5. Current BOOT/session UNKNOWN；continuous RF video/camera-phone/真實fan RD未驗收；P3兩MAC aliases UNKNOWN、原P3開檔額度0。原handler/trigger ACK前後順序、實際backend整合仍待；板卡/部署/RF/接線須當次授權。

## 下一個安全動作

把PBM1 bulk RX接進derived legacy raw PS/header與DMA RX完整頂層，保持原MAC/FFT/SM/clock；建立PBM1 C backend與hfs/HSU同actor mode/ACK/raw routing及足夠reserved RX allocation，做fresh整合驗證。再接真實RX/TX/DMA1 backend、handler/trigger順序、PS bus CDC/base/GIC/CPU abort/DDR/cache/firmware與newtop physical。原P3不再開檔；板卡/RF須當次授權。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261115T010239_0f2f1199/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
