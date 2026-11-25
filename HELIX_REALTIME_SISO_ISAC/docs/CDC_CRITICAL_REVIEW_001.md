# 現行參考版本 19 筆既有 CDC Critical 逐筆審查 — 001

日期：2026-11-24。對象：現行參考 rtl_rebuild_004 `final.dcp`（`5f290515…`）。資料只取已存的 `results/ps_board_113_integrated_rtl_rebuild_004/impl/work/CDC.rpt`、`EFFECTIVE.xdc` 與 RTL 原始碼；**沒有開 DCP，也沒有套用任何 waiver 或修改 RTL**。本文件只提方案，等待使用者確認。

## 結論

- 19 筆的端點與 20656f34 相同，都不是這次重建新產生的。
- **18 筆建議 waiver**。它們都屬於下列已知安全樣式之一：非同步拉起、同步釋放的 reset 鏈前面有組合邏輯；多個時脈的停止條件匯入同一個 async reset 同步器；sticky 故障旗標經 OR 進 XPM 同步器；Xilinx／第三方 IP 內部結構；或只供讀取的診斷狀態。這些路徑的最壞結果都是「多停一次、多報一次故障、或晚一拍釋放」，屬於安全方向，不會造成錯誤資料被當成有效、錯誤授權或錯誤 RF 發布。
- **1 筆（第 7 列，SID1 packetizer 觸發）需要先查證**。觸發經組合邏輯後才做 2 級同步並取上升緣，若觸發錐內出現毛刺，可能多產生一次 side-info 封包的 start。這屬於資料面的風險，與既有 unresolved「Packetizer 一個觸發可產生多個診斷封包」相關，建議先補查網表，必要時改 RTL（在來源時脈域先暫存觸發）。
- 除第 15 列（exception 為 None，recovery 仍計時且為正）以外，其餘 18 列都已有 False Path 例外，timing 不受影響；waiver 只處理 report_cdc 的分類。

## 時脈對照

| 名稱 | 用途 |
| --- | --- |
| `txoutclk_out[0]`（6.4 ns） | CTRL／UDP 域（MAC TX） |
| `rxoutclk_out[0]` | MAC RX（GT 回復時脈） |
| `clk_out1`／`clk_out2`（4.069 ns，同一 MMCM） | DAC／ADC（RF）域 |
| `clk_out3` | LDPC 核心時脈 |
| `clk_pl_0`（10 ns）／`clk_pl_1`（8 ns） | PS 側 fabric 時脈 |

## 逐筆審查

列號沿用 CDC.rpt 中 Critical 的出現順序（第 12 列是已 waiver 的 CDC-7，不在本審查內）。

### A. reset 釋放鏈前有組合邏輯（CDC-10，6 筆）

規則說明：CDC-10「Combinational logic detected before a synchronizer」。這 6 筆的目的都是非同步拉起、目的時脈同步釋放的 reset 鏈（`xpm_cdc_async_rst` 或 ASYNC_REG 兩至四級的 `release_pipe`），來源是 reset 或 permit 的 AND／OR。組合邏輯的毛刺只可能讓 reset 多拉起一次（停止方向）；釋放一律經同步器，不會提早釋放。

