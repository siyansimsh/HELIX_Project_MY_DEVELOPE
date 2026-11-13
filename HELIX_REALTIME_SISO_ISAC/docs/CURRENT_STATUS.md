# HELIX 目前狀態

更新：2026-11-14T05:41:15.756693+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `6898f648ddec45cfa101880c2683f0da24cd00df`。
Checkpoint：`20261114T054115_71e31c6e`；source pins：622。

Exact4.900GHz/30kHz continuous SISO ISAC：registered reset launch/domain fence MAC/C與OOC CDC Critical0；接續scoped時序及actual BSP/DMA韌體整合

## 已完成的驗收門檻

- SD-FEC/P3 checkout與唯讀接點盤點保持；150/152 MAC aliases直接對上，兩者待保存TSV/source/.gen離線追查，P3開檔額度0。
- 新registered reset-launch＋各domain兩edge release外層五同次MAC/C案例110wire、505callbacks/5原VHDLwrites，三暖reset causes2/4/1保持且無健康HRTcompletion。
- 原core/guard不改；原7guard units及FAILED CDC001內完成34check domain unit SHA保留不重跑；各3停鐘/12phase probes限unit，不冒充新五case同次。
- 新外層OOC 11179LUT/13379FF/26BRAM/0DSP/0黑盒，CDC Critical由初版111筆→第一修正版2筆→registered launch0；29warnings與KEEP屬性critical保留，model WNS-0.541ns/44failing endpoints未關閉。
- Core1043bits=968共網/65UDP別名/8inner-pruned但topVCC實測/1ARP常數/1unusedLAST；不宣稱所有位元直接共網，無自訂waiver/blanket clock groups。
- 首次CDCfixture有完整native505callbacks但mailbox finalVHDLcounters缺失，teardown競爭FAIL保留；新002/003七commands0，沒有把FAIL升級成PASS。
- 歷史XSA只抽HWH：ETH DMA B0001000、waveform TX DMA B0010000皆simple，ETH IRQ接PS bits0/1；BSP device/GIC IDs與現在BOOT UNKNOWN。
- Host102646/646/current622source前後一致；905global terminal/owned0，shared/歷史/protected/license/P3保持。新FFT/NR CRC/P3open/板卡/RF/部署0。

## 前五個 blockers

1. 新candidate CDC Critical0仍有29warnings、model WNS-0.541ns/44failing endpoints及KEEP屬性critical；需逐endpoint核reset-launch/sync INIT與SM Gray/scalar scoped timing，physicalclock/reset/IO/PNR未qualified。
2. Actual DMA實收長度、BSP/MMIO/cache/IRQ/buffer ownership/peer與new CSR/fault通知未綁；模型C清logical pending不證明DMA已quiescent、可釋放buffer或RF_STOP。
3. 長時段持續容量、production12TB/25ms未qualified；既有Host141～689ms超25ms，fixtureIPC暫停clock，不能外推實體deadline或graceful drain。
4. 現在BOOT/session UNKNOWN，歷史HWH只供架構輸入；新外層未整板PNR，P3兩MACaliases仍未unique，不由舊DCP推定新設計可部署。
5. Continuous RF video、實際相機/手機與相干fan RD完整目標未驗收；最終有界上板/RF需當次明確授權。

## 下一個安全動作

以新candidate own DCP唯讀核對reset-launch/sync INIT、每個timing endpoint及core/sm scoped Gray/scalar規則；保留Gray與級間timed，不用blanket waiver。再從歷史HWH/Vitis生成隔離BSP，綁actual DMA實收長度、IRQ/cache/buffer ownership與peer並crossbuild。保留所有已完成結果，不重跑舊XSim/FFT/CRC、不重開P3；目前無板卡/部署/RF。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261114T054115_71e31c6e/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
