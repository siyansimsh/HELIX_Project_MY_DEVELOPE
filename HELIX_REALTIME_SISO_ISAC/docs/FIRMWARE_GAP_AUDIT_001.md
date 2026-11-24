# A53 韌體差距盤點（唯讀）— 2026-11-25

範圍：全程唯讀。沒有修改 repo 內任何檔案、沒有 git 寫入，也沒有啟動 Vivado／Vitis／XSCT／XSim 或接觸板卡。BD 位址比對是以 Python 直接解析 BD JSON 文字。
路徑若未特別註明，都相對於 `HELIX_REALTIME_SISO_ISAC/`。

---

## 結論：上板前還缺哪幾件事

目前沒有任何一份可以開機的 v8 韌體。現有的是一份 AArch64 **部分連結物件**（`ld -r`，ET_REL），由約 110 個目標檔組成，只剩 `psapp_platform_boot_config_009` 一個未解析符號。它從來沒有連結成 ELF、沒有打包成 BOOT.bin，也沒有在 A53 上執行過；唯一的 CPU 執行紀錄是 QEMU EL3 跑 HPM1 load/store 片段。

依阻擋程度排序，缺的是：

1. **v8 映像缺少整個平台啟動（bring-up）層**。符號表裡沒有 LMK/LMX 時脈晶片、RFDC、UDP stack 的 IP/MAC 設定、TX/ETH DMA（XAxiDma）、xbar、舊 ASCII 命令解析器、SID1／stream manager，也沒有 PBM1 DMA 驅動。這些目前只存在舊的 `arm_baremetal_app`（git 內）與 P3 使用的 `HELIX_freertos_directrf.elf`（它的原始碼工作區本次沒有找到）。要先決定：是把 v8 owner 併進舊 app，還是把舊 bring-up 移植進 v8。
2. **PFS1 的 EMIO watchdog 心跳期限只有 768 ns（推論，需要確認）**。final.dcp 的 BD 設定 `WATCHDOG_TIMEOUT_CYCLES=96`，monitor_clk 接 pl_clk1（125 MHz）。武裝後若 768 ns 內沒有翻轉 EMIO 32，就會產生黏滯 F_TIMEOUT，`permit` 從此為 0，RF 一直被擋，直到 PS reset。用軟體翻 GPIO 很難穩定做到這個速度，而文件裡找不到任何以牆鐘時間審查過 96 這個值的紀錄。另外，v8 映像裡也找不到 ARM（EMIO 31）、HEARTBEAT（EMIO 32）、OWNER_FAULT（EMIO 63）的專用驅動，只有 emergency provider（EMIO 64）。如果需要改參數，就要重新實作 PL。
3. **config_009 平台設定物件本身還沒寫**。需要的租約 callbacks（tick/timer 獨占、emergency GPIO 開機獨占、PFS1 靜止確認、fault fence、snapshot lease、ATB boot idle）都沒有實體。ATB 的 `minimum_lsb_hz`、`timer_budget_us`、`prescale` 與 `hpm_delivery_margin_us` 這幾個數值要靠實板量測或確認。
4. **沒有和 final.dcp 對應的 XSA／BSP／bitstream／BOOT**。BSP 是從 `ps_tx_owner_bd_005` 的隔離 XSA（b6d6088e…，比 _019 還早）產生的。位址表到 final.dcp 都沒變（今天比對 54／54 段相同）；但 PFS1 換成 `ps_pfs1_bd_mount_shared_s02`（新增 0x200 啟動狀態暫存器），stream manager 換成 `stream_manager_sid1:1.1`，所以 BSP 的 `stream_manager_v1_0` 驅動與 xparameters 名稱都過時了。
5. **韌體原始碼大多不在 git**。被映像引用的自家 C/S 檔約 215 個，只有 9 個在 `src/helix_isac/transport/native/`。而且 git 裡的 `axi_mailbox_backend.{c,h}` 是 v1.0，映像實際用的是 v1.1，兩者內容不同。這和 blocker 2（子 DCP 原始碼納入 git）是同一類問題。
6. **兩種「25 ms」都還沒有實測**：(a) 開機初始化預算 `init_budget_us ≤ 25000`，程式會強制檢查，超過就進 fatal；(b) Host 控制交易的 production 25 ms 期限。Host fixture 量到 40–825 ms，但那是 file IPC 環境，不能代表實板。
7. **HPM1 新的啟動順序在韌體端沒有對應**。`startup_armed` 置位前，橋不回 AWREADY/ARREADY。韌體先啟動 ATB 再 bind HPM1，順序是對的；但沒有可讀的 armed 狀態，也沒有在第一次 MMIO 前確認控制時脈已經在跑，完全依賴 ATB 逾時兜底。ATB 的實際行為還沒在實板驗過。
8. **mailbox cancel**：RTL 有 cancel 寫入與 opcode-3 cancel，XSim 816／816 通過；但 C 後端沒有 cancel 路徑，任何錯誤都直接 poison、不重試。需要決定這是不是預期的設計。

