# Roadmap 與驗收狀態

| 工作單元 | 狀態 | 完成條件／下一步 |
|---|---|---|
| H0 repository audit／隔離／Checkpoint | 已實作 | 原子 generation、resume-check、recover-docs、pause；故障注入測試 |
| H1 Saved RF → Dashboard | Host replay 通過 | 同源 raw／TB／JPEG／CFR、Browser onload、Camera/RF bypass 負向 |
| H2 HTTPS Camera ingress | 既有HTTPS接runtime service；正式getUserMedia／upload UI的Chrome假裝置6 CRC／6 onload，本機CA／SAN／LAN address／角色通過 | 真實手機信任CA、遠端可達性與實體鏡頭仍需現場驗證 |
| H3 Canonical Camera TX encoding | 共用RuntimeCoordinator／CLI start-runtime，HTTPS Camera→單encoder process→dynamic native TX、early-END／空END／V1回歸通過 | 限synthetic loopback；跨TB nrDLSCH重用、長期資源與Host效能未完成 |
| H4 Persistent Host decoder／Dashboard | finite runtime9 CRC／3 onload；新增單MATLAB process動態72 Saved RF jobs、兩slots退休70、摘要64；四-slot16 jobs及stop／空END通過 | rolling尚未接native／Camera source；原service仍max12 TB，未達continuous RF，System object跨TB重用及長期穩態未完成 |
| H5 Sensing processing | Synthetic 座標／拒絕 gates 通過 | 實測 RF tick、sequence、epoch、相位與 leakage qualification 尚缺 |
| P1 Persistent native TX/RX | guard 16/16、原10/10與runtime admission 9/9真實Host UDP／synthetic peer通過 | 尚無 physical entry；補 Board Lease、BOOT/session、readback/E1 與新授權 |
| P2 多框 RTL／packet metadata | 待設計 | 隔離候選、固定回歸、CDC、routed timing；不得覆寫 P3 BOOT |
| R1 Conducted bounded session | 未授權／未執行 | 新 session/BOOT/recovery、明確時長與 TX/RX 上限、停止契約 |
| R2 OTA Camera＋fan sensing | 未授權／未執行 | 真實 live video／RF bypass、phase qualification、fan 四階段與實測 metrics |

下一個可自主工作：設計rolling decoder的嚴格per-job source binding與retention-aware observation／display驗證，接入目前RuntimeCoordinator的新Camera／synthetic UDP資料；先維持原native12 TB閘，不能把Saved replay或多次初始化拼接成continuous acquisition。另依counter source audit建立隔離的完整sequence／reset-epoch metadata ABI候選，先Host／RTL tests再CDC／routed timing，不能默認modulo wrap安全。184項Host/network與單process72-job Host處理已通過，完整RF／RD與長期穩態仍未完成。詳見 [ROLLING_DECODER.md](ROLLING_DECODER.md)、[COUNTER_SEQUENCE_CONTRACT.md](COUNTER_SEQUENCE_CONTRACT.md)、[DURABLE_IPC.md](DURABLE_IPC.md) 與 [CONTINUOUS_CONTRACT.md](CONTINUOUS_CONTRACT.md)。

下一次 RF 以前，至少先提供可審查的固定 candidate source／binary identity、測試報告與單一有界操作提案。RF 許可不會由 Host 測試或 goal mode 自動取得。教授 demo 的最終 RF 指令尚未存在，當前 runbook 明確限 Host。

## 歷史效能基準

唯讀使用既有 `tools/helix_isac_demo/timing_audit.py`，94 chunks：parent transaction 中位數 3.216538 s（2.862304..6.850074），完整 UDP blocking receive 中位數 0.001014 s（0.000961..0.002335），首 socket→priming 中位數 0.701693 s，post-E1 中位數 0.090343 s。完整逐筆結果在 `results/HISTORICAL_HOST_TIMING_001.json`。

這些是歷史 Host boundaries。不能由差值宣稱 RF airtime、PL starvation 或 kernel 根因。11/11 R1/R2 各 121,772-byte 檔案，acquisition 合計 165.359／174.992 s；以此分母計算的歷史 acquisition-only application rate 約 5.89／5.57 kbps，尚未含 batch decode／組裝及手動操作。現有 demo 不應宣稱 camera live fps。
