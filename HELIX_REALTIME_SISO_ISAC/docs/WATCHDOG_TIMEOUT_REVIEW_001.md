# R1 watchdog 確認與韌體路線 A／B 比較（唯讀）— 2026-11-25

範圍：全程唯讀，沒有改檔、沒有 git 寫入，也沒有啟動 Vivado／Vitis／XSCT。ZIP 封存檔只用 `unzip -l`／`unzip -p | sha256sum` 串流讀取，沒有解壓到磁碟。
路徑若未註明，都相對於 `HELIX_REALTIME_SISO_ISAC/`。

---

## 結論

**R1 已確認：實際期限是 768 ns，軟體做不到；96 是模擬用的佔位值，不是設計值。**

- watchdog 直接數 monitor_clk 週期，中間沒有 prescaler 或 tick。monitor_clk 接 `pl_clk1`（實際 124.998749 MHz），所以 96 週期 = **768 ns**。扣掉 3 級同步，心跳要在約 760 ns 內翻轉一次。
- 原始設計文件明寫「timeout 尚未選實際時限，TB 僅用 16 cycles」「未選 operational timeout」。96 來自 11-18 PFS1 掛載的 XSim 模型與 Host Tcl 測試，後來直接沿用進整板 BD。
- 軟體端 owner 的設計值是 `heartbeat_period_us=25000`、`heartbeat_lateness_us=1000`、`operation_budget_us=25000`，FreeRTOS tick 是 100 Hz（10 ms）。兩者差了約 5 個數量級。
- 後果比原先估計的嚴重。逾時之後是 emergency → `retained_ps_emergency`，fence 會把 `run_udp_resetn` 和 `run_rf_resetn` 拉低。`run_udp_resetn` 同時接到 HPM1 控制橋的 `ctrl_resetn`、udp_stack 的 MAC reset、AXM window、TX ctrl、SID1。結果是 **Ethernet、控制路徑、RF 全部停擺**，而且黏滯位元沒有 reset，只有重新載入 bitstream 才清得掉。
- 不武裝時：控制和 RX 可以用，但 `owner_permit=0`，DAC 釋放（`pfs_release_to_dac`）一直被擋，**任何 TX 都沒有 RF 輸出**。
- **建議改成 12,500,000 cycles（100 ms）**。這需要重做 PFS1 子件與整板增量實作。

**韌體路線：建議分階段——Stage 0 → A1 → 逐步收斂到 B。**

- P3 用的 `HELIX_freertos_directrf.elf` 原始碼找到了，在 `~/下載/HELIX_vitis_directrf_ws_noboot-20260819T214942Z-1-001.zip`（Vitis 2022.2 工作區）。ELF、FSBL、PMUFW 和 P3 使用的版本逐位元組相同。
- git 的 `arm_baremetal_app` 和它只差兩處：一行註解空白、tools.h 的 printf include 順序。
- 舊 app 用到的周邊位址在 final.dcp 全部相同；PS 設定鏈也相同，所以舊 FSBL/PMUFW 可以沿用。
- **Stage 0 可行**，不需要等 watchdog 重建。它可以驗證開機、PFS1 冷啟狀態、Ethernet、時脈與 RFDC、RX；驗證不了 TX（DAC 被擋）和 v8 相關的任何東西。

---

## 1. R1 watchdog 確認

### 1.1 計數單位與時脈

