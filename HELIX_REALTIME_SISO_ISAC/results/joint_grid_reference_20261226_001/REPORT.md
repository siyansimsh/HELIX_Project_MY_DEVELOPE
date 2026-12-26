# joint RD 的參考網格對照（2026-12-26；12/24 BOOT11 存檔，離線，不是實板）

問題：joint 的 RD 圖是不是用該 burst 自己發射的影像網格當參考？換成別的網格會怎樣？
資料只讀；兩個 session 的全部檔案在分析前後逐檔 SHA-256 相同（joint 16,132 檔、tdm 18,578 檔，見 analysis/SUMMARY.json `sessions_read_only`）。沒有發 RF、沒有上板、沒有用 sudo。

## 結論

1. **live 場次用的是自己的網格。**
   - BOOT11 joint 的 158 個 JOINT RD 紀錄（maps/JOINT_*/POLARITY.json）都符合：
     - tx_sha256 與 joint_reference 都等於該 burst 自己的發射網格（158／158）；
     - 等於 frame101 的 0 個，等於前一個 JOINT 網格的 0 個。
   - 儀表板的 OTA RD 也是同一套 005 程式（ota_live.matched_for）。若網格不是該 burst 的，就會以 `RD reference identity` 報錯停止。
   - 見 [analysis/LIVE_REFERENCE.json](analysis/LIVE_REFERENCE.json)。
2. **(b)(c) 明顯變差。**同一份 IQ 只換參考網格，直達路徑峰值與遠距離底噪的差距（139 個 burst 的中位數）：
   - (b) frame101 少 17.1 dB；
   - (c) 前一個 JOINT 網格少 10.6 dB。
   - 底噪本身不變（±0.1 dB），變差全部來自峰值下降，也就是相干增益的損失。
3. **為什麼掉這麼多，網格本身就能算出來。**
   - 錯的網格只有部分 RE 與實際發射的相同：frame101 中位數 34%，前一個 JOINT 39.8–46.2%（中位數 43.9%）。
   - 匹配濾波後，每個子載波的增益變成 g_k = Σ conj(x_ref)·x_own / Σ|x_ref|²。只用網格預測的峰值損失為 20 log10 |mean g_k|：
     - (b) 預測 −18.0 dB，實測 −17.1 dB；
     - (c) 預測 −10.9 dB，實測 −10.6 dB。
     - 逐 burst 的預測減實測都在 −1.9～0 dB 之間。
   - 前一個 JOINT 網格掉得比 frame101 少，是因為它前 4 個 OFDM 符號有 58–77% 的 RE 相同（其餘符號約 28–41%）。
     - 可能的原因是相鄰 JPEG 的 TB 開頭內容相同（檔頭），但這點未逐位元驗證。
4. **錯誤網格的誤差落在 0 Hz。**
   - 同一個 TB 在 64 個窗重播，所以錯配造成的誤差每個窗都一樣、不隨慢時間變化，只出現在 0 Hz 列：raw RD 遠距離的 0 Hz 列升高約 20 dB。
   - MTI 會去掉 0 Hz，所以儀表板的 MTI＋amp_mean 圖上看不到這條線。看得到的差別是整張圖離底噪近了 10–17 dB。
5. **burst 72（走動段）的形狀還在。**
   - 移動能量和直達路徑一起縮小，所以比值 q_b 幾乎不變：(a) −26.4、(b) −26.8、(c) −26.5 dB。
   - 不過離底噪的距離從 75.6 dB 降到 57.5 dB 與 65.2 dB。
   - 移動很弱的 burst 會先沒入底噪：q_b 中位數 (a) −52.1 dB，(b) 因底噪相對升高而變成 −48.7 dB。

## 1. 方法

- **資料：**[tdm3_ota_demo_p3_lab_20261224_P3PDUA_A2_boot11_1798117678583428954](../tdm3_ota_demo_p3_lab_20261224_P3PDUA_A2_boot11_1798117678583428954/)（joint）。
  - 64 窗收齊的 JOINT burst 有 140 個。
  - 第一個 JOINT burst（burst 2）沒有前一個網格，三種情況都不計，所以統計是 139 個。
  - 其中 4 個 CRC 失敗。RD 不依賴 CRC，因此照樣列入；PER_BURST.tsv 有逐 burst 的 CRC 欄。
  - 另外 18 個 INCOMPLETE_APERTURE 不計。
- **處理：**直接呼叫 demo_prep_005 的程式，三種情況只換 `matched` 參數：
  - `ota_live.joint_reference` 驗證 (a)；
  - `ota_live.grid_matched` 建 (a)(c) 的匹配濾波器，(b) 用 003 的 `Matched(frame101)`；
  - `ota_live.joint_channel` 做與 live 相同的檢查，每窗 tx 身分一律對照該 burst 自己的網格；
  - 003 的 `burst_product` 算出 raw 與 MTI＋amp_mean 圖。
- **(c) 的確認：**139 個 burst 前一個 JOINT 網格的 SHA 都與自己的不同，也都不是 frame101。
  - burst 72：自己 560f0305…、前一個 be0d5e5a…、frame101 1ad83112…。
- **指標**（每個 burst 都以 (a) 的直達路徑靜態功率 S_a 為 0 dB）：
  - 峰值：該情況自己直達 tap 的 0 Hz 值；
  - 遠距離：與 (a) 直達 tap 相距 100 格以上（≥287 m，室內沒有東西），代表雜訊與自干擾；
  - raw 底噪：所有 Doppler 格的中位數；
  - MTI 底噪：非零 Doppler 格的中位數；
  - 差距 = 峰值 − 底噪。