PL 端可以直接做：從 final.dcp 匯出 bitstream 與 XSA，流程可沿用 P3 的 `export.tcl`。韌體端估計需要 **3–5 週**工程時間，其中大約 85% 可以遠端完成。

---

## 1. 現有韌體

### 1.1 原始碼位置與 git 狀態

| 位置 | 內容 | git |
|---|---|---|
| `src/helix_isac/transport/native/`（87 個 .c/.h） | 可攜 C：AXM v1.0、HPM1/PFS1、FPD ATB、emergency GPIO、DMA owner、fault scheduler、SSB 等 | 已追蹤。其中 9 份真的被 config_009 映像使用：`axi_completion.c`、`axi_mailbox_backend.c`（v1.0，映像用的不是這版）、`control_envelope.c`、`control_reply.c`、`ps_emergency_gpio.c`、`ps_emergency_gpio_mmio_a53.c`、`ps_fpd_atb.c`、`ps_hpm1_pfs1.c`、`ps_hpm1_pfs1_mmio_a53.c` |
| `results/ps_*`（約 30 個目錄的目標檔、約 200 份候選 C/S，含 `_001…_009` 多版） | boot handoff `.S`、application boot、FreeRTOS owner、GIC/tick/exception、SD/FatFS、RTC、HPM1 guarded ports、NET1、config009 AXM binding、AXM v1.1 | **未追蹤**（results/ 被 .gitignore 排除） |
| `results/ps_hpm1_transport_001/run_002/candidate/` | `ps_app_boot_009.{c,h}`（config_009 ABI 與開機序列）、`pfs1_psot_startup.c`、`pfs1_snapshot.c` | 未追蹤 |
| `results/ps_tx_platform_mount_preparation_001/ps_tx_axm_v11_001/` | AXM v1.1 `axi_mailbox_backend.c/h`、`axi_completion.c` | 未追蹤；與 git 版不同（header SHA 8b33a6d4… vs ec17bc3d…） |
| `results/rx_time_tx_bram_preparation_001/BOARD_022_SID1_A53_001/` | `sid1_rx.c`、`ps_hpm1_sid1_ports.c` | 未追蹤，也沒有併入 config_009 映像 |
| repo 根 `arm_baremetal_app/` | 舊 HELIX FreeRTOS app：LMK/LMX、RFDC、GPIO、SD、TX DMA、UDP10G、xbar、cmd_parser | 已追蹤（最後一筆 commit 1a2601ac4） |
| `research/HELIX_P3_INTEGRATED_BUILD_20261110_001/artifacts/boot_inputs/` | P3 實際開機用的 `HELIX_freertos_directrf.elf`（75bc63fc…）、`fsbl_a53.elf`（7e4b7197…）、`pmufw.elf`（c12ef52a…） | 只有二進位。ELF 的 Vitis 工作區本次沒有找到，無法證明和 `arm_baremetal_app` 逐位元組對應 |

### 1.2 最近一次建置收據

