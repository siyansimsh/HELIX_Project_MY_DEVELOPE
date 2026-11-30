> git 內的副本。原檔：`results/nov30_physical_Jr85Dj2x/SUMMARY.md`（results/ 不在 git 裡）。完整逐步紀錄：[LAB_20261130_NOTES.txt](LAB_20261130_NOTES.txt)。ELF／FSBL 修改與重建方式：[firmware/lab_nov30/README.md](../firmware/lab_nov30/README.md)。下文的 `results/…` 路徑相對於 `HELIX_REALTIME_SISO_ISAC/`。

# 2026-11-30 ZCU208 上板總結（nov30_physical_Jr85Dj2x）

本子專案第一次上板。依 kit（`results/lab_readiness_20261129_001/kit/COMBINED.md`）開始，BOOT-A 判為異常後，**由操作者決定偏離 kit**，改走 ELF 與 FSBL 診斷路線。逐步紀錄、時間點與證據路徑見同目錄 `NOTES.txt`。今晚沒有 commit，沒有 TX、loadSSB、triggerTX、wd-arm、ARM，沒有連板 XSCT/JTAG。原卡已還原（`SD_RESTORED.txt`，12/12 OK）。

## 1. 各映像結果

| 映像 | BOOT sha256 | 組成（與前一版的差異） | 結果 |
|---|---|---|---|
| A | 14bfee9a… | stage0 bitstream（rebuild_004）＋ELF 75bc63fc | conv_init 的 `XRFdc_Reset(DAC,0)` 失敗 → init 中止 → 之後 DMA error 15 洗屏。判為**異常**（DAC owner gate 死結），S0-1 無法觀察 |
| B2 | 2b48a384… | bitstream B（rebuild A，c213540a）＋B2 ELF（DAC reset 失敗改成不致命） | init 完成，但 B3 沒有回覆，Ethernet 完全沒有封包出來（連 ARP 都沒有） |
| B2d | 344d9257… | B2＋唯讀 PFS1 CSR 列印 | st=6、flt=0、su=0x53470130、first_causes=emergency、raw mask=0。每秒列印沒有出現（舊 udp_dma 重新初始化 GIC，FreeRTOS tick 停止） |
| B2d2 v2 | 3cea8587… | B2＋12 個 init 檢查點（PFS1 CSR、FPD ATB ISR、GPIO DATA/OEN 4/5） | **進入 main 時 emergency 就已經鎖住**；ATB ISR=0；EMIO 63/64 未驅動；app init 無關 |
| B3 | df5321db… | B2d2 v2＋FSBL'（F1：拿掉 pl_resetn 高-低脈衝；F1d：計時與 GPIO 讀取） | **emergency 消失**（su=0x53470100→0x53470101，st=0，flt=0）；**ARP 回覆成功**（02:00:00:00:00:00）；但 UDP/10000 命令沒有回覆 |
| 原版（對照） | 867e2b05… | P3 bitstream＋75bc63fc | 正常開機（含 DAC00 Status）；`read udp_ip` **PASS**（0xC0A80580）；UART 印出 Address |

（B／A1 原 kit 映像沒有上板。BOOT_B2d2 第一版 0804af02… 建好但沒有部署，被 v2 取代。）

對照組使用同一張卡、同一條線、同一台 Host、同一個 probe，結果正常。所以 B 系列的問題來自 B bitstream 的 PL 契約，不是 Host、線材或 probe。

## 2. 三個已確認的 HW/SW 契約缺口

| # | 缺口 | 證據 | 現況 |
|---|---|---|---|
| 1 | **DAC owner gate 與舊 ELF 的 init 順序衝突**。B 系列的 RFDC DAC0 `s0_axis_aresetn` 改接 `helix_tx_owner_0/dac_axis_resetn`；只有在 `owner_permit = gpio_outputs_enabled && watchdog_permit && first_heartbeat_seen` 成立後才會放開。但舊 ELF 先 conv_init 才 config_gpio，而且從不武裝 watchdog → DAC tile 0 的 IPSM 走不到 state 15 | A 的 UART；hwh A/B 比對（P3 接 proc_sys_reset）；tx_dac_emergency_boundary_candidate_002.sv:42；ps_pl_emergency_route_shared_s02.sv:91 | **暫時繞過**：B2 ELF 把 DAC reset 失敗改成「DAC deferred」，並擋住 loadSSB/triggerTX。DAC 實際上仍未啟動 |
| 2 | **FSBL 的 pl_resetn0 高-低脈衝與 PFS1 F2 的 watchdog 開機判定衝突**。舊 FSBL 序列在實板上讓 watchdog 記下 fault（CSR 值與 XSim 的 F_PS_RESET＋F_MONITOR_RESET 0x3 情境逐值相同）→ emergency → udp_terminal_stop 永久擋住 `run_udp_resetn` | B2d2 v2：進入 main 時就已鎖住；B3：只拿掉脈衝，fault 就消失；XSim `results/pfs1_f2_board_signature_20261130_001`（S2） | **實證可用 F1 繞過**（FSBL'，未正式化）。機制未完全解開（見第 3 節） |
| 3 | **NET1／LWE 與舊 ELF 的 UDP 路徑衝突**。B 的 udp_stack 為 ISAC_RAW_MODE=2。`sealed_control_frame_router.sv:85-94` 在 profile_ready 低時 drain UDP/10000（ARP 仍可通過）；NET1 需要 staged tuple＋commit（`network_profile_csr.sv:42,80-85`），`helix_network_rxr_control_mount.v:181-185` 再核對來源與目的；回覆另受 LWE bind／ticket／ACTIVE 約束（`sealed_legacy_wire_event_csr.sv:30-31,75-78`）。舊 ELF 只設定 legacy IP/GW/IFG/size | B3：ARP 有回覆，但 UDP 沒有回覆；pcap（`B3/b3_retry.pcap`）；Codex 的原始碼追查（NOTES 22:45 節） | **未解決**。最先有原始碼依據的阻擋點是 NET1。ELF 整合是否足夠仍是 UNKNOWN；現有資料沒有指出必須改 PL |

