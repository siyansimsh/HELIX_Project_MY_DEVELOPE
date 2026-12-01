# bitstream B（重建 A，c213540a）的 HW/SW 契約

日期：2026-11-30（11/30 lab 之後，離線整理）。範圍：bitstream B 裡「要等軟體做某件事才會放開或允許」的 PL 條件，以及軟體做錯事就會讓 PL 永久鎖死的條件。

依據：
- RTL：`board/rtl/`，加上 `board/rebuild_a/rtl/` 覆蓋層（PFS1 與 HPM1 的 F2 版本，見 `board/rebuild_a/OVERLAY.tsv`）。
- 接線：stage0b XSA 的 `design_1.hwh`。
- 實板證據：[LAB_20261130_SUMMARY.md](LAB_20261130_SUMMARY.md)。

本文的行號都是 2026-11-30 時的版本。

比對的兩個 app：
- **B3 app**：舊 Direct-RF app（75bc63fc）＋ [firmware/lab_nov30](../firmware/lab_nov30/README.md) 的 B2／B2d2 v2 修改，搭配 FSBL' F1。
- **A1 app**：`/home/lab609/HELIX_a1_firmware_wt/HELIX_REALTIME_SISO_ISAC/firmware/a1/app`（feature/a1-firmware，BOOT_A1 c51b5ad5…，搭配舊 FSBL 7e4b7197）。A1 沒有上板過。

## 0. 為什麼這份清單重要

這些條件大多是**單向、黏住的**。違反一次，PFS1 fence 就會把 `run_udp_resetn`／`run_rf_resetn` 永久拉低，網路、控制與 RF 全部停住，只能冷開機恢復。PS 端看到的通常只有「沒有回覆」。

fault 匯流的路徑如下：

```
NET1/LWE/foreign_dma/legacy egress/HWE ──► network_control.udp_causes ─┐
PBM1 pbm_fatal ─────────────────────────► ethernet_axis.udp_causes ◄──┘──► PFS1 udp_causes ─┐
FCG1 config_faults ─────────────────────► fcg1.rf_causes ───────────────► PFS1 rf_causes ──┤──► fence tripped
HPM1 bridge_faults（warm/timeout/response）► combined_ps_causes ───────────► PFS1 ps_causes ──┘   → run_*_resetn 永久低
watchdog faults／EMIO 64 ───────────────► retained_ps_emergency（FDPE 鎖存）──► udp/rf terminal stop
FPD ATB error IRQ／tx_owner owner_fault ──► fpd_atb_pfs_fault ──► PFS1 local_owner_fault ──► watchdog F_REQUEST
```

## 1. 條件清單

欄位說明：
- 「需要韌體做什麼」：包含「不可以做什麼」。
- 「B3／A1」：✔ 做到、✘ 沒做到、— 不適用或不需要、⚠ 有風險或順序錯。

### C1　FSBL 的 pl_resetn0 序列 vs F2 開機判定

| 項目 | 內容 |
|---|---|
| RTL | `rebuild_a/rtl/helix_pfs1_0/ps_sideband_watchdog_emio_candidate_002.sv`：qual 第 30–42 行，F_PS_RESET 第 53、71–74 行；`platform_fault_fence_shared_s02.sv` lifetime tap（F2）；`platform_status_csr_emio_feedback_candidate_002.sv`；`rebuild_a/rtl/helix_hpm1_control_0/ps_control_fabric_three_pages.sv:50-57` |
| 放開條件 | pl_resetn0（EMIO 95 = GPIO DATA_5[31]，PS8 wrapper `assign pl_resetn0 = emio_gpio_o_temp[95]`）連續放開 2^18 週期，各 domain 分別為：watchdog 2.10 ms、CSR 2.62 ms、tap 1.68 ms、HPM1 2.62 ms。之後**任何**低電位都會被當成 warm reset |
| 韌體 | FSBL：只放開、不打高-低脈衝（F1）。app：永遠不碰 EMIO 95 |
| B3 | ✔ FSBL' F1（實證：B3 進入 main 時 su bit4=0）。app 的 config_gpio 只迴圈到 EMIO 0–94 ✔ |
| A1 | ✘ BOOT_A1 用的是舊 FSBL 7e4b7197，會重現 B2d2 v2 的 emergency（進入 main 時就已鎖住） |
| 備註 | 機制尚未完全解開（L0=0、isolation removal 55.5 ms 與 XSim 矛盾），由 Codex 平行處理（`results/codex_f1_mechanism_001/`） |

