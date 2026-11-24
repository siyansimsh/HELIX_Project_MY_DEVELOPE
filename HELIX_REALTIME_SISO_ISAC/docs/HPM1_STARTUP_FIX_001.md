# HPM1 startup_armed 重設釋放同步修正 — 001

日期：2026-11-24。範圍：RTL 修改＋XSim 回歸。沒有跑 Vivado，沒有開 DCP，也沒有上板或做 RF。
來源：[CONSTRAINT_OFFLINE_REVIEW_001.md](CONSTRAINT_OFFLINE_REVIEW_001.md) 中的 HPM1 `startup_armed/D` 違例（−0.723 ns，txoutclk→clk_pl_0，CDC-1）。

## 結論

- 原本的寫法在 ps_clk 域直接取樣 `pair_resetn = ps_resetn && ctrl_resetn`。其中 `ctrl_resetn` 是控制域的非同步訊號，路徑上沒有同步器。
- 修正後改用 `legacy_domain_reset_release`。它是 2 級、`ASYNC_REG="TRUE"`、INIT 0 的同步器：非同步拉起、在 ps_clk 同步釋放，產生 `ctrl_startup_ready`。`startup_armed` 只取樣 `ps_resetn`（本域）與 `ctrl_startup_ready`（已同步）。
- 這是加入同步器，不只是改初始值。直接取樣非同步訊號的路徑已經消除。
- XSim 回歸 A／B／C／D 全部通過。

## Diff

`src/helix_isac/transport/rtl/ps_control_fabric.sv`（單頁版，ps_context_combined 使用）：

```diff
+ // Qualify control-domain reset release in the PS clock domain.
+ wire ctrl_startup_ready;
+ legacy_domain_reset_release ctrl_startup_release(.clk(ps_clk),.permitn(ctrl_resetn),.resetn(ctrl_startup_ready));
  // Clear cold-start events before arming, even if PS starts after control.
  always @(posedge ps_clk)
-  if(!startup_armed && pair_resetn && !ps_reset_event && !ctrl_reset_event)startup_armed<=1;
+  if(!startup_armed && ps_resetn && ctrl_startup_ready && !ps_reset_event && !ctrl_reset_event)startup_armed<=1;
```

`src/helix_isac/transport/rtl/ps_control_fabric_three_pages.sv`（三頁版，20656f34 整板掛載）：

- 這是新加入 src 的檔案，sha256 為 `f168b30d…7587508`。
- 內容與 Codex 已驗證的候選 `results/rx_time_tx_bram_preparation_001/HPM1_STARTUP_CDC_002/ps_control_fabric_three_pages.sv` 逐位元組相同。
- 和 20656f34 實際掛載的原版（`e84a8daf…`，ps_generated_board_synth_026）比較，只差上面這同一段。

`legacy_domain_reset_release.sv` 沒有修改。

## 為何 E 段約束現在成立

`ctrl_reset_event` 的 PRE 由 `ctrl_resetn` 非同步拉起。冷啟動時，它的釋放可能在 ps_clk 域產生亞穩態。這個值只會在 `startup_armed` 還沒置位時被同域讀取，而現在 `startup_armed` 必須等 `ctrl_startup_ready` 經過 2 級同步、晚於釋放後才會置位，所以亞穩態窗口被遮蔽掉了。armed 之後 D 等於 Q。因此修正後，可以對 `ctrl_reset_event/PRE` 加 false_path（草案 E 段）。

## 驗證證據

| 項目 | 內容 | 結果 | 收據 |
|---|---|---|---|
| 先前（Codex） | HPM1_STARTUP_CDC_002 五案；網表 `has_raw_ctrl_resetn=false` | PASS | `results/ps_hpm1_startup_cdc_002/` |
| A | 以 src 三頁版重跑五案啟動測台 | 5／5 PASS，輸出與封存版逐行相同 | `results/ps_hpm1_init0_regression_001/RECEIPT.json`（`PASS_HPM1_INIT0_SRC_REGRESSION`） |
| B | 三頁 CSR／PFS 掛載回歸（aperture_001） | `PASS_HPM1_THREE_CSRS_AND_RESERVE`、`PASS_HPM1_BRIDGE_TIMEOUT_TO_PFS`，與封存版逐行相同 | 同上 |
| C | `tests/rtl/mailbox_pfs_hold` 816 案 | 816／816 PASS；RESULTS.tsv 與 campaign001 雜湊相同（`8d794895…`） | `results/ps_board_113_integrated_mailbox_pfs_hold_001/regress_init0_001/QA.json` |
| D | ps_context_combined_tb（prep 007 計畫），掛載 src 單頁版 | `PASS_SAME_HSC_HFS_HMS_FULL_SDK_TX_GUARDED_CONTEXT_RX_COEXISTENCE_MODEL`，模擬 12,324 s | `results/ps_hpm1_init0_combined_001/RECEIPT.json`、`COMPARISON_NOTE.json` |

