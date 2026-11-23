# RXR grant 到擷取與退休的時序審查

比較基準為回覆暫存器候選 routed 46。三個固定終點是 producer 的 capturing_reg/D 與兩個 bank_events[*].release_q_reg/D，共同起點是 START grant 接收器的 dest_req_ext_ff_reg/C。路徑屬 4.069 ns RF 時脈域，原 routed setup 分別為 −0.054、−0.046、−0.029 ns。採用整板仍為 012 routed 38。 [原完整起迄與時脈](../results/ps_board_012_107_rxr_reply_bank_draft_routed_001/work/FAILURES.rpt) · [原 routed 有效 XDC](../results/ps_board_012_107_rxr_reply_bank_draft_routed_001/work/EFFECTIVE.xdc)

| 原生名目 STA | 擷取 setup | bank 0 退休 setup | bank 1 退休 setup | 三腳最差 hold |
|---|---:|---:|---:|---:|
| 回覆暫存器基準 | +1.694 ns | +1.732 ns | +1.700 ns | +0.443 ns |
| 四段 cookie 比較 | +1.521 ns | +1.559 ns | +1.527 ns | +0.450 ns |
| 在 payload mux 前比較 cookie | +1.499 ns | +1.517 ns | +1.517 ns | +0.338 ns |

四段比較的 14 案、前移 cookie 比較的 19 案逐拍等價均通過。兩個候選的三條定向 setup 都退步，因此停在原生層級。前移 cookie 比較讓三個終點的全來源最差 setup 改善 0.559 至 0.591 ns。這三筆原本起於 FIFO 寫入指標，候選改由 producer 的 issue_pending 限制。 [四段名目 STA](../results/ps_board_012_109_rxr_cookie_order_nominal_001/QA.json) · [前移比較的名目 STA](../results/ps_board_012_110_rxr_cookie_before_mux_nominal_001/QA.json)

## 實際比較條件

前移 cookie 比較後，grant 至擷取的最差代表由 11 增至 12 層，資料延遲 2.357→2.552 ns，其中邏輯 0.874→0.923 ns，估計連線 1.483→1.629 ns。三個 CARRY8 的末級 fan-in 包含 transport 和 START grant 的全部 payload bits 64–127，以及 bound_nonce 的 64 位和 raw grant 請求。這條競爭路徑是選取 payload 之後的 nonce 判定。 [前移比較完整路徑](../results/ps_board_012_110_rxr_cookie_before_mux_nominal_001/work/candidate.PRODUCER_max.rpt) · [carry fan-in](../results/ps_board_012_110_rxr_cookie_before_mux_cone_001/work/CONE.tsv)

第三個候選把 cookie、nonce、opcode、ticket 的完整 payload 驗證移到兩個 RF 來源，各產生一位 veto，再用原 raw grant 選擇。Pending、回覆、reservation／epoch、容量與 producer_next 仍在原邊緣使用當前值。原 raw delivery、collision 和同步握手保持參與同拍 veto。24 個 XSim 案例涵蓋錯 nonce、零 nonce、錯 transport ticket、未定義 opcode、正常 START 和無效 START 與 SOF 同拍。原生時序驗收固定原 grant 三腳及同腳全來源 max/min，並量 running、stopping 和回覆控制 D。 [24 案回歸](../results/ps_board_012_111_rxr_payload_verdict_xsim_001/QA.json)

## 可重建輸入

- [實際編譯 RTL 檔案與 SHA-256](../results/rxr_grant_local_review_001/COMPILED_RTL.json)
- [原版至四段比較的 diff](../results/rxr_grant_local_review_001/routed46_to_segmented.diff)
- [原版至前移 cookie 比較的 diff](../results/rxr_grant_local_review_001/routed46_to_premux.diff)
- [原生名目測量 Tcl 與時脈設定](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_cookie_order/nominal.tcl)
- [原生名目基準完整 max](../results/ps_board_012_110_rxr_cookie_before_mux_nominal_001/work/original.PRODUCER_max.rpt) · [min](../results/ps_board_012_110_rxr_cookie_before_mux_nominal_001/work/original.PRODUCER_min.rpt)
- [四段比較完整 max](../results/ps_board_012_109_rxr_cookie_order_nominal_001/work/candidate.PRODUCER_max.rpt) · [min](../results/ps_board_012_109_rxr_cookie_order_nominal_001/work/candidate.PRODUCER_min.rpt)
- [前移比較完整 max](../results/ps_board_012_110_rxr_cookie_before_mux_nominal_001/work/candidate.PRODUCER_max.rpt) · [min](../results/ps_board_012_110_rxr_cookie_before_mux_nominal_001/work/candidate.PRODUCER_min.rpt)
- [原版至完整 payload verdict 的 diff](../results/rxr_grant_local_review_001/routed46_to_payload_verdict.diff)