| 項目 | 結果 | 證據 |
|---|---|---|
| 計數方式 | 每個 `monitor_clk` 上升緣 `age_cycles+1`；`age_cycles==TIMEOUT_CYCLES-1` 且沒有新心跳時，設 `F_TIMEOUT`。沒有 prescaler 或 tick | `results/ps_generated_board_synth_033/RTL/ps_sideband_watchdog_emio_candidate_002.sv`（timeout 分支在檔尾） |
| 參數傳遞 | BD `helix_pfs1_0.WATCHDOG_TIMEOUT_CYCLES=96` → `ps_pfs1_bd_mount_shared_s02` → `ps_pl_emergency_route_shared_s02` → watchdog `TIMEOUT_CYCLES` | `SHARED_RTL/ps_pfs1_bd_mount_shared_s02.v:77`；final.dcp BD component parameters |
| monitor_clk | BD net `zynq_ultra_ps_e_0_pl_clk1` → `helix_pfs1_0/monitor_clk`；`PSU__CRL_APB__PL1_REF_CTRL__ACT_FREQMHZ=124.998749` | final.dcp 的 `design_1.bd` |
| 實際期限 | 96 × 8.00008 ns ≈ **768 ns**；心跳經 3 級同步（`heartbeat_sync[2]`） | 同上 |
| EMIO | ARM=31、HEARTBEAT=32、OWNER_FAULT=63、PROVIDER=64 | `ps_pfs1_bd_mount_shared_s02.v:78` |
| PFS1 子件 RTL 來源 | 產生 `design_1_helix_pfs1_0_1.dcp` 的 `ps_board_012_49_pfs_udp_terminal_native_001`，其 INPUT 指向 synth_033 的 `SHARED_RTL`／`RTL` | `results/ps_board_012_49_pfs_udp_terminal_native_001/INPUT.json` |

### 1.2 逾時或其他故障的影響範圍

依 RTL 與 final.dcp 的 BD 追出：

1. `faults != 0` → `watchdog_emergency` → `retained_ps_emergency`（`ps_pl_emergency_route_shared_s02.sv`）
2. fence：`release_requestn = !reset_launch && !raw_fatal && !retained_ps_emergency`，所以 `run_udp_resetn` 與 `run_rf_resetn` 都會被拉低（`platform_fault_fence_shared_s02.sv:74-88`）
3. BD 上 `helix_pfs1_0_run_udp_resetn` 接到：`helix_hpm1_control_0/ctrl_resetn`、`udp_stack_0/isac_mac_resetn`、`helix_axm_window_0/cfg_resetn`、`tx_blocks/ctrl_resetn`、`sid1_udp_aggregate_0/mac_udp_resetn`
4. `run_rf_resetn` 接到 `rx_blocks/fcg_rf_run_resetn`、`helix_rxr_path_0`、`tx_blocks`
5. `sticky_faults`、`monitor_reset_event`、`ps_reset_event` 都只能靠 GSR（重新載入 bitstream）清除；HPM1 橋遇到 warm reset 後，整個 lifetime 失格（`docs/PS_CONTROL_FABRIC.md`）

不武裝時（`armed=0`）：`permit=0`，`emergency_fault` 依 RTL 註解「Unarmed is an inhibit, NOT a sticky fault」不會成立，所以 `run_udp_resetn` 照常釋放，控制、Ethernet、RX 都能動。但 `owner_permit = gpio_outputs_enabled && watchdog_permit && first_heartbeat_seen = 0`，經 `tx_blocks/pfs_owner_permit` 送到 `tx_dac_emergency_boundary`，其中 `src_arst = owner_permit && !emergency`（`docs/CDC_CRITICAL_REVIEW_001.md:43`），**DAC 一直維持封鎖**。

附帶風險（推論）：`F_PS_RESET` 也是黏滯的。只要 `ps_ever_up` 成立後 pl_resetn0 再被拉低一次（例如 Vitis／XSCT 除錯流程重設 PL、重跑 psu_init），就會觸發 emergency，Ethernet 隨之停擺，只能重新載入 bitstream。冷開機時，FSBL 在 bitstream 完成、解除隔離後打一次 pl_resetn0 脈衝（Direct-RF FSBL `xfsbl_partition_load.c:1637`）。脈衝前的高電位只有幾個 APB 週期，比 proc_sys_reset 釋放 `cfg_monitor_resetn` 的延遲短，所以應該不會留下 F_PS_RESET；上板時讀 PFS1 0x200 就能確認。

