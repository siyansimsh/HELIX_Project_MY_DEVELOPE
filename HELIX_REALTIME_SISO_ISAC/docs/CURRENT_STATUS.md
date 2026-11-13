# HELIX 目前狀態

更新：2026-11-14T03:32:53.130932+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `46697d472760e15ac8f10fc4e76455c51f58dda9`。
Checkpoint：`20261114T033253_e6316b6b`；source pins：590。

Exact4.900GHz/30kHz continuous SISO ISAC：同次返程MAC與matching C TX completion已離線接通，接續fault/cancel/持續容量與實際firmware

## 已完成的驗收門檻

- P3唯讀證據保持：TX7292rows/889MAC C-pins，兩aliases未unique，原P3開檔額度0。
- 完整FFT/FCG1/RXR1/MAC及SM scoped CDC證據保持；Critical0/setup0/WNS+2.962僅OOC model，非physical資格。
- 新同次返程68wire/FCS：6PS四bytes/58SMpackets/2HRT/2ARP，IP/UDP checksum、source payload及frame owner/padding逐筆核。
- HRT有獨立MAC owner lane；2matching digital TERM事件後C才退休pending，HRE admission受pending限制，正常finalfault0/pending0/seq2。非peer ACK。
- 同次202新RTL callbacks/2原VHDL register writes；fault批0target、fault後2PS及其reply可續。原readReg device/send仍Host stub。
- 兩批各1553upload/113constructed return exact/0hidden；case0有679MACstall cycles，case1只測RXqueuefault/0MACstall，組合未qualified。
- 001static-task race FAIL及002舊分析過度要求FAIL保存；002模型/C七commands0，saved analysis另存PASS，不改002/不重跑成功XSim。
- Host096612/612、590source pre/post PASS；836global terminal/owned0，shared/歷史/protected/native/P3/license/14posthashes保持，無新RF/部署/synthesis/FFT/CRC。

## 前五個 blockers

1. 返程happy path已到數位MAC；TX fault/late completion/cancel與C owner、RXfault+MACstall組合及長時段持續容量尚未驗收。
2. 事件送達僅model IPC；實際DMA/firmware length、BSP/MMIO/cache/IRQ/buffer ownership/peer及fault delivery未綁，原recv仍只回status。
3. 新return assembly尚未OOC/整板映射；actual clock/reset/外部IO CDC/reset/PNR未完成，P3兩MAC aliases未unique；模型IPC會暫停clock。
4. Production12TB/25ms、取消與RF_STOP未qualified；既有Host往返141～689ms，全數超過25ms。
5. 目前BOOT/session UNKNOWN；continuous RF video/visualization/相干fan RD未驗收，實板/RF須當次授權。

## 下一個安全動作

沿用return002保存wire/C證據；以新bounded fixture核TXfault/late-completion/cancel與C owner，補RXqueuefault+MACstall組合，再做return assembly資源/clock/reset及實際DMA/BSP/cache/IRQ/ownership綁定。不重跑已完成FFT/CRC或成功return002、不重開P3；無板卡/部署/RF操作。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261114T033253_e6316b6b/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
