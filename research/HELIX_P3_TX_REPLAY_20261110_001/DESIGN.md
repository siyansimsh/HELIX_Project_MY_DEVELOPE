# P3 隔離候選：完整頻域 grid 預載

此文件說明已實作控制；完整鏈路驗收結果另見最終 REPORT／FINAL_RESULT。適用範圍固定為 E2 的 12,180-word QPSK／BW_LOW grid，不宣告為所有 split／BW／frame 長度的通用替換。

## 修改位置與容量

1. `candidate/src/tx_buffer_top.v`：保留實際 `axis_data_fifo_0`，新增收集計數、完整 grid 提交、輸出計數及黏滯故障。
2. `candidate/rtl/TxUpsampleIFS_top.vhd`：新增 unexpected-empty 的停止保護與實際 FIFO read gating。正常 S3 必須由完整預載達成正確連續輸出；進入保護狀態不算修復通過。

| 位置 | 實際生成設定 | 本 frame 需求 | 決定 |
|---|---:|---:|---|
| 頻域 AXIS TX FIFO | 16,384 × 64-bit words，原 FIFO_MODE=1 | 12,180 words | 在 wrapper 收齊並核對 TLAST 後釋放 |
| upsample input FIFO | 8,192 × 65-bit words | 15,472 words | 保留容量與原啟動門檻，不在此等待整框 |

沒有修改任何 IP 的 component/model parameters，沒有新增簡化 FIFO。全部 vendor FIFO、既有 IFFT 與 FIR 模型沿用 E2 綁定來源並重新生成模擬產物。

E2 的 `packet_fragmentation` 設定為 `mss=0xffffffff`、`transfer_size=12180`，忽略單一 UDP fragment 的 TLAST，依完整傳輸計數重建輸出 TLAST。每筆來源 12 個 UDP TLAST，fragmenter 輸出只有第 12,180 個 word 的一個 TLAST。候選在這個 CDC 後的 grid 邊界預載。

## 正常資料流

- 未提交時只寫 FIFO，不對下游宣告 valid，也不接受下游 read。
- 僅在**第 12,180 次 accepted write 且 TLAST=1** 時提交 frame。
- 提交後停止接受下一框，按原下游 ready 釋放已儲存 grid；原一拍 frame 間 idle 保留。
- 第 12,180 次 accepted read／TLAST 解除提交並清零收集／釋放計數，下一框才開始收集。
- 這裡保證 Host 空檔不會穿入已提交 grid 的供料。後端各級 FIFO、連續 FIR/DAC-bound 時間由完整 S0～S3 驗證，不由容量算式代替驗收。

