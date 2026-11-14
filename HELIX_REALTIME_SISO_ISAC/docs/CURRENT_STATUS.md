# HELIX 目前狀態

更新：2026-11-14T21:34:30.423352+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `0c5face853fc2222ce6d1f273239fbdfe5c4df4e`。
Checkpoint：`20261114T213430_b8d46f97`；source pins：785。

Exact4.900GHz/30kHz continuous SISO ISAC持續開發：reference共同clock的單DMA/HPR/fullFFT/單MAC已通；接續正式mixed supervisor/完成CSR、SoC/BSP/firmware與physical整合

## 已完成的驗收門檻

- Exact4.900GHz/30kHz continuous SISO ISAC目標ACTIVE；SD-FEC/P3唯讀query已通，原P3額度0。本批板卡/RF/部署0，current BOOT/session UNKNOWN。
- Reference BD確認ETH DMA stream與UDP共用phy_tx_clk，pl_clk0只接DMA AXI-Lite。新top預設DMA_ASYNC0用同步frame FIFO，PS AXI clock分開，未為reference同域資料另加CDC。
- 新ps_dma_fault_island以單S2MM/MM2S接HRE/ASCII與HRT/4byte分流；同一retained HPR owner完成9transfers：5×HRE96＋ASCII19＋3×HRE96，RX序號1..9，HRE序號1..8獨立。
- 8筆fresh HRC→原parser/HRE→DMA→C→HRT→同MAC，HWE24word immutable readback先於MM2S，實際MAC事件後HPR完成與HWE ACK；ASCII同次wire回cafe0005。DMA/cache/device仍Host fakes，非正式HDS。
- Reference-clock同次81原VHDL FFT/15360inputs/12180selected/97440B同tap、24FCS/owner8,4,12；C與FFT資料重疊。Unit24涵蓋sync/async、雙來源/滿FIFO/停鐘/格式錯誤/暖reset，保留partial good frame無rollback限制。
- 初期local router fault未關MM2S READY的RTL缺口已修；fixture static task/宣告/ACK觀察器/退出流程/READY排程FAIL原位保存。004units marker失敗另分析不重跑；002async full-grid保存資料分析非reference接線資格。
- 4次fulltop invocation/receipt FFT旗標4，實際完整model grids2：async002外層FAILED＋reference004 PASS；另兩次FFT輸入0。無新C/A53/IP/synth/CRC/P3開檔，正式BSP/physical/25ms仍未驗。
- Host127完整835/835 PASS/current785，unit/full執行784分開sealed；1430registry terminal/owned0。Shared80/歷史6/protected3/license/P3/三舊binary/既有HPR/BSP/23posthash保持，Current精簡恢復入口。

## 前五個 blockers

1. 正式mixed supervisor尚未接HDS deadline/TX owner/完整fault與DMA quiescence；HPR當前由模型提供fake DMA completion。Legacy4byte仍缺真實BSP可用的獨立MAC completion身分/CSR與受控sendUDPcmd adapter。
2. 正式SoC control/fault/DMA CSR/base allocation、PS GIC/deferred handler與CPU abort/stalled-MMIO未完成；必須保留HPM1既有25targets/SM M03與reference ETH DMA clock/reset/SmartConnect。B0020000未allocation。
3. 完整firmware/startup/main/linker/保留DDR/MMU/cache/IRQ尚缺；前階段A53 partial13objects仍有9undefined。新完整top故障矩陣、OOC/RAM mapping/INIT/CDC/reset/I-O/PNR未完成。
4. 長時多grid/容量外/25ms/power-loss、同top fresh MATLAB CRC/JPEG/真實camera與相干fan RD未驗；正常frame reset前可能partial delivery，不能當rollback或physical RF_STOP。
5. Current BOOT/session UNKNOWN；continuous RF video/真實camera-phone未驗收，P3兩MAC aliases仍UNKNOWN，原P3開檔額度0。新板卡/部署/RF/接線須當次明確授權。

## 下一個安全動作

接續reference共同DMA stream clock的正式mixed supervisor：HPR接bounded deadline/TX owner、HRT與legacy4byte各自可核對的MAC completion/CSR、fault/stop與受控handler reply adapter；補新top fault matrix，再做OOC/RAM/INIT/CDC/PNR與BSP/firmware/GIC/保留DDR。保留HPM1既有25targets/M03與ETH DMA clock，原P3不再開檔；板卡/RF須當次授權。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261114T213430_b8d46f97/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