| 收據 | 狀態 | 說明 |
|---|---|---|
| `results/ps_config009_control_link_002/RECEIPT.json` | `PASS_V8_A53_CONTROL_IMAGE_PARTIAL_LINK_WITH_AXM_V11` | 最新的整體映像。`boot_control_rel.o`（295,688 B，sha 0164990a…）、577 個符號；`config009_linked: false`，唯一 U 為 `psapp_platform_boot_config_009` |
| `results/ps_config009_control_binding_review_001/RECEIPT.json` | `PASS_CONFIG009_AXM_BIND_HOST_AND_A53_LINK_CONTRACT` | Host 3 案：v1.1 綁定、v1.0 錯配時零寫入、closed 時零存取 |
| `results/ps_config009_preparation_001/BOARD019_STATIC_BINDING_QA.json` | `VERIFIED_A53_CONFIG009_STATIC_BINDING_TO_BOARD_019` | 四個 HPM1 窗與五份控制 RTL 已和 _019 核對，**沒有和 board_113 核對** |
| `results/ps_config009_bsp_review_002/RECEIPT.json` | `PASS_CONFIG009_CONTINUOUS_XSA_A53_BSP_LAYOUT` | BSP 佈局核對 |
| `results/ps_config009_bsp_002/RECEIPT.json` | **FAILED**（`ValueError: too many values to unpack`） | XSCT 本身成功，失敗的是 Python 後處理；之後由 review_002 補驗 |
| `results/ps_hpm1_transport_001/a53_001/RECEIPT.json` | `PASS_QEMU_A53_EL3_HPM1_NATIVE_INSTRUCTIONS_AND_SYNC_ABORT` | 唯一的 CPU 執行：QEMU EL3 跑 HPM1 load/store 與 translation fault |

所有相關收據的 `hardware_accessed` 都是 false，`actual_target_execution` 都是 false 或 null。

### 1.3 XSA／工具版本

- XSA：`results/ps_tx_owner_bd_005/platform.xsa`，sha256 `b6d6088e8ceaff897a9510b5c7e4c1e8f5557da4e34be9bd2339388065655acb`（複本在 `results/ps_config009_bsp_002/platform.xsa`）。它來自隔離 BD，不是 final.dcp 的設計。
- BSP：`results/ps_config009_bsp_002/A53_BSP/psu_cortexa53_0/`，內含 standalone_v8_0、freertos10_xilinx_v1_12、scugic_v5_0、axidma_v9_15、gpiops_v3_10、ttcps_v3_16、sdps_v4_0、rfdc_v11_1、stream_manager_v1_0、udp_stack_v1_0 等。
- 工具：Vitis 2022.2（`~/Xilinx/Vitis/2022.2/bin/xsct`）、`aarch64-none-elf-gcc`（GCC 11.2，`~/Xilinx/Vitis/2022.2/gnu/aarch64/lin/aarch64-none/bin/`）。CMake 3.3.2 缺 libidn11，改用私有 overlay 呼叫系統 CMake 3.22.1。
- QEMU：`~/Xilinx/Vitis/2022.2/data/emulation/qemu/comp/qemu/sysroots/x86_64-petalinux-linux/usr/bin/qemu-system-aarch64`。
- bootgen：`~/Xilinx/Vitis/2022.2/bin/bootgen` 存在。

---

## 2. final.dcp 對 PS 開放的硬體介面

位址來源：`results/ps_board_113_integrated_rtl_rebuild_004/opt/work/board/INPUT/HELIX/HELIX.srcs/sources_1/bd/design_1/design_1.bd`（final.dcp 建置所用的 BD）。和 _019 的 BD（`results/ps_generated_board_synth_019/INPUT/.../design_1.bd`）比對，**54／54 個位址段完全相同**，PS 參數差異 0，PS 相關 net 只有順序不同。

