# HELIX 目前狀態

更新：2026-11-14T01:31:10.401119+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `d5c2bb6548b22792ddea06d706b680ddb6ccff39`。
Checkpoint：`20261114T013110_57e4e77a`；source pins：565。

Exact4.900GHz/30kHz continuous SISO ISAC：新SM雙向離線與限定CDC review完成，接續C事件／ASCII／firmware整合

## 已完成的驗收門檻

- P3唯讀證據保持：TX7292rows／889MAC C-pins，2aliases未unique，原P3 open額度0。
- 共享MAC/C鏈21requests／8replies與11router unit prefix保持；C external-fault79actors／75callback位置已離線核，實際事件送達未接。
- 原41 crossings=36Gray／4reset／1combinational RX-enable；新source register＋INIT0 receiving chain修正Critical CDC-10，套約束前已消失。
- 同次duplex兩clock profiles：每批1553upload／113constructed-return words exact、3transfers、queuefault可續；非ADC／decoder或持續吞吐資格。
- 新fullSM OOC884LUT／1298FF／2BRAM／0DSP/blackbox；MAC與整板assembly外接。
- 限定review：36Gray bits＋101級間paths仍timed，5個單bitfirst-stage例外；WNS+2.962/setup0/Critical0，8Gray warnings保留／無waiver/group。
- 約束前後完整EDIF只差一行serialization timestamp；cell/type/INIT/ASYNC/clock inventory一致，原input DCP不改。
- Host091 591/591 PASS／565source pins；既有FFT/FCG1/RXR1與完整歷史保持，無新RF／decoder／CB-TB CRC。

## 前五個 blockers

1. 實際router fault送達C actor、ASCII命令consumer與返程Ethernet尚待整合；MAC持續容量未驗收。
2. 實際DMA／firmware／BSP／MMIO base、actual length、cache／IRQ／buffer ownership及peer endpoint尚未綁定。
3. 本次僅新SM OOC限定CDC review；actual clock/reset binding、外部IO CDC/reset與整板PNR未完成，P3兩MAC aliases仍未unique。
4. Production12TB／25ms、取消與RF_STOP未qualified；既有Host往返141～689ms，全數超過25ms。
5. 目前BOOT/session UNKNOWN；continuous RF video／visualization／相干fan RD未驗收，實板／RF須當次授權。

## 下一個安全動作

沿用duplex003與CDC review003；接同次router fault至C actor、原ASCII consumer與實際DMA/firmware契約，再組裝返程網路與MAC持續容量。實際clock/reset/整板PNR另核；不重跑完成FFT/CRC/C replay、不重開P3，無板卡／部署／RF操作。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261114T013110_57e4e77a/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
