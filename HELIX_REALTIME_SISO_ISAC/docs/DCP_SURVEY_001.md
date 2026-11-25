# 唯讀調查 final.dcp — TIMING-7、大範圍例外、MTS 時脈（001）

日期：2026-11-25。對象是現行參考 `final.dcp`（5f290515…），唯讀開檔一次，套用 CDC-7 與 20 筆 waiver（21 筆）。收據：`results/ps_board_113_integrated_rtl_rebuild_004_dcp_survey_001/RECEIPT.json`。

- **final.dcp 與參考目錄的 SHA 前後相同**（ref 30 檔、impl 55 檔都一致），沒有寫回任何 DCP。
- 狀態是 `FAILED`，因為 batch 有兩步失敗：a03（rx↔tx 跨越的逐條時序清單）與 b02（658 條例外逐條求值）。兩步都報 `expected boolean value but got ""`。原因是我寫的 `path_rows` 直接拿 `IS_SEQUENTIAL`／`ASYNC_REG` 做 `if` 判斷，遇到屬性回傳空字串的終點就出錯；試跑時只取 3 條路徑，沒有遇到這種終點。這是工具錯誤，已修正（改用 `eq "1"`，並把試跑範圍放大到 timed 與 ignored 各 50 條）；**沒有重跑**，重跑等於第二次開 DCP，需要使用者同意。
- 其他步驟（12 個必要試跑、2 個選用試跑、batch 的 a01、a02、a04–a06、b01、c01–c05）都完成。下面的結論只根據已完成的部分；需要 a03／b02 才能下的結論都標示為「待補」。

## a. TIMING-7：rxoutclk_out[0] ↔ txoutclk_out[0]

兩個時脈都是 udp_stack 內 10G Ethernet GT（`gen_channel_container[2]` 的 GTYE4_CHANNEL）的輸出，週期 6.400 ns，master 都標成 `qpll0outclk_out[0]`。但 RX 是 CDR 回復時脈、TX 是 QPLL 時脈，所以實體上是非同步的，Vivado 也回報兩者沒有共同節點（No Common Node）。目前它們被當成相關時脈計時：clock interaction 顯示 rx→tx 21 個端點、WNS +3.33 ns，tx→rx 18 個端點、WNS +2.47 ns。這些裕量沒有物理意義。

report_cdc（套用 21 筆 waiver）的跨越分類：

| 方向 | CDC-9（非同步 reset，有 ASYNC_REG） | CDC-2（1 位元已同步，缺 ASYNC_REG） | CDC-5（多位元已同步，缺 ASYNC_REG） | CDC-15（clock enable 控制的結構） | 已 waive |
| --- | ---: | ---: | ---: | ---: | --- |
| rx → tx | 1（False Path） | 5 | 1 | 12（`rx_fifo` 的 `wr_ptr_sync_gray[0..11]`） | — |
| tx → rx | 1（第 15 列：PFS `udp_release` → `isac_rx_mac_reset.release_pipe`，4 級） | 2 | 1（`rx_fifo` 的 `rd_ptr_gray[11:0]`） | — | CDC-10 ×1 |

結論：
- **沒有任何一條是 Unsafe 或 Critical**，全部在結構上有同步（2 級同步器、gray 碼指標、reset 同步器）。所以「每一條都有同步」這個條件成立，可以宣告非同步時脈群組。逐條時序清單（a03）待補，可以再確認一次。
- 宣告時要一起處理兩件事：
  1. **gray 碼指標匯流排**：`eth_mac_10g_fifo` 的 `rx_fifo` 有寫入、讀取兩組 12 位元 gray 指標。單純 `set_clock_groups -asynchronous` 會把它們完全拿掉時序檢查，各位元之間的偏斜就沒人管了。必須另外加 `set_bus_skew`，上限取較快時脈的一個週期（6.4 ns）。`set_bus_skew` 不會被 clock groups 蓋掉。
  2. **缺 ASYNC_REG**：CDC-2 有 7 處、CDC-5 有 2 處的同步器沒有 ASYNC_REG。可以用 XDC 對這些 cell 補 `set_property ASYNC_REG TRUE`，讓 placer 把兩級放在一起，提高 MTBF。這不改 RTL。