### C2　PFS1 fence：run_udp_resetn／run_rf_resetn

| 項目 | 內容 |
|---|---|
| RTL | `rebuild_a/rtl/helix_pfs1_0/platform_fault_fence_shared_s02.sv:60-62`（tripped）、`:81`（reset_launch）、`:83`（udp release）、`:102`（rf release） |
| 放開條件 | tap armed（phy_tx_rst、phy_rx_rst、rst_ps8_0_96M3 都放開，並持續 1.68 ms）且沒有 raw_fatal、沒有 tripped（emergency 或 udp/rf/ps causes）、沒有 terminal stop。96M3 的時脈是 MTS clk_out2，**要等 app 設定 LMK 後才會出現**，所以 fence 最早在 LMK 之後 1.68 ms 才 armed |
| 韌體 | 不需要寫入；但要避開本表所有 fault 來源（C3–C14） |
| B3 | ✔（實板：ARP 回覆，表示 run_udp_resetn 已放開） |
| A1 | ⚠ 受 C1、C6、C8 影響 |

### C3　PFS1 watchdog：ARM（EMIO 31）／HEARTBEAT（EMIO 32）

| 項目 | 內容 |
|---|---|
| RTL | `ps_sideband_watchdog_emio_candidate_002.sv:73-74`（emergency_fault／permit）、`:98` F_STALE_ARM、`:102` F_ARM_DROP、`:108` F_TIMEOUT；`ps_pl_emergency_route_shared_s02.sv:65`（request） |
| 放開條件 | 武裝前：開啟 GPIO 輸出時 ARM 必須是 0（arm_low_seen），之後才能拉 ARM=1。武裝後：每 12,500,000 個 pl_clk1（約 100 ms）內必須翻轉一次 HEARTBEAT；ARM 不可掉回 0；不可關閉輸出 |
| 韌體 | 依序：輸出致能且 ARM=0 → 等 arm_low_seen（0x200 bit0）→ ARM=1 → 立刻翻轉 HB → 週期性翻轉 |
| B3 | — 不武裝（su bit0=1、bit1=0），所以 C6 的 owner_permit 永遠不成立 |
| A1 | ✔ wd owner 狀態機加上 10 ms 心跳 task（由 wdArm 指令觸發）；config_gpio 有遮罩 31/32/63/64（A1_PLAN C1） |

### C4　EMIO 63（owner fault）／EMIO 64（provider）

| 項目 | 內容 |
|---|---|
| RTL | `ps_pl_emergency_route_shared_s02.sv:49-50`：`!t && o` 就成立；EMIO 64 由 posedge 鎖存成 provider_event |
| 放開條件 | — 這是 fault 輸入：OEN=1 且 DATA=1 就是 emergency |
| 韌體 | 兩者保持 0；EMIO 64 只用在致命錯誤路徑 |
| B3 | ✔（B2d2 v2 實測：main 時 OEN=0；config_gpio 之後 DATA 4[31]=0、DATA 5[0]=0） |
| A1 | ✔（63 恆為 0，64 只在致命錯誤時拉高，A1_PLAN D3、C6） |

### C5　EMIO 95（pl_resetn0）

| 項目 | 內容 |
|---|---|
| 放開條件 | 見 C1 |
| 韌體 | app 永遠不可以寫 DATA_5[31]、DIRM_5[31]、OEN_5[31] |
| B3 | ✔（config_gpio 用 RMW，沒有改到 bit31；實測 d5=0x80000000、oen5=0x80000000 或 0xffffffff） |
| A1 | ✔（同樣的迴圈範圍） |

### C6　DAC owner gate：RFDC DAC0 s0_axis_aresetn

