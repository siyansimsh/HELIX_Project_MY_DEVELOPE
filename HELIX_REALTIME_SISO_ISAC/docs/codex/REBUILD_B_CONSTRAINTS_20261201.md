# 重建 B 的 XDC 與跨域驗收草案

這些 Tcl 片段描述約束意圖。以變數表示的物件須由候選整板的逐端點報表建立清單，核對預期數量與方向後才能產生 XDC。機器收據使用的基準有兩個：前次 detailed survey 是 `5f290515…`（a03、b02 失敗）；重建 A 的 methodology、CDC、有效 XDC 與九關卡是 `c213540a…`。[survey STEPS](../ps_board_113_integrated_rtl_rebuild_004_dcp_survey_001/work/STEPS.tsv) · [A methodology](../ps_board_113_integrated_rtl_rebuild_a_003_gates_002/work/METHODOLOGY.rpt) · [A EFFECTIVE.xdc](../ps_board_113_integrated_rtl_rebuild_a_003/impl/work/EFFECTIVE.xdc)

| 項目與修改位置 | RTL／XDC 草案 | XSim 能驗的行為 | 實作與 CDC 驗收 |
|---|---|---|---|
| GT TIMING-7；板級 closure overlay，生效於 `udp_stack_0` 10G GT 回復 RX 與 TX clock | RTL 維持原結構。經 a03 同意後採下方 A 組。兩方向各 12-bit Gray 指標第一級各上一條 bus skew，7 處 CDC-2、2 處 CDC-5 的實際同步鏈補 ASYNC_REG；按鏈核對 FF 數。 | RX/TX 略有頻差，相位掃描，FIFO 空滿、水位、回繞，先讀後寫與 reset 重新起動；檢查每次來源更新的 Gray transition 與跨域後 FIFO 順序。目的端可跨過多次更新，不能對連續目的樣本要求只變一位。 | 未改 RTL 時可沿用子 DCP。要在整板以 clock interaction 同時核對 timed／ignored path、CDC 兩方向及兩組 routed bus skew；檢查沒有覆蓋既有局部 max delay。來源 survey 的 21/18 個端點、+3.33/+2.47 ns 僅是舊「相關」模型結果；`txoutclkpcs` 需獨立查時脈及跨越。 |
| CDC 原第 15 列，PFS `udp_release/release_pipe[1]` → `isac_rx_mac_reset.release_pipe[0]/CLR` | 四級 MAC reset 釋放鏈原樣。完整 A 組若涵蓋該方向，不另疊 false path。若群組被推遲，保留待審項；局部豁免須另列真實來源／CLR 與理由。 | RX clock 停住時異步 assert、恢復 clock 後觀察完整 release chain；掃 reset 邊緣，不得先放 MAC。 | 整板確認 CDC-9、ASYNC_REG、級間 timed path、pulse width、恢復方向。撤去無物理意義的跨域 recovery 檢查後，仍須保留目的域同步釋放。不同報表列號會變，按端點認列。[第 15 列端點](../ps_board_113_integrated_rtl_rebuild_004_dcp_survey_001/work/CDC_TX2RX.rpt) |
| GPIO，`board/bd/design/xdc/spi_mux.xdc` 兩個 LVCMOS12 輸出 C11/B12 | RTL 無改。核實板端 SPI mux select 的接收規格。非時脈取樣的靜態設定採 B1；若外部取樣有 setup/hold 契約則採 B2，填真實 min/max。 | 測上電預設、切換期間 SPI 不動作、選擇穩定後才開始交易。XSim 無法量板外延遲。 | 可沿用子 DCP。整板核對僅 2 ports，重跑 check_timing、TIMING-18；若工具仍報缺 delay，保留對應 I/O 契約及警示狀態。取得板外 setup/hold、板走線與時脈來源前不填 0 ns。[A 兩個端點](../ps_board_113_integrated_rtl_rebuild_a_003_gates_002/work/CHECK_TIMING.rpt) |
| DSP `vt_single_sync`；14 個 IP scoped `src/constraints.xdc`，例 `board/ip_repo/TxUpsampleIFS_HELIX_CONTINUOUS_IP/src/constraints.xdc` | RTL 可維持。b02 先解出每條 `-from`、`-to` 實際來源／終點；草案 C 移除最後級到同時脈邏輯的 blanket exception，對真正不同時脈僅限制至首級。首級→二級與末級→下游保留 setup/hold。 | 保持各 IP reset 後 STARTUP_VALUE、目的域級數與 DSP 資料／valid 配對；用功能向量比對輸出。RTL 模擬對 XDC 的刪修不敏感。 | survey 中 14 條 -from 合計 5,506 個端點計數，可重疊；包含 TxUpsampleIFS 1,381。隱藏負 slack 須由解除例外後的實際 STA 判定。已封入 DCP 的原 XDC 不能用「再加一條較窄約束」抵銷；按來源重產含該 XDC 的子 DCP 或驗證在 link 時逐條移除，查覆蓋與 precedence。保留 XPM handshake 的 datapath-only。整板測全部 corner。[原 IP XDC](../../board/ip_repo/TxUpsampleIFS_HELIX_CONTINUOUS_IP/src/constraints.xdc) · [同步器 RTL](../../board/ip_repo/TxUpsampleIFS_HELIX_CONTINUOUS_IP/src/vt_single_sync.vhd) |
| MTS TIMING-2/4 與 PL SYSREF；`board/bd/design/xdc/{nominal_reference_clocks,mts}.xdc`、clk_wiz XCI／scoped XDC、BD 的 MTS_Block | RTL 預設沿用。保留一個板埠 primary clock，使 MMCM 由該埠衍生；抑制下游重複的 `create_clock`、保留且只計一次正確 jitter。SYSREF 依來源／板外延遲套 D 組。先當作兩個獨立變更。 | 以頻率／相位掃 SYSREF 源、sync_0→sync_1/2 的 ADC/DAC 可見脈衝；確認 reset 後恢復。不能驗證板級 aperture、MTS 或確定性相位。 | A EFFECTIVE 第 1963–64、2778、8203 行。既有 RFDC 各 ADC/DAC MTS disabled。clk_wiz 若重新生成則重建其子件；若只改載入約束則板級重跑。檢查 MMCM 三輸出 4.069/4.069/1.628 ns 與 master、input jitter、SYSREF 首級、skew／min-max、clock interaction。PL SYSREF 和 `sysref_in_0` 是不同入口。板端相位契約欠缺時將 SYSREF 相位列為 deferred，不以去掉警示宣稱 sensing 相干。[BD 接線](../../board/bd/design/design_1.bd) · [survey](../../docs/DCP_SURVEY_001.md) |

