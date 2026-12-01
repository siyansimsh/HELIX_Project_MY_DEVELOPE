# Camera goodput 預算（原規格第四節）

對象是連續上傳不同 JPEG 的 U2。P3P 的同框 replay 只重送同一個 TB，無法增加新影像的 goodput。固定 PHY 是 1740×14、單層 QPSK、目標 LDPC 490/1024；canonical nrTBS 為 21,504 bits，每個 grid 承載一個 2,688 B TB，分三個 LDPC code blocks。碼率、RE 配置及 TBS 量化已反映於該 TBS，再乘一次 490/1024 會重複折減。[PHY plan](../results/camera_encode_001/plan/plan.json)

每個 TB 減掉 64 B P0 header 與 80 B JPEG fragment header，最多承載 **2,544 B 不重複的 JPEG 資料**。大小 J 的完整影格需 g=ceil(J/2544) 個 grid。每秒送 R 個獨立 grid 時，理想上限為 R/g fps；指定 F fps，單張最多 2544×floor(R/F) B，且須符合剩餘 session 預算。此模型假設無 CRC 遺失、無重傳且 encoder、decoder 能跟上；有損時應直接以收到的完整 JPEG bytes 和影格數除以牆鐘時間。

| S2 前情境（假設單 grid 週期） | JPEG payload 上限 | 4 KiB／張（2 TB） | 8 KiB／張（4 TB） | 16 KiB／張（7 TB） | 10 fps 可用單張大小 |
|---|---:|---:|---:|---:|---:|
| 20 grid/s（50 ms） | 50,880 B/s | 10 fps | 5 fps | 2.86 fps | 5,088 B |
| 40 grid/s（25 ms） | 101,760 B/s | 20 fps | 10 fps | 5.71 fps | 10,176 B |
| 100 grid/s（10 ms） | 254,400 B/s | 50 fps | 25 fps | 14.29 fps | 25,440 B |

**估計依據與限制。** 11/12 的單筆歷史 Host TX start 到 RX complete 是 1.413 ms，未含完整 session 迴圈。這次 33-grid localhost shim 約 5.88 ms/grid，無 RF 或板端命令延遲。表中取 10／25／50 ms 作排程敏感度分析，尚無實際 S2 或 camera 可持續 fps。離線 U2 的 3,847 B／645 B fixture 分別用了 2／1 TB，兩筆 encoder 的 Host job-to-verified 約 5,125 ms／162 ms，包含第一筆暖機；樣本不足以外推穩態。MATLAB、CRC／組框、瀏覽器丟幀與顯示時間都可能先限制實際 fps。[歷史單筆 transport](../../results/operator_campaigns/HELIX_MP4_QPSK_THREE_CHUNK_PSS_LIVE_001/P3ISAC_0ff74e442ffe_A10_R1_C0/engine/transport/Packet_0_transport.json) · [離線 camera](../results/p3_camera_test_001/final_result.json)

**12 TB 是整個 session 的總容量。** 一張 JPEG 上限 30,528 B；4／8／16 KiB 的影格每次 session 最多完整傳 6／3／1 張，32 KiB 需 13 TB，預設無法入列。即使每張只用 1 TB，也只傳 12 張。若持續以 40 grid/s 供應資料，12 TB 的理想消耗時間為 0.30 s。它限制展示持續時間及單張大小；單張的延遲還要另量 encoder／decoder。

建議先在 S2 取得 R，再依目標 fps 用實際 JPEG 大小分布的 p95 設定解析度與壓縮品質，留出掉格與處理餘裕。啟用長 session 時，以目標秒數×每秒影格×每張所需 TB 設總預算，將總額和 2-slot in-flight credit 分開；保留 encoder、decoder、磁碟及記錄佇列的有界回收。例如 8 KiB、10 fps、60 s 需 2,400 TB 與 600 張，單 TX＋RX grid 原檔約 468 MB。在調大總額前先量暖機後的編／解碼延遲、drop 與完成顯示的 fps。

離線工具與 [情境收據](../results/p3_camera_goodput_001/BUDGET.json) 已以真正的 packer 驗證 11 個大小與邊界；收據 SHA-256 `8ec1e66b7737e38a387799ed454ae4050ceee6fe8021af421e40033c6cdae4fb`。上板後可用 `$PY scripts/p3-camera-budget --s2 "$L/S2" --output "$L/S2_camera_budget.json"` 代入完成的 30-grid 實體 S2；輸出的 camera fps 仍是傳輸預算。
