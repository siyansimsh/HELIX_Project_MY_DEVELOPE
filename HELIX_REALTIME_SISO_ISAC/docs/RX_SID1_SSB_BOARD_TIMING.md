# SID1、SSB 與 RXR 的整板時序基準

目前比較基準是包含 SID1 遠端 reset、SSB words 預解碼與原生 FFT 的零 hold 整板 `73cd4d8b…`。最新三版比較記錄在文末。[現用基準](../results/ps_board_033_rx_wr_en_hold_001/REPORT.md) · [三版繞線](../results/ps_board_033_rx_we_pin_route_001/REPORT.md)

以下從 2026-11-20 首份 Vivado 2022.2 整板繞線開始記錄。該份 DCP SHA-256 為 `6c65f581f15e656fc88d3609c0bf4794a17230cd2078ee64e5178aa355da123d`。DCP、原始 timing reports 和量測收據均位於本機 `/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/`。[首份整板 DCP](../results/ps_board_033_sid1_reset_ssb_routed_001/design_1_board_routed.dcp) · [首份整板量測](../results/ps_board_033_sid1_reset_ssb_routed_001/REPORT.md)

| 已連結的子 DCP | SHA-256 |
|---|---|
| SID1 遠端 reset | `e10ccc6d84a6cefe364ba1af0822714344da222a1d8fb7ef0b91cd8ceb8fa935` |
| SSB 預解碼與 reset | `384742a9035206cf558b4939cfb093764295887653522edd3f90495faae63166` |
| RXR | `81ed0176ff30b2d134ff1d84f7846836bf8e0307d97085c2370d1ab5fb34565e` |
| FFT | `95296a342c40a7fa53e2d2297623c7198819d4672e8c2222e47d0539cbd4eab1` |

274,252 條網路全部繞通，21 個時脈、44 個 timing groups。SID1 的 156 個固定 setup 端點、SSB words 與 RFDC→AGC 的 64 個固定端點，最差裕量分別為 +0.398、+2.933、+0.400 ns。SID1 的 8 個本地 CLR recovery／removal 最差 +3.586／+0.140 ns。整板仍有 1,205 個 setup／recovery 違例，WNS −3.278 ns、TNS −221.611 ns，hold／pulse-width 違例均為 0。這份 DCP 的驗收層級為離線整板實作。[實際 117 個連結](../results/ps_board_033_sid1_reset_ssb_opt_review_001/QA.json) · [逐時脈結果、CDC 與路徑](../results/ps_board_033_sid1_reset_ssb_routed_001/QA.json)

## ADC 違例的共同路徑

固定同一個 TLAST 起點與 940 個 RXR 終點時，歷史 route_031 有 7 個負裕量，現版放置時為 0、繞線後為 940。最差為 −0.349 ns。14 個代表路徑中，SSB `input_fault` 到 FFT `source_faults[28]` 的共同路段由放置到繞線均增加 0.191 ns，邏輯延遲增加 0.208 ns，連線延遲減少 0.017 ns。[固定 940 個端點](../results/ps_board_033_tlast_routed_scope_001/REPORT.md) · [三個實體區段](../results/ps_board_033_tlast_segments_001/REPORT.md)

在 DCP 副本暫時遮蔽單一 TLAST setup 分支後，932 個終點改由 `held_keep[3]` 起算，全部以相同裕量經過上述 SSB→FFT 共用路段。暫時遮蔽所有經過這個共用路段的 setup 路徑後，2 個終點仍由獨立 OFDM counter bit 11 起算，最差 −0.138 ns。這項量測用來決定應同時查哪些起點，正式 DCP 中仍檢查這些功能路徑。[單一起點的替代路徑](../results/ps_board_033_tlast_alternatives_001/REPORT.md) · [全 ADC 起點的替代路徑](../results/ps_board_033_fft_shared_alternatives_001/REPORT.md)

## FFT 候選的驗收條件

