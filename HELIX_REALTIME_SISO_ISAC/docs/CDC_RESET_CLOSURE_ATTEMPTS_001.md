# CDC/reset 收斂 Vivado 執行紀錄 — 001（未完成）

日期：2026-11-24。依據授權執行 [VIVADO_NEXT_RUN_PLAN_001.md](VIVADO_NEXT_RUN_PLAN_001.md)。範圍只有 implementation 與報告：沒有產生 bitstream、沒有 BOOT、沒有碰板卡或 RF。

**結論：沒有產出可用的 routed DCP。** ECO 步驟連續失敗 8 次。第 8 次在 incremental `route_design` 中 Vivado segfault，依規則停止。這 8 次的收據全部保留，狀態都是 FAILED：`results/ps_board_113_integrated_cdc_reset_closure_00{1..8}/RECEIPT.json`。每一次執行後都核對過 20656f34 `qualified.dcp` 與 `three_first_stages_001/work/` 的 30 個檔案，SHA-256 全部不變。

## 重要聲明

這一系列嘗試都是在 20656f34 的拷貝上，於 HPM1 IP 邊界做網表修補，再拿來評估的版本，和 `src/` 的 RTL 並不完全對應。修補內容包括：在 IP 上補 3 個 BUFG feed-through 埠，以及把 15 個輸入腳接 GND。**以後即使這條路線跑完了，產出的 DCP 也不得作為新的參考版本，也不得用來產生 bitstream。** 正式版本必須從 RTL 完整重建，見最後一節。

> 註（2026-11-25）：「從 RTL 完整重建」實際上只重新綜合了 HPM1 子 DCP；其餘 116 個子 DCP 沿用 Codex 的既有產物（link／opt／BRAM match 照原流程重做），見 SUBDCP_PROVENANCE_001.md。

## 八次嘗試

| 次 | 停在哪一步 | 原因 |
|---|---|---|
| 001 | `read_checkpoint -cell` 只換 bridge | IP 綜合時做了跨邊界最佳化，bridge 的介面已被改寫，缺 302 個埠 |
| 002 | 替換整個 HPM1 IP | 20656f34 的 placer 在 IP 邊界多加了 3 個 `*_bufg_place*` 埠 |
| 003 | `read_checkpoint` 之後 | 腳本沿用已失效的 Tcl 物件，Vivado segfault |
| 004 | 改接 364 個負載 | 負載分散在多層子階層，`connect_net` 失敗 |
| 005 | 自設的保護檢查 | 有 15 個邊界輸入沒有連線 |
| 006 | 在已完成佈局的設計上做局部 `place_design` | 時脈放置器需要移動一個 LDPC 的 `syncstages_ff_reg[1]_bufg_place`，但該位置已被占用 |
| 007 | `read_checkpoint -incremental` | 參考版 WNS −2.966 ns 低於 −1.0 ns 門檻，Vivado 退回完整 place，所以手動停止 |
| 008 | incremental `route_design`（RuntimeOptimized） | 在 `HARTIncrLockMgr::setReuseCostOnHoldDetourNodes` 發生 segfault，見 `work/hs_err_pid3719346.log` |

## 邊界修補的逐腳證據

證據目錄：`results/ps_board_113_integrated_cdc_reset_closure_evidence_001/`。其中 PROBE／PROBE2 是唯讀開啟 20656f34 後執行 `probe*.tcl` 得到的輸出，SHA 列在 SHA256SUMS。

### 15 個輸入接 GND

BD 對應來自 `ps_generated_board_synth_026/.../synth/design_1.v` 的 `helix_hpm1_control_0` 實例。在參考 DCP 中，IP 邊界上這 15 腳都沒有 net（見 BRIDGE_PINS_BEFORE.tsv），而且 BD 側的 net 全部不存在（PROBE.tsv：`net_found=no`），代表來源邏輯也已被 opt 刪除。

