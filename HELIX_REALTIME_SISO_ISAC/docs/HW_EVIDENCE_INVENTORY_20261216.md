# P3PDUA_A2 實作與 XSim 證據盤點

2026-12-16 · 供論文引用 · 依本機留存檔案核對

**建置身分。** 12/15 最後一份 A2 寫卡收據的 BOOT 為 `9a90142c…`。對應的全晶片實作在 `results/rx_tracking_a2_impl_001/route_001/`，使用 `link_002/a2_linked.dcp`，12/09 完成繞線，12/10 由同一份 routed DCP 寫出 bitstream 並封裝。Vivado 2022.2 Build 3671981，頂層 `design_1_wrapper`，器件 `xczu48dr-fsvg1517-2-e`。此結論截至存檔的寫卡回讀和後續收據複本，沒有查驗卡片現況或讀取 FPGA。

**論文可引用的範圍。** 全晶片數字取自 routed 報告。所有使用者指定的 timing constraints 達標，仍有兩個未指定 output delay 的埠及既有 CDC Critical。DRC 有摘要，功耗未確認。三組 XSim 是功能模擬，分別說明 A2 邊界行為、AGC 修正與舊版 TX 反例。無法由這些測試推論 OTA 缺 IQ 已消除。

## 路徑與判讀方式

下列前綴可逐層展開。時間為檔案 mtime，Asia/Taipei（UTC+8），精確至秒。行號從 1 起算。表內「是」包含同次實作及其輸出物，重開、封裝、祖先設計和模擬另標示。SHA 均為 SHA-256。

```text
B = /home/lab609/HELIX_Project_My_Develope
H = B/HELIX_REALTIME_SISO_ISAC
R = H/results
K = R/p3_card_a2_ota_20261215_001
A = R/rx_tracking_a2_impl_001
L = A/link_002
D = A/route_001
G = R/p3pduA_agc_fix_001
Q = R/p3pdu_build_001
T = R/p3pd_tx64_trace_002
V = R/p3pd_ups_trace_002
I = B/research/HELIX_RX72_IDLE_VALID_BOOT_CANDIDATE_BUILD_001
J = B/research/HELIX_RX72_IDLE_VALID_UNCACHED_BUILD_001
E = B/research/HELIX_RX72_PSS_RESET_UNCACHED_BUILD_001
P = B/research/HELIX_P3_INTEGRATED_BUILD_20261110_001
X = I/candidate/project/HELIX_exact4900_bwlow_rx6_atomic_candidate_016
```

## 證據表

