# Roadmap 與驗收狀態

| 工作單元 | 狀態 | 完成條件／下一步 |
|---|---|---|
| H0 repository audit／隔離／Checkpoint | 已實作 | 原子 generation、resume-check、recover-docs、pause；故障注入測試 |
| H1 Saved RF → Dashboard | Host replay 通過 | 同源 raw／TB／JPEG／CFR、Browser onload、Camera/RF bypass 負向 |
| H2 HTTPS Camera ingress | localhost HTTPS／Browser 合成來源通過 | 真實手機信任 CA、LAN 可達性與 getUserMedia 仍需現場驗證 |
| H3 Canonical Camera TX encoding | Host prepare＋常駐 process 兩 job 通過 | 尚未接上 live TX；canonical backend 仍逐 TB 建 nrDLSCH，max 12 finite jobs |
| H4 Persistent Host decoder／Dashboard | native／decoder／browser交錯，12 CRC／4 frame同批次onload、renderer停滯與三actor stop通過 | TX仍預編碼；dynamic camera jobs、max12擴展及跨TB DSP物件重用尚待完成 |
| H5 Sensing processing | Synthetic 座標／拒絕 gates 通過 | 實測 RF tick、sequence、epoch、相位與 leakage qualification 尚缺 |
| P1 Persistent native TX/RX | guard 16/16；loopback owner 10/10 真實 Host UDP／synthetic peer 通過 | 尚無 physical entry；補 Board Lease、BOOT/session、readback/E1 與新授權 |
| P2 多框 RTL／packet metadata | 待設計 | 隔離候選、固定回歸、CDC、routed timing；不得覆寫 P3 BOOT |
| R1 Conducted bounded session | 未授權／未執行 | 新 session/BOOT/recovery、明確時長與 TX/RX 上限、停止契約 |
| R2 OTA Camera＋fan sensing | 未授權／未執行 | 真實 live video／RF bypass、phase qualification、fan 四階段與實測 metrics |

下一個可自主工作：audit Camera ingress→runtime canonical encoder→native TX ledger／jobs，再設計有限dynamic admission與長期有界資源。非阻塞Dashboard及第一張browser onload先於最後capture已通過；靜態TX list與max12／14限制仍在，尚非continuous RF。詳見 [REALTIME_DASHBOARD.md](REALTIME_DASHBOARD.md)、[STREAM_OVERLAP.md](STREAM_OVERLAP.md)、[DECODER_SESSION.md](DECODER_SESSION.md) 與 [CONTINUOUS_CONTRACT.md](CONTINUOUS_CONTRACT.md)。不能直接把第三框塞進現有P3 adapter。

下一次 RF 以前，至少先提供可審查的固定 candidate source／binary identity、測試報告與單一有界操作提案。RF 許可不會由 Host 測試或 goal mode 自動取得。教授 demo 的最終 RF 指令尚未存在，當前 runbook 明確限 Host。

## 歷史效能基準

唯讀使用既有 `tools/helix_isac_demo/timing_audit.py`，94 chunks：parent transaction 中位數 3.216538 s（2.862304..6.850074），完整 UDP blocking receive 中位數 0.001014 s（0.000961..0.002335），首 socket→priming 中位數 0.701693 s，post-E1 中位數 0.090343 s。完整逐筆結果在 `results/HISTORICAL_HOST_TIMING_001.json`。

這些是歷史 Host boundaries。不能由差值宣稱 RF airtime、PL starvation 或 kernel 根因。11/11 R1/R2 各 121,772-byte 檔案，acquisition 合計 165.359／174.992 s；以此分母計算的歷史 acquisition-only application rate 約 5.89／5.57 kbps，尚未含 batch decode／組裝及手動操作。現有 demo 不應宣稱 camera live fps。