| 列 | 來源 → 目的（時脈） | 模組 | 風險 | 建議 |
| --- | --- | --- | --- | --- |
| 1 | TX `native_epoch/udp_event_reg` → `ps_release_to_rf` arststages CLR（clk_pl_0 → clk_out1） | 自家 `helix_tx_native_lifetime` | `src_arst = valid = armed && !fatal && resets`，毛刺只會使 RF 側 guard 多關一次，guard 重新開啟仍需兩個 RF 緣。設計刻意不在 PS 域暫存，因為 PS 時脈停止時也必須能失效 | waiver |
| 6 | FFT `native_epoch/udp_event_reg` → `ps_release_to_rf` CLR（clk_pl_0 → clk_out2） | 自家 `helix_fft_native_lifetime` | 同第 1 列；RTL 註解明載「PS 時脈停止時也要失效所有讀取」 | waiver |
| 8 | `rst_ps8_0_96M1` → SID1 `adc_raw_release[0]` CLR（txoutclk → clk_out2） | 自家 `side_info_session_reset` | 兩級 ASYNC_REG 釋放鏈；組合邏輯為 reset 的 AND。已有約束 B 段 false_path | waiver |
| 15 | PFS `udp_release/release_pipe[1]` → udp_stack `isac_rx_mac_reset.release_pipe[0]` CLR（txoutclk → rxoutclk） | 自家修改的 `udp_stack_64b_top`（ISAC 模式） | `hold_reset = phy_rx_rst \|\| !isac_mac_resetn`，四級 ASYNC_REG 釋放。毛刺只會多重置 MAC RX 一次（丟封包，由 Host CRC／序號偵測）。**本列 exception 為 None**，recovery 仍計時，final.dcp 為正 | waiver；不必加 false_path（目前通過），若將來 recovery 轉負再比照 B 段 |
| 17 | `rx_blocks/soft_reset/sync_0` → SID1 `udp_lifetime/remote_release` arststages CLR（clk_out2 → txoutclk） | 自家 `side_info_source_lifetime` | `xpm_cdc_async_rst` 只接遠端來源；本地 session release 另有自己的計時路徑 | waiver |
| 18 | `rst_ps8_0_96M` replica → HPM1 `target_release[0]` CLR（clk_pl_0 → txoutclk） | 自家 HPM1 bridge | `pair_resetn = ps_resetn && ctrl_resetn` 的 1-LUT AND，四級 ASYNC_REG 釋放。已有約束 B 段 false_path；`target_resetn` 閘控所有 AXI valid | waiver |

### B. 多時脈輸入同一個 async reset 同步器（CDC-12，2 筆）

| 列 | 來源 → 目的（時脈） | 模組 | 風險 | 建議 |
| --- | --- | --- | --- | --- |
| 2 | PFS `watchdog/armed_reg` → TX `pfs_release_to_dac` arststages CLR（clk_pl_1 → clk_out1） | 自家 `tx_dac_emergency_boundary` | `src_arst = owner_permit && !emergency`，permit 與 emergency 來自 PFS（clk_pl_1）與 CTRL owner fault（txoutclk）。任一方拉低即非同步封鎖 DAC；只有兩者都允許時才經兩級同步釋放，之後還要通過原本的兩緣本地 guard。Codex 已在 107／113 routed 逐腳回讀這三個 CDC-12 CLR 的完整扇入、真值與代表來源（見 RX_SID1_SSB_BOARD_TIMING.md） | waiver |
| 3 | TX `ctrl_owner_fault_reg` → 同上 CLR（txoutclk → clk_out1） | 同上 | 同第 2 列；`ctrl_owner_fault` 只會被設為 1 | waiver |

### C. 故障旗標經組合邏輯進 XPM 同步器（CDC-10，3 筆）

PFS `platform_fault_fence` 以 `xpm_cdc_array_single` 逐位元同步各來源的故障旗標。多位元之間本來就不要求同拍一致，每一位元各自是 sticky 或位準訊號。組合邏輯（OR 多個故障）的毛刺只可能多報一次故障，屬於停止方向；真正的故障是持續的位準，不會漏報。

| 列 | 來源 → 目的（時脈） | 模組 | 風險 | 建議 |
| --- | --- | --- | --- | --- |
| 16 | FCG1 `guard/faults_reg[0]` → PFS `rf_faults_cdc` [0][8]（clk_out2 → txoutclk） | 自家 FCG1 → PFS | 多報故障（RF 停止）；不會漏報 | waiver |
| 19 | HPM1 `ps_reset_event_reg` → PFS `ps_faults_cdc` [0][11]（clk_pl_0 → txoutclk） | 自家 HPM1 → PFS | 經 `combined_ps_causes[11]` 的 LUT5（輸入為 response／timeout fault、startup_armed、兩個 reset event）。未 armed 時被遮蔽，armed 後事件 sticky | waiver |
| 20 | PFS `csr/faults_reg[3]` → PFS `ps_faults_cdc` [0][15]（clk_pl_0 → txoutclk） | 自家 PFS | 同上，多報故障方向 | waiver |

### D. Xilinx／第三方 IP 內部（5 筆）