只簡化 SSB lane skew 時，實際相關的 lane 0 輸入延遲增加 0.012 ns。FFT 的一般組合邏輯候選只縮短目標 0.027 ns，admission 卻增加 0.423 ns。使用單顆 LUT3 處理最後一級後，SSB 共用 fault 的 OOC 延遲由 0.773 降至 0.053 ns，admission 也由 0.323 降至 0.112 ns。另一方面，FFT sc[3] 與 RF reset 到 bit 28 分別增加 0.208 及 0.414 ns。單 LUT 候選的原生子 DCP SHA-256 為 `130d184324953dce785e9d84712231969dd1307a901784fe930fb15e48e9020d`。[SSB 局部比較](../results/ps_board_033_tlast_ssb_skew_ooc_001/REPORT.md) · [FFT 邏輯比較](../results/ps_board_033_fft_fault28_ooc_003/REPORT.md) · [單 LUT 功能與時序](../results/ps_board_033_fft_fault28_lut_ooc_001/REPORT.md) · [原生子 DCP](../results/ps_board_033_fft_fault28_native_001/REPORT.md)

把這顆 FFT 與原來 116 個子 DCP 重新連結後，940 個固定終點中，穿過 SSB input_fault 與 FFT bit 28 的違例由 939 降至 0，最差 +0.137 ns。開放全部同域起點與路徑後，940 點全數違例，最差 −0.931 ns。全板同階段 opt 的 setup 違例由 1,939 增至 2,140，TNS 由 −597.257 降至 −1,317.339 ns；增加的 201 個違例均在 ADC 域。單 LUT 候選停在 opt，實作基準保留前述已繞線 DCP。[同階段整板與替代路徑](../results/ps_board_033_fft_fault28_board_opt_001/REPORT.md)

逐點指定 FFT `window_source → source_faults[28]` 後，原網表經這個分支已有 926 個負裕量，但它在這 940 點上從未成為最差路徑。候選網表則有 940/940 個最差結果直接重現於此分支。OFDM counter bits 3、11 的違例走另一條路，後續須分開驗收。[window、reset、held_keep、FCG1 及兩個 counter 的精確比較](../results/ps_board_033_fft_window_scope_review_001/REPORT.md)

## 已繞線版本的數位資料驗收

選入已繞線版本的 RXR 和 SSB 已通過含 FCG1、FFT、MAC 的兩格 XSim。每格 97,440 B 的回收 payload 與參考逐 byte 一致。24 個 RXR datagram、29 個乙太網路 FCS、247,552 個連續 TX DAC words 通過，最後 TERM 早於 STOP bank 402 拍。SID1 正向完成事件及四個停鐘 fault 案例分開驗收。以上來自保存的 ADC 刺激與數位模擬；即時 RF 收發、PHY payload CRC、影像播放與實測慢時間仍須實板證據。[所選 RXR／SSB 的兩格 XSim](../results/ps_generated_joint_xsim_023/REPORT.md) · [SID1 原生模型](../results/ps_board_033_sid1_reset_native_joined_001/REPORT.md) · [停鐘與 reset](../results/ps_board_033_sid1_packetizer_fault_003/REPORT.md)

## FFT 同拍處理 SSB fault 與 OFDM window

原生 FFT 子 DCP `c6d755672f3560d0b3758c56d1996d4116d46e7d4a4597717f689620ef0f6132` 使用兩份變更的 RTL。已核對八份原生編譯來源，整板另 116 個子 DCP 皆與基準相同。局部測試含兩格 24,360 個 FFT word 與 132,469 次同拍比對，驗收 enqueue、SOF、TLAST、token、reset、最後期限替換與逾時。局部 opt 的 SSB fault、window 到 FFT fault bit 28 延遲分別為 0.773→0.150、0.366→0.125 ns，local reset 到該位則為 0.538→0.922 ns。[同拍功能與局部時序](../results/ps_board_033_fft_window_ooc_001/REPORT.md) · [原生子 DCP 與編譯記錄](../results/ps_board_033_fft_window_native_001/QA.json)

與原 FFT 的整板 opt 比較，setup 違例從 1,939 降至 396，TNS −597.257→−159.908 ns，WNS 維持 −1.893 ns。固定 940 個 RXR 端點，經 SSB input_fault 與 FFT bit 28 的負裕量為 939→0，經 OFDM window 與同一 bit 的負裕量為 926→181。不限路徑的 181 個負裕量最差 −0.195 ns。SID1 的 52 個 reset 關係、21 個時脈與 28 個 critical CDC 相同。這些數值來自放置前 STA。[三版比較與最差路徑分解](../results/ps_board_033_fft_window_board_review_001/REPORT.md)

