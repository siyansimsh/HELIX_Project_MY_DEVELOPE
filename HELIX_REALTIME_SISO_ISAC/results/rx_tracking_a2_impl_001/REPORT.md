# P3PDUA RX tracking 方案 A2　檢查點 1

**12/09 晚間依最新決策，增益階躍的位置以 packet RAM 後、demod 接受的實際 IQ 字序評定。** 乘法器端的 +0、+1 拍仍作為來源追蹤。COMM 原始 w0 的 symbol 0–8 兩模式完全相同，差異從 symbol 9 開始。逐字定位將分開報告零起算的 symbol、窗內及 symbol 內雙樣點字序，以及因個別增益動作造成的 IQ 差異。2026-12-09 17:55（台北）的 `54e8d520e` 保存當時的確認失敗。P3PDUA 基線 BOOT SHA-256 為 `af817d3bc61ef75b37d3619ee2a5a03fe25e57a03d37dee6b33bc57b272ef4cb`。[原停損收據](CHECKPOINT1_STOP.json) · [判準歷程](CHECKPOINT1_DECISION.md) · [乘法器端收據](comm_first_cp/RECEIPT.json) · [真實動態 raw 的逐 symbol 比對](COMM_SYMBOL_DIFFERENCE.json)

固定實際乘法器增益為 Q8 128 後，SENSE 兩窗及 COMM 兩窗各 194,880 bytes，ON/OFF 共 389,760 bytes 逐 byte 相同。原版 SSB/AXI 與候選 OFF 在相同的 3,116,854 ps RF reset 釋放時刻執行 COMM，兩窗 raw、detector、AGC 起迄、FFT 與 FIFO 回讀也相同。先前不同測台之間的第二窗 113-byte 差異另存。[固定增益 SENSE](FIXED_SENSE.json) · [固定增益 COMM](FIXED_COMM.json) · [原版與 OFF 同條件](wrapper_comm_parent/RECEIPT.json) · [跨測台比較](wrapper_comm_off_002/RECEIPT.json)

19:52 的資料端反事實試驗發現，下表來自獨立 AGC 邊緣重播的 Q8 尚不能直接套入原接收鏈。雖然 2,048、4,096 拍兩種預熱的濾波輸出逐字一致，第一段 245 個字中有 213 個與原版不同，首個為 RF 第 105,051 拍。另一段為 32/245。新量測直接在完整閉迴路讀出 Q8、ADC、已註冊乘積、RAM 輸入及 demod 收到的 IQ，供資料端逐字比對。以直接量測作為檢查點 1 的依據。[原始濾波反例](gain_data_words/RECEIPT.json)

## 增益實際作用在哪一拍

表中 Q8 為有號乘法器實際使用的正值，256 代表 1.0。時間以同一 ADC 向量的 RF 上升緣計數。每筆變化記在**第一個用新碼乘 IQ 的 RF 拍**。首個 marker 前 `lock=0`。在首個 marker 的上升緣，舊的 `lock=0` 仍允許 `gain_b1 <= gain_b0`。同一緣的 IQ 乘法使用更新前的 `gain_b1`，新值在下一緣生效。這解釋了首窗 +1 拍的反例。TLAST 時鎖存的增益要到 TLAST+1 才作用。本次所列增益碼均維持正值。[P3PDUA AGC 的增益與鎖定](../../src/rtl/p3pdua/automatic_gain_control_v1_0.v#L126) · [乘法與輸出暫存器](../../src/rtl/p3pdua/automatic_gain_control_v1_0.v#L156)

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

## Future work

若要同時保留 P3PDUA 的 OFF 逐位元行為與「兩種模式每窗內的實際乘法增益都固定」，需先決定驗收針對的取樣邊界。此次已有 P3PDUA 相容 OFF 的首窗反例。若維持兩模式同一嚴格判準，可另案評估在第一筆目標 ADC 資料之前鎖住有效增益，將受影響的 OFF 輸出重新核定。只修改 ON 的鎖增益時序仍會留下表中的 OFF 反例。每個方案都應重測首窗與尾窗，並保留原 baseline 的接收結果。

本次功能證據只涵蓋離線數位回路。每個 burst 內的 123,776 拍等距可用該 burst 的 FIFO 核對。跨 burst 的 range 原點則隨首次 PSS 重建，須獨立報告。12/07 的 32 對「COMM w1 減前一個 SENSE w15」實測原點差為 −6 至 +5 bin。12/08 現場基線為 226 個 SENSE、6 次 DEGRADED、20 份缺 IQ。候選映像、routed timing 與 ON 的連續 300 段實機驗收皆未執行。[12/08 分母](BASELINE.json) · [跨 burst 定位與原定驗收](../rx_tracking_design_001/PLAN.md)
