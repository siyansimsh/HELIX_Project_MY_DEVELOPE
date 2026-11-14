# HELIX 目前狀態

更新：2026-11-15T03:06:01.065204+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `515fc12cecfa0d66e23e268e92b19f46b16c734a`。
Checkpoint：`20261115T030601_675c1425`；source pins：871。

Exact4.900GHz/30kHz continuous SISO ISAC：原Host unpaced4032/16400＋同HSC/fullRTL完整FFT模型通；接續bulk故障/真DMA/loader/firmware/SoC，Live Video/RF/RD待驗。

## 已完成的驗收門檻

- Exact4.900GHz/30kHz continuous SISO ISAC仍ACTIVE；P3 query已通、原DCP開檔額度0，本輪板卡/RF/部署0，current BOOT UNKNOWN。
- HBM/HSC C單一RX owner已整合普通命令/ACK16/bulk/下一命令；ENTER readback後ACK、exact HMS/LWE退休後接收，loader pending不arm、fault先閉gates雙stop再abort。
- 既有Native32、兩A53 ET_REL objects與paced4032/16400完整RTL通；本輪保留原C/RTL/舊binary/舊QA，不把模型IOC/cache/loader當實體DMA。
- 新增原Host loopback tight burst：4032與16400(8192/8192/16)各用同次完整FFT＋fresh PBM1/LWE/HSC；bulk與下一命令全進RTL後CPU才arm，資料逐byte相同。
- ACK16與readReg6回覆取同次MAC真實FCS bytes；command RX10/ACK TX10，bulk RX11或11..13，下一RX12或14/TX11；26FCS/lanes[8,6,12]/LWE retired3。
- 10Host參考檔與原函式bytes相同，僅test constructor的ephemeral loopback ports/30s timeout；原200ms與physical25ms未驗。兩Host child register-before-exec且wait終止。
- Burst001封存路徑誤作runtime，被lock lookup擋、Host未啟動；固定runtime及KEEP-selected bytes解碼後002/004通；003高位inactive X誤解析FAILED保留，FAILED不覆寫。4XSim/4完整FFT prefixes/2已驗收burst cases。
- Host1381004/1004；871source、1823registry terminal/owned0、舊QA/runtime SHA不變。shared80/history6/protected3/license/P3/BSP與舊artifacts保持。

## 前五個 blockers

1. 真實DMA0 S2MM/MM2S IOC/cache/共享engine identity、reserved DDR/MMU/實際allocation與SDK transport未接；目前仍是單owner stream與device completion模型。
2. 原Host unpaced4032/16400已驗；更大至262144或長時burst未驗，bulk in-flight停鐘/IRQ/DMA error完整RTL matrix仍缺。DMA1/LBM非阻塞loader、handler/trigger實體副作用與bounded abort待接。
3. PBM1仍UDP-domain logical CSR；PS AXI converter/base/GIC/IRQ CDC、CPU stalled-MMIO abort、startup/main/linker/完整firmware未建立；既有HPM1 25targets/SM M03保持，B0020000未配置。
4. 新fulltop未完成physical OOC/clock-reset-I/O/CDC/INIT/PNR/timing；長時multi-grid/physical25ms、fresh MATLAB CB/TB CRC/JPEG、真camera與相干RD未驗。
5. Current BOOT/session UNKNOWN，continuous RF video/camera-phone/fan RD未驗收；P3兩MAC aliases UNKNOWN、原DCP額度0。板卡/部署/RF/接線須當次明確授權。

## 下一個安全動作

先用同一HSC actor補bulk in-flight停鐘/IRQ/壞frame/長度/DMA error故障矩陣，確認先閉gates/雙stop、未完成buffer不重用、loader不誤完成；再接真DMA0 RX/TX IOC/cache/共享engine/reserved DDR及DMA1/LBM非阻塞loader。之後完成PS AXI CDC/base/GIC/CPU abort/MMU/startup/linker/firmware/newtop physical。原P3不再開檔；板卡/RF須當次授權。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261115T030601_675c1425/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