| 項目 | 內容 |
|---|---|
| RTL | `rtl/helix_tx_owner_0/tx_dac_emergency_boundary_candidate_002.sv:42`（axis_resetn = rf_dac_clock_valid）；`rebuild_a/.../ps_pl_emergency_route_shared_s02.sv:98`（owner_permit = gpio_outputs_enabled && watchdog_permit && first_heartbeat_seen）；hwh：`usp_rf_data_converter_0.s0_axis_aresetn ← tx_blocks_helix_tx_owner_0.dac_axis_resetn`（P3 接的是 rst_ps8_0_96M2） |
| 放開條件 | owner_permit && !emergency && run_rf_resetn && 原始 reset 都放開 && 沒有 ready/reset violation |
| 韌體 | **先**開輸出 → 武裝 → 第一次 heartbeat，**之後**才能 `XRFdc_Reset(DAC,0)`（或 StartUp）。否則 IPSM 停在等 AXIS reset 的狀態，Reset 會逾時失敗 |
| B3 | ⚠ 只做了繞過（DAC deferred，DAC 未啟動；loadSSB／triggerTX 回 FAILED） |
| A1 | ✘ **順序錯誤**：init_drivers 先跑 conv_init 才 a1_platform_boot／武裝，而且 A1 的 rfdc_driver.c:226-227 對 DAC reset 失敗仍是 `return XRFDC_FAILURE` → init 在 conv_init 中止，GPIO／SD／DMA／UDP 都沒有初始化（會重現 BOOT-A 的失敗） |

### C7　HPM1 控制橋（0xB0020000：頁 0 AXM、頁 1 HWE、頁 2 LWE）

| 項目 | 內容 |
|---|---|
| RTL | `rebuild_a/rtl/helix_hpm1_control_0/ps_control_fabric_three_pages.sv:57`（startup_armed）、`:68`（target_resetn）、`:91-94`（s_*ready 要等 startup_armed）、`:126`（timeout_fault） |
| 放開條件 | startup_armed：pl_resetn0 與 run_udp_resetn 都放開並持續 2^18 個 pl_clk0（2.62 ms）。**之前的存取會卡在 AXI 握手**。每筆交易都要在 MAX_PS_CYCLES=4096 個 ps_clk（約 41 µs）內由後端回應，否則 timeout_fault → bridge_faults → ps_causes → fence trip |
| 韌體 | 只在 run_udp_resetn 放開 2.62 ms 之後才存取；只存取後端時脈確定在跑的頁面（例如 AXM→FCG1 需要 RF 時脈，也就是 LMK 之後） |
| B3 | — 不存取 |
| A1 | — 不存取（A1 沒有 LWE／AXM） |

### C8　target_resetn／run_udp_resetn 沒有 PS 可讀的就緒指示（**第 4 個缺口**，見第 2 節）

| 項目 | 內容 |
|---|---|
| RTL | target_resetn 只經過 `ps_control_fabric_three_pages.sv:68` 的同步器；PFS1 CSR（0x08、0x0C、0x200）、NET1、HPM1 都沒有可以安全讀取的「run_udp_resetn 已放開」位元。reset 接在 target_resetn 上的 slave（network_control 的 NET1 在 0xB0050000、PBM1 在 0xB0040000、AXM window）在 reset 期間 `s_*ready=0` |
| 放開條件 | 純 HW（C2） |
| 韌體 | 存取 NET1／PBM1／HPM1 之前必須確定 run_udp_resetn 已放開，但沒有暫存器可以確認。沒啟用 ATB 時：存取會卡住，直到放開為止（若永遠不放開，CPU 就卡死）。**啟用 ATB 時（A1）：卡住超過 ATB 逾時 → FPD ATB error IRQ → `fpd_atb_pfs_fault` → PFS1 local_owner_fault → F_REQUEST → emergency（永久）** |
| B3 | — 不存取（B4 要處理） |
| A1 | ⚠ 現在不會存取這些 slave；但 A1 在 init 最前面就啟用了 ATB（`a1_platform_early`，PRESCALE 0），之後只要加上 NET1／LWE，就會踩到這個陷阱 |

### C9　NET1 profile（0xB0050000）

