# HELIX 目前狀態

更新：2026-11-13T23:59:33.845718+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `3a1488f559932a221752d6503f0bd2cc86c61e0d`。
Checkpoint：`20261113T235933_4345a021`；source pins：526。

Exact4.900GHz/30kHz continuous SISO ISAC：共享RX與C外部fault候選完成離線驗證，接續legacy consumers及事件送達

## 已完成的驗收門檻

- P3唯讀盤點：TX7292rows前後相同／889MAC C-pins；保存4筆promoted controls，2原aliases仍未unique，open額度0。
- 共享RX＋原MAC/C/target/TX：21Host／8reply／13未受理；8legacy frames全74bits等於同次MAC，原legacy consumers尚未執行。
- 11router unit prefix已保存（outer002仍FAILED）；003沿用同DUT/TB，不重跑。Queue/fault/heldVALID/missingLAST/push-pop已核。
- Shared OOC2206CLB LUT／3328FF／0BRAM/DSP/blackbox，MAC/PS/C/legacy consumer外接；不授予physical/reset/CDC/25ms。
- C外部fault candidate：79actors／75callback位置／7904保存回應重播，pending identity保持；非實際router送達或RF_STOP。
- Host087 576/576 PASS、526source pins；完整FFT/FCG1/RXR1既有離線證據保持，CURRENT_STATUS與歷史checkpoint可恢復。

## 前五個 blockers

1. 原RF／ARP／ASCII consumers與MAC mixed-burst容量待整合；C fault介面已驗證，但實際router事件送達仍未綁定。
2. 實際DMA／firmware／BSP／MMIO base、actual length、cache／IRQ／buffer ownership及peer endpoint尚未綁定。
3. 新overlay實際clock/reset／CDC／整板PNR未完成；原P3的MAC TX READY／RX LAST aliases仍不能唯一binding。
4. Production12TB／25ms、取消與RF_STOP未qualified；新Hostfixture141～689ms，全數超過25ms。
5. 目前BOOT/session UNKNOWN；continuous RF video／visualization／相干fan RD未驗收，實板／RF須當次授權。

## 下一個安全動作

沿用共享RX003、002完整unitprefix與79actor C證據；接回原legacy consumers，在新的原MAC mixed-burst/C fixture明確送達router fault，再補DMA/firmware/MMIO binding。不要重跑完成的FFT/CRC或C replay，不重開P3 DCP；無板卡／部署／RF操作。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261113T235933_4345a021/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
