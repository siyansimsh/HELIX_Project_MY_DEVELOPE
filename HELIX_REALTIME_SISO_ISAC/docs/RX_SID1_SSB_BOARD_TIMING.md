# SID1、SSB 與 RXR 的整板時序基準

整板比較基準 `73cd4d8b…` 包含 SID1 遠端 reset、SSB words 預解碼與原生 FFT，hold 違例為 0。下文依序記錄 BRAM 寫入使能分流、RX 與 PS reset，以及各版固定端點的整板時序。[整板基準](../results/ps_board_033_rx_wr_en_hold_001/REPORT.md) · [BRAM 分流的三版比較](../results/ps_board_033_rx_we_route_contrast_002/REPORT.md)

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

## 分別固定 combiner 的兩個輸入

三份衍生 DCP 的 24／24 條查詢均量到時序。每份各查 decoder 0、5 到 BRAM 21 的 WEA[2]，分別指定經過 combiner 的 I0、I1，並同時查 setup 與 hold。整板 ECO 在四條固定 setup 上比零 hold 基準改善 0.174 至 0.467 ns。到 I0 為止的連線分別縮短 0.370、0.365 ns，I1 分別縮短 0.058、0.165 ns。經過 combiner 後的四段連線總和只從 1.780 變為 1.775 ns。限定 34 腳版的四個前段均與基準相同，後段則都增至 1.933 ns，四條 setup 裕量各減少 0.216 ns。[24 條固定路徑](../results/ps_board_033_rx_combiner_branch_001/REPORT.md) · [逐段連線與物理腳](../results/ps_board_033_rx_combiner_branch_001/ARCS.tsv)

