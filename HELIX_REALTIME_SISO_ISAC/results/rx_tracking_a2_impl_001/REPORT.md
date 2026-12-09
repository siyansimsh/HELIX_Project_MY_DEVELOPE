# P3PDUA RX tracking 方案 A2　檢查點 1 停損報告

**FAIL，方案 A 停在功能 XSim。** 2026-12-09 17:55（台北），第一個相機 COMM 窗在發布後第 1 個 RF 拍改變了 IQ 乘法增益。OFF 與 ON 都出現。操作者的驗收區間包含首拍與 TLAST，每一窗都適用。因此整板流程停在 OOC 之前，routed 嘗試 0 次。沿用 P3PDUA，BOOT SHA-256 為 `af817d3bc61ef75b37d3619ee2a5a03fe25e57a03d37dee6b33bc57b272ef4cb`。[停損收據](CHECKPOINT1_STOP.json) · [判準歷程](CHECKPOINT1_DECISION.md)

## 增益實際作用在哪一拍

表中 Q8 為有號乘法器實際使用的正值，256 代表 1.0。時間以同一 ADC 向量的 RF 上升緣計數。每筆變化記在**第一個用新碼乘 IQ 的 RF 拍**。首個 marker 前 `lock=0`；在首個 marker 的上升緣，舊的 `lock=0` 仍允許 `gain_b1 <= gain_b0`。同一緣的 IQ 乘法使用更新前的 `gain_b1`，新值在下一緣生效。這解釋了首窗 +1 拍的反例。TLAST 時鎖存的增益要到 TLAST+1 才作用。這些 Q8 都是正值，亦與 12/03 的 0x800 極性翻轉有別。[P3PDUA AGC 的增益與鎖定](../../src/rtl/p3pdua/automatic_gain_control_v1_0.v#L126) · [乘法與輸出暫存器](../../src/rtl/p3pdua/automatic_gain_control_v1_0.v#L156)

| 閉迴路 COMM | [首拍, TLAST] | 首拍前／首拍／尾拍 Q8 | 窗內發生的變化 |
|---|---|---|---|
| OFF w0 | [104933, 228701] | 143／143／144 | 104934，+1，143→144 |
| ON w0 | [104965, 228733] | 158／157／155 | 104965，+0，158→157；104966，+1，157→155 |
| OFF w1 | [228709, 352477] | 144／144／144 | 0 |
| ON w1 | [228741, 352509] | 152／152／152 | 0 |

完整接收鏈保存了各自的 slot_detected／slot_finished。把兩組實測邊緣送入相同 P3PDUA AGC RTL、相同 ADC、相同 Vref=800，兩條路第一次出現不同的實際乘法碼是 104938 拍，第一個不同的已註冊 IQ 輸出在 104939 拍。原始逐拍檔另列首拍前及窗外的所有增益變化，並對兩個窗各自提供距首拍、距 TLAST 的有號差。[全部變化與兩個窗的相對座標](comm_gains/ALL_CHANGES.tsv.gz) · [逐窗增益](comm_gains/WINDOWS.tsv) · [兩顆實際 AGC 的比對](agc_feedback/RECEIPT.json)

這項判準比較同一 RF 時間軸上的「輸入 IQ 取用增益」與「封包輸出 marker 到 TLAST」。兩者之間還有 decimator 與 packet RAM。要進一步把某個增益變更指定到 FFT 的某個輸出 RE，需沿該筆資料的實際延遲另行配對。[完整鏈接線](../../tests/rtl/rx_tracking/a2_full_tb.sv)

## 來源、原始差異與邊界

- COMM 來自 12/08 第 120 段的相機 TB，TX grid SHA `e92ba82875a6dcfd18a4e011505a4f2dc1046e794c8412781fe853f585536ac3`。以同一 ADC 跑完整接收鏈，中心相位 C 落在 104929、228705 拍。ON/OFF 兩窗各 97,440 B，分別有 **17,974、50,216 bytes 不同**。每個窗的 start、TLAST 與 FIFO tick 都相差 +32。[兩窗原始 SHA 和差異](COMM_DYNAMIC_DIFFERENCE.json) · [自然 detector 與中心輸入](comm_on_center/events.tsv)
- 把 P3PDUA 已保存的、經過 AGC 的相同前端 IQ 餵給 ON，packet RAM 與原版 FFT 在 +32 拍處重現全部 30,944 個封包字與 24,360 個 FFT 字，含兩次 TLAST。這項試驗單獨定位 RAM 與 FFT；固定乘法增益的完整閉迴路另驗。[前端固定的逐字量測](frozen_comm/RECEIPT.json)
- OFF 的 frame101 SENSE 與相機 COMM 各兩窗，與各自 P3PDUA 數位基線共 389,760 B 完全相同。保守尾界的實際 RTL 與原非同步 FIFO 對 130 例讀得 seq 1–1,039，0 靜默、0 重複、0 超額。121 例逐筆相同。其餘 9 例各只略去指定的 E−16／E−4 尾窗，其餘 15,982,591 拍配對 IQ、marker、有效位、TLAST 均相符。九個略去尾窗的同例保留窗，各比較 15,472 拍。[OFF 逐窗身分](OFF_REGRESSION.json) · [逐筆 POP](edges_130/POP.tsv) · [雙 RAM 逐字比對](iq_130/RECEIPT.json)
- E 為 TX-valid 的首個低拍，F 為同步器輸出的首個低拍。M+32＜F 且 F−E≤32 可保證 M＜E；F−E=33 有反例。受測 XPM 相位量到 3 或 4 拍。固定 +32 保存在物理 stamp，中間沒有 64-bit 減法。12/08 兩場，以保存的首 PSS 歸屬回推，真尾窗右側餘裕最少 COMM **973**、SENSE **2,361** 拍；這兩場涵蓋此次保守尾界。M+5 的歷史版本與收據保留在 `bd826f51c`。[界限與反例](TAIL_COMPARISON.json) · [歷史收據與適用條件](BASELINE.json)
- 基線的 RAM 在 reset 後第 10,392 次成對寫入仍可能讀出舊資料，第 10,393 次才讀到新世代。ON 的 +4 字分別是 10,396／10,397。12/08 的 451 個 burst 沒有可歸因到此的事件，實機未記錄 RAM 世代標記，實際發生與否為 UNKNOWN。沿用基線限制。[RAM 世代測試](../rx_tracking_boundary_003/reset_history/RECEIPT.json) · [本輪定位](BASELINE.json)
- 缺窗與有 stamp 缺 IQ 的統計可分辨。ON 刪掉第二個 PSS 得 1 stamp、1 raw、缺窗 1、DEGRADED 0；OFF 令第二個 PSS 提早 32 拍得 2 stamps、1 raw、缺窗 0、DEGRADED 1。測台與硬體窗數分別計算。K=1–4、RX/reset/重擷取、舊 CSR 設定與一致性另有單元收據。[缺窗與 DEGRADED](gaps/RECEIPT.json) · [K 與控制](controls/RECEIPT.json) · [AXI、FIFO 與 reset](csr_002/RECEIPT.json)

## Future work

若要同時保留 P3PDUA 的 OFF 逐位元行為與「兩種模式每窗內的實際乘法增益都固定」，需先決定驗收針對的取樣邊界。此次已有 P3PDUA 相容 OFF 的首窗反例。若維持兩模式同一嚴格判準，可另案評估在第一筆目標 ADC 資料之前鎖住有效增益，將受影響的 OFF 輸出重新核定；只修改 ON 的鎖增益時序仍會留下表中的 OFF 反例。每個方案都應重測首窗與尾窗，並保留原 baseline 的接收結果。

本次功能證據只涵蓋離線數位回路。每個 burst 內的 123,776 拍等距可用該 burst 的 FIFO 核對；跨 burst 的 range 原點則隨首次 PSS 重建，須獨立報告。12/08 現場基線為 226 個 SENSE、6 次 DEGRADED、20 份缺 IQ。候選映像、routed timing 與 ON 的連續 300 段實機驗收皆未執行。[12/08 分母](BASELINE.json) · [跨 burst 定位與原定驗收](../rx_tracking_design_001/PLAN.md)