| 列 | 規則 | 來源 → 目的（時脈） | 模組 | 風險 | 建議 |
| --- | --- | --- | --- | --- | --- |
| 11 | CDC-1 | axi_smc FIFO LUTRAM `RAMA/CLK` → `doutb_reg[0]`（txoutclk → clk_pl_0） | Xilinx SmartConnect（`eth_dma_internal`） | XPM memory 型非同步 FIFO 的資料讀出；資料在指標經格雷碼同步、確認有效後才被讀取，report_cdc 只看結構所以判為未知電路。已是 False Path | waiver（IP 內部標準樣式） |
| 13 | CDC-10 | eth_phy_10g `rx_watchdog/serdes_rx_reset_req` → gtwiz `reset_synchronizer_gtwiz_reset_rx_any` `rst_in_meta` PRE（rxoutclk → clk_pl_1） | verilog-ethernet PHY → Xilinx GT Wizard | GT Wizard 的 reset synchronizer 本來就設計給非同步輸入；毛刺只會多觸發一次 RX reset，造成鏈路重新初始化與丟包，由 Host 偵測 | waiver |
| 14 | CDC-10 | 同上 → `reset_synchronizer_gtwiz_reset_rx_datapath` PRE（rxoutclk → clk_pl_1） | 同上 | 同上 | waiver |
| 4 | CDC-11 | LDPC `vt_single_sync_rst/dff_reg[1]` → SD-FEC `CDC_SYNC_RST_I0` syncstages[0]（clk_out3 → clk_out2） | 自家 LDPC 包裝層 → Xilinx SD-FEC IP | 同一個已同步的 `reset_n` 送進 SD-FEC 內部兩個 reset 同步器，兩者釋放可能差一拍；這是 IP 內部結構，`reset_n` 依 IP 介面由核心時脈驅動。影響僅限 reset 釋放瞬間，解碼結果另有 CRC 檢查 | waiver |
| 5 | CDC-11 | 同上 → `CDC_SYNC_RST_I1`（clk_out3 → clk_out2） | 同上 | 同上 | waiver |

### E. 診斷用狀態（CDC-11，2 筆）

| 列 | 來源 → 目的（時脈） | 模組 | 風險 | 建議 |
| --- | --- | --- | --- | --- |
| 9 | LDPC `observability_lastin_seen_reg` → `observability_status_meta[0][3]`（clk_out2 → clk_pl_0） | 自家 LDPC 包裝層 | 同一個旗標同時進觀察陣列的多個位元，逐位元兩級同步，PS 讀到的快照可能有一拍不一致。只供 PS 讀取的除錯狀態，不參與資料、授權或 RF 控制 | waiver |
| 10 | 同上 → `observability_status_meta[3][0]` | 同上 | 同上 | waiver |

### F. 需要先查證（CDC-10，1 筆）

| 列 | 來源 → 目的（時脈） | 模組 | 風險 | 建議 |
| --- | --- | --- | --- | --- |
| 7 | stream manager `rx_owner/descriptor_owned_reg_rep` → packetizer `vt_single_sync_inst_3` dff[0]（txoutclk → clk_out2） | 自家 stream manager → `sid1_packetizer_swap` → packetizer_RT | packetizer 的 `triggerIN` 經組合邏輯（含 `descriptor_owned` 與 SID1 request）後才進 2 級同步，再以 `triggerIN_s` 上升緣產生 `start`。若觸發錐在 txoutclk 域出現毛刺，可能多產生一次 start，即多一個 side-info 封包或錯配的描述子。不影響 TX 授權或 RF 發布，但屬資料面 | 先查證；若觸發錐不是單一暫存器輸出，建議改 RTL：在 txoutclk 域把觸發先暫存一拍再送出 |

第 7 列需要補查的資料（需唯讀開 final.dcp 或查原始碼）：

1. `sid1_packetizer_swap` 的原始碼位置（repo 的 IP_REPO 副本中找不到），以及 `triggerIN` 的實際驅動式。
2. 網表中 `vt_single_sync_inst_3/dff_reg[0]/D` 的完整輸入錐：LUT INIT 與所有起點，確認是否只有一個暫存器、或是否存在多輸入同時變化。
3. SID1 request 的握手協定：`request_valid` 是否保持到 `request_ready` 才放下；若是，單一位準加上 edge detect 可以證明每次 request 只產生一次 start。

