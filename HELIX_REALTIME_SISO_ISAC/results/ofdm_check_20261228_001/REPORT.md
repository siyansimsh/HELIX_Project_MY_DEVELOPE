# OFDM 波形驗證：A02_RX8_FIRST_LIVE_001（2026-10-15 擷取，2026-12-28／29 離線分析）

**這是線纜（conducted）接收，由板子自己的 RFDC ADC 擷取；不是空中傳輸，也不是獨立儀器量測。**
只讀既有擷取檔與發射網格，沒有發 RF、沒有上板、沒有用 sudo，原始檔案都沒有改。

## 1. 條件

| 項目 | 內容 |
|---|---|
| 擷取 | run `A02_RX8_FIRST_LIVE_001`，2026-10-15 01:16:57–58（Asia/Taipei），campaign `HELIX_BATCH_A_A02_RX8_FIRST_LIVE_001` |
| 原始檔 | `results/operator_campaigns/HELIX_BATCH_A_A02_RX8_HOST_INTEGRATION_001/A02_RX8_FIRST_LIVE_001/engine/raw/Packet_0.bin`，123,776 bytes；SHA-256 `de275508…dbad`，與 POSTRUN_REPORT.md 的 Raw SHA 及 postrun/ORIGINAL_RUN_CHECKSUMS.sha256 相符 |
| 格式 | LE int16 `I0 I1 Q0 Q1`（Q15），61.44 MS/s，30,944 個複數樣本（503.6 µs） |
| 波形 | exact 4.900 GHz、BW_LOW、SCS 30 kHz、1740 子載波（52.2 MHz）、QPSK n145 490/1024；TX 7.2x → RX8 |
| 發射網格 | `matlab/TX_data_BW_LOW_4P9/QPSK/N_RE_145_RATE_490/slotFR2_CH1_7.2x_TX1.txt`；SHA-256 `fa1fe8b1…c42c`，等於該次 engine/manifest.json 的 `actual_tx_sha256` |
| 板子 | BOOT `94f36a5a…`（10 月 successor build，不是現行 P3 基線 867e2b05） |
| 接線 | conducted 線纜，**標稱總衰減 30 dB**。執行時的紀錄（POSTRUN_REPORT、manifest）寫 20 dB；依操作者 10/15 事後補註 ATTENUATION_CORRECTION_20261015.md，實際是以 30 dB 衰減器取代 20 dB。RX 接點沒有功率實測 |
| 接收 | 板子自己的 ADC（RFDC 3932.16 MS/s，數位降頻到 61.44 MS/s）；平均功率 −43.9 dBFS（RX8_VISIBILITY.json）。沒有獨立儀器、沒有 RF 功率校準 |
| 不包含 | 該次沒有啟用 TB decoder，所以沒有 CRC／BER；本分析不做 RF／ADC 全鏈資格認定 |

## 2. 方法

1. **核對與重跑**：先核對兩個輸入檔的 SHA-256，再用 `source/ofdm_check.py`（自 `~/ofdm_check/` 逐 byte 複製）重跑。
2. **網格解析**：發射網格每行一個整數，每 4 個一組為 `I0 I1 Q0 Q1`（Q14，16384＝1.0），讀法依 `matlab/generate_bw_low_full_slot_stimulus.m` 第 48–52 行；排成 14 個符號 × 1740 個子載波，子載波索引在前。
   - 注意：這個檔案若誤當成 I／Q 交錯讀取，PT-RS 與空格的位置都會錯。本分析一開始這樣讀錯過，已改正；歸檔的輸出全部用正確讀法。
3. **符號對位**：把每個接收符號的 FFT 與網格逐符號、逐 bin 位移做相關。結果 14 個接收符號都對到同編號的發射符號，bin 位移 0。
4. **PT-RS 檢驗**：
   - 統計網格各子載波跨符號是否同值，依 k mod 24 分組；
   - 用網格合成時域波形（IFFT＋144 點 CP），比較它與接收波形的自相關；
   - 置換測試：只把 PT-RS 梳換成隨機 QPSK，或反過來只保留 PT-RS、其餘換成隨機。
