# P3PDUA RX tracking 方案 A2　檢查點 1

**2026-12-09 23:04 台北，檢查點 1 的 11 項離線判定全部通過。** 原停損 `54e8d520e` 已依核准的新判準撤回。130 例實際 FIFO 有 1,039 筆，9 例各少指定的一筆真尾窗，保留槽的 15,982,591 個 IQ／marker／TLAST 字均與原對照相符。COMM 的早、中、晚三種 PSS 位置共 6/6 CRC 與獨立 TX TB 相符。原始 ON/OFF 的 17,974、50,216 B 差異與第 105,051 拍的診斷分別留存。[檢查點總收據](CHECKPOINT1_REVISED.json) · [逐槽](TAIL_COMPARISON.tsv) · [解碼](crc_phase_sweep/RECEIPT.json) · [獨立 FIR 定位](filter_105051/RECEIPT.json)

| SENSE N=16，完整 SSB/AXI、AGC 與 demod | OFF | ON |
|---|---:|---:|
| 實讀 stamp／完整 97,440 B raw | 16／16 | 16／16 |
| 逐窗 range 峰值（平移前，從 0 起算） | 16/16 在 bin 5 | 16/16 在 bin 5 |
| 整張 RD 峰值 | bin 5、0 Hz | bin 5、0 Hz |
| 峰值振幅／Doppler 底振幅 | 0.506439／0.00115421 | 0.522906／0.00134655 |
| Doppler 底相對該圖峰值 | −52.845 dBc | −51.784 dBc |

同一份 frame101 數位 TX／ADC 輸入下，ON 的 16 筆 stamp 相對各自的 OFF 全部晚 32 個 RF 拍，兩邊各 15 個窗間距均為 123,776 拍。每張圖有 27,840 個 dB 值與現行 Host RD 函式逐值相符。Doppler 底取 bin 5 排除峰值與左右鄰點後其餘 13 個 Doppler bin 的振幅中位數，ON 比 OFF 高 1.061 dB。逐窗表列出 32 窗的 Q8、RF 起迄、range 峰值和 raw SHA。此量測的底來自數位閉迴路的頻譜。[每窗 Q8 與 range](sense16_rd/SENSE_WINDOWS.tsv) · [RD 數值與來源 SHA](sense16_rd/RECEIPT.json) · [OFF](sense16_off/RECEIPT.json) · [ON](sense16_on_002/RECEIPT.json)

**完整 COMM 鏈量到兩個階躍都出現在第 10 個 OFDM symbol。** 以 demod 接受的雙樣點字計，w0 的階躍由 OFF 的字 416 移到 ON 的字 419，w1 由字 414 移到 418。兩者的原始字序差為 +3、+4。每字含 8 個 RF 拍，計入已知的 32 拍回授位移後，殘差為 −1、0 字。下表保留兩套座標。基線 BOOT SHA-256 為 `af817d3bc61ef75b37d3619ee2a5a03fe25e57a03d37dee6b33bc57b272ef4cb`。舊停損 `54e8d520e` 依當時判準保存。[資料端 XSim 收據](gain_data_words_002/RECEIPT.json) · [原停損](CHECKPOINT1_STOP.json) · [判準歷程](CHECKPOINT1_DECISION.md)

固定實際乘法器增益為 Q8 128 後，SENSE 兩窗及 COMM 兩窗各 194,880 bytes，ON/OFF 共 389,760 bytes 逐 byte 相同。原版 SSB/AXI 與候選 OFF 在相同的 3,116,854 ps RF reset 釋放時刻執行 COMM，兩窗 raw、detector、AGC 起迄、FFT 與 FIFO 回讀也相同。先前不同測台之間的第二窗 113-byte 差異另存。[固定增益 SENSE](FIXED_SENSE.json) · [固定增益 COMM](FIXED_COMM.json) · [原版與 OFF 同條件](wrapper_comm_parent/RECEIPT.json) · [跨測台比較](wrapper_comm_off_002/RECEIPT.json)