| 項目 | 內容 |
|---|---|
| RTL | `rtl/design_1_helix_network_control_0_1/network_profile_csr.sv:42`（profile_ready）、`:80-89`（stage／commit）；`helix_network_rxr_control_mount.v:181`（ps_match：來源 IP／MAC／port 等於 peer，目的 IP 等於 local_ip）；`rtl/design_1_helix_ethernet_axis_0_0/sealed_control_frame_router.sv:92`（第一拍時 profile 未就緒 → PS 封包 drain，ARP 不受影響） |
| 放開條件 | 0x40–0x58 七個 word 各寫一次（nonce≠0、local_ip、peer_ip、peer_mac〔非 0、非群播、非 02:00:00:00:00:00〕、hrc_peer_port≠0、legacy_peer_port≠0）→ 寫 0x030=1。commit 時 udp_stack 的 live IP 必須等於 local_ip 而且穩定。任何錯誤寫入都會留下黏住的 BAD_ACCESS／BAD_COMMIT → profile 這輩子不會就緒 → udp_causes 0x01000000 → fence trip |
| 韌體 | UDP10G_init（寫入 IP）**之後**、任何 PS UDP 流量**之前**完成 bind；peer = Host（192.168.5.1、90:e2:ba:ed:09:e8、legacy_peer_port 10000）。nonce／hrc_peer_port 與 LWE／HRC 共用 |
| B3 | ✘ 沒做（實板：ARP 通、UDP/10000 被 drain） |
| A1 | ✘ 沒做 |

### C10　foreign_dma：profile 就緒前不可以做 MM2S

| 項目 | 內容 |
|---|---|
| RTL | `helix_network_rxr_control_mount.v:206`：`s_dma_tvalid && !profile_ready` → foreign_dma 永久為 1 → 回覆路徑永久關閉，同時 udp_causes 0x01000000 → fence trip |
| 韌體 | NET1 bind 完成之前，ETH DMA MM2S 不可以送出任何東西 |
| B3 | ✔（沒有收到命令就不會回覆） |
| A1 | ✔（同上） |

### C11　LWE1（HPM1 頁 2）：每一筆 4 byte 回覆都要事先登記

| 項目 | 內容 |
|---|---|
| RTL | `rtl/design_1_helix_network_control_0_1/sealed_legacy_wire_event_csr.sv`（module `sealed_lwe`）：`:31` permit、`:75` bind（nonce 必須等於 NET1 nonce、counters 全部 retired）、`:76` stage→ACTIVE（ticket、tx_seq 單調遞增、value）、retire（cmd 5）；MAX_CYCLES=2^20 個 udp_clk（約 6.7 ms） |
| 放開條件 | bound，而且 phase=ACTIVE，而且回覆的 u32 等於事先登記的 value，ticket 對應到這一筆請求（ethernet_axis 的 legacy_frame_tracker 產生 ps_enqueued／completed／completed_ticket） |
| 韌體 | NET1 bind 之後 bind LWE；每筆回覆：先算出值 → stage ticket／tx_seq／value → commit → 送出 4 byte → 等 DONE → retire。讀取只能讀已知位址（未知位址會留下黏住的 fault → udp_causes 0x4000 → fence trip）；未 bound 前出現任何回覆或計數也會產生 fault |
| B3 | ✘ 沒做（舊 cmd_parser 直接 sendUDPcmd） |
| A1 | ✘ 沒做 |

### C12　PBM1（0xB0040000）

| 項目 | 內容 |
|---|---|
| RTL | `rtl/design_1_helix_pbm1_dma_0_0/ps_bulk_rx_path.sv:40`（非 bulk：127 bytes 以內的 ASCII 直接送到 S2MM，超過則丟棄）；`ps_bulk_mode_csr.sv`（bulk enter/leave 的 stage／commit） |
| 放開條件 | 一般命令不需要軟體動作；loadSSB／bulk 上傳要先進入 bulk 模式 |
| 韌體 | 命令路徑：無。bulk：enter 前 stage lifetime／upload／total，leave 時剩餘量要剛好為 0；錯誤 → pbm_fatal → udp_causes → fence trip |
| B3 | ✔ 命令路徑（不需要）；— bulk（TX／loadSSB 禁止） |
| A1 | 同 B3 |

### C13　FCG1 native FFT profile（0xB0007000 legacy 口；native 口經 AXM）