- **腳本與輸出：**
  - [scripts/grid_reference.py](scripts/grid_reference.py) → [analysis/SUMMARY.json](analysis/SUMMARY.json)、[analysis/PER_BURST.tsv](analysis/PER_BURST.tsv)、analysis/burst72_products.npz；
  - [scripts/plot_burst72.py](scripts/plot_burst72.py) → 圖；
  - [scripts/burst_counts.py](scripts/burst_counts.py) → [analysis/BURST_COUNTS.json](analysis/BURST_COUNTS.json)；
  - [scripts/live_reference_check.py](scripts/live_reference_check.py) → analysis/LIVE_REFERENCE.json。

## 2. 圖：burst 72 三種參考網格

![burst 72](analysis/figures/burst72_three_references.png)

- 上排是 raw RD（不去背景，全部 Doppler 格，距離 −8～+56 格），下排是儀表板的 MTI＋amp_mean（±8 格、±300 Hz）。
- 每排同一色階，全部以 (a) 的直達路徑功率為 0 dB。
- burst 72：64 窗收齊、CRC PASS，q_b −26.4 dB（session 中位數 −52.1 dB）。

## 3. 表：直達路徑峰值、遠距離底噪、差距

所有 burst（139 個；單位 dB re S_a，各欄為中位數）：

| 參考網格 | burst 數 | 峰值 | raw 遠距離底噪 | raw 差距 | MTI 遠距離底噪 | MTI 差距 | 差距相對 (a)：中位數〔範圍〕 |
|---|---|---|---|---|---|---|---|
| (a) 自己的網格 | 139 | 0.0 | −74.8 | 74.8 | −74.9 | 74.9 | — |
| (b) frame101 | 139 | −17.1 | −74.9 | 58.0 | −75.0 | 58.1 | −17.1〔−18.7，−13.4〕 |
| (c) 前一個 JOINT | 139 | −10.6 | −74.9 | 64.1 | −74.9 | 64.2 | −10.6〔−12.8，−9.1〕 |

- 直達 tap 與 (a) 相同的 burst 數：(b) 137／139，(c) 139／139。
- raw 遠距離 0 Hz 列：(a) −64.9、(b) −44.7、(c) −45.3 dB；非零 Doppler 列三者都在 −74.9～−75.0 dB。
- MTI 遠距離底噪相對 (a) 的逐 burst 差異：(b) −0.43～+0.27 dB，(c) −0.38～+0.40 dB。

burst 72：

| 參考網格 | 峰值 | raw 遠距離底噪 | raw 差距 | MTI 遠距離底噪 | MTI 差距 | q_b |
|---|---|---|---|---|---|---|
| (a) | 0.0 | −75.5 | 75.5 | −75.6 | 75.6 | −26.4 |
| (b) | −18.1 | −75.5 | 57.4 | −75.6 | 57.5 | −26.8 |
| (c) | −10.5 | −75.6 | 65.1 | −75.8 | 65.2 | −26.5 |

## 4. 表：BOOT11 joint 與 tdm 的 burst 數、slot 數、CRC

由 RF_RESERVATIONS.tsv（角色、copies）、p3_run/Burst_N（BURST.json、WINDOWS.json）與 events 重新計算，TDM_RECEIPT／USAGE 只用來核對。

| 場次 | burst 類別 | 預留數 | 每 burst slot | slot 合計 | 收齊 burst（窗數＝slot） | 事件數 | CRC 通過 | CRC 失敗 | 未解碼 |
|---|---|---|---|---|---|---|---|---|---|
| joint | JOINT（影像＋RD） | 158 | 64 | 10,112 | 140 | 158 | 154 | 4 | 0 |
| joint | SENSE（備援 frame101） | 1 | 64 | 64 | 1 | 1 | — | — | — |
| tdm | SENSE（frame101） | 168 | 64 | 10,752 | 152 | 168 | — | — | — |
| tdm | COMM（影像） | 168 | 2 | 336 | 166 | 167 | 160 | 6 | 1 |

- **grid 合計**與 USAGE 相同：joint 10,176，tdm 11,088。RF_RESERVATIONS 的累計 grids 欄逐列相加也相符。
- **CRC 通過的內容核對：**
  - JOINT 154／154 的 rx_tb_sha 等於 expected_tb_sha256；
  - COMM 160／160 解出的 JPEG SHA 等於送出的 JPEG SHA。
- **沒收齊的 burst**（收到的窗數）：
  - joint JOINT：63 窗 10、62 窗 4、61 窗 2、56 窗 1、38 窗 1；
  - tdm SENSE：63 窗 11、62 窗 3、60 窗 1、54 窗 1；
  - tdm COMM：一個 0 窗（burst 186，EMPTY_BURST，未解碼）。
- **tdm COMM burst 336：**有預留，但沒有 BURST.json 也沒有事件。END.json 的 completed_jobs 是 335，表示場次在 SECONDS_LIMIT 結束時這一個沒有完成；有沒有實際發射無法從這些檔案判斷。
- **空資料夾：**p3_run 另有 Burst_160（joint）與 Burst_337–352（tdm）。它們只有空的 raw／transport 子目錄，沒有預留，不是 burst。

## 5. 未解決與觀察

- 只比較了三種參考網格。沒有測試「頻偏或時間對不準的自己網格」這類情況。
- (c) 前 4 個符號 RE 相同比例較高的原因（JPEG 檔頭相同）是推測，未逐位元驗證。
- 觀察，未分析：burst 72 的 raw RD 在 +837.6 Hz（Doppler +27 格）那一列，遠距離中位數為 (a) −61.0、(b) −66.5、(c) −71.1 dB re S_a；鏡像列與其他列約 −76 dB。這條 spur 的位準會隨參考網格改變，但與直達路徑的損失不成比例。
- 全部是 12/24 存檔的離線計算，不是新的實板結果。
