# 重建 B 計畫 — 第 7 列 RTL、TIMING-7、第 15 列、GPIO 約束

日期：2026-11-25。合併重建拆成兩次中的第二次，排在 **Stage 0（11/30）回 lab 之後**，起點是重建 A 的結果（如果使用者同意升格）；重建 A 見 [VIVADO_REBUILD_A_PLAN_001.md](VIVADO_REBUILD_A_PLAN_001.md)。本計畫仍是草案；唯讀調查 final.dcp 的結果出來之後才會補完，補完後停下，等使用者授權。

## 範圍

| 項目 | 內容 | 目前狀態 |
| --- | --- | --- |
| 第 7 列 RTL | `stream_manager_rx_owner.sv` 的 `legacy_slot_recv` 先在 UDP 時脈域暫存一拍，消除 SID1 packetizer legacy 觸發的 CDC Critical | 方向已同意（[CDC_CRITICAL_REVIEW_001.md](CDC_CRITICAL_REVIEW_001.md)）；stream manager 子件已能只靠 board/ 重現（EQUIVALENT） |
| TIMING-7 | `rxoutclk_out[0]` 與 `txoutclk_out[0]` 被當成相關時脈計時，但兩者沒有共同節點 | 等唯讀調查列出所有跨越路徑、確認每一條都有同步，才能宣告 asynchronous clock group；只要有一條沒有同步，就先回報並提方案 |
| 第 15 列 | `isac_rx_mac_reset.release_pipe` 的 recovery 裕量因為 TIMING-7 而沒有物理意義 | 隨 TIMING-7 的處理一起決定（false_path 或時脈群組） |
| GPIO 輸出 | `GPIO_0_tri_o[0..1]` 沒有 output delay（TIMING-18、check_timing） | `set_false_path -to` 或補 output delay，二選一 |
| 大範圍例外 | Codex 既有的例外（1,381／1,024／約 600 個端點等） | 唯讀調查會逐條求出原文、範圍、涵蓋的時脈組合，以及會不會蓋掉同時脈路徑；只有在確認會蓋掉真違例時才修改 |
| MTS 時脈（TIMING-2／4） | clk_wiz IP 的 XDC 在 `MTS_Block/clk_wiz_0/inst/clk_in1` 建了 8.138 ns 的 primary clock，蓋過了 port 上的 `pl_clk_122m88`（EFFECTIVE.xdc 第 1963 行對第 2778 行） | 唯讀調查會量出它對跨時脈路徑的實際影響，以及對 RFSoC multi-tile sync 的意義，再提建議 |

## 流程（沿用原合併重建計畫）

[VIVADO_NEXT_RUN_PLAN_001.md](VIVADO_NEXT_RUN_PLAN_001.md)「第 7 列 RTL 修正＋veto 約束的合併重建」一節的第 1–7 點，改成下面的版本：
- 起點從 5f290515 改為重建 A 的結果（使用者同意升格之後）。
- veto B 關卡在重建 A 已經實作，重建 B 照樣執行。
- W-a 與 F2 已在重建 A 完成，不再重做。
- 第 7 列修改後，stream manager 的 OOC 預期只多 1 個 FF；未修改版必須和現有子 DCP 逐項相同（已在 board_equiv 證明）。

## 待補

- 唯讀調查 final.dcp 的結果（TIMING-7 的跨越清單、658 條例外、MTS），以及據此決定的處理方式。
- 時程：回 lab 之後由使用者排定。

## 唯讀調查的結果（2026-11-25，DCP_SURVEY_001，部分）

依 [DCP_SURVEY_001.md](DCP_SURVEY_001.md)，上面「範圍」表中的待定項目更新如下（原表保留）：

- **TIMING-7／第 15 列**：rx↔tx 的跨越都有結構上的同步，沒有 Unsafe 或 Critical，所以可以宣告非同步群組。方案：`set_clock_groups -asynchronous`（rx 一組；tx 與 txoutclkpcs 一組，待 a03 確認），加上 rx_fifo 兩組 12 位元 gray 指標的 `set_bus_skew`（≤ 6.4 ns），以及用 XDC 對 9 處同步器補 ASYNC_REG。第 15 列隨群組一起拿掉時序檢查，不另外加 false_path。
- **大範圍例外**：XPM handshake 的 datapath-only（359–415）合理，維持不動。原團隊 DSP IP 的 `set_false_path -from vt_single_sync*/dff*`（1,381／858 等，合計約 5,500 個端點）可能蓋掉同時脈路徑的違例；先用修正後的 b02 量出來，確認有風險才收窄成只到同步器內部。
- **MTS（TIMING-2／4）**：MTS 沒有啟用，實際影響很小，屬低優先。先在唯讀 DCP 上試兩種寫法；PL SYSREF 約束等到需要決定性相位時再列為獨立項目。
- **GPIO**：維持原方案（false_path 或 output delay，二選一）。

