# HELIX 目前狀態

更新：2026-11-15T02:27:32.605261+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `6fd7e637891ceb5c87ac228962985863ca402cb5`。
Checkpoint：`20261115T022732_2f238156`；source pins：866。

Exact4.900GHz/30kHz continuous SISO ISAC：HSC/HBM C單RX owner＋fresh LWE ACK16/4032與16400/fullFFT/Host1000模型通；接續unpaced burst/真DMA/loader/firmware/SoC，Live Video/RF/RD待驗。

## 已完成的驗收門檻

- Exact4.900GHz/30kHz continuous SISO ISAC仍ACTIVE；P3 query已通且開檔額度0，本輪板卡/RF/部署0，current BOOT UNKNOWN。
- 新增HBM C backend與HSC controller，重用HFS/HMS/HPR/HDRX/HDTX/HSU；pristine bind/atomic commit/readback與clock/deadline/call bounds。原C/RTL不改，Native32與2個A53 ET_REL objects通，未firmware link。
- loadSSB在實際RX lease內先ENTER，ACK16由普通HMS/LWE退休後才arm bulk；同一HDRX owner raw tickets直接給HSU檢查再copy，loader pending不arm，fault先閉gates/雙stop再abort、不回收buffer。
- Full0034032 canonical與00416400(8192/8192/16)各完成15360in/12180FFT/97440B grid後跑真HSC/HBM C＋fresh PBM1/LWE，data SHA相同；load RX10/ACK TX10，下一RX12或14/TX11，26FCS/lanes[8,6,12]。
- S2MM ready只在actual HDRX_DMA/ticket/cap8192時開一packet、LAST關閉，逐包C/RTL permits核對。輸入paced；IOC/cache/loader仍替身，physical reserved DDR/firmware未建立。
- Full001準備pin覆寫被gate擋、未跑工具；exact預期bytes另存，postimage保留。002wrapper釋放HFS arena被UBSan擋、0FFT input；改獨立allocation，兩FAIL保留。3XSim attempts只有2完整grid。
- Native863/full003865/current004866；新C/header/hbc與同native binary不變。canonical後僅修診斷kind/tx_started與General runtime scratch目的地，AST差異封存；6libs PID/inode/maps/SHA核對，舊QA不覆寫。
- Host1371000/1000、12已驗收QA/runtime SHA保持；866source/1785registry terminal/owned0、保留2舊weaker witnesses。80shared/6history/protected3/11舊binaries/license/P3/BSP/23posthash保持，無新synth/IPgen/CRC/RF。

## 前五個 blockers

1. Native32與兩fulltop是模型；同一owner/RX8192已驗，但真實S2MM/MM2S IOC/cache/共享engine identity、reserved DDR/MMU/實際allocation與SDK transport仍未接；stream LAST與permit不等於實體DMA完成。
2. 原Host無pacing burst尚未接同一HSC actor，bulk in-flight停鐘/IRQ/DMA error完整RTL矩陣仍缺。DMA1/LBM非阻塞loader、handler/trigger實體副作用與bounded stop/abort尚待，loader替身不能宣稱初始化實板完成。
3. PBM1仍UDP-domain logical CSR；無PS AXI converter/base/GIC/IRQ CDC、CPU abort/stalled-MMIO、DDR/cache/startup/main/linker/完整firmware。保留HPM1既有25targets/SM M03，B0020000未配置。
4. 新full top尚未OOC/完整clock-reset-I/O/CDC/INIT/PNR/timing閉合。長時multi-grid/physical25ms、fresh MATLAB CB/TB CRC/JPEG、真camera與相干RD未驗，modelclock不能替代RF slow-time。
5. Current BOOT/session UNKNOWN，continuous RF video/camera-phone/fan RD未驗收；P3兩MAC aliases UNKNOWN、原P3額度0。板卡/部署/RF/接線須當次明確授權；歷史與Host/model成功不授予當前實板資格。

## 下一個安全動作

用同一HSC actor驗證原Host tight burst與bulk in-flight故障，再接真實DMA0 RX/TX的IOC/cache/共享engine與reserved DDR，建立DMA1/LBM非阻塞loader及handler/trigger副作用契約；保持單owner、exact ACK退休與fault buffer隔離。之後完成PS AXI CDC/base/GIC/CPU abort/MMU/startup/linker/firmware和newtop physical。原P3不再開檔；板卡/RF須當次授權。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261115T022732_2f238156/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