原兩格聯合測試的 8 份 FFT 源碼有 7 份與原生 FFT 相同。差異在 `rx72_grid_tap.sv` 的 64 位元計數到頂檢查。另取該次實際回收的兩格 97,440 B 資料，在舊模擬、原生基準與候選 FFT 的完整 mount 同拍比對 146,211 次，涵蓋資料與起始／末尾到頂 fault 512。此處的回放從 FFT 邊界注入保存資料。[三版來源與逐字回放](../results/ps_board_033_fft_archived_grid_001/REPORT.md)

## 雙輸入 FFT 的實體結果

候選 DCP `8ade424aaddf2c402242fd7926f32212025709d05e3eba821bf59e4dc7efd704` 完成 274,215／274,215 條網路繞線。與上述同一 SID1／SSB 基準相比，固定 940 點經 SSB fault 的最差裕量為 −0.349→+0.142 ns，經 OFDM window 為 +0.027→+0.193 ns。固定點不限來源的違例 940→192，候選的這 192 點都從 OFDM counter bit 6 啟動。全 ADC 時脈域的 333 個違例分別來自 bit 6（290）、AXIS decoder（26）及 RFDC（17）。[固定端點三階段比較](../results/ps_board_033_fft_window_transition_001/REPORT.md) · [已繞線網表及各時脈報告](../results/ps_board_033_fft_window_routed_001/REPORT.md)

全板 setup／recovery 違例 1,205→791，WNS −3.278→−2.874 ns，TNS −221.611→−256.458 ns。ADC→DAC 時脈之間的違例 24→259，TNS −1.136→−82.592 ns，終點均在 RX controlled buffer。候選 hold／pulse-width 違例均為 0，critical CDC 維持相同的 28 筆。SID1 固定 156 點最差 +0.108 ns，本地 8 個 CLR recovery／removal +3.202／+0.242 ns。SSB words 無負裕量，最差 +2.612 ns。[原始時序](../results/ps_board_033_fft_window_routed_001/TIMING_ROUTE.rpt) · [跨域 BRAM 違例](../results/ps_board_033_fft_window_routed_001/ADC_DAC_SETUP_POST_ROUTE.tsv)

RFDC→AGC 的 64 點由全數通過改為 17 點負裕量，最差 −0.182 ns。歷史 −0.825 ns 的同一端點由原版 +0.596 降至候選 −0.099 ns。四組 AGC DSP 都改變放置位置，64 條最差路徑的實際資料連線延遲中位差為 +0.301 ns，邏輯 +0.002 ns，clock skew −0.089 ns。原 FFT 繞線版保留作為對照，雙輸入 FFT 候選供後續收斂比較。兩份 DCP 都尚有 setup 違例。[放置估值與位置](../results/ps_board_033_fft_window_rfdc_placed_001/REPORT.md) · [繞線後 RFDC 與 DSP 資料](../results/ps_board_033_fft_window_rfdc_routed_001/REPORT.md)

## 跨時脈 RX 緩衝區

在兩版的 opt、placed、routed 網表上固定 267 個 BRAM 腳，比對所有曾違例的端點。兩版 opt 的最差裕量均為 +1.298 ns。候選放置後全數通過，最差 +0.196 ns，繞線後 259 個負裕量，最差 −0.645 ns。固定候選最差的來源與終點腳，原版至候選的邏輯延遲為 0.494→0.616 ns，實際連線延遲為 2.052→3.522 ns，clock skew 為 −0.510→−0.003 ns。獨立固定的 290 個 OFDM counter bit 6 違例都經過 FFT fault bit 28。[六份網表的固定端點比較](../results/ps_board_033_fft_window_cross_001/REPORT.md)

兩版的實際生成頂層均將兩個 32-bit lane 經 ADC 域的 combiner 接至 DAC 域的 controlled buffer。上游 TREADY 固定為 1，第一級 FIFO 真正接受需同時滿足 TVALID、寫入允許與 FIFO ready。兩個 wrapper 的時脈標籤相同，頂層接線與正式 STA 都辨認出不同的來源與目的時脈。[生成接線與 FIFO 來源](../results/ps_board_033_fft_window_cross_boundary_003/REPORT.md)

