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
  - 註（2026-11-25）：「從 RTL 完整重建」實際上只重新綜合了 HPM1 子 DCP；其餘 116 個子 DCP 沿用 Codex 的既有產物（link／opt／BRAM match 照原流程重做），見 SUBDCP_PROVENANCE_001.md。
- 實際耗時：IP 綜合 0.4 分鐘×2、link＋opt 6.7、BRAM match 2.0、impl 28.2（place 4m31s、route 6m05s、phys_opt 1m01s）、補做的 probe／extras／guards 3.0／4.0／6.3 分鐘。峰值約 9.2 GB。上面「時間預估」一節的 2–3 小時已被實測取代。
- **第 1／A 項流程修正**：不再無條件重繞 8 條首級。route_design 在 A 段約束下已讓 8 條達標，現在只重繞 route 後仍為負的首級（`tests/rtl/cdc_reset_closure/eco.tcl` 寫出 `FIRST_STAGE_REROUTE.tsv`）。理由見 [DECISIONS.md](DECISIONS.md)。
- thread：Codex 的 `shared_scope.tcl` 會把 maxThreads 改回 2，自己的 tcl 必須在 source 之後重設；log 已確認為 4 CPU。
- 第 3 項：post-route 不支援 `-force_replication_on_nets`，只有 AggressiveExplore 有效。
- 第 8 項：HPM1 startup_armed 的 CDC-1 已消失；新增 CDC-7（ctrl_reset_event/PRE）待決。

## 提案：veto → RAM 使能上界約束（2026-11-25，草案，未套用）

現行參考 final.dcp 上，`ctrl_owner_fault_reg/C` → `ctrl_write_veto_latch` PRE→Q → 44 ENARDEN 的 Slow 角最大資料延遲為 3.922 ns（WEA 3.908 ns），接近 RF 週期 4.069 ns。mailbox_pfs_hold rebuild004_001 的 816 案是用 VETO_PS 1596／3922 ps 驗證的，所以上界鎖在 **3.922 ns**：之後任何 build 只要超過這個值，就代表 XSim 沒有涵蓋，必須重跑。

困難點：latch 的 C 接 GND，路徑要經過 PRE→Q 的非同步弧，而 Vivado 預設不計時 preset／clear 弧，所以單獨寫一條 `set_max_delay` 不會生效。兩種做法：

- **A（約束）**：在 implementation 與報告的 tcl 中先執行 `config_timing_analysis -enable_preset_clear_arcs true`，再讀入：

  ```tcl
  set_max_delay -datapath_only 3.922 \
    -from [get_cells design_1_i/tx_blocks/helix_tx_owner_0/inst/ctrl_owner_fault_reg] \
    -through [get_pins design_1_i/tx_blocks/helix_tx_owner_0/inst/ctrl_write_veto_latch/Q] \
    -to [get_pins -of_objects [get_cells -hier -filter {REF_NAME =~ RAMB* && NAME =~ */helix_tx_owner_0/inst/buffer/*}] -filter {REF_PIN_NAME == ENARDEN || REF_PIN_NAME =~ WEA*}]
  ```

  代價：開啟 preset／clear 弧會讓全板其他非同步路徑也開始計時，可能冒出大量新路徑，需要先在唯讀 DCP 上評估一次。
- **B（建置後關卡，建議先用）**：不改全板分析設定，在每次 route 之後執行 veto.tcl 的量測（`VETO_RAM.tsv`），任一 Slow／max 的 ENARDEN 或 WEA 超過 3.922 ns，就讓建置腳本判定失敗。veto 越早到只會越早封鎖寫入，屬安全方向，所以不設下界。

建議：B 立即納入合併重建；A 等唯讀評估完全板影響後再決定。

> 決定（2026-11-25）：採用 B，已寫進建置腳本：`tests/rtl/rtl_rebuild/veto_gate.py`，由 `run.py` 在 impl 之後呼叫，量測不完整也判失敗。用 rtl_rebuild_004_review_002 的 VETO_RAM.tsv 測試，結果 PASS（最差 ENARDEN 3,922 ps）；另用兩份人工改過的輸入測試失敗情形：一份把某一列改成 3,923 ps，一份刪掉所有 ENARDEN 列，兩份都判 FAIL。A 暫不採用。合併重建計畫的其他更新（TIMING-7、大範圍例外、MTS）要等等效驗證通過、唯讀開 DCP 調查之後才寫。