- 第 15 列：宣告非同步群組後，它的 recovery 檢查也會一併拿掉（4 級同步器，CDC-9 Info），不必再另外加 false_path。

建議放進重建 B：`set_clock_groups -asynchronous -group rxoutclk_out[0] -group {txoutclk_out[0] txoutclkpcs_out[0]}`（txoutclkpcs 是否也要列入，待 a03 確認），加上兩組 gray 指標的 `set_bus_skew`，以及 9 處 ASYNC_REG。

## b. 大範圍例外

用 `report_exceptions` 預設報告（約束原文）和 `-write_valid_exceptions`（每個 position 解析出的物件）把 position 對回原文與範圍：

| position | 類型 | 端點 | 範圍（IP instance） | 原文 |
| --- | --- | ---: | --- | --- |
| 2、4、6、8、43、45、47、50、62、64、66、68、71、73 | false path `-from` | 33–1,381（43 = TxUpsampleIFS 1,381；50 = SSB_LBM 858；73 = CE 501；64 = PTRS 414） | 原團隊的 14 個 DSP IP（packetizer、SSB、rx_controlled_buffer、OFDM_demod、TxUpsampleIFS、demapper、OFDM_MOD、SSB_LBM、FILTER_DS、PTRS、MMSE_EQ、LDPC、CFO、CE） | `set_false_path -from [get_cells -hierarchical -filter {NAME =~ *vt_single_sync*/dff* && IS_SEQUENTIAL}]` |
| 1、3、5、7、67 等 | false path `-to` | 7–692 | 同上 | `set_false_path -to [... vt_single_sync*/dff* ...]` |
| 69 | false path `-to` | 540 | LDPCdecoder | `*observability*_status_meta_reg*` |
| 359、360 | max delay datapath-only 6.4／4.069 | 1,024／659 | `helix_rxr_path_0` 的 udp_bank／rf_bank | XPM handshake 標準約束（`src_hsdata_ff_reg*` → `dest_hsdata_ff_reg*`） |
| 365、366、367 | max delay datapath-only 4.069 | 360／614／603 | `helix_tx_owner_0` mailbox 的 commands／response_hi／response_lo | 同上 |
| 415 | max delay datapath-only 6.4 | 419 | `helix_pfs1_0` 的 snapshot_cdc | 同上 |

- 來源：vt_single_sync 這組寫在各 DSP IP 自帶的 `src/constraints.xdc`（例如 `board/ip_repo/TxUpsampleIFS_HELIX_CONTINUOUS_IP/src/constraints.xdc`，檔頭是「## ---- common false path」），不是 Codex 加的，是原團隊 IP 一直帶著的。XPM handshake 那組由 Vivado 的 XPM 自動加入。
- 意圖與合理性：
  - **XPM handshake（359–415）**：設計上的標準做法，資料由 handshake 保護，datapath-only 上限等於來源時脈週期。**合理，不會蓋掉違例。**
  - **`-to vt_single_sync`**：把同步器第一級的輸入設為 false path，這是同步器的慣用做法。不過 exception #1（packetizer，50 個端點）的實測顯示，有 25 條路徑的起點和終點是同一個時脈（`clk_out2_design_1_clk_wiz_0_0`）：同時脈的訊號也經過了同步器。這些路徑多延遲兩拍，功能上沒有問題。
  - **`-from vt_single_sync`（就是 1,381、858 等大範圍那幾條）**：**有風險。** 它把同步器（包括最後一級）出發的所有路徑都拿掉時序檢查；而最後一級接到目的域下游邏輯的路徑，本質上是**同時脈的同步路徑**，應該正常計時。也就是說，這組約束可能蓋掉真違例。14 條加起來約 5,500 個端點（5,506）。
