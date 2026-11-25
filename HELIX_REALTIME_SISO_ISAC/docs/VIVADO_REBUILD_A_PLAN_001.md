# 重建 A 計畫 — PFS1 watchdog W-a＋S0-1 F2＋veto B 關卡

日期：2026-11-25。依使用者決定，把原本的合併重建（[VIVADO_NEXT_RUN_PLAN_001.md](VIVADO_NEXT_RUN_PLAN_001.md)）拆成兩次。拆分的理由是現行參考的 WNS 只有 +0.001 ns，而且對 Stage 0 真正有影響的只有 S0-1。本計畫是**重建 A**，要在 **11/27（五）晚上前完成**；第 7 列、TIMING-7、第 15 列、GPIO 等項目放在 [重建 B](VIVADO_REBUILD_B_PLAN_001.md)。

## 範圍

| 項目 | 內容 | 依據 |
| --- | --- | --- |
| W-a | PFS1 `WATCHDOG_TIMEOUT_CYCLES` 96 → 12,500,000（約 100 ms） | [WATCHDOG_TIMEOUT_REVIEW_001.md](WATCHDOG_TIMEOUT_REVIEW_001.md)；DECISIONS 2026-11-25 |
| F2 | S0-1 的 PL 端修正，改 PFS1 與 HPM1 兩個子件 | 韌體對話交付（`results/pfs1_f2_candidate_001/`，預計 11/26 中午前：RTL、diff、XSim 收據、OOC 試綜合） |
| veto B | 建置後量測 veto 到 RAM 使能的延遲，Slow／max 超過 3,922 ps 或量測不完整，就判建置失敗 | `tests/rtl/rtl_rebuild/veto_gate.py`（已實作、已測試） |

不在範圍內：第 7 列 RTL、TIMING-7、第 15 列、GPIO 約束、大範圍例外與 MTS 時脈（都放重建 B）。

## 輸入：board/ 加上重建 A 的覆蓋層

- 參考版本的原始碼（board/，git，29 個子件已有 27 個 EQUIVALENT、1 個 ACCEPTED_EQUIVALENT）**保持不動**，否則等效驗證就失去可重現性。
- 重建 A 的修改另外放在 `board/rebuild_a/`，用 `board/rebuild_a/OVERLAY.tsv` 記錄每個檔取代哪一個原始路徑，以及雙方的 SHA。重跑時先依 MANIFEST 建好鏡像樹，再套用覆蓋層。每個被取代的原始檔，SHA 必須和 MANIFEST 一致，否則就停。
- 覆蓋層內容：
  1. **W-a 的 PFS1 wrapper**：`design_1_helix_pfs1_0_1.v`（PFS1 綜合的第 1 個參數）。
  2. **F2 的 RTL**：收到韌體對話交付的 RTL 之後才加入，PFS1 與 HPM1 各自受影響的檔案。
  3. **BD 與 xci 的參數**：`design_1.bd` 第 27666 行，以及 `design_1_helix_pfs1_0_1.xci` 的 component／model parameters，都改成 12500000。這兩份是給之後匯出 XSA 用的原始資料，**重建 A 的 link 不讀它們**，原因見下。

### W-a wrapper 的產生方式（更正原計畫）

原計畫寫的是「由 Vivado 依改過的 BD 重新產生 wrapper」。實際做不到：module reference IP 不能脫離 BD 單獨 `generate_target`；而重新產生 BD 需要整個 BD 專案（HELIX.xpr 與所有 IP 輸出），這些不在 board/。因此改成：

1. 把 wrapper 裡 `96` 的兩處（`CORE_GENERATION_INFO` 字串，以及 `.WATCHDOG_TIMEOUT_CYCLES(96)`）文字替換成 12500000。
2. 替換後和原檔做 diff：**只允許這兩行不同**，否則就停。
3. 用網表常數檢查確認 12,500,000 真的進了網表（見「驗證」）。

已知限制：重建 A 的 link 沿用 rtl_rebuild_004 的專案複本，它的 BD 仍然寫著 96。所以之後從新的 DCP 匯出的 XSA／hwh，PFS1 的參數欄位可能仍顯示 96，網表本身則是 12,500,000。韌體端不能從 hwh 讀這個值，config_009 要用自己的常數。這一點會在匯出前提醒韌體對話。

## 子件重新綜合

