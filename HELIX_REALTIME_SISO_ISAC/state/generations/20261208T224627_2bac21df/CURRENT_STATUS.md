# HELIX 目前狀態

更新：2026-12-08T22:46:27.665113+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `6fa6092f3413c29870e0ec07dcc2cd912c0fbc33`。
Checkpoint：`20261208T224627_2bac21df`；source pins：1102。

同一整合 routed 20656f34… 保有 117 子件與 027 兩格。已量五個暖停止起點、44 個 RAM 寫入使能及兩個發布位元。一般故障可在 DAC 封鎖前再出現兩個 RF 緣。

## 已完成的驗收門檻

- V3 實機 conducted，iPhone 經 Tailscale HTTPS 送圖到 dashboard。續期 yes／no，180+120=300 s，165 JPEG／160 RD，5 次 SENSE 降級。暖機後相鄰 COMM 平均 1.781 s，p95 2.110 s。
- 本次 P3PDUA_20261208_BOOT01 boot gate PASS，16/16，穩態 15 窗 pilot SNR 中位 25.60 dB，全 16 窗 EVM 平均 5.49%。檔案 producer 的 120 s 實機對照為 60 JPEG／60 RD，degraded 1。
- V3 RELEASE 競態已按 generation 修正（bd5464dc1）。修正前實機第 7 張 JPEG 後發生 ENOENT；修正後 OFFLINE_SHIM iPhone 55 JPEG、實機 iPhone 165 JPEG，兩場皆以 SECONDS_LIMIT 收尾。
- 本流程首次在實機 RF 期間擷取 ILA 並完成校準。_05 的 A/E 零 RF 預演通過，conducted 診斷 S4 COMPLETE 16/16、capture FULL、校準 CONFIRMED。IDLE=0、PROCESS=1，sym 13，count 1088..1095，markers 1024/124800。
- ILA 的 Vivado Python 路徑及 native loader 問題已修正。真實 Vivado 離線自檢通過，首次實板操作前先驗證 Host 子程序環境，現場 discover 後執行唯讀 dryrun。
- 本次 boot 於臺北時間 22:11:35 斷電。收工時 UART、pcap、K1、BOOT_NOTES 四檔 SHA 已重算，12/08 場次及版本對照見 EXPERIMENT_INDEX.md 與 DECISIONS.md。

## 前五個 blockers

1. 五次實機 SENSE 降級、暖機後更新間隔的長尾，以及 ILA marker 與 demod 的時序仍待分析。
2. OTA 風扇測試尚待安排與當次授權。
3. P3PD 獨立 GTK RDGUI 繪圖仍會停滯，列低優先。V3 網頁 dashboard 使用獨立顯示路徑。

## 下一個安全動作

推送 GitHub（由操作者執行） → DEGRADED／延遲／ILA 時序分析 → OTA 風扇測試 → 向老師報告 → 論文 rev3。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261208T224627_2bac21df/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