## 其他需要補查的項目（不影響 waiver 建議，但可以把理由寫得更完整）

- 第 16、19、20 列：各同步器前 LUT 的 INIT，確認是單純 OR（單調），以及 FCG1 `faults_reg`、PFS `csr/faults_reg` 是否 sticky。
- 第 15 列：final.dcp 中 `isac_rx_mac_reset.release_pipe` 四級的 recovery／removal 實際裕量（final 全板 recovery 違例為 0，所以目前為正）。
- 第 4、5 列：SD-FEC（PG256）對 `reset_n` 最短保持時間的要求，以及包裝層的 reset 保持週期數。

## waiver 草案（未套用）

確認後可寫成 `tests/rtl/cdc_reset_closure/cdc_critical_waivers.xdc`，由 closure.xdc 產生器附加，形式與 `cdc7_waiver.xdc` 相同：每筆一個 `create_waiver -type CDC -id {CDC-10|CDC-11|CDC-12|CDC-1} -from <來源 C 腳> -to <目的腳>`，`-description` 寫上表中對應的理由。第 7 列不列入，等查證結果再決定。

## 下一步

1. 使用者確認 18 筆 waiver 與第 7 列的處理方式。
2. 第 7 列：授權唯讀開 final.dcp 補查觸發錐，或先找出 `sid1_packetizer_swap` 原始碼。
3. waiver 套用後，在唯讀開啟的 final.dcp 上重跑 report_cdc，確認 Critical 歸零（或只剩第 7 列）。

## 後續：waiver 驗證與補查（2026-11-24，唯讀開一次 final.dcp）

使用者同意 18 筆 waiver，寫在 `tests/rtl/cdc_reset_closure/cdc_critical_waivers.xdc`，每筆限定在 report_cdc 回報的來源 C 腳與目的腳，`-description` 寫明最壞後果與方向；closure.xdc 產生器會在 `cdc7_waiver.xdc` 之後自動附加。唯讀開一次 final.dcp：先逐條試跑 10 種指令形式，全部 OK 後才整批執行 8 個步驟，共 18 步全部 OK，約 3 分鐘。final.dcp、`impl/work` 55 個檔、20656f34 30 個檔的 SHA 前後不變，沒有寫回 DCP。[收據](../results/ps_board_113_integrated_rtl_rebuild_004_cdc_review_001/RECEIPT.json)

### a. 套用 19 筆 waiver 後的 report_cdc

- 套用前，本次產生的 CDC 報告與 impl 存檔逐列相同（2,324 列、20 筆 Critical）。
- 套用後，Waived **恰好 19 筆**：CDC-1 1、CDC-7 1、CDC-10 11、CDC-11 4、CDC-12 2；`get_waivers` 也是 19 筆。
- **Critical 剩 3 筆 CDC-10，不是只剩第 7 列**：
  - 第 7 列（預期中）。
  - 第 2、3 列的同一組端點（`pfs_release_to_dac/arststages_ff_reg[0]/CLR`，來源 PFS `watchdog/armed_reg` 與 TX `ctrl_owner_fault_reg`）。CDC-12 被 waive 後，report_cdc 對同一端點改報下一個成立的規則 CDC-10，因為 `src_arst = owner_permit && !emergency` 也是同步器前的組合邏輯。理由與第 2、3 列相同，但這兩筆 CDC-10 不在已核准的 18 筆內，**尚未加 waiver，等使用者決定**。

### b. 第 7 列（packetizer legacy 觸發）