| 項目 | 內容 |
|---|---|
| RTL | `rtl/design_1_helix_fcg1_0_0/fft_config_guard_cp400_001.sv:40`（profile_ready = sealed && …）；`helix_fft_config_mount.v:88`（fft_data_resetn 要等 profile_ready && rf_run_resetn && legacy_data_resetn）、`:95`（config_faults → rf_causes）；legacy 口寫入有 strobe 時回 SLVERR，RF reset 期間 awready=0 |
| 放開條件 | 透過 HPM1 AXM 頁把 FFT 設定 seal 之後，FFT／RXR 資料面才會放開 |
| 韌體 | RX7.2x 之前用 native 路徑完成 seal；不要寫 legacy 0xB0007000 |
| B3 | ✘ 沒做 → RX7.2x 預期 0 bytes（kit 本來就允許記 UNKNOWN） |
| A1 | ✘ 沒做 |

### C14　TX 設定 guard（0xB000B000 OFDM、0xB000C000 UPS）

| 項目 | 內容 |
|---|---|
| RTL | `rtl/design_1_helix_{ofdm,ups}_cfg_guard_0/helix_tx_cfg_guard.v:156`：legacy 口寫入回 DECERR |
| 放開條件 | 只有 tx_owner（AXM 的 TGP／TCC 頁）能設定 OFDM／UPS |
| 韌體 | 不可以對舊位址 readReg（會 sync abort）或 writeReg（會 SError，A1 視為致命）；TX 設定走 owner |
| B3 | — TX 禁止；Host 的 configure 流程如果寫這些位址就會出錯 |
| A1 | 同 B3；A1 在 SError 時會拉 EMIO 64（emergency） |

### C15　GIC 單一 owner（FreeRTOS tick）

| 項目 | 內容 |
|---|---|
| 來源 | 不是 PL 條件，是韌體契約：舊 `udp_dma_driver.c` 的 SetupIntrSystem() 會自己呼叫 `XScuGic_CfgInitialize` 並換掉 IRQ handler → TTC0 tick 停止（B2d 實測 tick 停在 165） |
| 韌體 | 使用 FreeRTOS port 的 `xInterruptController` |
| B3 | ✘ 舊行為（PFS IRQ、心跳 task、vTaskDelay 都不能用） |
| A1 | ✔ 已修（A1_PLAN C3） |

### C16　FPD ATB（PS 端開關，會把 C7、C8 從「卡住」變成「致命」）

| 項目 | 內容 |
|---|---|
| 接線 | `ps_pl_irq_fpd_atb_error` → `fpd_atb_pfs_fault`（`rtl/design_1_fpd_atb_pfs_fault_0/helix_fpd_atb_fault.v`）→ PFS1 local_owner_fault → watchdog F_REQUEST → emergency |
| 預設 | reset 時 ATB_PRESCALE enable=0、RESP_EN=0（不偵測）；舊 FSBL／PMUFW／psu_init 都不啟用 |
| 韌體 | 啟用之後，任何一次超過逾時的 PL 存取都是致命的 |
| B3 | — 未啟用（B2d2 v2 實測 ISR=0） |
| A1 | ⚠ 在 init 最前面啟用（HPM1 埠，PRESCALE 0）→ 搭配 C8 會出問題 |

## 2. 沒做到或順序錯誤的項目

| # | 項目 | B3 app | A1 app | 今晚的缺口？ |
|---|---|---|---|---|
| 1 | C6 DAC owner gate：要先武裝＋心跳才能 reset DAC | ⚠ 只繞過，DAC 未啟動 | ✘ 順序錯，而且 DAC reset 失敗仍是致命 → init 中止 | 缺口 1 |
| 2 | C1 FSBL pl_resetn0 脈衝 | ✔ F1（暫時） | ✘ 舊 FSBL | 缺口 2 |
| 3 | C9 NET1 bind（UDP10G_init 之後、任何 PS UDP 之前） | ✘ | ✘ | 缺口 3 |
| 4 | C11 LWE 逐筆登記 | ✘ | ✘ | 缺口 3 |
| 5 | **C8＋C16 沒有 run_udp_resetn 就緒指示；搭配 ATB 時，提早存取 NET1／PBM1／HPM1 會造成永久 emergency** | — | ⚠ | **第 4 個（新）** |
| 6 | C7 HPM1：startup_armed 前會卡住；後端 41 µs 內沒回應就 timeout_fault → fence trip（例如 LMK 前經 AXM 存取 FCG1） | — | — | 第 4 個的延伸 |
| 7 | C13 FCG1 native seal（RX7.2x、RXR） | ✘ | ✘ | 新，但 kit 已允許 RX7.2x 為 UNKNOWN |
| 8 | C14 舊 TX 設定位址回 DECERR | —（TX 禁止） | —（TX 禁止） | 上 TX 前必須處理 |
| 9 | C15 GIC 雙重初始化 | ✘ | ✔ | 已知（A1 C3） |

