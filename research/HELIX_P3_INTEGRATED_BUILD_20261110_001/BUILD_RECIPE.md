# 實際建置來源與步驟

工具版本固定 Vivado/Vitis 2022.2，device `xczu48dr-fsvg1517-2-e`。在此主機需使用可看見合法 FlexNet host identity 的 host context。此建置不呼叫 hardware manager、JTAG、SD 或 RF。

本輪所有合格產物依 `FINAL_RESULT.json`、`OUTPUT_MANIFEST.json` 判定；中間 DCP 的存在不代表整板通過。

1. `INPUTS.json` 綁定 e81 pre-implementation functional checkpoint 與前輪 P3 來源。
2. `scripts/prepare_sources.py` 產生功能候選與 patches；`scripts/prepare_bd_wrappers.py` 保留原 BD leaf ports/U0。
3. XCI / coefficient 位於 `ip/`；`IP_CONFIGURATION_IDENTITY.json` 核對所有 component parameters 與封存模型完全一致。輸出固定在候選 `generated/`。
4. `build/ooc_project_004/p3_ooc.xpr` 是實際 OOC 工程；`scripts/synth_ooc_resume_005.tcl` 對每個真實 IP 產生 synthesis run，合成兩個 BD wrapper。`SYNTHESIS_*_004.tsv` 列實際 compile-order 路徑與 SHA。
5. `scripts/link_candidate_003.tcl` 以 e81 functional DCP，只替換兩個 TX leaf，保存 `linked_cells_before_connections_003.dcp`；`scripts/link_candidate_004.tcl` 完成跨階層連線與原 pin/net 核對。
6. `scripts/finalize_constraints_003.tcl` 恢復原 scoped exceptions，依真實時鐘收緊新 XPM handshake bound，保存 `linked_p3_final.dcp`。
7. `scripts/audit_link.py` 核對來源、原始約束、RX/PSS 可讀 netlist、Host 控制測試與編譯 receipts。新增採證訊號的 electrical net／unique driver／clock 另由 `implement.tcl` 在開始實作前核對。
8. `scripts/implement.tcl` 插入與 e81 相同的兩個 RX ILA，進行 opt、place ExtraTimingOpt、route NoTimingRelaxation、DRC／CDC／setup／hold／pulse-width／unconstrained／bus-skew 檢查。沒有新增 ILA 或大型 Monitor。
9. `scripts/verify_integration_regression.py` 比對本輪固定 S3 與前輪 fixed S3：逐週期資料／valid／TLAST／trigger、六筆實際 AXI completion reads、內部 FIFO traces。只排除本來未接出的舊 busy counter（現改為真實 monitor busy）。不做重新對齊。
10. `qualify_build.py` 完成 routed qualification 後才准許 `export.tcl` 產生 matching BIT/LTX/XSA；`validate_artifacts.py` 核對 matching ILA UUID／probe mapping 與 XSA 內 BIT。
11. `package_boot.py` 只換 PL partition，沿用 e81 FSBL／PMUFW／application；`verify_boot_payload.py` 比較 BOOT 實際 PS partitions bytes、PL payload 與 BIT。

這些腳本的既有輸出採用拒絕覆寫或專屬 attempt 路徑。重新建置應使用新的隔離目錄與新的 manifest；不要在這個已保存的證據目錄重跑以覆蓋結果。

`tests/integrated_S3` 的刺激、payload、400 µs gap、golden 與前輪 1,000,000-cycle 尾窗相同。新增的是 arm write 與實際 AXI 狀態讀取 assertion。本輪沒有更改尾窗，也沒有重跑原 24 筆矩陣。
