# LBM 複數元素格式與候選 sample path

本階段把已驗證的 DMA1 load／循環 FIFO 接到有 READY／VALID 的 vector8→SSR2 formatter，再與同一組 HSC、SDK0／SDK1 C、fresh MAC／CSR 聯跑。原始 TX RTL、IP、routed DCP 與共用 binaries 保留。

## 格式契約

來源為 `results/lbm_samples_validation_001/SOURCE_CONTRACT.json`，內含五份來源 SHA、canonical text／binary 比對與 TX route Tcl pin。

每個儲存向量為 32 bytes，依 little-endian signed int16 排列：

`I7 I6 I5 I4 I3 I2 I1 I0 Q7 Q6 Q5 Q4 Q3 Q2 Q1 Q0`

每個輸出 beat 為 64 bits，little-endian shorts 為 `I0 I1 Q0 Q1`，一次兩個複數元素。輸出 KEEP 固定 `ff`；payload TLAST 與 trigger 由已綁定的 logical profile 決定，DMA chunk TLAST 只作診斷。

| Profile | 儲存 bytes | 有效複數元素 | control |
| --- | ---: | ---: | --- |
| canonical | 4032 | 1008 | `0x0006007e` |
| canonical partial | 4032 | 1004 | `0x0002007e` |
| padded multipart | 16416 | 4100 | `0x00020201` |

control 低 16 bits 是完整儲存向量數；bits 18:16 為最後向量的有效元素數減 2，僅接受 0／2／4／6。容量為 32..262144 bytes 且須為 32 的倍數。最後向量可以有 2／4／6／8 個有效元素，其餘須以完整容器保留位置。raw DMA 的 16-byte 尾段不足以包含整組 I/Q，不能直接當成這種 padding。

原 Host `set_tx_lbm_param(size)` 的 size 單位是 int16 elements，並使用 `size/16` 向下取整；新候選契約將儲存大小與有效複數元素數分開。這是候選 profile port，尚未接入實體 AXI-Lite 或正式 firmware handler。

## 實作與驗證邊界

`helix_lbm_sample_path.sv` 連接既有候選 `helix_lbm_load_path` 與 `lbm_sample_formatter.sv`。profile 必須在 loop clock domain、START 之前設定；GPIO FIFO reset 保留 profile，運行後 reset 或 run 撤銷會留下 terminal fault，不做 warm restart。

formatter 有兩個向量的 queue；無 VALID 時不產生資料，缺少有效 I/Q KEEP 時拒絕，READY 背壓時保持輸出。單元驗證涵蓋十種 logical 長度、兩次 frame、未使用 lanes 為 X、輸入空拍、輸出停頓，以及六種無效設定、bad KEEP、held-beat cancel、mid-frame reset。

整合 actor 沿用 `LbmActor` 與原 SDK binaries。新增 bridge 只在原始 94／93／97 測試操作處加入 loop-domain profile／SSR2 capture／final audit；每次 DMA1 IOC 仍在對應 fresh RTL segment 全數接受後才注入。DMA registers、IOC、cache、DDR 與 GPIO 傳送仍為模型，不能視為實板資格。

原 RTL 的 active sample-generation logic 只宣告／映射 b0_valid 與 b0_keep，未用它們等待輸入。這是來源觀察，歷史 RF 問題根因仍 UNKNOWN。

來源 Tcl 宣告 SSB_LBM 路徑往 `txBuildGrid.ssbIn`，再經 grid switching、OFDM_MOD、TxUpsampleIFS 往 DAC。實際 switch routing 與 deployed identity 尚未確認。此 formatter 只輸出複數元素；原 send-packet／timer 行為、完整 grid／OFDM／upsample、實體 clock／reset／CDC／timing、RF waveform 與連續傳輸尚未驗收。

## 收據

單元第一次 `results/lbm_sample_units_001` 的模擬完成但 runner 完成字串不符，正式 FAILED 保留；`lbm_sample_units_002` 修正字串後正式 PASS。整合情境與最終來源身份以 `results/lbm_samples_validation_001/RUN_INDEX.json`、`results/LBM_SAMPLES_FINAL_AUDIT_001.json` 為準，文件存在不代表驗證通過。

`lbm_samples_001` 的 RTL/C 完成但 analyzer 把 32-byte SDK HRT 封套也算進 UDP payload，正式 FAILED 保留；正確 wire payload 為封套後的 64 bytes。`lbm_samples_002` 正式 PASS，但舊收據的 C actor 分類欄位漏列新 mode；實際 actor command／terminal／SDK 與 loader mappings 另有證據，後續僅修正該 metadata predicate，execution AST 保持。詳見 `DISPATCHER_METADATA_REVIEW.json`，不改寫舊收據。

formatter 的兩向量預取會使 raw accepted prefix 最多比兩個已輸出 frame 多 64 bytes；raw prefix 與有效 output／payload TLAST 分開核對，預取不是額外已完成 frame。partial profile 的 downstream grid 支持仍 UNKNOWN。

固定145RB/QPSK 的 grid／原 IFFT／P3 FIR 獨立模型進度見 [TX_REFERENCE_CHAIN.md](TX_REFERENCE_CHAIN.md)。該階段使用兩份不同 saved canonical grids，另處理 HLS 尾端與 P3 每框 admission；它尚未與本文件的同次 SDK/HSC/MAC 執行合流，也不取代既定 TX7.2x 完整 grid 主線。