## 定稿（2026-12-01，以重建 A c213540a 的唯讀調查為準；上面各節保留為歷史）

依據：使用者決定（DECISIONS 2026-12-01：重建 B 只做時序與 CDC，功能修改歸重建 C）、Codex [REBUILD_B_CONSTRAINTS_20261201.md](codex/REBUILD_B_CONSTRAINTS_20261201.md)、
唯讀調查 `results/ps_board_113_integrated_rtl_rebuild_a_003_dcp_survey_001`（COMPLETED_DCP_SURVEY_A，RECEIPT 5a3c3896…；30 步全 OK，b02 求值 661 條例外；
A 的 impl/work 64 檔前後 SHA 相同，final.dcp 仍為 c213540a；nice 10、maxThreads 4；執行時學弟的 Vivado GUI 與 xsimk 閒置，未動）。
runner：`tests/rtl/rtl_rebuild/dcp_survey_a_run.py`＋`dcp_survey_a.tcl`（舊 dcp_survey_run.py 仍綁 5f290515，不改）。
上面「唯讀調查的結果（2026-11-25）」一節的數字來自 5f290515，**已被本節取代**。

### 調查結果（A）

| 項目 | A 的量測 |
|---|---|
| TIMING-7（a03） | rx→tx 19 條、tx→rx 18 條 timed 路徑，最差 slack +3.329／+2.467 ns；終點全是同步器第一級或 `isac_rx_mac_reset.release_pipe`；另 2 條 rx→tx 已 false path（PFS raw tap `rx_cold_release`）。report_cdc 兩方向沒有 Critical／Unsafe：CDC-2 7 個、CDC-5 2 個（缺 ASYNC_REG）、CDC-15 12 個（wr_ptr gray，clock enable 結構）、CDC-9 2 個（Info）、CDC-10 1 個（已 waive，即第 15 列） |
| txoutclkpcs_out[0]（a07／a08） | 只有 15 個暫存器，與 rx、tx **兩方向都沒有任何 timed 或 ignored 路徑**；CDC 報「All paths are Safely Timed」（無跨越） |
| DSP `vt_single_sync`（b02） | 14 個 IP scoped XDC 的 `-from vt_single_sync*/dff*` 等 false path 共蓋掉 **7,541 條同時脈路徑**；其中 **264 條 datapath 延遲大於週期 4.069 ns**：SSB_LBM 232（最長 5.249 ns）、OFDM_MOD 24（4.598）、TxUpsampleIFS 5（4.142）、FILTER_DS 3（4.220）；812 條大於 0.8 週期 |
| 其他例外 | 1,024 條 rxr bank 的 max_delay -datapath_only 6.4 ns 最長 1.426 ns；XPM／axi_smc 的例外維持；沒有 timed 例外的 slack 為負 |
| MTS（c01–c05） | clk_wiz `clk_in1` 自建 8.138 ns primary clock（TIMING-2／4 各 1）；port 時脈 `pl_clk_122m88` 驅動 **0 個暫存器**，與三個 clk_wiz 生成時脈之間**沒有任何路徑**；生成時脈 4.069／4.069／1.628 ns |
| GPIO | `GPIO_0_tri_o[0..1]`（spi_mux.xdc，C11／B12 LVCMOS12）沒有 output delay（A 的 CHECK_TIMING no_output_delay 2） |

### 範圍