| 腳 | BD net | 判斷 | 依據 |
|---|---|---|---|
| external_ps_causes[11] | pfs_attachment_ps_causes_1[11] | 原值 0 | 參考版的 `combined_ps_causes[11]` 是 LUT5（INIT FEFEFEEE），輸入只有 response_fault、timeout_fault、startup_armed、ctrl_reset_event、ps_reset_event，沒有外部位元（PROBE2）。RTL 為 `combined = external \| fault` |
| external_ps_causes[15] | pfs_attachment_ps_causes_1[15] | 死邏輯 | `combined_ps_causes[15]` 在 IP 外沒有 net（PROBE2：`no_net`） |
| event_irq_ctrl | helix_network_control_0_event_irq | 死邏輯 | 它只影響 `irq_ps`，而 `irq_ps` 在外部沒有 net（PROBE2） |
| ctrl_awprot[2:0]、ctrl_arprot[2:0] | axi_interconnect_7_M26_AXI_*PROT | 未使用 | mount RTL 註明「These internal CSRs do not consume AXI protection attributes」 |
| axm／hwe／lwe 的 bresp[0]、rresp[0]（6 腳） | helix_hpm1_control_0_*_AXI_*RESP[0] | 原值 0 | 下游 CSR（network_profile_csr.sv 第 74–108 行）只回 0（OKAY）或 2（SLVERR），第 0 位元恆為 0 |

008 的 `work/TIED_GND.tsv` 記錄了這 15 腳都接到 `design_1_i/<const0>`。

### 3 個 BUFG feed-through 埠（在新 IP 上補埠）

| 埠 | 方向 | 參考版的驅動 | 負載 |
|---|---|---|---|
| peripheral_aresetn[0]_bufg_place | IN | `reset_block/rst_ps8_0_96M/U0/ACTIVE_LOW_PR_OUT_DFF[0].FDRE_PER_N/Q`（FDRE） | 舊 IP 內部的 reset 負載。新 IP 中這個埠不接負載，改由原本的 `ps_axi_aresetn` 埠驅動 |
| peripheral_aresetn[0]_bufg_place_replica | IN | 同上的 `FDRE_PER_N_replica/Q` | 同上 |
| target_release[3]_bufg_place | OUT | 舊 IP 內部 | IP 外 364 個 leaf 負載（TARGET_RELEASE_BUFG_LOADS_FROM_004.tsv）。新 IP 中由 `target_resetn` 驅動，RTL 為 `assign target_resetn=target_release[3]` |

## −2.966 ns 的來源（不是約束草案的問題）

008 log 第 676 行記錄參考版的摘要為 `Summary | WNS = -2.966 | WHS = 0.000 | State = POST_ROUTE_PHYSOPT`。這是 DCP 裡儲存的 route 當時的資料，和 Codex `ps_board_113_control_integration_routed_001/route/stdout` 的 `Intermediate Timing Summary | WNS=-2.966 | TNS=-37.295` 一致。也就是說，它是當年繞線時、套用後續 qualified.xdc 之前的數值，並不是新約束重算出來的。20656f34 重開後的實際 WNS 是 −2.052 ns。

套用新約束之後，008 的估計值如下：
- post-place WNS −0.826 ns
- route 初期 WNS −0.822／TNS −5.262
- **WHS −1.738／THS −338.514**（崩潰前尚未修正 hold）

新約束沒有造成 setup 退步。大量的 hold 違例需要等 route 完成後才能判斷來源，可能和 incremental route 以及新 IP 的未繞線網有關。

## incremental reuse（008）

- `read_checkpoint -incremental -force_incr`：Cells、Nets matched／reuse 99.99%
- place 之後：Cells 99.99／99.99／99.98，Nets 99.99／99.98／99.97，Pins 99.99／99.91
- route 開始時：完整重用 280,084 條（99.98%），部分重用 31 條，未重用 26 條
- place_design 耗時 5m33s

## thread

Codex 的 `shared_scope.tcl` 第 1 行是 `set_param general.maxThreads 2`。eco.tcl 在設定 4 之後才 source 它，因此實際只用了 2 thread（log：「maximum of 2 CPUs」）。

## 清單第 8 項

整板的 `report_cdc` 還沒有產生。目前只有 OOC 證據：在新 IP 網表中，`inst/bridge/startup_armed_reg/D` 的起點是 ctrl_reset_event、`ctrl_startup_release/release_pipe_reg[1]`、ps_reset_event、ps_resetn、startup_armed，已經不含 `ctrl_resetn`（`closure_008/work/ARM_FANIN.tsv`）。

## 從 RTL 完整重建的計畫（待授權）

> 註（2026-11-25）：「從 RTL 完整重建」實際上只重新綜合了 HPM1 子 DCP；其餘 116 個子 DCP 沿用 Codex 的既有產物（link／opt／BRAM match 照原流程重做），見 SUBDCP_PROVENANCE_001.md。

