# HELIX_RX72_CANONICAL_AFTER_MP4_SINGLE_CHECK_001

**TRANSPORT_FAIL — timeout_no_data。純 TX7.2x→RX7.2x 仍未收到資料。**

2026-10-15 約 **16:07:13～16:07:14（Asia/Taipei）**，依使用者「幫我做一次純txrx7.2測試 我看看是否還timeout」的新授權，完成唯一一次 canonical 1＋1 acquisition，沒有 retry。沒有重用 MP4 尚未使用的額度。

| 項目 | 結果 |
|---|---|
| Session | 延續 `HELIX_SUCCESSOR_OPERATOR_ATTESTED_20261015_APPROX1537_MP4_FIRST_LIVE_001`；使用者先前確認約 15:37 上電，未回報其後變更；無新增 reboot／JTAG／BOOT 身分探測 |
| BOOT／profile | Successor SHA `94f36a5a2841d911beb41ef7e97997624141bd61d2c8c33bcf7e1c4b3b44f906`；exact 4.900 GHz、20 dB conducted、BW_LOW／SCS30、QPSK／n145／490/1024、ssb_sync10392 |
| 原入口 | 既有 `scripts/helix run --execute-live` 與可重用 canonical acquisition binary；SHA `6fdfa19e3b22b148318d7c797131793c3c5836ddc0363ee59422355e21238b88` |
| 順序 | 原 RX-disabled priming → completion barrier 0→1 → enableRX → measured TX → triggerRX／collect → cleanup |
| 接收 | **0 bytes／0 datagrams**；預期 97,440 bytes／12 datagrams；等待 **201.447084 ms** |
| 實際用量 | **1 process／2 TX reservations／2 triggerTX／1 triggerRX／0 retry**；193 Host control datagrams |
| PCAP | 全 UDP 347 packets：193 Host control、130 board control replies、24 Host TX data；沒有 board→Host RX data |
| TX waveform | priming 與 measured 各 97,440 bytes，均與 canonical waveform **逐 byte 一致**；完整 SHA 見下段 |
| Control | 兩次 triggerTX 與一次 triggerRX ACK 符合；completion 0→1 barrier PASS |
| Drops | PCAP kernel drops、socket overflow、NIC error/drop delta 全為 0 |
| Decode | 無 raw，未執行；CB/TB CRC、BER、payload SHA 均 N/A |
| Cleanup | PCAP 最後命令為 `enableRX 0`，16:07:14.330330 已送出；沒有獨立 disabled-state readback |
| Ownership | 16:08:59 Host 確認該 runner／tcpdump 已結束、HELIX ports 空閒、共享板卡鎖已釋放 |

Canonical waveform 的完整 SHA-256：`b16cfc06ad881b0ca3d8a4b3dcbd8dbd6c8c3afc1950669bb4297bd0e443e29b`。來源為已封存的純 RX7.2x plan，`application=null`；沒有 MP4 chunk、waveform regeneration 或重新編譯。原 binary、plan／backend gate、source／dependencies／link inputs 均在執行前核對。新增檔案僅為本次 observer／broker 啟動與授權／結果記錄，production acquisition／decoder math／RTL／BOOT／ARM firmware 未變。

既有 UART screen PID 1056386 僅啟用本次檔案記錄，結束後關閉該記錄，沒有新增 serial receiver；log 為 0 bytes，不能作為 UART 無錯誤的證據。原 adapter manifest 的 `fresh_boot_confirmed=true` 是 binary 固有欄位；**本次延續 15:37 session，並未另做 fresh boot**。

與先前 MP4 Chunk 0 相同，這次 canonical payload 也沒有 RX data；因此此次現象並不限於那個 MP4 chunk。但兩筆使用不同 runner，並非只替換 payload 的受控對照，不能據此判定根因。共享 no-data 根因維持 **UNKNOWN**。

證據：[RUN_RESULT.json](RUN_RESULT.json)、[SOURCE_IDENTITY.json](SOURCE_IDENTITY.json)、[PCAP](observability/helix_all_udp.pcap)、[原 acquisition outcome](../../../../../results/manual_host/HELIX_RX72_CANONICAL_AFTER_MP4_SINGLE_CHECK_001/capture/ACQUISITION_OUTCOME.json)、[ledger](../../../../../results/manual_host/HELIX_RX72_CANONICAL_AFTER_MP4_SINGLE_CHECK_001/capture/budget.jsonl)、[Host release](receipts/POSTRUN_HOST_RELEASE.json)、[CHECKSUMS.sha256](CHECKSUMS.sha256)。

實際 raw／manifest／transport 目錄為 `results/manual_host/HELIX_RX72_CANONICAL_AFTER_MP4_SINGLE_CHECK_001`；其中沒有 raw 檔案，不建立替代資料。授權 `.consumed` 與原 ledger 保留，`CLOSED_RECEIPT.json` 記錄本筆結束，不可重啟。

交接檔更新前的版本另存 `receipts/HANDOFF_BEFORE.md`，保留前筆 MP4 checksum 所指的歷史內容；A01／A02 舊結果與所有舊 live evidence 均不修改。本輪已停止，沒有追加測試或 root-cause 調查。
