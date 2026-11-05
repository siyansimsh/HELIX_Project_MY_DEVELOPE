# HELIX 間歇失敗：傳輸機制假說的最新證據與修復線決策

日期：2026-11-05（Asia/Taipei）。本輪只讀取封存收據、PCAP、Host `LOW_TIME_OBSERVER.csv` 及已完成的 C2 內容定位；沒有板卡命令、RF、decoder、FFT、FPGA 建置或 production source 修改。逐 case 數字與檔案 SHA 見 [CASE_TIMING.tsv](CASE_TIMING.tsv)，可由 [analyze_saved.py](analyze_saved.py) 重現。

## 目前專案進展

- 同一操作者聲明的 e81 BOOT session 中，兩筆 BW_LOW／QPSK／OTA 的三塊批次各為 **C0–C2 全部 97,440 B／12 datagrams、CB 3/3、TB CRC PASS，7,708-byte MP4 SHA 一致**。第一筆原 batch 終止於 Host 媒體瀏覽器 EBADF，之後用**同批保存資料**完成媒體驗證，未重傳或重解；第二筆原批完整通過。這是兩筆有限 OTA 整檔正例，不是長期穩定性證明。[第一筆收據](../HELIX_LOW_QPSK_FULL_FILE_ONCE_20261105_001/POSTRUN_SUMMARY.json)、[OTA 接線更正](../HELIX_LOW_QPSK_FULL_FILE_ONCE_20261105_001/OPERATOR_TOPOLOGY_CORRECTION_20261105.json)、[第二筆收據](../HELIX_LOW_QPSK_FULL_FILE_ONCE_20261105_002/POSTRUN_SUMMARY.json)。
- 夾在這兩筆 QPSK 正例之間的同 session **16QAM／OTA** 批次，C0/C1 都是 `timeout_no_data`：各 0/12 RX DATA datagrams、0/97,440 B，沒有解碼；不能記為 CB 0/6 CRC FAIL。Host 端 24 個 TX data datagrams／每 chunk 的 priming 與 measured bytes 均與所綁 waveform 相符。ILA 沒有可用匯出樣本，無法指定是 TX、RF、PSS、OFDM 或 RX export 的哪一段中止。[16QAM 收據](../HELIX_LOW_16QAM_FULL_FILE_ONCE_20261105_001/POSTRUN_SUMMARY.json)、[離線稽核](../HELIX_LOW_16QAM_FULL_FILE_ONCE_20261105_001/audit_001/AUDIT_RESULT.json)。16QAM 的 PSS/SSS 在 TX grid 內隨 whole-grid gain 由 16,384 變 12,212（約 −2.55 dB），屬對照混雜因子，還不是實際 RF 功率或同步失敗證據。
- 約 30 秒／480p、有聲的 QPSK Demo 已有 63 塊 Host-only 方案；較快的 47 塊方案也完成 Host 離線驗證，估 110–130 秒，但兩者都**沒有長片 OTA 資格**。[現行路線](../../docs/HELIX_CURRENT_ROADMAP.md)、[快速版準備](../HELIX_MP4_FAST_OPERATOR_PREP_20261105_001/REPORT.md)。Demo 速度改善與 CRC 根因研究須分開驗收。

## 新完成的傳輸時序反證檢查

本輪用封存的 PCAP parser 逐一核對 11 個 measured acquisitions（舊 QPSK 3、新 QPSK 6、16QAM 2）：每筆兩次 TX 各 12 個 data datagrams，拼接 bytes／SHA 均等於各自 plan 的 priming、measured grid。PCAP 時間戳是 **Host capture**，不是 FPGA 接受、TX FIFO 讀取或 DAC/RF 發射時間。新批次另以 Host monotonic 的 `LOW_TIME_OBSERVER` 分開量測 userspace `sendto` 呼叫。

| 已保存案例 | 結果 | measured TX 最大 PCAP 片間隔 | 第 7→8 片 PCAP 間隔 | Host `sendto` 呼叫間最大空檔 |
|---|---|---:|---:|---:|
| 舊 QPSK／conducted C2 | 完整 transport、CB 0/3／TB FAIL | **213 µs，#7→8** | **213 µs** | 未保存 |
| 新 QPSK／OTA 第 1 筆 C0 | CB 3/3／TB PASS | **217 µs，#8→9** | 4 µs | 0.034 µs |
| 新 QPSK／OTA 第 2 筆 C2 | CB 3/3／TB PASS | **188 µs，#9→10** | 5 µs | 0.036 µs |
| 新 16QAM／OTA C0、C1 | 各 `timeout_no_data`，CRC N/A | 45、20 µs | 3、13 µs | 0.040、0.047 µs |

