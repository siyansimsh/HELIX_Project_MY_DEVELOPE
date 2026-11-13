# SD-FEC 授權與 P3 唯讀開檔診斷

`sd_fec` 實際 checkout 與原 pinned P3 routed DCP 唯讀開檔已成功。使用者後續額外授權的一次修正查詢亦已完成，見 [P3 實際接點盤點](P3_BOUNDARY_CURRENT.md)。原 `_002` Tcl object 錯誤保持 FAILED；過去失敗 context 的唯一根因仍 UNKNOWN。

原一次重試與後續額外一次授權都已執行。`p3_boundary_query_003` 回傳 0，TX 7,292 筆 inventory 前後相同；額度剩餘 0，不自動再開。診斷沒有板卡或 RF 操作。

## 實際執行條件

- Vivado：`/home/lab609/Xilinx/Vivado/2022.2/bin/vivado`，v2022.2／SW build 3671981；沿用成功 OOC 收據的 launcher／binary SHA。
- Settings：`/home/lab609/Xilinx/Vivado/2022.2/settings64.sh`，僅在獨立子程序載入。
- 使用者 lab609／UID=EUID=1000／HOME=`/home/lab609`；診斷前 `XILINXD_LICENSE_FILE`、`LM_LICENSE_FILE` 均未設定。
- 子程序明確指定 `XILINXD_LICENSE_FILE=/home/lab609/.Xilinx/Xilinx.lic`。`lmdiag` 亦以 `-c` 指定同一檔案；父程序及其他工作程序環境未改。
- License 可讀：feature `sd_fec`、version `2027.08`、`permanent`／`uncounted`；START `18-Aug-2026` 已生效，Host ID 綁定與本次主機觀察吻合。完整授權、簽章、私密 Host ID 及 raw `lmutil` 輸出均未保存或公開。

`lmutil` 實際存在於 Vivado `bin/unwrapped/lnx64.o`，但 ELF 所需 `/lib64/ld-lsb-x86-64.so.3` 不存在，第一次 Popen 尚未啟動 FlexNet 即失敗。改以現有 GNU ELF loader 載入同一 binary，未安裝套件、建立系統 symlink 或修改授權。`lmdiag -n -c … sd_fec` 回傳 0，狀態為 `TS_OK: Checkout permitted when client is using terminal client`。這是當前 context 的 checkout 證據；不是完整 build／bitstream 資格。

公開欄位、工具／授權 descriptor、commands、環境與 matching process/terminal witnesses：
[`LICENSE_DIAGNOSTIC.json`](../results/sdfec_license_diagnostic_002/LICENSE_DIAGNOSTIC.json)。初次 loader 失敗原位保留於 [`DIAGNOSTIC_FAILURE.json`](../results/sdfec_license_diagnostic_001/DIAGNOSTIC_FAILURE.json)。

## 原先限定的一次 P3 重試（歷史 `_002`）

新 root：`results/p3_boundary_query_002`。原檔與 INPUT copy 的 SHA 同為：

`550d367c58a1dfa2130bb78158cd79014a2c7a4ed597c1c102dc88c69c3e1ed4`

工具完成 routed archive 恢復、`OpenCheckpoint Checksum` 及 `open_checkpoint: Time`，進入 `HELIX_PHASE after_read`／`before_boundary_query`；沒有 SD-FEC checkout error。之後第一個 TX inventory property lookup 出現：

`[Common 17-161] Invalid option value 'design_1_i/tx_blocks/tx_buffer_top_0' specified for 'object'.`

原 `get_cells` 數量為 1 的 guard 已通過；錯誤發生於名稱字串經排序後直接傳入 property API，**不是 TX hierarchy 不存在的證據**。`TX_BEFORE.tsv` 只有 header，尚無可用 TX inventory、實際 clocks／reset／MAC 接點或 TX preservation 結論。原 tool／runner 收據保持 FAILED／rc1，沒有追補為 PASS。

修正將 typed cell handle 保留至 property lookup，排序已渲染的輸出 rows；selected cells 以 exact NAME 重新取得 handle，net query 使用完整 segments，另外匯出 actual MAC FF C-pin clocks。離線 typed-object API 模型能重現舊錯誤，修正後完整 Tcl query 通過；模型不能授予 actual Vivado／P3 boundary 資格。

- 總結：[`DIAGNOSTIC_SUMMARY.json`](../results/sdfec_license_diagnostic_002/DIAGNOSTIC_SUMMARY.json)
- 實際失敗收據：[`P3_BOUNDARY_RECEIPT.json`](../results/p3_boundary_query_002/P3_BOUNDARY_RECEIPT.json)
- 具體修正：[`P3_QUERY_CORRECTION.diff`](../results/sdfec_license_diagnostic_002/P3_QUERY_CORRECTION.diff)
- 額外一次查詢範圍及預定新 root：[`P3_QUERY_CORRECTION_PLAN.json`](../results/sdfec_license_diagnostic_002/P3_QUERY_CORRECTION_PLAN.json)，`additional_open_authorized=false` 是當時歷史狀態；後續授權另存新 [admission](../results/p3_boundary_query_validation_003/AUTHORIZATION_AND_ADMISSION.json)，不改舊 plan。

## RTL 接續與實板門檻

新查到 reference `fpga/IP_REPO/udp_stack_1_0/hdl/udp_stack_64b_top.v` 有 `wire clk=phy_tx_clk;`。先前按 `phy_tx_clk`／`clk` 不同名稱推導額外 CDC 的方向需要收斂：reference TX 與 logic 有直接 alias，RX 仍使用 `phy_rx_clk` 與原 MAC async FIFO；後續 actual P3 已由 MAC 889 個 C-pin 與完整 net sets 證實 TX／logic 同 domain、RX domain 不同；詳細覆蓋與兩個尚未對上的原 MAC signal aliases 見 [盤點](P3_BOUNDARY_CURRENT.md)。

`mac_native_observer.sv` 僅為條件式 WIP 草稿，未編譯、模擬、合成或整合；不計入已驗證功能。先保留既有完整 FCG1／FFT／MAC 的 XSim、mapping 與 scoped review 證據，不能把 observer 當必要修補或新資格。若 actual P3 證實共用 TX／logic clock，應採相符接線，不增加不必要的跨域路徑。

本輪沒有修改 `.lic`、原 DCP、P3 歷史收據或 shared bitstream，也沒有新 synthesis／XSim／RF／部署／板卡／NIC 操作。實板驗證最終仍需要，但須先完成 actual boundary、overlay／SDK/base map、實際 clocks/reset／整板 PNR 與當次授權；目前不需要為診斷上板。完整 continuous video／相干 fan RD 仍未驗收。
