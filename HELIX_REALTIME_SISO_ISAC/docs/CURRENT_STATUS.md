# HELIX 目前狀態

更新：2026-11-14T04:19:19.345120+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `4d2a91d8bd8fc267439ae4a250fe46c60c1b9b48`。
Checkpoint：`20261114T041919_66f85e42`；source pins：602。

Exact4.900GHz/30kHz continuous SISO ISAC：完整legacy RX/return assembly資源與邊界已核，接續新top行為/reset/CDC及實際firmware整合

## 已完成的驗收門檻

- P3唯讀證據及舊FFT/FCG1/RXR1/MAC/SM門檻保持；P3兩aliases未unique，原開檔額度0，沒有再開檔。
- 新增完整legacy sharedRX/UDP/雙向SM/return/一原MAC top，OOC11148LUT/13368FF/26BRAM/0黑盒；DSP/CPU/PHY在外部。
- 67組1043bits分開核：968共網、65pruned aliases、9constants、1未使用RF-upload LAST；SM依owned geometry重建LAST，非保留輸入TLAST。
- 13426實際FF/BRAM clock pins=12796UDP/470RX/160RF；8947reset endpoints=8808UDP/113RX/26RF，僅model netlist枚舉。
- CDC Critical0/29Warning/5Info；setup41/WNS-.327及KEEP屬性critical warning仍保存，未waive、未套舊SM例外或PNR。
- 先前5fault/cancel cases107wire/430callbacks/4原VHDL writes保持；新top移除fixturegates並明列RX/RFreset，其自身行為與independentreset尚未驗收。
- Resource後constant-alias query FAIL根收據保持；新ownDCP唯讀query及saved analysis另存，未resynth；找到歷史XSA/Vitis2022.2 compiler/AXIDMA sources，非BSP/BOOT綁定。
- Host098627/627、602source前後一致；851global terminal/owned0，shared/歷史/protected/P3/license保持。1新OOC/1ownDCPquery，無新XSim/FFT/CRC/板卡/RF。

## 前五個 blockers

1. 新完整legacy assembly自身尚未behavioral與independentreset驗收；fixture TX/return gates移除，RX/RF reset獨立，peer仍TEST-NET，DSP/CPU/PHY外部。
2. Model setup41/WNS-.327、29CDCwarnings與KEEP屬性critical待處理；舊SMscoped rules未移植到新hierarchy，MAC RX同步器/CE crossing及actualclock/reset/IO/PNR未qualified。
3. Actual DMA/firmware length、BSP/MMIO/cache/IRQ/buffer ownership/peer/fault delivery仍未綁，原recv只回status；Vitiscompiler/AXIDMA多版本及歷史XSA只是可用輸入。
4. 長時段持續容量、Production12TB/25ms及RF_STOP未qualified；既有Host141～689ms超25ms，C-only cancel不等於TX撤回或全域legacy取消。
5. 目前BOOT/session UNKNOWN；P3兩MAC aliases未unique；continuous RF video/visualization/相干fan RD未驗收，實板/RF須當次授權。

## 下一個安全動作

以新fixture驗證此assembly自身行為與reset邊界，逐endpoint處理SM/MAC的model CDC/時序及KEEP屬性警告，再核歷史XSA HWH與Vitis/BSP的DMA實收長度、IRQ、cache、buffer ownership及實際peer綁定。保留已完成source/收據，不resynth已完成001、不重跑舊XSim/FFT/CRC、不重開P3；無板卡/部署/RF操作。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261114T041919_66f85e42/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
