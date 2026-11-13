# HELIX 目前狀態

更新：2026-11-14T02:49:45.996175+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `2237c4d329a79fec3a430f42d69fd4dc163ae166`。
Checkpoint：`20261114T024945_93cf8513`；source pins：581。

Exact4.900GHz/30kHz continuous SISO ISAC：ASCII parser候選離線完成，接續同次MAC/C事件與實際DMA/firmware整合

## 已完成的驗收門檻

- P3唯讀證據保持：TX7292rows／889MAC C-pins；兩aliases未unique，原P3開檔額度0。
- 既有完整FFT/FCG1/RXR1/MAC證據保留；新SM雙向兩profiles各1553upload/113constructed-return exact，未接ADC或持續吞吐。
- 新SM registered RX-enable已修CriticalCDC10；限定OOC review 36Gray/101級間timed、5first-stagecuts，setup0/WNS+2.962，非physical資格。
- 原ASCII parser四項ASan負例確認：合法/未知命令皆越表、長文字stack越界、無NUL輸入heap越界；原檔保持。
- 隔離候選保留14命令/原convData ABI，46checks與10000任意byte輸入ASan/UBSan通過；LeakSanitizer未驗收。
- 6筆保存PS各19bytes重播至候選及原readReg body：每筆1stub read/1stub reply；非同次MAC/C或真實MMIO。
- Host092非網路586項通過、11項socket權限errors保留；同581source Host093僅localhost HTTP/TLS 11/11通過。
- 581source pins與809global terminal/owned0核對；shared80/原firmware/歷史/P3/native/license與generated posthashes保持。

## 前五個 blockers

1. 新候選ASCII尚未接同次MAC/C fixture；router fault→C actor送達、返程Ethernet與MAC持續容量仍待整合。
2. 原DMA recv只回status不回實收長度；本repo未見可綁定generated BSP。MMIO base/driver/cache/IRQ/buffer ownership/peer與firmware build/link未綁。
3. 新SM僅OOC限定review；actual clock/reset binding、外部IO CDC/reset及整板PNR未完成，P3兩MAC aliases仍未unique。
4. Production12TB/25ms、取消與RF_STOP未qualified；既有Host往返141～689ms，全數超過25ms。
5. 目前BOOT/session UNKNOWN；continuous RF video/visualization/相干fan RD未驗收，實板/RF須當次授權。

## 下一個安全動作

沿用duplex003/CDC review003及ASCII003；將length-bound ASCII consumer與router sticky fault接進新的同次MAC/C fixture，再綁DMA實收長度/BSP/cache/IRQ/ownership與返程Ethernet。不重跑已完成FFT/CRC/保存重播、不重開P3；無板卡/部署/RF操作。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261114T024945_93cf8513/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
