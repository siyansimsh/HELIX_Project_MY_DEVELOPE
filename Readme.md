# HELIX 本地開發專案

本 repository 是 HELIX 無線實驗平台的本地研究與整合專案，包含 RFSoC／FPGA datapath、Host 傳輸與解碼工具，以及實驗程式和證據文件。這份 README 以本地專案目前的架構與工作方式為主；上游 HELIX 論文 artifact 的完整硬體安裝指南不再於此逐字維護。

## 目前工作範圍

截至 2026-10-16，近期整合重點是 Host 端 RX8 資料觀測，以及 MP4 多區塊擷取、解碼與後處理流程。程式存在或離線驗證完成，不代表已完成實板部署、即時 RF 執行或最終 demo 驗收；最新狀態以日期化交接與報告為準。

- [現行目標與下一步](docs/HELIX_CURRENT_ROADMAP.md)
- [Batch A 目前交接](docs/HELIX_BATCH_A_CURRENT_HANDOFF.md)
- [三區塊有聲 MP4 Host 整合報告](research/HELIX_MP4_THREE_CHUNK_AV_HOST_INTEGRATION_001/REPORT.md)
- [Host 操作與應用工作流程](docs/HELIX_OPERATOR_AND_APPLICATION_WORKFLOW.md)
- [RX Monitor 使用與資料契約](tools/helix_live_monitor/README.md)

## 專案目錄

| 路徑 | 用途 |
|---|---|
| `include/`、`lib/` | HELIX Host C++ 介面與函式庫 |
| `arm_baremetal_app/` | RFSoC ARM bare-metal 程式 |
| `fpga/` | Vivado FPGA 專案與 IP |
| `scripts/helix_host/` | Host 工作流程、資料擷取／解碼介接及 MP4 後處理 |
| `tools/helix_live_monitor/` | 以 Host 已匯出的資料進行監看、回放與視覺化 |
| `matlab/` | MATLAB 解碼與驗證程式 |
| `examples/`、`experiments/` | 範例與實驗工具／設定 |
| `docs/` | 專案方向、操作流程、交接與驗證說明 |
| `research/`、`results/` | 研究材料、實驗報告與結果；內容須逐項確認後再納入版本控制 |

## 開發與驗證原則

- 以對應模組的 README、roadmap 和最新 handoff 作為操作入口；不同工作流的相依套件與命令請依該文件執行，不假設有一條通用的建置／實驗命令。
- 離線測試、Host 整合、實板驗證與即時 RF 執行分開記錄。任何一項的 PASS 都不自動代表其他項目完成。
- 實驗輸出、建置產物、擷取資料與來源程式／必要設定不同；提交前逐項檢查，不要把整個 `research/` 或 `results/` 一律加入。JSON 也需依用途判斷，不能只按副檔名全面排除。
- 需要板卡、BOOT、TX/RX 或 RF 操作時，依當次交接與授權執行；本 README 不構成硬體操作授權。

## 上游來源與授權

本專案以 HELIX 研究平台及其公開 artifact 為基礎。使用與散布時請遵循 repository 的 [`LICENSE`](LICENSE) 及各檔案所附授權聲明。