## 完整 payload 驗證候選結果

三條固定 grant setup 均改善 0.699 ns，擷取與兩個 bank 退休分別為 +2.393、+2.431、+2.399 ns。三條 hold 各降 0.009 ns，最差 +0.434 ns。擷取代表由 11 層降至 6 層，資料延遲 2.357→1.658 ns，估計邏輯及連線各少 0.351／0.348 ns。同三腳全來源最差 setup 逐腳相同，四個 fence D 的全來源 setup 仍為正，最大退步為回覆 SEND 的 0.074 ns。原生全件仍為 33 setup、零 hold／pulse。三個 RXR 來源改動皆由實際合成收據核對。 [原生量測與完整 reports](../results/ps_board_012_111_rxr_payload_verdict_nominal_001/QA.json) · [合成收據](../results/ps_board_012_111_rxr_payload_verdict_native_001/QA.json)

實際 XPM 掛載保存 027 的兩格各 97,440 B，與原 Host 輸入逐位元一致。實際 AXI 同拍取消為零 grant、零封包。已啟動同基準、同 117 子件只替換 RXR 的整板 post-opt。 [027 掛載收據](../results/ps_board_012_111_rxr_payload_verdict_mount_001/QA.json) · [整板計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_payload_verdict/BOARD_PLAN.json)

整板 post-opt 實際讀入 117 個子 DCP，相對比較板只改 RXR。三個固定 grant setup 各改善 0.699 ns，候選裕量 +2.186／+2.224／+2.192 ns，最差 hold +0.295 ns。整板同為 25 個 setup／recovery，WNS／TNS −1.095／−16.874 ns。六份固定守門及有效 XDC 相同。CDC 仍是 2,329 筆，三個既有 CLR 的 CDC-12 改報來源。已用同一對 DCP 啟動唯讀查詢，逐腳比對完整 fan-in、真值與 max/min。 [整板終態](../results/ps_board_012_111_rxr_payload_verdict_board_opt_001/QA.json) · [三筆 CDC 差異](../results/ps_board_012_111_rxr_payload_verdict_board_opt_001/CDC_DELTA.json)

三個 CDC-12 目的腳的實際圖各有 158、188、187 列，兩版全等。兩份圖均包含所有前後報表代表來源。實際 max/min 與有效 XDC 完全相同。已以原 routed donor 啟動增量放置，取得實際放置後的同腳 grant max/min 及守門。 [CLR 圖與雙角收據](../results/ps_board_012_111_rxr_payload_verdict_board_cdc_001/QA.json) · [增量放置計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_payload_verdict/PLACE_PLAN.json)

## 合併後的共因與驗收

112 的 placed 補驗顯示 64 個私有資料 CE 全部接 VCC。指定 FFT 起點到這批 CE 的 max/min 均無路徑，全部 64 個私有資料 D 仍以真正的 OFDM I/Q 來源計時，最差 +2.221／+0.137 ns。兩個 bank release 仍由同一 `expected_symbol[2]` 限制。Bank 0 代表為 −0.051 ns、13 個 LUT 層，資料延遲 3.670 ns 含邏輯 1.140 ns 與連線 2.530 ns。共用路徑包含 FFT 座標故障判斷、排空資格與消費端擷取／退休裁決。另有 bank 1 首字擷取負腳。這三個控制腳與已拆開的資料 CE 是不同的時序群組。[112 全部資料 D 與 CE](../results/ps_board_012_112_rxr_write_data_staging_placed_data_readback_001/QA.json) · [雙 bank 完整時脈路徑](../results/ps_board_012_112_rxr_write_data_staging_placed_001/work/WRITE_fft_bank_release_max.rpt)