注意事項：

- **C**：mailbox 測台沒有編入 ps_control_fabric，所以這一項只證明修改沒有連帶影響其他部分，並沒有直接覆蓋到這次修改。
- **D**：和 rx_context_combined_007 比較，其他 23 項計數、RECEIVED_GRID、RX_BANK_1..3 都逐位元組相同。只有 `start_cycle`、`epoch_stop_cycle` 這兩個絕對週期不同，而 Codex 自己的 006 和 007 這兩個值也不一樣（8337974 對 8381581）。這兩個值取決於 UDP co-sim actor 的實際啟動時間，不屬於設計行為。
- 以上都只是 XSim 結果，不代表實板或 RF 驗證。整板 timing 要等下次 Vivado 授權，見 [VIVADO_NEXT_RUN_PLAN_001.md](VIVADO_NEXT_RUN_PLAN_001.md) 的第 2 項。

## 腳本

- `tests/rtl/hpm1_init0/regress.py`：A＋B。
- `tests/rtl/hpm1_init0/combined.py`：D。
- C 使用既有的 `tests/rtl/mailbox_pfs_hold/run.py regress_init0_001 4` 與 `analyze.py`。

## 後續：整板確認（2026-11-24，rtl_rebuild_004）

- 從 RTL 完整重建的整板 `report_cdc` 中，`helix_hpm1_control_0/inst/bridge/startup_armed_reg/D` 的 CDC-1 **已經消失**；整板 CDC-1 由 2 筆降為 1 筆，剩下的是 Xilinx `eth_dma_internal/axi_smc` 內 LUTRAM，參考版本來就有。
  - 註（2026-11-25）：「從 RTL 完整重建」實際上只重新綜合了 HPM1 子 DCP；其餘 116 個子 DCP 沿用 Codex 的既有產物（link／opt／BRAM match 照原流程重做），見 SUBDCP_PROVENANCE_001.md。
- 新同步器 `ctrl_startup_release/release_pipe_reg[0]/CLR` 被 report_cdc 歸為 CDC-9（ASYNC_REG 同步的非同步 reset）。
- 原 `ctrl_reset_event/PRE` 的 CDC-15 在套用 E 段 false_path 後改歸為 **CDC-7 Critical**；分析與處理方案見 [RX_BOARD_TIMING_REVIEW.md](RX_BOARD_TIMING_REVIEW.md) 的「RTL 完整重建（rtl_rebuild_004）」一節，等待使用者決定。
  - 註（2026-11-25）：「從 RTL 完整重建」實際上只重新綜合了 HPM1 子 DCP；其餘 116 個子 DCP 沿用 Codex 的既有產物（link／opt／BRAM match 照原流程重做），見 SUBDCP_PROVENANCE_001.md。
- IP 綜合等效：原版 fabric 的對照件與 Codex IP run 同為 147 LUT／573 FF；src 版 575 FF，多出的 2 個就是新同步器。
- 收據：`results/ps_board_113_integrated_rtl_rebuild_004/RECEIPT.json`、`results/ps_board_113_integrated_rtl_rebuild_004_review_002/REVIEW.json`。
- 2026-11-24 更新：CDC-7 已依使用者決定以 waiver 處理（`tests/rtl/cdc_reset_closure/cdc7_waiver.xdc`），不改 RTL；在 final.dcp 上套用後 report_cdc 只豁免這一個端點，沒有新增 Critical。見 [RX_BOARD_TIMING_REVIEW.md](RX_BOARD_TIMING_REVIEW.md) 的「28 個 WEA 查證與 CDC-7 waiver」。