候選的 259 個 ADC→DAC 違例中，256 個的實際最差路徑經過相同的 combiner valid 輸出、FIFO 輸入 LUT 與記憶體寫入閘。固定同一起迄腳時，combiner→FIFO 輸入 LUT 的單段連線由 0.096 增至 0.884 ns。原版 driver 與三個負載同在 SLICE_X75Y153。候選 driver 在 SLICE_X62Y342，三個負載都在 SLICE_X61Y374。兩個其他 valid 負載往各自終點的最差 setup 仍有 +1.136／+1.122 ns。[兩版全部直接負載與固定端點](../results/ps_board_033_rx_buffer_placement_scope_001/REPORT.md)

以原生 combiner、受控緩衝區與兩級 FIFO 在同相理想資料時脈下測試。低門檻送入 88 個 words，寫入 32 個，依 frame 狀態略過 56 個。滿載連續交付 66,048 個，FIFO 實收 65,540 個，拒收 508 個。跨所有案例，上游交付 66,216 個，真實寫入 65,652 個，最終輸出 65,620 個，重置清除 32 個待送 words。每一筆輸出的資料與 TLAST 都和實際接受的輸入逐筆比對。這組數字來自帶序號的合成測試，實體時脈與 RF 仍待量測。[原生 XSim 及原始輸出](../results/ps_board_033_rx_buffer_native_review_001/REPORT.md)

## 本輪整板版本的兩格聯合驗收

數位聯測實際編譯本輪整板 FFT 子 DCP 對應的全部 8 份 RTL。FCG1／FFT／RXR／SSB／TX／MAC 收回兩格各 97,440 bytes，與兩份先前保存的聯測逐位元組相符。RX 有 24 個 RXR1 datagram、29 個 Ethernet FCS，TX 有 247,552 個連續 DAC words。最後一個 RXR 封包於 cycle 589,452 結束，停止完成於 589,854。這次驗收使用保存的 ADC 刺激。實際 ADC 取樣時間、相位與 PHY payload CRC 仍待實測。[聯合 XSim 收據與逐格結果](../results/ps_generated_joint_xsim_025/REPORT.md)

## 單一 LUT 移位的整板結果

從同一份雙輸入 FFT routed DCP 建立兩個副本。對照組保留原位，實驗組將 combiner 輸出 LUT 從 SLICE_X62Y342 移至三個負載所在的 SLICE_X61Y374。兩組均重繞 M08、M09 兩路 valid、合併 valid 與 combiner 本地 aresetn_q。314,697 個 primitive 中，對照組移動 0 個，實驗組移動 1 個。兩組均繞通 274,215 條網路。[整板與局部路徑收據](../results/ps_board_033_rx_valid_local_review_001/REPORT.md)

| 同版比較 | 全板 setup 違例 | 全板 WNS／TNS（ns） | ADC→DAC setup 違例 | 全板 hold 違例／最差（ns） |
|---|---:|---:|---:|---:|
| 雙輸入 FFT 基準 | 791 | −2.874／−256.458 | 259 | 0／+0.009 |
| 原位置重繞 | 791 | −2.874／−259.109 | 259 | 3／−0.163 |
| 移動一顆 LUT | 775 | −2.874／−231.913 | 243 | 1／−0.084 |

在給定的 43 個時序組別中，兩次局部重繞都只有 ADC→DAC 組的數字改變。固定 256 個共用 BRAM 寫入端點後，最差啟動來源全數由 decoder 5 切換到 decoder 0，各點相對原候選僅增加 0.097 至 0.098 ns，240 個仍有負裕量。剩下一個 hold 違例是 combiner 的 aresetn_q_reg 至 buffer 的 wr_en_reg。兩版 critical CDC 都是同一組 28 筆，SID1 本地 8 個 CLR 的 recovery／removal 仍為 +3.202／+0.242 ns。[逐端點起點與裕量](../results/ps_board_033_rx_valid_source_change_001/REPORT.md)

在同一個 BRAM WEA[2] 腳上，原候選的 decoder 5／0 setup 裕量分別是 −0.645／−0.638 ns，原本只差 0.007 ns。移位後分別是 −0.457／−0.547 ns，兩路仍然超時。固定 aresetn_q_reg 到 wr_en_reg，原候選的 hold 為 +0.196 ns，原位置重繞後為 −0.163 ns，移位後為 −0.084 ns。三版的 clock skew 都是 +0.756 ns，資料連線延遲依序為 1.043、0.684、0.771 ns。移位後這對腳的 setup 仍有 +2.545 ns。[三份網表、42 筆同起迄腳量測](../results/ps_board_033_rx_valid_fixed_pins_001/REPORT.md)

