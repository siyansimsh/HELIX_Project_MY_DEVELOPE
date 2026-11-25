# 參考版本原始碼納入 git — 001

日期：2026-11-25。依使用者同意的計畫，把建置現行參考 `final.dcp`（`5f290515…`）時 29 個自家子件實際讀入的原始碼，以及 BD／xci／XDC／TOP，逐 byte 複製到子專案 `board/`；只讀 results／git，沒有修改任何原始碼。

- 工具：`tests/rtl/rtl_rebuild/board_import.py`（先 `--dry-run` 統計，再複製；每個檔複製後重算 SHA）。
- 清單：`board/MANIFEST.tsv`（765 列：子件、角色、board 路徑、SHA-256、原始路徑、內容相同的既有 git 路徑）；`board/RECIPES.json`（29 個子件各自的產生腳本、工作目錄、參數、目標 DCP）。
- 共 750 個不重複檔、約 19.6 MB；其中 422 列的內容與 repo 既有已追蹤檔案完全相同。

## 放置方式

| 目錄 | 內容 |
| --- | --- |
| `board/rtl/<子件>/` | module reference 與自訂流程讀入的 HDL（依子件分目錄，檔名不變） |
| `board/ip_repo/<IP 目錄>/` | 打包 IP：只放 `component.xml` 列出的檔案與 xgui，不含生成產物 |
| `board/bd/design/` | `design_1.bd`、144 個 xci（含 117 個子件與 IP 目錄內的 xci）、link 讀入的 4 個 XDC、CLOCK_IP xci、TOP RTL |
| `board/bd/xci/`、`bd/mref/`、`bd/cwd/`、`bd/scripts/` | 各子件產生腳本讀入的 xci、module reference 目錄、工作目錄內的輸入，以及產生腳本本身 |

角色統計：{'script': 29, 'xci': 27, 'mref': 36, 'rtl': 118, 'ip_repo': 321, 'cwd': 83, 'bd': 1, 'bd_xci': 144, 'bd_xdc': 4, 'top': 2}。

- udp_stack 的自訂流程會整包複製 `seed_package`／`seed_eth`；這兩包裡有約 107 MB 的 Vivado 生成產物（例如 ila 的 `blk_mem_gen_*_rfs.vhd`），沒有納入，只放 component.xml 列出的檔案，重跑時由 Vivado 重新產生。
- PFS1 的子 DCP 實際產生者是 `ps_board_012_49_pfs_udp_terminal_native_001`（`native.tcl` 加 7 個原始碼參數）；先前溯源取到的 `ps_board_012_37_.../ORIGINAL.dcp` 只是複製品。

## src/ 與 board/ 同名但內容不同的檔案（待使用者決定以哪版為準）

board/ 放的是建置 final.dcp 實際使用的版本。完整逐檔 diff 見 [source_import/SRC_VS_BOARD_001.diff](source_import/SRC_VS_BOARD_001.diff)（`---` 為 src 版、`+++` 為 board 版）。另有 25 列 board 檔與 src 同名且內容相同。