## 提案：第 7 列 RTL 修正＋veto 約束的合併重建（2026-11-25，計畫，未執行）

前提：[SUBDCP_PROVENANCE_001.md](SUBDCP_PROVENANCE_001.md) 的原始碼納入 git 計畫已經使用者確認並完成，而且 stream manager 子件的 git 版原始碼已通過 OOC 等效。

1. **RTL**：在 git 版 `stream_manager_rx_owner.sv` 套用第 7 列的 diff（`legacy_slot_recv` 在 UDP 時脈域暫存一拍，見 [CDC_CRITICAL_REVIEW_001.md](CDC_CRITICAL_REVIEW_001.md)）。
2. **OOC 等效**：stream manager 子件以 project 模式綜合兩份——未修改版（必須與現有子 DCP utilization 逐項相同）與修改版（預期只多 1 個 FF）。
3. **XSim 回歸**：
   - stream manager 的 legacy／descriptor 測台；
   - ps_context_combined_tb（比照 ps_hpm1_init0_combined_001，約 3.5 小時）；
   - 同源 027 兩格 SID1 聯測。
4. **完整重建**：沿用 `tests/rtl/rtl_rebuild/` 流程，只換 stream manager 子 DCP（HPM1 維持現版），incremental 參考現行 final.dcp（`5f290515…`）；XDC＝qualified.xdc＋closure.xdc（A–E、E2、CDC-7＋20 筆 waiver）。首級只重繞 route 後仍為負者。
5. **報告與關卡**：timing summary、report_cdc（預期 Critical 0）、DRC、route status、report_methodology、check_timing、例外覆蓋、MTBF；guards readback（10 表、BRAM66、692 列）並與 5f290515 比較；veto 兩角量測與 B 關卡；mailbox_pfs_hold XSim 816 案（新飛行）。
6. **預估時間**：OOC 2 分鐘；XSim 回歸約 25 分鐘（不含 combined）；027 聯測依 Codex 紀錄另計；link＋opt 7 分鐘、match 2 分鐘、impl 約 30 分鐘；readback 與審查約 20 分鐘；mailbox XSim 約 23 分鐘。合計約 2 小時，含 combined 約 5.5 小時。
7. **WNS 變負時的處理**：
   - 先看違例端點是否在修改範圍（stream manager／packetizer）內。
   - 流程內的 post-route phys_opt（AggressiveExplore）之後仍為負：只對違例腳做一次 `route_design -unroute -pins` 加 `-delay` 重繞。
   - 仍為負：不採用，現行參考維持 5f290515，回報違例清單與 RTL 選項；不放寬任何約束、不新增例外。

## 合併重建追加：PFS1 watchdog 改為 12,500,000 cycles（W-a，2026-11-25 決定，計畫，未執行）

依據：[WATCHDOG_TIMEOUT_REVIEW_001.md](WATCHDOG_TIMEOUT_REVIEW_001.md)。決定與理由見 DECISIONS 2026-11-25。上面的合併重建原本只換 stream manager 子 DCP；加入這一項後，**PFS1 子 DCP 也要換**，所以 incremental 會有兩個子件改變。

### 修改點：參數，不改 RTL

`WATCHDOG_TIMEOUT_CYCLES` 的值一路傳下去：BD → xci → BD 產生的 wrapper → mount → route → watchdog，RTL 原始碼都沒有寫死這個值。

| 位置 | 現值 | 新值 |
| --- | --- | --- |
| `board/bd/design/design_1.bd`：helix_pfs1_0 的 `WATCHDOG_TIMEOUT_CYCLES`（第 27666 行） | 96 | 12500000 |
| `board/bd/design/ip/design_1_helix_pfs1_0_1/design_1_helix_pfs1_0_1.xci`：component_parameters 與 model_parameters | 96 | 12500000 |
| BD 產生的 wrapper `design_1_helix_pfs1_0_1.v`：`CORE_GENERATION_INFO` 與 `.WATCHDOG_TIMEOUT_CYCLES(96)` 兩處 | 96 | 12500000 |

