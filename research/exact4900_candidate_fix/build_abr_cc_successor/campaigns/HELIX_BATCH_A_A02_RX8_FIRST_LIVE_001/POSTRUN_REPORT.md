# HELIX_BATCH_A_A02_RX8_FIRST_LIVE_001 — PASS_ONCE

**RX8 live capture contract PASS_ONCE。** 本筆於 2026-10-15 **01:16:57～01:16:58（Asia/Taipei）**完成實板擷取；原 classifier 為 `RX8_CAPTURE_CONTRACT_PASS`，原始結果未改寫。

只執行一筆、**1 process／2 TX reservations／2 triggerTX／1 triggerRX、0 retry**，已消耗並結束本筆額度。後處理與事後確認新增 board commands＝0。沒有追加其他 split、XSim、sweep、MP4、TB decoder 或新板端診斷。

## 身分與授權

| 項目 | 本次身分 |
|---|---|
| Run | `A02_RX8_FIRST_LIVE_001` |
| Session | `HELIX_SUCCESSOR_OPERATOR_ATTESTED_20261014_APPROX2340_RX73_RECHECK_001` |
| BOOT SHA | `94f36a5a2841d911beb41ef7e97997624141bd61d2c8c33bcf7e1c4b3b44f906` |
| Runner SHA | `3277dd63eebc16f894cae5c2ff4cf66fe9ca35747b32524d67006b30f49185e5` |
| Sealed pending launcher SHA | `fc0282e765039fddc3a5d3d67a579899e45484367b1f6e28bc2c638f017c8fb1` |
| 本次 operator wrapper SHA | `b8fc8ffaa1f68bc5e683824cd3d150ac5ee4bd7e949a045f046d29e4a0971ec1` |
| 配置 | exact 4.900 GHz、20 dB conducted、BW_LOW／SCS30、QPSK／n145／490/1024、ssb_sync10392、TX7.2x → RX8 |

使用者先授權單筆，後以「全對」確認繼續沿用 10/14 約 23:40 successor session、期間無 reboot／換 SD/BOOT／JTAG、lab609 獨占、接線與 UART。沒有要求 reboot 或讀取 BOOT/MMIO identity。新的 `SESSION_AUTHORIZATION.json` 僅綁定本次 run；沒有重啟 A01 授權。

所有 runtime pins、fixture 與 profile 依原封存 identity 核對，沒有重新編譯／離線資格化。canonical `packet_boundary.txt` SHA 為 `5cf7b626b61a597f8cfc70a337f64dbd6514b6cda04f72402f3dd4a41425daf5`。原 runner／launcher／source、資格化產物及 A01 成功結果共 **1001 個受保護檔案**逐 SHA 保持原樣。

透過 native operator Terminal 執行，sudo 認證僅在本機完成；入口記錄 uid=1000，runner 沿用 lab609，沒有整個以 root 執行。PCAP 已先啟動且 recorder 綁定後才開始 acquisition。

## RX8 擷取與完整 attempt

| 項目 | 結果 |
|---|---|
| Bytes／RX data datagrams | **123,776／16**，15×8192＋896 |
| Samples | **30,944 complex samples**，等效 **15,472 paired SSR2 beats** |
| Packing | LE signed int16 `I0,I1,Q0,Q1`、Q15；qualified parser 原樣 |
| PCAP／raw | **逐 byte 一致**，完整 PCAP 的 RX data vector exact |
| Drop／truncation／額外包 | PCAP kernel drops＝0；socket overflow delta＝0；NIC error/drop deltas＝0；truncation＝0；額外 RX data＝0 |
| 原順序 A | RX-disabled priming → fragmentation completion barrier 0→1 → enableRX → measured TX → triggerRX／collect → cleanup |
| 控制 | 2 次 triggerTX 與 1 次 triggerRX 的既有 ACK 判斷通過；barrier PASS |
| Side-info／TB decoder | 未啟用；CB/TB CRC、payload BER＝N/A |

全 UDP PCAP **475 包**：Host control **249**、board control replies **186**、Host TX data **24**、RX8 data **16**。沒有把 Host TX 或控制 ACK 當 RX8 data，也未只截前 16 包作判斷。UDP 包數不構成直接量測 PL TLAST 的證據。

- Raw SHA：`de275508a3e8032884a2304864dc9efa1484ac980376cde9b9e2c5fbaf82dbad`。
- PCAP SHA：`4fc764b277ac16d14fe72a05b41d81349b92338d52ade1e3524058c16780c464`。

Raw SHA 僅作保存內容身分／完整性，不與通訊 payload golden 比較。

## Marker 與 visibility

既有 analyzer 僅在完整 raw／capture contract 成立後執行，結果見 [RX8_VISIBILITY.json](/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/HELIX_BATCH_A_A02_RX8_HOST_INTEGRATION_001/A02_RX8_FIRST_LIVE_001/RX8_VISIBILITY.json)。