5. **空格檢驗**：網格中值為 0 的 RE 就是空格。用原腳本相同的盲估等化產生星座點，看中心那團點是否就是這些空格，再排除空格重算 EVM。
6. **交叉檢查**：用已知網格估通道（先移除相位斜率，再在 61 個子載波內平均），算資料輔助 EVM。

腳本是 `scripts/ofdm_grid_check.py`（輸出 analysis/RESULTS.json）與 `scripts/make_paper_figure.py`（輸出 figures/）。前者會斷言原本三個數字與步驟 3、4 的結果；SHA 或數字不符就失敗。

## 3. 結果

### 3.1 原數字重現

| 項目 | 原圖／原輸出 | 重跑 |
|---|---|---|
| 自相關峰 | 2048 點（33.33 µs，30 kHz） | 2048 點 |
| 找到的 CP | 14 | 14 |
| 盲估 QPSK EVM | 13.1 % | 13.05 % |

重跑產生的圖與原圖逐 byte 相同（SHA-256 `1154286f…33ca`），stdout 見 `rerun/ofdm_check_stdout.txt`。

### 3.2 每 1.39 µs 一根的小峰：來自 PT-RS

- **網格內容**：k mod 24＝0 的子載波，任兩個符號同值的比例是 0.93；其他 23 個餘數都在 0.24 左右，與隨機 QPSK 相同。
  - 這樣的子載波在 10 個一般符號各有 73 個；符號 8–11 只有 62–64 個，因為 SSB 區塊（SC 744–995）蓋掉一部分。合計 981 個 RE。
  - 參考設定（`slotFR2_CH1_NRE145.mat`，經 `nrPDSCHPTRSIndices` 計算，見 fresh016 的 test_rx73_fixture.m 第 18 行）有 905 個 PT-RS RE。
  - 多出的約 73 個相當於一個符號的量。這與 NR 中 PT-RS 取同子載波 DM-RS 值的規則一致，推測是同子載波上的 DM-RS；但本分析沒有逐一確認。
- **小峰位置**：接收端偵測到的小峰在 1851、1936、2021、2107、2192、2363 點，正好是 (N＋CP) − m·N/24，m＝4…−2。
  - N/24＝85.33 點＝1.389 µs，就是每 24 個子載波一根梳的時域週期。
  - 小峰以符號長 2192 點為基準排列，而不是以 0 點為基準，表示這個成分在每個 OFDM 符號裡都相同，不是自由運轉的干擾。
- **合成波形**：用網格合成的波形，在同一組延遲出現小峰，最大值 0.039；接收端是 0.037。
- **置換測試**：

  | 合成條件 | 最大旁峰 | 旁峰數 |
  |---|---|---|
  | 原網格 | 0.039 | 19 |
  | 只把 PT-RS 梳換成隨機 | 0.020（雜訊水準） | 0 |
  | 保留 PT-RS、其餘全部換成隨機 | 0.039 | 18 |

**結論**：小峰來自每 24 個子載波一個、每個符號都相同的 PT-RS。
頻譜上 +15.2 MHz 那根單音（visibility 收據記錄的 0.247 cycles/sample）只會在自相關裡造成正弦起伏，不會形成等距尖峰，與這些小峰無關。

### 3.3 星座圖中心那團點：就是網格裡的空格

- 網格共有 178 個空格，全部在符號 8–11、子載波 744–995（252 個子載波的 SSB 區塊）內。各符號的數量是 125／12／29／12，即 PSS、SSS 兩側等處的零值 RE。
- 盲估星座點中：

  | 半徑門檻 | 點數 | 其中是空格 |
  |---|---|---|
  | \|r\| < 0.2 | 128 | 127 |
  | \|r\| < 0.35 | 160 | 159 |
  | \|r\| < 0.5 | 176 | 170 |

  非空格 RE 的 0.1 百分位半徑是 0.716，中心那團點的中位數半徑是 0.133。
