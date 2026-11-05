# HELIX_MP4_RF_TWO_CHUNK_FIRST_LIVE_001

**MP4_RF_CHUNK_FAIL — TRANSPORT_FAIL / timeout_no_data**  
**LIVE_EXECUTED_STOPPED_NO_RETRY / PLAYBACK_NOT_RUN**

2026-10-15 15:51:50～15:51:51（Asia/Taipei），Chunk 0 已執行唯一一筆 1＋1 acquisition，收到 **0 bytes／0 個 RX data datagrams**。原封存 classifier 判定 `TRANSPORT_FAIL — timeout_no_data`，Bridge 隨即停止；Chunk 1 未啟動。沒有 raw、fresh decoded TB、CRC／chunk identity 結果或 recovered MP4；未執行 assembler、媒體驗證或播放。這是實際 transport 失敗，不是 MATLAB 授權阻塞、CRC fail 或 RF 內容判定。

| 項目 | 本次證據 |
|---|---|
| 核准上限 | 2 acquisition processes／4 TX reservations／4 triggerTX／2 triggerRX，0 retry |
| 實際用量 | **1／2／2／1，0 retry**；250 Host→board control datagrams |
| Chunk 0 預期契約 | RX7.2x：97,440 bytes，12 data datagrams（11×8192＋7328），SSR2 I0,I1,Q0,Q1，既有 RX scale 1024 |
| Chunk 0 實際 | 0 bytes／0 data datagrams；raw 未產生，PCAP/raw 比對 N/A |
| Chunk 1 | NOT_STARTED；process／TX reservation／triggerTX／triggerRX 全為 0 |
| 全 UDP PCAP | 461 packets：250 Host control、187 board control、24 Host TX data；無 board→Host RX data；kernel drop 0 |
| TX bytes 身分 | 194,880 bytes＝canonical priming＋Chunk 0 waveform；從 PCAP 重建後各自 SHA 與封存來源相符 |
| 控制證據 | 2 次 triggerTX、1 次 triggerRX 的 ACK 符合；原 fragmentation completion 0→1 barrier PASS |
| 接收觀察 | socket overflow delta 0；NIC error/drop delta 0；沒有 RX data，因此無可評估的 RX checksum／I/Q／CRC／BER |
| Cleanup | PCAP 最後 control 為 `enableRX 0`，15:51:51.226177 已送出；**沒有獨立 disabled-state readback** |
| Ownership | 15:53:41 native Host 確認 runner／tcpdump 已結束、HELIX 10000／10001／10002 未占用、共享 board lock 可取得且已釋放 |

本次額度已關閉，未使用的 Chunk 1 額度不可重啟；batch claim、child claim、ledger 及 authorization consumed marker 全部保留。沒有 retry、補跑或其他 split／campaign。

## Session、入口與來源

Operator 確認約 **2026-10-15 15:37** 重新上電，仍使用原本未更換內容的 successor SD／BOOT，並明確核准「本次 2/4/4/2、無 retry」。因此建立新 session：

`HELIX_SUCCESSOR_OPERATOR_ATTESTED_20261015_APPROX1537_MP4_FIRST_LIVE_001`

10/14 約 23:40 的舊 session 已因 power-on 結束，沒有承接其 live 權限。BOOT 身分依本次 operator attestation：`94f36a5a2841d911beb41ef7e97997624141bd61d2c8c33bcf7e1c4b3b44f906`。未做新的 BOOT MMIO 查詢、SD hash、reboot 或 JTAG。

固定配置維持 exact 4.900 GHz／20 dB conducted／DAC01→ADC01／BW_LOW／SCS30／QPSK／n145／490/1024／ssb_sync10392／TX7.2x→RX7.2x→Host。Operator 確認接線、板卡獨占與專用網路；native Host 確認 enp2s0 carrier=1、MTU 9000、route src=192.168.5.1。原 runner 的 RFDC／PL 設定與必要 readback、原順序 A、timeout、completion barrier、cleanup 均保持封存行為。