| board 檔 | src 檔 | 子件 | board 來源（results 內） | board SHA | src SHA | +行 | −行 |
| --- | --- | --- | --- | --- | --- | ---: | ---: |
| `board/rtl/design_1_helix_ethernet_axis_0_0/mac_rx_status_guard.sv` | `src/helix_isac/transport/rtl/mac_rx_status_guard.sv` | `helix_ethernet_axis_0` | `ps_generated_board_synth_022/RTL/mac_rx_status_guard.sv` | `44367393607c…` | `8df37d6a6282…` | 71 | 49 |
| `board/rtl/design_1_helix_fft_event_write_tag_0_0/rx72_grid_tap.sv` | `src/helix_isac/transport/rtl/rx72_grid_tap.sv` | `rx_blocks/helix_fft_event_write_tag_0` | `ps_board_033_fft_window_native_001/RTL/rx72_grid_tap.sv` | `5edbe2138bbb…` | `0a754065efe4…` | 14 | 3 |
| `board/rtl/design_1_helix_fft_event_write_tag_0_0/rx_window_context_admission.sv` | `src/helix_isac/transport/rtl/rx_window_context_admission.sv` | `rx_blocks/helix_fft_event_write_tag_0` | `ps_board_033_fft_window_native_001/RTL/rx_window_context_admission.sv` | `7fb027411497…` | `2865bba3354b…` | 52 | 10 |
| `board/rtl/design_1_helix_rxr_path_0_1/rxm1_datagram_cdc.sv` | `src/helix_isac/transport/rtl/rxm1_datagram_cdc.sv` | `helix_rxr_path_0` | `ps_board_012_113_rxr_combined_native_001/RTL/rxm1_datagram_cdc.sv` | `4cff7e555ea3…` | `d3cb99b1130e…` | 4 | 0 |
| `board/rtl/design_1_helix_rxr_path_0_1/rxs1_admission_capture_fence.sv` | `src/helix_isac/transport/rtl/rxs1_admission_capture_fence.sv` | `helix_rxr_path_0` | `ps_board_012_113_rxr_combined_native_001/RTL/rxs1_admission_capture_fence.sv` | `4fac9893cacb…` | `54d005daef31…` | 124 | 39 |
| `board/rtl/design_1_helix_rxr_path_0_1/rxs1_register_frontend.sv` | `src/helix_isac/transport/rtl/rxs1_register_frontend.sv` | `helix_rxr_path_0` | `ps_board_012_113_rxr_combined_native_001/RTL/rxs1_register_frontend.sv` | `cc764ddf3df5…` | `72d63a74c59e…` | 3 | 2 |
| `board/rtl/design_1_helix_rxr_path_0_1/rxs1_status_port.sv` | `src/helix_isac/transport/rtl/rxs1_status_port.sv` | `helix_rxr_path_0` | `ps_board_012_113_rxr_combined_native_001/RTL/rxs1_status_port.sv` | `ff7113037b0c…` | `9f1b96db9b8a…` | 64 | 10 |
| `board/rtl/helix_tx_owner_0/helix_tx_continuous_owner.sv` | `src/helix_isac/transport/rtl/helix_tx_continuous_owner.sv` | `tx_blocks/helix_tx_owner_0` | `ps_board_113_tx_control_integration_native_001/work/source/RTL/helix_tx_continuous_owner.sv` | `ca28cf0f2f7f…` | `2660bfc6e21c…` | 426 | 121 |
| `board/rtl/helix_tx_owner_0/tx_continuous_control.sv` | `src/helix_isac/transport/rtl/tx_continuous_control.sv` | `tx_blocks/helix_tx_owner_0` | `ps_board_113_tx_control_integration_native_001/work/source/RTL/tx_continuous_control.sv` | `a02f869c734d…` | `b79021e3b7bd…` | 39 | 4 |
| `board/rtl/helix_tx_owner_0/tx_continuous_grid_buffer.sv` | `src/helix_isac/transport/rtl/tx_continuous_grid_buffer.sv` | `tx_blocks/helix_tx_owner_0` | `ps_board_113_tx_control_integration_native_001/work/source/RTL/tx_continuous_grid_buffer.sv` | `bebfd31148e4…` | `a290f49dfbbd…` | 75 | 21 |
| `board/rtl/helix_tx_owner_0/tx_profile_guard.sv` | `src/helix_isac/transport/rtl/tx_profile_guard.sv` | `tx_blocks/helix_tx_owner_0` | `ps_board_113_tx_control_integration_native_001/work/source/RTL/tx_profile_guard.sv` | `55be6bb8259a…` | `b042350c5c2e…` | 1 | 1 |
| `board/rtl/helix_tx_owner_0/tx_profiled_owner.sv` | `src/helix_isac/transport/rtl/tx_profiled_owner.sv` | `tx_blocks/helix_tx_owner_0` | `ps_board_113_tx_control_integration_native_001/work/source/RTL/tx_profiled_owner.sv` | `e662a0d77a1e…` | `6dfd7762e3ae…` | 12 | 3 |
| `board/rtl/helix_tx_owner_0/tx_register_candidate.sv` | `src/helix_isac/transport/rtl/tx_register_candidate.sv` | `tx_blocks/helix_tx_owner_0` | `ps_board_113_tx_control_integration_native_001/work/source/RTL/tx_register_candidate.sv` | `d968c75adfa8…` | `de6e025768f4…` | 12 | 3 |

### 逐檔判斷（2026-11-25 補充，只寫判斷、未改檔）

