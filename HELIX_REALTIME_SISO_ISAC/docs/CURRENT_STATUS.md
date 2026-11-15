# HELIX 目前狀態

更新：2026-11-15T11:05:39.971771+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `ef33d071509850af101e3b3895cc84eced91e507`。
Checkpoint：`20261115T110539_6771746e`；source pins：935。

TCC1 direct reset preset修正通26instances/35banks/16probes，舊29banks byte一致；新OOC/review消除LUTAR-1、scoped模型WNS+.014ns，Host1531097通。接續profile frontend/backend與同SDK完整continuous；physical/影片/RD待。

## 已完成的驗收門檻

- TCC1 CTRL reset-event改為direct ctrl_resetn async preset、ever_up只作同步cold-clear/poison判斷。實際owner＋vendor XPM的新26instances/35banks/16reset probes通，raw短pulse在CTRL停鐘時可保留。
- cold首次released CTRL edge清raw event而不poison；warm event在下一CTRL edge保留fault，matching release/新命令不會clear/rearm。Held bank、partial lane與queued ARM身份保留，ACK非RF_STOP；100ps是模型刺激，非實體pulse width規格。
- 舊29個frozen banks逐byte一致，另六份新reset banks經同一consumer核對；底層RF owner、wrapper與44-word ABI未改。完整sameSDK continuous與physical仍未完成。
- 新OOC003/review003實際FDPE PRE只接LUT1反相top ctrl_resetn；LUTAR-1已移除。1768data bits保留4.069ns上限/8first-stage例外/14級間受檢，1776跨域端點完整，scoped整體WNS+.014ns、CTRL+8.439ns，無waiver/clock groups。
- Host1531097/1097、source935前後一致；final audit4572pins/preHost2329pins、2492registry全terminal/owned0。Current publications另放reset validation root，舊CDC publication/receipts、shared80/protected3/六歷史descriptors/lic/BSP/原DCP不變。
- 本輪新RTL simulation1/OOC synthesis1/新DCP review1，沒有FFT/CRC/MATLAB/板卡/RF/部署或原P3開檔。RF/整體+.014ns餘裕很小，實體reset recovery/removal/I-O/clock map/PNR仍未驗收。
- 既有同SDK/HSC/MAC→原P3/IFFT/CP/FIR有限兩框及數值基準保持，仍需profile frontend/backend及完整continuous合流。SD-FEC checkout/P3 query003已成功，原P3額度0，兩MAC aliases/當前BOOT仍UNKNOWN。

## 前五個 blockers

1. TCC1固定profile AXI frontend/Host backend與實際PHY/config bank尚未接上；目前RF profile_valid/version仍是constructed token契約。先核對既有FCG1/profile freeze與symbolic control來源，完成coherent staging/submit/frozen44word read/release及profile identi…（詳見 checkpoint）
2. 新continuous owner尚未與同SDK/HSC/MAC→原IFFT/CP/FIR全鏈合流；需依actual credit送完整grid、綁交易/ownership，驗多框同批numeric/cadence。25ms/長時throughput未驗，cancel/reset ACK非RF_STOP。
3. 僅模型RF/整體WNS+.014ns，實際clock/reset/I-O/PNR/實體CDC未合格。LUTAR-1結構警告已解除，但外部reset pulse/recovery/removal與CTRL停鐘期間立即RF停止均無資格，1768握手warnings保留。
4. SoC/base/reset/IRQ、BSP/完整firmware、DMA/cache/MMU/GIC未閉合；BOOT身份UNKNOWN、兩MAC aliases UNKNOWN，沿保存query/.gen追查，原P3開檔額度0。
5. 完整TX/RX同批live閉環、真camera/phone、長時RF影片與相干Range-Doppler未驗；整合/physical gates後仍須當次明確授權的板卡/部署/RF/接線驗證。

## 下一個安全動作

核對既有FCG1/profile freeze與symbolic AXI frontend/backend來源，確認TCC1對profile identity的實際候選接點，實作coherent staging/submit/frozen44word read/release的控制前後端，再接同SDK完整continuous。新root與source pins，保留本輪原收據；原P3額度0，無板卡/部署/RF。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261115T110539_6771746e/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