- **原始碼可以追溯，但沒有進 git**：BD instance `sid1_packetizer_swap` 的 IP 是 `user.org:user:packetizer_sid1:1.0`，由 `results/rx_time_tx_bram_preparation_001/BOARD_022_SID1_FULL_BD_003/stage.py` 的 `package_packetizer()` 打包：複製原 `packetizer_RT`，加入 Codex 手寫的 `packetizer_top_sid1.vhd`（`results/rx_time_tx_bram_preparation_001/BOARD_022_SHARED_PACKETIZER_001/`，sha256 `306f2ea0…`，與目前建置 IP_REPO 內的檔案相同），再改寫 component.xml。`git log --all -S sid1_packetizer_swap` 與 Codex memory 都沒有紀錄。驅動端 `stream_manager_rx_owner.sv` 同樣只存在 results 的 CANDIDATE_REPO。
- **觸發錐有 2 個暫存器起點**：`stream_manager_0/inst/packet_fragmentation_RX/slot_processed_reg` 與 `rx_owner/descriptor_owned_reg_rep`，經 `LUT2 INIT=4'h2`（`slot_processed && !descriptor_owned`，即 RTL 的 `legacy_slot_recv = fragmenter_done && !descriptor_owned`）後進 packetizer 的 2 級同步器，再取上升緣產生 `start`。兩個起點同時脈，但若同一拍兩者同時由 1 變 0，LUT 輸出可能出現短暫的 1，被 packetizer 側當成上升緣。`slot_recv` 只有這一個負載。
- **SID1 request 握手**：`request_valid` 來自 `sid1_udp_board_aggregate` 的 `adc_issue_valid = fifo_issue_valid && adc_issue_open`，是非同步 FIFO 的 `dest_valid`，保持到 `dest_ready` 才放下；只有 session 關閉（`adc_issue_open` 拉低）時會撤回。這條與第 7 列是不同的路徑。
- **結論：不改為 waiver，提出 RTL 方案（未套用）**：

```diff
--- stream_manager_rx_owner.sv（results/ps_board_113_integrated_rtl_rebuild_004/opt/work/board/CANDIDATE_REPO/stream_manager_sid1_1_1/hdl/，sha256 0b49d372…）
@@ module stream_manager_rx_owner (
-    output wire legacy_slot_recv,
+    output reg legacy_slot_recv = 1'b0,
@@
-    assign legacy_slot_recv = fragmenter_done && !descriptor_owned;
+    // Register the slot-received level in the UDP clock domain so the packetizer's
+    // 2-stage synchronizer samples a single flop (CDC_CRITICAL_REVIEW_001 row 7).
+    always @(posedge clk)
+        if (!udp_resetn) legacy_slot_recv <= 1'b0;
+        else legacy_slot_recv <= fragmenter_done && !descriptor_owned;
```

  影響：packetizer 看到 legacy 觸發晚一個 txoutclk 週期（6.4 ns）；`slot_recv` 沒有其他負載。

  改了之後需要重跑的驗證：
  1. 先把 stream manager 與 packetizer_sid1 的原始碼納入 git（目前不可由 repo 重現）。
  2. stream manager IP（BD 的 `design_1_sid1_replacement_0`）以相同的 project 模式重新 OOC 綜合，並用原版做等效對照，比照 HPM1。
  3. XSim：stream manager 的 legacy／descriptor 回歸，以及同源 027 兩格 SID1 聯測；涉及 `slot_recv` 時序的既有測台都要重跑。
  4. 完整重建（只換 stream manager 子 DCP，incremental 參考現行 final.dcp），之後重跑報告、readback、mailbox_pfs_hold XSim 與 report_cdc。只做 OOC 不夠，因為 stream manager 是整板子件，跨時脈結構要在整板 report_cdc 裡確認消失。

### c. 第 16、19、20 列

| 列 | 同步器前 LUT | 來源 FF | 判讀 |
| --- | --- | --- | --- |
| 16 | `rf_causes[8]` LUT4 `FFFE`、LUT5 `FFFFFFFE` | FCG1 `guard/faults_reg[0..7]`（FDRE，D 錐含自身 Q） | 純 OR；來源自我保持 |
| 19 | `combined_ps_causes[11]` LUT5 `FEFEFEEE` | HPM1 `ctrl_reset_event`／`ps_reset_event`（FDPE）、`response_fault`、`timeout_fault`、`startup_armed`（FDRE），全部自我保持 | 零點集合向下封閉，是正單調函數 |
| 20 | `ps_faults_cdc_i_1` LUT5 `FFFFFFFE` | PFS `csr/faults_reg[0..3]`（FDRE）、`warm_reset_reg`（FDPE），全部自我保持 | 純 OR |

