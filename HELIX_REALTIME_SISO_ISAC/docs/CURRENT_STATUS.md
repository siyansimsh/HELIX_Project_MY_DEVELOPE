# HELIX 目前狀態

更新：2026-11-14T22:06:34.780729+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `9ff48c95221296db2a05df3f1b9f1fbb333d7092`。
Checkpoint：`20261114T220634_13b93bdd`；source pins：798。

Exact4.900GHz/30kHz連續SISO ISAC持續開發：單DMA/HPR/fullFFT/MAC與LWE逐筆完成離線已通；接續正式mixed supervisor、SoC/BSP/firmware與physical，Live Video/RF視覺化/相干RD仍待驗收

## 已完成的驗收門檻

- Exact4.900GHz/30kHz continuous SISO ISAC仍ACTIVE；SD-FEC/P3唯讀query已通，原P3開檔額度0。本批板卡/RF/部署0，current BOOT/session UNKNOWN。
- 新ps_dma_completion_island保持reference ETH DMA stream與UDP共phy_tx_clk、AXI-Lite分開；原parser/serializer/MAC/owner不改，單S2MM/MM2S與同HPR owner9frames/8HRT/1ASCII。
- Legacy lane1共ARP/PS/RF：被動origin queue保存實際LAST來源，按原MAC完成順序退列；LWE lifetime/RX ticket/global TX seq/value核對，無時間戳配對。正常4個lane1完成中PS只有1個ticket6。
- 新C consumer先提交並讀回RX/TX/value再MM2S，讀32word frozen bank後HPR finish/LWE ACK；同次cafe0005/retired1。正常IRQ只輸出UDP，fatal納入既有fence category14；未配置base/GIC。
- 16現版RTL情境涵蓋來源/計數/queue/錯值/錯ticket/timeout/reset；8C測試含保存RTL bank、callback錯誤與ACK不確定性。相同value的RX6/TX6及RX9/TX8分開，不要求RX與TX相等。
- 同次81原VHDL FFT15360inputs/12180selected/97440B同tap、24FCS/owner8,4,12，8HRT仍由原HWE逐筆核對，C與FFT重疊。DMA/cache/device仍Host fakes，非正式mixed HDS。
- 本階段2個fulltop attempts，首個fixture宣告compile FAILED未啟動actor/FFT，第二個完整PASS；unit001compile FAIL/002較早PASS/003現版分開保存。新C library1/A53 object1，無firmware link/IP/synth/CRC。
- Host128完整848/848 PASS/current798；unit793/native795/full797分開sealed，1462registry terminal/owned0。Shared80/歷史6/protected3/4既有binaries/license/P3/BSP/23posthash不改。

## 前五個 blockers

1. 正式mixed supervisor尚未將HPR接HDS deadline/HDTX owner、HWE與LWE完成來源、完整fault/stop與DMA quiescence；原sendUDPcmd待受控reply adapter。當前DMA completion/cache/device仍Host fakes。
2. SoC control/fault/DMA/LWE CSR實體base allocation、正常IRQ CDC/PS GIC/deferred handler與CPU abort/stalled-MMIO未完成；保留HPM1既有25targets/SM M03及reference ETH DMA clock/reset/SmartConnect，B0020000未配置。
3. 完整firmware/startup/main/linker/保留DDR/MMU/cache/IRQ尚缺；新LWE只有A53 object。新完整top故障矩陣、OOC/RAM/INIT/CDC/reset/I-O/PNR未完成，既有局部結果不能升級。
4. 長時多grid/容量外/25ms/power-loss、同top fresh MATLAB CRC/JPEG/真實camera與相干fan RD未驗；模型clock會在IPC間停，不能作wall-time/RF deadline。正常frame reset前partial delivery不代表rollback。
5. Current BOOT/session UNKNOWN；continuous RF video/真實camera-phone與真實RF相干RD未驗收，P3兩MAC aliases仍UNKNOWN，原P3開檔額度0。新板卡/部署/RF/接線須當次明確授權。

## 下一個安全動作

整合正式mixed supervisor：同HPR RX owner接HDS bounded deadline/HDTX global TX owner；HRT採HWE、4byte採LWE，明確保留RX ticket/control sequence/global TX sequence差異，完成fault/stop與受控原handler reply adapter及DMA quiescence。接續新top fault matrix、SoC base/GIC/BSP/完整firmware與OOC/RAM/INIT/CDC/PNR。原P3不再開檔；板卡/RF須當次授權。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261114T220634_13b93bdd/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