| 指標 | 觀察值 |
|---|---|
| Marker I0／I1 | 兩個 temporal lane 的 paired-beat indices 都為 **[0]** |
| RMS | **0.006359179952 FS** |
| Mean power | **4.04391696664e-05 FS²**／**-43.931977703 dBFS** |
| Peak magnitude | **0.019440080528 FS** |
| max abs I／Q int16 | **594／637** |
| Zero complex sample ratio | **0.0** |
| Saturated／near-full-scale int16 words | **0／0** |
| FFT dominant frequency | **0.247375488281 cycles/sample**；既有 raw visibility 統計 |

I bit0 marker 保留於原 Q15 數值，不改 mask／scale／lane。這些是數位 full-scale 指標，不是校準 RF dBm／ADC 功率、RF conformance 或任意能量／correlation PASS 門檻。沒有獨立 live golden waveform，也不宣稱 RF/ADC 全鏈驗證完成。

## Cleanup、ownership 與 UART

最後 Host control 是 **01:16:58.477448（+08:00）`enableRX 0`**。只證明命令已送出；這是既有 fire-and-forget 行為，**沒有獨立 RX disabled-state readback**。

**01:17:41（+08:00）** native Host 只讀確認：A02 runner／capture／timeline 已結束、10000／10001／10002 ports 空閒、共享 `A01_BOARD_EXCLUSIVE.lock` 無持有者；詳 [HOST_RESOURCE_RELEASE](postrun/HOST_RESOURCE_RELEASE.json)。執行期間 owner 為 operator-attested lab609，結束後 Host lock 已釋放；沒有停止原 UART screen 或其他人的程序。

沿用 `/tmp/HELIX_RX73_REBOOT_RECHECK_001_UART.log`。原 runner 保存 **4,096 bytes**；事後從同一 start byte 6,471 唯讀保存至 byte 13,056，共 **6,585 bytes**，見 [UART_AFTER_CAPTURE.log](postrun/UART_AFTER_CAPTURE.log)。未見 panic／fatal／assertion／exception／command error／transmission failed 關鍵字。這是 buffered screen log，沒有逐行時間戳，不能據此宣稱 UART 完整、精確 boot 時間或根因已定位；沒有新增 UART receiver 或送出 UART 命令。

## 停止與證據

A01 保持既有 `A01_RX73_REBOOT_RECHECK_001` 的 **PASS_ONCE**，不計為本輪新 transaction。A02 現在有這一筆 **RX8 live capture contract PASS_ONCE**；共享 RX no-data 根因仍 **UNKNOWN**，本筆不是可靠性或根因修復結案。

- [原 RUN_RESULT](/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/HELIX_BATCH_A_A02_RX8_HOST_INTEGRATION_001/A02_RX8_FIRST_LIVE_001/RUN_RESULT.json)、[manifest](/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/HELIX_BATCH_A_A02_RX8_HOST_INTEGRATION_001/A02_RX8_FIRST_LIVE_001/engine/manifest.json)、[ledger](/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/HELIX_BATCH_A_A02_RX8_HOST_INTEGRATION_001/A02_RX8_FIRST_LIVE_001/engine/budget.jsonl)、[claim](/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/HELIX_BATCH_A_A02_RX8_HOST_INTEGRATION_001/A02_RX8_FIRST_LIVE_001/RUN_CLAIM.json)
- [原 PCAP](/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/HELIX_BATCH_A_A02_RX8_HOST_INTEGRATION_001/A02_RX8_FIRST_LIVE_001/observability/helix_all_udp.pcap)、[raw](/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/HELIX_BATCH_A_A02_RX8_HOST_INTEGRATION_001/A02_RX8_FIRST_LIVE_001/engine/raw/Packet_0.bin)、[transport receipt](/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/HELIX_BATCH_A_A02_RX8_HOST_INTEGRATION_001/A02_RX8_FIRST_LIVE_001/engine/transport/Packet_0_transport.json)
- [visibility](/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/HELIX_BATCH_A_A02_RX8_HOST_INTEGRATION_001/A02_RX8_FIRST_LIVE_001/RX8_VISIBILITY.json)、[usage](/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/HELIX_BATCH_A_A02_RX8_HOST_INTEGRATION_001/A02_RX8_FIRST_LIVE_001/USAGE_RECEIPT.json)、[run context](/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/HELIX_BATCH_A_A02_RX8_HOST_INTEGRATION_001/A02_RX8_FIRST_LIVE_001/RUN_BINDING.json)
- [獨立事後核對](postrun/POSTRUN_REVIEW.json)、[原始 run checksums](postrun/ORIGINAL_RUN_CHECKSUMS.sha256)、[額度結束 receipt](EXECUTION_CLOSED.json)

原準備 `REPORT.md`／`PREPARATION_CHECKSUMS.sha256` 及所有原始 live receipts 保留；本文件為本次實際結果補充。完成後已停止，無 retry／補跑。
