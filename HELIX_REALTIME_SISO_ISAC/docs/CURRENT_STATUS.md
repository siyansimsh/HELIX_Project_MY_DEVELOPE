# HELIX 目前狀態

更新：2026-11-14T23:47:18.641813+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `d1f60dcbc7089a787f9d12f65d21d7f43a7f0fb3`。
Checkpoint：`20261114T234718_296f2c2e`；source pins：826。

Exact4.900GHz/30kHz continuous SISO ISAC：共用DMA隔離層19C/Host915通；接續guard排程/真實backend模型/handler/SoC/firmware，Live Video/RF/RD待驗。

## 已完成的驗收門檻

- Exact4.900GHz/30kHz continuous SISO ISAC仍ACTIVE；SD-FEC/P3唯讀query已通，開檔額度0。本批板卡/RF/部署0，current BOOT UNKNOWN。
- 新增同actor共用DMA隔離層：pristine HMS先裝RX/TX gate；故障先關gate/poison HMS再讀寫CR，只清RS/IRQ enable；不reset/W1C/LENGTH/cache或回收buffer。
- 兩次完整sweep必須同時觀察雙側RS0/Halted1；Idle/IOC不算停止。真實retained HMS正常HRE/ASCII/no-reply通，prefix1保持、pending0完成/失敗一次，所有後續backend gate無I/O。
- 19C情境含單側halt、RS未清、IO失敗、重入、時鐘倒退/溢位/凍結/逾時；HALTED後仍隔離、無resume/reclaim。寄存器/DMACache/device/MAC event為Host fakes。
- Core與CR/SR-only XAxiDma backend以真實歷史BSP headers編成2A53 objects＋partial；hct_size/hms_stop/memset待firmware link，真實MMIO未執行、guard/fulltop排程尚未接。
- 先前PFS IRQ-first與10fresh PASS tops(9fault/1fullFFT97440B/24FCS)收據不改，actor/guard/原RTL不重編不重跑；本輪新FFT/CRC/synth/P3開檔0。
- Native001 archived PROJECT錯誤0tests，00217C/00319C通；Host131915通後發現003 HALT_QA覆寫來源path偏差，原bytes不可得。修正專屬環境才寫，00419C/Host132後QA SHA不變。
- Host132915/915/current826；native004826 sealed、Host131舊test另綁source archive。1643registry terminal/owned0，shared80/歷史6/protected3/7既有binaries/license/P3/BSP/23posthash保持。

## 前五個 blockers

1. 新DMA停止器的CR/SR目前為Host建構回覆；真實XAxiDma backend僅cross-compile，需受控寄存器模型及IRQ-first guard同actor排程整合。雙側HALTED仍不釋放buffer，不代表AXI/FIFO/MAC/RF_STOP或CPU reset恢復。
2. 原sendUDPcmd直接啟動共用DMA，原ISR會reset共用引擎；受控handler adapter未整合。loadSSB有ACK→同步recvUDP/loadLBM→可能第二回覆，triggerTX/RX有ACK前後MMIO順序，須分階段契約。
3. SoC/PFS/DMA/HWE/LWE實體base/GIC/IRQ CDC、CPU abort/stalled-MMIO與DDR/MMU/cache/startup/main/linker/完整firmware仍缺；保留HPM1既有25targets及SM M03/原ETH DMA clock，B0020000未配置。
4. 新完整top OOC/RAM/INIT/CDC/reset/PNR、長時多grid/容量外/physical25ms、同top fresh MATLAB CRC/JPEG/真實camera未驗；當前DMA/cache/device/MAC events為Host fakes，PS modelclock非RF slow-time。
5. Current BOOT/session UNKNOWN；continuous RF video、camera-phone與真實RF相干fan RD未驗收；P3兩MAC aliases UNKNOWN，原P3開檔額度0。板卡/部署/RF/接線須當次授權。

## 下一個安全動作

將IRQ-first guard與hdq隔離/雙側停止觀察接成同actor fault排程，補真實XAxiDma CR/SR backend的受控寄存器模型與fresh RTL故障驗證。再完成原handler受控回覆、loadSSB分階段ACK/上傳與trigger順序、SoC/PFS/base/GIC/CPU abort/保留DDR/cache/完整firmware及新top OOC/INIT/CDC/PNR。原P3不再開檔；板卡/RF須當次授權。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261114T234718_296f2c2e/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