> **更正（2026-11-25，韌體對話，上一段原文保留，推論）**：上一段「應該不會留下 F_PS_RESET」的判斷被推翻（S0-1）。FSBL 載入 bitstream 後的 PL reset 脈衝是：pl_resetn0 先拉高約 1 µs → 拉低約 1 µs → 再拉高（Direct-RF FSBL `psu_init.c` 的 `psu_ps_pl_reset_config_data`，`mask_delay(1)` 即 `usleep(1)`）。proc_sys_reset 在外部 reset 解除後約 47–60 個時脈（pl_clk0 約 0.5 µs、pl_clk1 約 0.4 µs）就會釋放 peripheral reset，比第一段約 1 µs 的高電位短。所以 PFS1 很可能先「看到一次啟動」，再把後面的低脈衝記成 warm reset（CSR `local_faults` bit0）與 watchdog `F_PS_RESET`。兩者都是黏滯的，會讓 `run_udp_resetn` 一直維持低電位，Ethernet MAC 和控制路徑停在 reset。尚未確定的兩點：OEN 打開前 pl_resetn0 的電位，以及實際的釋放週期數。出處：`results/stage0_bitstream_001/LAB_CHECKLIST_STAGE0.md` 開頭「開始前必讀：預測的第一個風險（S0-1）」（檔案 SHA-256 開頭 `8ae4402a916dd14c`）。韌體對話正在用 XSim 確認。

### 1.3 96 的來源與原本的設計意圖

| 證據 | 內容 |
|---|---|
| `results/ps_pl_sideband_preparation_001/README.md:7` | 「timeout 尚未選實際時限，TB 僅用16 cycles」 |
| `results/watchdog_dhc_native_preparation_001/README.md:7` | 「fixture watchdog=16 cycles … 未選 operational timeout」 |
| 同檔 `:20` | 「新 heartbeat 必須由同一 fault owner 控制，first-fault 時停止 keepalive，不能用盲目背景 timer 維持 permit」 |
| watchdog RTL 檔頭 | 「Explicitly choose TIMEOUT_CYCLES in each future qualified integration.」 |
| `results/ps_pfs1_bd_mount_preparation_001/prepare_model_001.py:35` | XSim 模型注入 `.WATCHDOG_TIMEOUT_CYCLES(32'd96)` |
| `results/ps_pfs1_bd_mount_preparation_001/mock_mount_002.tcl:151` | Host Tcl 測試傳入 96；`mount_001.tcl` 只檢查範圍（≥8），把值當參數 |
| 11-18 10:23 `results/ps_pfs1_platform_handoff_002` | 第一份帶 96 的 BD 產物；之後所有整板 BD 都沿用（「PFS watchdog 維持 96」，`docs/HANDOFF_CURRENT.md:1005`） |
| docs、DECISIONS、Codex memory（`~/.codex/memories/` 全部） | 找不到任何以實際時間審查 96 的紀錄；Codex memory 完全沒有 watchdog 相關條目 |

軟體端的實際設計值：

| 參數 | 值 | 證據 |
|---|---|---|
| owner `heartbeat_period_us` | 25000（Host 案例另有 1000 的版本） | `results/ps_active_fence_preparation_001/host_active_boot_007.c:488`（另見 `:119`） |
| `heartbeat_lateness_us` | 1000（另一版 10） | 同上 |
| `operation_budget_us`、`health_max_us` | 25000 | 同上 |
| owner 心跳特性 | 「停 HB 於 owner 服務邊界，非搶占 callback 保證」：心跳無法搶占執行中的 callback | `docs/EXPERIMENT_INDEX.md:2439` |
| FreeRTOS tick | `configTICK_RATE_HZ 100`（10 ms），config_009 BSP 和 Direct-RF 平台都是 | `results/ps_config009_bsp_002/A53_BSP/.../FreeRTOSConfig.h:73`；ZIP 內 freertos_domain |

### 1.4 軟體做不做得到？

做不到。設計原則禁止用背景 timer 或獨立核心的迴圈來維持 permit；而在單一 owner 架構下，兩次心跳之間的最壞間隔約為：心跳週期 25 ms＋不可搶占的 operation 25 ms＋lateness 1 ms＋tick 粒度 10 ms ≈ **61 ms**。和 768 ns 差了約 8 萬倍。

技術上唯一能在 768 ns 內翻轉的做法，是讓另一顆 A53 核心跑忙迴圈寫 GPIO。但這等於盲目 keepalive，違反設計原則；而且除錯暫停、cache 維護或 SError 都會讓它失效。不建議。

### 1.5 建議的新數值

上限取決於「PS 當機後 RF 必須多快停」。docs 和 TASK.md 裡**沒有找到明確的 RF 停止時間規格**，25 ms 在文件中是控制交易與 owner 操作的期限。