- 178 個空格中有 19 個落在 0.35 以外，最遠到 1.59。推測原因是盲估流程以 61 個子載波的平均功率做振幅正規化，在連續空格附近會把雜訊放大；這點沒有另外驗證。

**結論**：中心那團點就是網格的空格，不是解調錯誤。

### 3.4 排除空格後的誤差

| 指標 | RE 數 | EVM |
|---|---|---|
| 盲估，全部 RE（原數字） | 24,360 | 13.05 % |
| **盲估，排除空格** | 24,182 | **10.81 %** |
| 盲估，再排除 PSS／SSS（只算 QPSK） | 23,928 | 10.77 % |
| 資料輔助（已知網格估通道），QPSK RE | 23,928 | 11.55 % |

- **PSS／SSS 對盲估幾乎沒有影響**：PSS／SSS 是 BPSK，但盲估的 4 次方相位會把它們轉 45°，落到 QPSK 的兩個對角上。
- **資料輔助 EVM 比盲估高 0.7–0.8 個百分點**：資料輔助的硬判決錯 17 個 QPSK RE（0.07 %），全部落在 +15.2 MHz 單音附近 30 個子載波內；盲估只量到最近的星座點，不會把這類錯誤算進去。
- **盲估流程不能直接拿來判決**：符號 8 和 10 的盲估相位，在 SSB 區塊兩側差了一個象限（90°）。這是 4 次方相位追蹤經過連續空格時的跳動，不影響 EVM。
- **逐符號 EVM**：盲估、排除空格後在 9.9–12.6 % 之間，最高的是符號 8（PSS 符號）。

## 4. 圖

- `figures/ofdm_check_paper.png`（300 dpi）、`figures/ofdm_check_paper.pdf`：論文用，英文標題、放大字級，不含檔名與 SHA。四個子圖如下：
  - (a) 接收頻譜；
  - (b) 自相關，放大 26–41 µs，標出 PT-RS 預測的小峰位置；
  - (c) CP 相關，14 個符號；
  - (d) 盲估星座，空格另外上色，EVM 10.8 % 為排除空格後的值。
- `source/ofdm_check.png`：原圖。

圖說建議註明：conducted, 30 dB nominal attenuation, captured by the board's own ADC; not over-the-air, not an independent instrument.

## 5. 檔案

| 路徑 | 內容 |
|---|---|
| `source/ofdm_check.py`、`source/ofdm_check.png`、`source/SOURCE_SHA256.txt` | 自 `~/ofdm_check/` 逐 byte 複製（SHA `2069fffb…5eca`、`1154286f…33ca`） |
| `rerun/ofdm_check_stdout.txt`、`rerun/ofdm_grid_check_stdout.txt` | 重跑輸出；`rerun/ofdm_check_rerun.png` 與原圖相同，沒有 commit |
| `scripts/ofdm_grid_check.py`、`scripts/make_paper_figure.py` | 本次分析與畫圖 |
| `analysis/RESULTS.json` | 全部數字 |
| `analysis/arrays.npz` | 中間陣列（約 790 KB，可由 ofdm_grid_check.py 重建），沒有 commit |
| `figures/` | 論文圖 |

重跑指令（repo 根目錄，輸出目錄必須是新的）：

```
/home/lab609/.venv/bin/python3 -I -B HELIX_REALTIME_SISO_ISAC/results/ofdm_check_20261228_001/scripts/ofdm_grid_check.py <新目錄>/analysis
/home/lab609/.venv/bin/python3 -I -B HELIX_REALTIME_SISO_ISAC/results/ofdm_check_20261228_001/scripts/make_paper_figure.py <新目錄>/analysis <新目錄>/figures
```