### 第 4 個缺口的說明

C8 不是單純的「沒做到」，而是**契約本身少了一個可以觀察的訊號**：
- **沒有就緒指示**：軟體要碰 NET1、LWE、PBM1、AXM（全部在 target_resetn 底下）之前，沒有任何暫存器能告訴它 run_udp_resetn 已經放開。
- **放開時間由 HW 決定**：最早要到 app 設定 LMK 之後 1.68 ms，加上 HPM1 的 2.62 ms。
- **沒啟用 ATB 時**：太早存取，只會卡住到放開為止；如果因為 C1–C6 而永遠不放開，就會無聲地卡死。
- **啟用 ATB 時（A1 的設計）**：同一個錯誤會變成 PFS1 的永久 emergency，而且 emergency 本身又會讓 run_udp_resetn 永遠不放開，形成自鎖。

B4／A1 整合 NET1／LWE 時必須先決定以下其中一種做法：
- (a) 等待固定的保守延遲，例如 LMK 之後至少 10 ms。
- (b) 先讀一個保證不會卡住的指示。目前不存在，要新增 HW。
- (c) 在第一次存取前暫時不啟用 ATB，或排除 HPM1 埠。

### 第 4 個缺口的決定（2026-11-30，使用者）

- **近期（B4）採 (a)＋(c)**：
  - (a) LMK 設定完成後，先等待一個可調的常數（預設 20 ms，遠大於 tap 1.68 ms、HPM1 qual 2.62 ms，以及從 FSBL 算起約 4.3 ms 的 HPM1 armed），才做第一次 target_resetn 底下的存取。
  - (c) ATB 在第一次 NET1 讀取成功、內容合理（MAGIC 0x3154454e、VERSION 0x10000）之前，維持 reset 值（關閉）；之後才啟用。
- **長期（下一版 bitstream）採 (b)**：新增一個不會卡住的 udp／target ready 指示，例如放在 PFS1 CSR 的已知位移、由 pl_clk0 domain 同步的 run_udp_resetn／target_resetn／HPM1 startup_armed 狀態位元。列入重建 B 之後的 bitstream 待辦。

## 2A. A1 修正待辦（A1 暫時不動，B4 先行）

1. **conv_init 的 DAC**：
   - A1 的 `rfdc_driver.c:226-227` 現在是 DAC reset 失敗就致命，要改成延後且非致命（同 B2：`DAC deferred (owner gate)`）。
   - 正式做法：在武裝、第一次心跳之後，由 owner 重新執行 `XRFdc_Reset(DAC,0)`／StartUp，並確認 IPSM 到達 state 15。
2. **FSBL**：BOOT_A1 改用 FSBL F1（`firmware/lab_nov30/fsbl_f1_all.diff`），或等 Codex 的正式方案（`results/codex_f1_mechanism_001/`）。
3. **NET1／LWE**：同 B4 的實作（C9、C11）：
   - 依序是 UDP10G_init → 等待 (a) → NET1 bind → 讀回確認 → 啟用 ATB → LWE bind → 才建立命令 task。
   - 每筆回覆都要經過 LWE 的 stage／commit／retire。
4. **第 4 個缺口**：A1 的 `a1_platform_early` 現在在 init 最前面就啟用 ATB，要依 (c) 移到第一次 NET1 讀取成功之後；並遵守 (a) 的延遲。
5. A1 的 GIC 單一 owner（C15）已經做到，保留。

## 3. 尚未驗證（需要 XSim 或上板）

- kit B 段的 RX8（split 5／4）在 B 上透過舊 legacy 路徑：packetizer_sid1（0xB0015000）與 stream_manager_sid1（0xB000A000）的 legacy 寫入語意，以及 `sid1_udp_aggregate` 的 adc_issue_fault 是否會產生 udp_causes。這兩個 IP 的原始碼只在 results/，本次沒有讀。
- three_stream_mac_owner 是否讓 legacy RF payload（RX8 資料）在 NET1 未 bind 時通過。
- 舊 `enableRX`／`changeRXsplit` 透過 EMIO 打的 RX soft reset，是否會經 FCG1 或 event write tag 產生 rf_causes。F2 的 tb_f2 把 rf_causes 固定為 0，沒有涵蓋。
- C8 的實際放開時間，相對於 LMK 和 app 時間軸。