輸入只會上升（sticky），函數又是單調遞增，所以輸出只會乾淨地由 0 變 1，不會產生毛刺；waiver 的理由成立。

### d. 第 15 列

`isac_rx_mac_reset.release_pipe_reg[0..3]/CLR`：recovery +2.467 ns（requirement 6.400 ns）、removal +0.424 ns，四級相同，沒有例外。維持「不加 false_path」的建議。

### e. 第 4、5 列（SD-FEC reset 保持時間）

PG256（Soft-Decision FEC Integrated Block v1.1，2022-10-19）「Resets」一節：`reset_n` 以非同步方式拉起，由 IP 內部同步器在各時脈域同步釋放；5G NR 模式建議至少保持 3×T`s_axi_aclk` ＋ 3×max(T`s_axis_status`, T`s_axis_ctrl`)，並註明因跨時脈不確定性可能需要更長。手冊沒有要求 `reset_n` 與 core_clk 同步。本設計的 SD-FEC 各介面時脈都接 `clk`（clk_out2，4.069 ns），所以要求是 6 個週期（約 24.4 ns）；LDPC 包裝層的 FSM 每次把 `b3_rstn_LDPC` 拉低 **32 個 `clk` 週期**（約 130 ns，5.3 倍），再經 2 級同步器送入。本機的 Vivado IP 目錄沒有 PG256，此處引用 docs.amd.com 公開頁面。waiver 的理由成立。

### 待決

1. 第 2、3 列同一端點的 CDC-10：是否比照第 2、3 列的理由再加 2 筆 waiver（加上後 Critical 只剩第 7 列）。
2. 第 7 列的 RTL 方案，以及先把 stream manager／packetizer_sid1 原始碼納入 git。

## 後續二：外部審查收尾（2026-11-25，唯讀開一次 final.dcp）

[收據](../results/ps_board_113_integrated_rtl_rebuild_004_freeze_check_001/RECEIPT.json)：先逐條試跑 9 種指令形式，全部 OK 後才整批執行 9 步，共 18 步全部 OK，約 4.7 分鐘；final.dcp 與參考目錄的 SHA 前後不變，沒有寫回 DCP。凍結清單見 [REFERENCE_FREEZE_5f290515.md](REFERENCE_FREEZE_5f290515.md)。

### a. 21 筆 waiver

使用者同意第 2、3 列改報的 2 筆 CDC-10 也加 waiver（`cdc_critical_waivers.xdc` 共 20 筆）。套用 CDC-7 與這 20 筆後：Waived **恰好 21 筆**（CDC-1 1、CDC-7 1、CDC-10 13、CDC-11 4、CDC-12 2），`get_waivers` 為 21；**Critical 只剩第 7 列**。

### b. 第 2、3 列推理的核對：成立，waiver 保留

使用者要求多寫一層理由：`owner_permit && !emergency` 的 LUT 理論上可能出現短暫的 1，也就是短暫解除封鎖，方向是錯的。在網表上核對如下：

- **同步鏈**：`pfs_release_to_dac/arststages_ff_reg[0..1]`，2 級 FDCE，ASYNC_REG=1、INIT=1、時脈 clk_out1；**兩級的 CLR 都由同一顆 `pfs_release_to_dac_i_1`（LUT2 `4'h2`）驅動**。短於一拍的解除，最多讓第 0 級在某一緣抓到 1，但 CLR 重新拉起時會非同步清除兩級，這個 1 無法在下一緣到達第 1 級的輸出。
- **guard 位置**：第 1 級的 Q 只接 `interface_reset/release_pipe[1]_i_1`（LUT6），這顆 LUT 驅動本地 guard `interface_reset/release_pipe_reg[0..1]`（2 級 ASYNC_REG）的 CLR，所以釋放之後還要再兩個 DAC 時脈緣。
- **補充**：CLR 的輸入錐有 15 顆 LUT。起點除了 PFS watchdog（clk_pl_1）、`ctrl_owner_fault`、`rf_owner_fault`，還包括 PS8 的 EMIO GPIO 與 PSPLIRQ。上面的推理只依賴「CLR 共用、兩級、下游還有 guard」，不受輸入錐大小影響。
- waiver 理由中的「待核對」已改為「已在 final.dcp 核對（freeze_check_001）」。

