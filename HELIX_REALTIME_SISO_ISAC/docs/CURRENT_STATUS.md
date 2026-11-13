# HELIX 目前狀態

更新：2026-11-14T00:37:03.925499+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `a49d2920368bc56c9f8a2bea20819043caab22ec`。
Checkpoint：`20261114T003703_0400a550`；source pins：556。

Exact4.900GHz/30kHz continuous SISO ISAC：原legacy RF/ARP三次transfer整合完成，接續跨clock核對與C事件／firmware

## 已完成的驗收門檻

- P3唯讀盤點：TX7292rows前後相同／889MAC C-pins；保存4筆promoted controls，2原aliases仍未unique，open額度0。
- 共享RX＋原MAC/C/target/TX：21Host／8reply／13未受理；8legacy frames全74bits等於同次MAC，原legacy consumers尚未執行。
- 11router unit prefix已保存（outer002仍FAILED）；003沿用同DUT/TB，不重跑。Queue/fault/heldVALID/missingLAST/push-pop已核。
- Shared OOC2206CLB LUT／3328FF／0BRAM/DSP/blackbox，MAC/PS/C/legacy consumer外接；不授予physical/reset/CDC/25ms。
- C外部fault candidate：79actors／75callback位置／7904保存回應重播，pending identity保持；非實際router送達或RF_STOP。
- Host090 584/584 PASS、556source pins；完整FFT/FCG1/RXR1既有離線證據保持，CURRENT_STATUS與歷史checkpoint可恢復。
- 原ARP/IP/UDP與RF consumer接回：正常22／fault28frames，各1553RF words／113LAST／3PS／1ARP reply；3transfers，非持續吞吐資格。
- 原fragmenter負向1536→1622words／hidden86保留；隔離修正後0hidden。Separate UDP/SM OOC零黑盒，SM41跨clock fails仍待核。

## 前五個 blockers

1. RF／ARP consumer已接；ASCII命令parser、MAC持續吞吐與實際router fault送達C actor仍待整合。
2. 實際DMA／firmware／BSP／MMIO base、actual length、cache／IRQ／buffer ownership及peer endpoint尚未綁定。
3. 新SM OOC有41跨clock setup fails；須逐endpoint核CDC，再補實際clock/reset與整板PNR。P3兩個MAC aliases仍未unique。
4. Production12TB／25ms、取消與RF_STOP未qualified；新Hostfixture141～689ms，全數超過25ms。
5. 目前BOOT/session UNKNOWN；continuous RF video／visualization／相干fan RD未驗收，實板／RF須當次授權。

## 下一個安全動作

先核對新SM OOC的41個跨clock endpoints與同步器／約束（只查新candidate DCP，不重開P3）；再接同次router fault至C actor、ASCII parser及DMA/firmware。沿用已完成RTL/FFT/CRC/C replay證據；無板卡／部署／RF操作。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261114T003703_0400a550/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