### 第 3 節更新（2026-12-01，XSim 結果；上面四條保留原文）

收據：`results/net_contract_xsim_20261201_001/`（`XSIM_RECEIPT_final.json` PASS_NET_CONTRACT_XSIM、`XSIM_RF_RECEIPT.json` PASS_RF_SOFT_RESET_XSIM、README.md）。

- **RX8 legacy 路徑**：上游（packetizer_sid1 → legacy_s02_adc_cdc → legacy_s02_path → sid1_udp_aggregate）只做靜態檢查，沒有接到 NET1 或 FCG1，只受 run_udp_resetn、s02_fabric_ready、RX soft reset 控制。packetizer／stream_manager 的 legacy 寫入語意與 adc_issue_fault 仍是 UNKNOWN。
- **three_stream_mac_owner 與 NET1**：legacy RF 那一路不看 profile_ready（XSim rx8 模式）。但 legacy UDP TX 的目的 IP 是 legacy RX 最後學到的來源 IP（`udp_stack_64b_top.v:514`），而 bind 之前 PS port 的命令都被丟，所以實際上 **bind 之前的 RF 送不到 host**。如果在任何命令被接受之前就送 RF，ARP 會打向 gateway 192.168.5.255，legacy TX 會卡住約 29 s（rx8stall）。bind 之後，RF 封包與 LWE 回覆並行時兩者都正常。
- **EMIO RX soft reset**：沒有產生 rf_causes／udp_causes，NET1 未 bind 與已 bind 兩種情況都一樣（tb_rf，PROFILE 0／1）。
- **C8 放開時間**：XSim early 模式顯示，target_resetn 放開之前的 NET1 存取會停住、不報錯；HPM1 在 startup_armed 之前也會停住、不報錯（run_udp 後約 2.62 ms）。B3 時間軸上 LMK 到 init_done 約 1.26 s，遠大於 (a) 的 20 ms。實板放開時間仍是 UNKNOWN。

### C17　SFP link 連續性（2026-12-01 新增，第 5 個缺口）

| 項目 | 內容 |
|---|---|
| RTL | `rebuild_a/rtl/helix_pfs1_0/platform_fault_fence_shared_s02.sv:168-176`（armed 之後 rx_resetn 掉一次就鎖住 rx_event）、`:79-84`（raw_fatal → run_udp_resetn 永久拉低）；`bd/cwd/udp_stack_0/seed_eth/hdl/eth_phy_10g_rx_watchdog.v`（16×125 µs 沒看到 sync header 就要求 RX reset）；`eth_10g_v1_0.v:81,232`（RX reset 要求 → gt_reset_rx_done 下降 → phy_rx_rst） |
| 放開條件 | tap armed 之後的整個 configuration 期間，link 都不能掉（拔線、對端 ifdown、對端網卡重設） |
| 韌體 | 沒有辦法挽回，只能偵測：B4 在第一次 NET1 存取前讀 PFS1 st bit1／flt／su bit4。若 link 從頭到尾沒起來、tap 沒有 armed，NET1 讀取會停住（沒有 PS 可讀的就緒指示，C8） |
| 操作 | 上電前 SFP 已接、enp2s0 UP 而且有 carrier；session 期間不動網路介面 |
| B3 | 實板：link 正常（ARP 通），沒有觸發 |
| 下一版 bitstream | 和 (b) 合併考慮：PS 可讀的 tap armed／run_udp 狀態；評估 link 掉線是否應該當成永久 fatal |

### C15 補充　原 HELIX 潛伏缺陷與 B4.1

