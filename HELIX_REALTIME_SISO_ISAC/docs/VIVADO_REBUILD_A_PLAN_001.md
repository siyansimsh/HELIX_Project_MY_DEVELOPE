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