- wrapper 是 PFS1 綜合流程的第 1 個 tclargs（`board/rtl/helix_pfs1_0/design_1_helix_pfs1_0_1.v`）。新 wrapper 應由 Vivado 依改過的 BD 重新產生（project 模式對 helix_pfs1_0 cell `generate_target`），再和舊 wrapper 做 diff：**只允許上表兩處不同**，其他差異一律停下回報。
- 新的 BD、xci、wrapper 都另存為新檔放進 board/，不覆寫現有版本，並在 MANIFEST 加新列。之後匯出 XSA 時，BD 參數必須和網表一致。
- watchdog 的計數器與比較是 32 位元，12,500,000 放得下（上限約 34 s）；RTL 只要求值 ≥ 8。

### PFS1 子件的產生流程

- PROVENANCE 把 PFS1 標為 `PRODUCED_BY_STAGE_NO_RUN_SCRIPT`，但流程已經依 `results/ps_board_012_49_pfs_udp_terminal_native_001/INPUT.json` 重建，寫在 `board/RECIPES.json` 的 `design_1_i/helix_pfs1_0`：
  - 腳本：`native.tcl`，參數 `native` 加 7 個 RTL 檔。
  - 工作目錄：該 stage 的 `work/`；輸出 `native_pfs.dcp`。
  - 核對：INPUT.json 的 native 指令和 `native/COMMAND.json` 完全相同；7 個參數檔的路徑與 SHA 都和 INPUT.json 釘選的一致；該次產出的 `native_pfs.dcp` 和參考版本使用的 PFS1 子 DCP SHA 相同。這些都記在 `reconstructed_from`。
- 前提：未修改版先在 board_equiv（只用 board/ 的檔案）重跑，必須 EQUIVALENT，才換新 wrapper 重跑。
- 修改版的預期：只有 watchdog 的比較常數與相關 LUT 改變，FF 數不變。utilization 差異逐項列出；FF 數有變就停下回報。

### 驗證項目（PFS1 部分）

1. **watchdog 邊界 XSim**（單元，`ps_sideband_watchdog_emio_candidate_002`）：
   - 小值覆寫：以 `TIMEOUT_CYCLES=16` 跑。武裝後在 age 剛好 = TIMEOUT−1 的那一拍送出心跳（同拍心跳優先，不應有 F_TIMEOUT），以及晚一拍送出（應在 age = TIMEOUT−1 那一拍設 F_TIMEOUT＝32）。兩個案例都要計入 3 級同步延遲。
   - 實值：以 `TIMEOUT_CYCLES=12500000` 再跑一次「剛好趕上／剛好逾時」兩個案例。125 MHz 下各約 100 ms 的模擬時間，只模擬 watchdog 單元。
2. **arm_drop XSim**：重跑 `ps_board_027_watchdog_arm_drop`（上次 `_002` 結果 `VERIFIED_ROUTE_027_ARM_DROP_ASYNC_DAC_RESET_BOUNDARY_XSIM`）。換成新 wrapper 與新常數後，ARM 掉落造成的 DAC 非同步 reset 邊界、停鐘與 warm reset 案例必須全部通過。
3. **watchdog_windows**：重跑 `ps_board_033_watchdog_windows`。注意這一項是在 routed DCP 上量 watchdog bits 5／6 → 兩個 RF CLR 的 recovery／removal 窗口（STA），**不是 XSim**。在新的 routed DCP 上量，並和 `_001` 比較；窗口變差就逐筆列出。
4. **網表常數檢查**（確認 12,500,000 真的進了網表）：
   - (a) 修改版 PFS1 綜合 log 必須出現 `TIMEOUT_CYCLES bound to: 12500000`（以及上層的 `WATCHDOG_TIMEOUT_CYCLES`），不能出現 96。
   - (b) 用修改版子 DCP 的 `write_verilog -mode funcsim` 網表跑一次 XSim：武裝後不送心跳，F_TIMEOUT 必須在第 12,499,999 個計數拍之後（加同步延遲）才出現，之前不能出現；這樣比對的是實際 LUT／FF，不是 RTL 參數。
   - (c) 整板 routed DCP 上，`.../watchdog/age_cycles_reg[*]` 仍是 32 個 FF。