| # | 項目 | 處理 | 判斷 |
|---|---|---|---|
| 1 | 第 7 列 RTL | 套用 Codex [ROW7.diff](../firmware/rebuild_b_drafts/ROW7.diff)（`legacy_slot_recv` 改為 UDP clk 有 reset 的 FF）。board/ 有兩份同 SHA（0b49d372…）的來源：`board/ip_repo/stream_manager_sid1_1_1/hdl/` 與 `board/gen/…/ipshared/5796/hdl/`，兩份都要改，並核對 OOC 實際讀到候選 | 納入 |
| 2 | TIMING-7＋第 15 列 | 新增 `rebuild_b_closure.xdc`：`set_clock_groups -asynchronous -group rxoutclk_out[0] -group {txoutclk_out[0] txoutclkpcs_out[0]}`；兩組 12 位元 gray 指標（rx_fifo wr_ptr_gray→wr_ptr_gray_sync1、rd_ptr_gray→rd_ptr_gray_sync1）各一條 `set_bus_skew 6.400`；9 條同步鏈補 `ASYNC_REG TRUE`（rx→tx：bad_frame、good_frame、m_rst、overflow、wr_ptr_update、rx_sync_reg[1:0]；tx→rx：rd_ptr_gray[11:0]、s_rst、wr_ptr_update_ack）。wr_ptr_gray_sync（CDC-15）在前置步驟檢查是否為單純 2 級同步，是才加。第 15 列由時脈群組涵蓋，不另加 false path；CDC-10 waiver 保留 | 納入 |
| 3 | GPIO | B1：`set_false_path -to [get_ports {GPIO_0_tri_o[*]}]`。前提：兩支是 SPI mux 的靜態選擇線，韌體先設定、再做 SPI，選擇線在交易中不變（不需要板外延遲數字）。若使用者不同意這個前提，改列 deferred | 納入（待確認前提） |
| 4 | DSP vt_single_sync | **deferred**。收窄會讓 264 條 datapath 超過週期的同時脈路徑變成 setup 違例，而 A 的 WNS 只有 +0.003 ns，無法在只改約束的重建中收斂。需逐 IP 判斷來源是否為準靜態設定（可用 multicycle）或要改 RTL 加管線，另開工作項目 | deferred |
| 5 | MTS TIMING-2／4 | **deferred**。量測顯示 port 時脈沒有負載也沒有跨越，修正只消除警示、不改任何時序結果，卻需要重產 clk_wiz 子件 | deferred |
| 6 | PL SYSREF input delay | **deferred**：缺板外 launch 與走線資料；不以去掉警示宣稱相位決定性 | deferred（缺板外資料） |

不含：TX／RX native cold qual、PFS1 ready CSR 0x204（重建 C）；W-a、F2、veto B 已在重建 A 完成，照舊執行關卡。

### 流程（每一步失敗就停；計畫外的網表修改或同一步驟連續失敗 3 次先回報）

0. 使用者看過本節並授權 implementation。執行前 `ps` 確認共用主機（學弟的 Vivado／xsim），結果回報；Vivado 一律 nice 10、maxThreads ≤ 4；license 錯誤記 BLOCKED。
1. 第 7 列 XSim（Vivado 之前）：rx_owner 單元（`fragmenter_done` 與 `descriptor_owned` 同時清除、連續 slot、reset、兩鐘相位掃描；每筆合法 legacy 完成恰一個 start，descriptor 完成不產生 start），以及同源 027 數位兩格回歸（2×97,440 bytes 與兩個 SHA 和原 027 相同）。
2. stream manager 子件 OOC：候選 FF 比現有子件恰多 1 個；其餘 28 個子件沿用 A（SHA 核對）。
3. 由腳本從 A 的調查清單產生 `rebuild_b_closure.xdc`，數量斷言：兩個時脈名精確存在、gray 各 12 條一對一、ASYNC_REG 9（或 10）條鏈、GPIO 2 個 port。
4. 整板：link（A 的子件＋新 stream manager）→ opt → 以 A 的 routed 為參考的 incremental place／route；輸出 `results/ps_board_113_integrated_rtl_rebuild_b_NNN/`。不產生 bitstream、不碰 BOOT。
5. 關卡：A 的九關卡（timing WNS／WHS ≥ 0、違例 0；CDC 不新增 Critical；F2 端點；age_cycles 32；第 2／3 列；watchdog_windows；readback；veto B），再加：(a) CDC 第 7 列 Critical 消失、不新增 waiver；(b) TIMING-7 為 0；(c) no_output_delay 0；(d) 兩條 bus skew 都達標；(e) ASYNC_REG 鏈數正確；(f) rx↔tx 原 37 條路徑變成 clock-group ignored，沒有路徑消失到群組以外；(g) report_exceptions coverage 沒有新的大範圍覆蓋。
6. 全部 PASS 也只是候選；升格另由使用者決定。A 保留為參考與回退。