| 選項 | TIMEOUT_CYCLES（@125 MHz） | 期限 | 軟體條件 | 評估 |
|---|---|---|---|---|
| **W-a（建議）** | **12,500,000** | 100 ms | 維持現行 owner 設定（25 ms 週期、25 ms operation、tick 100 Hz）；最壞間隔約 61 ms，約 1.6 倍餘裕 | 不必改軟體設計；PS 當機到 DAC 封鎖最多約 100 ms |
| W-b | 6,250,000 | 50 ms | 心跳週期降到 10 ms、operation_budget 降到 ≤25 ms、tick 1 kHz；最壞約 36 ms | 要調整 owner 與 BSP 設定 |
| W-c | 2,500,000 | 20 ms | 心跳週期 ≤5 ms、operation ≤10 ms、tick 1 kHz、高優先權 owner | 只有在 RF 停止規格是 25 ms 時才需要；軟體重設計工作量大 |
| 維持 96 | 96 | 768 ns | 無法達成 | TX 永遠不能用 |

和 25 ms 開機預算的關係：武裝（ARM 先低後高，再送出第一個心跳）應該在 `vTaskStartScheduler` 之後由 owner 執行，不算在 `init_budget_us ≤ 25000` 裡。武裝後第一個心跳必須在 TIMEOUT 內出現；W-a 下這不是問題。建議在 config_009 加一條靜態檢查：`heartbeat_period + operation_budget + lateness + tick` 必須小於 TIMEOUT 的 2/3。

32 位元計數器上限是 4,294,967,295（約 34 s），以上數值都放得下；RTL 只要求 TIMEOUT ≥ 8。

### 1.6 改值後要重跑的驗證

1. **PFS1 子件重新產生與綜合**：BD 參數改了，module-ref IP 要重新產生並綜合子 DCP。這個子件在 PROVENANCE 裡標為 `PRODUCED_BY_STAGE_NO_RUN_SCRIPT`，需要先依 `ps_board_012_49_pfs_udp_terminal_native_001/INPUT.json` 重建它的綜合流程（和 blocker 2 是同一件事）。
2. **整板增量 link／opt／place／route**：以 final.dcp 為參考，比照 rtl_rebuild_004 的流程（Vivado 授權）。只有比較常數變寬（7 位 → 24 位有效），影響應該很小。
3. **readback 與審查**：比照 `rtl_rebuild_004_review_002` 的 10 張固定表、BRAM66、ADC valid PIP、UDP skew；重跑 `report_cdc` 並套用 21 筆 waiver，特別確認第 2、3 列（`watchdog/armed_reg` → `pfs_release_to_dac`）端點沒變；WNS／違例必須是 0。
4. **XSim**：watchdog 單元 TB 用小值覆寫跑邊界（剛好趕上與剛好逾時）；`ps_board_027_watchdog_arm_drop`、`ps_board_033_watchdog_windows` 系列重跑；另外加一項網表檢查，確認合成後常數就是 12,500,000。`mailbox_pfs_hold`（`local_owner_fault` 接 0）預期不受影響，跑一次確認。
5. **文件**：新的參考凍結文件取代 5f290515、更新 DECISIONS／EXPERIMENT_INDEX。韌體 config_009 也要同步加入 TIMEOUT 常數與上述靜態檢查。

估計：工程約 1.5–2 天，加上 Vivado 機器時間約 1–2 小時（以 rtl_rebuild_004 的 impl 約 28 分鐘、link_opt 約 7 分鐘為參考）。

---

## 2. 韌體路線 A／B

### 2.1 P3 的 `HELIX_freertos_directrf.elf`：原始碼工作區已找到