判斷依據：
- `git log`：src 版每個檔只有 1–2 筆 commit，時間在 11-13 到 11-16。mac_rx_status_guard 是 11-24 補登進 git 的，檔案本身的修改時間是 11-16。
- results/ 內的副本：以檔名搜尋 results/，共 4,804 份同名副本，逐一比對 SHA，分成「src 版」「board 版」和其他版本，並記下每一版最早出現的時間與所在目錄。
- 差異內容：逐檔閱讀 [SRC_VS_BOARD_001.diff](source_import/SRC_VS_BOARD_001.diff)。

結論：**13 個檔都是 board 版比較新**。board 版最早出現在 11-19 到 11-22，都晚於 src 版的 git commit 與最早副本（11-13 到 11-16）。board 版多半先出現在 `rx_time_tx_bram_preparation_001`（開發目錄），再進入各子件的 native OOC 流程。13 個檔的差異都含有程式碼修改，沒有一個只改註解。

「整板 synth/route」指 `ps_generated_board_synth_NNN`／`ps_generated_board_route_NNN`。這一欄只說明該版檔案**出現在**那些建置目錄，沒有逐一核對那些建置的收據是否 PASS。

| 檔案 | 較新 | src 版建置／驗證紀錄 | board 版使用紀錄 | 差異性質 |
| --- | --- | --- | --- | --- |
| mac_rx_status_guard.sv | board（11-19，src 11-16） | 62 個目錄；整板 synth 002–006、route 002 | 133 個目錄；整板 synth 014–034、route 014–029 | **功能修改（CDC／reset）**：新增 `retained_lifetime_valid` 輸入；reset 與 lifetime 遺失改用 3 級 ASYNC_REG 觀察；MAC 事件延 3 拍、確認合格後才計數；`source_fault` 另加一條直接的非同步項。原有計數與 fault 位元定義不變 |
| rx72_grid_tap.sv | board（11-19，src 11-13） | 564 個目錄；整板 synth 002–021、route 002–022 | 113 個目錄；整板 synth 022–034、route 023–029 | **時序重構**：64 位元計數 `==MAX64` 改為前一拍預先算好的 full 旗標。用意是行為不變（耗盡檢查提早一拍算好），沒有正式的等價證明 |
| rx_window_context_admission.sv | board（11-20，src 11-16） | 63 個目錄；整板 synth 002–007、route 002–003 | 3 個目錄：`ps_board_033_fft_window_native_001`、`…_board_opt_001` 與開發目錄 | **功能修改＋時序重構**：新增 `offered_source_sof` 輸入，以及 `reject_current_window`、`other_association_error` 兩個分類輸出（介面改變）；順序比較改為暫存的 `saved_order_ok`；新增 `next_retire_ordinal`；64 位元比較改為 full 旗標 |
| rxm1_datagram_cdc.sv | board（11-21，src 11-13） | 634 個目錄；整板 synth 002–034、route 002–029 | 25 個目錄，都是 `ps_board_012_*_rxr_*_native` 子件流程 | **只擴充介面**：新增兩個觀察輸出 `source_lifetime_open`（等於 `admit`）和 `source_reset_latched`。既有輸出的行為不變 |
| rxs1_admission_capture_fence.sv | board（11-21，src 11-16） | 180 個目錄；整板 synth 002–034、route 002–029 | 2 個目錄：`ps_board_012_113_rxr_combined_native_001` 與開發目錄 | **功能修改（大）**：新增已接受 SOF／LAST、`producer_next`／`producer_full`、transport／grant 兩路 payload 與傳遞旗標等輸入；payload 檢查拆到各接收端，START 改走 grant 路徑；start 計數提早一拍納入；sent 改用 quad 計數加分段進位；reserved 身分改在閒置時擷取；response bank 依 operation 組裝。另含只在模擬生效的 assert |
| rxs1_register_frontend.sv | board（11-21，src 11-13） | 643 個目錄；整板 synth 002–034、route 002–029 | 24 個目錄，都是 rxr 子件流程 | **功能修改（小）**：寫入 0x030、strb 0xF、資料 1 時視為接受 cancel，並計入 `cancel_valid`；`F_COMMAND` 的條件改成「不是合法的 cancel 寫入」 |
| rxs1_status_port.sv | board（11-21，src 11-13） | 523 個目錄；整板 synth 002–009、route 002–005 | 4 個目錄：rxr payload_verdict／combined／reservation_slots 與開發目錄 | **功能修改（協定）**：START 改成兩段交握：RF 端先回報 probe，CTRL 端核可後再送 grant；新增兩個 `xpm_cdc_handshake`（64、200 位元）、`protocol_fault_rf`，以及 transport／grant payload 輸出；UDP response 改為在閒置時取樣、只有合格時才送出 |
| helix_tx_continuous_owner.sv | board（11-22，src 11-15） | 86 個目錄；整板 synth 002–005 | 6 個目錄：`ps_board_113_tx_*_native` 子件流程與開發目錄 | **功能修改＋時序重構（大）**：新增 `COMMIT_FROM_STREAM_LAST`、`MOUNTED_RETIRE_VETO`、`MOUNTED_FIRST_FAULT_SAMPLING` 三個參數，以及 bank／seal 輸入；`committed`、`first_fault`、`fault_epoch`、`aborted_*` 改由暫存的 publication 值輸出；fault 改為先算好兩種結果、最後才選擇；retire 加上實體寫入 veto；新增 within_two 有界比較。另含只在模擬生效的 $fatal 檢查 |
| tx_continuous_control.sv | board（11-22，src 11-15） | 55 個目錄；未出現在整板 synth／route | 6 個目錄（同上） | **功能修改**：新增上述三個參數與 bank／seal／publish 埠、`runtime_fault`、`core_fault_on_sample`；加入 `tx_grid_publication_bridge`（publication CDC），並把它的 fault 併入 cancel。另含只在模擬生效的 first-fault 快照檢查 |
| tx_continuous_grid_buffer.sv | board（11-22，src 11-15） | 46 個目錄；整板 synth 002–005 | 1 個目錄：`ps_board_113_tx_control_integration_native_001` | **功能修改＋結構重構**：RAM 拆成 4 條 cascade lane（36／18／9／2 位元）；讀取改成「保留一個 BRAM 回應＋一個輸出」的彈性管線；commit 改為 seal → publish 兩段，publish 由外部的 `publish_valid` 決定；`grid_release` 改看輸出 head |
| tx_profile_guard.sv | board（11-22，src 11-15） | 215 個目錄；整板 synth 002–034、route 002–029 | 4 個目錄：tx 子件流程與開發目錄 | **功能修改（1 行）**：`profile_ready` 不再看 `F_READBACK` 位元 |
| tx_profiled_owner.sv | board（11-22，src 11-15） | 45 個目錄；未出現在整板 synth／route | 6 個目錄：tx 子件流程與開發目錄 | **只改介面傳遞**：把三個新參數和新埠傳給 `tx_continuous_control`，本身沒有新邏輯 |
| tx_register_candidate.sv | board（11-22，src 11-15） | 44 個目錄；未出現在整板 synth／route | 6 個目錄（同上） | **只改介面傳遞**：把三個新參數和新埠傳給 `tx_profiled_owner`，本身沒有新邏輯 |

