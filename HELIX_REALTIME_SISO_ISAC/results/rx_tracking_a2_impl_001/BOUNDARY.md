# A2 保守尾端的 RTL 邊界驗證

2026-12-09。輸入採用 `bd826f51c` 的 130 組案例。每個 RF 上升緣都實際執行 `a2_tracker`、`a2_packet_sync`、原 packet RAM 模型與原非同步 stamp FIFO；測台讀取實際 FIFO 頭與 POP。TX 槽表僅供模擬結束後比對。[RTL](../../src/rtl/rx_tracking/a2_tracker.vhd) · [測台](../../tests/rtl/rx_tracking/a2_edges_tb.sv) · [XSim 收據](edges_130/RECEIPT.json)

| 比對口徑 | 案例 | 實際結果 |
|---|---:|---|
| 同一段 TX-valid 持續到 M+32（含當拍） | 130/130 | 1,039 筆，每筆的 TX ordinal、logical center、FIFO tick 與 seq 皆通過，lost=0。 |
| 直接比對前版 M+5 的逐例 TX 槽 | 121/130 相同 | 前版共 1,048 筆。其餘 9 例分屬 3 個情境及 3 種 CDC 寬度，每例均少一個真尾窗；新增或靜默槽 0。 |

令 E 是來源端第一個低拍，F 是同步後第一個低拍，以同一 RX tick 座標表示。發布須滿足 M+32＜F。若 F−E≤32，便有 M＜E；若 F−E=33，M=E 就可能通過。這是保守規則防止靜默中心所依賴的下降沿延遲上界。前次 XPM 行為模擬實測 3 或 4 拍，所掃邊界預算為 2–5 拍。兩段實體傳送之間還須能觀察到低電位；12/08 兩場的 449 對相鄰 burst 中，最短推算間隔下界約 0.471 s。[XPM 收據](../rx_tracking_boundary_003/cdc_002/RECEIPT.json) · [逐案比較](TAIL_COMPARISON.tsv) · [下降沿反例](TAIL_COMPARISON.json)

例如 `last_center_16_before_physical_end`、skew=−1 時，來源第一個低拍 E=247,548，同步後 F=247,551。真尾窗中心 M=247,532，M+5=247,537 仍高；M+32=247,564 已低。前版該例 POP 槽 0、1，保守 RTL 只 POP 槽 0。12/08 保存資料所推得的尾窗右側最小餘裕，SENSE 為 2,361 拍、COMM 為 973 拍；這兩個量來自首 PSS 歸屬條件下的 pcap 上界與已記錄 stamp。[原版 POP](../rx_tracking_boundary_003/tail_witness/POP.tsv) · [保守版 POP](edges_130/POP.tsv) · [現場資料核對](BASELINE.json)

原 P3PDUA 的操作 reset 保留 RAM 內容。標籤 XSim 中第 10,392 次配對寫入讀到前一段標籤，第 10,393 次才讀到本段標籤；ON 加四字後相應為 10,396／10,397。12/08 的 451 個 burst 沒有能指認為舊世代讀取的事件。當時沒有 RAM producer tag，歷史上究竟是否發生過仍是 UNKNOWN。本次保留這個基線限制。OFF 延遲 10,392，ON 10,396；FIFO 保留物理輸出 marker 的 tick。對應同一 logical center，ON 比 OFF 晚 32 ticks；沿用既有計數器的 pre-edge 編號。[舊 RAM 標籤試驗](../rx_tracking_boundary_003/reset_history/RECEIPT.json) · [逐 burst 收據](BASELINE_CENSUS.tsv)
