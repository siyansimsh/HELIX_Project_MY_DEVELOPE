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

下一個可自主工作：[Runner lifecycle](RUNNER_LIFECYCLE.md)已完成full／full-fault／RXR1三入口的owned preflight、持續pause／explicit Host resume，以及真實metadata lost-update修正。後續[full OOC／scoped CDC](FULL_RX_SYNTHESIS.md)已完成無黑盒full FFT→Ethernet mapping及同DCP的15-bit／5-bus限定review，兩個使用中的synthesis入口也已遷移。[FCG1配置conversion／reset／profile seal](FFT_CONFIG.md)已以actual vendor converter與原VHDL／full FFT完成14＋4及另2個idle XSim情境，saved分析確認2grids／24frames同次bytes、partial中止與零輸入START拒絕；兩個analysis錯誤保留原FAILED並另存修正收據，沒有重跑模擬。後續[configured OOC／scoped review](CONFIGURED_RX_SYNTHESIS.md)已完成13430LUT／29326FF／65BRAM／36DSP無黑盒mapping，並以同DCP核對1942source／1956timed＋418constant destinations。後續[Platform/MAC來源與尾端](PLATFORM_INTEGRATION.md)已完成reference接線／SDK／31位址宣告與P3歷史lineage核對，24保存frames另經原MAC核對bytes/FCS與兩個drop cases。Host MTU快照1500、RXM1需8348且fronthaul未選定；ingress-LAST早於XGMII尾端945model cycles，尚無joint RXR1 STOP+MAC證據。下一步唯讀query pinned P3 DCP的實際boundary，再做frame-owner arbitration／MAC drain、endpoint與完整physical constraints／PNR；在[reference RX72邊界](RX72_BOUNDARY.md)的97份pins、完整FFT／wrapper／vendor FIFO模擬基礎上，接續[RXS1 fenced session／socket owner](RXS1_SESSION_RECEIVER.md)，沿用[RXR1_CONTROL](RXR1_CONTROL.md)已完成的symbolic AXI／durable controller，沿用[REGISTERED_CDC](REGISTERED_CDC.md)的Critical0與scoped FIFO／XPM constraints，[完整FFT→Ethernet隔離top](FULL_RX_PATH.md)已通過24來源／23selected grids、276frames、8個final-LAST STOP與3個fault cases，Host localhost重組23份同次raw SHA相同；接續實際top／endpoint／MTU、完整CDC／routed timing。[RXM1_RTL](RXM1_RTL.md)兩bank producer已接該reference模擬來源；實板top／ADC／UDP尚未整合；理想clock的full path模擬不授予實板資格。RX來源14份pins與RXM1 pure Host候選已完成，27個unit cases／1,000個synthetic grids通過，Host證據本身不構成實體metadata資格；不從Host時間補造RF epoch。symbolic ISQ1 frontend／instance CDC與C++ adapter已完成隔離驗證，見[REGISTER_FRONTEND.md](REGISTER_FRONTEND.md)；實際SDK transport／base map及既有top／reset tree仍待獨立整合。原native12 TB／25ms閘維持，實際逐word transport能否滿足吞吐量尚未測試。詳見 [SEQUENCE_NATIVE.md](SEQUENCE_NATIVE.md)、[SEQUENCE_ABI.md](SEQUENCE_ABI.md) 與 [CONTINUOUS_CONTRACT.md](CONTINUOUS_CONTRACT.md)。

下一次 RF 以前，至少先提供可審查的固定 candidate source／binary identity、測試報告與單一有界操作提案。RF 許可不會由 Host 測試或 goal mode 自動取得。教授 demo 的最終 RF 指令尚未存在，當前 runbook 明確限 Host。

## 歷史效能基準

唯讀使用既有 `tools/helix_isac_demo/timing_audit.py`，94 chunks：parent transaction 中位數 3.216538 s（2.862304..6.850074），完整 UDP blocking receive 中位數 0.001014 s（0.000961..0.002335），首 socket→priming 中位數 0.701693 s，post-E1 中位數 0.090343 s。完整逐筆結果在 `results/HISTORICAL_HOST_TIMING_001.json`。

這些是歷史 Host boundaries。不能由差值宣稱 RF airtime、PL starvation 或 kernel 根因。11/11 R1/R2 各 121,772-byte 檔案，acquisition 合計 165.359／174.992 s；以此分母計算的歷史 acquisition-only application rate 約 5.89／5.57 kbps，尚未含 batch decode／組裝及手動操作。現有 demo 不應宣稱 camera live fps。