| 子件 | 流程（board/RECIPES.json） | 參考子 DCP | 修改 |
| --- | --- | --- | --- |
| PFS1（`design_1_i/helix_pfs1_0`） | `native.tcl native <7 個 RTL>`，工作目錄 `ps_board_012_49_pfs_udp_terminal_native_001/work`（依 INPUT.json 重建，未修改版已 EQUIVALENT） | `design_1_helix_pfs1_0_1.dcp`（a2fcfb40…） | W-a wrapper＋F2 |
| HPM1（`design_1_i/helix_hpm1_control_0`） | `synth_ip.tcl`，參數取自 `rtl_rebuild_004/ip/synth_candidate/COMMAND.json`（未修改版已 EQUIVALENT） | `candidate_hpm1.dcp`（6c64f44f…） | F2 |

- 兩個子件都在新目錄 `results/ps_board_113_integrated_rebuild_a_001/children/` 下，用「鏡像樹＋覆蓋層」重跑，工具沿用 `board_equiv.py` 的 replay（新增覆蓋層參數）。
- OOC 檢查：
  - utilization 逐項列出差異。只有 W-a 時 FF 數不應改變（計數器本來就是 32 位元）。
  - F2 造成的差異，要和韌體對話 OOC 試綜合的結果一致；不一致就停。
  - PFS1 綜合 log 必須出現 `TIMEOUT_CYCLES bound to: 12500000`，不能出現 96。
  - F2 的穩定期參數也要在綜合 log 找到實際值。

## XSim 回歸（收到 F2 之後）

沿用各項既有收據裡記錄的 compile／elaborate／simulate 指令（`COMMAND.json`），只把受修改的 RTL 換成覆蓋層的版本，各自放進新目錄。替換工具為 `tests/rtl/rtl_rebuild/xsim_replay.py`（今天準備、未執行），每一項也會先用未修改的 RTL 重跑一次，確認工具本身能重現原收據的結果。

| 項目 | 既有收據 | 備註 |
| --- | --- | --- |
| watchdog arm_drop | `ps_board_027_watchdog_arm_drop_002`（VERIFIED_ROUTE_027_ARM_DROP_ASYNC_DAC_RESET_BOUNDARY_XSIM） | |
| watchdog 邊界（新） | — | 單元 TB：`TIMEOUT_CYCLES=16`，剛好趕上／剛好逾時；另以 12,500,000 實值再跑一次 |
| PFS startup | `ps_pfs_startup_cdc_xsim_synth_001`（PASS_PFS_STARTUP_AND_IRQ_CDC_WITH_ASYNCHRONOUS_FENCES） | F2 的主要對象 |
| PFS raw lifetime | `ps_pfs_raw_lifetime_cdc_001`（PASS_PFS_RAW_LIFETIME_LOCAL_RELEASE_AND_STOPPED_CLOCKS） | |
| PFS udp terminal | `ps_board_012_49_pfs_udp_terminal_xsim_001`（VERIFIED_PFS_UDP_TERMINAL_WITH_ADOPTED_WRAPPER） | 換成新的 wrapper |
| FPD ATB fence | `ps_fpd_atb_fence_xsim_001`（PASS_FPD_ATB_PFS_RTL_FENCE_WITH_STOPPED_CLOCKS） | |
| mailbox_pfs_hold 816 案 | `tests/rtl/mailbox_pfs_hold`（rebuild004_001：816／816） | 用新的 routed 飛行時間再跑一次 |
| HPM1 init0 | `tests/rtl/hpm1_init0`（ps_hpm1_init0_regression_001） | F2 改到 HPM1 |
| combined context | `ps_hpm1_init0_combined_001` 的設定（約 3.5 小時） | 和整板重建同時跑 |

- 穩定期參數：F2 的穩定期如果太長、模擬跑不完，可以在 TB 覆寫成較小的值。每次覆寫都要記錄在收據裡，而且實值一定要另外做網表常數檢查。
- watchdog_windows（`ps_board_033_watchdog_windows_001`）是在 routed DCP 上量時序，不是 XSim，放在下面的關卡做。

### 回歸覆蓋的實際 RTL（2026-11-25 核對，重要）

逐一比對各項既有回歸編譯的原始碼 SHA 和 final.dcp 的 PFS1／HPM1 原始碼（board/MANIFEST）：