移位版的兩路 decoder 在 FIFO 輸入閘後共用三段資料連線，延遲分別為 0.354、0.345、0.895 ns。送入 wr_en_reg/D 的 hold 路徑最後一段則是單負載的 wr_en_i_1_n_0，延遲 0.030 ns。後續以具有 0 個 hold 違例的雙輸入 FFT 版本作比較基準，同時驗收兩路 decoder 的 setup 與本地寫入允許的 hold。部署門檻仍待整板時序及實體驗收。[decoder 0 到 BRAM](../results/ps_board_033_rx_valid_fixed_pins_001/work/move/decoder0_via_gate_max.rpt) · [本地 reset 到寫入允許](../results/ps_board_033_rx_valid_fixed_pins_001/work/move/write_enable_direct_min.rpt)

## 本地寫入允許的 hold 與 BRAM setup

從上一個 775 setup／1 hold 違例的副本起步，只將 `wr_en_i_1` 移至相鄰 slice，固定 `wr_en_reg`、LUT 邏輯與其七個接腳。本地 reset 到寫入允許的 hold 由 −0.084 增至 +0.411 ns，setup 由 +2.545 降至 +1.650 ns。繞通 274,216／274,216 條網路，整板 setup 違例為 774，WNS／TNS 為 −2.874／−230.944 ns。全板 hold 與 pulse-width 違例都是 0，最差分別為 +0.009 與 +0.129 ns。此版 DCP 的 SHA-256 為 `73cd4d8b5537a9eb5e8cd5e79a82308b1ebbca2ef64ec2791d5a10a29596d9c8`。[固定腳、整板報告與收據](../results/ps_board_033_rx_wr_en_hold_001/REPORT.md)

本輪 43 個時序組別只有 ADC→DAC 組改變，該組仍有 242 個 setup 違例。SID1 的 156 點皆通過，最差 +0.108 ns，8 個本地 CLR 的 recovery／removal 最差 +3.202／+0.242 ns。SSB words 路徑有 0 個負裕量，最差 +2.612 ns。RFDC→AGC 仍有 17／64 點超時，最差 −0.182 ns。21 個時脈及 28 筆 critical CDC 身分相同。全板最差 recovery 從 watchdog `sticky_faults_reg[5]` 到兩個 RF release CLR。[逐時脈與固定端點](../results/ps_board_033_rx_wr_en_hold_001/QA.json) · [全板正式 STA](../results/ps_board_033_rx_wr_en_hold_001/work/candidate/TIMING_ROUTE.rpt)

在 hold 調整前固定 64 個 BRAM site 的 256 個腳，分別從 decoder 0 與 5 量測。512 條路徑中，每一對在 FIFO 輸入閘後都使用同一組網路與負載，逐段延遲也相同。兩個來源各有 240／199 個負裕量，199 點兩者皆超時。共用寫入允許 net 的扇出為 66，至不同下游 LUT 的延遲為 0.245 至 0.792 ns。最後 32 條 net 各扇出 8，至 BRAM 的延遲為 0.203 至 0.946 ns。修正 hold 後，這 256 點的最差 setup 各改善 0.004 至 0.005 ns，仍有 239 個負裕量。[256 對來源與負載](../results/ps_board_033_rx_bram_suffix_001/REPORT.md)

## 同版兩格的 Host 解碼

Host MATLAB 直接讀取原生 FFT 聯測 `_025` 產生的兩格接收資料，每格 97,440 bytes。6 個 CB 與 2 個 TB 的 CRC 餘數均為 0。完成解碼後，以每格的完整 2,688-byte TB 核對 TX 身分，重建影格 1（1,305 bytes）與 11（1,186 bytes），JPEG 均逐位元組吻合。這批 ADC 刺激來自保存資料。實板接收、取樣時間與相位仍待量測。[本次解碼與影格收據](../results/ps_generated_joint_xsim_025_decode_001/REPORT.md)

