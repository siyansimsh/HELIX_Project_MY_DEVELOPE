# P3 固定模式、事件與停止契約

本候選：`HELIX_P3_GRID_PRELOAD_E81_001`。本檔描述隔離候選的設計與已建立的控制介面；最終建置資格以 `FINAL_RESULT.json` 為準。沒有板卡、JTAG、SD、RF 操作授權。

## 來源與固定模式

整板以 e81 `linked_fixed_ofdm.dcp` 為基底，只替換 `design_1_i/tx_blocks/tx_buffer_top_0` 與 `design_1_i/tx_blocks/TxUpsampleIFS_5G_IP_0`。保留各 leaf 的 `U0` 邊界，使既有 `vt_single_sync` 約束維持原作用位置。原始 BOOT SHA 為 `e81b2d74806917406c11ce3c1ce6aeafae9410b5c43582d000025cba89ecb902`。

支援範圍固定 TX7.2x→RX7.2x、BW_LOW、QPSK、n_re=145、490/1024、exact 4.900 GHz、每框 12,180 個 64-bit words。這是候選的使用契約；RTL 不會從任意頻域 I/Q 自動辨識調變。Host 檢查 sealed profile、波形身分、OFDM 與 switch readback，成功後才寫 arm key；RTL 另檢查 BW=1、IFS timer=0、完整長度與 TLAST。其他 split、BW、調變或長度均沒有資格。

TX switch：MI2←SI0（buffer→OFDM），MI3←SI3（OFDM→upsample），其他 MI disabled。既有 SSB load 走 DMA→SSB_LBM，並未經過此 12,180-word buffer；split4 也繞過 txBuildGrid。priming 與 measured 均是含同步內容的 97,440-byte 完整 grid，不將另一路 SSB upload 當成完整 grid。

## 預載與 trigger

原 AXIS FIFO 深度 16,384 words；完整 12,180 words 收齊、最後 TLAST 合格才 commit。第一個 downstream accepted word 產生 release。收集期限維持離線候選 1,048,576 個 RF clocks，從第一筆開始計算。未齊、提早／缺少 TLAST 均不能成功釋放。

upsample FIFO 維持實際 8,192 words，沒有錯誤地等待 15,472 words 全框。沿用已通過的 pending trigger 與空讀保護。原 OFDM triggerIn=1，upsample triggerIn=validIn；新 arm／事件連線不改 trigger 路由與波形。

## 控制暫存器

| 位址 | 用途 | 操作與副作用 |
|---|---|---|
| `0xB000C000` | 原 IFS timer | 固定 0；本候選不改原寫入方式 |
| `0xB000C004` | 原 BW | 固定 1（LOW） |
| `0xB000C008` | 原未使用 R3，現在為 P3 arm key | 僅 0（disarm）或 `0x50330001`；寫後讀回核對 |
| `0xB000C00C` | P3 coherent status | 唯讀、非 clear-on-read，跨時鐘使用 XPM handshake |

`0xD3` 只是介面版本識別，**不是 BOOT 身分證明**。BOOT、BIT、LTX 仍依實際檔案 SHA 與現場 session 綁定。禁止用 `0xB000D030` 作 BOOT 身分 gate。

| status bits | 欄位 |
|---|---|
| 31:24 | `0xD3` |
| 23:21 | frame_fault_code：1 early TLAST、2 missing TLAST、3 collection deadline、4 output TLAST/count mismatch |
| 20 | upsample starvation，sticky |
| 19 | active frame 中 mode／arm 失效，sticky |
| 18 | CP 長度／TLAST、事件次序、輸出長度／空洞／ready 等 protocol fault，sticky |
| 17 | busy：收集中、尚未完成或輸出中 |
| 16 | permit |
| 15:12 | commit count |
| 11:8 | release count |
| 7:4 | output-start count |
| 3:0 | qualified output-complete count |