| 證據項目 | 路徑 | 和 A2 bitstream 是否同一次建置 | 可用的數字 |
|---|---|---|---|
| **寫卡與回讀** | `K/put_K1.json` · 2026-12-15 19:54:25<br>`K/put.json` · 2026-12-15 19:54:23 | 同一 BOOT，後續寫卡 | K1 第 2–8 行，P3PDUA_A2、O_DIRECT、PASS、UUID 15FA-1B2F、12 檔。put 的 readback、files.BOOT.bin、K1 的 boot_sha256 和下列封裝檔 SHA 相同。 |
| 實驗收據複本 | `R/p3_lab_20261215_P3PDUA_A2_boot1/K1_COPY.json` · 2026-12-15 19:56:40<br>`R/p3_lab_20261215_P3PDUA_A2_boot2/K1_COPY.json` · 2026-12-15 22:04:09 | 同一 K1 的複本 | 兩場各自的 put_K1.json 與來源 SHA 均為 `09b701de25d250e89008590d51162c1b1c1c735d7b83326a492fab2f2caad24e`。複製收據不代表再次讀卡。 |
| 封裝與映像 | `D/BOOT_P3PDUA_A2.bin` · 2026-12-10 14:49:45<br>`D/BOOT_MANIFEST.json` · 2026-12-10 14:49:46<br>`D/a2_package.stdout` · 2026-12-10 14:50:18 | 是，離線封裝 | BOOT SHA `9a90142c7508421fd3fbf2b5a42f2da285143cf96422ce1e0c4b382a0fdd9334`。Bootgen v2022.2.0 成功。manifest 的 artifacts 共 18 項逐檔重算相符，封裝狀態 PACKAGED_OFFLINE。 |
| PL 分區 | `D/a2.bif` · 2026-12-10 14:49:44<br>`D/BOOT_P3PDUA_A2.read.log` · 2026-12-10 14:49:46<br>`H/src/rtl/rx_tracking/a2_package.py` · 2026-12-09 23:15:14 | 是，另列封裝程式供查法 | BIF 第 5 行指定 D/a2.bit。read.log 第 81–93 行 PL offset 0x0000ed70、length 0x00835e3b，單位均為 32-bit word。從存檔 BOOT 分區表讀出 34437356 bytes，SHA `6ebd03d31874ecbc8a905243f974fd46645698496dacba1aacfd6da53edad325`。逐 4 bytes 反轉位元組順序後，與去標頭的 bit payload 全數相符（程式第 108–122 行）。manifest 記錄相對 P3PDUA 僅 PL 不同。 |
| Bitstream 與探針 | `D/a2.bit` · 2026-12-10 01:17:06<br>`D/a2.ltx` · 2026-12-10 01:16:26<br>`D/a2_bit.log` · 2026-12-10 01:17:07 | 是，由同一 routed DCP 產生 | bit 檔 SHA `137a9254ff8587b390a64c19a25e5271611b84066246054e1eec20207a0e137c`。標頭 2026/12/10 01:17:06、Version=2022.2。log 第 17、76–78、264 行從 a2_routed.dcp 寫出探針和 bit，write_bitstream 成功。 |
| **Routed DCP** | `D/a2_routed.dcp` · 2026-12-09 23:46:09<br>`D/ROUTE.json` · 2026-12-10 00:01:52<br>`D/a2_route.log` · 2026-12-09 23:47:46 | 是，attempt 1 | SHA `042bd937b4a8827c840ef09e350263105d4151bb63af60515d95244a9343cbad`。ROUTE.candidate_sha256、重開與最終 CDC 收據、BOOT manifest 相符。route log 第 690、908、1195–1214 行，ExtraTimingOpt、NoTimingRelaxation，route_design 成功後先寫 DCP，再輸出時序與資源。 |
| 增量實作輸入 | `D/ROUTE_INPUTS.tsv` · 2026-12-09 23:25:46<br>`L/a2_linked.dcp` · 2026-12-09 23:25:38<br>`G/p3pdua_routed.dcp` · 2026-12-04 00:15:19 | A2 linked 為直接輸入，P3PDUA 為舊參考 | a2_route.log 第 47、434 行。linked SHA `176765a18a910fcd3ac25acf5bcaa54186b2f49a1c73a7af5778ade4654e1fa4`，incremental reference SHA `8482b8f5a6d29fe92a503cf83c4ceac746dba737d428e4e609a9aced93c34cfb`。輸入表與實檔逐項相符。 |
| 連結與替換 | `L/a2_link.log` · 2026-12-09 23:25:39<br>`L/LINK_INPUTS.tsv` · 2026-12-09 23:16:22<br>`Q/p3p_linked.dcp` · 2026-12-03 07:50:37<br>`G/design_1_automatic_gain_contr_0_0.dcp` · 2026-12-03 23:34:40<br>`A/board/design_1_SSB_TOP_v3_0_0.dcp` · 2026-12-09 23:07:46 | A2 link，沿用父版與 AGC 子模組 | log 第 63、131、197、468–475 行。依序開啟 P3PDU linked、置換 AGC 與 SSB、寫出 A2 linked。三項輸入 SHA 均符合 TSV 和 BOOT manifest，依序為 `b79cef0a8db2d145696127d169d1b4f71388d76f230a64286a160c9554797af7`、`1454c5cfc47e2ef188c08f040b9ac826dbafaeeb30f495cdae918b9476697bbf`、`3e16caa395700e95513303d34df8e2ee637b395eb96ddb168e199ac0d3f60480`。 |
| 連結邊界與探針 | `L/TAPS.tsv` · 2026-12-09 23:22:43<br>`L/PARENT_BOUNDARY.tsv` · 2026-12-09 23:22:43<br>`L/debug/INPUT_PROBES.tsv` · 2026-12-09 23:24:23 | 是，連結產物 | 三檔均符合 BOOT_MANIFEST 的 SHA。依 H/src/rtl/rx_tracking/a2_package.py 第 128–131 行定位，採用 link_002 的 TAPS.tsv。 |
| SSB 獨立合成 | `A/board/a2_ooc.log` · 2026-12-09 23:07:47<br>`A/board/OOC_RECEIPT.json` · 2026-12-09 23:07:48<br>`A/board/ssb_util.rpt` · 2026-12-09 23:07:41 | A2 子模組輸入 | log 第 49 行 out_of_context。OOC_RECEIPT 的 child_dcp_sha256 對應上述 SSB，qualified_functional_checkpoint_sha256 對應 CHECKPOINT1_REVISED。此處的局部報告不能代表全晶片。 |
| 批次流程來源 | `H/src/rtl/rx_tracking/a2_ooc.tcl` · 2026-12-09 17:32:26<br>`H/src/rtl/rx_tracking/a2_link.tcl` · 2026-12-09 23:15:05<br>`H/src/rtl/rx_tracking/a2_route.tcl` · 2026-12-10 00:00:24<br>`H/src/rtl/rx_tracking/a2_bit.tcl` · 2026-12-09 19:50:28 | 相應 log 第 7–8 行指定的路徑 | 以各次 log 中實際執行的 Tcl 為準。A2 自 OOC、link 至 route、bit 使用 batch 流程，未找到 A2 專屬 .xpr 或 impl_1。 |
| 中止點與後續覆核 | `A/implementation_background_001/STAGES.jsonl` · 2026-12-09 23:47:50<br>`A/implementation_background_001/IMPLEMENTATION_RESULT.json` · 2026-12-09 23:47:50<br>`D/post_001/POST_RESULT.json` · 2026-12-10 00:11:34<br>`D/post_002/CDC_REVIEW.json` · 2026-12-10 01:13:11<br>`D/post_002/PACKAGE_PRECHECK.json` · 2026-12-10 01:18:35<br>`A/REPLAY_LENGTHS.json` · 2026-12-10 14:49:36 | 同一 DCP，分階段覆核 | a2_route.log 第 1241–1251 行於 CDC 路徑查詢報 Common 17-161，背景流程 STOPPED。post_001 重開時序一致、CDC 待審。post_002 第 2–24、558–559 行依 xpm_bus_skew_20261210 通過。早期 PACKAGE_PRECHECK 尚缺長回歸，最終 REPLAY_LENGTHS 的 N=1、2、16、64 PASS，封裝雜湊指向該收據及 post_002 的 CDC_REVIEW。 |
| **全晶片資源** | `D/util.rpt` · 2026-12-09 23:46:35 | 是，Routed | 第 3–10 行工具、器件及狀態。第 36、42–43、109、115、126 行，依序列 Used / Available（Util%）。<br>CLB LUTs **77604 / 425280（18.25%）**<br>Register as Flip Flop **116989 / 850560（13.75%）**，Latch 0<br>Block RAM Tile **859 / 1080（79.54%）**<br>URAM **2 / 80（2.50%）**<br>DSPs **947 / 4272（22.17%）**<br>本次檔案 SHA `a14922c9b305cea5f62dfbbacadf101c4164305ceab149ff40e1ad1330e6b247` |
| SSB 階層資源 | `D/ssb_util.rpt` · 2026-12-09 23:46:36 | 是，整體實作中的 SSB 階層 | 第 6、36、42、106、111、122 行，SSB_TOP_v3_0 全階層。LUT 8642（2.03%）、FF 14066（1.65%）、BRAM Tile 30（2.78%）、URAM 0（0.00%）、DSP 228（5.34%）。百分比以器件為分母，已計入全晶片，不能當作 tracker 單體成本。 |
| **全晶片時序** | `D/route_timing.rpt` · 2026-12-09 23:46:33 | 是，min_max | 第 134–143 行，**WNS 0.045 ns、WHS 0.008 ns、TNS 0.000 ns**，THS 0.000 ns。setup 0 / 491908、hold 0 / 490679 端點失敗。WPWS 0.129 ns，TPWS 0.000 ns。第 51–56、92–98 行，no_clock 0、unconstrained_internal_endpoints 0、no_output_delay 2（HIGH）。<br>本次檔案 SHA `c27f950156d42d974d6a8310812eb90e32ad6a940d3199e459dbe41aed53a3bb` |
| 最差路徑 | `D/worst_setup.rpt` · 2026-12-09 23:47:45<br>`D/worst_hold.rpt` · 2026-12-09 23:47:46 | 是 | 兩檔第 10、28–29 行。clk_out2 → clk_out1 setup 0.045 ns，clk_out2 → clk_out2 hold 0.008 ns。完整時脈名稱見下方。 |
| 重開驗證 | `D/post_001/a2_route_post.log` · 2026-12-10 00:05:11<br>`D/post_001/route_timing_reopen.rpt` · 2026-12-10 00:05:07 | 同一 DCP，另一次報告 | log 第 32、99–103 行。兩版時序報告第 140–173 行相同，包含 WNS、WHS、TNS 與 Clock Summary。 |
| 繞線與重用 | `D/route_status.rpt` · 2026-12-09 23:46:34<br>`D/reuse.rpt` · 2026-12-09 23:46:39 | 是 | route_status 第 8–10 行，routable nets 214686，fully routed nets 214686，routing errors 0。reuse 為 incremental reuse report。 |
| CDC 與例外 | `D/cdc.rpt` · 2026-12-09 23:46:46<br>`D/tx_to_rx_cdc.rpt` · 2026-12-09 23:46:47<br>`D/bus_skew.rpt` · 2026-12-09 23:47:05<br>`D/exceptions.rpt` · 2026-12-09 23:47:27 | 是 | a2_route.log 第 1215–1234 行。cdc.rpt 第 15–22 行含 CDC-1 Critical 1、CDC-10 Critical 2。post_002 核對未新增 Critical、既有端點嚴重度未升高、bus skew 通過。TX-valid 第一級採 XPM false path，第二、三級檢查 setup/hold。 |
| 重開後的 CDC 與例外 | `D/post_001/candidate_cdc.log` · 2026-12-10 00:11:31<br>`D/post_001/cdc_compare.rpt` · 2026-12-10 00:10:36<br>`D/post_001/exception_probe/probe.log` · 2026-12-10 00:20:31<br>`D/post_001/exception_probe/candidate_ignored.rpt` · 2026-12-10 00:15:22<br>`D/post_001/exception_probe/candidate_lanes.rpt` · 2026-12-10 00:17:08 | 同一 DCP，另一次報告 | candidate_cdc.log 第 20、88 行與 probe.log 第 68 行。post_002/CDC_REVIEW.json 第 7–14 行記錄額外 max-delay 被既有 false path 蓋過，採 bus skew 與有計時的兩級判定。 |
| 父版對照 | `D/post_001/exception_probe/parent_ignored.rpt` · 2026-12-10 00:20:30<br>`D/post_001/exception_probe/parent_lanes.rpt` · 2026-12-10 00:20:30 | 否，P3PDUA | probe.log 第 136 行重開的是 G/p3pdua_routed.dcp。 |
| DRC | 未找到獨立 .rpt。見 `D/a2_bit.log` · 2026-12-10 01:17:07 | 是，bit 寫出前的內建檢查 | 第 81、251–252 行，**0 Errors、161 Warnings、4 Advisories**。a2_route.log 第 106、913 行亦有 0 Errors。無法由摘要列出完整違規項目。 |
| 功耗 | `D/` 遞迴未找到 power report | 未確認 | 沒有可引用的 W 數。a2_route.log 第 357 行為 BRAM 功耗最佳化訊息。 |
| 時脈 `RFADC0_CLK` | `D/route_timing.rpt` 第 153 行 | 是，Clock Summary | 10.000 ns · **100.000 MHz** |
| 時脈 `RFADC1_CLK` | `D/route_timing.rpt` 第 154 行 | 是，Clock Summary | 10.000 ns · **100.000 MHz** |
| 時脈 `RFADC2_CLK` | `D/route_timing.rpt` 第 155 行 | 是，Clock Summary | 32.552 ns · **30.720 MHz** |
| 時脈 `RFADC3_CLK` | `D/route_timing.rpt` 第 156 行 | 是，Clock Summary | 10.000 ns · **100.000 MHz** |
| 時脈 `RFDAC0_CLK` | `D/route_timing.rpt` 第 157 行 | 是，Clock Summary | 16.276 ns · **61.440 MHz** |
| 時脈 `RFDAC1_CLK` | `D/route_timing.rpt` 第 158 行 | 是，Clock Summary | 10.000 ns · **100.000 MHz** |
| 時脈 `RFDAC2_CLK` | `D/route_timing.rpt` 第 159 行 | 是，Clock Summary | 10.000 ns · **100.000 MHz** |
| 時脈 `RFDAC3_CLK` | `D/route_timing.rpt` 第 160 行 | 是，Clock Summary | 10.000 ns · **100.000 MHz** |
| 時脈 `clk_pl_0` | `D/route_timing.rpt` 第 161 行 | 是，Clock Summary | 10.000 ns · **100.000 MHz** |
| 時脈 `clk_pl_1` | `D/route_timing.rpt` 第 162 行 | 是，Clock Summary | 8.000 ns · **125.000 MHz** |
| 時脈 `dbg_hub/inst/BSCANID.u_xsdbm_id/SWITCH_N_EXT_BSCAN.bscan_inst/SERIES7_BSCAN.bscan_inst/INTERNAL_TCK` | `D/route_timing.rpt` 第 163 行 | 是，Clock Summary | 50.000 ns · **20.000 MHz** |
| 時脈 `pl_clk_122m88` | `D/route_timing.rpt` 第 164 行 | 是，Clock Summary | 8.138 ns · **122.880 MHz** |
| 時脈 `clk_out1_design_1_clk_wiz_0_0` | `D/route_timing.rpt` 第 165 行 | 是，Clock Summary | 4.069 ns · **245.761 MHz** |
| 時脈 `clk_out2_design_1_clk_wiz_0_0` | `D/route_timing.rpt` 第 166 行 | 是，Clock Summary | 4.069 ns · **245.761 MHz** |
| 時脈 `clk_out3_design_1_clk_wiz_0_0` | `D/route_timing.rpt` 第 167 行 | 是，Clock Summary | 1.628 ns · **614.402 MHz** |
| 時脈 `user_mgt_si570_sysclk` | `D/route_timing.rpt` 第 168 行 | 是，Clock Summary | 6.400 ns · **156.250 MHz** |
| 時脈 `qpll0outclk_out[0]` | `D/route_timing.rpt` 第 169 行 | 是，Clock Summary | 0.194 ns · **5156.250 MHz** |
| 時脈 `rxoutclk_out[0]` | `D/route_timing.rpt` 第 170 行 | 是，Clock Summary | 6.400 ns · **156.250 MHz** |
| 時脈 `txoutclk_out[0]` | `D/route_timing.rpt` 第 171 行 | 是，Clock Summary | 6.400 ns · **156.250 MHz** |
| 時脈 `txoutclkpcs_out[0]` | `D/route_timing.rpt` 第 172 行 | 是，Clock Summary | 6.206 ns · **161.133 MHz** |
| 時脈 `qpll0outrefclk_out[0]` | `D/route_timing.rpt` 第 173 行 | 是，Clock Summary | 6.400 ns · **156.250 MHz** |
| **祖先專案與頂層 BD** | `X/HELIX_exact4900_bwlow_rx6_atomic_candidate_016.xpr` · 2026-10-28 15:36:43<br>`X/HELIX_exact4900_bwlow_rx6_atomic_candidate_016.srcs/sources_1/bd/design_1/design_1.bd` · 2026-10-20 06:20:27<br>`X/HELIX_exact4900_bwlow_rx6_atomic_candidate_016.runs/synth_1/design_1_wrapper.dcp` · 2026-10-28 15:36:39 | 否，祖先 synth_1 | XPR 第 97 行引用 design_1.bd。I/inspect_link.tcl 第 1–4、15 行指定此專案、synth_1 和診斷 DCP。BD 現存 SHA `f025b36fa64a2ec57952030466cf2e208cc3b838e2a96d8c5eb4b89513115d64`，僅供辨認祖先架構。 |
| 子設計與匯出圖 | `X/HELIX_exact4900_bwlow_rx6_atomic_candidate_016.gen/sources_1/bd/design_1/ip/design_1_axi_smc_0/bd_0/bd_afc3.bd` · 2026-10-20 06:20:26 | 否，SmartConnect 內部 BD | A 下未找到 .bd，A 與 X 下未找到對應 BD 匯出圖（PDF、SVG、PNG、JPG、JPEG、EPS）。無法確認另存他處的圖。 |
| 祖先 DCP 鏈 1 | `I/logs/inspect_link.log` · 2026-10-28 15:40:10<br>`I/synthesis_002/candidate_synth_link_diagnostic.dcp` · 2026-10-28 15:40:08<br>`I/logs/resume_synthesis_link.log` · 2026-10-28 15:43:57<br>`I/synthesis_link_resume_001/candidate_synth_functional.dcp` · 2026-10-28 15:43:42 | 否，祖先 | inspect_link.log 第 10、19、458–464 行，resume_synthesis_link.log 第 64、120 行。從 synth_1 診斷檔接續連結。 |
| 祖先 DCP 鏈 2 | `J/logs/bind_ooc.log` · 2026-10-28 21:55:32<br>`J/build/linked_fixed_ofdm.dcp` · 2026-10-28 21:55:29<br>`E/bind_pss.log` · 2026-10-29 17:01:43<br>`E/build/linked_fixed_ofdm.dcp` · 2026-10-29 17:01:39 | 否，祖先 | 依次見 bind_ooc.log 第 62、183 行及 bind_pss.log 第 59、178 行。兩份同名 DCP 位於不同建置目錄。 |
| 祖先 DCP 鏈 3 | `P/logs/link_candidate_003.log` · 2026-11-10 18:24:43<br>`P/logs/link_candidate_004.log` · 2026-11-10 18:27:08<br>`P/logs/finalize_constraints_003.log` · 2026-11-10 18:35:51<br>`P/build/linked_p3_final.dcp` · 2026-11-10 18:35:27<br>`Q/link.log` · 2026-12-03 07:50:38 | 否，祖先 | 三份 P 的 log 分別見第 22、232 行，第 22、110 行及第 17、91 行。經 linked_cells_before_connections_003、linked_p3_004 到 linked_p3_final。Q/link.log 第 18、109、172、235、349 行接續產生 Q/p3p_linked.dcp。上游依 log 路徑追溯，從 Q 到 A2 另有封裝雜湊。 |
| **XSim 1 · A2 邊界** | `A/CHECKPOINT1_REVISED.json` · 2026-12-09 23:04:54<br>`H/tests/rtl/rx_tracking/a2_edges_tb.sv` · 2026-12-09 17:03:26<br>`A/edges_130/xsim.stdout` · 2026-12-09 17:15:04<br>`A/edges_130/RECEIPT.json` · 2026-12-09 17:15:04<br>`A/edges_130/cases.txt` · 2026-12-09 17:04:30<br>`A/edges_130/POP.tsv` · 2026-12-09 17:15:04 | 否，A2 建置前的功能驗證 | CHECKPOINT1_REVISED 第 64–79、1356–1357 行。130 cases，121 不變，規則要求同一 envelope 維持至 M+32，9 個尾窗依規則省略，額外窗 0。FIFO POP 1039，seq 1–1039，mismatch 空，PASS。log 第 1222–1223 行 A2_EDGES_END。POP.tsv 是逐事件記錄。 |
| XSim 1 · A2 IQ 比對 | `A/iq_130/a2_iq_miter_tb.sv` · 2026-12-09 17:39:34<br>`H/tests/rtl/rx_tracking/a2_iq_miter.svh` · 2026-12-09 17:22:15<br>`A/iq_130/xsim.stdout` · 2026-12-09 17:54:23<br>`A/iq_130/RECEIPT.json` · 2026-12-09 17:54:23<br>`A/iq_130/IQ_WINDOWS.tsv` · 2026-12-09 17:54:23 | 否，同批案例，RTL 雜湊連至 A2 OOC | log 第 2309–2310 行 A2_IQ_MITER_END。參考 1048 窗，保留並匹配 1039，15982591 個 64-bit paired beats，valid/IQ/marker/TLAST mismatch 0，PASS。兩個測試使用同一套 130 cases。測台快照、監測檔、兩份 log 與收據 SHA 相符。tracker、packet_sync 的 SHA 也符合 OOC_RECEIPT。 |
| A2 波形與暫存 log | `/tmp/claude-rxtrack-a2-edges-4l9v63tf/xsim.log` · 2026-12-09 17:15:04<br>`/tmp/claude-rxtrack-a2-iq-jc4u5yz1/xsim.log` · 2026-12-09 17:54:23 | 否，XSim | 兩個測試的 results 與 work.txt 指向的暫存目錄中均未找到 WDB/VCD。POP.tsv、IQ_WINDOWS.tsv 提供事件與逐窗比對，不能還原任意訊號波形。 |
| **XSim 2 · AGC 極性** | `R/p3pd_snr_pss_model_001/agc_tb.sv` · 2026-12-03 21:26:02<br>`G/UNIT.json` · 2026-12-03 23:39:29<br>`G/BUILD_INPUTS.json` · 2026-12-03 23:56:57<br>`G/unit_parent/xsim.log` · 2026-12-03 23:56:57<br>`G/unit_candidate/xsim.log` · 2026-12-03 23:56:57<br>`G/unit_parent/trace.txt` · 2026-12-03 23:56:57<br>`G/unit_candidate/trace.txt` · 2026-12-03 23:56:57 | 否，前代 P3PDUA；A2 沿用其 AGC DCP | 兩份 log 第 18–19 行 AGC_TRACE_DONE。UNIT 第 36–49、128–141 行，Q8 商 2048、2049、2176，父版增益 −2048、−2047、−1920，修正後均為 +2047。兩版各 5429 拍 bank/output 檢查、2550 拍動態模型比對，均 PASS。文字軌跡 SHA 相符。候選 RTL SHA 與 BUILD_INPUTS 第 23 行相符，其 child_sha256 連至 L/LINK_INPUTS.tsv。 |
| AGC 接收鏈測台 | `H/tests/rtl/p3pdua/rx_tb.sv` · 2026-12-03 23:42:06<br>`H/tests/rtl/p3pdua/front.vhd` · 2026-12-03 23:42:06<br>`G/REVIEW.json` · 2026-12-04 15:38:49<br>`G/REPORT.md` · 2026-12-04 15:38:49 | 否，前代 RX 功能模擬 | REVIEW 第 264–318 行為 RX XSim。弱訊號兩版 stim_sha256 相同，對照 0/16 與 16/16 開窗。REPORT 的功能證據說明 fixture delay=10447，與當時實板設定 10392 有別。各場 RX 收據記錄 work 路徑。 |
| AGC · `legacy` | `G/RX_legacy.json` · 2026-12-04 03:26:18<br>`/tmp/p3pdua-rx-legacy-2tp_211w/xsim.log` · 2026-12-04 03:26:18<br>`/tmp/p3pdua-rx-legacy-2tp_211w/windows.txt` · 2026-12-03 23:42:56 | 否，前代 XSim | log 第 28 行 RX_PASS。events 0/16，raw words 0，TLAST 0，negative 1397997。legacy 的 PASS 表示成功重現預期反例。 |
| AGC · `candidate` | `G/RX_candidate.json` · 2026-12-04 03:30:05<br>`/tmp/p3pdua-rx-candidate-s85y6g0m/xsim.log` · 2026-12-04 03:30:04<br>`/tmp/p3pdua-rx-candidate-s85y6g0m/windows.txt` · 2026-12-04 03:30:04 | 否，前代 XSim | log 第 28 行 RX_PASS。events 16/16，raw words 194880，TLAST 16，negative 0。 |
| AGC · `normal16` | `G/RX_normal16.json` · 2026-12-04 03:32:55<br>`/tmp/p3pdua-rx-normal16-2byjbr1g/xsim.log` · 2026-12-04 03:32:54<br>`/tmp/p3pdua-rx-normal16-2byjbr1g/windows.txt` · 2026-12-04 03:32:54 | 否，前代 XSim | log 第 28 行 RX_PASS。events 16/16，raw words 194880，TLAST 16，negative 0。 |
| AGC · `normal64` | `G/RX_normal64.json` · 2026-12-04 12:01:08<br>`/tmp/p3pdua-rx-normal64-_mgnnr14/xsim.log` · 2026-12-04 12:01:08<br>`/tmp/p3pdua-rx-normal64-_mgnnr14/windows.txt` · 2026-12-04 12:01:08 | 否，前代 XSim | log 第 28 行 RX_PASS。events 64/64，raw words 779520，TLAST 64，negative 0。 |
| AGC 波形 | 見 G/unit_parent、G/unit_candidate 的 trace.txt 和各 RX work 目錄 | 否，XSim | G 及 UNIT、RX 收據指向的暫存目錄均未找到 WDB/VCD。trace.txt 為逐拍文字記錄，windows.txt 為事件記錄。 |
| **XSim 3 · P3PD 完整 TX** | `R/p3pd_rd_tx64_review_001/RECEIPT.json` · 2026-12-03 06:59:40<br>`T/run.log` · 2026-12-03 06:56:08<br>`T/RECEIPT.json` · 2026-12-03 06:56:08<br>`T/bench.log` · 2026-12-02 23:58:31<br>`T/elab.log` · 2026-12-02 23:58:51 | 否，舊 P3PD 反例 | review 第 79–93、125–138 行，DAC TREADY 固定 1，N=64。run.log 第 68、144–146 行，首個 DAC IQ 改變在 frame 27 beat 5。CP 990208 words，DAC 預期 7921664、實得 7920000，**少 1664 拍**，63 個完整區塊，尾段 122112，done32=63。LONG_TRACE_COMPLETE 表示反例記錄完成。T 與 run.log 第 8 行指向的 `/tmp/claude-p3p-xsim-qm43ypc8/`未找到 WDB/VCD。 |
| P3PD 完整測台 | `563eea2e67:HELIX_REALTIME_SISO_ISAC/tests/rtl/p3plus/replay_tb.sv` | 否，封存 Git 版本 | review 第 100–101 行，當時測台 SHA `c311fe643f76fa702de73474b4f752935c9ad23895b06ee3a676fdeb4cc80467`。現行同名檔 SHA 不同。 |
| P3PD 縮短 UPS 定向觀察 | `V/UPS.json` · 2026-12-03 00:26:35<br>`V/trace.log` · 2026-12-03 00:22:26<br>`V/trace.vcd` · 2026-12-03 00:22:26<br>`/tmp/helix-rd-ups-3s4i2i98/ups.wdb` · 2026-12-03 00:22:26 | 否，獨立縮短測試 | trace.log 第 8–24 行，128 words/frame、64 frames，FIR 接收 15968 / 16384，DAC valid 63872 / 65536。106746000 ps 時 valid=1、ready=0，資料從 6657 變 6659，fifo_pop=1。VCD 含 FIFO、valid、ready、data 等選定訊號，SHA `844e9c4c097be72774bb2b53b0a2a9665dad5fa7640b183ae49e0c0740360090` 與收據相符。暫存 WDB 只有檔案存在證據，內容未確認。此波形不涵蓋整段 TX64。 |
| P3PD 縮短測台 | `563eea2e67:HELIX_REALTIME_SISO_ISAC/tests/rtl/p3plus/ups_handshake_tb.sv` | 否，封存 Git 版本 | review 第 104–105 行，當時測台 SHA `71c3b7fe493767665f7bdcfd5625d0df32e74614040de9993627b38df22e9782`。現行同名檔 SHA 不同。兩份歷史測台均已由 Git 物件重算核對。 |
| P3PDU 修正後對照 | `R/p3pdu_tx64_001/run.log` · 2026-12-03 15:04:23<br>`R/p3pdu_tx64_001/RECEIPT.json` · 2026-12-03 15:04:23 | 否，後繼版 P3PDU | run.log 第 80–81 行，N=64，dac=7921664、holes=0、done32=64，P1_TX_PASS。這是另一組離線回歸。 |