補充觀察：
- rxm1_datagram_cdc、rxs1_admission_capture_fence、rxs1_register_frontend、tx_profile_guard 的 src 版一直留在整板 synth 到 034、route 到 029 的專案檔案裡；但 final.dcp 連結的是 native 子件流程用 board 版產生的子 DCP。也就是說，整板專案裡的 src 版沒有進入最終網表；同一個整板專案也不能拿來重現這些子件。
- src 版有大量 Host／XSim 驗證目錄（例如 `tx_register_*`、`tx_chain_*`、`tx_continuous_dsp_*`、`ssb_bulk_fault_*`）。board 版的驗證主要是各子件 native 流程的收據，以及整板的 mailbox_pfs_hold XSim 816 案。如果日後決定以 board 版為準，src 那一側的 Host／XSim 測試要改用 board 版重跑，才能確認介面變更沒有打斷既有測試。
- 一個檔可能有不只兩個版本：例如 helix_tx_continuous_owner 在 results/ 內還有 20 個其他 SHA，是開發過程的中間版。本表只比較 src 版與 board 版。

### 待辦（2026-11-25，使用者決定）

- 13 個 src／board 不同的檔目前以 board 版為準，src 先不改。**待辦：之後統一成單一來源，並用 board 版重跑相關的 Host／XSim 測試。**

## 等效驗證（未完成，已依規則停止）

