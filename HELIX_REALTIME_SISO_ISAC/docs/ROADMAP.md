# Roadmap 與驗收狀態

| 工作單元 | 狀態 | 完成條件／下一步 |
|---|---|---|
| H0 repository audit／隔離／Checkpoint | 已實作 | 原子 generation、resume-check、recover-docs、pause；故障注入測試 |
| H1 Saved RF → Dashboard | Host replay 通過 | 同源 raw／TB／JPEG／CFR、Browser onload、Camera/RF bypass 負向 |
| H2 HTTPS Camera ingress | 既有HTTPS接runtime service；正式getUserMedia／upload UI的Chrome假裝置6 CRC／6 onload，本機CA／SAN／LAN address／角色通過 | 真實手機信任CA、遠端可達性與實體鏡頭仍需現場驗證 |
| H3 Canonical Camera TX encoding | 共用RuntimeCoordinator／CLI start-runtime，HTTPS Camera→單encoder process→dynamic native TX、early-END／空END／V1回歸通過 | 限synthetic loopback；跨TB nrDLSCH重用、長期資源與Host效能未完成 |
| H4 Persistent Host decoder／Dashboard | 單MATLAB process動態72 Saved RF jobs；rolling已接新Camera／synthetic UDP，9 CRC／3 onload與HTTPS假鏡頭6 CRC／6 onload；有界compact proof在slot退休後驗證同批次 | 原service仍max12 TB，未達continuous RF；System object跨TB重用及長期穩態未完成 |
| H5 Sensing processing | Synthetic 座標／拒絕 gates 通過 | 實測 RF tick、sequence、epoch、相位與 leakage qualification 尚缺 |
| P1 Persistent native TX/RX | guard 16/16、原10/10與runtime admission 9/9真實Host UDP／synthetic peer通過 | 尚無 physical entry；補 Board Lease、BOOT/session、readback/E1 與新授權 |
| P2 多框 RTL／packet metadata | ISQ1 TX observer XSim18情境；C++ reader／guard74 callback cases、31-bank核對、cookie起點、candidate實檔barriers與standby stop通過 | symbolic register frontend14個RTL情境／C++ adapter51 cases已驗證；RXM1 Host27 cases、RTL24情境／13grids／156包／43 BRAM component synthesis已驗證；reference fullFFT／vendorFIFO邊界及frame CDC／UDP-IP serializer16情境已隔離模擬；SDK4個compiled loopback比較通過；RXS1 22情境及RXR1 10個AXI情境／actual Host-XSim控制、兩window3grids36包／durable failure evidence已驗證；完整FFT→Ethernet同路徑24source／23selected／276frames與8個final-LAST STOP、3個fault cases及localhost23raw已通過；registered fault levels已令model-clock OOC Critical3→0，scoped33FF／14single-bit／5bounded-bus rules已核對；Gray／bundled warnings仍在，physical SDK／base map及實板clock／transport、sample／phase／routed timing未完成；不得覆寫 P3 BOOT |
| R1 Conducted bounded session | 未授權／未執行 | 新 session/BOOT/recovery、明確時長與 TX/RX 上限、停止契約 |
| R2 OTA Camera＋fan sensing | 未授權／未執行 | 真實 live video／RF bypass、phase qualification、fan 四階段與實測 metrics |

最新[RXR1／MAC owner-drain候選](MAC_OWNER_DRAIN.md)已完成同次main3情境、24 RX＋24 legacy frames／48 FCS、STOP等actual TERM與bad-drop fatal prefix；14個unit cases及437項Host regression通過。原full RX／FCG1 top未修改，仍需完整FFT＋MAC共同驗證。

下一個可自主工作：補frame／wire進度deadline與新boundary OOC／scoped CDC review。P3 DCP唯讀query在open_checkpoint被sd_fec授權擋住，不能用embedded舊HWH取代linked boundary；待可用授權context，才query同一pinned DCP並確認TX保留。接續endpoint／MTU8348、physical overlay／constraints／PNR與SDK，保留原native12TB／25ms及RF授權門檻。前階段來源／收據見[Platform integration](PLATFORM_INTEGRATION.md)、[configured OOC](CONFIGURED_RX_SYNTHESIS.md)、[FCG1](FFT_CONFIG.md)、[full RX](FULL_RX_PATH.md)、[RXR1](RXR1_CONTROL.md)及[runner lifecycle](RUNNER_LIFECYCLE.md)。

下一次 RF 以前，至少先提供可審查的固定 candidate source／binary identity、測試報告與單一有界操作提案。RF 許可不會由 Host 測試或 goal mode 自動取得。教授 demo 的最終 RF 指令尚未存在，當前 runbook 明確限 Host。

## 歷史效能基準

唯讀使用既有 `tools/helix_isac_demo/timing_audit.py`，94 chunks：parent transaction 中位數 3.216538 s（2.862304..6.850074），完整 UDP blocking receive 中位數 0.001014 s（0.000961..0.002335），首 socket→priming 中位數 0.701693 s，post-E1 中位數 0.090343 s。完整逐筆結果在 `results/HISTORICAL_HOST_TIMING_001.json`。

這些是歷史 Host boundaries。不能由差值宣稱 RF airtime、PL starvation 或 kernel 根因。11/11 R1/R2 各 121,772-byte 檔案，acquisition 合計 165.359／174.992 s；以此分母計算的歷史 acquisition-only application rate 約 5.89／5.57 kbps，尚未含 batch decode／組裝及手動操作。現有 demo 不應宣稱 camera live fps。