113 使用 107 的基準加入 108 的原邊緣封包計數、111 的完整 payload verdict 與 112 的私有資料取樣。相對 107 的 17 份實際編譯來源共有四份異動。合併後重新驗證 grant、同拍 SOF／fault、取消、排空與實際寫入，並保存同一候選的原生子件及兩格 027 raw。整板驗收保留原三條固定 grant max/min，另量同腳全來源及 64 資料 D／CE、六個真實控制腳與實際 RAMB 寫入腳。[來源鏈](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_combined/LINEAGE.json) · [合併逐拍收據](../results/ps_board_012_113_rxr_combined_xsim_readback_001/QA.json) · [同批 027 收據](../results/ps_board_012_113_rxr_combined_mount_001/QA.json)

113 的原生與掛載回歸保留。原逐拍 XSim 的 `PROBE_FLIGHT_PS` 因 DUT 無該參數而被忽略，因此該收據僅涵蓋一般逐拍控制及實寫。已用相同 113 fence／producer 與只插入延遲的 session／status 測台，在 107 路由量得的 2,976／4,369 ps 及復鐘 199／2,200 ps 做 12 案。每案有實際到達同步首級的延遲見證，五次完整寫入後均拒絕發布，12 案皆無 grant、無封包。正式 113 routed 收據若有不同傳播時間，沿用同一測台代入本版數值。[受控延遲與逐案終態](../results/ps_board_012_113_rxr_combined_cancel_baseline_delays_001/QA.json)

112 placed 的 RAMB 實際寫入輸入已另存 driver 與 max/min。156 個非定值 WEA 腳中，132 個由 STA 回傳路徑，最差 +1.700／+0.173 ns。剩餘 24 個皆為同類 `WEA[2]`，保留無路徑的覆蓋差。504 個活躍寫址均有 max/min，最差 +1.799／−0.044 ns，三個 min 為負。1,200 個資料端含 120 個 parity pin，最差 +1.496／+0.027 ns，全部非負。此為 112 放置階段，保留 85,264 次逐拍實寫及 serializer 輸出證據；113 的實際寫入腳會由同一繞線版本重新量測。[112 RAMB 寫入腳、驅動與路徑](../results/ps_board_012_112_rxr_write_data_staging_placed_ram_readback_001/QA.json)

## 113 完整繞線終態

保留 108 的封包計數、111 的完整 payload 判定與 112 的私有資料取樣。107→113 在同 donor、同約束下由 28 setup／18 recovery 降至 25／18，兩版 hold、removal、pulse 皆為零。三條原 grant→控制負弧和六條 `observed_sent[0]`→cookie CE 負弧消除。64 個資料 CE 綁高，64 個資料 D 最差 +1.610／+0.191 ns。原三個控制目的腳全來源 setup 由 FFT 限制，最差 +0.014 ns。另有 bank 1 首字擷取由 `expected_symbol[0]` 限制，setup −0.002 ns。以本版實際兩段延遲測 12 個復鐘取消案例，全部零 grant、零封包。正式採用仍為 012 routed38。[113 完整 routed 比較及固定端點](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_combined/ROUTED_COMPARISON_107_TO_113.json) · [本版取消延遲回歸](../results/ps_board_012_113_rxr_combined_routed_cancel_phase_001/QA.json)

後續 113＋AGC 同版保留 RFDC 64 個輸入暫存器與 CFO 前 64 個輸出暫存器，6,936 組 CFO setup／hold 全過。這份比較的兩個 bank release 已轉正，FFT→擷取控制仍為 −0.071 ns，原 99 CE、68 個回覆 D、64 個私有資料 D 皆為正。後續 PFS 與 TX 的整板比較按各自實載子件追溯。[113＋AGC 的 routed 結果](../results/ps_board_012_113_with_registered_agc_routed_001/QA.json) · [後續整板比較](RX_BOARD_TIMING_REVIEW.md)