### c. report_synchronizer_mtbf

- 全設計 1,676 個同步器，Overall MTBF 2.27e+55 年；最低值 2.27e+55 年（一個 XPM FIFO reset 同步器，clk_pl_0→clk_out1）。
- **1,177 個標為 UNDEFINED**，其中 832 個是因為資料切換率為 0（ZERO*）。沒有提供 switching activity 時，工具無法計算。
- 8 條首級：manager `request_sync` 2.69e+60 年、FCG1 `ctrl_reset_sync` 9.73e+67 年；profile `ctrl_sync`、mailbox `peer_sync`、manager `vt_single_sync_rx_init`、RXR `ctrl_fault_sync` 與兩條 `udp_fault_sync` 皆為 UNDEFINED。
- HPM1 新同步器 `ctrl_startup_release`、CDC-7 的 `ctrl_reset_event`：**不在報告中**。`report_synchronizer_mtbf` 只涵蓋 ASYNC_REG 資料同步鏈，所有 reset 型釋放鏈（`release_pipe`、`arststages`、`target_release`、`adc_raw_release`）都沒有列入。所以 CDC-7 寫為「未量化」。
- 方案（未執行）：以 `set_switching_activity` 依實際切換率（例如控制訊號以每秒數次估計）提供 toggle rate 後重跑，才能得到 UNDEFINED 那幾條的數量級；reset 型釋放鏈需要另行手算。

### d. report_methodology（只提方案）

| 規則 | 數量 | 內容 | 分類與方案 |
| --- | ---: | --- | --- |
| TIMING-2、TIMING-4 | 1＋1 | MTS `clk_wiz_0/inst/clk_in1` 在內部腳上建立主時脈，並覆蓋上游 `pl_clk_122m88` | 既有（mts.xdc）。建議檢查 MTS 時脈約束，改為由上游時脈產生或刪除重複定義 |
| **TIMING-7** | 2 | `rxoutclk_out[0]` 與 `txoutclk_out[0]` 被當成相關時脈計時，但沒有共同節點 | **需處理**。兩者實際是非同步（GT 回復時脈對 TX 時脈），跨越路徑的計時結果沒有物理意義，包括第 15 列的 recovery +2.467 ns。方案：確認所有 rx／tx 跨越都經過同步器後，以 `set_clock_groups -asynchronous` 宣告，並比照 B 段對第 15 列的 CLR 加 false_path |
| TIMING-9 | 1 | 未知 CDC 邏輯 | 對應第 7 列，隨 RTL 方案處理 |
| TIMING-18、check_timing no_output_delay | 2 | `GPIO_0_tri_o[0..1]` 沒有 output delay | 低風險的板級 GPIO。方案：加 `set_false_path -to` 這兩個埠，或補 output delay |
| NTCN-11 | 1 | MTS `util_ds_buf` 的 `CLOCK_DEDICATED_ROUTE` 網路不是由全域時脈緩衝驅動 | 既有。確認 MTS sysref 的接法，或把該約束改為 `BACKBONE`／移除 |
| XDCC-4、XDCC-8 | 2＋2 | `nominal_reference_clocks.xdc` 以相同名稱重新定義 `user_mgt_si570_sysclk` 等時脈 | Codex 的 overlay 刻意覆寫。方案：在 overlay 中改用 `-add` 或刪除原定義，避免重複 |
| LUTAR-1 | 54 | LUT 驅動非同步 reset | 設計風格（多個 reset AND／OR），與已審查的 CDC-10 類別相同；資訊性 |
| DPIR-2 | 1,920 | 非同步驅動檢查 | 資訊性，數量大，主要來自 IP 內部 |

### e. check_timing（只提方案）