MATLAB 從上述兩個同一批次的原始檔擷取 DMRS。每格 580 個 pilot 的接收值與原始 grid 完全相同。以公開參考序列回算 CFR，兩格最大絕對誤差為 2.48 × 10⁻¹⁶ 與 1.24 × 10⁻¹⁶。每份 CFR 都可用 acquisition ID 與 raw SHA 找回對應的 JPEG。跨格相位及實際取樣時間仍待量測。[同批 CFR、影格與 raw 身分](../results/ps_generated_joint_xsim_025_cfr_001/REPORT.md)

## 零 hold 基準的三項固定目標

| 目標 | 歷史結果 | 本輪 774 個 setup 違例的整板結果 |
|---|---|---|
| SID1 遠端與本地 reset | route_024 的兩條遠端 recovery 最差 −3.402 ns | 兩個遠端首級 D 的 4.069 ns max 限制最差 +3.616 ns，這兩個跨域 min 檢查在約束中為 ignored。本地兩級間 hold 最差 +0.066 ns，8 個本地 CLR 的 recovery／removal 最差 +3.202／+0.242 ns。 |
| SSB words counter | 1,694 個違例，最差 −0.578 ns | 從現有 words 暫存器起算，0 個負裕量，最差 +2.612 ns。 |
| RFDC→AGC | 64 個違例，最差 −0.825 ns，終點為 `data_out_0_I_reg[6]/D` | 同一終點 −0.099 ns，改善 0.726 ns。其邏輯延遲 2.045→2.012 ns、連線 2.369→1.809 ns、clock skew −0.447→−0.313 ns。64 個固定端點仍有 17 個超時，最差 −0.182 ns。 |

歷史數值取自 route_024。現值來自 `73cd4d8b…` 這份完整繞線。RFDC 同一端點的資料延遲改善主要來自連線縮短 0.560 ns。[歷史固定腳](../results/ps_board_024_route_026_acceptance_001/QA.json) · [SID1 完整 52 筆關係](../results/ps_board_033_rx_wr_en_hold_001/work/candidate/SESSION_RESET_RELATIONS.tsv) · [SSB 詳細報告](../results/ps_board_033_rx_wr_en_hold_001/work/candidate/SSB_WORDS_OPT.rpt) · [64 個 RFDC 詳細路徑](../results/ps_board_033_rx_wr_en_hold_001/work/candidate/RFDC_AGC_DETAIL.rpt)

## BRAM 寫入允許分流的取捨

保留 `73cd4d8b…` 作為下一輪整板比較基準。分流候選 `2c7522b7bdbea27b160a91997aabbfc2c6fa64f2a201cef4ea215e2f1f05dbcd` 的 274,217 條網路全部繞通，兩路 decoder 共 512 條固定 setup 路徑全數改善。全板仍有 7 個時序組別的違例數增加或 TNS 變差，UDP 同域從 0 增至 235 個 setup 違例。這 235 個都從 RX reset 同步器最後一級到 SID1 aggregate。156 個固定的 PS reset 來源配對中亦有 63 個超時，終點均包含在這 235 個之中。[分支與來源配對](../results/ps_board_033_rx_we_partition_review_001/REPORT.md) · [逐時脈 WNS、TNS 與違例數](../results/ps_board_033_rx_we_partition_review_001/CLOCK_GROUPS.tsv)

| 繞線後量測 | 零 hold 基準 | BRAM 分流候選 |
|---|---:|---:|
| 全板 setup／recovery 違例 | 774 | 587 |
| 全板 WNS／TNS（ns） | −2.874／−230.944 | −3.881／−199.497 |
| ADC→DAC、ADC 同域、UDP 同域 setup 違例 | 242／333／0 | 70／83／235 |
| 每個 decoder 的 256 個 BRAM 腳，decoder 0／5 違例 | 239／197 | 36／67 |
| 全板 hold、pulse-width 違例 | 0／0 | 0／0 |
| SID1 固定 156 點違例／最差（ns） | 0／+0.108 | 63／−0.359 |
| SSB words 違例／最差（ns） | 0／+2.612 | 0／+2.612 |
| RFDC→AGC 固定 64 點違例／最差（ns） | 17／−0.182 | 17／−0.186 |

