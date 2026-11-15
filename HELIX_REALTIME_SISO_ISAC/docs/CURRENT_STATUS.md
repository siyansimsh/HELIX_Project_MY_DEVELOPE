# HELIX 目前狀態

更新：2026-11-15T10:34:26.266753+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `7cd880e896ec28c4c63f276a52305c1bbf2d5cc6`。
Checkpoint：`20261115T103426_e1239749`；source pins：930。

TCC1 coherent command/status元件20instances/29banks、Host1511079通；wrapper RF/CTRL內部WNS+.014/+8.439ns，跨域約束待審。接續scoped CDC/profile frontend與同SDK完整continuous；physical/影片/RD仍待。

## 已完成的驗收門檻

- 同SDK/HSC/MAC→原P3/IFFT/CP/FIR有限兩框模型與同批數值已通；TCC1 continuous owner及小容量ledger timing/31-port lockstep通。完整continuous全鏈尚未合流，非實體RF影片。
- 新增coherent command/status元件接實際TCC1 owner＋原廠XPM：20instances/29banks通，360-bit immutable request、雙704-bit回覆完整後才發布44-word frozen bank。底層owner未改。
- ARM效果/epoch/nonce/profile驗證後才開資料准入；停RF/CTRL clock、reset、stale context、錯cookie/release/profile、partial lane及cancel通。live output時cancel ACK仍有valid，ACK非RF_STOP。Profile token為constructed RF-domain契約，未綁實際PHY bank。
- wrapper OOC002 blackbox0，RF4.069ns內部WNS−.192→+.014ns、CTRL10ns內部+8.439ns；9529FF INIT0。Raw all-clock−.281ns與1768 CDC warnings待scoped review，whole-wrapper timing/physical未合格。無慢clock/false path/PNR。
- cdc001/002 FAILED保留；002→003僅XPM scalar binding改動，25banks/manifest/final/send-ACK trace逐byte一致，52vendor assertion errors→0，vendor source與assertions未改。004另補activation/cancel情境。
- Host1511079/1079、source930前後一致；final audit6754pins、preHost4543pins、2470registry全terminal/owned0。Shared80/protected3/六歷史descriptors、lic/BSP/原DCP及舊收據保留，無RF/板卡/部署。
- SD-FEC checkout及P3 query003已成功；舊context唯一授權根因與兩MAC aliases仍UNKNOWN，原P3開檔額度0、目前BOOT UNKNOWN。Resume優先本精簡狀態，歷史只按需追查。

## 前五個 blockers

1. CDC元件功能已通，但1768 held-data warnings與raw all-clock−.281ns尚未scoped review；RF內部+.014ns餘裕很小。需核對新candidate DCP實際同步器/資料端點、held-data時限與約束，不能用整組false path冒充閉合。
2. TCC1尚無固定profile的實際AXI frontend/Host backend與PHY bank binding；目前抽象CTRL request與constructed profile token不是實體MMIO。需保持cookie/nonce/epoch/frozen bank及取消語義。
3. 新continuous owner未與同SDK/HSC/MAC→原IFFT/CP/FIR全鏈合流；需依actual credit送完整grid、綁交易/所有權，做多框同批數值與cadence。25ms/長時throughput未驗，cancel ACK不是RF_STOP。
4. SoC/base/reset/IRQ、BSP/完整firmware與DMA/cache/MMU/GIC、PNR/I-O/整板timing未閉合；BOOT身份UNKNOWN、兩MAC aliases UNKNOWN。只能沿保存query/.gen追查，原P3開檔額度0。
5. 完整TX/RX同批live閉環、真camera/phone、長時RF影片與相干Range-Doppler未驗；需先完成整合/physical gates，再安排當次明確授權的板卡/部署/RF/接線驗證。

## 下一個安全動作

沿新CDC OOC002 candidate/report核對實際同步器與held-data端點，制定有證據的scoped CDC約束並保留raw報告；再接固定profile frontend/backend與同SDK完整continuous。新root保留原收據，不重開原P3、不做板卡/部署/RF。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261115T103426_e1239749/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