| 介面 | 位址／接點 | 暫存器定義來源 | 韌體驅動 | 在 config_009 映像內？ |
|---|---|---|---|---|
| HPM1 控制橋 | 0xB002_0000–0xB002_3FFF（16K）：page0 AXM、page1 HWE、page2 LWE、其餘 DECERR | `docs/PS_CONTROL_FABRIC.md`（初版）、`docs/PS_CONTROL_INTEGRATED.md`、`docs/HPM1_STARTUP_FIX_001.md`；RTL `src/.../ps_control_fabric_three_pages.sv`（f168b30d…） | `results/ps_hpm1_a53_controls_001/ps_hpm1_guarded_ports.c` | 是（REL） |
| AXM mailbox | page0；5 個窗：FCG1、RXS1、ISQ1、TGP1、TCC1。CSR：0x00 ID `AXM1`(0x314d5841)、0x04 版本、0x08 狀態、0x20 CTRL（1 bind／2 submit／3 view／4 retire）、0x40 起請求欄位、0x100 起 24 字 bank | `docs/AXI_MAILBOX_BACKEND.md`、`docs/MAILBOX_PFS_HOLD_ORDER_001.md`、`docs/AXI_TRANSACTION_ENGINE.md` | AXM v1.1 `axi_mailbox_backend.c`（只在 results）＋ `ps_config009_axm_binding.c` | 是（REL） |
| PFS1 | 0xB003_0000–0xB003_0FFF。0x00 `PFS1`(0x31534650)、0x04 0x10000、0x08 status、0x0C faults、0x10/0x14 nonce、0x18 masks、0x1C=14、0x20 bind、0x28/0x2C stage、0x100–0x137 bank；**board 版新增 0x200 啟動狀態（0x534701xx）**，未知位址回 SLVERR | git 版 `src/.../platform_status_csr.sv`；board 實際用的是 `results/ps_generated_board_synth_033/RTL/platform_status_csr_emio_feedback_candidate_002.sv` | `ps_hpm1_pfs1.c`（git）、`pfs1_snapshot.c`、`pfs1_psot_startup.c`（results） | 是。0x200 沒有用到 |
| PFS1 子 DCP 溯源 | `design_1_helix_pfs1_0_1.dcp`（a2fcfb40…） | `PROVENANCE.json`：`PRODUCED_BY_STAGE_NO_RUN_SCRIPT`，0 份原始碼可追溯（RTL 實際在 synth_033 目錄） | — | — |
| PBM1 DMA | 0xB004_0000 | `docs/SSB_SESSION_CONTROLLER.md`、`docs/LBM_*.md`（推定對應） | Host 側有 SSB/HBM C backend（`bulk_mode_backend.c`、`lbm_loader.c`） | 否 |
| NET1 | 0xB005_0000（HWE/LWE 也經 HPM1 page1/2 轉到 network_control_0） | `docs/FCG1_HOST_CONTROL.md` 周邊、`results/ps_network_control_a53_001/net1_xsa_layout.h` | `ps_hpm1_guarded_network.c`（results） | 是 |
| FCG1 | 直連 0xB000_7000，另可經 AXM 窗 | `docs/FCG1_HOST_CONTROL.md`、`docs/FFT_CONFIG.md` | A53 只走 AXM 窗；Host 側有 Python owner | 經 AXM：是 |
| SID1／stream manager | 0xB000_A000（`stream_manager_sid1:1.1`，slot 暫存器 0xB000A01C）、packetizer 0xB001_5000 | `docs/RX_SID1_SSB_BOARD_TIMING.md` | `sid1_rx.c`、`ps_hpm1_sid1_ports.c`（`results/ps_board_022_sid1_a53_001`：`owner_lease_from_boot=false`、`irq_assigned=false`） | **否** |
| TX owner | AXM 窗 TGP1/TCC1；guard 0xB000_B000（OFDM cfg）、0xB000_C000（UPS cfg） | `docs/TX_CONTINUOUS_OWNER.md`、`docs/TX_REGISTER_CONTROL.md` | AXM v1.1 `axm_init_tx_windows` | 是（REL） |
| IRQ | pl_ps_irq0 ← eth_dma_internal（MM2S/S2MM → GIC 121/122）；pl_ps_irq1[0] ← PFS1（SPI 136）。TX DMA introut 沒接 | `results/ps_config009_bsp_002/HSI_IRQ.tsv` | GIC owner、PFS1 IRQ owner（`ps_pfs1_boot_irq_target_002`、`ps_gic_shared_owner_002`） | 是（REL） |
| DMA | ETH DMA 0xB000_1000、TX axi_dma_0 0xB001_0000 | `docs/DMA_RX_OWNER.md`、`docs/DMA_DUPLEX_CONTROL.md`、`docs/DMA0_BINDING.md` | `dma_*_xaxidma.c`（git；只在 Host／redirected IO 驗過） | **否**（符號表沒有 XAxiDma） |
| EMIO GPIO | 95 位元。bits 0–6 接舊 rx/tx reset／Din 切片；**31 ARM、32 HEARTBEAT、63 OWNER_FAULT、64 PROVIDER**（`ps_pfs1_bd_mount_shared_s02.v:78`）；emio_gpio_i ← tx_blocks/prog_empty | `results/ps_generated_board_synth_033/SHARED_RTL/ps_pl_emergency_route_shared_s02.sv` | `ps_emergency_gpio*.c`（只處理 EMIO 64） | 64：是；31/32/63：**沒找到** |
| FPD ATB | FPD_SLCR | `src/.../ps_fpd_atb.h` | `ps_fpd_atb.c`（git） | 是 |
| 舊 P3 周邊 | udp_stack 0xB000_0000、RFDC 0xB00C_0000、xbar 0xB001_1000／0xB001_3000、CE/CFO/LDPC… | 舊 IP 驅動 | 只在 `arm_baremetal_app` | **否** |