```tcl
# A — $rx_clk、$tx_group 必須先按精確名稱與 clock source pin 驗證。
# 兩組各 12 個同一 FIFO Gray Q → 對側第一級 D，核對逐 bit 一對一。
set_clock_groups -asynchronous -group $rx_clk -group $tx_group
set_bus_skew 6.400 -from $wr_gray_Q -to $rd_domain_wr_first_D
set_bus_skew 6.400 -from $rd_gray_Q -to $wr_domain_rd_first_D
set_property ASYNC_REG TRUE $reviewed_sync_chain_cells

# B1 — 只有靜態板外介面的兩個 mux select
set_false_path -to $spi_mux_outputs
# B2 — 有外部取樣時，取代 B1
set_output_delay -clock $receiver_clock -min $gpio_min -add_delay $spi_mux_outputs
set_output_delay -clock $receiver_clock -max $gpio_max -add_delay $spi_mux_outputs

# C — 從 IP 約束來源刪除舊 wildcard -from/-to；
# 只有已辨識為異步 level 的來源才可到該同步器第一級 D。
set_false_path -from $reviewed_async_sources -to $first_D
# 若該 crossing 另有 datapath-only 預算，保留其預算並避免 false_path 蓋掉它。

# D — 單一板級主時脈。SYSREF 兩值包含外部 launch 與 data/clock 走線偏差。
create_clock -name pl_clk_122m88 -period 8.138 [get_ports pl_clk_clk_p]
set_input_delay -clock pl_clk_122m88 -min $sysref_min [get_ports pl_sysref_clk_p]
set_input_delay -clock pl_clk_122m88 -max $sysref_max [get_ports pl_sysref_clk_p]
```

前置調查的 runner 在原始碼中固定指向舊 `rtl_rebuild_004`。若要用它審查重建 A，必須先使 DCP、waiver、有效 XDC 與輸出目錄都綁定 A 的 SHA，補足兩方向及 pcs 候選，再取 a03、b02。缺資料時可拆出有獨立驗收的 RTL 修改；需列明延後項，留下不同候選身分。[調查 runner](../../tests/rtl/rtl_rebuild/dcp_survey_run.py) · [歷史重建 B 決策](../../docs/VIVADO_REBUILD_B_PLAN_001.md)
