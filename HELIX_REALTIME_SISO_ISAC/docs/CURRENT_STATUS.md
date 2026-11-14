# HELIX 目前狀態

更新：2026-11-14T11:42:42.718167+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `4c25a78288fa88f67c88c63796624774124742bb`。
Checkpoint：`20261114T114242_f67306f7`；source pins：710。

Exact4.900GHz/30kHz continuous SISO ISAC持續開發：vendor AXI128同次RX/HDS/MAC控制鏈已通；接續正式SoC三target整合、realBSP/IRQ/完整韌體與physical驗收準備

## 已完成的驗收門檻

- 完整exact4.900GHz/30kHz continuous SISO ISAC目標ACTIVE。SD-FEC實際checkout與額外P3 query003已成功；原P3開檔額度0，BOOT/session仍UNKNOWN。
- Vendor AXI128入口已接同次RX/HRE/HDS/AXM/HWE/原MAC完整模型；2348筆C callbacks均經128→32/AXI4→Lite/40-bit guard/CDC，source/Lite/target逐筆核對，FFFF→0000的ID roundtrip通過。
- 同次12fresh HRC/11actual HRE/10actual AXM；8正常control＋1actual SLVERR error reply＝9完整wire/FCS。24-word immutable readback先於TX cache/start，ACK與retire ownership通過；DMA/cache仍是fakes。
- Wrong-peer與短RX在control backend前拒絕；錯誤HRT最後word在88bytes被攔，已完成CPwrite一次、不重送、0wire/無fake IOC。Case4 HWE fatal到PS IRQ port，但未執行GIC或CPU handler。
- 唯讀IPC file probe讓新simulation stdout為1143bytes、missing warnings0；獨立probe002通過wrong/matching serial與pending stop不假造ready。首版mixed-HDL wildcard elaboration FAIL保留；此stop僅component範圍。
- Production entry/guard/fabric與舊局部OOC相同，原1550LUT/2088FF/CDC8Info/WNS+4.981僅保留entry-only範圍；本批沒有新IP/C/A53/synthesis/FFT/NRCRC/P3open。Test base B0020000不是實板map。
- Host115753/753 PASS；710source prepost相同、1122registry終止/owned0。80shared/6歷史/3protected/license/P3/native/BSP/14generatedposthash及原PROGRESS prefix保持；9筆新SHA收據，歷史不重寫。
- 正式PS schema/三target island/SoC mount、realBSP與完整韌體、physical clocks/reset/IO/PNR、長時容量/25ms、continuous RF video/真實camera-phone/相干fan RD仍未驗收；新板卡/RF/部署0。

## 前五個 blockers

1. 128-bit完整RX/HDS/MAC模型缺口已關閉；正式PS sideband/address/reset schema、FCG1/RXR1/ISQ1三target island與SoC mount仍未完成。B0020000只屬test map，尚無實板allocation或安全資格。
2. RealBSP DMA/cache/MMIO、GIC/deferred IRQ含idle fault、CPU data-abort/stalled-MMIO、persistent static buffers及startup/main/linker未完成。現有DMA/cache是fakes，PS IRQ port不等於真實handler。
3. Physical clocks/reset pulse-width/IO/bus-skew/整板PNR、舊29CDC warnings/KEEP critical與兩P3 MAC aliases仍待處理。Entry-only WNS+4.981不能授予新完整assembly或整板資格。
4. Production12TB長時容量與Host end-to-end25ms未qualified。這批Host attempts 242.836～23763.289ms含file IPC/fsync/模擬及gated clocks，不能用於實體效能結論。
5. Current BOOT/session UNKNOWN；continuous RF video/真實camera-phone/相干fan RD未驗收。實板最終需要驗證；新板卡/部署/RF/接線操作須當次明確授權。

## 下一個安全動作

先完成正式PS sideband/address/reset schema與FCG1/RXR1/ISQ1三target island/SoC mount的離線整合，再補realBSP singleactor/static buffers/DMA/cache/MMIO/GIC deferred IRQ含idle fault/data-abort/stalled-MMIO/startup/main/linker與完整assembly clock/reset/IO/PNR檢查。就緒後提出有界實板驗證，量測實體25ms與長時容量，後續才驗continuous RF/video/sensing。保留已通128bit完整模型與原IP/C/OOC收據，不重跑舊實驗。原P3開檔額度0；新板卡/部署/RF/接線須當次明確授權。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261114T114242_f67306f7/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