**依操作者 12/09 的正式判準，資料端位置與幅度 PASS；RF 105,051 拍的 FIR 差異另外驗證，也 PASS。** 位置規則為相同 symbol、原始字差減 4 後的絕對值最多 1 字，並保留與 OFF 同等級的階躍。基線原有窗內階躍；A2 保留此機制，32 拍是設計預期的時間平移。105,051 拍則由下節獨立的回授重播及同一 FIR 對照解釋，這項判定沒有用到四字的容許量。[位置與幅度判定](DATA_END_ASSESSMENT.json) · [獨立 FIR 判定](filter_105051/RECEIPT.json)

19:52 的資料端反事實試驗發現，下表來自獨立 AGC 邊緣重播的 Q8 尚不能直接套入原接收鏈。雖然 2,048、4,096 拍兩種預熱的濾波輸出逐字一致，第一段 245 個字中有 213 個與原版不同，首個為 RF 第 105,051 拍。另一段為 32/245。新量測直接在完整閉迴路讀出 Q8、ADC、已註冊乘積、RAM 輸入及 demod 收到的 IQ，供資料端逐字比對。以直接量測作為檢查點 1 的依據。[原始濾波反例](gain_data_words/RECEIPT.json)

## 完整 COMM 閉迴路的直接讀值

在同一份 ADC 向量上同時記錄已註冊的乘積、FIR 有效輸出、packet RAM 的 marker 與 demod 收到的 IQ。兩種模式各自重現加探針前的兩份 raw、PSS、TLAST 與 FIFO stamp。下表列出有效乘法碼真正變更的 RF 拍。兩種模式的 w1 在發布首拍前已取用新碼，先前送入 RAM 的 IQ 仍會進入 w1。[OFF 原始收據](comm_data_off/RECEIPT.json) · [ON 原始收據](comm_data_on/RECEIPT.json) · [實際乘法 Q8 逐窗表](comm_direct_gains/WINDOWS.tsv)

| 使用該 IQ 的窗 | OFF 變化／RF 拍 | ON 變化／RF 拍 | OFF／ON 幅度變化 |
|---|---|---|---|
| w0，取得首窗時的最後一步 | 142→143，104932，首 marker 前 1 拍 | 158→157，104965，首 marker 同拍 | +0.0610／−0.0551 dB |
| w1，前窗結束後的第一步 | 143→144，228702，w0 TLAST 後 1 拍 | 157→155，228734，w0 TLAST 後 1 拍 | +0.0605／−0.1114 dB |

ON 的 158→157→155 合計 −0.1665 dB，分兩個回授事件發生。OFF 的 w0／w1 乘法碼在各自首拍至 TLAST 依序保持 143／144。ON 的 w0 首拍取用 157，保持至 TLAST；w1 全段取用 155。原始時間軸都保留於直接量測的資料。下節另列早先用獨立 AGC 重播所得的數字。[逐次變更與 RF 拍](comm_direct_gains/ALL_CHANGES.tsv.gz) · [直接量測的 CP 診斷](comm_direct_first_cp/RECEIPT.json)

### 同一份 ADC 在資料端的階躍位置

各模式分別以真實閉迴路的有效增益和保持變更前增益的對照跑同一個 FIR／packet RAM。對每次變更找出「兩路被 demod 接受、IQ 值首次不同」的 64-bit 字，每字含兩個複數樣點。首 symbol 為 1,224 字，此後各 1,096 字。表內從 0 編號，第 9 號 symbol 的首字是窗內字 9,992。以該階躍後第 64–127 字的 IQ 功率計算實測 RMS 階差。完整閉迴路的 30,944 對 IQ 字在兩個模式各自重現，兩種預熱長度下的 FIR 輸出相同，每個模式另由 310 組 ADC 與 Q8 重算並核對四個有號乘積。[逐字收據與輸入 SHA](gain_data_words_002/RECEIPT.json) · [demod 逐字觀測](gain_data_words_002/packet_words.tsv.gz)