工具：`tests/rtl/rtl_rebuild/board_equiv.py`。每個子件在新目錄 `results/ps_board_113_integrated_board_equiv_001/` 下，只用 board/ 的檔案、依原始路徑重建鏡像樹，再改寫產生腳本的路徑、關閉 IP cache、在寫出子 DCP 後結束。重跑的結果和 final.dcp 使用的子 DCP 比較四項：utilization、cell 清單（NAME、REF_NAME、INIT）、net 清單，以及去掉檔頭的 `write_verilog -mode funcsim`。

### 舊版工具：連續失敗 3 次（2026-11-25）

第一個試跑子件 `rx_blocks/helix_fcg1_0` 連續失敗 3 次，三次都在 synth_design 之前、原因相同：工具把 IP run 腳本截斷在 `if { $cacheID == "" } {` 區塊中間，Tcl 回報 `missing close-brace`。第二、三次本來應該帶著修正重跑，但修正和一條被安全檢查擋下的刪除指令寫在同一行，整行沒有執行，修正因此沒有生效。三次都是工具錯誤，和原始碼或等效性無關。紀錄保留在 `rx_blocks_helix_fcg1_0/`（第 1 次）、`attempt_001`、`attempt_002`。

### 修正版工具：第 1 次失敗，屬計畫外情況（2026-11-25）

使用者同意用修正版重跑，失敗次數重新計算。修正內容：腳本保持完整，只在寫出子 DCP 的那一行後插入 `exit`；並預先建立 `ip_repo_paths` 指到的目錄。重跑前已確認沒有其他人的 Vivado 在跑。

- `attempt_003`：Tcl 執行正常，synth_design 有啟動，但在 RTL elaboration 失敗：`ERROR: [Synth 8-439] module 'design_1_helix_fcg1_0_0' not found`。
- 原因：IP run 腳本用 `read_ip` 讀入 xci 時，實際的頂層 wrapper 是 Vivado 產生 BD 時寫在 `HELIX.gen/.../ip/<ip>/synth/<ip>.v` 的生成檔；IP 狀態檔 `<ip>.xml` 也在 `HELIX.gen`。board/ 依計畫只收原始碼、xci 與打包 IP 的 component.xml 檔案，沒有收 HELIX.gen 的生成產物，所以鏡像樹裡缺這兩類檔案。
- 範圍：29 個子件的 IP run 都依賴這類生成檔。從 27 個 read_ip 的 xci 出發，連同巢狀子 IP（例如 AGC、SID1 內的 `ila_0.xci`）共 53 個 xci，需要 **643 個生成檔、440.6 MB**。其中 101 個（390.2 MB，例如 `blk_mem_gen_v8_4_vhsyn_rfs.vhd`、`fifo_generator_v13_2_vhsyn_rfs.vhd`）和 Vivado 2022.2 安裝目錄 `data/ip/xilinx/*/hdl/` 裡的同名檔逐 byte 相同；其餘 542 個約 50 MB，是 wrapper、IP 狀態 xml、ipshared 複本、子 IP xci 等。
- 這是「board/ 是否收入生成產物」的計畫層級決定，不是工具錯誤，因此依規則停止，等使用者決定。原始碼沒有被修改。

### 生成產物採 A 之後的重跑（2026-11-25）

- 依使用者決定採 A：408 個非函式庫生成檔（42.8 MB）收進 `board/gen/`；235 個和 Vivado 2022.2 安裝目錄逐 byte 相同的函式庫檔（397.8 MB）只在 MANIFEST 以 `role=vivado_lib` 登記安裝來源路徑與 SHA。原估 101／542 的差異見 DECISIONS。MANIFEST 第一行註明需要 Vivado 2022.2，現在共 1,412 行。
- PFS1 的 `native.tcl` 在檔頭 source 工作目錄裡的 `rf_owner_cone.tcl`、`truth.tcl`。原 recipe 沒列這兩個檔，第 1 次重跑因此失敗（`attempt_001`），補進 `board/bd/cwd/helix_pfs1_0/` 後第 2 次 EQUIVALENT。另外掃過全部 29 個腳本：stream_manager 的 `query.tcl`、tx_owner 的 `native_scope.tcl`、AGC 的 `BASE_CHILD.dcp`、udp 的 `native_udp_child.dcp`，都是在寫出子 DCP 之後才讀，重跑在那之前就結束，所以不需要。
- 重跑結果：**13 個 EQUIVALENT、3 個 MISMATCH、13 個因停止規則沒有執行。**
  - EQUIVALENT：fpd_atb_pfs_fault、helix_axm_window_0、helix_ethernet_axis_0、helix_hpm1_control_0、helix_network_control_0、helix_pbm1_dma_0、helix_pfs1_0、helix_rxr_path_0、legacy_s02_path_0、pfs_rx／tx_phy_reset_inverter、helix_fcg1_0、helix_fft_event_write_tag_0。
  - MISMATCH：automatic_gain_contr_0、OFDM_demod_TOP_v3_wr_0、SSB_TOP_v3_write_tag_0。

