# 20656f34 剩餘違例的約束離線審查 — 001

日期：2026-11-24。範圍：只讀已存的 Vivado 文字輸出，不開 DCP，也不跑 Vivado。
- 結果：`results/ps_board_113_integrated_constraint_offline_review_001/`，包含 `REVIEW.json`、`CDC_RESET_CONSTRAINTS_DRAFT.xdc` 與 `RECEIPT.json`。
- 腳本：`tests/rtl/constraint_review/`。

## 1. tx_pair_readback_001 重審

原 FAILED 的原因是 `reopen.py` 取錯 parser 命名空間（`KeyError: 'parse_cdc'`）。正確位置是 `c['manager']['prior']['single']['parser']`。Vivado 量測本身已完成。

重審沿用 Codex 原本的 review 邏輯，輸出另存到 `results/ps_board_113_integrated_tx_pair_readback_review_001/`，狀態為 `MEASURED_REOPENED_TX_FIRST_HOP_FIXED_COHORTS`。比較對象是 bounded 副本（f4ac6b72…）與 20656f34…：

- 10 張固定端點表、ADC→DAC、BRAM66、44 RAM 的 692 列、首級映射與 UDP skew：完全沒有增減。
- XDC：恰好多出那兩行 `set_max_delay -datapath_only 4.069`。
- 時序弧：ctrl_sync max −2.052→+3.816 ns，peer_sync max −2.029→+3.053 ns；兩條的 min 轉為 ignored。
- CDC：156 條的端點、規則、嚴重度都相同。
  - 2 條的例外欄由 None 改為 Max Delay Datapath Only，符合預期。
  - 154 條只差在目的時脈標籤。舊報告把 clk_pl_0 到 DAC 端點的那一段標成 clk_out2，而且同一份報告裡有兩段 `clk_pl_0 → clk_out2`。判斷是舊報告的段落標籤不一致；下次 Vivado 執行時要抽樣核對。
  - Critical 數量維持 1。

## 2. 26 筆違例的處理分類

時脈週期：txoutclk_out[0] 6.400 ns，clk_out1／clk_out2 4.069 ns（同一個 MMCM），clk_pl_0 10.000 ns，clk_pl_1 8.000 ns。

### 九條跨時脈控制首級（setup，需求 0.013／0.400 ns）

| 端點 | 時脈 | CDC | 處理 |
|---|---|---|---|
| TX profile ctrl_sync[0] −2.052 | txoutclk→clk_out1 | CDC-3 ASYNC_REG，3 級 | max_delay -datapath_only 4.069 |
| manager rx_fifo_restart request_sync[0] −2.035 | txoutclk→clk_out1 | CDC-3，2 級 | 同上 |
| TX mailbox peer_sync[0] −2.029 | txoutclk→clk_out1 | CDC-3，2 級 | 同上 |
| manager vt_single_sync_rx_init dff[0] −1.985 | txoutclk→clk_out1 | CDC-3，2 級 | 同上 |
| RXR control ctrl_fault_sync[0] −1.895 | txoutclk→clk_out2 | CDC-3，2 級 | 同上 |
| FCG1 ctrl_reset_sync[0] −1.886 | txoutclk→clk_out2 | CDC-3，3 級 | 同上 |
| RXR control udp_fault_sync[0] −1.783 | txoutclk→clk_out2 | CDC-3，2 級 | 同上 |
| RXR udp_fault_sync[0] −1.759 | txoutclk→clk_out2 | CDC-3，2 級 | 同上 |
| HPM1 startup_armed/D −0.723 | txoutclk→clk_pl_0 | **CDC-1，沒有同步器** | **RTL**：見下方 HPM1 說明 |

HPM1 `startup_armed` 在 ps_clk 域直接取樣 `pair_resetn = ps_resetn && ctrl_resetn`，其中 ctrl_resetn 是非同步訊號。加約束只會把這個缺口藏起來。建議採用已驗證的 INIT0 候選（`results/ps_hpm1_startup_cdc_002`），這需要改 RTL。

### 十筆 recovery

| 端點 | 時脈 | 處理 | 依據 |
|---|---|---|---|
| HPM1 target_release[3:0]/CLR ×4 −1.157 | clk_pl_0→txoutclk | false_path 到 CLR | ASYNC_REG 非同步拉起／同步釋放鏈（D[0]=1），與 xpm_cdc_async_rst 自帶約束相同。CDC-10 指的是兩個 reset 的 1-LUT AND，只會往拉起方向產生毛刺 |
| SID1 adc_raw_release[1:0]/CLR ×2 −1.929 | txoutclk→clk_out2 | false_path 到 CLR | `side_info_session_reset` 的 ASYNC_REG 兩級釋放鏈 |
| PFS startup_fault_event/PRE −0.307、watchdog request_event/PRE −0.163 | txoutclk→clk_pl_1 | 方向限定 false_path | 來源 `ctrl_owner_fault` 在 RTL 中只會被設為 1；比照現有 `rf_owner_fault` 那條例外 |
| manager rf_stop_latch/PRE −1.974 | txoutclk→clk_out1 | false_path source_hold→PRE | PRE 釋放受 mask_pre 握手保護（52 案相位驗證已通過）。需在網表確認實際掛載的是 pre_mask 版 |
| HPM1 ctrl_reset_event/PRE −0.833 | txoutclk→clk_pl_0 | **先 RTL，後約束** | armed 後 D 等於 Q；但冷啟動時 D=0，且 Q 在同域餵給 startup_armed。要等 startup_armed 修好後才能加 false_path |