舊失敗 C2 的已保存 RX Input ILA 在 symbol 7→8 附近有固定模板座標由 −572 向 +6 改變，保存 input 能在正常量化尺度預測失敗 grid；其控制欄位與同批 PASS 案例逐拍相同。[既有定位](../../results/operator_campaigns/HELIX_MP4_QPSK_THREE_CHUNK_PSS_LIVE_001/HELIXQPSK_ILA_CONTENT_THREE_002_ANALYSIS/c2_alignment_review_001/C2_ALIGNMENT_REVIEW.md)。封存 RTL 顯示 TX 以局部 FIFO 水位啟動，active 區段並非每拍都有 empty 防護，因此「供料時序影響 TX 內容」有實作上可能；但該 run 沒有 FIFO occupancy／accepted-read ordinal 或 DAC 前資料，**213 µs 的 Host-PCAP 空檔與 RX 內容變化仍只是相容的線索，不是已證 underflow**。[TX 供料來源審查](../HELIX_BW_COMPARISON_CRC_ROOTCAUSE_MP4_001/tx_source_level_review_001/TX_FEED_AND_CONTROL_DECISION.md)。

兩個新成功案例有 217／188 µs 的 PCAP 空檔，卻沒有相同的 userspace 呼叫間停頓；因此「Linux 程式在相鄰 `sendto` 呼叫之間睡了約 200 µs」**不符合這兩筆成功資料**，「只要 PCAP 最大間隔達約 200 µs 就必失敗」亦有正例反證。舊失敗 C2 未保存 send-call 時間，且 conducted／OTA 拓撲不同；這些正例**沒有反證**「特定進度、水位或下游時序下，#7→8 的空檔會使 TX 斷料」。16QAM 的 no-data 又是另一種失敗階段，不能拿它與舊 C2 的 CB 0/3 合併成單一 CRC 失敗率。

## 因果判定與下一項修復工作

「先收完三塊再解碼」已證明是有用的 Host 排程改良，能在 C0 失敗後保留 C1/C2 的觀測；但**尚未證明它修好了 CRC 間歇失敗**。先前 LOW 的 C0 `timeout_no_data` 發生在該塊 decoder job 之前，本次 16QAM 兩個 no-data 甚至沒有啟動 decoder。相反，舊 C2 是資料完整到 Host、RF/PHY input 已有內容進度異常的另一類錯誤。這些事實不支持把「逐塊 MATLAB 解碼等待」列為所有失敗的唯一原因。

目前最強、仍可反證的修復線假說是：**TX 供料／消費邊界在某些交易狀態下可能使實際發射內容不連續，後續 RX 接受了受損 frame**。若要依此改 Host 節奏或 TX RTL，最小缺口是同一次 measured TX 的 **進入 DAC 前 complex I/Q 或 TX FIFO accepted/read ordinal＋empty 狀態**，並能與 RX input 的 symbol 7→8 內容座標建立同次事件關係。若 TX 內容已在該處變化，修復應落在 TX 供料／buffer 消費；若 TX 連續正確而 RX 仍出現進度變化，應查 RF／RX 至 OFDM input，而不是調 Host `sendto` 間隔。唯讀查核 [e81 配對 LTX](../HELIX_RX72_PSS_RESET_UNCACHED_BUILD_001/artifacts/HELIX_RX72_PSS_RESET_UNCACHED_001.ltx)：debug cores 僅為 hub、RX OFDM input ILA、RX frequency ILA，沒有 TX FIFO／pre-DAC probe。因此現有 e81 JTAG capture 不能直接補此缺口。下一步應先核對現有外部儀器能否提供同筆 TX 輸出觀測；若沒有，保留 `UNKNOWN`，不為追求結論先改 production RTL／BOOT。

**本輪決策：不把單次或兩次 OTA 成功升格為根因修復；不先改固定 delay、timeout、增設 Host pacing 或換 `phys_opt`。** 這些改動目前都缺少能命中實際錯誤邊界的證據。下一步應只資格化上述同次 TX 輸出觀測；另案明確決定是否要付出硬體或 RF 成本。47 塊快速 Demo 可繼續作獨立展示線，但它移除逐塊 ILA、縮短塊間距，不能直接代替根因對照。