計數器是 4-bit。Host 每個 acquisition process 只允許 priming／measured 兩筆，拒絕 reset、跳號、串框、第三筆，故不依賴 wrap-around 判讀。讀取保存原始 32-bit 回覆、階段與 monotonic time；讀回遺失直接停止，不重讀後冒充第一次結果。

## 完成事件不是 fragmenter completion

fragmenter completion 保留原語義：前段搬運接受完成。封存 `TIMING.csv` 顯示它比最後 DAC-bound 模型輸出早約 0.542 ms。

新的 output-complete 必須同時滿足：CP 輸入 15,472 個雙樣本 words，最後一筆才有 TLAST；輸出連續 123,776 個 64-bit beats（247,552 complex samples）；frame 內沒有 valid 空洞；ready 沒有失效；尾端再觀察一拍沒有額外 valid；沒有 frame_fault／starvation／protocol／mode fault。計數對應 RFDC AXIS 輸入邊界，不宣稱類比 RF 已停止輻射或 RFDC 內部延遲為零。

原 upsample 輸出 TLAST 在本固定模式比最後 FIR 輸出早 37 個 RF clocks；這個位置與封存 golden 相同。本候選不以該 TLAST 單獨宣告完成，新增事件等到完整 123,776 beats 與尾端確認才成立。

Host 順序：

1. 原 preflight/config/SSB/RFDC baseline。
2. 驗證 profile、switch 與 OFDM 設定；disarm readback；等待 coherent counters=0、idle、permit=0；arm readback；等待 permit=1、counters=0。
3. 原 priming transmit；原 fragmenter 0→1 barrier；**另等 priming output-complete**；才 enableRX。
4. 原 measured transmit 與 receive/preserve；正常、DATA timeout、receive 例外都在 cleanup 前檢查 measured output-complete。
5. 原 RFDC 保存與 cleanup。原 12 個 data datagrams 熱路徑不新增讀取、列印或等待。

狀態輪詢有 25 ms 截止時間、100 µs 的讀取間 pacing；是等待明確事件，有效性不依賴固定 sleep。控制讀取本身沿用既有有限 timeout。完整 grid 預載收集期限約 4.267 ms；RF 輸出約 0.504 ms。Host deadline 只作失敗停止上限，不作正常完成證據。

## 故障停止與復原

`frame_fault`、starvation、protocol/mode fault、讀回異常、保存失敗或完成 deadline 一律為 **P3 campaign fatal stop**。保留第一個錯誤與原始回覆；不得把它列成普通 DATA timeout 後傳下一塊。純 DATA timeout 只有在 output-complete 合格、無 P3/control/save fault 時，才可保留原通訊分類。

Host adapter 保存 `P3_STOP.json`；後續 launcher 必須以此停止整份 campaign，不能建立下一個 child acquisition。此次交付的是已編譯的 adapter 與測試，不是可直接用原 E1 授權檔操作新 BOOT 的 live CLI。

此處「停止」指停止後續 Host TX／新 frame，不宣稱 RF-DAC 已類比靜音。RFDC 不以 tvalid 暫停取樣，故障時的無效輸出不能解讀為 RF 能量為零。重新接線前仍需另行授權並採用已核對的板卡停止方式。

soft TX reset 同時清除 buffer／upsample fault 與事件計數；不新增 RFDC reset 或 DSA 操作。e81 ELF 的 initPlatform 確實脈衝 GPIO78 TX reset；triggerTX、enableRX／disableRX 不脈衝 TX reset。CDC handshake 不隨 TX soft reset 中止，可能先送出舊 snapshot，再送出 reset snapshot，所以重新 arm 前必須看見 disarmed zero baseline。

故障當次只停止並保存，不自動 reset／重試／繼續。後續復原需另一次明確授權：確認 TX 已停、結束故障 campaign，使用原 initPlatform 的協調 TX reset（或經授權的整板重新上電），建立新的 campaign／session，重新驗證 BOOT 與 zero baseline。既有故障 campaign 永不重用。