已封存原 app ELF `75bc63fc1965874aa740148d979590cd50e8f08ba7aa13c81b4c556ab75e721b` 中，recv_buf 指標值為 0x10000，落在 XRFdc_CustomStartUp 的指令區；tx_buf 由 BSS 起值 0 指向 _vector_table。兩個指標自身分別存於 0x5dca0／0x6cea0。原版與 B4 都有這項潛伏缺陷；先前交易是否實際改寫及後果須依各次實驗判讀。[原 ELF 證據](../results/codex_b4_review_002/independent/legacy_75bc.json) · [B4 部署撤回原因](../results/codex_b4_review_001/REVIEW.md)

B4.1 app a8644781 的 DMA 緩衝區在 HP0 可達低位 DDR，64-byte 獨占對齊，RX 掛出前清理、IOC 後失效化，MM2S 送出前清理。共用 FreeRTOS GIC，121／122 是 level-high；命令 task 只在 DMA／IRQ 與 NET1／LWE 初始化成功後啟動。掛起的 RX 保留同一個緩衝區，terminal error 停止解析；每筆回覆等待 MM2S、LWE 完成及 retire。B4.1 的 ATB 在第一次有效 NET1 identity 之後、NET1 commit 之前啟用。A1 的順序另見上節。實板需逐筆核對 Address/Value、LWE ticket、雙向 IRQ 計數、tick 及 Host 封包。[map](../results/b41_codex_build_001/Release/HELIX_freertos_directrf.map) · [QEMU 交錯測試](../results/b41_codex_build_001/irq_model/attempt_001/RECEIPT.json) · [操作清單](LAB_B41_KIT_SUPPLEMENT.md)

### 2026-12-01 B4.1 實板結果（只追加；上文不改）

來源：[LAB_20261201_B41_SUMMARY.md](LAB_20261201_B41_SUMMARY.md)，原始證據在 `results/b41_physical_UbKjA2C5/`。

- **C9／C11／C15**：實板通過。NET1 bound 3/0/7f、LWE bound 21/0。18 筆控制讀取的 LWE n 與 IOC tx/rx 連續，回覆值四方一致。121／122 cfg=1（level）、68 en=1，tick 100 Hz。
- **C6**：DAC0 state 讀值 14（0xE）、status 0x00C0FC4F。依 PG269 的狀態編號（未在 repo 內查證），14 是等待 AXI4-Stream reset 解除。與 owner gate 擋住 DAC0 `s0_axis_aresetn`（不武裝、owner_permit 不成立）一致；單次讀值，不排除其他原因。
- **C17／C8**：本次 link 全程沒有掉線（carrier_changes 不變），沒有觸發 C17；阻塞 MMIO 也沒有出現。兩者仍為 UNKNOWN。
- **第 3 節 RX8 legacy 路徑**（範圍外，操作者決定，只記錄不升格）：
  - **結果**：NET1 已 bind，Host 命令已被接受，kit B61（split 5、65536 B）的 triggerRX 回 ACK=16，但 0 bytes。板子沒有送出任何資料 frame，也沒有對 Host 發 ARP。pre／post 的 PFS1 status／faults 為 0、startup 0x53470101，fence 沒有 trip。
  - **診斷讀取**：stream_manager_sid1 0xB000A000＝0x80000000，表示 bit31 已寫，但 RX fragmenter 的 transfer_completed=0。+0x04（legacy MSS）＝0、+0x08（legacy IFG）＝0、+0x0C＝8192；+0x1C mailbox 閒置（0x53490000）。PS GPIO DATA_3＝0x40，即 ENABLE_RECV=1、HARD_RESET_RX=0。
  - **新的候選缺口（待 XSim）**：sid1 版 legacy fragmenter 的 MSS／IFG 取自 stream_manager +0x04／+0x08（`stream_manager_top_status.v:181`、`stream_manager_rx_owner.sv:47-48`）。B4.1 沿用原版 `rx_driver.c`，只寫 +0x00 與 +0x0C，從未寫這兩個暫存器。mss=0 時 `packet_fragmentation_descriptor.v:135-143` 的 MSS 切段不成立，只在整個 transfer 結尾才拉 tlast。這是否就是 fragmenter 沒有完成的原因（例如下游 commit FIFO 頂住），以及上游是否有資料，都待 XSim 確認。
  - **packetizer／stream_manager 寫入**：本次寫入沒有造成 abort、fault 或 fence trip。stream_manager_sid1 的 AXI 回應固定為 OKAY，讀取沒有副作用（`stream_manager_status_axi.v`）。