這次新增一個相同真值表的 LUT4，原有 314,697 個 primitive 的種類與位置全部核對相同。原本 66 個負載分成 30 個異地 BRAM 分支與 36 個留在原驅動的負載。實際 ECO 繞線觸發壅塞提示，共有 18／43 個時序組別的報告改變。兩版仍是相同的 28 筆 critical CDC，SID1 的 8 個本地 CLR recovery／removal 同為 +3.202／+0.242 ns。[實際網表與逐負載等價](../results/ps_board_033_rx_we_fanout_readback_001/REPORT.md)

Vivado 2022.2 的自動強制複製選項在 post-route 回報 `4-265`。第一次明確分流 32／34 時，一個 BRAM 分支無法從新 LUT 繞回原驅動所在的 slice。30／36 版本保留該處兩個負載並完成增量繞線。報告腳本漏定義 `record`，在 DCP 與正式 STA 寫出後中斷。唯讀回查該份 DCP 補齊接點與 primitive 清單，66 個負載、512 條 setup 與 14 條固定腳均逐欄重現。[自動複製錯誤](../results/ps_board_033_rx_we_fanout_001/physical/stderr) · [32／34 繞線輸出](../results/ps_board_033_rx_we_fanout_002/physical/stdout) · [原執行收據](../results/ps_board_033_rx_we_fanout_003/RECEIPT.json) · [唯讀回查收據](../results/ps_board_033_rx_we_fanout_readback_001/RECEIPT.json)

對兩版固定同一組起迄腳後，RX reset 到 `consumed_reg[4]/CE` 的 setup 從 +0.133 降至 −0.428 ns。連線由 4.981 增至 5.569 ns，邏輯由 1.033 降至 1.007 ns，clock skew 維持 −0.145 ns。兩個 reset 合併前的單負載 `Op2[0]` 一段增加 0.775 ns。全板最差的 watchdog bit 6 到 RF release CLR[0] 從 −2.559 降至 −3.881 ns，連線增加 1.318 ns，邏輯只增加 0.004 ns，clock skew 維持 +3.607 ns。其中 `watchdog_faults[6]` 這一段從 0.092 增至 0.861 ns。這兩條路徑的退步都可由固定腳的連線差異解釋。[兩版固定腳與影響分母](../results/ps_board_033_rx_udp_fixed_001/REPORT.md) · [逐段連線與位置](../results/ps_board_033_rx_udp_fixed_001/QA.json)

## 同一份分流放置結果，只繞 34 個輸入腳

第二個繞線對照沿用 30／36 的已放置 DCP，指定新 LUT 的 4 個輸入與下游 30 個 BRAM 分支。274,217 條網路全部繞通，DCP SHA-256 為 `dc074959007877bd69c5ec0904be36bd73a9f62fcb15903fa53b3583e71588d5`。與零 hold 基準逐欄比較，391／391 筆 UDP／SID1 及 12／12 筆指定 reset／watchdog max、min 記錄一致。43 個時序組別中只有 ADC→DAC 改變。整板為 787 個 setup／recovery 違例，WNS −2.874、TNS −300.696 ns，hold 與 pulse 違例均為 0。[限定 34 腳的整板收據與報告](../results/ps_board_033_rx_we_pin_route_001/REPORT.md)

兩種分流繞線使用同一新增 LUT、同一組 66 個負載與相同放置。整板 ECO 使兩個 decoder 的 512 條固定 BRAM 路徑全數改善，限定 34 腳則讓 512 條全數退步。針對 decoder 0 至 BRAM 21 的 WEA[2]，基準、整板 ECO、34 腳版的連線延遲分別為 3.431、3.161、3.584 ns。整板 ECO 的最差路徑經過 combiner 的 `s_axis_tvalid[1]`，另外兩版的最差路徑經過 `s_axis_tvalid[0]`。後續可對兩個輸入分別指定 through pin 至同一 BRAM 端點，比較各支路實際改善的位置。[逐腳比較](../results/ps_board_033_rx_we_route_contrast_002/REPORT.md) · [逐段連線與接點](../results/ps_board_033_rx_we_route_contrast_002/DATA_NETS.tsv)

逐腳比較工具第一次啟動時，封存指令使用相對腳本路徑，切換至結果工作目錄後無法載入。以絕對路徑重新執行一次 Python 比對即完成，沿用三版已封存的 STA。[首次執行收據](../results/ps_board_033_rx_we_route_contrast_001/RECEIPT.json) · [完成收據](../results/ps_board_033_rx_we_route_contrast_002/RECEIPT.json)