#### 3 個 MISMATCH 的性質

| 子件 | utilization／cell（NAME、REF、INIT）／net | funcsim 加密區塊以外 | 加密區塊 |
| --- | --- | --- | --- |
| automatic_gain_contr_0 | 全部相同（2,885 cell、15,834 net） | 8,094 行逐行相同 | 1 個；工具、key 檔頭與 data_block 長度（725,216 bytes）相同，密文不同 |
| OFDM_demod_TOP_v3_wr_0 | 全部相同（29,063 cell、106,717 net） | 256,324 行逐行相同 | 1 個；檔頭與長度（311,920 bytes）相同，密文不同 |
| SSB_TOP_v3_write_tag_0 | 全部相同（27,686 cell、383,191 net） | 119,955 行逐行相同 | 3 個；檔頭與長度相同，密文不同 |

- 判斷：差異只在 Xilinx 加密 IP（例如 div_gen）的 `pragma protect` 區塊。Vivado 每次寫網表都會用新的 session key 重新加密，同一份內容的密文每次都不同，所以這是比對方法的限制，不是網表不同。加密 IP 的 primitive（AGC 有 1,134 個 div_gen 等 cell）在 cell 清單裡看得到，名稱、REF、INIT 都已逐一相同。**還沒證明的是加密區塊內部的連線關係。**
- 依「不相符就停」的規則，已停止啟動新的子件，原始碼沒有修改。比對方法是否補強、是否接受，由使用者決定。

#### 連線比對判定（2026-11-25，使用者同意的方法）

- 比對方法：比對步驟新增一份清單，列出每個 primitive 的每個 leaf pin，以及它所在的 flat net（`get_nets -top_net_of_hierarchical_group`），排序後兩份 DCP 互相比對；funcsim 改成兩項：加密區塊以外的逐行比對，以及加密區塊的結構比對（`pragma protect` 檔頭與 byte 數）。判 EQUIVALENT 必須 utilization、cell、net、連線、未加密 funcsim、加密結構六項全部相同。
- 這 3 個子件沿用原本已綜合的 DCP，只重做比對，不重新綜合。結果寫在各自 `attempt_001/recompare_001/RESULT.json`，原收據保留。
- Vivado 允許查詢加密 IP 內部的 net：AGC 的 div_gen `i_synth` 階層有 10,643 個 pin，其中 10,091 個查得到 net。所以連線比對有涵蓋加密區塊內部，**不需要**改用「接受現有證據」的備案。

| 子件 | leaf pin 數 | 有 net 的 pin | 連線 | 未加密 funcsim | 加密結構 | 判定 |
| --- | ---: | ---: | --- | --- | --- | --- |
| automatic_gain_contr_0 | 23,675 | 22,552 | 相同 | 相同 | 相同（1 區塊） | EQUIVALENT |
| OFDM_demod_TOP_v3_wr_0 | 260,343 | 252,409 | 相同 | 相同 | 相同（1 區塊） | EQUIVALENT |
| SSB_TOP_v3_write_tag_0 | 656,121 | 638,968 | 相同 | 相同 | 相同（3 區塊） | EQUIVALENT |

- 用同一方法對已通過的 helix_fcg1_0 先試跑一次（`attempt_004/recompare_001`），2,436 個 pin 相同，確認比對步驟本身沒有問題。
- 還沒比對、也無法比對的：加密區塊的密文本身。Vivado 每次寫網表都會用新的 session key 重新加密，同一份內容的密文每次都不同。
- 剩下的 13 個子件用同一套比對（含連線）執行；韌體對話同時在跑 XSim，所以最多同時 2 個。

#### 剩下 13 個子件（2026-11-25，韌體對話同時在跑 XSim，最多同時 2 個）