| 窗 | OFF 窗內字／symbol 內字 | ON 窗內字／symbol 內字 | 原始差／扣除四字後 | 資料端量得 RMS 階差 OFF／ON |
|---|---|---|---|---|
| w0 | 10408／416 | 10411／419 | +3／−1 字 | +0.0577／−0.0553 dB |
| w1 | 10406／414 | 10410／418 | +4／0 字 | +0.0608／−0.1110 dB |

資料端量到 RAM 輸入到 demod 的延遲為 OFF 83,138、ON 83,170 個 RF 拍。窗口的物理發布時間也移後 32 拍。另以同序號直接比較兩個模式的完整輸出，w0 第一次不同在窗內字 10,407（symbol 9 內字 415），w1 從窗內字 0 即不同，當時已承接各模式自己的增益。這項比較包含先前全部增益歷史，表中的單步對照則保留其餘輸入相同。[實際觀測與反事實](gain_data_words_002/RECEIPT.json) · [各 symbol 的 raw RMS](gain_data_words_002/COMM_RAW_LEVELS.tsv)

### RF 105,051 拍的獨立根因

1. 在原來的獨立 AGC 測台，把記錄的發布 tick 當成外部 start 輸入，完全重現舊變更檔 SHA `cc6336b0…`。OFF 在 104934 拍從此重播得到 144；同一拍完整閉迴路的待用碼是 144，實際乘法碼仍是 143。該拍 ADC 字為 `fb1605adff60ff1d`，下一拍的已註冊乘積是 `fd41032bffa6ff81`，四個有號樣點都符合 Q8=143。AGC 的非阻塞更新分別保存待用碼、乘法碼與 lock；首個已發布 marker 的記錄拍，與在外部測台驅動同等鎖定歷史所需的邊緣，相差一拍。[直接量測](comm_data_off/RECEIPT.json) · [AGC 暫存器](../../src/rtl/p3pdua/automatic_gain_control_v1_0.v#L126)
2. 在同一份已編譯的 AGC 測台、同一份 ADC、相同 TLAST 下，僅將外部 start 刺激提前一拍。OFF 與 ON 各 352,637 拍的有效增益與各自完整鏈逐拍相同，差異均為 0。這項移動只用於查明測台刺激和原始記錄的對應，原始發布、FIFO 及資料字序維持原觀測。[兩組刺激、收據與分母](feedback_phase/RECEIPT.json)
3. 再於同一次 XSim 把兩種 Q8 歷史送進相同的乘法器、LOW FIR 與雙樣點重組器。RF 105051 拍，外部重播的 OFF 輸出為 `000efe96ffae002a`；完整鏈增益重建為 `000dfe96ffad002a`，與原版和直接探針都逐位相同。這是該輸入在第一個錯誤增益後 117 拍出現的首對相異 FIR 樣點。首段、次段各 245 對，舊 OFF 分別有 213、32 對相異，新 OFF 兩段均為 0；兩種預熱長度（2,048、4,096 拍）結果相同。ON 也逐對重現其自身的完整閉迴路。舊 FIR 失敗收據保留。[獨立判定](filter_105051/RECEIPT.json) · [逐對資料](filter_105051/FIR_AB.tsv) · [原失敗](gain_data_words/RECEIPT.json)

## 先前獨立重播的乘法器觀測

以下表格保留以外部事件驅動兩顆獨立 AGC 時的結果。Q8 的 256 代表 1.0；每列列出此重播中首次以新碼乘 IQ 的 RF 拍。AGC 的 `gain_b0` 保存待用碼，`gain_b1` 供乘法器取用，首窗鎖定與 TLAST 更新分別控制這兩個暫存器。實際混合語言閉迴路的回授直接來自 packet RAM，必須在同一測台上追蹤至資料端。兩個試驗有獨立的原始收據。[P3PDUA AGC 的增益與鎖定](../../src/rtl/p3pdua/automatic_gain_control_v1_0.v#L126) · [IQ 乘法與輸出暫存器](../../src/rtl/p3pdua/automatic_gain_control_v1_0.v#L156) · [重播反例](gain_data_words/RECEIPT.json)

12/08 保存的 demod 控制字 `0xB0007000 = 0x00392190`，低兩個 9-bit 欄位依序解為 400 與 144。demod 在第一個被接受的 trigger 載入 CP1，首 symbol 結束後改用 CP2。61.44 MS/s 對 245.76 MHz 是每個複數樣點 4 RF 拍。**首 CP 為 1,600 RF 拍**，即以實際發布起點 S 為零的 +0 至 +1,599 拍，其他 symbol 的 CP 為 576 拍。首 CP 前半段捨棄，後半段進 OFDM 的 FIFO。下表判準使用發布時鐘與 AGC 乘法取碼的 RF 邊緣。若要將特定 ADC 樣點映射到 FFT 輸入，還要另外計入濾波及 packet RAM 延遲。[12/08 UART](../p3_lab_20261208_P3PDUA_boot1/uart.tsv#L25) · [實際 demod 狀態機](../p3p_build_001/HELIX_exact4900_bwlow_rx6_atomic_candidate_016/HELIX_exact4900_bwlow_rx6_atomic_candidate_016.gen/sources_1/bd/design_1/ipshared/981b/src/OFDM_demod_TOP_v3.vhd#L204) · [完整鏈測台設定](../../tests/rtl/rx_tracking/a2_wrapper_tb.sv#L47)

| 閉迴路 COMM | [首拍, TLAST] | 首拍前／首拍／尾拍 Q8 | 窗內發生的變化 |
|---|---|---|---|
| OFF w0 | [104933, 228701] | 143／143／144 | 104934，+1，143→144 |
| ON w0 | [104965, 228733] | 158／157／155 | 104965，+0，158→157，104966，+1，157→155 |
| OFF w1 | [228709, 352477] | 144／144／144 | 0 |
| ON w1 | [228741, 352509] | 152／152／152 | 0 |

完整有限 burst 中，每窗含 15,472 個雙樣點有效拍。首拍至 TLAST 相隔 `8 × (15,472 − 1) = 123,768` 個 RF 拍。首個 slot_detected 之後，AGC 的 lock 保持到 reset；其後只有 slot_finished 會寫有效增益庫，乘法器於 TLAST+1 才取新值。在 123,776 拍等距的相鄰窗中，這是下一窗的 S−7 拍。這個關係說明後續窗如何保持固定增益，也指出必須獨立量首窗。逐窗驗證仍對照實際 marker、TLAST 與完整增益 trace。

完整接收鏈保存了各自的 slot_detected／slot_finished。把兩組實測邊緣送入相同 P3PDUA AGC RTL、相同 ADC、相同 Vref=800，兩條路第一次出現不同的實際乘法碼是 104938 拍，第一個不同的已註冊 IQ 輸出在 104939 拍。原始逐拍檔另列首拍前及窗外的所有增益變化，並對兩個窗各自提供距首拍、距 TLAST 的有號差。[全部變化與兩個窗的相對座標](comm_gains/ALL_CHANGES.tsv.gz) · [逐窗增益](comm_gains/WINDOWS.tsv) · [兩顆實際 AGC 的比對](agc_feedback/RECEIPT.json)

這項判準比較同一 RF 時間軸上的「輸入 IQ 取用增益」與「封包輸出 marker 到 TLAST」。兩者之間還有 decimator 與 packet RAM。要進一步把某個增益變更指定到 FFT 的某個輸出 RE，需沿該筆資料的實際延遲另行配對。[完整鏈接線](../../tests/rtl/rx_tracking/a2_full_tb.sv)

## 來源、原始差異與邊界

兩個角色各自使用可重建的 ADC 向量。TX 逐框 DAC SHA、無效時段保存的匯流排資料、19 拍數位通道延遲與固定雜訊種子共同決定輸入。前端使用既有的已註冊 CFO bypass。COMM、SENSE 的波形與 ADC SHA 各自綁在收據中。[向量產生器](../../tests/rtl/rx_tracking/boundary_capture.py#L77) · [兩種角色的輸入身分](OFF_REGRESSION.json)

- COMM 來自 12/08 第 120 段的相機 TB，TX grid SHA `e92ba82875a6dcfd18a4e011505a4f2dc1046e794c8412781fe853f585536ac3`。以同一 ADC 跑完整接收鏈，中心相位 C 落在 104929、228705 拍。ON/OFF 兩窗各 97,440 B，分別有 **17,974、50,216 bytes 不同**。每個窗的 start、TLAST 與 FIFO tick 都相差 +32。[兩窗原始 SHA 和差異](COMM_DYNAMIC_DIFFERENCE.json) · [自然 detector 與中心輸入](comm_on_center/events.tsv)
- 把 P3PDUA 已保存的、經過 AGC 的相同前端 IQ 餵給 ON，packet RAM 與原版 FFT 在 +32 拍處重現全部 30,944 個封包字與 24,360 個 FFT 字，含兩次 TLAST。這項試驗單獨定位 RAM 與 FFT。固定乘法增益的完整閉迴路另驗。[前端固定的逐字量測](frozen_comm/RECEIPT.json)
- OFF 的 frame101 SENSE 與相機 COMM 各兩窗，與各自 P3PDUA 數位基線共 389,760 B 完全相同。保守尾界的實際 RTL 與原非同步 FIFO 對 130 例讀得 seq 1–1,039，0 靜默、0 重複、0 超額。121 例逐筆相同。其餘 9 例各只略去指定的 E−16／E−4 尾窗，其餘 15,982,591 拍配對 IQ、marker、有效位、TLAST 均相符。九個略去尾窗的同例保留窗，各比較 15,472 拍。六個在窗內刻意重置的案例，比到原版與候選同拍截斷為止。[OFF 逐窗身分](OFF_REGRESSION.json) · [逐筆 POP](edges_130/POP.tsv) · [雙 RAM 逐字比對](iq_130/RECEIPT.json)
- E 為 TX-valid 的首個低拍，F 為同步器輸出的首個低拍。M+32＜F 且 F−E≤32 可保證 M＜E。F−E=33 有反例。受測 XPM 相位量到 3 或 4 拍。固定 +32 保存在物理 stamp，中間沒有 64-bit 減法。12/08 兩場，以保存的首 PSS 歸屬回推，真尾窗右側餘裕最少 COMM **973**、SENSE **2,361** 拍。這兩場涵蓋此次保守尾界。M+5 的歷史版本與收據保留在 `bd826f51c`。[界限與反例](TAIL_COMPARISON.json) · [歷史收據與適用條件](BASELINE.json)
- 基線的 RAM 在 reset 後第 10,392 次成對寫入仍可能讀出舊資料，第 10,393 次才讀到新世代。ON 的 +4 字分別是 10,396／10,397。12/08 的 451 個 burst 沒有可歸因到此的事件，實機未記錄 RAM 世代標記，實際發生與否為 UNKNOWN。沿用基線限制。[RAM 世代測試](../rx_tracking_boundary_003/reset_history/RECEIPT.json) · [本輪定位](BASELINE.json)
- 缺窗與有 stamp 缺 IQ 的統計可分辨。ON 刪掉第二個 PSS 得 1 stamp、1 raw、缺窗 1、DEGRADED 0。OFF 令第二個 PSS 提早 32 拍得 2 stamps、1 raw、缺窗 0、DEGRADED 1。測台與硬體窗數分別計算。K=1–4、RX/reset/重擷取、舊 CSR 設定與一致性另有單元收據。[缺窗與 DEGRADED](gaps/RECEIPT.json) · [K 與控制](controls/RECEIPT.json) · [AXI、FIFO 與 reset](csr_002/RECEIPT.json)

## COMM 解碼

**在無抖動的相機 COMM 測例，ON 模式 raw 與 OFF 不逐 byte 相同，原因是 AGC 回授晚 32 拍，屬於設計預期。** 反事實試驗使用原先相同的 ADC 串流、真實 detector 與完整閉迴路連線，只在測台把兩顆 AGC 的有效乘法碼都固定為正的 Q8=128（0.5）。兩個自然 PSS 的 RF ticks 仍是 104929、228705。ON 相對 OFF 的首拍、TLAST、FIFO stamp 都維持 +32，兩份 raw 合計 **194,880 B，差異 0**。這項定位與「已發布窗內增益必須不變」是兩項獨立判定，後者已出現反例。[固定增益反事實](FIXED_COMM.json) · [原始動態差異](COMM_DYNAMIC_DIFFERENCE.json)

COMM 的首個 C 取自自然 PSS。對同一 ADC 串流，在 detector 輸出後將第二個 C 分別置於 M−32、M、M+32。原始 detector 事件在三場都完整保存。每個位置各解兩份完整 raw，合計 CRC **6/6**。同一相機 TB 的六次解碼結果，均與獨立 encoder 提交的 2,688 B 逐 byte 相符，TB SHA `f1ce9f6271887e93f0b4c29cb5c9ed0217fff9ccfc8460ec92ee55c1c0291415`。參考 TB 只在解碼結束後核對。三組都在物理 tick 104964、228740 讀出 FIFO 記錄。[三種確認位置的六次解碼](crc_phase_sweep/RECEIPT.json)

## 整合 wrapper 與參考測台

同一個 COMM ADC 向量有兩種接法。元件測台直接連 PSS、packet_sync 和 demod。整合測台透過 SSB wrapper 與 AXI 寫 R0／R1，再釋放 RF reset。在兩種接法間直接比 A2 OFF 與歷史元件基線，w0 差 0 B，w1 差 **113 B**，全部在 OFDM symbol 9（從 0 起算）。完整 wrapper 均產生兩個 marker、兩次 TLAST、兩份 grid 與兩筆 FIFO POP。該跨測台逐 byte 比較保留為 FAIL。裸元件測台的 OFF 四窗回歸另有各自參考。[跨測台的每個 symbol 差異](wrapper_comm_off_002/RECEIPT.json) · [元件測台的同條件回歸](OFF_REGRESSION.json)

## 原停損當時的待辦

若要同時保留 P3PDUA 的 OFF 逐位元行為與「兩種模式每窗內的實際乘法增益都固定」，需先決定驗收針對的取樣邊界。此次已有 P3PDUA 相容 OFF 的首窗反例。若維持兩模式同一嚴格判準，可另案評估在第一筆目標 ADC 資料之前鎖住有效增益，將受影響的 OFF 輸出重新核定。只修改 ON 的鎖增益時序仍會留下表中的 OFF 反例。每個方案都應重測首窗與尾窗，並保留原 baseline 的接收結果。

本次功能證據只涵蓋離線數位回路。每個 burst 內的 123,776 拍等距可用該 burst 的 FIFO 核對。跨 burst 的 range 原點則隨首次 PSS 重建，須獨立報告。12/07 的 32 對「COMM w1 減前一個 SENSE w15」實測原點差為 −6 至 +5 bin。12/08 現場基線為 226 個 SENSE、6 次 DEGRADED、20 份缺 IQ。候選映像、routed timing 與 ON 的連續 300 段實機驗收皆未執行。[12/08 分母](BASELINE.json) · [跨 burst 定位與原定驗收](../rx_tracking_design_001/PLAN.md)

## SSB OOC　2026-12-09 23:07

以 Vivado 2022.2 合成唯一更動的 SSB 子件。DCP SHA-256 為 `3e16caa395700e95513303d34df8e2ee637b395eb96ddb168e199ac0d3f60480`。九份功能來源逐一比對實際 XSim 的 SHA 與 synthesis transcript，外層 generated wrapper 亦對上 overlay。OOC 有 10,704 LUT、14,265 FF、29 RAMB36、2 RAMB18、228 DSP，三個觀察輸入皆存在且無未解析子件。XDC 解析時的 `Designutils 20-1280` 指向既有的未實例化 `ila_SSB`，P3P 的相同 OOC 記錄亦有該訊息。整板的兩顆 ILA 在 link 階段沿用原整合腳本。[OOC 收據](board/OOC_RECEIPT.json) · [資源](board/ssb_util.rpt) · [候選 log](board/a2_ooc.log) · [基線 log](../p3p_build_001/rx_ooc.log)