| 回歸 | 和 final.dcp 相同的 PFS1／HPM1 原始碼 | 用的是較早候選版本的檔案 |
| --- | --- | --- |
| udp terminal（`ps_board_012_49_pfs_udp_terminal_xsim_001`） | 7 個：wrapper、mount／route／fence 的 shared_s02、watchdog、status_csr、reset_release | — |
| arm_drop（`ps_board_027_watchdog_arm_drop_002`） | 2 個：watchdog、reset_release | — |
| PFS startup（`ps_pfs_startup_cdc_xsim_synth_001`） | 2 個：reset_release、status_csr | `ps_pfs1_bd_mount_candidate_001`、`ps_pl_emergency_route_emio_feedback_candidate_005`、`platform_fault_fence_emergency_candidate_003`、另一版 watchdog |
| PFS raw lifetime（`ps_pfs_raw_lifetime_cdc_001`） | 同上 2 個 | 同上 |

- 意思是：PFS startup 與 raw lifetime 這兩項測的是 shared_s02 之前的候選版本，**不是 final.dcp 實際的 PFS1**。只把 F2 的檔案換進去並不能直接重跑；要嘛把 TB 移植到 shared_s02 系列（模組名稱與埠可能不同），要嘛由韌體對話的 F2 XSim 直接以 shared_s02 系列為對象。
- 處理方式：收到 F2 時先看它的 XSim 收據是以哪一版為對象。如果是 shared_s02 系列，startup／raw lifetime 以韌體對話的收據為準，我這邊重跑 udp terminal、arm_drop、mailbox_pfs_hold、HPM1 init0、combined；如果不是，就回報，由使用者決定要不要移植 TB。移植屬於計畫外的工作，不會自行進行。

## 網表常數檢查

1. W-a：(a) PFS1 綜合 log 出現 `TIMEOUT_CYCLES bound to: 12500000`；(b) 用修改後子 DCP 的 `write_verilog -mode funcsim` 網表跑 XSim：武裝後不送心跳，F_TIMEOUT 必須在第 12,499,999 個計數拍之後（加 3 級同步）才出現，之前不能出現；(c) 整板 routed DCP 上 `watchdog/age_cycles_reg[*]` 仍是 32 個 FF。
2. F2 穩定期參數：同樣做「綜合 log＋funcsim 網表模擬」兩項。funcsim 網表模擬用**實值**，不覆寫。

## 整板重建

- 新目錄 `results/ps_board_113_integrated_rebuild_a_001/`，執行前不得存在。
- 起點沿用 rtl_rebuild_004 的 link 輸入。**只換兩個子 DCP**：HPM1 與 PFS1，換之前核對原檔 SHA。link／opt → BRAM match → impl。incremental 參考現行 final.dcp（5f290515）。
- XDC：qualified.xdc，加上現行產生器產生的 closure.xdc（A–E、E2、CDC-7 與 20 筆 waiver）。首級只重繞 route 後仍為負的那些。
- 工具：`tests/rtl/rtl_rebuild/run.py` 目前寫死只換 HPM1、ROOT 也寫死，要另寫 `rebuild_a.py`。換子件的方式、veto B 關卡與 guards 量測都沿用 run.py。

## 關卡（全部通過才算重建完成）

1. timing：WNS ≥ 0，setup／hold／recovery／removal 違例為 0；route 全繞通、DRC 0。
2. veto B：`veto_gate.py` PASS（Slow／max ≤ 3,922 ps，量測完整）。
3. CDC：套用 CDC-7 與 20 筆 waiver 後，Critical **只能是已審查的第 7 列**；出現任何新的 Critical 或新的 CDC 類別就停下回報。第 2、3 列（`watchdog/armed_reg` → `pfs_release_to_dac`）的端點必須不變。
4. readback 對照 5f290515：比照 review_002，10 張固定表、BRAM66、ADC valid 21 PIP、692 列 bank 身分、UDP skew。
5. watchdog_windows：在新的 routed DCP 上重量 bits 5／6 → 兩個 RF CLR 的 recovery／removal 窗口，和 `_001` 比較。
6. 網表常數檢查（W-a、F2）通過；上面列出的 XSim 回歸全部通過。

WNS 為負時：只對違例的腳做一次 `route_design -unroute -pins` 加 `-delay` 重繞；仍為負就不採用，回報違例清單，不放寬約束、不新增例外。

## 授權與停止條件（使用者 2026-11-25 指示）

