# HELIX_MP4_RF_TWO_CHUNK_20DB_RECHECK_001 — 實際結果

**MP4_RF_CHUNK_FAIL — Chunk 1 fresh CB/TB CRC FAIL**  
**LIVE_EXECUTED_STOPPED_NO_RETRY / PLAYBACK_NOT_RUN**

2026-10-15 約 18:50（Asia/Taipei），這次已核准的 20 dB 兩塊 batch 執行完畢。兩塊 RX7.2x 均完整收包；Chunk 0 fresh Host decode、CRC 與 HLXAPPV1 chunk identity PASS，因此依原 stop gate 啟動 Chunk 1。Chunk 1 的 MATLAB decoder **exit 0**、產出 TB，但三個 CB CRC 均未通過、TB CRC FAIL；該 TB 未通過 chunk identity gate，不能交給 assembler。原 Bridge [BATCH_RESULT](../../../../../results/operator_campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/HELIX_MP4_RF_TWO_CHUNK_20DB_RECHECK_001/BATCH_RESULT.json) 為 `STOP_FAILED_NO_RETRY`，沒有 recovered.mp4、MP4 SHA 比對、媒體驗證或播放。這不是 `timeout_no_data`，也不是 MATLAB 授權或工具啟動失敗；**不推定 CRC 失敗的內部機制**。

| 驗收 | Chunk 0 | Chunk 1 |
|---|---|---|
| 新 run ID | `HELIX_MP4_RF_TWO_CHUNK_20DB_RECHECK_001_C0` | `HELIX_MP4_RF_TWO_CHUNK_20DB_RECHECK_001_C1` |
| 實際 RX | **97,440 bytes／12 data datagrams**（11×8192＋7328）、24,360 complex samples | **97,440 bytes／12 data datagrams**（同契約）、24,360 complex samples |
| 全 UDP PCAP | 471 packets；RX data/raw 逐 byte 一致；kernel drop、truncation、額外 RX data 均 0 | 473 packets；RX data/raw 逐 byte 一致；同樣均 0 |
| raw SHA-256 | `8eb9b07f5555e3872dbbdee9b2d8dc462005965ae4126c1a176cbb64df576528` | `034c0e699df9ace36781b5f5f56a8e23731f82cf2055c2abc0af42956d7849b7` |
| PCAP SHA-256 | `7dba2891adbc9b924bc2fbac79602172376d16d72fa4080dd6c35b4fa4b80178` | `6c565c15b1397ccb10dc3703a16f5b01607ed4d0d1d388256287839acc9638cf` |
| fresh MATLAB Host decode | exit 0；CB CRC **3/3 PASS**、TB CRC **PASS** | exit 0；CB CRC **0/3 PASS**、TB CRC **FAIL** |
| decoded TB／chunk identity | 2,688 bytes；SHA `9d1bec41eb6a191d35e9eb625c554aefb835859745bf3be53df07dd61ad376b0`；file/chunk identity PASS | 2,688-byte decoder output保存為失敗證據，SHA `82577487ba1a5359b652b4f7f6a56e457e28e1847012b43e24dcf2841baf8079`；**identity 未評估，CRC gate 拒絕** |
| 用量 | 1 process／2 TX reservations／2 triggerTX／1 triggerRX | 1 process／2 TX reservations／2 triggerTX／1 triggerRX |

全 UDP PCAP 的每塊 **24 個 Host TX data datagrams** 可重建為 1 個 canonical RX-disabled priming waveform 與各該塊 measured waveform，分別與封存 bytes 完全相同；[PCAP_TX_IDENTITY](PCAP_TX_IDENTITY.json) 保存這項逐 byte 核對。priming SHA `b16cfc06ad881b0ca3d8a4b3dcbd8dbd6c8c3afc1950669bb4297bd0e443e29b`，Chunk 0 measured SHA `be322b6f4feab5e976c689127528d05a567f981f820021a4a2248f3955a6e7ee`，Chunk 1 measured SHA `e019dfbdfa5230136990c0978f9174062797b14b272962a206c979b6e7e96572`。Host control、ACK 與其他 UDP 未計成 RX data。PCAP 中兩次原 fragmentation completion barrier 均通過；沒有更改原順序 A、timeout 或 priming。

總實際額度 **2 processes／4 TX reservations／4 triggerTX／2 triggerRX，0 retry**；合計 499 次 Host→board control commands。兩筆 PCAP 最後的 Host control 均為 `enableRX 0`，只證明 cleanup 命令已送出；**沒有獨立 RX-disabled readback**。原 runner、tcpdump 已退場，HELIX UDP ports 空閒，共享板卡鎖可取得並立即釋放，見 [POSTRUN_HOST_RELEASE](POSTRUN_HOST_RELEASE.json)。原 UART screen 保留；per-attempt UART slice 為 Chunk 0 0 bytes、Chunk 1 4,096 bytes，僅為被動觀察，未據此診斷 CRC 原因。

操作者在本次授權前確認自 18:31 canonical PASS 後，約 18:25 上電的 successor session、標示 20 dB 的 DAC01→ADC01 接線、RFDC 設定與獨占狀態均未變；BOOT SHA 依操作者 attestation 為 `94f36a5a2841d911beb41ef7e97997624141bd61d2c8c33bcf7e1c4b3b44f906`，本次沒有新的 BOOT 硬體量測。原生 Ubuntu R2025b／5G Toolbox preflight PASS，140/140 Bridge runtime pins 在授權前相符，沒有重編 binary／重生 waveform／修改 decoder math。來源、待授權計畫與檢查見原 [準備 REPORT](REPORT.md)；實際 [授權 receipt](OPERATOR_AUTHORIZATION_RECEIPT.json)、[consumed marker](BATCH_AUTHORIZATION.json.consumed)、[Terminal exit](OPERATOR_TERMINAL_EXIT.json)、[完整結果機讀摘要](RESULT.json) 及 [checksums](LIVE_CHECKSUMS.sha256) 分開保存，先前 30 dB run 的授權與證據不變。

Chunk 0 [capture result](/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/HELIX_MP4_RF_TWO_CHUNK_20DB_RECHECK_001_C0/RUN_RESULT.json)、[fresh decoder summary](/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/HELIX_MP4_RF_TWO_CHUNK_20DB_RECHECK_001_C0/host_decode/analysis/split7_2x/summary.json)、[chunk receipt](/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/HELIX_MP4_RF_TWO_CHUNK_20DB_RECHECK_001_C0/host_decode/CHUNK_RECEIPT.json)；Chunk 1 [capture result](/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/HELIX_MP4_RF_TWO_CHUNK_20DB_RECHECK_001_C1/RUN_RESULT.json) 與 [fresh decoder summary](/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/HELIX_MP4_RF_TWO_CHUNK_20DB_RECHECK_001_C1/host_decode/analysis/split7_2x/summary.json) 均保留原始目錄；各自的 manifest、claim、ledger、PCAP、raw 不搬移或改寫。

原始 MP4 為 4,193 bytes、SHA `e49d34e7953c3408549fc6c6ce914048c2a6d558da47513d32ba78d2e09d33e4`，**本次沒有合格 recovered.mp4 可與它比較，也沒有 HTML／播放器入口可提供**。不以 TX 原檔、synthetic data 或不合格 Chunk 1 TB 補洞；`PLAYBACK_NOT_RUN`。A01／A02 原 PASS_ONCE 不變，shared RX no-data 根因仍 UNKNOWN。本筆至此停止，不再發送、重試或追加其他測試。
