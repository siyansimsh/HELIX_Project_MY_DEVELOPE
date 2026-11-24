# 現行參考版本 117 個子 DCP 的可追溯性稽核 — 001

日期：2026-11-25。對象：現行參考 rtl_rebuild_004 `final.dcp`（`5f290515…`）link 時讀入的 117 個子 DCP。只讀檔案與 git，不開 DCP、不跑 Vivado。

- 腳本：`tests/rtl/rtl_rebuild/provenance.py`
- 結果：`results/ps_board_113_integrated_rtl_rebuild_004_provenance_002/PROVENANCE.json`（逐件明細）與 `PROVENANCE.tsv`
- `_provenance_001` 是第一次執行，產生者只搜尋了 HELIX.runs，保留不刪。

## 方法

1. **清單**：Codex `ps_board_113_control_integration_board_opt_001/LOADED_CHILDREN.json` 的 117 個 instance，改指向 rtl_rebuild_004 的建置複本並重算 SHA。只有 HPM1 和 Codex 版不同。
2. **類型**：讀每個 instance 的 xci `component_reference`。
3. **產生者**：用子 DCP 的 SHA-256 比對所有結果目錄。先比 `*/INPUT/HELIX/HELIX.runs/*_synth_1/*.dcp`，找不到再比各階段 `work/` 下的 DCP；先比大小，相同才算雜湊。
4. **原始碼**：module reference 取該 IP run 腳本的 `read_verilog`／`read_vhdl`；打包 IP 再加上當代 IP_REPO 中 VLNV 相符的 `component.xml` 所列檔案。
5. **是否進 git**：每個原始碼檔算 git blob id，和 `git ls-files -s` 的所有已追蹤 blob 比對。**只有內容完全相同才算已追蹤**，同名但內容不同視為未追蹤。

## 結論

| 狀態 | 子件數 | 說明 |
| --- | ---: | --- |
| Xilinx 目錄 IP | 67 | 來自 Vivado 2022.2 IP catalog，原始碼由工具提供；但它們的 **xci 設定檔全部不在 git** |
| 自家原始碼全部在 git | 21 | 舊有 5G_TESTBED 系列與 `sync` 等，內容與 repo `fpga/IP_REPO` 相同 |
| 部分原始碼只在 git 以外 | 26 | Codex 在各代建置目錄中新增或修改的 RTL／IP，共 78 個檔 |
| 由階段目錄產生、沒有 IP run 腳本 | 3 | PFS1、TX owner、TX profile 的 `helix_fft_cfg_cc`；原始碼要從該階段的收據追 |

- 117 個子件都找得到產生者；沒有任何子件「找不到原始碼」。
- 但有 **29 個自家子件無法只靠 git 重現**：26 個缺檔，加上 3 個沒有原始碼清單。117 個 xci 和 BD（`design_1.bd`）也都不在 git。
- HPM1 是 rtl_rebuild_004 用 `tests/rtl/rtl_rebuild/synth_ip.tcl` 重新綜合的。fabric 與 release 在 git；mount（`ps_hpm1_control_bd_mount.v`）與 BD wrapper 只在 `ps_generated_board_synth_026`。

## 原始碼只在 git 以外的子件

路徑欄是第一個找到的位置，同一內容可能在多個建置目錄都有副本；完整路徑與 SHA 見 PROVENANCE.json。

