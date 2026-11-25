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