- Runner：`../HELIX_MP4_RF_APPLICATION_BRIDGE_001/candidate/build/mp4_runner`，SHA `1b7bb41448c772178719aa1126bbfbea66d9f0eef104f84c5aab2769fb17fcd6`。
- 封存 pending launcher SHA：`2d53a6cd21774605a785f62a5994bbeb0af031d17746280d9a89433df52bece7`。
- 本次 operator wrapper：[MANUAL_LIVE_COMMAND.sh](MANUAL_LIVE_COMMAND.sh)，SHA `fdd7e6c5b3ae4b1e9bdc7ae5184c26952987404e03786da1f7bf974b118cd026`。它呼叫原 pending launcher；不改 acquisition 或 classifier。
- 原 MP4：4,193 bytes／2 chunks，SHA `e49d34e7953c3408549fc6c6ce914048c2a6d558da47513d32ba78d2e09d33e4`。本次沒有 recovered 檔案可以比較。
- 封存來源全部 **140 個 pins 在前後均通過**；實際 plan、兩塊 waveform、backend／decoder、MP4 及各自 TB 身分見 [IDENTITY_PREFLIGHT.json](IDENTITY_PREFLIGHT.json)。未重編 binary、重生 waveform、改 framework／decoder math／RTL／BOOT／ARM firmware。

Ubuntu operator Terminal 以 lab609（uid 1000）執行，sudo 密碼只在本機輸入；runner 沒有以 root 執行。全 UDP tcpdump PID 1058896 已啟動並綁定 context 後，才啟動 acquisition PID 1058904。MATLAB R2025b Update 4／5G Toolbox 25.2 的本次 Host 授權／固定 PHY capability 檢查通過，見 [MATLAB_ENVIRONMENT.json](preflight/MATLAB_ENVIRONMENT.json)；**因 RX 無資料，本次沒有呼叫 live Host decoder**，沒有以先前 synthetic decode 代替。

現有 UART screen PID 1056386 原本未寫 log。本次只在同一 screen 開啟檔案記錄，結束後關閉該記錄，沒有開第二個 UART receiver或送 serial command；screen 保留。`UART_CURRENT_SESSION.log` 與 per-attempt UART slice 均為 0 bytes，pre-live screen snapshot 只有空白；因此 **沒有 UART 內容證據，不能宣稱 UART 無錯誤或據此定位原因**。

## 封存位置與停止狀態

- [RESULT.json](RESULT.json)：本次終態、完整 context、用量、PCAP endpoint 分類、TX waveform SHA、cleanup 與證據連結。
- [Batch result](../../../../../results/operator_campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/HELIX_MP4_RF_TWO_CHUNK_FIRST_LIVE_001/BATCH_RESULT.json)：原 Bridge `STOP_FAILED_NO_RETRY`，未改寫。
- [Chunk 0 result](../../../../../results/operator_campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/HELIX_MP4_RF_TWO_CHUNK_FIRST_LIVE_001_C0/RUN_RESULT.json)：原 `TRANSPORT_FAIL / timeout_no_data`；同目錄保留 manifest、RUN_BINDING、RUN_CLAIM、usage、engine ledger／transport receipt、full UDP PCAP、observer／config／runtime snapshot。
- [PCAP](../../../../../results/operator_campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/HELIX_MP4_RF_TWO_CHUNK_FIRST_LIVE_001_C0/observability/helix_all_udp.pcap)：SHA `a1685d36f3b601d74ea79d29d90b1967ce0e6783d4290e84c206d52332e4de7d`。
- [AUTHORIZATION_CLOSED.json](AUTHORIZATION_CLOSED.json)、[POSTRUN_HOST_RELEASE.json](POSTRUN_HOST_RELEASE.json)、[CHECKSUMS.sha256](CHECKSUMS.sha256)。原始 authorization 與 `.consumed` 不修改或刪除。

實際命令為 `bash MANUAL_LIVE_COMMAND.sh`，由本機 operator Terminal 呼叫；本筆已結束，**不可重跑此命令**。沒有可供本次播放的 recovered.mp4，因此不提供指向 TX 原檔或舊離線輸出的播放器命令。

A01／A02 保留各自既有 PASS_ONCE，沒有增加其 live transaction。共享 RX no-data 根因仍 **UNKNOWN**；本次未展開機制調查，不把重新上電或控制 ACK 當成原因證據。完成後停止。
