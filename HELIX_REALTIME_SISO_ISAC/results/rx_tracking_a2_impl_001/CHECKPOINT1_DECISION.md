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

## 閉迴路增益的追加判準

無抖動 COMM 閉迴路中，ON 相對 OFF 的兩份 97,440-byte raw 分別有 17,974、50,216 個位元組不同。兩個實際 PSS 候選均在同一拍，兩個 start 與 TLAST 均延後 32 拍。兩份 ON 輸入獨立解碼器皆通過 CRC，內容與送端 TB 逐 byte 相符。[OFF 時序](comm_off/events.tsv) · [ON 時序](comm_on_center/events.tsv) · [中心相位的 CRC 與 TB](crc_center/RECEIPT.json)

操作者要求以實際 `gain_b1` 進入 IQ 乘法器的有效拍判定窗內穩定性，區間含首拍及 TLAST。ON 與 OFF 均須列出各窗的 Q8 碼、實際變更拍與相對座標；任何有效增益變更落在上述區間即為 FAIL。相同 ADC、相同固定增益的完整閉迴路 ON/OFF 必須實讀到完整 grid 並逐 byte 相同。另須檢查 SENSE 的原始 range 峰值 bin 一致，記錄 Doppler 底。只有這些條件、COMM 三種相位 CRC、保守尾界及其餘功能條件全部通過，才可把動態 raw 差異歸因為預期回授延遲。

## 12/09 晚間修訂　依第一個 CP 評分

操作者保留 OFF（P3PDUA）原本的首窗行為。驗收改看「實際 IQ 乘法取用新碼的 RF 邊緣」相對於該次發布起點 S。首 CP 長 1,600 RF 拍。允許與 OFF 同類的窗起點暫態；另行統計閉區間 [S+1600, TLAST]。COMM 第一窗中 OFF 的 143→144 在 S+1、TLAST−123767，ON 的 158→157 在 S+0、TLAST−123768，157→155 在 S+1、TLAST−123767。兩個第二窗皆沒有窗內變動。固定增益反事實、SENSE range 峰值與 Doppler 底、三種 COMM 相位、保守尾窗及原版同條件比較仍須各有實測收據。原停損記錄保留；正式判定以另外生成的修訂收據為準。[COMM 首 CP 驗證](comm_first_cp/RECEIPT.json) · [原判定](CHECKPOINT1_STOP.json)

同一時間軸上的 AGC 動作，與該 ADC 資料通過 RAM 後的 OFDM symbol 歸屬分開記錄。使用 wire-format 每 symbol 6,960 B 對照兩個動態 COMM 窗，w0 的 symbol 0–8 差 0 B，9–13 依序差 3,562、3,607、3,593、3,606、3,606 B。這份比對無法單獨歸因到某一次增益跳變。[逐 symbol 差異與輸入 SHA](COMM_SYMBOL_DIFFERENCE.json)

## 12/09 晚間補充　以資料端判定

操作者將條件 2 指定為 packet RAM 輸出至 demod 的資料端，須比較實際 OFDM symbol 與窗內雙樣點字序，再列出階躍幅度。上節首 CP 收據只保留乘法器端時序。以幅度比的 20 log₁₀ 換算，143→144 為 +0.060529 dB，158→157 為 −0.055149 dB，157→155 為 −0.111359 dB，兩步合計 −0.166508 dB。以同一份複數 ADC 和有效增益 trace 做有／無階躍的反事實，分別將結果送入原版和 A2 的 packet RAM，讀取送往 demod 的第一個不同 IQ 字。原字序與扣除已知四字後的差分開列出。[乘法器觀測](comm_first_cp/RECEIPT.json) · [COMM 增益與原始碼身分](agc_feedback/RECEIPT.json)

**20:33 資料端 XSim 完成。** 完整 COMM 直接觀測取代上節獨立 AGC 邊緣重播的拍位。OFF 的 143→144 與 ON 的 157→155 都在前窗 TLAST+1 進入乘法器，屬下一窗資料的階躍。兩個反事實皆在零起算 OFDM symbol 9 找到首個不同雙樣點字。原始字差為 +3／+4，扣除 32 拍後為 −1／0。原始 IQ 及兩種讀法都保留。OOC 仍由整個檢查點 1 的結論決定。[資料端收據](gain_data_words_002/RECEIPT.json) · [完整 COMM 乘法器](comm_direct_gains/WINDOWS.tsv)

操作者正式採用「同一 symbol，字序差扣除已知 +4 字後，殘差絕對值 ≤1，階躍幅度與 OFF 同一等級」。兩窗通過此項。第 105,051 拍另設獨立判準，必須重現先前差異並對上完整閉迴路的實際增益與 IQ。相同 ADC、相同 FIR 只換增益歷史，重現了失敗字與原始正確字；獨立測台將 start 刺激提前一拍後，兩種模式各 352,637 拍的增益均與直接量測相符。兩項分別給分。[位置與幅度](DATA_END_ASSESSMENT.json) · [FIR 判定](filter_105051/RECEIPT.json)

## 2026-12-09 23:04　檢查點 1 通過

11 項功能判定全部成立，依操作者的資料端判準撤回 `54e8d520e` 的停損。原始 FAIL 及兩個不相同的 COMM raw 維持可查。SENSE 16 窗的 OFF／ON 峰值全在相同的第 5 個 range bin，Doppler 峰值均為 0 Hz。Doppler 底各為 −52.845、−51.784 dBc，16 筆 ON 物理 stamp 全部晚 32 拍。已按原時限進入 SSB OOC。[修訂收據](CHECKPOINT1_REVISED.json) · [逐窗數據](sense16_rd/SENSE_WINDOWS.tsv)
