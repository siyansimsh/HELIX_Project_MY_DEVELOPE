# PBM1 接入完整 legacy UDP／FFT／DMA 頂層

本階段新增 `ps_bulk_platform_island`，將 PBM1 bulk RX 接進原 MAC、UDP parser、FCG1／FFT／RXR、SM、HWE／LWE 與 PFS scheduler 的完整模型。正式入口為 `results/ps_bulk_full_validation_001/ACCEPTED_CASE_0.json`（正常完整 grid＋bulk）與 `ACCEPTED_CASE_4.json`（UDP 停鐘故障）；不是部署版本。

## 接線與時脈

```mermaid
flowchart LR
  MAC[原 MAC RX] --> ROUTE[既有 HRC / legacy 分流]
  ROUTE --> HRE[既有 HRC 驗證與 HRE]
  ROUTE --> UDP[原 legacy UDP parser]
  UDP --> RAW[decoded PS header / DATA / KEEP / LAST / USER]
  RAW --> PBM[PBM1 整包接納與模式檢查]
  HRE --> MERGE[整包 arbiter]
  PBM --> MERGE
  MERGE --> FIFO[32768-byte frame FIFO]
  FIFO --> S2MM[ETH DMA RX AXIS 邊界]
  UDP --> RF[原 RF admission 與 SM]
```

ETH DMA stream 與 UDP 保持 reference common stream clock；PS 的 AXI 控制 clock 仍分開。PBM1 CSR 目前只有 UDP-domain 邏輯 target，沒有實體 PS base、AXI clock converter 或 GIC。common-clock DMA faults 只接 UDP-domain causes，沒有假冒 PS-domain source。

新 `legacy_stream_bulk_raw` 由 `legacy_stream_tagged` 衍生，移除該處的 PS127 admission，保留 parser、RF8192 admission、SM 與 PS reply origin tag。新 `ps_legacy_bulk_raw_island` 將 raw PS 送至外層 PBM1。新頂層以 PBM1／large FIFO 替換原 RX merge／512-byte FIFO；`ps_bulk_dma_tx_path` 保留原 MAX96 common-clock MM2S FIFO 與 HRT／ASCII router。舊 RTL／C、原 MAC／FFT／SM／共用檔均未修改。

新頂層的 `ps_data/keep/valid/last/user` 是 **raw decoded PS observation**；整包接納後的正式輸出是 `dma_rx_*`。不能拿 raw observation 當作已接納資料。fixture 中兩個舊 PS-only observer 只記錄凍結的 legacy prefix；其已移除的 PS length/error observation 明示為 0，未用於 bulk 驗收。

## 實際完成的模型驗證

同一個正常 run 先完成原本 8 個 HRC／HRE／HRT control transactions 與 1 個 ASCII transaction，產生 15360 input beats、12180 FFT／selected words、97440-byte grid，MAC completion lanes 為 `[8,4,12]`。其後在同一頂層執行：

| upload | SSB bytes | UDP datagrams | 接收控制 |
|---|---:|---|---|
| 9 | 4032，既有 canonical SSB | 4032 | 先 hold DMA，再恢復讀取 |
| 10 | 16400，constructed bytes | 8192／8192／16 | 先 hold DMA，再恢復讀取 |
| 11 | 57344，constructed bytes | 7×8192 | 持續讀取 |

每次 `loadSSB` command、bulk data 與下一個 `readReg` 都先形成具 FCS 的 Ethernet stimulus，經原 MAC／parser。實際 DMA KEEP／LAST bytes 交給已保存的 HSU C library；三份 final buffer 與各自輸入逐 byte 相同。HSU 與 XSim 同時執行，enter／leave callback 讀寫當次 PBM1 CSR，不使用 saved CSR 回答；實際載入 library 的 PID／process identity／inode／maps／SHA 已保存。

bulk 資料收齊後，下一條 ASCII header 先暫存；loader fixture 尚未完成時仍維持 bulk，直到 HSU 的完成步驟寫 LEAVE 才交付。後續 ASCII128 被拒收、ASCII127 可恢復。正常 run 共 27 個 DMA RX packets、19 個 PS admitted／delivered、1 個 PS dropped，life777／最後 upload11，local／path faults 為 0。獨立 DMA trace 的 frame ordinal、bulk flag、upload 與實際輸出檔逐一核對，不用相近時間配對。

case4 在新頂層上保留既有 UDP 停鐘／MAC reset／pending HRT 故障序列，驗證 early PS IRQ、IRQ-first C scheduler 與雙 DMA quarantine。DMA CR／SR 是明示的 RTL 模型，非 vendor AXI DMA IP；此案例 **沒有進行中的 bulk upload**，不能延伸為 bulk in-flight fault matrix。

後續完整 Host136 回歸 **965／965 通過**，上述正式 QA 在回歸前後 SHA 不變。`results/PS_BULK_FULL_FINAL_AUDIT_001.json` 核對 856 個 source pins、完整舊收據與本階段七個結果；1748 個 registry rows 均已終止，owned0，仍保留兩筆舊 weaker witnesses。

## 失敗歷史與證據界線

`ps_bulk_full_001/002` 為新 fixture 宣告 compile FAIL；`003` 的資料檢查完成，但 finish 後多做 guard poll，整體 FAILED；`004` 在準備階段因精確 replacement 遇到兩個 observer 而 FAILED、沒有工具執行；`005` 的資料檢查完成，但 QA JSON 重包 descriptor 而 FAILED。它們的來源、工具／C 終止收據、警告與已產生資料均保留。正式 PASS 為 `006` 正常與 `007` 故障，沒有改寫舊結果。

原 candidate derivation、第一次候選的 archived preimage、common-clock 修正與 final derivation 均保存於該 validation root。原 PBM1 元件 OOC 的 4 BRAM／2 URAM 證據保持原範圍；**本次沒有對新完整頂層 synthesis／place／route**。

這次的 HSU ACK retirement 與 loader 完成仍是 constructed hooks；PBM1 read/write callback 是 Python＋RTL BFM，尚無正式 C mode backend。bulk bytes 也尚未由普通 HMS RX owner／reserved DDR／cache／真實 IOC 管理。不能據此宣稱完整 bare-metal 初始化、DMA1／LBM、physical25ms、連續 RF、fresh CB／TB CRC、手機 camera 或相干 RD 通過。

下一步建立 PBM1 C backend，將 `loadSSB`／raw RX／ACK16 的 LWE 退休與 HSU 接入 HFS／HMS 同一個 owner，配置足夠保留緩衝區，再接真實 DMA／DMA1、handler／trigger 順序與 SoC／firmware。HPM1 既有25 targets／SM M03 保留，B0020000 仍是未配置的 test aperture；原 P3 開檔額度為 0，板卡／RF／部署須當次授權。

本文件是前一階段 bulk 元件掛入 full top 的收據範圍；後續正式 C mode backend／同一 RX owner／fresh LWE ACK16 見 [SSB_SESSION_CONTROLLER.md](SSB_SESSION_CONTROLLER.md)。
