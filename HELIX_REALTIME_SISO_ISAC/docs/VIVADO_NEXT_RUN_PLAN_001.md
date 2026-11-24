# 下次 Vivado 授權執行計畫 — 001

狀態：等待授權。本文件只是計畫，尚未執行任何 Vivado、DCP 或 implementation 步驟。
依據：[CONSTRAINT_OFFLINE_REVIEW_001.md](CONSTRAINT_OFFLINE_REVIEW_001.md)、[HPM1_STARTUP_FIX_001.md](HPM1_STARTUP_FIX_001.md)。

## 執行清單（8 項）

1. **約束**：套用 `results/ps_board_113_integrated_constraint_offline_review_001/CDC_RESET_CONSTRAINTS_DRAFT.xdc` 的 A–D 段。
   - A：8 條首級 datapath-only 4.069 ns。
   - B：HPM1 `target_release`、SID1 `adc_raw_release` 的 CLR。
   - C：PFS 兩個 PRE 的方向限定例外。
   - D：manager `source_hold`→`rf_stop_latch/PRE`。
2. **HPM1 RTL**：以 `src/.../ps_control_fabric_three_pages.sv`（startup_armed 改由 `legacy_domain_reset_release` 同步）重新產生 HPM1 子 DCP，並啟用草案 E 段（`ctrl_reset_event/PRE`）。
3. **同時脈域 7 筆（只用工具層，不改 RTL 管線）**：
   - BRAM 20 四腳：比照 BRAM 21 的局部繞線或 Pblock；寫入使能 net 以 `max_fanout` 或 phys_opt 做 fanout 複製。
   - RXR 兩腳、TXbuildGrid 一腳：post-route `phys_opt_design`。
   - 跑完後仍為負的，再提出 RTL 方案。
4. **原生 link／opt／place／route 之後的報告**：
   - `report_timing_summary`、`report_cdc -details`、`report_exceptions -coverage` 與 `-ignored`、`report_route_status`、DRC。
   - 10 張固定表、BRAM66、44 RAM 的 692 列 readback。
   - 以上都和 20656f34 比較。
5. **veto→RAM 使能**：`ctrl_owner_fault_reg/C` → `ctrl_write_veto_latch` PRE→Q → 44 個 ENARDEN／WEA，以及 `published_reg[*]` 的 D／CE／R，取兩角 max／min。
6. **核對**：
   - C 段 fall 方向的極性（路徑上有 4 級 LUT）。
   - manager 實際掛載的 `fifo_restart` 版本。
   - CDC 報告中 clk_out1／clk_out2 段落標籤的抽樣。
7. **新版首級飛行回填**：用新版首級飛行時間重跑 `tests/rtl/mailbox_pfs_hold` 的 XSim 矩陣（816 案）。
8. **CDC-1 清點**：確認 `report_cdc` 中 HPM1 `startup_armed` 的 CDC-1 已經消失，並列出所有剩下的 CDC-1 端點。

## 起點與目錄

- **參考版本**：`results/ps_board_113_integrated_three_first_stages_001/work/qualified.dcp`，sha256 `20656f347d142431d7f695c360da0b26083eb7710e916c17e7183f93eecf5ac0`。只讀，作為 incremental place／route 的參考。
- **子件**：沿用 20656f34 的 117 個子 DCP。只替換 HPM1 子件，並在新目錄重新 OOC 綜合。
- **新目錄**：`results/ps_board_113_integrated_cdc_reset_closure_001/`，執行前必須不存在。所有 `write_checkpoint`、報告與 xdc 都只寫在這個目錄底下。

## 不覆寫的保證

- 執行前後各計算一次 20656f34 DCP 與 `three_first_stages_001/work/` 全部檔案的 SHA-256，兩次必須相同。
- 參考 DCP 只用 `open_checkpoint` 或 `read_checkpoint -incremental` 讀入，不對其路徑寫入。
- tcl 腳本內的 `write_checkpoint`／`write_xdc`／報告路徑一律寫相對路徑，cwd 固定為新目錄的 `work/`。`-force` 只能用在新目錄。
- 不執行 `recover-docs`，不覆寫任何既有 results 根目錄。分析腳本只寫新目錄。
- results/ 內的 hardlink 檔（IP 生成檔）只讀不改；需要的 IP 產物複製到新目錄後再使用。

## 時間、記憶體與 thread 預估

依據 20656f34 同一套 117 子件流程的歷史 log。

| 步驟 | 歷史實測 | 預估 |
|---|---|---|
| HPM1 子件 OOC 綜合 | 1–2 min，2.6–4.3 GB | 5 min |
| link_design＋opt_design | 14 min，9.3 GB | 15–20 min |
| place_design（incremental） | 8 min，8.3 GB | 10–15 min |
| route_design（incremental） | 35 min，9.2 GB | 35–50 min |
| post-route phys_opt＋BRAM 20 局部處理 | 未實測 | 15–30 min |
| 報告與 readback（一次開檔） | 6–17 min，6.2–8.3 GB | 20–30 min |
| XSim 回填（816 案，4 分片） | 約 25 min | 25 min |

- **合計**：約 2–3 小時。若 incremental 參考失效、改走非 incremental 的完整 place／route，可能增加到 3–5 小時。
- **峰值記憶體**：約 10 GB（route）。完整 place／route 最多預估 12–14 GB。主機共 62 GB，目前可用約 37 GB。
- **thread**：`set_param general.maxThreads 4`（place 可到 6）。主機 20 核，與學弟共用，不用滿。
- **license**：需要 Implementation／Synthesis 授權。若遇到 license 錯誤，歸類為 BLOCKED，不重試。

## 執行前檢查

1. 用 `ps` 確認沒有其他人的 Vivado 在跑，特別是 m114064552，並回報結果。
2. 確認 `free -g` 可用記憶體大於 20 GB。
3. 確認新目錄不存在，並記錄參考 DCP 的 sha256。
4. resume-check 必須為 CONSISTENT。

## 執行結果與流程修正（2026-11-24）

- 依本計畫先在 20656f34 拷貝上做 ECO，連續 8 次失敗後停止，見 [CDC_RESET_CLOSURE_ATTEMPTS_001.md](CDC_RESET_CLOSURE_ATTEMPTS_001.md)；改走從 RTL 完整重建（`tests/rtl/rtl_rebuild/`），rtl_rebuild_004 完成 implementation，WNS +0.001 ns、違例 0。
- 實際耗時：IP 綜合 0.4 分鐘×2、link＋opt 6.7、BRAM match 2.0、impl 28.2（place 4m31s、route 6m05s、phys_opt 1m01s）、補做的 probe／extras／guards 3.0／4.0／6.3 分鐘。峰值約 9.2 GB。上面「時間預估」一節的 2–3 小時已被實測取代。
- **第 1／A 項流程修正**：不再無條件重繞 8 條首級。route_design 在 A 段約束下已讓 8 條達標，現在只重繞 route 後仍為負的首級（`tests/rtl/cdc_reset_closure/eco.tcl` 寫出 `FIRST_STAGE_REROUTE.tsv`）。理由見 [DECISIONS.md](DECISIONS.md)。
- thread：Codex 的 `shared_scope.tcl` 會把 maxThreads 改回 2，自己的 tcl 必須在 source 之後重設；log 已確認為 4 CPU。
- 第 3 項：post-route 不支援 `-force_replication_on_nets`，只有 AggressiveExplore 有效。
- 第 8 項：HPM1 startup_armed 的 CDC-1 已消失；新增 CDC-7（ctrl_reset_event/PRE）待決。
