# Shared RX no-data：內部資料流觀察補件（方案／可行性，未執行）

狀態：**PLAN_ONLY — CURRENT_IMAGE_PROBES_NOT_QUALIFIED**。承接同目錄 `REPORT.md` 第 2–4 節及 `RX73_POWERON_UPDATE.md`；不改寫原始 live receipts。本輪 TX、板端命令、RTL／BOOT／implementation／部署均為 0。shared no-data 根因仍 **UNKNOWN**。

## 新現場事實與已知界線

操作者於 2026-10-15 事後更正：當日 MP4 Chunk 0（15:51）與其後 canonical RX7.2x（16:07）使用 **30 dB 衰減器取代原本 20 dB**，標稱 conducted 總衰減是 30 dB，不是原報告當時記載的 20 dB；兩次 0-byte 結果本身不變。這是操作者回報的接線事實，未重新量測 RX 接點功率。多出的標稱 10 dB 路徑衰減使 PSS 前端訊號不足成為具體候選，但不能由 0 bytes 證明 PSS miss，也不能宣稱回到 20 dB 後必然恢復。原 20 dB fixture 的當日 live 驗證仍是 **NOT_RUN**。

最新離線查核已確認兩筆失敗 run 的 SSB source/actual SHA 均為 `2620454e33e4bc7fc84206564de696a17b197119245b6c4776cb0fe869f74175`，`ssb_sync=10392`，SSB LBM 長度讀回 `0x0006007E` PASS；先前 RX8 成功筆使用同一 SSB SHA，但屬前一 boot session。這些只驗證 Host source／配置／長度，沒有量到實際 PSS 輸入或事件。先前 13 筆 route／Stream Manager 配置讀回相符；讀到的是配置，不是 accepted beats。MP4 失敗後 RFDC tile power-up／PLL lock 為 1，仍不證明 ADC I/Q 訊號品質。上述查核不在本補件重做。

## 現行映像的 probe 可行性

現行 successor BOOT SHA `94f36a5a2841d911beb41ef7e97997624141bd61d2c8c33bcf7e1c4b3b44f906` 的封存鏈是 routed DCP `7ecb6a396a73c3edf1098218d20b0f962180818712c3a9154e7b59fb799bb2d9` → canonical BIT `b711343faf0e52acd621299e94734a09645497594d38d476a3f6d23329435c10` → BOOT；詳 `reports/rx6_ptrs_fixed_profile_bit_xsa_artifact_generation_001/REPORT.md` 與 `reports/rx6_ptrs_fixed_profile_boot_compatibility_and_packaging_001/REPORT.md`。Active BOOT 身分仍依操作者 session 聲明，不是本補件的新板端量測。

- 封存 `SSB_TOP_v2_wrp.vhd` 的 `ila_SSB` instance，以及 `stream_manager_top.v` 的 UDP/RX ILA instances 均為註解。`packet_sync.vhd` 只有 `ila_SSB` component declaration，沒有 instance。IP 目錄內有 ILA 產物，不等於設計已接線。
- successor tree 沒有 `.ltx`；封存 XSA 包含 HWH/BIT，沒有 probe map。這不足以單獨證明 BIT 內絕無 debug core，但**沒有可依其名稱、時脈、probe 寬度和 BIT 身分操作的合格 capture 入口**。
- 對上述 hash 對應 routed DCP 做一次唯讀 Vivado `open_checkpoint`／`get_debug_cores` 查詢，在 `open_checkpoint` 遇到 `sd_fec@2018.04` license unavailable 而停止；沒有執行 synthesis、implementation、ECO、`write_*` 或連板。故不能聲稱已從 routed netlist 確認 core 數量為 0。

結論：**不得在目前映像上宣稱可直接執行 PSS／packet_sync／OFDM 內部 ILA capture**。下面是下一個診斷映像所需的最小觀察規格，非本輪實作命令。

## 實際 source／BD 邊界與最小訊號

以下階層是封存 `design_1.bd`、generated wrapper 與 RTL 的**來源階層**；實作後 net 名稱是否保留須由新的 build/probe map 驗證。`rx_blocks/s01_axis_aclk` 連 `MTS_Block/adc_clk`，routed clock 為 `clk_out2_design_1_clk_wiz_0_0`（4.069 ns，名義 245.76 MHz）；這是 PL 擷取時脈，不等於 RX8 的 61.44 MS/s effective complex sample rate。`rx_blocks/Res` 是此鏈的 RX reset；RX enable 的 ADC-domain 標記可取 `rx_blocks/enable_recv/sync_0/dest_out`（來自 GPIO bit 6）。