---

## 3. 功能差距

| 項目 | 狀態 | 證據與說明 |
|---|---|---|
| config_009 租約 | **未實作** | `ps_app_boot_009.h` 只有 `extern const struct psapp_boot_config psapp_platform_boot_config_009;`，註解寫明在有真實 capability/lease/clock/fence/storage 前不給預設值。需要的 callbacks：`guard.acquire_exclusive`、`guard.verify_exclusive_held`、`emergency_gpio.boot_exclusive`、`pfs1.confirm_quiescent`、`pfs1.fault_fence`、`pfs1.snapshot_io.lease_live`、`atb.boot_idle_held`。使用這些 callbacks 的程式已有 Host 模型測試 |
| 25 ms 開機預算 | **已實作，只有 Host 模型測試** | `ps_app_boot_009.c`：`init_budget_us` 必須介於 1 到 25000、每個階段都 `clock_check()`、`hpm_delivery_margin_us < 25000`。Host 收據：`results/ps_application_boot_002`（Host29）。沒有實機量測 |
| 25 ms 控制交易 | **Host 端已實作；實測未做** | `docs/CONTROL_TRANSACTION.md:61`：fixture 量到 40.268–825.229 ms，全部超過 production 25 ms（file IPC 環境） |
| mailbox request／reply | **已實作且有測試（XSim＋Host）** | `results/ps_tx_axm_v11_001`（實際 mailbox RTL，合法配對 10 筆）、`transaction_observed_001`。沒有在 A53 上執行過 |
| mailbox error | **已實作且有測試** | C：任何 SLVERR、逾時或不一致都 poison、不重試（`axi_mailbox_backend.c` v1.1 `end()`）。RTL：`MAILBOX_PFS_HOLD_ORDER_001.md`，816／816 ×2 |
| mailbox cancel | **RTL 已實作並測試；韌體未實作** | RTL 有 cancel 寫入與 opcode-3 cancel（XSim 矩陣）；C 的 `axm_exchange` 只接受 op 1/2，CTRL 只用 1–4 |
| PFS 故障處理 | **已實作；Host＋保存的 RTL bank 測試；A53 只到 REL** | snapshot（`ps_pfs1_snapshot_*`）、IRQ-first guard（`platform_guard_native_002`）、fault scheduler（`fault_scheduler_native_001`）。0x200 啟動狀態沒有使用；沒有實板驗證 |
| IRQ 處理 | **已實作，Host 模型＋REL 連結；沒有實際 ISR 執行** | `ps_bsp_irq_path_004`（`PASS_BSP_IRQ_REAL_C_OWNER_HOST5_FENCE_GAP_ONLY`）、`ps_pfs1_boot_irq_target_002`、`ps_pfs1_task_irq_boot_relink_001`（`pfs1_route_installed_by_boot: false`） |
| HPM1 新啟動順序 | **韌體端未實作對應** | RTL：`startup_armed` 要等 `ctrl_startup_ready`（2 級同步，約多 2 個 ps_clk ≈ 20 ns，對韌體時序影響可以忽略）；armed 前 `s_awready/s_arready=0`。韌體先 ATB start 再 `ps_hpm1_bind`，順序正確，但沒有 armed 探測，也沒有控制時脈存在檢查 |
| EMIO watchdog arm／heartbeat | **未實作（映像內）** | 符號表只有通用 XGpioPs；`psrt_heartbeat` 是 runtime owner 的 Host 心跳（HWO_HEARTBEAT），不是 EMIO 32 |
| SID1、PBM1、DMA、RFDC、時脈、UDP stack | **未實作於 v8 映像** | 見第 2 節 |