### 七筆同時脈域

- **BRAM 20 四腳（clk_out2→clk_out1，6 級，−0.067～−0.040）**：
  - 把 xbar decoder[5] 到 FIFO 寫入使能這一段多插一級暫存。
  - 或比照 BRAM 21 做局部繞線或 Pblock。
  - 或對 30 個負載的 memory-enable net 做 driver 複製（max_fanout）。
- **RXR 兩腳（clk_out2 同域，14–15 級，−0.030／−0.023）**：把 OFDM countOFDM 比較結果先暫存一拍，再進 producer 的 capturing／faults；或在 post-route 做 phys_opt。
- **TXbuildGrid 一腳（HLS 內部，11 級，−0.010）**：post-route 用 phys_opt_design 的 AggressiveExplore；或以較緊的時脈目標或不確定度重新做 HLS；或加 Pblock。

## 3. veto→RAM 使能（20656f34）

已存的文字輸出裡沒有這筆資料。TIMING.rpt 只列出 latch Q 出發的 13 條代表路徑，目的端是 completed／pending／published／sealed，不是 RAM 使能：
- min 0.754–0.790 ns（fast）
- max 3.050–3.063 ns（slow）

這些也都不含 `ctrl_owner_fault` C→PRE→Q 這一段弧。已列入下次 Vivado 授權時要量的項目。

## 下次 Vivado 授權時一起做的項目

1. 套用 `CDC_RESET_CONSTRAINTS_DRAFT.xdc` 的 A–D 段。A 段：8 條首級 datapath-only；B 段：HPM1、SID1 釋放鏈；C 段：PFS 兩個 PRE；D 段：manager。
2. 若 RTL 已核准：掛上 HPM1 INIT0 候選，並啟用 E 段（ctrl_reset_event/PRE）。
3. BRAM 20、RXR、TXbuildGrid 這 7 筆同域違例，依核准的方向擇一試做。
4. 走原生 link／place／route，並重跑以下報告：
   - report_timing_summary
   - report_cdc -details
   - report_exceptions -coverage／-ignored
   - 10 張固定表、BRAM66、44 RAM 的 692 列 readback
5. 量 veto→RAM 使能：`ctrl_owner_fault_reg/C`→`ctrl_write_veto_latch` PRE→Q→44 ENARDEN／WEA 與 `published_reg[*]` D／CE／R，取兩角 max／min。
6. 核對下列事項：
   - C 段 fall 方向的極性是否正確（路徑上有 4 級 LUT）。
   - manager 實際掛載的是哪個 fifo_restart 版本。
   - CDC 報告中 clk_out1／clk_out2 段落標籤的問題。
7. 用新版本的首級飛行時間，重跑 `tests/rtl/mailbox_pfs_hold` 矩陣（XSim）。

## 後續結果（2026-11-24，rtl_rebuild_004）

上面的分類已在從 RTL 完整重建的版本中套用並驗證，詳見 [RX_BOARD_TIMING_REVIEW.md](RX_BOARD_TIMING_REVIEW.md) 的「RTL 完整重建（rtl_rebuild_004）」：

> 註（2026-11-25）：「從 RTL 完整重建」實際上只重新綜合了 HPM1 子 DCP；其餘 116 個子 DCP 沿用 Codex 的既有產物（link／opt／BRAM match 照原流程重做），見 SUBDCP_PROVENANCE_001.md。

- 9 條首級：8 條 datapath-only 全部轉正；HPM1 startup_armed 改由 RTL 同步器處理，CDC-1 消失。
- 10 筆 recovery：B／C／D／E 段套用後全部消失。
- 7 筆同時脈域：未改 RTL 管線，post-route `phys_opt_design -directive AggressiveExplore` 後全部轉正（BRAM 20 四腳 +0.220～+0.247 ns，RXR +0.037／+0.126 ns，TXbuildGrid +0.168 ns）。post-route 不支援 `-force_replication_on_nets`，未使用。
- veto→RAM 使能：已在 final.dcp 上量到兩角 max／min（第 3 節「已存檔中沒有」的缺口已補上）。
- 第 1 節懷疑的 CDC 段落標籤不一致：新報告 2,313 筆的段落標籤全部與端點實際時脈一致，判定為舊報告標籤問題，結案。
- 新出現：E 段套用後，`ctrl_reset_event/PRE` 由 CDC-15 改歸 CDC-7 Critical，待決。