| 邊界 | 最小 source-level probe／語義 | clock／reset／ready 注意 |
|---|---|---|
| RFDC 後 | `design_1_i/usp_rf_data_converter_0/m20_axis`（I）與 `m21_axis`（Q）至 `rx_blocks/s00_axis`／`s01_axis`：兩 lane `tvalid`、`tready`、`tdata[31:0]` 中 I0/I1、Q0/Q1 各 16 bit，少量樣本及變化/零值統計。AGC source 明列 `[15:0]` 與 `[31:16]` 的 I/Q 對應。 | ADC clock；同時取 `rx_blocks/Res`、RX-enable 同步值。AGC source 的 RFDC-facing `s00/s01_axis_tready` 未見驅動賦值，**不得單靠該 ready 計算可靠 accepted beats**；probe 它以查實際電平，並以 PSS 實際輸入為主要判讀點。 |
| PSS 實際輸入 | `rx_blocks/SSB_TOP_v3_0/U0/b0:SSB_TOP_v3` 內 BW_LOW 選擇後的 `b0_dataOut_re2`、`b0_dataOut_im2`（各 16 bit）、`b0_validOut2`；另取 `SSB_TOP_v3_0/s00_axis`／`s01_axis` 的輸入 valid/data，分辨 filter→SSB 與內部 x8 路徑。 | 同 ADC clock／RX reset。SSB wrapper 的 `s00/s01_axis_tready='1'`，PSS detector 本身使用 `b0_validOut2`，BW_LOW 下 valid 可稀疏；不能拿時脈週期數當樣本數。 |
| PSS detector／事件 | `SSB_TOP_v3_0/psscellidValidOut`、`pssenergyValidOut` 與 `pssenergyOut`；內部已有 `b1_TH_ValidOut`、`b1_TH_out`、`PSS_DETECTION_TOP/b3_PSS0_out`、`b2_data_out2`、`b3_TH0_out`、`b3_PSS0_valid`。`pssenergyValidOut` 是送給 `packet_sync.syncIn` 的事件，前者由 cell-ID valid 與 threshold valid 同時成立產生。 | 同 ADC clock。`pssenergyOut` 源自 `dataOut_TH`，是現有 threshold-related 值，**不可當 ADC 功率**。`b3_PSS0_out` 與 `b2_data_out2` 是相關值與門檻，須依其 pipeline 對齊及 valid 解讀；`b3_TH0_out` 是比較器候選窗口的**結束脈衝**，不是每次原始超門檻比較。若需逐次超門檻證據，須取 `PSS_TH_COMPARE` 內部 `b1_exceed`／`b1_exceed_bit` 並核對延遲。不新增任意通過門檻或虛構 status register。 |
| packet_sync → gate | `SSB_TOP_v3_0/U0/b1:packet_sync` 的 `syncIn`、`syncOut`、`b0_validOut`、`m00/m01_axis_tvalid`／`tlast`，以及 `SSB_TOP_v3_0/m00/m01_axis` 的 `tready`；再取 `rx_blocks/enable_recv/Res` 與 switch `S00/S01_AXIS_tvalid`。 | 同 ADC clock。`packet_sync` 目前不使用其 `m*_axis_tready` 作 backpressure；記錄輸出 valid 與下游 ready/accepted **分開**，不能把 valid 自動算成已交付。priming 時 RX gate=0，即使上游有 PSS 事件，也不當 measured data。 |
| OFDM → M08/M09 | `rx_blocks/OFDM_demod_TOP_v3_wr_0` 的 `s00/s01_axis_tvalid` 與 `m00/m01_axis_tvalid/tdata/tlast/tready`；`rx_blocks/axis_interconnect_0` 的 `S02/S03_AXIS` 與 `M08/M09_AXIS` 同時取 valid、ready、last、少量 data。 | 同 ADC clock／RX reset；RX7.2x 由 S02/S03 直選 M08/M09。OFDM wrapper 的 output valid 由 `b1_validOut` 產生，source 不使用 output ready 來停住運算；下游實際 `valid && ready` 另計。 |
| 共用 export／Stream Manager | `rx_blocks/axis_combiner_0/M_AXIS` → `rx_controlled_buffer_0/S00_AXIS`／`M00_AXIS` → `stream_manager_0/S01_RF_AXIS`（valid、ready、last、少量 data）；再取 Stream Manager `rx2udp_*`、`M00_UDP_AXIS`（valid、ready、last）及 RX completion。 | buffer／Stream RF 側使用 `MTS_Block/dac_clk`；`rx2udp`／fragmenter 為 `udp_aclk`（`udp_stack_0/phy_tx_clk`）。分時脈域計數與取樣；不能把不同域的 cycle index 拼成同一時間軸。buffer source 的 S00 ready 固定 1，仍應分辨其輸入 valid、內部 FIFO 與後端 accepted beats。 |