| 項目 | 結果 |
|---|---|
| 封存檔 | `/home/lab609/下載/HELIX_vitis_directrf_ws_noboot-20260819T214942Z-1-001.zip`（88,043,098 B；2026-09-03 整合盤點記錄的 SHA 為 `9092f3f3…`）。另有 `HELIX_directrf_build_backup-…zip`（BIF、bit、golden BOOT） |
| 線索來源 | Codex memory `MEMORY.md:934` → repo 根 `HELIX_PROJECT_CONSOLIDATION_AUDIT_20260903.md:207-210`。該文件記錄的解壓目錄 `/tmp/helix_directrf_import_20260820_S0kU4K` **已經不在**；**這份 ZIP 是工作區唯一的副本** |
| 內容 | Vitis 2022.2 工作區：`HELIX_freertos_directrf`（.prj、src、Debug ELF）、`HELIX_baremetal_directrf`、`HELIX_directrf_platform`（`HELIX_directrf.xsa`、FSBL、PMUFW、freertos/standalone domain BSP） |
| ELF | ZIP 內 `Debug/HELIX_freertos_directrf.elf` 的 sha256 開頭 `75bc63fc1965874a`，和 P3 用的 `HELIX_freertos_directrf.75bc63fc….elf` 相同 |
| FSBL／PMUFW | `zynqmp_fsbl/fsbl_a53.elf` = `7e4b7197…`、`zynqmp_pmufw/pmufw.elf` = `c12ef52a…`，都和 P3 的 boot_inputs 相同 |
| 建置先後 | src 最晚 07-04 10:55，ELF 07-04 11:02，和「由這份 src 建出」一致（沒有重建驗證，不是逐位元組重現證明） |
| 和 git `arm_baremetal_app` 對照（去掉 CR 與行尾空白） | 23 個檔中 21 個內容相同；**main.c** 只差一行註解空白（`// status = NCO_init();`）；**tools.h** 的 ZIP 版多了 `#include <stdio.h>` 與 `#include "xil_printf.h"` 並先定義 printf，git 版則在檔中才 `#define printf xil_printf`。ZIP 另有 `main.c.before_directrf_20260704_234923`、`tools.h.before_printf_fix` 兩份備份 |
| 平台 XSA | `HELIX_directrf.xsa` 是 **Direct-RF 設計**，不是 P3。P3 的 BOOT 是拿這個 ELF 搭 P3 bitstream（`package_boot.py` 只換 PL partition） |

結論：git 版加上 tools.h 的 printf 修正，就是 P3 ELF 的原始碼，功能上相等。但要真正重現，需要 ZIP 內的平台與 BSP（Direct-RF XSA）。

### 2.2 舊 app 和 final.dcp 的相容性

| 項目 | 結果 | 證據 |
|---|---|---|
| 周邊位址 | 全部相同：udp_stack 0xB0000000、ETH DMA 0xB0001000、TX DMA 0xB0010000、TX xbar 0xB0011000、LBM 0xB0012000、RX xbar 0xB0013000、packetizer 0xB0015000、stream manager 0xB000A000、RFDC 0xB00C0000、SPI mux GPIO 0xB0080000 | ZIP 內 freertos_domain `xparameters.h` 對照 final.dcp BD |
| PS 設定與 FSBL | Direct-RF 的 `psu_init.c` 與 bd_005 XSA 的 `psu_init.c`，去掉註解後 2,225 行完全相同；bd_005 HWH 與 final.dcp BD 的 PS 參數有 653 個共同參數，**0 個真正差異**（3 個只是長字串拆成 list 的表示方式） | 本次比對 |
| EMIO | `config_gpio()` 把 EMIO 0–94（GPIO 78–172）**全部設成輸出、值 0**。在 final.dcp 上：63／64 為 0 → 不觸發故障；31（ARM）為 0 → 不武裝；`gpio_outputs_enabled=1`，watchdog 看到 ARM 為低（`arm_low_seen=1`），不算故障 | `arm_baremetal_app/gpio_driver.c` |
| stream manager（SID1 v1.1） | 舊 app 寫 reg0（bit31／bit30）、0x0C、0x18。SID1 v1.1 的「原有模式 0／1」64 寫／68 讀已在 XSim 逐拍相容（含停鐘與 warm reset），**沒有實板證據** | `docs/RX_SID1_SSB_BOARD_TIMING.md:215` |
| RFDC 設定 | 舊 app 的 xrfdc 設定表來自 Direct-RF XSA；P3 bitstream 搭同一個 app 已在 11/11、11/12 成功。final.dcp 的 RFDC IP 參數**沒有比對過**（要在新 XSA 匯出後比對 HWH） | — |
| 已知缺陷 | cmd 表沒有 sentinel、找到命令後沒有 break；`sendUDPcmd` 共用 buffer，失敗也回傳成功；DMA 錯誤 ISR 會重設共用引擎 | `docs/LEGACY_ASCII_CONSUMER.md:11`、`docs/DMA_QUARANTINE.md:5` |

