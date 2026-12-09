# 檢查點 1 的 130 例判準

2026-12-09，操作者確認以保守版驗收。比較對象為 `bd826f51c` 的 1,048 筆 M+5 輸出。保守版應讀出 1,039 筆。121 例完整保留；另外 9 例各略過指定的第 2 個真槽。保留下來的每一份 IQ、marker、TLAST、TX 槽號及排列順序都要符合參考。實際 FIFO 的 seq 從 1 連續編到 1,039。每缺一個尾窗，後續 seq 相較舊表少一號。任何其他差異均為 FAIL。[舊 POP](../rx_tracking_boundary_003/tail_witness/POP.tsv) · [新 POP](edges_130/POP.tsv) · [逐例對照](TAIL_COMPARISON.tsv)

| 原例名 | skew | 略去的真尾窗 | 例數 |
|---|---|---|---:|
| `last_center_16_before_physical_end` | −1、0、+1 | E−16 | 3 |
| `late_C_after_fall_-16` | −1、0、+1 | E−16 | 3 |
| `late_C_after_fall_-4` | −1、0、+1 | E−4 | 3 |

E 是實際 TX 的第一個低拍，F 是同步輸出的第一個低拍。保守判定要求同一段 TX-valid 持續到 M+32（含）。因此 M+32＜F，當 F−E≤32 就能推出 M＜E。延遲達 33 拍已有 M=E 的反例。XPM 相位掃描量到 3 或 4 拍。12/08 的封包及 stamp 在既有首窗歸屬下推得尾窗右側最小餘裕為 COMM 973 拍、SENSE 2,361 拍，兩場保存的尾窗都容得下 32 拍確認。兩次場次共 226 個 SENSE、225 個 COMM。跨 burst 的 range 原點沿用報告項目，獨立於 burst 內 123,776 拍的對齊。[下降沿反例](TAIL_COMPARISON.json) · [XPM 實測](../rx_tracking_boundary_003/cdc_002/RECEIPT.json) · [12/08 分母與限制](BASELINE.json)

原先 `TAIL_COMPARISON.json` 裡的 `literal_old_rule_status=FAIL` 保存了兩種尾界逐筆完全相等的舊判準。正式檢查點使用本頁修訂口徑。M+5 的歷史證據保留於 `rx_tracking_boundary_003`；此次正式 RTL 只實作 M+32。[歷史設計與證據](../rx_tracking_boundary_003/REPORT.md)

## OFF 與可獨立核對的單元結果

相同 TX 與相同 ADC 向量驅動完整數位接收鏈。OFF 的 SENSE frame101 與相機 COMM 各兩窗，共 389,760 bytes，和各自的 P3PDUA 輸出逐 byte 相同。PSS、AGC 鎖定、封包 TLAST、FFT 最後一拍也在相同 RF tick。兩種波形使用不同 SHA。[逐窗對照](OFF_REGRESSION.json)

K=1 至 4 均在第 K 次 miss 失鎖並可重擷取。四個不同位置缺少配對 IQ 時皆未發布。314 次 AXI 檢查涵蓋舊位址、WSTRB、套用時機、九種未完成指令的 reset、FIFO 滿與清空。9,244 個 RF 拍上的兩個既有設定值與舊同步路徑相同；6,272 次快照對照未見拆字。第一次 CSR 測台混用有初值和無初值的 net 宣告，編譯器拒絕，修正測台宣告後才取得執行結果。[控制單元](controls/RECEIPT.json) · [CSR 測台編譯紀錄](csr/RECEIPT.json) · [CSR 與 FIFO XSim](csr_002/RECEIPT.json)

同一份前端 IQ 的缺窗試驗中，ON 漏第二個 PSS 時為 1 stamp、1 raw、缺窗 1、DEGRADED 0；OFF 第二個 PSS 早 32 拍時為 2 stamps、1 raw、缺窗 0、DEGRADED 1。[逐路計數](gaps/RECEIPT.json)