預估：XSim 與 OOC 約 1 小時，整板 implementation 約 1 小時（A 的 impl 約 43 分鐘），關卡約 15 分鐘。B4 上板沿用 c213540a，與本流程無相依，可以並行。

### 待使用者確認

- 第 3 項 GPIO 採 B1 的前提（靜態選擇線）。
- 第 4 項 DSP 列為 deferred、另開工作項目。
- txoutclkpcs 放進 tx 群組（量測上與 rx／tx 都沒有跨越，放哪一組都不改變結果；放 tx 群組是因為它來自同一個 GT TX）。

### 2026-12-01 決定及已執行的前置關卡

使用者核定 GPIO 採 B1，前提是兩支 SPI SDO mux 選擇線在讀取的有效取樣窗內保持靜態。DSP vt_single_sync 另案 deferred，**進入 TX 階段前必須處理**。A survey 的 7,541 筆是全體同時脈記錄，14 個 DSP false path 對應其中 5,194 筆，264 筆 data delay 大於 4.069 ns。SSB_LBM 佔 232 筆，最長 5.249 ns；與 Q3 LBM 的關聯尚無交易或波形證據。MTS／pl_sysref 仍有獨立待辦。TX/RX cold qual、ready CSR 歸重建 C。[定稿審查與分母](../results/codex_b4_review_002/REBUILD_B.md)

B001 在 ASYNC_REG 數量關卡停止。FRAME_FIFO=1 寫指標以 update/ack 保持資料、由 CE 擷取；B002 排除 12 個資料擷取 FF 的同步器屬性，逐名驗 43 個同步 FF，另驗 12 個寫資料擷取 FF 均未標 ASYNC_REG，並對 12-bit 資料另驗跨角落的絕對到達時間及 bus skew。B002 的 row7 跨鐘相位、027 兩格和 OOC 通過。整板 link 的 117 個子件已逐項與 A 比對，僅 stream_manager_0 不同。升格另依實繞後的完整關卡與使用者決定。[A/B 子件身分](../results/codex_rebuild_b_signoff_001/LINK_A_B.tsv)

### B002 實繞與升格判定

候選 DCP `e45703227ee1a8c7676416f5a7053abdd7e48babbcb2273ed81f89f9c4b7e19c`，280,257/280,257 nets 全繞，WNS +0.003 ns、WHS 0.000 ns、WPWS +0.129 ns。原九關全數符合，合併驗收 18/19 PASS。A 仍為正式參考。[Implementation 收據](../results/ps_board_113_integrated_rtl_rebuild_b_002/RECEIPT.json) · [逐關結果](../results/codex_rebuild_b_signoff_001/GATES.json)

未通過的是定稿的 `no_output_delay=0` 文字要求。工具標題為 2，細項是「缺外部 delay 且未受例外涵蓋」0、「缺 delay 但命中使用者例外」2；只涉及已同意採 B1 的兩支 SPI 讀回 mux 選擇線，TIMING-18=0。可考慮把驗收改為「未受例外涵蓋的輸出 0，且全部例外恰為 C11/B12 兩支指定靜態線」，應由使用者另行裁定。另有 2×PDRC-190、3×TIMING-28 新方法學警示，需保留處置與風險說明。第 7 列已轉 CDC-3 Info，未套 waiver 的 Critical A20→B19，同三份 signoff waiver A1→B0，各版比較均無新 Critical。[完整技術報告](../results/codex_rebuild_b_signoff_001/REPORT.md)

### GPIO 關卡判準更正（2026-12-01，使用者決定）

定稿第 5 步 (c)「no_output_delay 0」改為：**沒有被例外涵蓋、又缺 output delay 的輸出為 0，而且 output 例外恰好只涵蓋 C11／B12（`GPIO_0_tri_o[0..1]`）兩支**。
B002 的量測（`results/ps_board_113_integrated_rtl_rebuild_b_002_gates_001/work/CHECK_TIMING.rpt`）：無例外涵蓋 0、命中使用者例外 2，恰為這兩支；依新判準為 PASS。
依原字面判準的 FAIL（`results/codex_rebuild_b_signoff_001/GATES.json`，18/19）保留，不改寫；以新判準重判另存，不覆寫原收據。

B002（`e45703227ee1…`）保留為候選，**不升格**；正式參考仍為 A（c213540a）。重建 C 以 B002 為起點。