- **有條件的預先授權**：收到 F2 之後，如果「XSim 回歸、OOC 檢查、網表常數檢查」全部通過，而且執行前檢查也都通過，就可以直接開始整板重建 A，不用等使用者回覆。執行前檢查包括：韌體對話與學弟都沒有在跑 Vivado、可用記憶體 > 20 GB、新目錄不存在、resume-check 為 CONSISTENT。
- 照現有規則：需要計畫外的網表修改，或同一步驟連續失敗 3 次，就停下回報。
- 不產生 bitstream、不做 BOOT、不碰板卡。
- 結果**不自動升格**，回報給使用者決定。Stage 0b 的 bitstream 與 BOOT 由韌體對話匯出。

## 時程

| 時間 | 工作 |
| --- | --- |
| 11/25（三） | 等效驗證收尾；準備覆蓋層、W-a wrapper 與 diff 檢查、`xsim_replay.py`、`rebuild_a.py`（只準備、不執行）。時間允許的話，唯讀開 final.dcp 做調查（不影響重建 A，也可以排到重建之後） |
| 11/26（四）中午前 | 收到 F2：併入覆蓋層，PFS1／HPM1 重新綜合與 OOC 檢查，XSim 回歸，網表常數檢查 |
| 11/26（四）下午至晚上 | 條件都滿足就開始整板重建 A（link 約 7 分鐘、match 約 2 分鐘、impl 約 30 分鐘），同時跑 combined context XSim |
| 11/27（五） | 各項關卡與審查，回報使用者決定是否升格 |
| 11/28（六） | 緩衝 |
| 11/29（日）20:00 | 凍結 lab 產物（Stage 0b 的 bitstream／BOOT 由韌體對話匯出） |
| 11/30（一）晚上 | Stage 0（lab） |

## F2 整合規則（2026-11-25，依 HANDOFF_F2.md 第 6 節與使用者指示；與上文衝突時以本節為準）

- **整合前提**：`results/pfs1_f2_candidate_001/HANDOFF_F2.md` 的「驗證對象版本核對」一節必須確認全部對上（orig/ 的基準檔與 board/MANIFEST 的 SHA 一致；startup 與 raw lifetime 已移植到 shared_s02＋F2 並重跑）。在那之前不把 F2 併入 board/。
  - 主線先做的唯讀預核（2026-11-25）：`orig/` 的 7 個基準檔都和 board/MANIFEST 中 PFS1／HPM1 的原始碼 SHA 相同（wrapper a4f4b79f、fence 7ad381da、status_csr 21750dae、HPM1 fabric f168b30d、mount 2c4b96cb、route e1d5445d、watchdog 7558d194）；`wrapper/` 的 W-a wrapper 和 `board/rebuild_a/` 的覆蓋版逐 byte 相同（bd35dbe4…）。這只是預核，不取代韌體對話那一節。
- **F2 檔案**：`rtl/` 的 6 個檔（PFS1 5 個、HPM1 的 `ps_control_fabric_three_pages.sv`）以覆蓋層方式加入 `board/rebuild_a/`，各自對應 MANIFEST 中的原路徑，SHA 記入 OVERLAY.tsv；`legacy_domain_reset_release.sv` 不變。BD 不需要為 F2 修改。
- **native.tcl 的舊網表斷言**：PFS1 的綜合流程會 source `rf_owner_cone.tcl`、`truth.tcl`，對舊網表做斷言與 UDP 本地時序檢查。F2 版**觸發任何斷言就停下回報**，不改流程。
- **W-a 常數的證明**：Vivado 2022.2 non-project 綜合的 log 不會印出 `Parameter … bound to:`，所以**不依賴 log**。改用 (a) 修改後子 DCP 的 funcsim 網表模擬（武裝後不送心跳，F_TIMEOUT 必須在第 12,499,999 拍之後才出現），以及 (b) 綜合後的網表查詢（例如比較常數相關 LUT 的 INIT，或讀出 age 比較邏輯的常數）。F2 的 `QUAL_CYCLES`／`STARTUP_QUAL_CYCLES`（262,144）也用同樣兩種方式證明。上文「綜合 log 必須出現 `TIMEOUT_CYCLES bound to`」那一條作廢。
- **FF 數的預期值**：PFS1 **+72**（2,869 → 2,941）、HPM1 **+19**（575 → 594），以韌體對話 OOC 試綜合的結果為準。和這兩個數字不同就停下回報。上文「只有 W-a 時 FF 數不應改變」仍適用於單獨的 W-a 檢查。
- **整板 CDC**：重建後在新的 routed DCP 上確認 F2 新增端點的分類。`pre_qual_sync0_reg[0..1]` 預期是 CDC-3 Info；`stop_boundary/watchdog/ps_qual_release/release_pipe_reg[*]`（來源是 PS 的 pl_resetn0）的分類要特別確認，預期和既有的 `ctrl_startup_release` 同類型。不能出現新的 Critical；第 2、3 列 waiver 的端點名稱不變；`watchdog/age_cycles_reg[*]` 仍是 32 個 FF。
- **重建後由韌體對話接手**：它會用 PFS1 與 HPM1 子件的 funcsim 網表重跑 F2 的實際值版案例（G2 前），然後匯出 Stage 0b 的 bitstream／BOOT。