沒有採用 packet mode 的滿載自動釋放。AMD 說明 packet mode 在 TLAST 或 FIFO 滿時即可向下游提供資料，因此本候選直接檢查長度與完成條件。[AMD PG085](https://docs.amd.com/r/en-US/pg085-axi4stream-infrastructure/General-Options)

RF-DAC 不使用 `sXY_axis_tvalid` 暫停取樣，所以修補驗收要求 frame 內逐拍 bus／樣本節奏正確，不能只消除 valid 時的空讀。[AMD PG269 v2.6](https://docs.amd.com/r/en-US/pg269-rf-data-converter/AXI4-Stream-Related-Ports-for-RF-DACs)

## 未齊、格式錯誤與 reset

`frame_fault`／`frame_fault_code` 黏滯至 reset，故障後不接受新 word、不釋放 partial frame、不靜默重試：

| code | 條件 |
|---:|---|
| 1 | 第 12,180 word 之前出現 TLAST |
| 2 | 第 12,180 word 沒有 TLAST |
| 3 | 收到首 word 後超過總收集期限，frame 仍未提交 |
| 4 | 釋放端 TLAST 與預期長度不一致 |

總收集期限為 `COLLECT_TIMEOUT_CYCLES=1048576`，在 E2 的 4069 ps RF clock 下約 4.2666 ms。這是 bounded incomplete-frame 的錯誤處理政策，不是延遲播放、調高 FIFO 水位或用來區分 287／300／400 µs 的失敗門檻；持續送零星資料也不會重設期限。空閒且尚無 frame 時不計時。

upsample 在 SEND 看見 empty，或原 registered read request 遇上 empty，會進入 `st5_FAULT`。實際 FIFO read 為 `b1_rd_en AND NOT b0_empty AND NOT b1_fault`；舊 `b1_rd_en && empty` 仍保留在監測與驗收中，避免只是把空讀計數隱藏。故障路徑停止產生新樣本與 TLAST；這是中止保護，不宣稱為正常傳輸。

九個有限控制測試使用真實生成 FIFO／FIR，涵蓋容量、backpressure、兩框身分、錯誤 TLAST、缺資料期限、收集中 reset、釋放中 reset、unexpected-empty 停止、reset 後復原。完整六筆波形回歸仍沿原 reset／priming 順序。

## 完成事件保持分層

| 事件 | 意義 |
|---|---|
| Host source 最後一片 accepted | 模擬 Host→demux 邊界送完 |
| fragmenter TLAST／slot_processed | fragmenter 向 CDC 接受完 grid；原 completion 語義不變 |
| 最後 grid write／frame_committed | 新增完整預載完成 |
| 第一 grid read | 後端開始處理這份已提交 grid |
| 第一 FIR accepted sample／第一 DAC-bound output | 連續播放的模型起點 |
| serializer TLAST | 原上游尾標記，不能當 FIR 最後輸出 |
| 最後 DAC-bound sample | 本模擬邊界的實際輸出完成 |

沒有改 fragmenter completion bit，也沒有把它升格為 DAC 完成。原 TLAST 比最後 FIR 輸出早 37 clocks 的行為保留並另記。來源封包依原六筆來源時間及內容識別；處理鏈則以同序 grid 釋放、serializer TLAST、輸出尾端建立歸屬。若前一筆輸出跨過下一筆來源開始，處理視窗延伸至實際尾端；必須同時確認前一筆輸出結束早於下一筆 grid 釋放，否則拒絕判定。不是單靠 valid falling 切框，也不以最近時間補配或搜尋樣本偏移。

完整預載會延後起點。S3 最後一框因此需要額外觀測尾窗；正式 S3 僅將 testbench 結束從 UDP cycle 900000 改為 1000000。六個 source starts、72 個 release times、payload、gap、觸發與 reset 排程均未改，expected input/output samples 也不改。較早的尾窗不足嘗試保留為 INTERRUPTED，不列作 DUT 成敗。

## 未來實板的最小觀測訊號

優先保留同筆交易的事件與資料，不增加大型 Monitor：

1. **grid 預載／釋放**：input valid/ready/TLAST、`collect_count`、`frame_committed`、`frame_fault`／code、output valid/ready/TLAST、`release_count`、少量首尾 64-bit data。
2. **upsample 消費**：`b0_wr_en`、`b0_empty`、`b0_full`、`b1_rd_en`、`b0_rd_safe`、`b1_state`／half、`b1_fault`、FIFO output TLAST 與 data。
3. **連續輸出**：FIR input valid/ready＋I/Q、DAC-bound data/valid、trigger／last；使用同一 clock 計數器紀錄首尾事件與 empty-read 首次事件。

捕捉需能由 grid commit／首筆異常觸發，且包含未發生下游 frame 的情況。Host 的交易編號／波形 SHA 與觀測事件序號應一起保存；目前 RTL 沒有 Host 可讀的新 fault register 或唯一交易 ID，本輪不宣稱已完成實板診斷介面接入。

此候選未部署、未整板 synthesis／implementation，也未變更 e81。正式整合必須把新的延遲／故障狀態帶入原控制契約，再取得有界實板對照。
