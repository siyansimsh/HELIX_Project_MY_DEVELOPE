# Roadmap 與驗收狀態

| 工作單元 | 狀態 | 完成條件／下一步 |
|---|---|---|
| H0 repository audit／隔離／Checkpoint | 已實作 | 原子 generation、resume-check、recover-docs、pause；故障注入測試 |
| H1 Saved RF → Dashboard | Host replay 通過 | 同源 raw／TB／JPEG／CFR、Browser onload、Camera/RF bypass 負向 |
| H2 HTTPS Camera ingress | 既有HTTPS接runtime service；正式getUserMedia／upload UI的Chrome假裝置6 CRC／6 onload，本機CA／SAN／LAN address／角色通過 | 真實手機信任CA、遠端可達性與實體鏡頭仍需現場驗證 |
| H3 Canonical Camera TX encoding | 共用RuntimeCoordinator／CLI start-runtime，HTTPS Camera→單encoder process→dynamic native TX、early-END／空END／V1回歸通過 | 限synthetic loopback；跨TB nrDLSCH重用、長期資源與Host效能未完成 |
| H4 Persistent Host decoder／Dashboard | runtime9 CRC／3 frame／3 onload、首張先於最後capture、四actor stop；另一run6 decoded／5 onload明列 | max12 TB／有界session，未達無限dynamic stream；DSP物件重用與顯示效能仍待完成 |
| H5 Sensing processing | Synthetic 座標／拒絕 gates 通過 | 實測 RF tick、sequence、epoch、相位與 leakage qualification 尚缺 |
| P1 Persistent native TX/RX | guard 16/16、原10/10與runtime admission 9/9真實Host UDP／synthetic peer通過 | 尚無 physical entry；補 Board Lease、BOOT/session、readback/E1 與新授權 |
| P2 多框 RTL／packet metadata | 待設計 | 隔離候選、固定回歸、CDC、routed timing；不得覆寫 P3 BOOT |
| R1 Conducted bounded session | 未授權／未執行 | 新 session/BOOT/recovery、明確時長與 TX/RX 上限、停止契約 |
| R2 OTA Camera＋fan sensing | 未授權／未執行 | 真實 live video／RF bypass、phase qualification、fan 四階段與實測 metrics |

下一個可自主工作：稽核native guard的4-bit counter、MATLAB expected_jobs／finite slots、spool及來源身分生命週期，建立真正常駐owners的持續job與sequence／epoch契約，再實作可驗證的Host／離線候選；不能靠重啟session冒充continuous，也不能默認counter modulo wrap安全。PayloadWriter、產品fsync-before-ACK、程序中斷／stop／空END與170項Host/network已通過；仍無穩態live video保證，max12／14與RF metadata限制未解除。詳見 [DURABLE_IPC.md](DURABLE_IPC.md)、[HOST_PERFORMANCE.md](HOST_PERFORMANCE.md)、[RUNTIME_SERVICE.md](RUNTIME_SERVICE.md) 與 [CONTINUOUS_CONTRACT.md](CONTINUOUS_CONTRACT.md)。不能直接把第三框塞進現有physical P3 adapter。

下一次 RF 以前，至少先提供可審查的固定 candidate source／binary identity、測試報告與單一有界操作提案。RF 許可不會由 Host 測試或 goal mode 自動取得。教授 demo 的最終 RF 指令尚未存在，當前 runbook 明確限 Host。

## 歷史效能基準

唯讀使用既有 `tools/helix_isac_demo/timing_audit.py`，94 chunks：parent transaction 中位數 3.216538 s（2.862304..6.850074），完整 UDP blocking receive 中位數 0.001014 s（0.000961..0.002335），首 socket→priming 中位數 0.701693 s，post-E1 中位數 0.090343 s。完整逐筆結果在 `results/HISTORICAL_HOST_TIMING_001.json`。

這些是歷史 Host boundaries。不能由差值宣稱 RF airtime、PL starvation 或 kernel 根因。11/11 R1/R2 各 121,772-byte 檔案，acquisition 合計 165.359／174.992 s；以此分母計算的歷史 acquisition-only application rate 約 5.89／5.57 kbps，尚未含 batch decode／組裝及手動操作。現有 demo 不應宣稱 camera live fps。