- 待補（b02）：每一條 `-from` 例外實際涵蓋的時脈組合、同時脈路徑數，以及這些路徑的資料延遲對照時脈週期。用來判斷「如果拿掉例外，會不會出現違例」。
- 建議：重建 B 不要直接刪掉這些約束。先用修正後的 b02 量出同時脈路徑的實際延遲；確定有風險，再把 `-from` 改成只到同步器內部（例如 `-from dff_reg[0] -to dff_reg[1]`），讓最後一級的輸出恢復計時。

## c. TIMING-2／4：MTS clk_wiz 的 clk_in1

| 項目 | 值 |
| --- | --- |
| 板級時脈 | `create_clock -period 8.138 -name pl_clk_122m88 [get_ports pl_clk_clk_p]`（EFFECTIVE.xdc 第 2778 行，第 8203 行重複一次） |
| IP 自建的時脈 | `current_instance design_1_i/MTS_Block/clk_wiz_0/inst` 下的 `create_clock -period 8.138 [get_ports -scoped_to_current_instance clk_in1]`（第 1963 行，clk_wiz IP 的 XDC），另有 `set_input_jitter 0.081` |
| 掛在 `pl_clk_122m88` 上的暫存器 | **0 個** |
| 由 clk_in1 時脈衍生的 MMCM 輸出 | clk_out1 4.069 ns（32,758 個暫存器）、clk_out2 4.069 ns（80,277 個）、clk_out3 1.628 ns（3 個） |
| RFDC 的 Multi_Tile_Sync | ADC0–3、DAC0–3 全部 **false**（MTS 沒有啟用） |
| `pl_sysref` 的 set_input_delay | **沒有**（只有 IOSTANDARD 與 PACKAGE_PIN） |

- 問題：clk_wiz IP 在它的輸入腳又建了一個 primary clock，蓋過上游 port 時脈的插入延遲（TIMING-4）；而且建在階層 pin 上（TIMING-2）。
- 對時序的影響：**實際上很小。** 所有 fabric 暫存器都在 MMCM 的三個輸出上，而它們的 master 是同一個 clk_in1 時脈，所以彼此之間的偏斜不受影響；`pl_clk_122m88` 本身沒有任何暫存器，也沒有參照它的 I/O 約束。真正受影響的只有「以 board port 為基準的 I/O 時序」，但目前沒有任何這類約束。
- 對 RFSoC multi-tile sync 與相位的影響：**MTS 沒有啟用，所以目前沒有影響。** 不過 PL SYSREF（`pl_sysref_clk_p`）在 PL 內的取樣時序完全沒有約束。將來如果要啟用 MTS，或需要各 tile 有決定性的延遲（例如 ADC 與 DAC 相位對齊的雷達量測），就必須：(1) 讓 MMCM 的時脈從 port 時脈正確衍生（拿掉 IP 自建的 create_clock，或改用不自建時脈的設定）；(2) 對 `pl_sysref` 補 `set_input_delay`，並確認取樣暫存器放在 IOB 或固定位置。
- 建議：**低優先，不影響 Stage 0 與重建 A。** 重建 B 時先在唯讀 DCP 上試兩種寫法（拿掉板級的重複 create_clock，或讓 clk_wiz 不再自建時脈），確認 TIMING-2／4 消失、時序不變後再採用。如果 ISAC 的 Range–Doppler 需要 ADC／DAC 之間有固定相位，再把 MTS 與 PL SYSREF 約束列為獨立項目。

## 下一步

- 修正後的 a03／b02 要第二次唯讀開 final.dcp（只跑這兩步，`dcp_survey_run.py --nn 002 --only a03,b02`，約 1–2 小時），需要使用者同意。依指示，這項不影響 Stage 0，可以排在重建 A 之後。
- 重建 B 計畫已依上面的結論更新（[VIVADO_REBUILD_B_PLAN_001.md](VIVADO_REBUILD_B_PLAN_001.md)）。