## hwh 中 WATCHDOG_TIMEOUT_CYCLES 的附註（使用者指示，必須寫進重建 A 的凍結文件與 Stage 0b 的 lab 清單）

> **W-a 的實際值以網表為準。** 重建 A 用文字替換改了 PFS1 wrapper，link 沿用舊專案的複本（BD 仍是 96）。從重建 A 的 DCP 匯出的 XSA／hwh 中，`helix_pfs1_0` 的 `WATCHDOG_TIMEOUT_CYCLES` 可能仍顯示 **96**；網表實際是 **12,500,000**（約 100 ms），已由 funcsim 網表模擬與網表查詢證明。韌體（config_009、stage0_probe）必須使用自己的常數 12,500,000，不得從 hwh 或 xparameters 讀這個值；看到 hwh 顯示 96 不代表重建失敗。

- 凍結文件在重建 A 通過、使用者同意升格後撰寫，這段原文必須放在「版本身分」之後。
- Stage 0b 的 lab 清單由韌體對話負責；這段原文交給它放進清單的附註（主線不改它的檔案）。

## 工具與執行順序（2026-11-25 準備完成，都只做過 dry-run 或離線自我測試，沒有跑 Vivado／XSim）

| 順序 | 工具（`tests/rtl/rtl_rebuild/`） | 內容 | 輸出／判定 |
| --- | --- | --- | --- |
| 0 | `rebuild_a_overlay.py --w-a` | W-a 覆蓋層（已完成，已 commit） | `board/rebuild_a/` |
| 1 | `rebuild_a_overlay.py --add-f2 results/pfs1_f2_candidate_001` | F2 的 6 個檔進覆蓋層。HANDOFF_F2.md 沒有「驗證對象版本核對」一節就拒絕；orig/ 的基準檔必須等於 MANIFEST 中的 final.dcp 原始碼，rtl/ 必須等於交付的 SHA256SUMS。以 dry-run 測過：6 個檔都對到正確的原路徑，SHA 和 HANDOFF 表列相同 | `board/rebuild_a/`（新檔，不覆寫） |
| 2 | `rebuild_a_children.py --root results/ps_board_113_integrated_rebuild_a_children_001` | PFS1、HPM1 用鏡像樹＋覆蓋層重新綜合。PFS1 的 native.tcl 完整跑完（舊網表斷言觸發就停）；輸出 utilization 與 funcsim 網表 | FF 必須是 PFS1 2,941、HPM1 594，`PASS_REBUILD_A_CHILDREN` |
| 3 | `rebuild_a_netcheck.py --pfs1-funcsim … --hpm1-funcsim … --root results/ps_board_113_integrated_rebuild_a_netcheck_001` | 只看埠的 TB（`netcheck_tb.sv`）分別跑 RTL 與 funcsim 網表：run_udp／run_rf 放開時間、HPM1 第一次 ARREADY、permit、心跳停止後的 F_TIMEOUT、0x200／0x00C 讀值 | 兩邊逐項相同，而且 W-a 間隔在 12,500,000～12,500,010 個 monitor 週期內，`PASS_REBUILD_A_NETLIST_CONSTANTS` |
| 4 | XSim 回歸 | udp terminal、arm_drop、mailbox_pfs_hold 816、HPM1 init0、FPD ATB fence；startup／raw lifetime 以韌體對話移植到 shared_s02＋F2 的收據為準；combined 和整板重建同時跑 | 各收據的 PASS 狀態 |
| 5 | `rebuild_a.py --ready READY.json` | 執行前檢查（READY.json 列出的 2–4 項收據狀態全部正確；沒有其他 Vivado／XSim；記憶體 > 20 GB；新目錄不存在；resume-check CONSISTENT；final.dcp SHA 為 5f290515）→ opt（換 HPM1、PFS1，換之前核對原檔 SHA）→ match → impl（incremental 參考 final.dcp）→ veto B → guards 量測 | `results/ps_board_113_integrated_rtl_rebuild_a_001`，`COMPLETED_REBUILD_A_IMPLEMENTATION` |
| 6 | `rebuild_a_gates.py` | 唯讀開新 DCP 一次：timing、CDC（21 筆 waiver）、methodology、check_timing、例外覆蓋、age_cycles 數量、F2 端點與 CDC 分類、watchdog_windows、第 2／3 列名稱；離線和 5f290515 比較 readback（10 張固定表、692 列 bank、BRAM66、ADC valid PIP）與 CDC Critical | `GATES.json`，`PASS_REBUILD_A_GATES` |

