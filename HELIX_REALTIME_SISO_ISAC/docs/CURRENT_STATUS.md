# HELIX 目前狀態

更新：2026-11-15T00:09:02.823451+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `98e269910c3f1cc4fbe00244209e7b78c7c0a7c2`。
Checkpoint：`20261115T000902_99395c96`；source pins：835。

Exact4.900GHz/30kHz continuous SISO ISAC：IRQ/DMA同actor排程16C/2fresh RTL/Host935通；接續handler/SSB/firmware/SoC，Live Video/RF/RD待驗。

## 已完成的驗收門檻

- Exact4.900GHz/30kHz continuous SISO ISAC仍ACTIVE；SD-FEC/P3唯讀query已通、開檔額度0。本批板卡/RF/部署0，current BOOT UNKNOWN。
- 新增同actor hfs排程器接既有PFS guard/HMS/HDQ，三舊library與原RTL不改。IRQ/local fault讀到即封RX/TX gate、poison並要求雙側停DMA，再讀nonce/bank；無reset/W1C/LENGTH/cache/回收。
- Bank與雙側兩次RS0/Halted1獨立；任一路失敗仍可收另一診斷，不再arm/step/補pending完成。16C涵蓋normal/mixed/no-reply、延遲bank、prefix、IO/mode/clock/reentry與bad geometry。
- 實際dma_quarantine_xaxidma.c以4個byte相同BSP headers在Host執行，只有Xil_IO被redirect；正常DMA/cache/device與HMS context橋接仍測試fakes。另1A53 scheduler object，未完整firmware。
- Fresh UDP停鐘case04：第一PFS IRQ後為TX CR讀寫/RX CR讀寫，再nonce；兩停止寫入時UDP0/PS1，遲到bank與2halt sweeps通。Prefix1/pending0，HCT失敗一次、不回收buffer。
- Fresh normalcase00同actor9回覆/HWE8/LWE1；81原VHDL FFT15360inputs/12180selected、97440B同tap/24FCS/owner8,4,12通；normal不呼叫停止backend。1完整grid，fault輸入0，無新CRC。
- Native與兩fresh RTL actors存活時，4libraries path/inode/SHA/maps均核對；一般Host回歸不寫專屬QA且前後SHA不變。Native832/full834/current835分別sealed，retained binaries不重編。
- Host133935/935、1669registry terminal/owned0；shared80/歷史6/protected3/8既有binaries/license/P3/BSP/23posthash不改。2fresh PASS tops/1FFT modelgrid/1A53，無IPgen/synth/P3/板卡/RF。

## 前五個 blockers

1. 原handler受控reply adapter仍缺：sendUDPcmd直接送DMA；loadSSB先ACK再同步recvUDP/loadLBM且可第二回覆，triggerTX/RX有ACK前後MMIO順序。須同actor分階段契約，不能直接攔截延後一次回覆。
2. 正常DMA/cache/device hooks仍Host fakes；停止backend雖是真實C，但Xil_IO導向明示RTL CSR測試模型，且HMS context橋接僅測試。須把真實RX/TX normal backend、guard、scheduler接入同一正式firmware；HALTED不釋放buffer或證RF_STOP。
3. SoC/PFS/DMA/HWE/LWE實體base/GIC/IRQ CDC、CPU abort/stalled-MMIO、DDR/MMU/cache/startup/main/linker仍缺；保留HPM1既有25targets/SM M03/reference ETH DMA clock，B0020000未配置。
4. 新完整top OOC/RAM/INIT/CDC/reset/PNR、長時多grid/容量外/physical25ms、同top fresh MATLAB CRC/JPEG/真實camera與相干RD未驗；PS modelclock不是RF slow-time，模型halt不是vendor IP停止資格。
5. Current BOOT/session UNKNOWN；continuous RF video/camera-phone/真實RF fan RD未驗收；P3兩MAC aliases UNKNOWN，原P3開檔額度0。板卡/部署/RF/接線須當次明確授權。

## 下一個安全動作

接續原handler受控回覆與同actor分階段SSB上傳/ACK/trigger順序；先核對handler副作用與Host協定，再實作候選並離線驗證。把真實RX/TX normal backend與hfs/guard/HDQ接正式firmware，完成SoC/PFS/base/GIC/CPU abort/DDR/MMU/cache/startup/linker及新top OOC/INIT/CDC/PNR。原P3不再開檔；板卡/RF須當次授權。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261115T000902_99395c96/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