### 2.3 兩條路線

**A：v8 owner 併進舊 app**（以 Xilinx 標準 BSP 啟動、舊 init_drivers、UDP task、cmd_parser 為基礎）

| 子階段 | 工作 | 預估 |
|---|---|---|
| A0 | Stage 0（見 2.4），不改程式 | 0.5 天建置＋1 次 lab |
| A1 | 新 XSA 重產 BSP（SID1 改名後 `XPAR_STREAM_MANAGER_0_*` 會消失，要做對應）；`config_gpio` 排除 31／32／63／64；加入 ATB 設定（`ps_fpd_atb.c`）、PFS1 狀態與 snapshot 讀取、PFS IRQ 136 handler、watchdog 武裝與心跳 owner（25 ms）、emergency provider（EMIO 64） | 4–6 天（TX 要等 watchdog 重建） |
| A2 | AXM v1.1 client、HPM1 guarded ports、NET1 bind、SID1 驅動、HRC／HCT 控制路徑（取代或並存 ASCII 命令） | 6–10 天 |
| 合計 | 板子能受控收發 | 約 2–3 週 |

風險：

- v8 的安全合約不成立：`psapp_boot_001` 要求自家 EL3 boot、例外向量、fatal emergency 路徑與開機租約；A 會繞過它，所以 config_009 的 Host 驗證不能直接套用到 A。
- GIC 可能有兩個 owner（舊 app 的 XScuGic 和 v8 的 GIC owner）；`ps_gic_shared_owner_002` 已示範第二個 instance 衝突。
- 舊 app 的已知缺陷都還在。
- 好處是 bring-up 層已在實板證明可用（P3），第一次上板的不確定性最低。

**B：舊 bring-up 移植進 v8**（以 v8 的 EL3 boot、例外、tick guard、owner task、config_009 為基礎）

| 子階段 | 工作 | 預估 |
|---|---|---|
| B1 | config_009 與七個租約 callback | 3–5 天 |
| B2 | 移植 LMK/LMX（I2C／SPI mux）、RFDC、UDP10G、TX DMA、xbar、命令／HRC | 6–10 天 |
| B3 | **bring-up 要移出 25 ms 開機預算**：LMK/LMX 走 I2C 要寫大量暫存器、RFDC 要等 tile PLL 鎖定，估計會超過 25 ms（推論，未量測）。要改成排程器啟動後的 owner 操作 | 2–3 天 |
| B4 | 完整 ELF、linker script、QEMU；v8 自家 EL3 boot、轉譯表、向量第一次在實體 A53 上執行 | 2–3 天＋lab 除錯 |
| 合計 | | 約 4–6 週，第一次上板較晚 |

風險：所有東西都是第一次上實板，開機失敗很難除錯（自家 boot.S 從沒在實體 A53 跑過）；但最後的安全性與 Host 驗證覆蓋最完整。

**分階段（建議）：Stage 0 → A1 → 逐步換成 B**

v8 的元件大多是用 callback 綁平台的可攜 C，可以先放在舊 app 裡跑，等實板行為確認後，再把啟動層換成 v8 boot／例外／fatal，最後把舊驅動收進 owner 管理，收斂到 B。代價是約 1 週的 A 專用膠合程式碼最後會丟掉。好處是每一步都有可以上板的版本，而且 Stage 0 不必等 watchdog 重建。

### 2.4 Stage 0：final.dcp bitstream＋舊 FSBL／PMUFW＋舊 app

做法比照 P3 的 `package_boot.py`：只換 PL partition。需要授權的部分：從 final.dcp 匯出 bitstream（Vivado）、產出 BOOT、lab 上板。

**能提早驗證的事項**