- no_clock、constant_clock、pulse_width、no_input_delay、multiple_clock、generated_clocks、loops、latch_loops：全部 0。
- **unconstrained_internal_endpoints 8 個**：都是「constant clock」的 PRE 腳——PFS `raw_lifetime` 的 `rf_event`／`rx_event`／`udp_event`、`rf_terminal_event`、`udp_terminal_event`、watchdog `monitor_reset_event`／`ps_reset_event`，以及 TX `ctrl_write_veto_latch`。這些是刻意的 C 接常數、只靠 PRE 捕捉的設計，PRE 釋放沒有 recovery 檢查是預期行為。其中 `ctrl_write_veto_latch` 與 VIVADO_NEXT_RUN_PLAN 的 veto 上界提案相關（PRE→Q 預設不計時）。
- no_output_delay 2 個：同上 TIMING-18。

### f. 例外約束覆蓋（只提方案）

- 共 658 條例外：510 條 false path、148 條 datapath-only max delay。
- **自家約束全部有命中**：qualified.xdc 與 closure 的 A–E、E2 都不在 ignored 清單中。
- **沒有命中任何路徑的 158 條**：146 條是 XPM 自帶的 `set_false_path -to syncstages_ff_reg[0]`（對應的同步器輸入為常數或未使用）；其餘是 RFDC 的 scoped 約束（未使用的 ADC／DAC tile）、GT Wizard 的 `reset_synchronizer`、`cdc_to`，以及 RFDC 的 `s_axi_aclk` 對 DATA 腳。全部屬於 IP 自帶約束，不需處理。
- **範圍大的例外**（需追查來源與設計意圖，非本輪新增）：Position 43 false path 1,381 個端點、359 datapath-only 6.4 ns 1,024 個、360／366／367 datapath-only 4.069 ns 各約 600 個、50 false path 858 個、67／68 各約 600–700 個。方案：唯讀對照 EFFECTIVE.xdc 找出原文，確認是否為 Codex 刻意的 bus／FIFO 整組約束。

### 其他更正

- **第 15 列**：先前寫「recovery +2.467 ns，維持不加 false_path」。這個結論被 TIMING-7 推翻：該路徑是 txoutclk→rxoutclk，兩個時脈沒有共同節點，裕量沒有物理意義。waiver 理由（四級 ASYNC_REG 非同步拉起、同步釋放）仍然成立，但建議改為比照 B 段加 false_path，並與上面的 `set_clock_groups` 一起處理。
- **CDC-7**：「下一拍一定清除」已在 RX_BOARD_TIMING_REVIEW 與 DECISIONS 加註更正為機率性說法，數量級未量化（見 c）。

## 補充：重建 A 的第 2 列重新報告（2026-11-25）

rtl_rebuild_a_003 套用 21 筆 waiver 後，report_cdc 多出一筆 CDC-12 Critical：`watchdog/sticky_faults_reg[4]/C` → `pfs_release_to_dac/arststages_ff_reg[0]/CLR`（clk_pl_1 → clk_out1，Exception＝False Path）。依使用者指示只讀 RTL 確認兩點，不開 DCP：

- **a. 單調性成立**：`sticky_faults<=sticky_faults|errors`，初值 0，沒有任何清除或 reset 項；bit 4 是 F_ARM_DROP，只會 0→1，只有 GSR 能清除。F2 的修改（`ps_sideband_watchdog_emio_candidate_002.sv.F2.diff` 只有兩段）只加了穩定期計數，以及 `monitor_ever_up`／`ps_ever_up` 的 CE 條件，沒有碰到 sticky 的更新。
- **b. 5f290515 沒有這一筆的原因**：不是新結構。`sticky_faults_reg[4]` 在 5f290515 已經在同一個 CLR 的 fan-in 錐裡（freeze_check_001 `ROW23_CHECK.tsv` 列為起點）。report_cdc 對同一組時脈只列一個代表來源：5f290515 選的是 `watchdog/armed_reg`（第 2 列兩筆 waiver 就釘在這個來源），F2 改動 watchdog 的邏輯錐之後，改選了 `sticky_faults_reg[4]`。waived 數量也對得上：CDC-12 從 2 變 1、CDC-10 從 13 變 12，正好是第 2 列的兩筆不再匹配。
- 兩點都成立，依使用者決定比照第 2、3 列加上 waiver（CDC-12 與後續會改報的 CDC-10 各一筆），寫在 `tests/rtl/rtl_rebuild/rebuild_a_cdc_waivers.xdc`，只用於重建 A 的關卡。
