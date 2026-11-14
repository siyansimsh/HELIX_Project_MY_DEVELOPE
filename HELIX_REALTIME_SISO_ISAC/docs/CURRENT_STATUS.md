# HELIX 目前狀態

更新：2026-11-15T01:42:07.724896+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `6d2256b65e5e796735a0592661bb598d4f8fa784`。
Checkpoint：`20261115T014207_779739df`；source pins：856。

Exact4.900GHz/30kHz continuous SISO ISAC：PBM1完整parser/FFT/DMA頂層與concurrent HSU/三bulk/PFS/Host965模型通；接續正式owner/backend/firmware/SoC，Live Video/RF/RD待驗。

## 已完成的驗收門檻

- Exact4.900GHz/30kHz continuous SISO ISAC仍ACTIVE；P3 query已通且開檔額度0，本輪板卡/RF/部署0，current BOOT UNKNOWN。
- 新ps_bulk_platform_island把原MAC/UDP decoded PS header/raw stream接PBM1，替換舊PS127 admission/RX512 FIFO；nonbulk127/bulk8192/FIFO32768，原TX96 router/FFT/SM/HWE/LWE/PFS保持。
- 正式normal006同次15360 input/12180 FFT-selected/97440-byte grid、24 FCS、MAC lanes[8,4,12]與9個C交易完整通過，再跑三個bulk sessions。
- 4032 canonical、16400(8192/8192/16)、57344(7x8192)經實際Ethernet/MAC/parser→DMA→concurrent HSU C，final buffer SHA相同。mode callback讀寫fresh RTL CSR；ACK retirement/loader仍constructed，普通HMS RX owner未管bulk。
- 前兩session先hold DMA；三次下一ASCII均延後至HSU loader完成/LEAVE後交付，ASCII128 drop/127恢復。27RX/19PS admitted-delivered/1drop，life777/upload11/fault0；mode/upload/frame ordinal逐包核對。
- 新top case4 UDP停鐘early PS IRQ、IRQ-first C scheduler與dual DMA quarantine通；CR/SR為RTL model，非vendor DMA IP，該case沒有bulk in-flight。common DMA faults只接UDP-domain。
- 001/002 compile、003 finish後poll/closed observer、004準備replace兩處、005 QA descriptor重包FAIL保留；006/007正式PASS。新top本批未synth/PNR，舊元件4BRAM2URAM OOC不升級為全top。
- Host136965/965與專屬QA SHA保持；856source/1748registry terminal/owned0、2舊weaker witnesses、80shared/6history/protected3/11舊binaries/license/P3/BSP/23posthash保持。4XSim/3FFT models，無IPgen/CRC/RF。

## 前五個 blockers

1. 普通HMS/HFS RX owner與reserved RX allocation仍是舊512/127契約，尚未把loadSSB與bulk route納入正式同actor；需PBM1 C mode/readback backend、足夠保留緩衝區與明確RX/globalTX sequence。現版是concurrent HSU+Python CSR callback。
2. ACK16實際LWE退休、原handler/trigger順序、真實S2MM IOC/DDR可見性/cache及DMA1/LBM nonblocking loader仍缺；目前ACK/loader constructed，stream drain不等於IO或RF_STOP，fault後不能重用不明buffer。
3. PBM1目前UDP-domain logical CSR；無PS AXI clock converter/base/GIC/IRQ CDC、CPU abort/stalled-MMIO、DDR/MMU/cache/startup/main/linker/完整firmware。保留HPM1既有25targets/SM M03，B0020000未配置。
4. 新full top尚未OOC/完整clock-reset-I/O/CDC/INIT/PNR/timing閉合；case4不是bulk in-flight fault matrix。長時multi-grid/physical25ms、fresh MATLAB CRC/JPEG、真camera與相干RD仍待驗，Host/modelclock不代表RF slow-time。
5. Current BOOT/session UNKNOWN，continuous RF video/camera-phone/fan RD未驗收；P3兩MAC aliases UNKNOWN、原P3額度0。板卡/部署/RF/接線須當次明確授權，歷史成功不授予當前硬體資格。

## 下一個安全動作

建立PBM1 C backend並接入HFS/HMS同一RX owner：擴充reserved RX容量，將loadSSB command、ACK16的實際LWE退休、bulk raw RX與HSU依同life/RX/globalTX順序路由；再接真實S2MM IOC/cache與DMA1/LBM非阻塞loader、handler/trigger順序及故障隔離。其後完成PS AXI CDC/base/GIC/CPU abort/DDR/firmware與newtop physical。原P3不再開檔；板卡/RF須當次授權。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261115T014207_779739df/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