1. FSBL 能載入新 bitstream、PS 正常開機（UART log）。PS 設定鏈相同，預期可以。
2. PFS1 冷啟狀態：用舊 cmd_parser 的 `readReg` 讀 0xB0030000（ID `PFS1`）、0x08、0x0C、**0x200**，確認 FSBL 的 PL reset 脈衝沒有留下 F_PS_RESET、monitor clock 有在跑。
3. Ethernet／UDP 能通，就代表 `run_udp_resetn` 已釋放、沒有 emergency，也間接驗證 udp_stack 舊模式相容。
4. 新 bitstream 下的 LMK/LMX 與 RFDC 啟動。
5. RX：ADC → SID1 舊模式 → UDP 擷取（目前只有 XSim 證據）。
6. （選做，放在 session 最後）用 `writeReg` 寫 GPIO 手動武裝，親眼確認 R1：預期 Ethernet 立刻停擺，要重新載入 bitstream 才能恢復。

**驗證不了的事項**

TX RF（DAC 被 `owner_permit=0` 擋住）、mailbox 協定、PFS IRQ 處理、兩種 25 ms、v8 的任何程式。

**會碰到的問題**

- 舊 app 的 TX 命令會「看起來成功」但沒有 RF 輸出，TX DMA 也可能因為 owner 封鎖而卡住。Stage 0 不要下 TX 命令，以免誤判。
- 用 `readReg` 讀 0xB002_xxxx（HPM1 橋）時，舊 app 沒有設定 ATB；如果橋還沒 armed，CPU 會卡死，只能斷電。Stage 0 不碰這段位址。
- 開發時如果用 Vitis／XSCT 除錯流程重設 PL 或重跑 psu_init，會觸發黏滯的 F_PS_RESET，Ethernet 和控制路徑會停擺。只用 SD 開機；出問題就重新上電。
- RFDC IP 參數沒有比對過，建議先匯出 XSA、比對 HWH 再上板。
- 舊 app 會把 EMIO 63／64 驅動為 0。這是安全的；不過 v8 之後的 emergency provider 需要獨占 bank 5，A1 時要改 `config_gpio`。

---

## 3. 需要你做的決定

| # | 決定 | 選項與後果 |
|---|---|---|
| D1 | watchdog TIMEOUT 值 | **W-a 12,500,000（100 ms，建議）**：軟體設定不用改；要重做 PFS1 子件、整板增量實作與審查，產生新參考 DCP 取代 5f290515。**W-b 50 ms**：同樣要重建，另外要改 owner 週期與 tick 1 kHz。**W-c 20 ms**：同樣要重建，軟體要大改。**維持 96**：TX 永遠不能用；控制和 RX 不受影響 |
| D2 | 有沒有「PS 當機後 RF 必須在 X ms 內停止」的規格？ | 沒有：W-a。≤50 ms：W-b。≤25 ms：W-c。這會決定 D1 |
| D3 | 韌體路線 | **分階段 Stage 0→A1→B（建議）**：最快讓板子動起來（A1 約 1–1.5 週），最後收斂到完整安全架構；約 1 週膠合程式碼會丟掉。**直接 A**：約 2–3 週可用，但 v8 的開機與 fatal 安全合約永遠不成立。**直接 B**：約 4–6 週才第一次上板，風險集中在第一次 lab |
| D4 | 是否做 Stage 0 | **做（建議）**：要授權從 final.dcp 匯出 bitstream／XSA（Vivado）、產出 BOOT、1 次 lab；不需要等 D1；只收不發（DAC 本來就被擋）。**不做**：第一次上板要等 A1 加上 watchdog 重建，問題會集中暴露 |
| D5 | Direct-RF Vitis 工作區 ZIP 的保存 | 它是**唯一副本**，原本的解壓目錄已消失。建議授權：rsync 備份一份，並把 `HELIX_freertos_directrf/src` 與平台建置設定納入 git（tools.h 以 ZIP 版為準）。不處理的話，路線 A 的重現依賴 `~/下載` 裡的一個檔案 |
| D6 | 順序 | 建議：D2 → D1 的重建與 Stage 0 平行 → A1。D1 的重建需要 Vivado 授權，也會碰到 blocker 2（PFS1 子件沒有綜合腳本） |

---

## 附註

- 唯讀檢查期間，主線對話已在 repo 新增 `docs/FIRMWARE_GAP_AUDIT_001.md`、修改 DECISIONS 等檔案；本次只讀取，沒有寫入。
- 暫存比對檔在同一 scratchpad：`psu_directrf.c`、`psu_bd005.c`、`bd005.hwh`、`zip_src.txt`。