5. **mailbox_pfs_hold XSim 816 案**：`local_owner_fault` 接 0，預期不受影響，仍要跑一次確認。
6. **readback／CDC**：比照 review_002 的 10 張固定表、BRAM66、ADC valid PIP、UDP skew。report_cdc 套用 21 筆 waiver，第 2、3 列（`watchdog/armed_reg` → `pfs_release_to_dac`）的端點必須不變；WNS ≥ 0、違例 0。

### 韌體 config_009 靜態檢查（草案）

心跳最壞間隔必須小於 TIMEOUT 的 2/3。用整數運算，不用浮點：

```c
/* PFS1 watchdog: must match the BD/netlist value (WATCHDOG_TIMEOUT_REVIEW_001.md, W-a). */
#define PFS1_WATCHDOG_TIMEOUT_CYCLES   12500000ULL
#define PFS1_MONITOR_CLK_HZ            124998749ULL   /* pl_clk1 actual (PSU__CRL_APB__PL1_REF_CTRL__ACT_FREQMHZ) */
/* worst gap = heartbeat_period + operation_budget + heartbeat_lateness + one tick */
#define PSAPP_HB_WORST_GAP_US(c) ((uint64_t)(c)->heartbeat_period_us + (c)->operation_budget_us + \
                                  (c)->heartbeat_lateness_us + 1000000ULL / configTICK_RATE_HZ)
/* gap_us < (2/3) * TIMEOUT / f  <=>  3 * gap_us * f < 2 * TIMEOUT * 1e6 */
#define PSAPP_HB_GAP_OK(gap_us) (3ULL * (gap_us) * PFS1_MONITOR_CLK_HZ < 2ULL * PFS1_WATCHDOG_TIMEOUT_CYCLES * 1000000ULL)
```

- config_009 的數值是編譯期常數時，用 `_Static_assert(PSAPP_HB_GAP_OK(...))` 擋在編譯期；同時在開機設定驗證中再檢查一次，不通過就進 fatal、不武裝。另外在 Host 模型測試加兩個案例：邊界通過、邊界失敗。
- 現行 owner 設定：25,000＋25,000＋1,000＋10,000（tick 100 Hz）＝61,000 µs；2/3 × 100,000 µs ≈ 66,667 µs，**可以通過，但只剩約 5.7 ms 餘裕**。之後只要加長任何一項（例如 operation_budget），這條檢查就會失敗，屬預期行為。
- 64 位元不會溢位：3 × 61,000 × 124,998,749 ≈ 2.3×10¹³。
- 這是草案，不屬於這次 Vivado 重建。韌體端由另一個對話實作；上板前必須先有這條檢查。

### 時間增量（估計）

PFS1 OOC 兩份（未修改版與修改版）約 5 分鐘；wrapper 重新產生約 5 分鐘；watchdog 單元 XSim（小值加實值）約 10–20 分鐘；funcsim 網表 XSim 約 20–40 分鐘（100 ms 模擬時間，需要實測）；arm_drop 重跑依 `_002` 紀錄；watchdog_windows 約 10 分鐘。整板 impl 時間不變。新的參考 DCP 產生後，另寫凍結文件取代 5f290515。

## 合併重建預留：S0-1 的 PL 端修正（待 XSim 確認，未決定）

- 問題（推論）：FSBL 載入 bitstream 後的 PL reset 脈衝（pl_resetn0 先高約 1 µs、再低約 1 µs、再高）比 proc_sys_reset 的釋放延遲（約 0.4–0.5 µs）長。PFS1 可能先看到一次啟動，再把低脈衝記成黏滯的 warm reset（CSR `local_faults` bit0）與 watchdog `F_PS_RESET`，使 `run_udp_resetn` 一直為低，Ethernet 與控制路徑停在 reset。說明見 [WATCHDOG_TIMEOUT_REVIEW_001.md](WATCHDOG_TIMEOUT_REVIEW_001.md) 的更正註記，以及 `results/stage0_bitstream_001/LAB_CHECKLIST_STAGE0.md` 開頭一節。
- 狀態：韌體對話正在用 XSim 確認。結果和修正方向由使用者告知後才寫入本節；在那之前，本節不列任何 RTL 或參數修改，也不影響上面各節的範圍。
- 併入時要補的內容：修改點（PFS1 子件 RTL 或參數，經 board/ 的流程重新產生）、XSim 驗證（FSBL 實際的 PL reset 波形、冷開機與 warm reset 兩種情形）、與 W-a 同一次 PFS1 重新綜合的關係，以及對 CDC 第 2、3 列 waiver 端點的影響。