- 第 1–4 步通過，而且第 5 步的執行前檢查也通過，就照使用者的有條件授權直接進第 5 步；完成後跑第 6 步，結果回報使用者，不自動升格。
- 已用參考版本的資料自我測試過讀回比對：review_002 的量測和自己比，10 張固定表、692 列 bank 都判為相同；freeze_check 的 Critical 有 1 筆（第 7 列）。
- 第 6 步的 watchdog_windows 比較的是「哪些邊緣有被計時」的樣式，和 `_001` 相同才算通過；裕量數值一併列出，供人工判讀。

## 執行紀錄（2026-11-25）

- 第 1 步 F2 整合：完成（OVERLAY.tsv 9 項）。
- 第 2 步子件綜合：`rebuild_a_children_003` PASS（PFS1 2,941、HPM1 594；native.tcl 完整跑完，沒有斷言觸發）。前兩次是工具錯誤（相對路徑、目錄同名），紀錄保留。
- 第 4 步回歸：`rebuild_a_regress_002` PASS（7 項和韌體對話的 F2 結果逐行相同）。範圍調整（使用者 11-25）：FPD ATB fence 的案例已包含在 startup 移植版與 udp terminal 中；mailbox_pfs_hold 816 案編譯的檔案裡沒有任何覆蓋層檔案（PFS 那一側由 TB 驅動），它的意義在於代入重建後的新飛行時間，所以排在重建之後當作關卡。
- 參考用發現：udp terminal 的 case 11 寫死了 96 週期逾時；W-a 之下這一案會 Fatal，是預期行為。之後若要用這支 TB 驗證 W-a 版，必須把 case 11 改成以 12,500,000 週期為準（或覆寫參數）。
- 第 3 步網表常數檢查：執行中。
- 第 3 步網表常數檢查：連續 3 次失敗，依規則停下（2026-11-25）。
  - `_001`：funcsim 用相對路徑（工具錯誤）。
  - `_002`：elaborate 帶了 `-L xpm`，網表中的 xpm_* 實例綁錯模組，出現 X（工具錯誤）。
  - `_003`：所有時脈邊緣取樣的結果都相同；四個輸出埠事件一律晚 100 ps，等於 UNISIM 正反器模型的 clock-to-Q（`assign #100 Q`）。W-a 兩邊都是 12,500,003.8 個週期；F2 的穩定期在兩邊都讓 run_udp 在 1,680,748.1／.2 ns 放開、HPM1 在 4,302,220.1 ns armed。
  - 結論（待使用者確認）：常數已在網表中（W-a 與 F2 穩定期都一樣），差異只是模擬模型的固定延遲。建議把比對條件改成「容許 ≤ 100 ps 的固定偏移，或改以時脈週期為單位比對」，用 `_003` 已有的輸出離線重新判定，不必重跑。
