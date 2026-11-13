# HELIX 目前狀態

更新：2026-11-14T03:55:55.764370+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `c2e268a732967901b4bda0e545d1cceda1009089`。
Checkpoint：`20261114T035555_94fda180`；source pins：595。

Exact4.900GHz/30kHz continuous SISO ISAC：五個同次返程fault/cancel與RXstall案例已離線驗收，接續完整assembly及實際firmware整合

## 已完成的驗收門檻

- P3唯讀接點證據保持，TX7292rows/889MAC C-pins；兩aliases未unique、原開檔額度0；未再開檔。
- 完整FFT/FCG1/RXR1/MAC及SM scoped CDC證據保持；Critical0/setup0/WNS+2.962僅OOC model，非physical資格。
- 先前返程68wire/2matching C digitalTERM保持；新增五fault/cancel案例107wire/FCS，430新callbacks/4原VHDL writes。
- MAC bad與HRT TERM同邊緣不產生健康完成；START時fault後late TERM callback拒絕，無新I/O，首次fault2/最終130保存。
- 兩個C取消時點：first DMA beat及MAC LAST後，各只記帳一次已提交HRT完成；pending0但fault1，重複完成/下一HRE拒絕，非RF_STOP。
- RXqueuefault＋79MACstall cycles時，1553upload/113constructed return exact，故障後兩PS及wire reply可續。PS仍Host device/send stubs。
- MACfault兩批各1536upload；return input107/output88/buffered19/未接受6，MAC部分frame8/56bytes保存；修正分析另存，不重跑成功模擬。
- Host097620/620、595source pre/post PASS；847global terminal/owned0，shared/歷史/protected/P3/license保持；無新synthesis/完整FFT/CRC/板卡/RF。

## 前五個 blockers

1. 五個bounded fault/cancel門檻已過；完整return assembly尚未OOC/整板映射，actual clock/reset/外部IO CDC/PNR仍未完成，P3兩MAC aliases未unique。
2. 事件送達僅model IPC；實際DMA/firmware length、BSP/MMIO/cache/IRQ/buffer ownership/peer及fault delivery未綁，原recv仍只回status。
3. 長時段持續容量與Production12TB/25ms未qualified；模型IPC會暫停clock，既有Host往返141～689ms全數超過25ms。
4. 取消僅binary C actor，已提交HRT可能繼續完成；全域legacy取消、實際TX中止與RF_STOP未qualified，MACfault會fence兩TX lanes並留下部分frame。
5. 目前BOOT/session UNKNOWN；continuous RF video/visualization/相干fan RD未驗收，實板/RF須當次授權。

## 下一個安全動作

在新results root做完整return assembly的OOC資源與clock/reset/CDC核對，再綁actual firmware DMA實收長度、buffer ownership、cache與IRQ。沿用已保存fault/cancel107wire與舊68wire證據，不重跑成功XSim/完整FFT/CRC、不重開P3；無板卡/部署/RF操作。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261114T035555_94fda180/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