相關 source：`source_overlay_v14_rx6_atomic/fpga/IP_REPO/5G_TESTBED/SSB_v3_5G_IP/src/{SSB_TOP_v2_wrp.vhd,SSB_TOP_v3.vhd,PSS_DETECTION_TOP.vhd,packet_sync.vhd}`；`.../OFDM_DEMOD_V3_5G_IP/src/OFDM_demod_TOP_v3_wrp.vhd`；`.../automatic_gain_control/src/automatic_gain_control_v1_0.v`；`.../rx_controlled_buffer_1_0/hdl/rx_controlled_buffer_v1_0.v`；`.../stream_manager_1_0/hdl/stream_manager_top.v`。BD 在封存 project 的 `*.srcs/sources_1/bd/design_1/design_1.bd`。既有 `REPORT.md` 第 3 節已說明目前 AXI `readReg` 沒有 PSS hit、sync count、OFDM/M08 accepted-beat 或 FIFO occupancy 讀回；不能用那 13 筆配置值替代上表。

## 下一次診斷所需的最小 capture 契約（尚待獨立授權與實作）

1. **先建立可靠時窗，再判 0 次事件。** 在 ADC、RF/DAC、UDP 三個 domain 各有不受普通 RX cleanup reset 清除的時脈 heartbeat、reset-observed、window-open/close 標記和各邊界 valid/`valid && ready` 計數。至少涵蓋 RX-disabled priming、enableRX 後 measured TX，以及現有約 200 ms RX receive timeout，直到 cleanup 前；計數器／first-event latch 需在 cleanup 後仍可唯讀取出，或在 cleanup 前先原子凍結並保存。若時脈未跳、reset 未釋放或窗口未完整覆蓋，判 **OBSERVATION_INVALID**，不是「PSS=0」。
2. **事件無關的取樣。** I/Q 只保存各階段首筆、末筆與稀疏時窗樣本／零值和峰值等原始尺度摘要；可選短 ILA trace 由預先 arm 的時窗／RX-enable 邊緣或獨立 timer 觸發。**不能只以 PSS hit 或 RX valid 觸發**。1024-depth ILA 在 245.76 MHz 僅約 4.17 µs，不能取代跨約 200 ms 的 clocked counters。threshold/energy 指標只描述觀察值，不設新 pass 門檻。
3. **保留兩段 TX 的歸屬。** 以 ADC-domain 同步後 RX-enable=0／1 分開計 priming 與 measured；另在 RF/UDP 域保存既有 TX trigger／TX data-start 與 RX trigger、Host PCAP 時刻。priming 雖 RX disabled，PSS 前端可能仍看得到樣本／事件。若沒有 transaction-local sample ID 或跨域共同 timestamp，只能作 phase/window 歸屬，不能宣稱每個 I/Q 樣本精確對應哪個 TX reservation。
4. **單筆判別。** clock/reset/window 完整且 PSS 實際輸入 valid=0：`PRE_PSS_INPUT_NOT_DELIVERED`。有 valid／I/Q，既有 PSS0 比較鏈未見候選窗口或 cell-ID event：`PSS_EVENT_NOT_OBSERVED_WITH_INPUT`；30 dB／RF 品質是可能原因，不能逕判 detector 故障。已有比較器候選窗口結束脈衝或 cell-ID valid，卻無送往 packet_sync 的 `pssenergyValidOut`，才定位到 `PSS_EVENT_PIPELINE_BOUNDARY`，但須依 source pipeline 延遲及 threshold-valid 同時檢查。已有 `pssenergyValidOut` 但 `syncIn`／packet_sync 輸出 valid 不符：`PACKET_SYNC_BOUNDARY`；packet_sync 有輸出而 OFDM 無輸出：`OFDM_OR_ENABLE_GATE_BOUNDARY`；OFDM 有輸出但 M08/M09 無 accepted beats：`SWITCH_OR_BACKPRESSURE_BOUNDARY`；M08/M09 有 accepted beats 但 Stream/UDP 無輸出：`SHARED_EXPORT_BOUNDARY`。若只見非零或噪聲樣本，卻沒有可判 SSB 是否可辨的相關值／門檻證據，記 `INPUT_PRESENT_QUALITY_UNKNOWN`，不強行歸類。
5. **流程差異須先審核。** 現有 runner timeout 後即 cleanup，RX reset 會清普通 datapath 狀態；若診斷 latch 不能獨立保留，必須另提「cleanup 前 freeze／read」的最小 acquisition 變更、身份、觀察負載與額度，不能在原 live 入口暗加 read、sleep、reset 或 retry。新 probe 需與新 BIT／BOOT／`.ltx` 同版 SHA 封存、完成 timing/clock/CDC 檢查與離線窗口測試後，才可能提案單次 RF。此處沒有啟動上述工作。

**可行性結論：**封存 BD/RTL 已提供所需訊號的來源階層，但目前 BOOT 無可確認的、可操作的 probe map；既有 readReg 也不暴露這些流量。下一次若進行同契約實驗，須先核對並記錄 **20 dB** conducted fixture；若要在 no-data 時定位內部邊界，則需另外授權最小診斷映像／觀察器設計。這兩項本輪均未執行，本補件到此停止。
