# P3 routed DCP 實際接點盤點

使用者額外授權的一次唯讀查詢已完成，`p3_boundary_query_003` 的 Vivado／worker／runner 均回傳 0。沒有 synthesis、checkpoint 輸出或板卡操作。此額度已用完，不自動再開 DCP。

原 DCP 與查詢用 INPUT copy 的 SHA-256 都是
`550d367c58a1dfa2130bb78158cd79014a2c7a4ed597c1c102dc88c69c3e1ed4`。
執行的是先前審查修正版 Tcl，SHA
`2e25c4414faadc53842df5d594502bc1af583b97bf759cbf17e29afecbe4cd09`。

## 已取得的實際資料

- 10,027 個非 primitive hierarchy、81 個 selected cells、36,430 筆 boundary pins、21 個 DCP constraint clocks。
- 兩個保留 TX 子樹共 6,890 筆 cell/ref/INIT 與 402 筆 outer-pin/net，總計 7,292 筆；查詢前後 TSV 逐 byte 相同。
- MAC 範圍內 889 個 `FD*` primitive 的實際 C-pin clock。這是本份 P3 DCP 的數量，與另一份 OOC 的 1,254 筆分開。
- 173 筆 selected reset 名稱／net 觀察；只是已匯出接線，沒有授予 reset 行為、polarity、時序或 CDC 資格。

## Clock 與 reset 接點

以下 period 為 DCP 內的 timing constraints，並非實板量測頻率。

| 實際接點 | Clock | Period |
|---|---|---:|
| `tx_blocks/tx_buffer_top_0/aclk` | `clk_out1_design_1_clk_wiz_0_0` | 4.069 ns |
| `tx_blocks/TxUpsampleIFS_5G_IP_0/aclk` | 同上、相同完整 net set | 4.069 ns |
| `TxUpsampleIFS_5G_IP_0/s00_axi_aclk` | `clk_pl_0` | 10.000 ns |
| `rx_blocks/OFDM_demod_TOP_v3_wr_0/s00_axis_aclk` | `clk_out2_design_1_clk_wiz_0_0` | 4.069 ns |
| 同一 OFDM cell 的 `s00_axi_aclk` | `clk_pl_0` | 10.000 ns |
| MAC TX／TX FIFO／RX FIFO 的 logic 側 | `txoutclk_out[0]` | 6.400 ns |
| MAC RX／RX FIFO 的 RX 側 | `rxoutclk_out[0]` | 6.400 ns |

兩個 TX `aclk` 的完整 1,632 個 net segments 相同；兩個 `aresetn` 的完整 180 個 segments 也相同。TX AXI-Lite 的 clock/reset 則另有 1,144／211 個 segments，不能與資料側混用。RX `clk_out2` 與 TX `clk_out1` 是不同 clock/net，即使 period 相同也不證明相位相干。

MAC 實際 C-pin 分組：TX domain 434＝TX MAC 226＋TX FIFO 150＋RX FIFO logic 側 58；RX domain 455＝RX MAC 363＋RX FIFO RX 側 92。各 domain 的完整 clock net set 各唯一，兩者不同。這與 reference 的 `clk=phy_tx_clk` 方向一致，沒有依名稱再增加 TX／logic CDC 的理由。新 candidate 的外層接線、reset 與整板時序仍須另行完成。

## MAC 接線的覆蓋範圍

在 selected MAC cell 的實際 net segments 中，TX/RX 的 DATA64、KEEP8、VALID、USER 均找到原 signal aliases；TX LAST、RX READY 亦找到。152 個預期 bit/scalar aliases 中已直接對上 150 個。

**`mac_tx_axis_tready`、`mac_rx_axis_tlast` 兩個原名稱未直接對上。** Routed hierarchy 已最佳化與重新命名，匯出表含其他 promoted pins。不能因此判定訊號斷線，也不能宣告所有 handshake 接點已完整確認。下一步先從保存的 TSV、pinned source 與 `.gen` 追查兩者；不需要為這項離線分析重開 DCP。

同樣地，部分外層 clock/reset／data pin 的 net query 為空，應保留為未觀察或最佳化後無該 alias，不將它改寫成原 source 沒有接線。

## 收據與限制

- [額外一次授權與 admission](../results/p3_boundary_query_validation_003/AUTHORIZATION_AND_ADMISSION.json)
- [實際唯讀 query receipt](../results/p3_boundary_query_003/P3_BOUNDARY_RECEIPT.json)
- [保存表格的獨立分析](../results/p3_boundary_query_validation_003/P3_BOUNDARY_ANALYSIS.json)：以 Tcl list parser 解讀 nets，再比對完整 net sets；不啟動 Vivado。
- [query final audit](../results/P3_BOUNDARY_FINAL_AUDIT_003.json)：當時 513 source pins／314 child copies 一致，716 registry rows 全 terminal／owned 0。
- [後續 RX routing 設計稿](../results/p3_boundary_query_validation_003/RX_ROUTING_NEXT_PLAN.md)：尚未實作或編譯，不列為驗收。

SD-FEC 在這個明確指定 license 的主機 context 已 checkout／open 成功；原失敗 context 的唯一根因仍 UNKNOWN。原 `_002` Tcl query FAILED、診斷歷史與其 `additional_open_authorized=false` plan 保留為當時紀錄，不覆寫。

這份盤點沒有修改 `.lic`、原 routed DCP、歷史收據、shared bitstream、原 TX/RX RTL 或 native binary。它不是新整合設計的 PNR／reset／CDC／25ms 資格，也不證明目前板卡 BOOT/session。最終仍需要另行授權的實板驗證；目前持續 RF video／相干 fan RD 未完成。
