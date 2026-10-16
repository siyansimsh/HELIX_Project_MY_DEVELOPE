# Batch A：canonical RX7.3／RX8 硬體觀察

狀態：**PROPOSED — HOST_GAP，未授權 RF，未建立新 live launcher。**

| 項目 | 本輪盤點結果 |
|---|---|
| 候選 cases | A01_RX73 → A02_RX8，兩個獨立 processes |
| 目前 READY cases | **0/2** |
| 目前可排入 live 的 TX budget | **0** |
| 補齊下述 Host 入口後，完整 Batch 上限 | **2 processes／4 TX reservations／4 triggerTX／2 triggerRX** |
| 單一最小新觀察 case | A01_RX73：1 process／2 TX／1 RX；仍須先完成新輸出與 Batch binding |

固定 successor BOOT SHA `94f36a5a2841d911beb41ef7e97997624141bd61d2c8c33bcf7e1c4b3b44f906`，exact 4.900 GHz、20 dB conducted、BW_LOW／SCS30／QPSK／n145／490/1024／ssb_sync10392／TX7.2x。

沿用 `matlab/TX_data_BW_LOW_4P9/QPSK/N_RE_145_RATE_490/` 的既有 SSB、TX grid 與 MAT；SHA 見 eligibility matrix、`receipts/SOURCE_CHECKS.json` 與原 profile。兩筆均採原順序 A：RX disabled → priming → 既有 fragmentation completion barrier 0→1 → enableRX → measured TX → receive／triggerRX → cleanup。無 retry，沒有 RX7.2x PRE／POST 或 RX6 repeat。

## A01_RX73

**已存在的元件**：

- `campaigns/rx6_ptrs_successor_rx73_preldpc_diagnostic_bracket_001/candidate/bracket_runner.cpp` 的 `Rx73Hardware`、`acquire_rx73` 與 10392 配置。
- 同目錄的 `metrics_rx73.py`，及 `campaigns/fresh016_rx7_3_live_localization_1p1_001/decode_rx73_fixed.m`。固定 decoder 本身接受 raw/output 路徑，數學不需改動。
- successor BD 的 demapper S06/S07 → export M08/M09 route；已封存雙 epoch XSim 證據。

**最小缺口**：現有 binary SHA `a4ae1db03b84289f855574471ec8e948eeba42c44daca779545639953e22fbd9` 的 run、session、PRE 前置條件及輸出路徑綁在已停止的舊 bracket。不能重啟它、偽造 PRE PASS，或挪用舊額度。未來只重用既有 acquisition／parser／decoder，建立新的單 case path/budget binding；舊 `run_fixed_bracket_rx73_decode.m` 的 campaign/path 斷言不能原封照搬到新任務。

**驗收**：

- 91,088 bytes／12 datagrams：11×8192＋976，完整 transport 與保存 raw/PCAP 對應。
- LE int16 `I0 I1 Q0 Q1`，Q bit0 valid、I bit0 trigger；沿用既有 sideband 與 Q13 數值解析，不追加 descramble。
- 22,772 positions、21,867 valid QPSK lanes、43,734 soft LLR。
- 固定 Host decoder：CB CRC 3/3、TB CRC PASS、BER 0/21,504，payload SHA `abb6c05f86e9dc5c8817f54997396c9ee68895d5f41e35ba34a5877f501c1e1b`。
- pre-LDPC hard errors 可由 LDPC 修正，不能要求 hard errors 必為零。歷史 triggerOut 對齊限制保留，記錄 marker，不自行新增必須出現 marker 的規則。

## A02_RX8

**已存在的元件**：`reports/rx8_host_length_buffer_parser_contract_qualification_001/candidate/` 中的 `lib/radio_control_10392.cpp`、`rx8_frame_contract.py`、`analyze_rx8_visibility.py`。已完成 123,776-byte contract 的離線資格化與 producer XSim。

**最小缺口**：該 qualification binary 是 socket mock probe，沒有 live launcher。需將已資格化的 123,776-byte length source 接入既有 1+1 capture flow，保存可核對的新 live binary 與 path binding；使用隔離 parser，不能回到 shared CLI 的 123,792-byte guard。這是 Host 整合，不新增 XSim／signal generator／decoder math。

**驗收**：

- 123,776 bytes／16 datagrams：15×8192＋896；完整 attempt 不得有第 17 包或其他額外 data。
- 15,472 paired SSR2 beats equivalent、30,944 complex samples；LE int16 `I0 I1 Q0 Q1`，Q15，沿用 marker 解讀。
- 保存 I/Q、marker 位置、能量／飽和／零值等既有 visibility 指標；沒有獨立 live golden waveform，不建立 correlation 的任意 PASS 門檻。
- 這是同步後、pre-FFT capture；不是 free-running ADC，也不驗 TB CRC／BER。PL TLAST 不直接出現在 Host payload，不能僅由 UDP 包數宣稱量測到 TLAST。
- sample rate 與 processing clock 分開：BW_LOW 有效 complex rate 61.44 MS/s，245.76 MHz 為 RTL clock；不將分批擷取視為連續時間流。

## 一次 Batch 授權與停止政策

準備完成後只需一次 operator Batch 授權，列明有序 case 清單與總上限。工具將同一授權記錄綁到各 case 的獨立結果目錄與額度，不要求每筆再次同意；已用完的歷史授權與 session metadata 不可當成餘額。本輪不建立具有 live 權限的檔案。

開始前一次確認當前 successor session／board owner、20 dB 接線、專用網路、UART／被動 PCAP。可以延續有效 session，不安排跨 boot 測試。每個 case 保存現有 manifest、budget、raw、transport、control/UART、decode 或 I/Q receipts。

- **繼續到已核准的下一個獨立 case**：完整且來源一致的 transport、控制與 cleanup 正常，只有 CRC／BER／LLR count／marker／I/Q 內容不符合預期。保留 FAIL；若 decoder 因內容檢查拒絕，記錄原因，不能造 LLR 或改 golden。
- **停止整個 Batch**：UART fatal/reset、控制 ACK 或 completion barrier 失效、身分或 ownership 不明、RF 接線／安全異常、額度不明、transport drop/truncation/額外包導致 attempt 邊界不可靠、parser/harness exception 或 cleanup 不可確認。
- 不能只按 shell exit code 決定繼續：Host contract/tool error 與 clean content FAIL 須由既有 receipts 區分。舊 bracket 的 blanket fail-fast 不適用新政策，未來 binding 必須明確實作上述規則。
- 無 retry／補測／替換 case；任何 stop 都關閉未用額度。A01 若因 fatal 未到 A02，A02 記 NOT_RUN。

若 RX8 Host 接入超出局部整合，先只排 A01；不得用已通過的 RX7.2x 重測來填滿 Batch。RX6 readback 工作已結案，不列為本 Batch 前置測試。