- EQUIVALENT 9 個（都含連線比對）：helix_fft_native_lifetime_0、helix_ssb_pair_write_tag_0、sid1_udp_aggregate_0、packetizer_RT_0、stream_manager_0、OFDM_MOD_0、TxUpsampleIFS_5G_IP_0、helix_ofdm_cfg_guard，以及 tx_owner 內的 converter（helix_fft_cfg_cc，axi_clock_converter）。
- 依停止規則停下，有兩項待決定：
  1. **helix_tx_native_lifetime_0：MISMATCH，原因是 IP cache。** utilization、20 個 cell、40 條 net、65 個 pin 的連線都相同；funcsim 的差異只有名稱：模組前綴 `design_1_helix_tx_native_lifetime_0_0_`、`ORIG_REF_NAME` 屬性，以及 `CHECK_LICENSE_TYPE` 字串（原版寫的是 `design_1_helix_fft_native_lifetime_0_0`）。把這三項正規化之後，338 行完全相同。原因：產生參考子 DCP 的那次 IP run（`ps_board_012_107_.../design_1_helix_tx_native_lifetime_0_0_synth_1/runme.log`）命中 IP cache（`Using cached IP synthesis design ... cache-ID = df2b6314a5baa8c2`）。tx 與 fft 兩個 native_lifetime 是同一個 module_ref、參數相同，所以參考子 DCP 實際上是 fft 那份已綜合網表的 cache 副本；重跑時關掉了 IP cache，改為重新綜合 tx 自己。
  2. **helix_tx_owner_0：FAILED（子件之間的相依）。** `native_read.tcl` 用 read_ip 讀入 `helix_fft_cfg_cc.xci`（tx_owner 內的 converter），synth_design 需要它的 OOC 產物 `CLOCK_IP/helix_fft_cfg_cc/helix_fft_cfg_cc.dcp`（`[Runs 36-527] DCP does not exist`）。這個 DCP 正是 converter 子件的輸出；converter 只用 board/ 重跑已經 EQUIVALENT。原計畫沒有處理子件之間的相依關係。
- 沒有執行：helix_ups_cfg_guard、udp_stack_0。
- 統計：29 個中 25 個 EQUIVALENT、1 個 MISMATCH（IP cache）、1 個 FAILED（相依）、2 個沒有執行。
- 工具修正（沒有重跑任何子件）：(1) 摘要的 glob 把 recompare 的步驟目錄也當成結果，造成 KeyError，已改成只認 `recompare_NNN/`，並重新產生 SUMMARY。(2) 停止規則有競態：converter 在停止的同一秒啟動，因為 thread pool 在主執行緒取消之前就拿了下一個工作。已改成 worker 在回傳前設定停止旗標，每個子件啟動前都先檢查。

#### 完成（2026-11-25）

- 使用者決定：helix_tx_native_lifetime_0 接受為相同，接受紀錄寫在 `tx_blocks_helix_tx_native_lifetime_0/attempt_001/ACCEPTANCE_001.json`，原本的 MISMATCH 收據保留；helix_tx_owner_0 依相依順序重跑。
- `board/RECIPES.json`：tx_owner 加上 `depends_on`（converter 子件，產物 `CLOCK_IP/helix_fft_cfg_cc/helix_fft_cfg_cc.dcp`；它和 final.dcp 連結的 converter 子件是同一份檔，SHA a359c3b6…）。board_equiv 會先確認相依子件已經 EQUIVALENT，再把那份只靠 board/ 重跑出來的 DCP 複製到鏡像樹的原路徑並核對 SHA；相依還沒完成的子件會延後執行。
- tx_owner（attempt_002）EQUIVALENT，helix_ups_cfg_guard EQUIVALENT。
- udp_stack_0：第 1 次失敗。原因是匯入工具判斷腳本有沒有讀 rel 輸入時，不接受後面接 `/` 的寫法（`overlay/$name`），所以 `overlay/` 的兩個檔沒有收進來。修正後只多補這 2 個檔（`board/bd/cwd/udp_stack_0/overlay/`，dry-run 確認沒有影響其他子件），第 2 次 EQUIVALENT。
- **結果：29 個子件中 28 個 EQUIVALENT、1 個 ACCEPTED_EQUIVALENT。** 建置 final.dcp 的 29 個自家子 DCP，都能只靠 git（board/，加上 Vivado 2022.2 安裝目錄裡的 235 個函式庫檔）重現。