| 子件 | 已追蹤／總數 | 不在 git 的檔案（所在結果目錄） |
| --- | ---: | --- |
| `stream_manager_0`（BD 名 `sid1_replacement`） | 7／14 | `stream_manager_rx_owner.sv`、`stream_manager_top_status.v`、`packet_fragmentation.v`、`packet_fragmentation_descriptor.v`、`side_descriptor_completion_mailbox.sv`、`side_info_transfer_issue.sv`、`stream_manager_status_axi.v`（CANDIDATE_REPO `stream_manager_sid1_1_1`；產生者 `ps_board_113_manager_pre_mask_native_001`） |
| `rx_blocks/packetizer_RT_0`（BD 名 `sid1_packetizer_swap`） | 4／5 | `packetizer_top_sid1.vhd`（`BOARD_022_SHARED_PACKETIZER_001`、`ps_generated_board_synth_023`） |
| `sid1_udp_aggregate_0` | 0／9 | `sid1_udp_bd_mount.v`、`sid1_udp_board_aggregate.sv`、`sid1_commit_axis_fifo.v`、`side_info_*` 六個（`ps_generated_board_synth_030/SID1_RTL`） |
| `legacy_s02_path_0` | 0／6 | `legacy_s02_bd_mount_shared.v`、`legacy_s02_path_shared.sv`、`legacy_side_completion.sv`、`legacy_side_epoch.sv`、`shared_guard.sv`、`sid1_commit_axis_fifo_local_abort.v`（`ps_generated_board_synth_034`） |
| `helix_rxr_path_0` | 7／17 | `helix_rxr_drain_path_mount.v`、`rx_route_drain_pfs_001.sv`、`rxm1_*`、`rxs1_*` 共 10 個（`ps_board_012_113_rxr_combined_native_001/RTL`） |
| `helix_network_control_0` | 11／19 | `helix_network_rxr_control_mount.v`、`network_profile_csr.sv`、`sealed_*` 6 個（`ps_generated_board_synth_026/RTL`） |
| `rx_blocks/helix_fft_event_write_tag_0` | 0／8 | `helix_fft_event_mount_write_tag.v`、`rx_*` 等 8 個（`ps_board_033_fft_window_native_001/RTL`） |
| `rx_blocks/helix_ssb_pair_write_tag_0` | 0／4 | `helix_ssb_pair_mount_write_tag.v` 等 4 個（`ps_board_033_predecode_reset_child_001/RTL`） |
| `helix_axm_window_0` | 0／3 | `helix_axm_tx_window_mount.v`、`axi_transaction_engine_tx.sv`、`axi_transaction_mailbox_tx.sv`（`ps_generated_board_synth_022/RTL`） |
| `helix_ethernet_axis_0` | 4／7 | `helix_ethernet_axis_mount.v`、`mac_rx_status_guard.sv`、`sealed_control_frame_router.sv` |
| `helix_hpm1_control_0` | 2／4 | `ps_hpm1_control_bd_mount.v`、BD wrapper `design_1_helix_hpm1_control_0_0.v` |
| `udp_stack_0` | 34／37 | `udp_stack_64b_top.v`（含 ISAC MAC RX release）、`udp_stack_64b_v1_0_S00_AXI.v`、`udp_stack_v1_3.tcl`（產生者 `ps_board_033_udp_coherent_ooc_002`） |
| `rx_blocks/automatic_gain_contr_0` | 4／5 | `automatic_gain_control_v1_0.v`（產生者 `ps_board_012_agc_registered_boundaries_child_001`） |
| `rx_blocks/OFDM_demod_TOP_v3_wr_0`、`SSB_TOP_v3_write_tag_0`、`tx_blocks/OFDM_MOD_0`、`TxUpsampleIFS_5G_IP_0` | 82／84、55／57、83／84、4／6 | 各自的 top／wrapper `.vhd` 被修改過（`ps_generated_board_synth_022`） |
| `helix_pbm1_dma_0`、`fpd_atb_pfs_fault`、`pfs_rx/tx_phy_reset_inverter`、`rx_blocks/helix_fcg1_0`、`helix_fft_native_lifetime_0`、`tx_blocks/helix_tx_native_lifetime_0`、`helix_ofdm_cfg_guard`、`helix_ups_cfg_guard` | 各 0–6 | 各自的 mount／guard `.v`（`ps_generated_board_synth_022/RTL`） |

由階段目錄產生、沒有 IP run 腳本的 3 個：

| 子件 | 產生者 | 待補 |
| --- | --- | --- |
| `helix_pfs1_0` | `ps_board_012_37_pfs_surviving_pre_native_001/work/ORIGINAL.dcp` | 從該階段的 INPUT／RECEIPT 取原始碼清單 |
| `tx_blocks/helix_tx_owner_0` | `ps_board_113_tx_control_integration_native_001/work/native_tx_owner.dcp` | 同上 |
| TX profile `helix_fft_cfg_cc` | `ps_board_012_107_rxr_reply_bank_draft_native_001/.../helix_fft_cfg_cc_synth_1` | Xilinx clock converter 的 xci，需找出設定來源 |

## 原始碼納入 git 的計畫（待確認，尚未搬檔）

1. **放置位置**（子專案內，不動 repo 根目錄既有的 `fpga/IP_REPO` 與 `HELIX/`）：
   - `HELIX_REALTIME_SISO_ISAC/board/rtl/<子件>/`：19 個 module reference 的實際原始碼，逐檔保持內容不變。
   - `HELIX_REALTIME_SISO_ISAC/board/ip_repo/<IP>/`：Codex 改過的打包 IP，例如 `stream_manager_sid1_1_1`、`packetizer_sid1_1_0`、`udp_stack_isac_1_3`、`automatic_gain_control_helix`，連同 `component.xml` 與 `src/`，不含生成產物。
   - `HELIX_REALTIME_SISO_ISAC/board/bd/`：`design_1.bd`、117 個 xci、`link.tcl` 讀入的 XDC。
   - `HELIX_REALTIME_SISO_ISAC/board/MANIFEST.tsv`：每個檔的 sha256、原始結果路徑、所屬子件。
2. **避免兩份分歧**：
   - `src/helix_isac/transport/rtl/` 中與 board 版同名但內容不同的檔案（例如 HPM1 mount 相關），逐檔列出 diff，由使用者決定以哪一版為準，不自動合併。
   - 建置腳本（`tests/rtl/rtl_rebuild/run.py` 與之後的腳本）改成：先從 `board/` 組出建置目錄，再核對 MANIFEST，任何一檔 SHA 不符就停止；不再讀 `results/*/RTL` 或 CANDIDATE_REPO。
   - 修改 RTL 時只改 `board/` 的 git 版本，results/ 只保留為歷史產物。
3. **等效驗證（搬移後、改 RTL 前）**：
   - 對 29 個自家子件，用 git 版原始碼以相同的 project 模式設定重新 OOC 綜合，比照 HPM1 的對照方式：utilization 必須與現有子 DCP 逐項相同，並比對 cell／net 名稱清單；不符就停止並回報。
   - 3 個沒有 run 腳本的子件，先從其階段收據還原原始碼清單，再做同樣的比對。
   - 全部相符後，以 git 版子 DCP 重新 link／opt，並和現行參考做一次 incremental place／route 確認（不改 RTL，預期 timing 與 readback 不變）。
4. **預估**：搬檔與 MANIFEST 約 1 小時；29 個子件 OOC 等效約 30–60 分鐘（每件約 0.5–2 分鐘）；整板確認約 1 小時。