## 引用與檔案完整性

- 在 `D/` 及子目錄依 `*_utilization_*.rpt`、`*_timing_summary_*.rpt`、`*_power_*.rpt`、`*_drc_*.rpt` 搜尋，四種命名各 0 份。表中逐一列出實際的 17 份 .rpt，包括後續重開與父版對照。原始資源與時序報告有不同檔名，依 log 指令、報告表頭、mtime 與 ROUTE.json 交叉核對。這兩份 .rpt 的 SHA 是本次計算值，BOOT manifest 沒有直接列出它們的雜湊。
- 21 個時脈逐列抄錄 Clock Summary 的 Period(ns) 和 Frequency(MHz)，保留原精度，包括 245.761 和 614.402。這些是 STA 時脈，包含內部與衍生時脈，不能當作實測頻率或 Fmax。封裝欄位 `rf_tick_hz=245760000` 用於 RF 拍定義，另列以免混用。
- P3PD 的 review 指 `R/p3pd_rd_tx64_review_001/RECEIPT.json`，其中的 full_trace、run_log 和 tagged_ups_trace SHA 已逐一核對。歷史 Git 路徑由 B 起算。A2 與 AGC 以收據和輸出文字追溯，`/tmp` 項目可能被清除。沒有重新執行模擬或開啟波形工具。

