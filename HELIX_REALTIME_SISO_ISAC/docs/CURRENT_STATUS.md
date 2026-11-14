# HELIX 目前狀態

更新：2026-11-14T13:04:43.822336+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `49fccdc4d6ac34a87bd12dad709cea2433917142`。
Checkpoint：`20261114T130443_9bfab0de`；source pins：731。

Exact4.900GHz/30kHz continuous SISO ISAC持續開發：PS39/128bit production三target完整控制鏈已通；先修新mount有效model constraints，再整合RXR payload/fullFFT/sharedMAC與正式SoC/BSP

## 已完成的驗收門檻

- Exact4.900GHz/30kHz continuous SISO ISAC目標ACTIVE；SD-FEC checkout/P3 query已通，原P3開檔額度0。本批新板卡/RF/部署0。
- PS39/128bit production三target完整控制鏈先前11507callbacks/11621IPC、55HRC/54HRE/53AXM與51正常＋1errorreply＝52FCS通過；ISQ1全32word由fresh HRC/HRA回傳。本批未重跑。
- 同一新mount DCP有效16bundles全部6.4ns；3679dest＝2932timed＋747constant，source合併依actual driver核對。16bus-skew MET/min+6.216ns，逐bit min+6.114ns，primitive/type/INIT保持。
- FIFO33receiving FF屬性已核。Gray hold/increment含wrap8192種正常轉移通過；frame pointer保留update/ACK/CE。CDC41Info/0Critical/13Warnings(CDC-6×1/CDC-15×12)逐項分類且不waive；reset/physical未qualified。
- 新三copied converter實際generation34products全在新results；gen_directory與runtime OUTPUTDIR兩欄已修，component params/原IP/23既有posthash與舊escaped inventory保持。新PS synthesis入口採同helper，本批未重跑synthesis。
- Host119779/779 PASS，731source prepost/current seal、1159registry皆terminal/owned0。Host118因新alias test假定跨hierarchy而1FAIL；修正為同source多dest後全回歸通過，原失敗保留。
- Mapped9493LUT/21828FF/47.5BRAM/0DSP/0blackbox保持；model WNS+.076/WHS+.046。1197inputs/380outputs無IOdelay，HD.CLK_SRC/physical clocks-reset/PNR未完成；scoped model不是整板timing資格。
- 原review001 tool rc0/analysis FAILED與新saved-analysis PASS分開封存；80shared/6歷史/3protected/license/P3/native/BSP/23post hashes及PROGRESS舊prefix不變。無新FFT/CRC/C/A53/RF/原P3開檔。

## 前五個 blockers

1. RXR1 payload與完整原FFT尚未接進本版PS39/三target的共用MAC ownership；目前完整控制鏈只驗RXR1 ID/version/error，需同一top、同次資料/控制與MAC仲裁的整合驗證。
2. 正式SoC BD/base/reset/IRQ與PS USER政策未定；1197in/380out無IOdelay，HD.CLK_SRC/actual clocks-reset/PNR及舊29CDC/KEEP/兩P3 MAC aliases仍待處理。Gray reset轉移不在正常one-bit invariant內。
3. RealBSP DMA/cache/MMIO、三target idle fault到PS IRQ/GIC/deferred handler、CPU abort/stalled-MMIO、persistent static buffers及startup/main/linker未完成；現有DMA/cache仍models。
4. Production12TB容量外長時運作、Host end-to-end25ms、完整power-loss/cross-process recovery未qualified。舊9個escaped outputs原位保留、preimages UNKNOWN；其他legacy generation入口尚未全部遷移此helper。
5. Current BOOT/session UNKNOWN；continuous RF video/真實camera-phone/相干fan RD未驗收。新板卡/部署/RF/接線須當次明確授權；原P3開檔額度0。

## 下一個安全動作

先盤點既有full FFT/RXR1/MAC與PS39控制top的實際ports/ownership，將完整RXR payload與原FFT接入同一MAC仲裁及Host控制組合，使用新的隔離root做同次資料與控制模型驗證；IP副本沿用已驗證的雙欄輸出containment helper。接續正式SoC map/reset/IRQ/USER政策、realBSP完整firmware與physical PNR；長時/25ms/RF video/sensing另需當次實板授權。原P3開檔額度0，不重跑既有通過批次。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261114T130443_9bfab0de/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
