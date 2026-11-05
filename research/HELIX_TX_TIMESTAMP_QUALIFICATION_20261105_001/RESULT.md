# HELIX CRC 修復線：下一層 TX 觀測資格

日期：2026-11-05。結論：**Host 逐片 software TX timestamp 可在本機離線配對，但尚不能證明 HELIX 的 FPGA TX FIFO 斷料，也不值得只憑此立即再做 RF 批次。** 下一次真正有判別力的觀測仍是同筆 measured TX 的 DAC 前資料連續性或 TX FIFO accepted/read/empty 事件，並與 RX input 異常對應。

## 已完成

- 核對 [上一輪傳輸時序證據](../HELIX_CRC_TRANSPORT_REPAIR_20261105_001/REPORT.md)：失敗 QPSK C2 measured 的 Host-PCAP 第 7→8 片空檔 213 µs，與 RX symbol 7→8 內容變化相容；成功 OTA QPSK C0/C2 仍有 217／188 µs 最大 PCAP 空檔。**最大 Host-PCAP gap 本身不是故障判據**。
- 核對 e81 [LTX](../HELIX_RX72_PSS_RESET_UNCACHED_BUILD_001/artifacts/HELIX_RX72_PSS_RESET_UNCACHED_001.ltx)，SHA256 `53ba730143924d49da0b16567194c5e865c3b3ab428af89990db48f0c6ba53f2`：`debug_cores` 僅 `dbg_hub`、`u_ila_ofdm_input`、`u_ila_rx72_s02s03`，沒有 TX FIFO／DAC 前探針。封存 TX RTL 的 `TxUpsampleIFS_top.vhd` 在 IDLE→SEND 設 `b1_triggerOut`，但未找到本版既有 LTX 可讀的 TX-side 接點；一個 start pulse 也無法證明 active 區段資料連續。
- 本機 `enp2s0` 是 ixgbe，`ethtool -T` 列 software-transmit；但 [目前連線狀態](LINK_STATE.txt) 為 `NO-CARRIER`，不能對 ZCU208 執行同筆 TX/RX 測試。`lsusb` 僅列出 ZCU208 的 FT4232H 等一般 USB 裝置，沒有辨識出獨立 RF IQ recorder；這不代表實驗室不存在未接入本機的儀器。
- 建立 [隔離 loopback 測試](udp_tx_timestamp_loopback.cpp)，使用本機 UDP socket、`SOF_TIMESTAMPING_TX_SCHED | TX_SOFTWARE | SOFTWARE | OPT_ID | OPT_TSONLY`。資料分片與 HELIX 相同：每交易 11×8192 B＋7328 B；同一 socket 連續送 priming 12 片及 measured 12 片。五輪均送收 24/24、讀回 48/48 個 error-queue 事件；每個 ID 0–23 恰有一筆 SCHED 和一筆 SOFTWARE timestamp，無缺漏／重複／截斷。完整數值與 source/binary SHA 見 [資格收據](LOOPBACK_QUALIFICATION.json)。

Linux 官方 [timestamping 文件](https://docs.kernel.org/networking/timestamping.html) 將 `TX_SCHED` 定義為進入 packet scheduler 前的時間，`TX_SOFTWARE` 為送交網卡前、由 driver 產生的時間；UDP `OPT_ID` 的 ID 每個 datagram 遞增。這使真正的 live Host trace 可以區分 userspace `sendto` 空檔與主機排隊／driver 空檔。Kernel timestamp 不是 NIC 實際上線時間，更不是 FPGA 接受或 DAC 發射時間。Loopback PASS 亦不等於 `enp2s0` 實際封包 timestamp PASS；完整三塊的 error queue 容量、讀出與資料拒收仍須另行資格化。HELIX 的 data／control 使用分立的 `udp_socket`，見 `include/udp_transport.h:181–188`；逐片 ID 必須按**實際 data socket** 計數，不能混用 control socket ID。

## 對 CRC 根因的判別界線

| 同筆 measured TX 的觀測 | 可以判定 | 仍不能判定 |
|---|---|---|
| `sendto` 已相鄰，`TX_SCHED` 才出現空檔 | 空檔形成在 userspace 呼叫之後、排程器之前 | FPGA FIFO 是否斷料 |
| `TX_SCHED` 相鄰，`TX_SOFTWARE` 才出現空檔 | 排隊／driver 階段值得追查 | DAC 是否有連續正確 I/Q |
| 兩個 kernel 時間都相鄰，RX 仍錯 | Host 送出階段的長空檔假說被削弱 | RF 與 RX 路徑的責任邊界 |

本輪**沒有**修改正式 Host、RTL、BOOT、NIC 全域設定或 waveform；沒有連板、RF、decoder、FPGA build。當前 `enp2s0` 無 carrier，且沒有可用的同筆 TX-side RF／板內探針，因此 U1／舊 QPSK C2 的 TX underflow 根因仍為 **UNKNOWN**。下一個實板觀測若要值得成本，應在同一 measured transaction 取得 TX FIFO read／empty／序號或獨立 DAC 輸出 IQ，並與 RX ILA 以共同 transaction/content identity 配對。只再量一次 Host gap 或只加大 timeout，無法分辨 TX 內容受損與 RX 接受錯位。

重現本機資格測試：`g++ -std=c++17 -O2 -Wall -Wextra -Werror udp_tx_timestamp_loopback.cpp -o udp_tx_timestamp_loopback`，再執行 `./udp_tx_timestamp_loopback`。此測試只送到 `127.0.0.1` 的暫時 UDP port。