附帶問題（已知，不是新缺口）：舊 `udp_dma_driver.c` 的 `SetupIntrSystem()` 會再初始化一次 GIC，並換掉 IRQ handler，FreeRTOS tick 因此在 UDP10G_init 後停止（A1_PLAN 第 33 行與 C3 已記錄）。

## 3. F1 的實證與尚未解開的機制

- **實證**：B2d2 v2 與 B3 只差 FSBL（boot header 中的分區名稱字串與 checksum、FSBL 區段；PMUFW、bitstream、app 逐 byte 相同）。B2d2 v2 在 main 時 su bit4=1，B3 在 main 時 su bit4=0，而且 MAC/ARP 開始運作。
- **F1D 量測**（B3）：
  - 進入 reset_config 時 DATA_5=0、OEN_5=0，也就是 **L0=0**。
  - DONE → isolation removal 回來：**5,551,565 counts ≈ 55.5 ms**。
  - isolation → reset_config：0.46 µs；F1 序列本身 1.56 µs。
- **矛盾**：XSim 中 L0=0 的標準序列是 CLEAN；能重現舊 CSR 值的是「pl_resetn0 在低脈衝前已連續高 2.10–2.62 ms」（S2），但實測 DATA_5[31]=0。
- **已排除**：
  - 「isolation 期間 PL 看到被箝位為高的 pl_resetn0」：若是如此，F1 也會在 isolation removal 時看到低邊緣，但 F1 沒有 fault。
  - ATB（ISR=0，而且 ATB_PRESCALE 的 enable 在 reset 時為 0）。
  - EMIO 63/64。
  - app init。
- **待查**：55.5 ms 的 isolation removal（PMU ROM XpbrPwrUpPldHandler）期間 PL 的實際狀態、舊脈衝在 PL 端的實際寬度與次數、F_REQUEST 暫態的可能性。CSR 無法區分 F_PS_RESET 與 F_REQUEST，因為 watchdog_faults 沒有接到可讀的埠。

## 4. 待辦

- **(a) NET1／LWE 整合進 app**：依 NET1 staged tuple＋commit、profile_ready、rxr_control 的來源核對，以及 LWE bind／ticket／ACTIVE，在韌體中補上 bind 流程；先離線確認 Host（probe）端是否也需要配合。同時處理 udp_dma 的 GIC 雙重初始化（A1 C3 的單一 owner 做法）。
- **(b) 二選一**：
  - **F1 正式化**：FSBL' 改用可重現的建置（SOURCE_DATE_EPOCH、diff、驗證流程）。會影響 PS_ONLY_RESET／JTAG 交棒路徑，也會推翻「FSBL 沿用舊二進位」的前提。
  - **改 HW 修 watchdog 的開機期**：例如 watchdog 未武裝前不讓 F_PS_RESET／F_MONITOR_RESET 進入 emergency，或延長開機期。
  - 決定前先解開第 3 節的機制。
- **(c) DAC owner gate 的正式方案**：在 ELF 調整 init 順序（GPIO→武裝→heartbeat 之後才 reset DAC），或讓 HW 的 RFDC `s0_axis_aresetn` 不經過 owner gate、只 gate producer。
- **(d) 上板前的 HW/SW 契約核對清單**：每次換 bitstream 時，逐項核對 reset 來源（hwh）、需要 SW 啟用的 gate（owner_permit、NET1、LWE、profile_ready）、FSBL 序列與各 qual 窗、BSP/XPAR 位址、kit probe 的暫存器白名單是否存在於該 bitstream（例：P3 沒有 0xB0030000）。
- **(e) 修正 kit**：kit B 段假設「舊 ELF＋B bitstream 會回覆 B3」，這個假設錯誤（缺口 1、2、3 都會擋住）。另外：
  - `uart_review.py` 遇到韌體輸出裡的 tab 和 Ctrl-C 截斷的最後一行會解析失敗。
  - `--image` 標籤不支援 B2/B2d/B3 這類映像。
  - kit 沒有可以在 P3 上安全使用的對照讀取。

## 5. 產物位置

- 現場根目錄：`results/nov30_physical_Jr85Dj2x/`（NOTES.txt、SUMMARY.md、各映像子目錄、B2/photos、SD_RESTORED.txt）
- BOOT 與 manifest：`results/lab_20261130_001/boot/BOOT_{B2,B2d,B2d2,B2d2_v2,B3}.bin`＋`*_MANIFEST.json`
- XSim：`results/pfs1_f2_board_signature_20261130_001/`
- repo 外的原始碼與建置：`/home/lab609/HELIX_fw/b2_ws/`（ELF：orig、b2、b2d、b2d2、b2d2v2 與 diff）、`/home/lab609/HELIX_fw/fsbl_ws/`（FSBL：base、f1 與 diff）、`/home/lab609/HELIX_fw/boot/{b2,b2d,b2d2,b2d2v2,b3}_001/`