## 待審草稿，未執行

補缺只需 DRC 與功耗。下列 Bash 草稿會在全新暫存目錄建立 Tcl 及報告，保留原 run。預設重開已核對 SHA 的 A2 routed DCP，另附可選的資源、時序與時脈命令。未排程、未執行，沒有建立這些檔案。若日後執行，產物應標明「同一 DCP 後補報告」與產生日期。功耗若無代表性切換活動、環境與電源條件，只能標作工具估算，應同列活動來源、假設與信賴程度。

```bash
(
  set -e
  source /home/lab609/Xilinx/Vivado/2022.2/settings64.sh
  export A2_DCP=/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/rx_tracking_a2_impl_001/route_001/a2_routed.dcp
  expected=042bd937b4a8827c840ef09e350263105d4151bb63af60515d95244a9343cbad
  printf '%s  %s\n' "$expected" "$A2_DCP" | nice -n 19 sha256sum --check -
  out=$(mktemp -d /tmp/helix-a2-reports.XXXXXXXX)
  cd "$out"
  printf 'Output directory  %s\n' "$out"
  cat > reports.tcl <<'TCL'
if {[version -short] ne "2022.2"} {error "Vivado 2022.2 required"}
set_param general.maxThreads 1
open_checkpoint $::env(A2_DCP)
if {[get_property PART [current_design]] ne "xczu48dr-fsvg1517-2-e"} {error "Unexpected part"}
report_drc -file a2_drc_reopened.rpt
report_power -file a2_power_reopened.rpt
# report_utilization -file a2_utilization_reopened.rpt
# report_timing_summary -delay_type min_max -report_unconstrained -file a2_timing_summary_reopened.rpt
# report_clocks -file a2_clocks_reopened.rpt
close_design
exit
TCL
  nice -n 19 taskset -c 19 /home/lab609/Xilinx/Vivado/2022.2/bin/vivado \
    -mode batch -log reports.log -journal reports.jou -source reports.tcl
)
```

**版本與共用資源。** 沿用報告表頭的 Vivado 2022.2（SW Build 3671981）。草稿僅開 checkpoint 和出報告。先前 `D/post_001/a2_route_post.log` 第 32、83、99–103 行在同一 DCP 記錄 open_checkpoint 峰值 5119.527 MB，至 report_timing_summary 為 6130.871 MB。這是歷史程序峰值，無法據此保證 DRC 與功耗的記憶體上限。即使 nice 19 且綁定單一 CPU，仍會共用 RAM 與磁碟，可能影響其他 Vivado 工作。CPU 19 是本次查核採用的核心，執行草稿前須確認仍可用。

**授權。** 上述重開和時序 log 未見 Implementation 取用訊息。`D/a2_bit.log` 第 78–81、262 行明確記錄 write_bitstream 取得及釋放 Implementation 授權。現有紀錄無法保證另跑 report_drc、report_power 不會取用共用授權。未查授權池、其他使用者程序或 GUI。建議經批准後另選空檔，確認可用記憶體與授權再跑。僅引用既有資源及時序數字時無需補跑。