- 重建 A：**未開始**。等使用者決定是否接受上述判定。
- 第 3 步：使用者接受改訂的判定條件，`rebuild_a_netcheck_003_judged_001` PASS（離線重新判定，不重跑）。
- 第 5 步整板重建：`rtl_rebuild_a_001` 因工具錯誤停在 match 前（字串打錯）；`rtl_rebuild_a_002` 跑完 impl，但 **veto B FAIL**（最差 4,015 ps，10 個端點超過 3,922 ps），而且 **WNS −0.679 ns**（1 條：F2 新增的 pre_qual_sync0_reg[1]，udp→ps 同步器第一級沒有時序例外）。依規則停下，等使用者決定（2026-11-25）。
  - 建議 1（約束）：在 closure.xdc 對 F2 的兩個同步器第一級（`stop_boundary/pre_qual_sync0_reg[0]/D`、`[1]/D`）加上 datapath-only 上限，做法比照 A 段既有首級的 4.069 ns；同時確認 `watchdog/ps_qual_release/release_pipe_reg[*]` 的 recovery 是否也需要處理。這是約束修改，不改網表。
  - 建議 2（veto）：改約束重建後再量一次 veto。如果仍超過 3,922 ps，用新量到的 Slow 最大值重跑 mailbox_pfs_hold 816 案；通過的話，就把這次建置的 veto 上限更新為 XSim 實際涵蓋的值。或者改採 A 案，以約束限制 veto 延遲，但 A 案會開啟 preset／clear 弧，影響全板分析。

## 使用者決定（2026-11-25，rtl_rebuild_a_002 之後）

- **F2 同步器約束**（`tests/rtl/rtl_rebuild/rebuild_a_f2_sync.xdc`，只在重建 A 附加到 closure.xdc）：
  - 開跑前先在 rtl_rebuild_a_002 的 DCP 上唯讀盤點 F2 新增的所有跨時脈點（`rtl_rebuild_a_002_f2sync_001/work/F2_SYNC.tsv`）：`pre_qual_sync0..2_reg[1:0]` 三級共 6 個 FF，ASYNC_REG 都是 1；watchdog 的 `ps_qual_release/release_pipe_reg[1:0]`（ASYNC_REG＝1，從 PS ps_resetn 非同步拉起）。
  - `pre_qual_sync0_reg[0]/D`：來自 `watchdog/pre_qual_seen_reg`（clk_pl_1 → clk_pl_0），`set_max_delay -datapath_only 8.000`，取兩端較短的週期。重建前是 requirement 2.0、+0.719。
  - `pre_qual_sync0_reg[1]/D`：來自 `fabric_fence/raw_lifetime/pre_qual_seen_reg`（txoutclk → clk_pl_0），`set_max_delay -datapath_only 6.400`。重建前是 requirement 0.4、−0.679。
  - `ps_qual_release` 的 CLR／PRE：`set_false_path`，比照 closure E2 段的 `ctrl_startup_release`。
  - CSR／fence／HPM1 的穩定期計數器只讀既有同步器的輸出，屬同一時脈域，不需要約束。
  - 關卡新增 g09：確認兩個 D 端真的套上 Max Delay，並記錄 CLR 端的例外。
- **veto 規則**（`veto_gate.py`）：最差值 ≤ XSim 已涵蓋的值（預設 3,922 ps）→ PASS；介於涵蓋值與 4,069 ps 之間 → `NEEDS_XSIM_COVERAGE`，必須用實測最差值重跑 mailbox_pfs_hold 816 案並全部通過，才能把這個 build 的上限調到 XSim 實際涵蓋的值（`veto_gate.confirm()`）；**超過 4,069 ps（一個 RF 週期），不論 XSim 結果一律 FAIL**；量測不完整也 FAIL。
- 文件變更等 `_003` 結果出來後一起 commit。關卡順序：timing、veto、CDC、readback、ps_qual_release，不自動升格。
- `rtl_rebuild_a_003`：WNS +0.003、違例 0、veto 3,912 ps PASS。關卡 3 項待決定：新的 CDC-12（sticky_faults_reg[4] → pfs_release_to_dac CLR）是否比照第 2／3 列 waive；readback 判定改成「列數相同、worst slack 不變差、BRAM66／ADC PIP／bank 相同」；watchdog_windows 改和 5f290515 比較（需要唯讀開 5f290515，可以和 a03／b02 那次合併）。
- 關卡三項依使用者決定處理完成：新的 CDC-12 確認是第 2 列換了代表來源，比照第 2／3 列加上 waiver（`rebuild_a_cdc_waivers.xdc`）；readback 改用新條件；watchdog_windows 改以 5f290515 為基準（`rtl_rebuild_004_wd_windows_001`）。`rtl_rebuild_a_003_gates_002` 9 項全部 PASS（2026-11-25）。未升格，升格建議待使用者確認。
