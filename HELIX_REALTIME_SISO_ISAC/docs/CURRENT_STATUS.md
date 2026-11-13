# HELIX 目前狀態

更新：2026-11-14T03:08:38.605414+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `6d81c5b6b1425c31295528fca690791692b061e1`。
Checkpoint：`20261114T030838_b30ce760`；source pins：586。

Exact4.900GHz/30kHz continuous SISO ISAC：同次MAC/ASCII/C事件已離線接通，接續返程TX completion與實際DMA/firmware

## 已完成的驗收門檻

- P3唯讀證據保持：TX7292rows/889MAC C-pins，兩aliases未unique，原P3開檔額度0。
- 完整FFT/FCG1/RXR1/MAC與SM scoped CDC證據保留；Critical0/setup0/WNS+2.962僅OOC model，非physical資格。
- 新同次MAC/C fixture完成9event ACK：6筆新PS各19bytes、2完整HRE、1router sticky fault，按case/sequence/length綁定非保存回應重播。
- 第一HRE經75新RTL mailbox callbacks完成1原VHDL register write並產生pending HRT；第二HRE零新增I/O拒絕，未代填TXcompletion。
- Router fault在model cycle2293交C確認latch；fault後2PS可續，該actor僅26bootstrap callbacks、0target request。非實際firmware/IRQ。
- 新兩批各1553upload/113constructed return exact、0hidden；22/28 MACframes、20legacy rawframes/3PS/1ARP-FCS保持。
- Host095完整604/604 PASS，586sources pre/post相同；Host094兩個新查核reader/欄位失敗保存，未重跑成功模擬。
- 820global terminal/owned0；shared80/歷史6/protected3/native/P3/license/14generated posthashes保持，無新RF/部署/完整FFT/CRC/synthesis。

## 前五個 blockers

1. Pending HRT、ASCII reply與SM return尚未接回TX Ethernet；需matching TXcompletion才能退休C pending，背壓下admission/持續容量未驗收。
2. 事件送達僅model IPC；實際DMA/firmware length、BSP/MMIO/cache/IRQ/buffer ownership/peer及fault delivery未綁，原recv仍只回status。
3. 實際clock/reset binding、外部IO CDC/reset及整板PNR未完成；P3兩MAC aliases仍未unique，模型clock會因IPC暫停。
4. Production12TB/25ms、取消與RF_STOP未qualified；既有Host往返141～689ms，全數超過25ms。
5. 目前BOOT/session UNKNOWN；continuous RF video/visualization/相干fan RD未驗收，實板/RF須當次授權。

## 下一個安全動作

沿用legacy_control002的同次事件/AXM與原MAC TX候選，將pending HRT、ASCII reply及SM return接回TX；只用matching wire completion退休C pending，驗證背壓中admission。再綁實際DMA長度/BSP/cache/IRQ/ownership。保留未完成整板clock/reset/PNR；不重跑完成FFT/CRC、不重開P3，無板卡/部署/RF操作。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261114T030838_b30ce760/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
