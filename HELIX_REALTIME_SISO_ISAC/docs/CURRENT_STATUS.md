# HELIX 目前狀態

更新：2026-11-15T10:51:02.947370+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `3c144efb697702a9e8b4b5c080b45c76cf09d347`。
Checkpoint：`20261115T105102_ee610e6b`；source pins：935。

TCC1全部1776mapped跨域端點完成scoped模型審查，1768資料bit/8first-stage例外/14級間、模型WNS+.014ns；Host1521091通。新見reset_event LUTAR-1，先修reset再frontend/fullSDK continuous；physical/影片/RD待。

## 已完成的驗收門檻

- TCC1實際owner＋XPM控制元件20instances/29banks已通；同SDK/HSC/MAC→原P3/IFFT/CP/FIR有限兩框及數值基準保留。完整continuous全鏈/實體RF影片仍未完成。
- 新OOC002副本全部1776跨域端點已分類：1768資料bit逐bit保留4.069ns上限與bus skew，僅8first-stage例外，14接收級間仍受檢；22個ASYNC_REG及primitive/type/INIT逐byte不變。
- 模型RF/CTRL/整體WNS+.014/+8.439/+.014ns，data最小slack3.832ns、級間3.773ns；1768 CDC warnings原樣保留，無waiver/clock groups或被忽略的例外。僅scoped model review，不是physical CDC/PNR/I-O qualification。
- review001的空集合假設FAILED、review002的來源Q/ignored-slack假設FAILED保留；002工具rc0且完整輸出已封存，新analysis001按實際launch C/專用ignored selector重驗PASS，0新Vivado，未重跑已完成工具。
- 方法學另見reset_event LUTAR-1一筆：多輸入LUT驅動async preset，須修lifetime latch；目前無實體glitch證據。報告另列1000筆missing I/O delay，RF+.014ns餘裕很小，整板/physical仍待。
- Host1521091/1091含12個current validator units、source935前後一致；final audit5198pins/preHost2973pins、2481registry全terminal/owned0。Shared80/protected3/六歷史descriptors/lic/BSP/原DCP與舊receipts不變。
- 本輪新Vivado3次、synthesis/FFT/RTL simulation/板卡/RF/部署各0。SD-FEC checkout與P3 query003已成功；原P3額度0，兩MAC aliases/舊context唯一根因/當前BOOT仍UNKNOWN。

## 前五個 blockers

1. reset_event的LUTAR-1結構警告待修：非同步preset由多輸入LUT驅動。先核對cold/warm reset及停CTRL clock語義，改direct reset-event latch而保留held bank/ownership poison，再fresh simulation/OOC/scoped review；尚無實體glitch證據。
2. RF內部/模型整體僅+.014ns餘裕，尚無正式clock/reset/I-O/PNR/實體CDC資格。1768warnings已完成模型握手/有界資料審查，但不能移植此policy到新top或當實板安全證明。
3. 固定profile AXI frontend/Host backend及實際PHY bank尚未接上；新continuous owner仍未與同SDK/HSC/MAC→IFFT/CP/FIR全鏈合流，需actual credit/交易/ownership、多框同批numeric/cadence。25ms/長時throughput未驗，ACK非RF_STOP。
4. SoC/base/reset/IRQ、BSP/完整firmware、DMA/cache/MMU/GIC未閉合；BOOT身份UNKNOWN、兩MAC aliases UNKNOWN，只沿保存query/.gen追查，原P3開檔額度0。
5. 完整TX/RX同批live閉環、真camera/phone、長時RF影片與相干Range-Doppler未驗；整合/physical gates後仍須當次明確授權的板卡/部署/RF/接線驗證。

## 下一個安全動作

先修TCC1 command port的reset_event非同步preset結構，保持cold/warm reset、停CTRL clock、在途命令/held bank及retained fault語義；以新root驗實際RTL/vendor XPM、OOC與mapped CDC，保留本輪原收據。再profile frontend/backend與同SDK完整continuous。無原P3重開/板卡/部署/RF。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261115T105102_ee610e6b/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
