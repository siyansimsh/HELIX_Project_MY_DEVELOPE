# HELIX_RX73_REBOOT_SINGLE_RECHECK_001 — PASS_ONCE

**本次實板 RX7.3 收包與固定 Host decoder 驗收通過。** Operator 於 2026-10-14 23:56:48～23:56:49（Asia/Taipei）執行唯一一筆收發。原始分類器保存 `PASS`；本報告限定為 `PASS_ONCE`，不宣稱 intermittent failure 已修復。

## 實際結果

| 項目 | 結果 |
|---|---|
| Transport | **91,088 bytes／12 datagrams**，11×8192＋976 |
| PCAP／raw | 既有 classifier 判定逐 byte 一致；PCAP SHA 與 observer receipt 重新核對相符 |
| Drop／truncation／額外 RX data | PCAP kernel drops 0、socket overflow 0、NIC error/drop deltas 0、truncated 0；全 UDP capture 僅 12 個預期 RX data packets |
| Positions／valid QPSK lanes | **22,772／21,867**；valid mask mismatch 0 |
| Soft LLR | **43,734**；匯出檔與固定 decoder input 逐 byte 相同，沒有再次 descramble |
| Pre-LDPC hard errors | **31**，各 CB 為 **[9, 9, 13]**；不是零，但 LDPC 已修正 |
| CB CRC／TB CRC | **3/3 PASS／PASS**；三個 CB 各 2 iterations，parity failures 0 |
| Payload BER | **0/21,504** |
| Payload SHA | **abb6c05f86e9dc5c8817f54997396c9ee68895d5f41e35ba34a5877f501c1e1b**，實際 2,688-byte payload 重新計算相符 |
| 前置檢查 | RFDC config 21 筆通過；PL 28/28；LDPC 11/11 |
| Status isolation | 前置 15 筆仍為 `SKIPPED_BY_EXPERIMENT`；後置 15 status＋21 config 保留，前後 config 相同 |

Raw SHA：`fb0f61c02bd053143e77105a876a5afd6330c8061a08bd99665ba2003a336c1b`。

Soft LLR SHA：`7f8dce6471fb03d1ba5a114a852eeedf3280ab8ca6a81274b6d6ac4a5cdc8401`。

PCAP SHA：`d95a7748390d28a4432bf1ce768f9ace9573ad10647ed9d8ece3532ca3955aaa`。

Marker 依既有 parser 記錄，observed trigger positions 為空；沿用既有 export marker 限制，沒有新增 PASS 門檻。Priming 與 measured 使用相同 waveform，沒有 transaction-local sample／slot ID，不能額外宣稱對每個樣本完成了交易歸屬追蹤。

## 身分與流程

- Run：`A01_RX73_REBOOT_RECHECK_001`。
- Session：`HELIX_SUCCESSOR_OPERATOR_ATTESTED_20261014_APPROX2340_RX73_RECHECK_001`。Operator 口述開機約 23:40，精確時間未知；不承接先前已失效的 session 連續性。
- BOOT：`94f36a5a2841d911beb41ef7e97997624141bd61d2c8c33bcf7e1c4b3b44f906`，active 身分依 operator attestation，未新增板端識別命令。
- Actual runner SHA：`5009bb62d861808e81e8db0b6e52118b07fcebca5c5d69dda62838e3b7b615cc`。**與上一筆 PRE_STATUS_SKIP_001 timeout 使用同一 binary**，沒有重新編譯或修改收發功能。
- 固定 exact 4.900 GHz、20 dB conducted、BW_LOW／SCS30、QPSK／n145／490/1024、ssb_sync10392、TX7.2x→RX7.3。Waveform／reference／decoder 身分保存於原 manifest。
- 原順序 A：RX disabled priming → fragmentation barrier 0→1 → enableRX → measured TX → triggerRX／collect → cleanup。兩個 TX trigger、一個 RX trigger ACK 均正常；barrier 不解讀為 RF idle。

## 用量、UART 與 cleanup

本筆實際：**1 process／2 TX reservations／2 triggerTX／1 triggerRX，0 retry**。既有 usage receipt 計數 **250 board-control datagrams**；本次事後核對新增 TX=0、board commands=0，沒有重跑 decoder 或收發。

全 UDP PCAP 共 473 包：250 Host control、24 Host TX、187 board control replies、12 board RX data；沒有將 TX 或 ACK 算成 RX data。

最後控制命令為 23:56:49.466384 的 `enableRX 0`，只宣稱命令已送出，沒有獨立 RX disabled-state readback。23:57:56 的 Host-only 檢查確認 runner／capture／timeline 程序已結束，10000／10001／10002 ports 空閒，共用 board ownership lock 已釋放。

新 UART `/tmp/HELIX_RX73_REBOOT_RECHECK_001_UART.log` 原自動切片在 screen flush 前取得，為 0 bytes；原檔保留。事後唯讀保存已落盤的 **6,471 bytes** 到 [UART_AFTER_FLUSH.log](postrun/UART_AFTER_FLUSH.log)，未見 panic／fatal／assertion／exception／command error／transmission failed 關鍵字。尾段有截斷行且沒有逐行時間戳，不宣稱 UART 完整或以此證明精確 boot 時間。沒有額外送出 UART 或板端命令。

## 結論與停止

本筆證明 canonical profile 下，successor RX7.3 的**實板取得、匯出、Host 收包及固定 decoder**能產生 bit-exact payload。這比先前 XSim／saved-trace PASS 多了本次真實 live evidence。

先前的 timeout_no_data 原結果保持有效；同一 candidate 既有 FAIL 與本次 PASS，尚不能分離 boot/runtime、其他平台配置或其他未觀測條件的影響。**不能宣稱 reboot 或略過 15 筆 status 已修復根因。** 上輪 M00 readback 因 session／配置歸屬不完整，也不能用來推論本筆或先前無資料交易的 route state。

本次額度結束，完成後停止；沒有追加 RX6／RX7.2x／RX8、RFDC 診斷、XSim 或 sweep。

## 證據

- [原始 RUN_RESULT](/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/HELIX_BATCH_A_RX73_STANDALONE_HOST_BINDING_001/A01_RX73_REBOOT_RECHECK_001/RUN_RESULT.json)
- [原始 decode](/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/HELIX_BATCH_A_RX73_STANDALONE_HOST_BINDING_001/A01_RX73_REBOOT_RECHECK_001/decode/DECODE_RESULT.json)
- [原始 manifest](/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/HELIX_BATCH_A_RX73_STANDALONE_HOST_BINDING_001/A01_RX73_REBOOT_RECHECK_001/engine/manifest.json)／[ledger](/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/HELIX_BATCH_A_RX73_STANDALONE_HOST_BINDING_001/A01_RX73_REBOOT_RECHECK_001/engine/budget.jsonl)
- [事後核對 receipt](postrun/POSTRUN_REVIEW.json)／[原始結果 SHA-256 清單](postrun/ORIGINAL_RUN_CHECKSUMS.sha256)。僅收錄實驗產物，未納入 MATLAB 個人設定／credential 檔。

準備報告及 `PREPARATION_CHECKSUMS.sha256` 保持原樣；本報告為補充，不改寫任何原始 live 結果。