---

## 4. 建置流程：final.dcp → BOOT.bin

參考：P3 實際流程 `research/HELIX_P3_INTEGRATED_BUILD_20261110_001/BUILD_RECIPE.md`、`export.tcl`、`package_boot.py`、`artifacts/boot.bif`；另有通用打包腳本 `scripts/pack_directrf_boot.sh`（只呼叫 bootgen）。

| # | 步驟 | 工具 | 可遠端？ | 需授權 |
|---|---|---|---|---|
| 1 | 開 final.dcp → DRC → `write_bitstream` | Vivado 2022.2 | 可 | 是（Vivado／DCP 開檔） |
| 2 | `write_hw_platform -fixed -include_bit` → XSA；比對 HWH 位址、IRQ、EMIO 與第 2 節是否一致 | Vivado | 可 | 是 |
| 3 | 由新 XSA 產生 A53 BSP（standalone＋FreeRTOS）、FSBL、PMUFW；或因 PS 參數不變沿用 e81 的 FSBL/PMUFW，但要先比對 psu_init | XSCT | 可 | 是（Vitis/XSCT） |
| 4 | 完成 config_009 物件、平台 bring-up、linker script，連結出完整 ET_EXEC ELF | aarch64-none-elf-gcc 11.2 | 可 | 否（只是編譯），但 repo 寫入需確認 |
| 5 | QEMU 冒煙：只跑 PS 部分（沒有 PL，HPM1 存取預期會 abort） | Xilinx QEMU | 可 | 建議當次確認 |
| 6 | bootgen：BIF = fsbl＋pmufw＋bit＋app → BOOT.bin；用 `verify_boot_payload.py` 的做法核對 partition | bootgen | 可 | 產出 BOOT 本身需授權 |
| 7 | 寫 SD、上電、UART log、JTAG | — | **要在 lab** | 是 |
| 8 | 實測：開機 25 ms 預算、ATB 逾時注入、HPM1/PFS1/AXM 讀寫、控制交易 25 ms | — | **要在 lab** | 是 |
| 9 | Conducted／OTA RF | — | **要在 lab** | 是（另行授權） |

注意：
- `rtl_rebuild_004/RECEIPT.json` 的 `status` 是 **FAILED**。impl 步驟 rc=1 是在 final.dcp 寫出之後、`source veto.tcl`（impl.tcl:174）時發生的；final.dcp 本身另由 `rtl_rebuild_004_review_002` 驗證。匯出閘門應該綁 freeze 文件與 review_002，不要綁這份 RECEIPT 的 status。
- waiver XDC 不影響 bitstream，只影響 CDC 報告。

---

## 5. 風險：韌體與新硬體的不相容