1. **HPM1 IP**：在新目錄複製 Codex `ps_generated_board_synth_026` 的 HPM1 IP run，把 fabric 換成 src 版本，以相同的 OOC 設定重新產生子 DCP。其餘 116 個子 DCP 只讀沿用。
2. **link_design＋opt_design**：沿用 `ps_board_113_control_integration_board_opt_001/work/link.tcl` 的讀檔順序與 XDC，再加上 `qualified.xdc`、`closure.xdc`（A–E、E2）。XPM 範圍約束會在 link 時自動套用，不需要手動補。
   - 這樣可以避開這次的兩個問題：opt 會在新的 netlist 上自行處理跨邊界常數，所以不必接 GND；placer 會自行插入 BUFG，所以不必補埠。
3. **place_design**：比照 Codex placed_001，`read_checkpoint -incremental -force_incr -directive TimingClosure` 以 20656f34 為參考。
4. **route_design**：比照 Codex routed_001，用 incremental TimingClosure，不用這次崩潰的 RuntimeOptimized 路徑。
5. **重現 Codex 後續的局部步驟**：
   - ADC valid 固定繞線（`receipt_adc_route::preserve`）
   - BRAM 21 的局部重繞（adc_bram_branch 的 physical.tcl）
   - 8 條首級重繞
6. **清單第 3 項**：post-route phys_opt。之後做報告與 readback，對應清單第 4–8 項。
7. **thread**：在 source Codex 的 tcl 之後重新設定 `maxThreads`，place 用 6、其餘用 4。

預估時間：IP 綜合 2 分鐘；link＋opt 約 5 分鐘；incremental place 約 6–10 分鐘；incremental route（TimingClosure）約 35–50 分鐘；局部重繞約 5 分鐘；phys_opt 15–30 分鐘；報告與 readback 30–40 分鐘。合計約 **2–2.5 小時**，峰值約 10 GB。

## 後續：從 RTL 完整重建（2026-11-24）

> 註（2026-11-25）：「從 RTL 完整重建」實際上只重新綜合了 HPM1 子 DCP；其餘 116 個子 DCP 沿用 Codex 的既有產物（link／opt／BRAM match 照原流程重做），見 SUBDCP_PROVENANCE_001.md。

上面的重建計畫已獲授權並執行，腳本在 `tests/rtl/rtl_rebuild/`。ECO 的 8 份評估目錄仍保留為 FAILED，不作任何參考。

| 次 | 結果 | 原因 |
|---|---|---|
| rtl_rebuild_001 | FAILED | 等效檢查：non-project 綜合的原版 fabric 為 575 FF，Codex IP run 為 573 FF（Codex 用 in-memory project，綜合時套 9 個 XPM XDC）。改為相同的 project 屬性後一致 |
| rtl_rebuild_002 | FAILED | 我的腳本：place 前的失敗路徑統計超過 1,000 條上限而報錯；改成只輸出 summary |
| rtl_rebuild_003 | FAILED | Codex 的 ADC valid `preserve` 要求 net 尚未固定，但 20656f34 參考已帶入相同的固定繞線；改成比對 FIXED_ROUTE 逐字相同（399 字元）後沿用 |
| rtl_rebuild_004 | implementation 完成；impl 步驟最後在 veto.tcl 失敗（第 3 次），依規則停止 | final.dcp：WNS +0.001 ns，setup／hold／recovery 違例 0；veto.tcl 用了 2022.2 不支援的 `get_timing_paths -unconstrained` |

- 這次沒有任何計畫外的網表修改：沒有補埠、沒有接 GND。唯一的網表 ECO 是 Codex 建置鏈原有的 `helix_we_memory_copy` LUT 複製（match_read.tcl），原樣重做。
- incremental reuse（參考 20656f34，`-force_incr -directive TimingClosure`）：place 後 Cells 99.99％、Nets 99.99／99.97％；route 開始時完整重用 99.98％，最終 Nets 99.40％、Pins 95.78％。
- 補做（rtl_rebuild_004_review_002，final.dcp 只讀）：probe 27／27 條指令 OK、veto／核對、guards readback 都完成；結果見 [RX_BOARD_TIMING_REVIEW.md](RX_BOARD_TIMING_REVIEW.md)。
- final.dcp 目前是**候選、尚未升格**；它與 src/ RTL 對應（只換 HPM1 子 DCP），不同於本文前面的評估版本。