## 時程：合併重建與 Stage 0（2026-11-25 排定）

目標：Stage 0 在 **2026-11-30（一）晚上**進行。合併重建在 **11/27（五）**前完成，Stage 0 改用重建後的 bitstream。使用者原文寫「11/28（五）」，但 2026-11-28 是星期六，先以 11/27 排程，待確認。趕不上就用現有的 Stage 0 BOOT（5f290515），必要時再加上選項 C 的 FSBL 備案。

| 日期 | 工作 | 需要使用者 | 機器時間（估） |
| --- | --- | --- | --- |
| 11/25（三） | ① 等效驗證剩下 4 個（tx_native_lifetime、tx_owner、ups_cfg_guard、udp_stack）；② 唯讀開 final.dcp 調查 TIMING-7、大範圍例外、MTS；③ 依調查結果補完合併重建計畫，送審 | IP cache 與子件相依兩項決定、白名單；③ 之後授權重建 | ① 約 1 小時；② 1–2 小時 |
| 11/26（四） | 準備重建輸入：stream manager 第 7 列 RTL 修正；PFS1 W-a 的 BD、xci、wrapper 重新產生；約束（TIMING-7、第 15 列、GPIO 輸出、例外處理）。修改前後的 OOC 等效比對；XSim 回歸（stream manager、watchdog 邊界、arm_drop、mailbox 816）。晚上開始整板 link／opt／match／impl | **中午前**：S0-1 是否併入（需要韌體對話的 XSim 結果）；重建授權 | OOC 約 10 分鐘；XSim 約 1 小時；impl 約 1 小時 |
| 11/27（五） | 審查：readback 10 表、BRAM66、CDC（21 筆 waiver）、veto B 關卡、watchdog_windows、網表常數檢查、combined XSim（約 3.5 小時，與審查並行）。WNS 為負時只依第 7 點處理一次。通過後由使用者決定是否升格，並寫凍結文件 | 升格決定；bitstream／XSA／BOOT 匯出授權 | 審查約 1 小時；匯出與 BOOT 約 1 小時 |
| **11/27 晚上：是否改用重建版的判斷點** | 只有在重建通過、使用者同意升格、新的 BOOT 已核對時，Stage 0 才改用重建版；否則改用現有的 Stage 0 BOOT | 判斷 | — |
| 11/28–29 | 緩衝：補文件、整理 lab 清單；失敗時準備選項 C 的 FSBL 備案 | — | — |
| 11/30（一）晚上 | Stage 0（lab） | 寫 SD、上電等當次授權 | — |

對 Stage 0 的實際影響：
- Stage 0 用的是舊 app。它不會武裝 watchdog（ARM 一直是 0），所以 **W-a 不會改變 Stage 0 看到的行為**；第 7 列的修正也不在 Stage 0 的驗證範圍內。
- 重建版對 Stage 0 真正有差的，只有 **S0-1 的 PL 端修正**，而且前提是它被併入並通過 XSim。如果 S0-1 沒有併入，重建版和現有 Stage 0 BOOT 在 S0-1 上的風險相同，兩者都可能需要選項 C 的 FSBL 備案。
- 因此 11/26 中午 S0-1 的決定，就決定了「等重建版」是否值得。不併入 S0-1 的話，Stage 0 用現有 BOOT 並準備好選項 C，風險較低。

## 已拆成重建 A／B（2026-11-25）

> 本檔「第 7 列 RTL 修正＋veto 約束的合併重建」「合併重建追加：W-a」「合併重建預留：S0-1」「時程」各節，已被 [VIVADO_REBUILD_A_PLAN_001.md](VIVADO_REBUILD_A_PLAN_001.md)（W-a＋S0-1 F2＋veto B，11/27 前完成）與 [VIVADO_REBUILD_B_PLAN_001.md](VIVADO_REBUILD_B_PLAN_001.md)（第 7 列、TIMING-7、第 15 列、GPIO，回 lab 之後）取代。上面的原文保留，但不再作為執行依據。日期也更正：11/27 是星期五，11/28（六）為緩衝，11/29（日）20:00 凍結 lab 產物。