造成新增 UDP setup 違例的 RX reset 單負載線，兩端都位於 `SLICE_X44Y341`。驅動端皆為 CFF2/Q，合併 LUT 的邏輯 I1 在基準映至 G6LUT/A2，在整板 ECO 映至 G6LUT/A3。Vivado 在兩版分別列出 41／31 個 PIP，這條線的延遲分別為 2.131／2.906 ns。下一個單線對照沿用 ECO 的 LUT 腳位，以免把腳位交換與連線改變混在同一量測。若要把一版的固定路由套到另一版，需先核對其負載的 LUT 腳位。[實體腳與路由差異](../results/ps_board_033_rx_combiner_branch_001/ROUTE_DIFF.tsv) · [固定腳的延遲](../results/ps_board_033_rx_udp_fixed_001/QA.json) · [AMD UG903，Vivado 2022.2 Fixed Routing](https://docs.amd.com/r/2022.2-English/ug903-vivado-using-constraints/Fixed-Routing)

## RX reset 單線的 UDP setup 與 DAC hold

在 BRAM 整板 ECO 副本只重繞上述單負載線，保留 LUT2 的邏輯輸入、`INIT=4'h8` 及實體腳 I0/A4、I1/A3。Vivado 最短延遲繞線把這一段的 setup 連線延遲從 2.906 降到 0.498 ns。235 個固定 RX reset setup 端點從全數超時變成全數通過，最差為 +1.980 ns。全板 setup／recovery 587→523，UDP 同域 235→171。餘下 171 個全部從 PS reset 起算，其中 63 個落在原來針對該來源查詢的 156 個固定端點。兩個 decoder 的 512 筆 BRAM 路徑均與原 ECO 逐欄相同。[單線與整板量測](../results/ps_board_033_rx_merge_route_001/REPORT.md) · [171 個實際起迄腳](../results/ps_board_033_rx_merge_route_001/work/candidate/UDP_SETUP_POST_ROUTE.tsv)

同一條線也通往 DAC 時脈域的 `vt_single_sync_rx_rst/dff_reg[0]/D`。最短繞線使這個端點的 hold 降至 −1.124 ns，為全板唯一負 hold。該線在此 min 路徑佔 0.329 ns，在 UDP 最差 setup 路徑佔 0.498 ns。依這兩份 STA 的其餘延遲與偏斜，min 路徑的該段至少需 1.453 ns，max 路徑該段至多可用 2.478 ns。這是兩種檢查各自的預算，實際滿足情形須由重繞後的 STA 查核。[DAC hold 與整板正式 STA](../results/ps_board_033_rx_merge_route_001/work/candidate/TIMING_ROUTE.rpt) · [固定 RX reset 至 UDP](../results/ps_board_033_rx_merge_route_001/work/candidate/rx_reset_max.rpt)

對原 ECO 的另一份副本設定單腳繞線目標 1,503 至 2,428 ps，實得 DAC hold 的連線延遲 1.543 ns、UDP setup 的連線延遲 2.330 ns。保留原時序約束時，固定 DAC 首級 hold 為 +0.090 ns，全部 275 個固定 RX reset 端點皆通過 setup，最差 +0.148 ns。整板 523 個 setup／recovery 違例、WNS −3.881 ns、TNS −185.557 ns，hold／pulse 違例為 0／0。原 ECO 的 512 筆固定 BRAM 路徑逐欄相同，28 筆 critical CDC 身分相同。兩個 reset 來源對同一批 275 個端點的 550 條 setup 皆有正式 STA，剩餘 171 個 UDP 違例全部由 PS reset 起算。[單腳延遲目標及結果](../results/ps_board_033_rx_merge_bounds_001/REPORT.md) · [550 筆完整配對](../results/ps_board_033_rx_merge_bounds_001/work/candidate/RESET_MATRIX.tsv)

## PS reset 在合併 LUT 上的單一負載

對同一批 275 個端點強制路徑通過 I0/A4，重現 171／171 個違例及各自的原始裕量。第一次執行時，腳本對已放置的 LUT 重設相同的 `LOCK_PINS`，Vivado 回報 `12-3346`，在重繞前中止。第二次從相同的 RX 平衡版 DCP 讀回原有的 `I0:A4 I1:A3`，只對 PS 的 877 個負載中的 I0 執行單腳繞線。[首次實際錯誤](../results/ps_board_033_ps_merge_branch_001/work/candidate/APPLICATION.txt) · [繼承的物理腳位](../results/ps_board_033_ps_merge_branch_002/work/candidate/INHERITED_LOCK_PINS.txt)

新 DCP 的 SHA-256 為 `8d8c3ced7b6262fdf448e86b9542d01b20054098973dfb3b42221055b83b7625`，274,217 條網路全部繞通。單腳 router 估計 1,271／2,448 ps，並回報兩個繞線目標警告。正式 STA 量得該段在 DAC hold 與 UDP setup 的延遲分別為 1.584／2.394 ns。RX、PS 兩個來源各到 275 個 UDP 端點，最差 setup 分別 +0.148／+0.098 ns，DAC 同步器首級的 hold 分別 +0.090／+0.108 ns。UDP 同域原有 171 個 setup 違例已清除，所有 130,294 個同域端點的最差 setup 為 +0.098 ns。PS 網路原 253 條末端路由序列有 252 條逐節點相同，877 個負載與來源的 878 筆實體腳映射全數相符。[550 筆固定配對與正式 STA](../results/ps_board_033_ps_merge_branch_002/REPORT.md) · [實體路由檢查](../results/ps_board_033_ps_merge_branch_002/QA.json)

整板 setup／recovery 違例降至 352，WNS −3.881 ns、TNS −161.464 ns。Hold 與 pulse-width 違例均為 0，最差分別 +0.009 與 +0.129 ns。相對 523 個違例的 RX 平衡版，43 個組別中只有 UDP 同域及 UDP→DAC 兩組改變，兩組的 setup 皆改善。ADC 同域與 ADC→DAC 分別仍有 83、70 個違例。512 筆 BRAM 固定 setup、14 筆指定腳及 28 筆 critical CDC 身分均相符。SID1 的 8 個本地 CLR 在 recovery／removal 仍有 +3.202／+0.242 ns，兩個遠端第一級 D 的 max 裕量最差 +3.616 ns，本地兩級間 hold 最差 +0.066 ns。[完整時序與 CDC](../results/ps_board_033_ps_merge_branch_002/QA.json) · [52 筆 SID1 reset 關係](../results/ps_board_033_ps_merge_branch_002/work/candidate/SESSION_RESET_RELATIONS.tsv)

SSB words 原有的 1,694 個違例降為 0，最差 +2.612 ns。歷史 RFDC→AGC 的同一個 `data_out_0_I_reg[6]/D` 由 −0.825 改善至 −0.136 ns。比較兩次整板 STA，連線縮短 0.521 ns、邏輯縮短 0.035 ns、clock skew 改善 0.134 ns。64 個固定端點中仍有 17 個負裕量，最差 −0.186 ns。774／0 基準至 352／0 候選共有 6 個組別的 setup 違例數增加或 TNS 變差。逐版表列出全部 43 組，包含 17 個具名路徑群組的 launch 與 capture clock，316 筆檢查均已與原始 QA 逐欄核對。[逐版時序組別](../results/ps_board_033_routed_targets_001/CLOCK_GROUPS.tsv) · [RFDC 延遲分解](../results/ps_board_033_routed_targets_001/REPORT.md)

## Watchdog 到 RF release 的最差 recovery

同一份 352／0 整板候選的最差路徑，從 watchdog bit 6 到兩個 RF release CLR，recovery −3.881 ns、removal +0.963 ns。固定目前的時脈條件及端點，recovery 允許的資料延遲至多 3.292 ns，removal 需要的資料延遲至少 3.900 ns。Bit 5 的對應上限、下限為 3.342、3.946 ns。這四對 max／min 各走過相同的資料網路及腳位，兩種檢查的界線相距 0.604 至 0.608 ns。[四個端點配對與資料延遲](../results/ps_board_033_watchdog_windows_001/WINDOWS.tsv)

從已繞線網表讀回 bits 5、6 的 FDRE 與前級 LUT，兩者皆為 INIT=0、R 接 GND，Q=1 時全部可達的 LUT 輸入組合均使 D=1。一次正常組態期間，已置位的位元會保持為 1。這兩個 Q 到兩個 RF CLR 的 32 種邊緣與 max／min 組合中，8 種有正式 STA，均是下降到下降。另有 RF 本地來源實際控制這兩個 CLR，4 筆 recovery／removal 的最差裕量為 +0.231／+0.850 ns。[映射真值表與 32 組檢查](../results/ps_board_033_watchdog_windows_001/REPORT.md) · [本地 RF 解除路徑](../results/ps_board_033_watchdog_windows_001/work/LOCAL.tsv)

在同一候選的 Vivado 記憶體副本，僅暫時排除 bit 6 降到兩個指定 RF CLR 的 recovery，WNS −3.881→−3.600 ns，TNS −161.464→−160.902 ns。再加入 bit 5 的兩條已證下降沿後，兩項數值相同。兩階段的整板違例數均為 352，兩個 CLR 仍由 bit 1 提供 −3.600 ns recovery，bit 4 的同端點 recovery 為 −3.403 ns。32 組邊緣中的四條 removal、本地 RF reset 的 4 筆與 SID1 的 52 筆逐欄相同，完整 CDC 身分新增 0、移除 0。此試驗只改變一個時序組別的分析結果，正式 DCP 仍使用原約束與 −3.881 ns WNS。[兩階段結果與整板 STA](../results/ps_board_033_watchdog_recovery_scope_001/REPORT.md) · [7 個映射位元對兩個 CLR 的 max／min](../results/ps_board_033_watchdog_recovery_scope_001/both/WATCHDOG_TO_CLR.tsv)

就總負裕量而言，352／0 版最大的一組是 `clk_pl_0` 到 `txoutclk_out[0]`，64／333 個端點違例，WNS −1.413 ns、TNS −75.768 ns。報告所列的最差路徑從 UDP AXI `slv_reg0[0]` 到 UDP 同步器第一級 D。完整 CDC 報告中，`slv_reg0`、`slv_reg1` 的 bits 0–31 逐位通到對應的第一級 D，共 64 筆 CDC-3 Info。IP 參考 RTL 將兩個暫存器接到 local IP 與 gateway IP。仍須逐腳核對 64 個 CDC 接點與 64 個時序違例的身分、第二級裕量，以及設定字在封包中的取用時機。[43 組時序](../results/ps_board_033_routed_targets_001/CLOCK_GROUPS.tsv) · [整板最差路徑](../results/ps_board_033_ps_merge_branch_002/work/candidate/TIMING_ROUTE.rpt) · [CDC 明細](../results/ps_board_033_ps_merge_branch_002/work/candidate/CDC_ROUTE.rpt) · [暫存器映射](../../fpga/IP_REPO/udp_stack_1_0/hdl/udp_stack_64b_v1_0_S00_AXI.v) · [兩組同步器](../../fpga/IP_REPO/udp_stack_1_0/hdl/udp_stack_64b_top.v)

## UDP 位址同步與封包取樣

在同一份 352／0 整板，將跨域所有負 setup 與兩個設定字各 32 個指定位元獨立查詢。64／64 筆的起迄腳、時脈、裕量、時序需求、邏輯級數與資料延遲逐欄相符。每一對暫存器均有 `ASYNC_REG` 且設於同一個 SLICE，第一級 Q 只驅動該位元第二級 D。第一次讀取下游清單時超出 Python CSV 欄位長度上限，後續使用該次完成的 Vivado 輸出核對全部 256 筆 setup 與 hold。[64 個位元與兩級時序](../results/ps_board_033_udp_address_cdc_002/BITS.tsv) · [原始收據與報告讀取修正](../results/ps_board_033_udp_address_cdc_002/REPORT.md)

| 設定字 | 第一級最差 setup／hold（ns） | 第二級最差 setup／hold（ns） |
|---|---:|---:|
| Local IP | −1.413／+0.021 | +5.290／+0.068 |
| Gateway | −1.400／+0.012 | +5.306／+0.066 |

整板實際連結的 UDP 子 DCP SHA-256 為 `913617488a0634078b9a6f35d9500052fbd8b345ae2470106109915878f756a4`。該子 IP 的合成記錄及模擬的 12 份相關 RTL 均有檔案身分。NET1 已綁定 local IP 時，在保留 AXI clock 的條件下暫停模擬的 UDP clock，以 byte strobe 改寫 gateway。AXI 成功讀回新值時 UDP 端仍保有舊值，恢復 UDP clock 後第二個邊緣才見新值。封包標頭在第 635 拍取用原 local IP 與 peer，ARP 在第 649 拍接受同一目的 IP 的查詢。[生成 RTL 與封包檢查](../results/ps_board_033_udp_address_packets_002/QA.json) · [逐拍記錄](../results/ps_board_033_udp_address_packets_002/work/ADDRESS_EVENTS.tsv)

實際模擬輸出的 ARP request 將下一跳從 192.0.2.1 改為 203.0.113.129，IPv4 封包的目的位址仍是原 peer。6 個 XGMII frame 中 5 個完整位元組串與基準相同，改變的 1 個僅有 ARP target 與 FCS 不同。6／6 FCS 及 3／3 組 IPv4、UDP checksum 均通過，兩個各自的傳送完成事件都在對應 frame 結束之後。改 gateway 時 NET1 維持 ready，原有的 local IP 變更測項則觸發 `IP_CHANGED`，恢復位址後 fault 仍保留。首次 XSim 在執行測項前發生 Tcl 啟動例外，主機使用同一已編譯快照完成驗收。[封包與收據](../results/ps_board_033_udp_address_packets_002/REPORT.md) · [首次例外](../results/ps_board_033_udp_address_packets_001/simulate/stdout)

現有 bare-metal 原始碼在 `UDP10G_init` 寫入 local IP 與 gateway 後才初始化 DMA，返回後才建立 UDP 任務。`configUDPServer` 只設定 IFG 與封包長度。本次模擬把 gateway 更新安排在封包之前。實際執行映像的寫入者身分，以及跨域位元正改變時封包能看到哪個完整設定字，仍需分別驗證。[UDP 初始化與設定](../../arm_baremetal_app/udp_driver.c) · [任務啟動順序](../../arm_baremetal_app/main.c)

使用 Vivado 的 bus skew 報告，在已繞線副本的記憶體內對兩個字各指定 32 個 AXI 暫存器時脈腳及 32 個對應的 UDP 首級 D。Local IP 的最大字內偏斜為 1.105 ns（bits 0、16），gateway 為 1.113 ns（bits 4、21），兩者均在 slow corner。量測以 UDP 週期 6.400 ns 作比較，餘量分別為 5.295、5.287 ns。256 筆固定 setup／hold 與整組 64 筆負 setup 在量測前後逐欄相同。在任意取樣相位下，封包能否取得整個設定字，仍須核對設定更新與封包取樣是否可能重疊。[全部 64 筆偏斜](../results/ps_board_033_udp_word_skew_002/SKEW_BITS.tsv) · [原始報告與收據](../results/ps_board_033_udp_word_skew_002/REPORT.md) · [AMD 對偏斜與參照腳的定義](https://docs.amd.com/r/2022.2-English/ug906-vivado-design-analysis/Bus-Skew-Report-Per-Constraint-Section)

本次封包的 gateway 從 `0xc0000201` 寫為 `0xcb007181`，兩值相異的位元遮罩為 `0x0b007380`。偏斜最大的 bits 4、21 在這次寫入中都維持 0。ARP 接受查詢比 UDP 端看見新 gateway 晚 34 拍。因此這次驗收涵蓋 gateway 已穩定時的封包。要驗收寫入與 ARP 查詢重疊，測試向量需同時翻轉 bits 4、21，並在同一筆 ARP 握手與輸出封包比對位址。[實際寫入與取樣週期](../results/ps_board_033_udp_address_packets_002/work/ADDRESS_EVENTS.tsv) · [每個端點的參照位元](../results/ps_board_033_udp_word_skew_002/SKEW_BITS.tsv)

## RFDC→AGC 單一 DSP 輸入的整板結果

在 352 個 setup／recovery 違例的候選中，RFDC→AGC 的 17 個負端點有 16 個屬於 `data_out_0_I`。指定 RFADC 的 `DATA_ADC0[8]` 經 `DSP48E2_X18Y76` 的 A[8]，16／16 條最差路徑重現原裕量，該段資料連線為 1.542 ns。首次試驗在繞線前因 Tcl 腳位集合比對中止。隨後核對單一驅動腳名稱、同一條 net、BEL 腳與 STA 中的 DSP 位置，僅重繞該 DSP 輸入。新 DCP 為 `e147e55b41428403de8454d52a2013064eda7c111dc928751601b20dc6fa844e`，274,217 條可繞線網路全數繞通。[首次中止](../results/ps_board_033_rfdc_agc_branch_001/RECEIPT.json) · [實體腳與 STA 核對](../results/ps_board_033_rfdc_agc_branch_002/work/candidate/IDENTITY.txt) · [本次整板收據](../results/ps_board_033_rfdc_agc_branch_002/REPORT.md)

| 指標 | 352 版 | 單腳繞線版 |
|---|---:|---:|
| 整板 setup／recovery 違例 | 352 | 347 |
| 整板 WNS／TNS（ns） | −3.881／−161.464 | −3.881／−159.891 |
| 整板 hold／pulse-width 違例 | 0／0 | 0／0 |
| RFDC→AGC 負端點／64 | 17 | 12 |
| RFDC→AGC 最差 setup（ns） | −0.186 | −0.078 |
| 歷史 −0.825 ns 的同一端點 I[6]（ns） | −0.136 | −0.029 |

43 個時序組別僅 ADC 同域的數值變動，該組 setup 違例 83→78，WNS −0.186→−0.083 ns。對歷史追蹤端點 I[6]，最差資料路徑的連線延遲 1.848→1.741 ns，邏輯 2.010 ns、clock skew −0.313 ns。新舊最差路徑進入 DSP 的腳位分別為 A[6]、A[8]。全板 WNS 仍來自 watchdog bit 6 到 RF release CLR 的 recovery。SID1 的 52 筆 reset 關係、兩種 reset 到 UDP 的 550 筆，以及 512 筆固定 BRAM 時序逐欄相同。SSB words 為 0 個違例、最差 +2.612 ns。兩版各 2,376 筆 CDC 明細含 28 筆 critical，來源、目的、時脈與嚴重度全數相符。[全板 STA](../results/ps_board_033_rfdc_agc_branch_002/work/candidate/TIMING_ROUTE.rpt) · [時序組別與固定檢查](../results/ps_board_033_rfdc_agc_branch_002/QA.json) · [完整 CDC 與四份 XDC 核對](../results/ps_board_033_rfdc_agc_comparison_002/QA.json)

新候選中 I0 的 16 個端點最差路徑都經 A[6]。其中 11 個端點在 A[6] 和 A[8] 都有負裕量，另 5 個在兩者皆通過。最差的 I0 bit 14 在這兩條路徑為 −0.078 與 −0.076 ns，A[6] 路徑上的 DSP P[22] 至輸出 LUT I0 單負載連線為 0.293 ns。餘下第 12 個負端點為 Q0 bit 9，經另一個 DSP 的 A[5]，裕量 −0.040 ns。[16 個端點的成對裕量](../results/ps_board_033_rfdc_agc_comparison_002/PAIRS.tsv) · [64 個完整時序路徑](../results/ps_board_033_rfdc_agc_branch_002/work/candidate/RFDC_AGC_DETAIL.rpt)

對 I0 bit 14 固定 DSP 的 A[6]／A[8]、P[22] 及輸出 LUT I0 後，兩條 setup 分別為 −0.078／−0.076 ns，輸出段連線均為 0.293 ns。經同一 LUT 輸入的最差 hold 為 +0.460 ns。以 Vivado 支援的 1 至 215 ps 重新指定該單腳，路由器回報 308 ps，最後使用相同 PIP，43 個時序組及 2,376 筆 CDC 明細相同。保留 347／0 的版本。[固定腳位與整板繞線收據](../results/ps_board_033_agc_output_002/REPORT.md)

## UDP 位址整字更新

一筆 AXI 寫入使用 strobe 0x5 同時翻轉 gateway 的 bits 4 與 21。對應已連結 UDP 子 IP 的原生 MAC 與 ARP RTL，在兩種 1.113 ns 單位元延遲模型中，各送出一個 FCS 正確、位址混合的 ARP request。原生零偏斜對照在指定相位送出完整的舊值或新值。[逐邊緣和線上封包](../results/ps_board_033_udp_arp_overlap_001/REPORT.md)

候選在 split-MAC 模式下，對 local IP 與 gateway 各自使用 32 位元的請求／確認握手。接收時脈停止時，來源有一個已提交字與一個等待字；第三次寫入會等待空位。AXI 保留逐 byte 寫入及讀回。warm reset 後，已送出的字先完成，尚在等待的值由零取代。XSim 核對了 10 筆 gateway、2 筆 local IP 的發布順序。[AXI 與停鐘 reset 測試](../results/ps_board_033_udp_word_axi_001/REPORT.md)

重做同一個在途封包的六種測試，含兩種相位及兩個指定 bit 的偏斜。目的端在復鐘後第四個上升緣一次發布整個字。ARP 在該邊緣接受舊值，在下一個邊緣接受新值。36 個 frame 與各自對照逐 byte 相同，12 個 owner 完成均晚於所屬 frame 的 TERM。[封包、FCS 與握手時序](../results/ps_board_033_udp_coherent_packets_001/REPORT.md)

以原 XCI 重新產生並綜合 UDP 子 IP。第一次建置的私有 IP repo 缺少 eth_10g 定義，加入原專案的 eth_10g:1.0 套件後綜合完成。新舊子 DCP 的 901 個外部接腳相符，增加 21 個 LUT 與 89 個 FF。GT channel／common 與 BRAM 數相同。OOC 沒有整板時脈，跨域資料與控制路徑須於整板核對。[子 IP 綜合結果](../results/ps_board_033_udp_coherent_ooc_002/REPORT.md)

原有模式 0 與 1 各完成 64 筆 AXI 寫入與 68 筆讀回，覆蓋四個暫存器和全部 16 種 WSTRB。逐拍比對含停鐘與 warm reset。第一次驗收因預設的 AXI 模擬長度而中止，後續直接核對該次已封存的刺激、交易和輸出。[舊模式相容性](../results/ps_board_033_udp_legacy_modes_review_001/REPORT.md)

第一次整板連結使用較早的 SID1 快照。其 FFT 子 DCP 和頂層均與 347／0 繞線版不同，且首次報表缺少部分 pre-place 約束。後續用 347／0 的邏輯來源和相同約束重做，從 Vivado 連結日誌核實 117 個子 DCP，除 UDP 外的 116 個 SHA 全部相同，黑盒數為 0。[較早快照與約束核對](../results/ps_board_033_udp_coherent_opt_scope_001/REPORT.md) · [當前 117 個子 DCP](../results/ps_board_033_udp_coherent_opt_002/LOADED_CHILDREN.json)

| 佈局前同版比較 | 原 UDP | 整字握手 UDP |
|---|---:|---:|
| 全板 setup／recovery 違例 | 396 | 332 |
| WNS／TNS（ns） | −1.893／−159.908 | −1.893／−136.435 |
| 全板 hold 違例 | 331,935 | 331,953 |
| `clk_pl_0` → UDP 的 setup 違例 | 64 | 0 |
| critical CDC | 28 | 28 |

兩個字各有 19.200 ns 的資料最大延遲與 bus-skew 約束，64 筆資料最大延遲最差裕量 +18.963 ns。SID1 的 52 筆檢查與 RFDC→AGC 的 64 筆逐欄相同，SSB words 零違例、最差 +3.095 ns。43 個時脈組中有 3 個改變。4 筆 critical CDC 的報告來源變動，對應目的腳相同。347／0 仍是已量測的繞線基準。[整板佈局前結果](../results/ps_board_033_udp_coherent_opt_002/REPORT.md) · [43 個時脈組](../results/ps_board_033_udp_coherent_opt_002/GROUPS.json)

## UDP 整字握手的完整繞線

將原有 BRAM 寫入 LUT4 的真值表與 30／36 負載分流重建在候選網表，66 個負載在兩個實際繞線檔均由預期驅動供應。以 347／0 的實體 DCP 作參考，Vivado 比對到 99.91% 元件、99.96% 網路。預設增量門檻會因參考檔記錄的 −3.910 ns 跳過沿用，實作改用明確的增量參考。路由器在高沿用模式採用 Default，記錄的最佳化目標為 −3.910 ns。正式 STA 使用原來的時脈和跨域約束。[實際匹配報告](../results/ps_board_033_udp_coherent_reuse_002/work/REUSE.rpt) · [路由記錄](../results/ps_board_033_udp_coherent_impl_001/routed/stdout)

| 完整繞線 | 原 UDP | 整字握手 UDP |
|---|---:|---:|
| setup／recovery 違例 | 347 | 191 |
| WNS／TNS（ns） | −3.881／−159.891 | −3.241／−92.050 |
| hold／pulse 違例 | 0／0 | 0／0 |
| 設定域至 UDP，333 個 setup 端點 | 64 個違例 | 0 個違例 |
| SID1 本地 recovery／removal（ns） | +3.202／+0.242 | +3.202／+0.242 |
| SSB words 負端點／最差 ns | 0／+2.612 | 0／+2.612 |
| RFDC→AGC 負端點／64／最差 ns | 12／64／−0.078 | 17／64／−0.151 |
| DAC 同域違例／WNS／TNS（ns） | 110／−0.428／−29.419 | 110／−0.568／−45.269 |
| critical CDC | 28 | 28 |

候選 `2747e5db…` 的 274,320 條可繞網路全數繞通，黑盒 0。64 筆字資料的最大延遲最差裕量 +18.494 ns，IP 與 gateway 的實際 bus skew 分別為 0.791 與 0.630 ns，各有 32 個端點、預算均為 19.200 ns。SID1 的 52 筆逐欄相同。全板最差 recovery 現在來自 watchdog bit 4 到 RF release 的兩個 CLR。43 個時脈組中 16 個報告有變動，4 筆 critical CDC 換了報告來源，目的腳相同。[完整繞線與固定腳](../results/ps_board_033_udp_coherent_impl_001/REPORT.md) · [全部時脈組](../results/ps_board_033_udp_coherent_impl_001/ROUTED_GROUPS.json)

RFDC 歷史追蹤點 I[6] 的 slack 從 −0.825 ns 改善到 347／0 版的 −0.029 ns，在新繞線為 −0.118 ns。後兩版的邏輯延遲均為 2.010 ns、clock skew 均為 −0.313 ns，連線延遲從 1.741 增至 1.830 ns。兩份 DCP 都保留供後續比較。[347／0 原始路徑](../results/ps_board_033_rfdc_agc_branch_002/work/candidate/RFDC_AGC_DETAIL.rpt) · [191／0 原始路徑](../results/ps_board_033_udp_coherent_impl_001/work/routed/RFDC_AGC_DETAIL.rpt)

### 2026-11-20 UDP 同批驗收與 RF reset 分類

在 191／0／0 版核對了全部 191 個端點、兩個 RF CLR 的 30 個來源、兩個 decoder 的 256 個共同 BRAM 腳及 347／191 的實際 XDC／實體沿用。027 收回兩格各 97,440 B，Host 解碼得到 6／6 CB、2／2 TB CRC 與兩張完整匹配的 JPEG。AGC 同時調整兩個競爭輸入與共同輸出，全板改為 184／0／0，WNS −3.241、TNS −90.588 ns。DAC CE 的 post-place 分流與 RF 共用 sticky 記錄分別保留為有局部改善及有 removal 違例的比較版。[本輪審查、實際 RTL、有效 XDC 與完整時脈路徑](RX_BOARD_TIMING_REVIEW.md)

### 2026-11-20 兩個 RF CLR 與 AGC 的同版整板結果

目前採用 `4e4f2b81…`，182／0／0，WNS −2.650、TNS −80.970 ns。相對 191 版，117 個原生子 DCP 中只有 PFS 更換，繞通 274,317 條網路。兩級 RF CLR 的 launch recovery／removal 是 +3.435／+0.074 ns，cold guard 是 +3.310／+0.124 ns。實際 TX owner 與雙 bank 的 12 種停鐘情境在原版與候選各自驗得 epoch 1→2、abort 保留原格身分、零殘留輸出。AGC 兩輸入與共用輸出在這個 RF 結構上重現已量測的路由，只有 ADC 同域減少 7 個違例。[目前審查與精確來源](RX_BOARD_TIMING_REVIEW.md) · [完整負端點](../results/ps_board_033_rf_agc_joint_001/ENDPOINTS.tsv) · [可攜審查包](../results/ps_board_033_routed_review_pack_001/HELIX_BOARD_TIMING_REVIEW.zip)

### 2026-11-20 原生 TX 格首整板

採用 `afbc4011…` 版。原生 117 個子 DCP 中只換 TX owner，整板負端點 182→83，含 70 setup、13 recovery；hold／pulse 違例均為 0。WNS −2.650 ns，TNS −80.970→−35.709 ns。固定的 108 個 TX 腳已有 68 個轉正，其餘 40 個均由 epoch[38] 限制。兩個 RF CLR 的 10 筆本地時序、UDP 的 152 筆與 SID1 的 52 筆逐欄保持，SSB words 負端點 0，最差 +2.612 ns。ADC→DAC 仍有同源同步路徑 12 個。RFDC→AGC 負端點 10→6，最差移至 I[9]、−0.147 ns。[整板實作與選版](RX_BOARD_TIMING_REVIEW.md) · [83 個負端點](../results/ps_board_033_grid_route_review_001/ENDPOINTS.tsv) · [同批 027 的格首與完成事件](../results/ps_board_033_grid_owner_trace_001/QA.json)

### 2026-11-20 ADC→DAC 及 AGC 同版收斂

目前選用 `84a5a4fc…`，完整繞通 274,314／274,314 條，55 setup、13 recovery，hold 與 pulse 零違例。固定的 117 個子 DCP 沿用 83 版，兩個 decoder 各經 I0、I1 的 256 個 BRAM 控制腳均有正 setup／hold。ADC→DAC 全群 2,392 個 setup 端點最差 +0.003 ns，RFDC→AGC 尚有 3／64 個負端點。兩個 RF CLR 共 10 筆、UDP 152 筆、SID1 52 筆均與 83 版相符，最差全板 hold／pulse 為 +0.009／+0.129 ns。另一份 ARM 預比較版針對 epoch 的 7 個殘餘 setup 均合格，全板 237／0／0，DAC 及 ADC→DAC 均退步。[完整審查與選版](RX_BOARD_TIMING_REVIEW.md) · [68 個逐端點與完整時脈](../results/ps_board_083_joint_review_001/QA.json) · [整板候選對照](../results/ps_board_083_timing_decision_001/CANDIDATES.tsv)

### 2026-11-20 19:48 原生序號候選與停鐘完整性

採用版仍為 68／0／0（WNS −2.650、TNS −34.987 ns）。從此 DCP 更換一個 TX 子件後，整板為 274／0／0（WNS −2.650、TNS −115.858 ns），261 setup、13 recovery。相同 108 個 TX 腳 40→107 個 setup 違例，同源 ADC→DAC 0→126／2,392；RF、UDP、SID1 三組時序逐項相同。已確認 END 檢查與實際首字接受相隔一拍時，必須使用當時真正的序號裁決。另一個 stream manager 候選在合成後通過停鐘 reset、資料身分及 027 兩格比對，整板 opt 確認仍有可達 RF recovery／removal 及回送 ACK 時序。[三版決策](../results/ps_board_068_sequence_decision_001/DECISION.json) · [完整審查](RX_BOARD_TIMING_REVIEW.md) · [stream manager 整板 opt](../results/ps_board_068_stream_opt_001/QA.json)

### 2026-11-20 20:56 兩個獨立子件的整板選版

時序參考維持 68／0／0，WNS −2.650、TNS −34.987 ns。TX 交易裁決版為 164／0／0，WNS −2.650、TNS −63.985 ns。固定 108 個 TX 腳中 102 個由 profile guard 經雙 bank 入口 valid 限制；單獨查其餘來源，仍有 95 個負腳。stream manager 停鐘隔離版為 311／0／0，WNS −3.302、TNS −80.684 ns。候選的舊格混入在 16 個短 reset 案均為 0，兩格 027 raw 逐 byte 相同。整板實際 11 個 FF 與五個 CLR 的 16,384 組功能比對一致，本地解除 recovery／removal 最小 +1.113／+1.340 ns；遠端來源與首級 CDC 仍按原 XDC 列管。此版 ADC→DAC 169／2,392，先保留為資料正確性候選。兩個 PFS RF CLR 的本地 10 筆、UDP 的 152 筆與 SID1 的 52 筆在兩個新 routed DCP 均已逐列核對。[四版時序與審查包](../results/ps_board_068_transaction_portfolio_001/README.md) · [完整路徑與下一個架構實驗](RX_BOARD_TIMING_REVIEW.md)

### 2026-11-21 雙 bank 與停鐘隔離的局部聯合驗證

311 的原生 stream manager 與新 TX owner 已在同一次 XSim 接回實際 M01 串流界面。停鐘時舊 TX FIFO 寫入 18 筆，其中 4 筆已寫入 TX bank，舊 RX FIFO 寫入 17 筆。復鐘後中止記在 epoch 1，epoch 2 的 24,360 筆從 UDP、FIFO、實際 bank 到 grid 輸出逐筆吻合，RX 兩格 raw 與 027 完全相同。滿載、最後 DAC 字與下一格首字同拍時，24 種 END／故障組合的寫入、credit、完成與中止身分均符合預期。[聯合收據](../results/ps_board_068_bank_joint_boundary_005/QA.json) · [24 組實際裁決](../results/ps_board_068_bank_joint_coincidence_001/work/COINCIDENCE.tsv)

保留 68 作 routed 時序參考，311 作停鐘隔離的功能參考。新 TX 原生 OOC 固定 108 腳有 107 個 setup 違例，最差 −0.557 ns，hold 最小 +0.077 ns。12 個 profile 來源經真正的 bank valid 仍限制 105 個不同目的腳，其中 11 個非 rf_ever 來源也涵蓋同一組 105 腳。此次選擇在局部架構階段繼續，聯合候選的整板時序代價仍未知。[同階段比較與審查包](../results/ps_board_068_bank_joint_review_001/README.md) · [完整審查](RX_BOARD_TIMING_REVIEW.md)

### 2026-11-21 雙 bank 描述器及 193 個違例的實體參考

第二版 TX 描述器與 311 manager 通過同批兩格、停鐘及故障同拍測試。原生 107 個動態固定腳最差 setup +0.320 ns，另一個 CE 接常數，實際 D 腳也通過。另在合成後的 44 顆 RAMB36 檢查 48,720 個字，全深度逐字相符。311 網表的兩段實體改線使 ADC→DAC 從 169 降至 51／2,392，全板從 311 降至 193，保留原 XDC 和全部 hold／pulse 檢查。[原生 TX 驗證](../results/ps_board_068_descriptor_map_001/QA.json) · [193 routed 審查](../results/BOARD_311_SHARED_BRANCH_QUERY_001/QA.json) · [時序審查與候選比較](RX_BOARD_TIMING_REVIEW.md)

### 2026-11-21 以同拍停止驗收雙 bank 聯合版

002 與 311 manager 的聯合網表 placement 完成，94 setup、18 recovery、60 hold、零 pulse。107 個 TX 動態固定腳的 setup／hold 均通過；另有 56 個 DAC 同域 hold。閉環以 CP fault 中斷正在讀取的 bank 時，下一拍仍交付一個 grid 字與一個 DAC 字，002 因此停止完整 route。[整板放置](../results/BOARD_311_SHARED_BRANCH_DESCRIPTOR_PLACE_001/QA.json) · [實際資料及故障窗口](../results/ps_board_068_descriptor_fault_fence_002/QA.json)

003 改在 fault 採樣同拍鎖住原 RF retained FF。193 參考 routed 的中央停止線通往 64 個硬 RFDC 資料腳，source／FABRIC_CLK 和庫模型算得下一拍可用 4.438～4.492 ns，省略未知反相 arc 的已知段仍 64／64 超過窗口。004 保留中央停止，並以同一 FF 就地隔離資料、握手和 axis_resetn。004 的原生合成固定 107 個腳最小 +0.600／+0.077 ns，實際停止 Q 對 64／64 個 DAC 資料腳有直接組合路徑。66 顆原語的 48,720 個字進出吻合。003／004 各自以真實 PFS、311 manager 與 TX mount 在同一 epoch 完成 027 兩格，RX-only 短停後有 17 個舊字被隔離，終端 ATB 復鐘後 275 個 DAC 邊緣零新增 grid／DAC／完成。[193 真實取樣窗口](../results/ps_board_193_tx_capture_aperture_001/APERTURE_CLASSIFICATION.json) · [004 真 PFS 數位聯測](../results/ps_board_068_descriptor_004_pfs_session_002/QA.json) · [004 原生映射](../results/ps_board_068_descriptor_native_004/QA.json) · [原生 RAM 實測](../results/ps_board_068_descriptor_ram_004/QA.json)

### 2026-11-21 雙 bank 接受、公共放行及整板篩選

006 在同一份合成網表經公開 TGP／TCC AXI 完成兩格 027。44 顆 RAMB36E2 的 24,360 次實寫、24,360 次 grid、247,552 次 DAC 與兩個 descriptor 的退休逐拍相符。原生 12 個 profile 來源仍經 core_permit 到 107 腳；對照 68 的 1,284 組 setup 中位改善 1.121 ns。原 311 停鐘隔離保留，第 17 個實寫後停鐘與故障，復鐘 275 緣零額外交付。006 在實際整板同一個 FDCE/Q 驅動 OFDM、UPS 及 RFDC 管理首級，64 個硬資料腳與 48 條 grid 支路雙向的 opt setup／hold 均正。全板 opt 230 個 setup／recovery，尚需量測該 FF 的 13,957 個直接負載放置代價。005 與 006 的有效 XDC 及 465 個原生例外逐一核對相同。[完整合成網表驗收](../results/ps_board_068_descriptor_mapped_session_006_002/QA.json) · [006 整板 opt](../results/ps_board_068_descriptor_board_opt_006/QA.json) · [技術紀錄與同階段比較](RX_BOARD_TIMING_REVIEW.md)

### 2026-11-21 03:34　006 整板完整繞線

006 把雙 bank 寫入交易與停鐘隔離放進同一份 routed DCP（SHA-256 `23759362…`）。117 個子 DCP 有 116 個沿用既有 SHA，並以 193 作實體參考。006 從 opt 的 230 個 setup／recovery，到 placed 的 112 個及 89 個 hold，再到 routed 的 136 個及零 hold。275,993 條可繞網全部完成，路由錯誤為 0。唯一一次 route 指定 `NoTimingRelaxation`，Vivado 的 incremental 流程實際採用 `RuntimeOptimized`。首份 Host 彙整因 193 固定腳表缺少 `family` 欄停止；復原收據依模式與目的腳核對 121 個腳的 242 筆 max／min，沿用原 DCP 及報告，新增 Vivado 命令為 0。[原始路由紀錄](../results/ps_board_068_descriptor_routing_review_006/ROUTER_DIRECTIVE.json) · [復原收據](../results/ps_board_068_descriptor_006_routed_recovery/RECEIPT.json)

| 全板 routed 指標 | 68 時序參考 | 193 停鐘隔離實體參考 | 006 聯合版 |
|---|---:|---:|---:|
| Setup／recovery 違例 | 55／13 | 175／18 | 118／18 |
| WNS／TNS（ns） | −2.650／−34.987 | −3.302／−68.045 | −3.302／−62.403 |
| Hold／removal／pulse 違例 | 0／0／0 | 0／0／0 | 0／0／0 |
| ADC→DAC setup 負數／2,392，最差 ns | 0，+0.003 | 51，−0.450 | 47，−0.478 |
| RFDC→AGC setup 負數／64，最差 ns | 3，−0.103 | 21，−0.108 | 6，−0.063 |

006 正式 max、min、pulse 端點分別為 596,697、591,206、184,160。最差 hold +0.003 ns。ADC→DAC 的 2,387 個普通 hold 最小 +0.084 ns，兩個跨域 release CLR 另計。RFDC→AGC 的 64 個 hold 全通過，最小 +0.788 ns。相對 193，網表 cell／net 匹配率為 99.08%／99.62%，最終 placement／routing 重用率為 98.81%／97.67%。[同階段全板與端點對帳](../results/ps_board_006_routed_comparison_001/ROUTED_COMPARISON.md) · [ADC 及實體重用明細](../results/ps_board_068_descriptor_006_routed_recovery/QA.json) · [AGC 逐腳 hold](../results/ps_board_006_routed_profile_check_001/QA.json)

限定 12 個 profile 起點，107 個動態 TX 腳的 1,284 組 setup 與 1,284 組 hold 全正，最差 +0.439／+0.444 ns。從所有起點查這 107 腳，34 個 setup 仍為負，最差 −0.246 ns，全部來自尾字的 `write_count[12]`。此來源共限制 35 個全板端點，包括 22 個完成 CE、11 個首故障 CE 與兩個故障狀態 D。另有 5 個 RAM 讀出至 OFDM 的 setup 違例，最差 −0.279 ns。下一個局部候選由 BRAM 已接受寫入的計數預判下一字是否為格尾，背壓時保持。尾字真正寫入時，依同拍 bank、epoch、sequence、TLAST 與 fault 裁決，繼續由對應的 DAC 尾拍回報完成。先驗證 END、滿載退休、fault 與下一格首字同拍及 027 兩格，再用原生合成比較這 35 腳的 setup／hold；RAM 讀出級聯的 5 腳另行追蹤。[12 × 107 逐對驗收](../results/ps_board_006_routed_profile_check_001/QA.json) · [尾字來源完整路徑](../results/ps_board_006_routed_comparison_001/tx_write_count.rpt)

18 個負 recovery 保留原腳與原弧，包括 stream manager 遠端保持到 5 個 restart CLR（最差 −1.995 ns），以及 SID1、HPM1、PFS 的既有 13 個。全板 WNS −3.302 ns 落在 manager 的 `write_epoch_ready→ready_sync[0]/D` setup。本地公共 Q 在 DAC 時脈放行時，64 個硬 DAC 腳的 setup／hold 最小 +0.481／+0.907 ns，48 條 grid 分支、37 個接收端為 +1.901／+0.397 ns。其 12,957 個非同步控制端點 recovery／removal 均正；B3 資料暫存器另有 9 個同步 R 的 setup 最差 −0.040 ns。[全板違例逐腳表](../results/ps_board_068_descriptor_routing_review_006/work/descriptor/FAILURES.tsv) · [本地解除與遠端停止分項](../results/ps_board_006_remote_assert_routed/REMOTE_ASSERTION.json)

停鐘時，遠端 release Q 經反相 CLR 清除公共 FDCE。原生內部 CLR↑→Q↓ 模型配合 routed 連線，在 slow.max 得到到達硬 DAC 的 3.206–4.193 ns、grid 的 1.583–2.556 ns。7／64 個硬腳的傳播時間超過名目週期 4.069 ns。外部 CLR↓ 缺 SDF 註記，且遠端停止相對接收時脈相位未知；這些數字無法判定實際多接受一字。006 仍有 136 個 setup／recovery 違例，維持 Host／離線驗證階段。[7 個硬腳與時序證據](../results/ps_board_006_remote_assert_routed/NOMINAL_PERIOD_COMPARISON.json)

### 2026-11-21 05:18　012 整板放置

012 結合實際 bank 寫入與首故障同拍發布。使用相同 193 實體參考的單次 placement，相對 006 placed，setup／recovery 由 94／18 降至 87／18，hold 89→54，pulse 均為 0。WNS 仍為 −3.302 ns，TNS 從 −58.511 改善至 −55.989 ns。ADC→DAC 的 2,392 個 setup 與 2,387 個 hold 裕量逐腳一致。原生 TX 合成網表另以公開 TGP／TCC AXI 和實際 RAM WEA 驗證，錯誤 TLAST 的當拍四片寫入及停止皆成立，快照讀回 0，下一個命令讀回 4。同階段新增的 mailbox 首級 hold 為 −2.871 ns，列入獨立 CDC／時序追查。[全數端點](../results/ps_board_068_descriptor_place_pairs_012/QA.json) · [實際合成網表驗收](../results/ps_board_068_descriptor_012_mapped_fault_002/QA.json) · [詳細比較](RX_BOARD_TIMING_REVIEW.md)

### 2026-11-21 05:52　012 完整繞線

012 的 276,079 條可繞網全通。全板 85 setup、18 recovery，hold／removal／pulse 各零，WNS／TNS −3.302／−61.308 ns。首故障、word 23 D、當拍 stop D 均有正 setup／hold。ADC→DAC 保有 46／2,392 個負 setup，BRAM→OFDM 只剩 bit 23 的 −0.111 ns。既有五個 manager CLR recovery 及其他 13 個 recovery 保留。公共放行到 OFDM 的同步 reset 由 9 增至 14 個負端點，AGC 仍有 6 個負端點。012 作目前離線開發基線，下一步優先查共同 OFDM reset 分支、ADC 實際來源及獨立的 manager reset／CDC。[完整 routed QA](../results/ps_board_068_descriptor_routing_review_012/QA.json) · [以同拍功能和物理時序選版](RX_BOARD_TIMING_REVIEW.md)

### 2026-11-21 06:20　012 的四個 OFDM reset 出口

一次定向繞線使 64 個同步 R 的負 setup 由 14 變為 0，最差 setup／hold +0.338／+0.667 ns。其他 3,467 個公共網路出口的實際 PIP 路徑相同。全板完整繞線，71 setup、18 recovery、0 hold／removal／pulse，WNS／TNS −3.302／−58.722 ns。已核對所有剩餘 89 個負端點逐筆相同。以新副本續作離線開發，下一組資料路徑是 ADC→DAC decoder 4 與 decoder 0。[完整端點收據](../results/ps_board_012_ofdm_reset_final_001/QA.json) · [實體放行與 ADC 範圍](RX_BOARD_TIMING_REVIEW.md)

### 2026-11-21 06:45　ADC→DAC 四網與兩腳修補

四個 MUXF8 到 BRAM 的 35 個原負 setup 已全數轉正，並修補同網兩個延遲增加的接腳。ADC→DAC setup 違例 46→11／2,392，最差 −0.418→−0.166 ns；2,387 筆 hold 全正，最差 +0.084 ns。兩個來源各 896 個固定接收腳完成前後 max/min 對帳。全板為 36 setup、18 recovery、0 hold／removal／pulse，WNS／TNS −3.302／−53.056 ns，其餘 54 條負端點逐列相同。四網修補版續作離線基線。[完整候選收據](../results/ps_board_012_adc_fixed_competitors_001/QA.json) · [剩餘真實路徑與物理取捨](RX_BOARD_TIMING_REVIEW.md)

### 2026-11-21 07:03　ADC→DAC 八個 DIN

三網把八個 DIN setup 轉正後，再修補 BRAM 52 的 −0.014 ns hold。八腳最差 setup／hold +0.319／+0.264 ns。全板為 28 setup、18 recovery，hold／removal／pulse 違例為零，WNS／TNS −3.302／−52.549 ns。其他 46 個負端點逐列相同，三個 BRAM 21 寫控制端點依原相關時脈獨立驗收。[正式終態](../results/ps_board_012_adc_last_din_hold_001/QA.json) · [分群與候選細節](RX_BOARD_TIMING_REVIEW.md)

### 2026-11-21 07:17　ADC→DAC 全組通過

BRAM 21 對終端四腳直接重繞出現新增違例，最後保留原終端並修補共用輸入。ADC→DAC 的 2,392 個 setup、2,387 個 hold 全部通過，最差 +0.003／+0.084 ns。整板 25 setup、18 recovery，WNS／TNS −3.302／−52.435 ns，hold／removal／pulse 各零，剩餘 43 項逐條相同。新 manager 的 12 個停鐘 XSim 案及子 DCP CDC-11 改善已核對，兩個 PRE recovery 仍為 −0.465 ns，待獨立處理。[整板離線基線](../results/rx_time_tx_bram_preparation_001/BOARD_012_BRAM21_SPLIT_INPUT_001/SELECTED.json) · [完整上游及 reset 證據](RX_BOARD_TIMING_REVIEW.md)

### 2026-11-21 07:36　AGC 同拍候選與 manager 解除分類

原整板基線仍為 25 setup、18 recovery、零 hold／removal／pulse。定向 AGC 候選讓 6 個負端點變為 7 個，未選用。新的同拍輸入暫存已通過 133,697 拍與原生子 DCP 的 369 個腳及 XDC 驗收，並固定原 CFO 的 896 個實際接收腳。Manager 的 24 個重新停鐘相位案例保持資料隔離，原生本地 PRE recovery／removal +3.522／+0.213 ns，跨域原弧仍有 recovery −0.538 ns 與 CDC-10。[完整路徑、子件與下一輪門檻](RX_BOARD_TIMING_REVIEW.md)

### 2026-11-21 07:57　AGC 單子件整板 post-opt

實際 117 子件僅 AGC SHA 更換。RFDC 精確 64 位 setup／hold 最差 +3.051／+0.002 ns，固定 CFO 的 6,936 setup 與 6,936 hold 全過，最差 +0.051／+0.060 ns。整板同階段 230 個 setup／recovery 不變。保留 43 違例的原 routed 基線，候選已進入單次放置與同批 027 前端重播。[完整時序與下一門檻](RX_BOARD_TIMING_REVIEW.md)

### 2026-11-21 08:19　AGC 放置終態與 manager opt

AGC 放置後，RFDC 64 位到新取樣器的最差 setup／hold 為 +1.725／+0.724 ns，後段 CFO 6,936 個固定 setup 中有 6,764 個退至負裕量，涉及 593 腳。全板為 630 setup／recovery、4 hold、0 pulse，WNS／TNS −3.302／−428.370 ns。本候選停於放置；選定 012 routed 維持 25 setup、18 recovery、零 hold／removal／pulse。獨立 manager post-opt 已確認本地 PRE +3.361／+0.074 ns、遠端 −0.733／−0.624 ns，移除兩筆 CDC-7、增加一筆 CDC-10；續查放置後實際兩支路互相遮蔽及解除順序。027 重播與 TX 兩個 bank 的唯讀時序查詢沿用現存程序。[放置、實體分群與續跑收據](RX_BOARD_TIMING_REVIEW.md)

### 2026-11-21 08:32　manager 放置與 TX 雙 bank

Manager 完成放置，37 setup／recovery、2 removal、零 pulse。兩個 PRE 的本地 recovery／removal 為 +3.354／+0.215 ns，兩個遠端 UDP 形式 removal 各為 −2.725 ns。已啟動單獨的兩角 routed 量測。選定版雙 bank 皆逐位量過，只有 bank 0 bit 23 的 setup 為負（−0.111 ns）。兩段定向重繞回到同一組 PIP，bit 23 的 setup／hold 維持 −0.111／+0.720 ns。[完整量測與後續實體範圍](RX_BOARD_TIMING_REVIEW.md)

### 2026-11-21 08:42　manager routed 與 TX 專用 LUT

Guarded-PRE 候選的 276,079 條網路全通，244 setup／recovery，hold／removal／pulse 均零。兩個本地 PRE 為 +1.081／+1.436 ns，遠端形式檢查 −1.918／+0.066 ns。SDF 保留兩個 PRE 的 275 ps high／low 檢查；正常交接和新的非同步斷言需依不同邊緣順序核對。固定 ADC→DAC 的 203 個 setup 退步，因此採用版仍為 43。TX 找到八個附近空 BEL，開始只移動 bank 0 LUT3 的獨立候選。[routed 報告、兩角證據與保護檢查](RX_BOARD_TIMING_REVIEW.md)

### 2026-11-21 09:11　027 終收與 TX 讀出暫存

AGC 027 兩格各 97,440 B 與已驗 Host 輸入逐 byte 相同，對應 6 個 CB、2 個 TB、JPEG 影格 1、11。TX per-bank 讀出暫存通過 16 個既有及逐拍測試，掛載雙格的 24,360 次寫入逐筆相同，兩次 release 晚 2／1 拍。原生及整板 post-opt 的 130 個 BRAM→capture 關係皆為正。整板 post-opt setup／recovery 仍是 230，兩段 setup 有正裕量，OFDM 短路徑 hold 待放置確認。選定 routed 基線仍是 43。生成 OFDM／UPS 重播與單子件增量放置已啟動。[時序、資料及 CDC 對帳](RX_BOARD_TIMING_REVIEW.md)

### 2026-11-21 09:29　TX 生成重播與 manager 外部斷言

012 TX 候選的生成 OFDM／UPS 終收，24,360 grid、30,944 CP 與 247,552 DAC 字逐筆一致。Manager 從 peripheral／GPIO 的 UDP FF 實際 C 腳至目的 PRE 斷言的 slow corner 最遲分別為 7.804／7.640 ns；同時起動的低間隙上限為 5.861／5.697 ns。從已穩定停止狀態起，僅在斷言相對 guard fall 的 ±一個穩定 RF 週期條件下，保守窗最多涵蓋 3 個乾淨 RF 緣。FIFO resetn／write epoch ready 的模型下限為 10／11 緣，復鐘時脈與實際相位仍待確認。[實際數位收據及兩角斷言分析](RX_BOARD_TIMING_REVIEW.md)

### 2026-11-21 09:46　TX routed 與 ADC→DAC 群組

TX-only 候選的兩級資料路徑全正，bit 23 最差競爭路徑 setup／hold 由 −0.111／+0.248 ns 改為 +1.964／+0.359 ns。整板 32 setup、18 recovery、零 hold／removal／pulse，WNS／TNS −3.302／−53.188 ns。ADC→DAC 新有 12／2,392 個 setup 負端點，最差 −0.262 ns，9 個集中於 decoder 9 至 FIFO 0 的 `DINADIN[27]`。採用版保留 43 個違例的原 012。本輪已啟動實際起點及競爭路徑的兩版唯讀配對。[完整終態、約束與固定資料範圍](RX_BOARD_TIMING_REVIEW.md)

### 2026-11-21 09:59　ADC→DAC 實體比對終收

固定起點比較確認 decoder 0／5 經 combiner I0／I1 的同組 256 個負載均有正 setup／hold。新負資料腳的三條網在兩版的 driver、全部負載、site nodes 與 BEL 相同，但 PIP 路線明顯不同。最差 `dina[27]` 路線只有 61 個 PIP 共用，路由差異能解釋主要的時序退步。下一步查候選的 routing resource 占用，再決定局部繞線範圍。HPM1 的獨立 post-opt 已終收，暖重置與新 release CLR 仍待處理。[實體比對、完整比較與重置證據](RX_BOARD_TIMING_REVIEW.md)

### 2026-11-21 10:19　採用 38 違例的 012 離線基線

已清掉 50 版的全部 12 個新 ADC→DAC setup，剩餘 38 筆負端點逐欄一致。2,392 個 setup 和 2,387 個 hold 全為正，最差 +0.006／+0.123 ns。TX兩級、CDC、UDP、66 個 BRAM 和 reset 守門對帳後，以 `a1973ffd…` 作下一輪離線整板基線。WNS／TNS −3.302／−51.893 ns，20 setup、18 recovery，hold／removal／pulse 為零。[採用與完整範圍](RX_BOARD_TIMING_REVIEW.md)

### 2026-11-21 10:27　同步首級與 HPM1 分支終收

採用 38 版的 12 個 CDC-3 各有單一遠端起點，第一級只接一個同域第二級 D，最差本地級間 +3.633／+0.025 ns。ADC 與 DAC 由 MTS MMCM 產生，UDP 6.400 ns 由 GTYE4 TXOUTCLK 產生。保留現有檢查，下一輪依來源生命期評估模型。獨立 HPM1 已移除暖重置 CDC-7，兩個啟動 CLR 的 recovery／removal 仍負。[完整 CDC 範圍與獨立 HPM1 結果](RX_BOARD_TIMING_REVIEW.md)

### 2026-11-21 10:47　CDC 來源生命期與復鐘順序

12 個來源中的 6 個映射後置位即保持。三個單腳資料限制僅試算出 35 個違例，原 38 版及其時序約束仍採用。RX fragmenter 的 6.400 ns active 可在停 RF 時完全未取樣，受測八案的 epoch 隔離保持。TX／RXR 的局部 XSim 在 request 停鐘前已進第一級時，能以實際延遲看到 request 在復鐘第 4 緣、取消 fault 第 5 緣。下一步核對完整 owner／PFS 實際否決和交易承認。[來源映射、試算與六個復鐘情境](RX_BOARD_TIMING_REVIEW.md)


### 2026-11-21 11:10　TX／RXR 寫入邊界與 START 來源授權

38 版 TX 的 10 個取消案在受測復鐘順序均為零寫入、零 commit。RXR 原版在取消前已取樣兩或三緣的案例寫入 1／2 字，各消耗 1 個 sequence，未完成格或送出封包。新 RXR 原型在 7 個來源授權前或同拍取消例中零寫入，正控制完成 12,180 字、1 格與 12 個 FIFO 交付封包。候選尚在 XSim，下一門檻為授權後取消、連續兩次 START 的排空，再做原生 CDC／時序與同批 027 驗收。[完整路徑、逐案收據與候選範圍](RX_BOARD_TIMING_REVIEW.md)


### 2026-11-21 11:23　RXR 原生子件與 027 兩格

來源授權原型通過同 epoch 兩次開窗。已授權部分格在來源取消後多寫 4 字，留下 abort 身分，無完整格或封包。原生子件只改 1／17 份來源，名目時脈下仍 33 個 setup 違例。兩條新 XPM 的 OOC 資料上限為預設值，需整板核對。保存的 027 兩格經新 RXR 邊界後，各 97,440 bytes 與同批 Host 輸入相同。選定 routed 基線仍為 38，開始準備單子件整板 post-opt 與接近 LAST 的取消案例。[完整收據](RX_BOARD_TIMING_REVIEW.md)


### 2026-11-21 11:35　RXR LAST 競速與整板 post-opt

已授權 RXR 格在來源取消時若剩 1／4 字，兩案都於 RF 否決前完成，並以原 epoch／sequence 交付一格 12 包；剩 5 字的案例 abort、零封包。整板僅替換 RXR 子 DCP。post-opt 230→231 個 setup／recovery，其中 ADC 同域 205→206，WNS −1.095 ns 相同。190 個 TX 與 4,783 個 ADC→DAC 比較項逐列相同。兩條新 XPM 資料上限 19.200／4.069 ns，新增四筆 info CDC-3，critical 26 相同。採用版仍為 routed 38。先解決來源取消和完整格發布的裁決，再決定放置。[量測方法、資料與約束](RX_BOARD_TIMING_REVIEW.md)


### 2026-11-21 12:08　RXR 整格裁決、PFS 排空與 ADC 擷取時序

整格發布由 CTRL／UDP 裁決。LAST 前 1／4／5 字取消及同拍仲裁均零封包，已核准的格可在純 CTRL 取消後排空。PFS 排空改等實際核准包數，原生掛載的 AXI、序列器與兩格 027 已核對，24 個 UDP checksum 正確。早期組合 FIFO 壽命版本 post-opt 231→1,761，淨增全在 ADC 同域。新版窄化 reset 界線並保留相同排空規則，已完成 11 個局部情境、原生子件與三個掛載案例，續收名目及整板時序。採用版仍是 38。[量測報告與收據](RX_BOARD_TIMING_REVIEW.md)


### 2026-11-21 12:20　實際 AXI 同拍修正與 ADC 端點對帳

在 AXI 合法 CANCEL decode 與發布同緣時，舊前端送 12 包，修正版為零。最新子件的名目 CTRL 授權 setup／hold 為 +4.226／+0.072 ns，掛載四案與 027 兩格通過。兩個 private bank 先滿載才解除 UDP 停鐘的台架在 28,707 週期排完 24 包。前一個窄化 reset 版 post-opt 為 687，與 START-only 的 231 相比共有 106、消失 125、新增 581，全部是同一 ADC peripheral reset 到 RXR。後續用實際接受的 SOF／LAST 記錄縮短 metadata、fence 與排空記帳路徑。維持 38 routed 作採用基線。[完整驗證與審查包](RX_BOARD_TIMING_REVIEW.md)

### 2026-11-21 12:48　RXR 實際 SOF／LAST 記錄

AXI 同拍取消、首字後立即 reset、LAST 與 route fault 同拍、滿載雙 bank 的 XSim，以及 027 兩格 raw 核對均完成。整板單換 RXR 的 1／117 個子 DCP，post-opt 687→43，WNS／TNS −1.095／−17.623 ns。清除 644 項，43 項均已存在於 687 版。190 筆固定 TX、4,783 筆 ADC→DAC、UDP／RF reset 守門、CDC 及有效 XDC 相符。以採用的 38 routed 為參考，已啟動增量放置。[同緣測試、固定範圍及端點對帳](RX_BOARD_TIMING_REVIEW.md)

### 2026-11-21 13:12　RXR 放置終態與逐腳分群

同階段重開 placed DCP，setup／recovery 42→301、hold／removal 18→329、pulse 零。新增 265 個 setup 在 ADC 同域，主要是序號與保留欄位。329 個新 hold 中，112 個由排空 `capture_ahead_rf` 出發，55 個是 metadata 暫存直達 bank。66 腳分流相符，固定 ADC→DAC 全正，457 個 RXR 跨域資料 max 皆在預算內。候選停在 placement，採用 routed 38 版。狹化序號／reservation 控制與寬暫存級後再做相同階段比較。[重用、完整時序、CDC 與逐腳差異](RX_BOARD_TIMING_REVIEW.md)

### 2026-11-21 13:40　RXR 序號、水位與 reservation

拆開 SOF 嘗試、同拍 BRAM 實寫及序號提交，metadata 直接存入空 bank，排空使用單一凍結水位。9 個擷取、8 個排空與同版 027 掛載通過。另單改 fence 保留欄位取樣，四案逐拍相符，名目 reservation setup +0.778→+3.437 ns。兩份整板 post-opt 的 43 項均逐腳一致，相對原 43 版 TNS −17.623→−16.957 ns，CDC 和有效 XDC 相同。合併版已用 routed 38 作增量放置參考。[功能、時序和逐腳收據](RX_BOARD_TIMING_REVIEW.md)

### 2026-11-21 14:02　RXR 放置終態與序號回覆候選

合併版重開 placed DCP 為 1,000 setup／recovery、241 hold／removal、零 pulse。Reservation nonce／epoch 的 setup 目標均已改善為正裕量。相比前一 RXR placed，903 個新增 setup 中有 897 從新序號計數器出發，720 個終點為回覆 FF。固定 ADC→DAC 新增三個 reset 控制腳 hold。採用 routed 38，合併版停在 placement。序號回覆候選的同拍 SNAPSHOT、027、AXI 和原生驗證皆通過。名目回覆 setup +0.905→+1.329 ns，捕獲字序 +0.779→+0.979 ns。新整板篩選執行中。[收據及完整時脈報告](RX_BOARD_TIMING_REVIEW.md)

### 2026-11-21 14:13　序號回覆版整板 post-opt

實載 117 子件且僅更換 RXR。43 項逐腳相同，TNS −17.551 ns，回覆、首序號、擷取字序的目標 max 皆為正。固定 TX／ADC→DAC／UDP／reset、CDC 及 XDC 相符。用 routed 38 啟動獨立增量放置，檢查上輪 897 個新序號來源及三個 ADC→DAC reset hold 的實際結果。[時序、逐腳對帳及放置計畫](RX_BOARD_TIMING_REVIEW.md)

### 2026-11-21 14:30　序號回覆版放置與完整繞線啟動

重開 placed DCP 的 setup／recovery 1,000→38，TNS −401.879→−49.972 ns。11 組 RXR setup 均正，ADC→DAC 2,394／2,389 個 max／min 全正，66 腳分流一致。270 個 hold 中最差為 UDP command fault 到 RF 同步首級，繞線後查完整 max／min 及同域第二級。一次完整離線繞線已啟動，維持原 XDC 和採用的 routed 38。[比較、實體重用及繞線計畫](RX_BOARD_TIMING_REVIEW.md)

2026-11-21 14:44 台灣時間，序號回覆候選已完整繞線，278,217 條可繞線的網皆通。整板 71 setup／recovery、1 hold、0 pulse，WNS／TNS −3.302／−53.058 ns。相對採用版少兩個 DAC FIFO setup，多 35 個 ADC 同域 setup 與一條同域 epoch hold。固定 ADC→DAC、TX 及 ADC→DAC reset 的 max/min 皆通過。原 UDP 兩字 skew 0.791／0.630 ns，四條新 RXR 資料握手 457 個 max 均有正裕量。以 routed 量到的 2.909／4.297 ns 執行 12 組停鐘取消重播，零完整格准許及零封包。採用版仍為 38；候選剩餘兩個 FFT fault 共用群與既有 recovery／CDC 待收斂。[整板報告](RX_BOARD_TIMING_REVIEW.md) · [繞線](../results/ps_board_012_38_rxr_sequence_readback_routed_001/QA.json) · [取消重播](../results/ps_board_012_38_rxr_sequence_readback_routed_cancel_phase_001/QA.json)

單腳 epoch 繞線把整板唯一 hold −0.001 ns 修至 +0.196 ns，最終為 53 setup／18 recovery、0 hold／pulse。全板 max 與固定守門逐腳核對後，採用版仍是 routed 38。獨立寫址的原生名目 setup +0.901→+1.747 ns，WEA 仍受同拍 fault 裁決。027 兩格及 AXI 同拍取消已驗，現進入單子件整板 post-opt。[單腳修正](../results/ps_board_012_38_rxr_sequence_readback_epoch_hold_001/QA.json) · [名目比較](../results/ps_board_012_38_rxr_write_address_stage_nominal_001/QA.json) · [掛載 027](../results/ps_board_012_38_rxr_write_address_stage_mount_001/QA.json)

寫址候選整板 post-opt 43→25 個 setup／recovery，WNS −1.095 ns，TNS −17.551→−16.868 ns。寫址正裕量 +1.576 ns，CDC、有效 XDC 及固定資料／reset 守門相同。已啟動單獨增量放置與 post-opt 逐腳對帳。[整板篩選](../results/ps_board_012_38_rxr_write_address_stage_board_opt_001/QA.json)

寫址候選正式重開 placed 為 37 setup／recovery、26 hold／removal、0 pulse。WNS／TNS −3.302／−50.964 ns，5 個寫址 hold 最差 −0.180 ns，寫址 setup +1.186 ns。固定 ADC→DAC、66 腳、TX、UDP／reset 通過，CDC／有效 XDC 相同。已啟動一次完整繞線核對實際寫址及擷取時序。[放置與繞線門檻](RX_BOARD_TIMING_REVIEW.md)

寫址候選完整 routed 為 136 setup／18 recovery、0 hold／pulse，WNS／TNS −3.302／−56.377 ns。寫址實際 setup／hold +1.175／+0.067 ns，原 13 個寫址負腳全清。99 個新增 setup 由 START 保存身分的暫存器指向回覆／保留 CE，另有一腳 ADC→DAC −0.017 ns。候選保留實際寫址收益和功能收據。採用版仍為 38，下一步先查 START 裁決到廣域回覆 enable 的結構，避免重複同一繞線。[實際分群與比較](RX_BOARD_TIMING_REVIEW.md)

待回覆衝突隔離候選的整板 post-opt 保留 99 個 CE，200 個原 `held_start` 直接扇入已移除。其他來源 setup 仍正，但 ADC reset→擷取字序／bank 新出現 28／4 個 setup，整板 25→57，停在 post-opt。新 producer 候選已逐拍驗證同拍實寫和 bank 退休重用，進入原生合成。[整板比較與功能結果](RX_BOARD_TIMING_REVIEW.md)

接受事件索引轉送在整板 post-opt 把 28 個擷取字序違例清除。整板 57→29，WNS／TNS −1.095／−17.014 ns。Bank 控制剩 4 個，最差 −0.051 ns。99 腳全部可由其他來源計時，既有資料與 reset 守門相同。027 兩格完全一致、AXI 同拍取消零包。已啟動增量放置與 29 腳逐筆比對。[原生、逐拍與整板證據](RX_BOARD_TIMING_REVIEW.md)

索引轉送候選正式 placed 為 46 setup／recovery、103 hold／removal、0 pulse，WNS／TNS −3.302／−48.445 ns。99 個 CE 全部計時且正裕量，擷取字序與寫入使能通過。八個 bank 控制負腳共用 FFT 起點，最差 −0.240 ns。ADC→DAC、TX、66 個 BRAM 分流、UDP 與既有 reset 保護通過，CDC／有效 XDC 明細相同。已啟動一次繞線，另固定十二組 bank 起迄腳的 max/min。採用版仍為 routed 38。[正式放置資料與繞線守門](RX_BOARD_TIMING_REVIEW.md)

索引轉送候選正式 routed 為 33 setup、18 recovery、0 hold／pulse，WNS／TNS −3.302／−53.116 ns。99 個 CE 仍全正，原四個 peripheral reset 配對轉正。九個 FFT→bank、四個 BRAM→serializer 和兩個寫入資料 CE 為相對 routed 38 的新增 setup。12 個本版 routed 延遲的復鐘取消案例均無授權發布及封包。採用版仍為 routed 38，下一輪局部處理實寫事件與 bank 狀態的共用邏輯。[終態、51 腳對帳與復鐘回歸](RX_BOARD_TIMING_REVIEW.md)

登錄 bank 事件的候選通過原生逐拍、027 兩格及 AXI 同拍取消。整板只換 RXR 子件，post-opt 的 setup／recovery 29→25，WNS／TNS −1.095／−16.874 ns。FFT→首字、LAST、release 事件腳為正。原固定 99 腳、ADC→DAC／TX／UDP／reset 守門相同。已沿用 routed 51 啟動增量放置。[單子件、OOC 取捨與 post-opt 守門](RX_BOARD_TIMING_REVIEW.md)

登錄 bank 事件版正式 placed 為 42 setup／recovery、32 hold／removal、0 pulse。Bank 事件、實寫使能、99 個 CE 與固定資料／reset 守門通過，原 `held_start` 無直達扇入。Serializer 仍有六個 setup 與兩個 hold 端點。本版已啟動一次增量繞線；另將 RAMB 讀出串接深度 8→2 的 serializer 候選獨立做整板 post-opt。[同階段比較、放置守門與兩條工作線](RX_BOARD_TIMING_REVIEW.md)

Bank 事件單獨版正式 routed 為 31 setup、18 recovery、0 hold／pulse，原九個 bank 違例縮至首字事件腳 −0.001 ns。12 個復鐘取消皆無授權發布及封包。合併兩項 producer 改動後通過逐拍與 027，整板 post-opt 25，serializer setup +1.809 ns。三個 CDC-12 代表來源更換，正唯讀核對實際 CLR 扇入。[繞線、功能及 CDC 差異](RX_BOARD_TIMING_REVIEW.md)

聯合版三個 CDC-12 的完整 CLR 扇入、LUT 與暫存器映射、六筆 max/min 及有效 XDC 都與參考相同。確認為代表來源換列，已沿用 routed 49 啟動增量放置。[CLR 回讀與放置計畫](RX_BOARD_TIMING_REVIEW.md)

聯合版 placed 為 35 setup／recovery、74 hold／removal、0 pulse。Serializer setup 全轉正，最差 +0.542 ns。實際三個 CLR 映射相同且已計時裕量無退步，正在增量繞線。另以 routed 49 完成 PFS 四個 CLR 的 28 條不可達邊緣記憶體試算，原約束與計入的真實解除均保留。[放置、繞線計畫與 PFS 證據](RX_BOARD_TIMING_REVIEW.md)

聯合版完成繞線，58 setup、18 recovery、0 hold／pulse。七個原 BRAM→serializer 負端點移除，兩顆串接，輸出 setup／hold +0.068／+0.074 ns。ADC→DAC 六個 decoder 8 負腳、23 個 RXR context→fence CE 及兩個讀使能退步，仍沿用 routed 38。實際 routed 三個 CDC-12 扇入與 XDC 同一，完成 12 案本版延遲停鐘取消，零發布／零封包。PFS 四腳末段 min/max 無共同窗口，其中 request PRE recovery −0.174 ns。RXR quiet 等值拆分五案逐拍相同，已進入單一 fence 修改的原生子件合成。[分群、邊緣與復鐘證據](RX_BOARD_TIMING_REVIEW.md)

Quiet 單一 fence 通過同批 027 與 AXI 取消。117 子件 post-opt 僅一個 DCP 改變，全板 setup／recovery 仍為 25，23 個 CE 最差 setup +1.247→+2.001 ns，hold 保持正值 +0.329 ns；固定 ADC→DAC／TX／UDP／reset、CDC 與 XDC 相同。已沿用同一 routed 49 donor 開始增量放置。另在兩個 routed 版本將 decoder 8 的六個負腳成對量測，setup 退步落在共享 `dina[58]` 末段，使用同一 MMCM 的同步 STA。[整板配對與放置守門](RX_BOARD_TIMING_REVIEW.md)

Quiet placed 36 setup／recovery、83 hold／removal、0 pulse。同階段 23 個 CE 最差 setup +0.165→+1.078 ns，99 CE、66 BRAM 分流與固定資料／reset 通過，CDC／XDC 相同。已啟動一次受控 route。獨立 PFS UDP 停鐘保持通過原生 14 案及 027 交易，整板 post-opt 的四個舊 CLR 路徑結構斷開、兩個 PRE 原有精確例外和 removal 保留，四筆 critical CDC-12 移除。PFS 以採用 routed 38 檢查放置，兩條工作各有獨立結果目錄。[兩條實體試驗與功能證據](RX_BOARD_TIMING_REVIEW.md)

Quiet 完整繞線為 89 setup、18 recovery、0 hold／pulse。23 個 context CE、serializer 與固定 ADC→DAC 通過。相對前版新增 58 個 setup 中有 54 個是 FFT→回覆 CE。以本版真實 fence 和量測延遲重播 12 案，零授權、零封包。新回覆暫存器候選的原生名目測試移除 68 個源至 CE 直達路徑，對應 D 與控制腳仍為正。027 兩格及 AXI 同拍取消通過。已啟動只改 RXR 子件的整板 post-opt。[逐腳、逐拍及整板比較](RX_BOARD_TIMING_REVIEW.md)

獨立 PFS 候選完成繞線，23 setup、14 recovery、零 hold／pulse。四個 ordinary／UDP CLR recovery 及對應 critical CDC-12 已消除，真正 UDP 本地解除為 +4.626／+0.676 ns。採用版 38 至候選的七個新增負端點皆為 RFDC→AGC setup。11 個保留來源 Q 的兩角比較顯示，至四個 CLR 暫存 Q 的條件延遲上界均下降。兩個既有 PRE 和 64 個固定 AGC 腳進入唯讀 max/min 配對。[正式繞線、脈寬及剩餘分群](RX_BOARD_TIMING_REVIEW.md)

回覆暫存器候選在實際整板單 RXR 子件 post-opt 消除 68 條 FFT→回覆 CE 路徑，CE 全源 setup +0.578→+3.254 ns。對應 D 的 68 個既有 post-opt hold 負腳相同。全板 setup／recovery 仍為 25，固定 ADC→DAC、TX、UDP／reset、CDC 及 XDC 相同。已沿用 Quiet 的 routed 49 donor 啟動增量放置。PFS 獨立配對完成，原兩個 PRE 的 RF removal 仍為正，真實 CTRL recovery 留在原檢查，AGC 64 腳的 setup 負腳 5→10。[整板與兩個 PRE 回讀](RX_BOARD_TIMING_REVIEW.md)

兩個剩餘 PFS PRE 的 CTRL recovery 已完成實際 LUT 邊緣分類。CTRL 狀態在配置生命期內只置位，原兩個負 recovery 均要求該 Q 下降。僅在記憶體限縮兩條 setup 檢查，全板 37→35，其他 398 筆邊緣、removal、hold、pulse 與逐項 CDC 均相同。另一個兩 PRE-only 候選通過 20 案、原生級間及 027 的 24,360 次實寫，現進入獨立整板 post-opt。RXR 增量放置完成重用準備與 Vivado place，正在從同一 placed DCP 回讀守門。[兩條實作支線](RX_BOARD_TIMING_REVIEW.md)

PFS PRE-only 整板在 opt 前命中既有第 5 位 startup 8.000 ns CDC 資料界線。啟動時脈接地已改變該弧的時序定義，方案留在子件與 027 層級。精確兩條 CTRL 下降例外的記憶體結果保留 8.000 ns 邊界，供後續獨立時序審查。[原約束及候選決策](RX_BOARD_TIMING_REVIEW.md)

回覆暫存器候選已完成同 donor 的 placed 比較。68 CE／68 D／四控制腳 max/min 皆正，FFT 直達回覆 CE 仍為零。全板 setup／recovery 36→38，hold／removal 83→64，pulse 仍零。66 個 BRAM 位置、固定 4,783 個 ADC→DAC 檢查、190 個 TX 檢查與 CDC／XDC 守門相合。已用同一份 placed DCP 啟動一次完整繞線。AGC 15 組雙版配對已確認 I 路 A[16]／A[1] 的共同段上限分別為 1,366／1,364 ps。[配對、物理守門與繞線計畫](RX_BOARD_TIMING_REVIEW.md)

回覆暫存器候選 routed 46 完成，28 setup、18 recovery、零 hold／pulse。Quiet 107 的 68 個回覆 CE 負端點全數退出。68 個 CE、68 個 D、四個控制腳、serializer、兩組 ADC→DAC 與固定 TX 均通過。固定 99 CE 全源有四個 cookie setup 負腳。全板新端點已分成 FFT 停止裁決、grant 擷取／退休、cookie 使能及一個 AGC 腳。Quiet 的 2,329 筆 CDC 與有效 XDC 相同。本版 DCP 注入 2,976／4,369 ps 的 12 案復鐘取消回歸均為零 grant／封包。採用版維持 routed 38。PFS 候選上的 A[1] 原路由移用因同網一個 LUT 實體腳不同而退出，已依實際 1.358 ns 全腳上限進行單支路試驗。[繞線分群、復鐘回歸及 A1 實體結果](RX_BOARD_TIMING_REVIEW.md)

2026-11-21 晚間離線續跑。A[1] 已實際改線，最差 setup 改善至 −0.012 ns，未達支路門檻。PFS 全板獨立候選 35 個 setup／recovery、零 hold／pulse，CDC 與有效 XDC 無逐項差異。RXR 同拍封包計數候選 10 案等價及 027 兩格掛載通過，已進入子模組名目時序量測。採用版為 routed 38。[晚間量測與收據](RX_BOARD_TIMING_REVIEW.md)

RXR 計數的 117 子件 post-opt 對照完成，實際只換 RXR。目標 `observed_sent`→cookie CE setup 改善 0.291 ns，62 個本地 D 回授有負 hold。固定六份守門、CDC、有效 XDC 相同，已啟動增量放置。四段 grant 比較在原生時序退步，停在該階段。[兩個候選終態與放置門檻](RX_BOARD_TIMING_REVIEW.md)

計數候選 placed 的 62 個本地負 hold 轉正，固定 ADC→DAC、TX 和 66 個 BRAM 守門通過。逐腳確認新五筆 setup 均從 FFT expected_symbol[2] 起算，該候選停在放置。兩路完整 payload 判定另在整板 post-opt 保留三筆 grant 各 +0.699 ns 改善，正在對帳三筆 CLR 代表來源。 [逐腳對帳與候選終態](RX_BOARD_TIMING_REVIEW.md) · [grant 審查包](RXR_GRANT_TIMING_REVIEW.md)

111 放置的三個 grant setup 改善至 +1.471／+1.530／+1.553 ns。FFT 到擷取控制的全源 setup 為 −0.029 ns，回覆 D 有三個本地負 hold。全板放置為 40 setup／recovery、105 hold／removal、0 pulse，候選先留在放置。112 的 64 個私有資料 CE 已在整板 post-opt 移除 FFT 的 max/min 路徑，六個控制腳保留，正在同 donor 放置。AGC 候選在保存的 027 ADC 刺激驗證多一拍與實際 feedback 的影響。[放置對照及後續守門](RX_BOARD_TIMING_REVIEW.md)

112 同 donor 放置回讀及逐腳對帳完成，兩個 FFT→資料 CE setup 移除，三個實際 FFT 控制 setup 仍為負。採用 012 routed 的 SID1 兩個 ADC raw CLR 確認來自兩條可達的 UDP 解除。新 SID1 來源保持候選通過 114 次重置、16 個原生封包及 587 個介面腳，已啟動整板 post-opt。AGC 027 已見實際 I/Q 差異，候選兩格完成後以其自身 raw 做 Host CRC 與 JPEG 驗收。[逐腳時序、原生掛載及資料證據](RX_BOARD_TIMING_REVIEW.md)

113 以 107 routed46 作功能比較基準，合併 payload 驗證、退休封包計數與私有寫入資料取樣。逐拍案例和 027 同批兩格通過，已啟動整板 post-opt。112 的 64 個板級資料 D 最差 setup／hold +2.221／+0.137 ns，CE 全接 VCC。SID1 獨立 post-opt 的遠端 PRE 仍為 −0.742／−0.625 ns，保留其功能成果與實體限制。[整合來源及兩個比較層級](RX_BOARD_TIMING_REVIEW.md)

113 只換 RXR，SID1 與 PFS 子 DCP 仍沿用 107。113 post-opt 的 reset／RF 本地／UDP 固定表相同，三個 CDC-12 的代表來源變化與 111 相同。PFS 獨立局部解除版的四個 recovery 與四個 critical CDC-12 維持獨立成果。現行啟動監督保留以 clock pin 發起的 8.000 ns datapath-only 邊界。PRE-only 把同一時序起點的 C 固定到地，無法以現模型直接保留此保證。採用 PRE-only 前須另有可計時的真實 launch arc 與同版的高脈寬／停止傳播證據。CTRL owner 兩個不可達下降沿的舊試算保留，等同一版的目標命中、映射 INIT／CE／reset 及完整 max/min／CDC 前後對照才可審核正式採用。[113 實際 CDC 差異](../results/ps_board_012_113_rxr_combined_board_readback_001/CDC_DELTA.json) · [PFS 診斷對照](../results/ps_board_012_37_pfs_surviving_pre_scope_trial_001/QA.json)

107／113 routed 的三個 CDC-12 CLR 已用兩份實際 DCP 逐腳回讀。Ordinary、UDP 與 DAC 三圖分別為 158／188／187 列，真值、拓撲、全部起點及前後兩個代表來源均保留。三筆 CDC 差異可歸為同一硬體的報表代表變化。Ordinary／UDP 的真實最差 recovery 由 −0.359／−0.578 變成 −0.428／−0.647 ns，限制來源由 `provider_event` 轉為 watchdog sticky bit 0。兩腳 removal 仍是 armed 的 +0.092／+0.110 ns。DAC CLR 的未計時代表路徑資料延遲也有變動，原例外及全部有效 XDC 保持。三個 CDC-12 的既有資格仍待處理。此結果支持將 PFS 的局部解除成果留作後續整合候選，保留真實解除與兩角實體檢查。[routed CLR 圖、原始 max/min 與 XDC](../results/ps_board_012_113_rxr_combined_routed_cdc_001/QA.json)