| # | 風險 | 嚴重度 | 證據 |
|---|---|---|---|
| R1 | watchdog 96 cycles @125 MHz = 768 ns，軟體心跳可能做不到，RF permit 一旦掉了就不會恢復 | 高（推論，需確認） | BD `helix_pfs1_0.WATCHDOG_TIMEOUT_CYCLES=96`；monitor_clk 接 pl_clk1；`ps_sideband_watchdog_emio_candidate_002.sv` 的 F_TIMEOUT 是黏滯的 |
| R2 | 控制時脈（txoutclk）沒有起來時，HPM1 橋不會回 READY，CPU 存取會卡住；只能靠 FPD ATB 逾時 | 高 | `ps_control_fabric_three_pages.sv:76-79`；`ps_hpm1_pfs1.h` 註解寫明 load/store 內不能做軟體逾時 |
| R3 | BSP／xparameters 來自舊 XSA：stream manager 已換成 SID1 v1.1，`stream_manager_v1_0` 驅動與 XPAR 名稱不對 | 中 | BD component diff |
| R4 | PFS1 換成 shared_s02：新增 0x200、未知位址回 SLVERR、EMIO feedback；子 DCP 沒有原始碼溯源 | 中 | 第 2 節；`PROVENANCE.json` |
| R5 | 舊 app 和新 PL 一起跑：舊 app 不會武裝 watchdog，RF 預期被擋；寫 0xB000A000 的語意已經變成 SID1 v1.1 | 中（推論） | 舊 `main.c` 的 init 序列 |
| R6 | EMIO bits 0–6 同時被舊 rx/tx reset 使用；v8 的 emergency GPIO 會排除整個 bank 5 的其他寫入者，和舊 GPIO 驅動可能衝突 | 中 | BD emio net；`ps_emergency_gpio.h` 註解 |
| R7 | AXM v1.1 與 git v1.0 並存，重建時可能拿錯版本 | 中 | header SHA 不同 |
| R8 | 位址表 | 低 | 54／54 相同 |
| R9 | PS 時脈與 reset | 低 | PL0 99.999 MHz、PL1 124.999 MHz，PS 參數 0 差異；HPM1 新同步器只多約 20 ns |

---

## 6. 韌體工作計畫

| 步驟 | 內容 | 預估 | 需要授權 |
|---|---|---|---|
| W0 | 三個決策：(a) 路線 A（v8 owner 併入舊 app）或 B（bring-up 移植進 v8）；(b) watchdog 96 cycles 是否要改；(c) mailbox cancel 是否要進韌體 | 0.5 天＋使用者決定 | 決策本身 |
| W1 | 韌體原始碼納入 git：約 215 份 A53 源檔、v1.1 AXM、BSP 產生與 link 腳本、Host 測試；白名單 add | 1–2 天 | commit 白名單 |
| W2 | 從 final.dcp 匯出 bitstream＋XSA，並核對 HWH | 0.5 天（機器約 1–2 小時） | Vivado、DCP 開檔 |
| W3 | 用新 XSA 重產 BSP、FSBL、PMUFW；修正 stream_manager_sid1 的 xparameters；重跑 config009 BSP review | 0.5–1 天 | XSCT |
| W4 | 撰寫 `psapp_platform_boot_config_009`：租約 callbacks，量測值先用明確標示的 placeholder；Host 模型測試 | 3–5 天 | 否 |
| W5 | 平台 bring-up：LMK/LMX、RFDC、UDP stack、ETH/TX DMA、xbar、SID1、PBM1、EMIO 31/32/63、舊命令路徑 | 5–10 天 | 否 |
| W6 | 完整 ELF（linker script、記憶體配置、cache 屬性）與 QEMU 冒煙 | 2–3 天 | QEMU 建議確認 |
| W7 | bootgen 產生 BOOT.bin 並核對 payload | 0.5 天 | BOOT 產出 |
| W8 | Lab 第 1 輪（不開 RF）：UART 開機、量 25 ms 預算、讀 HPM1/PFS1/AXM、ATB 逾時注入、watchdog 武裝與心跳 | 1 次 lab | 部署、板卡 |
| W9 | Lab 第 2 輪：Ethernet 控制交易 25 ms、mailbox request/reply/error | 1 次 lab | 同上 |
| W10 | Conducted RF | 另訂 | RF |

可選的 Stage 0（推論，有風險）：仿照 P3 的 `package_boot.py`，用 final.dcp 的 bitstream 搭配 e81 的 FSBL/PMUFW 與舊 app，只驗 PS 開機、Ethernet 和暫存器讀取。這可以提早發現 R2、R6，但 RF 預期會被 PFS 擋住。

---

## 附註

- 唯讀檢視（ps）時，主機上有 m114064552 的 `tools/run_rf_sense.py` 正在執行（已跑約 4 小時 53 分）；沒有看到其他 Vivado／XSim／XSCT。
- 本報告用到的兩個暫存解析腳本也在同一 scratchpad：`bdaddr.py`、`bdnets.py`。
