# 12/07 實機存檔的 full-grid Range–Doppler 與 COMM 感測比較

**CONDUCTED_STATIC | SAVED_RF | REPLAY**　兩種估計在 34/34 個 SENSE burst 找到相同 range bin，Doppler 峰值全部為 0 Hz。BOOT04 長場改用 full-grid 後，range 底改善 **16.55 dB**，遠離主峰的 Doppler 背景改善 **15.86 dB**，直接路徑所在 bin 的 Doppler 底只改善 **0.04 dB**。32/32 個 COMM burst 的 w0 與自己的 w1 有相同峰位，可以提供單窗感測觀測。跨 burst 的距離對齊與相位連續性須分開驗證。[逐 burst 數值](products/SENSE.tsv) · [查核收據](REVIEW.json)

## 資料與重算方式

| 開機與場次 | SENSE | COMM | 對應存檔 |
|---|---:|---:|---|
| P3PDUA BOOT01 S4 | 1 × 16 | — | [BOOT_GATE/S4](../p3_lab_20261207_P3PDUA_boot1/BOOT_GATE/S4/p3_run/P3_SESSION_RECEIPT.json) |
| P3PDUA BOOT01 S5 | 1 × 64 | — | [S5](../p3_lab_20261207_P3PDUA_boot1/S5/p3_run/P3_SESSION_RECEIPT.json) |
| P3PDUA BOOT04，V2.3 短場 230634 | 2 × 16 | 2 × 2 | [tdm23_20261207_230634](../tdm23_20261207_230634/TDM_RECEIPT.json) |
| P3PDUA BOOT04，V2.3 長場 230824 | 30 × 16 | 30 × 2 | [tdm23_20261207_230824](../tdm23_20261207_230824/TDM_RECEIPT.json) |

共 656 份 97,440 B 實收 IQ，含 592 個 SENSE 窗與 64 個 COMM 窗。映像 SHA-256 為 `af817d3bc61ef75b37d3619ee2a5a03fe25e57a03d37dee6b33bc57b272ef4cb`。SENSE 均為 frame101 `1ad8311218a3e8c30b6138b7d371e2b2e12d48ff130a6a088a7b087e08afa5a2`。32 個 COMM burst 分別綁定各自 encoder job、chunk、TX waveform 和收據。逐窗核對 raw SHA、索引／offset、seq、RF tick、lost=0，所有 burst 內間隔均為 123,776 ticks。實板 IQ 的 seq 來自獨立 FIFO，沿用原始收據的順序配對層級。各場獨立處理。[逐窗完整 SHA、位置與收據](products/INPUTS.tsv) · [來源驗證程式](evidence.py)

- **共同尺度。** 以實際 wire 順序 I0/I1/Q0/Q1 還原 1,740 × 14 的複數 grid，TX 除 16,384，RX 除 1,024。頻率軸使用與 demo 相同的 1,740 點 Hann。兩條路徑各除以自身有效 Hann 權重總和，使單位平坦通道的峰值均為 1。下表的絕對強度用 dB re unit channel。全程保留複數相位及原始 range bin，沒有逐窗移峰、極性或共同相位補償。[運算](analyze.py) · [既有 demo 定義](../demo_prep_001/polarity.py)
- **DMRS。** 每窗使用零起算 symbol 2 的 580 個實際 pilot，子載波餘數為 0 或 1（mod 6）。在這些位置計算 Y/X，填入長度 1,740 的稀疏陣列後 IFFT。依 demo 原本的對峰、歸一化及 float32 輸出規則重算，32/32 份保存的 TDM RD 陣列逐 byte 相同。BOOT01 S4/S5 以各自的 Grid、時戳和 polarity 收據交叉核對。[原 RD 回算結果](products/DMRS_BASELINE.tsv) · [座標定義](../../src/helix_isac/sensing/p3p_replay.py)
- **Full-grid。** 33 份不同 TX 均有 24,360 個 RE，其中 178 個 X=0，實用 **24,182** 個。每個子載波有 10–14 個非零符號。只在有效 RE 做 Y/X，先沿 symbol 取複數平均，再乘同一個 Hann 並 IFFT。每個 RF 窗最後得到一個 range profile。此做法假設通道在一個 grid 內足夠穩定，14 個 symbol 也可有不同的有效觀測時間。
- **共同的 slow-time。** 每個 burst 依完整 RF tick 使用同一個長度 N 的 Hamming 後做 FFT，除以 Hamming 總和。原始窗和 w0 均納入。獨立檢查另以已知 delay bin 31、Doppler bin +3 的合成通道核對兩條運算路徑，並用直接複數 DFT 對實收資料檢查 1,748 個延遲值，最大誤差為 1.54 × 10⁻¹⁴ 以下。[獨立驗證](verify.py) · [收據](REVIEW.json)

## 1. SENSE 的峰值、旁瓣與噪底

Range profile 採各窗延遲功率的 Hamming² 加權平均，等價於沿 Doppler 積分後採共同尺度。主峰以搜尋決定。以循環距離排除主峰 ±2 bins 後，剩餘功率中位數為 range 底，最強剩餘 bin 用於計算正值 PSLR。保留實體多徑和 DMRS 梳狀副峰。Doppler 在 DC 兩側各排除 2 bins 後，分別計算直接路徑的單一 range 切面功率中位數，以及同時避開 range 主瓣的二維背景中位數。這些量描述本次量測的頻譜背景，沒有經接頭功率校正。[逐 burst 定義及結果](products/SENSE.tsv)

**各方法的數值。** 表中各格為 DMRS → full-grid。短場及長場分別取 2、30 個 burst 的中位數。峰位範圍列的是未平移的整數 bin。

| 場次 | 峰位 bin | 峰值 dB | Range 底 dB | PSLR dB | 直接路徑 Doppler 底 dB | 遠離主峰 Doppler 底 dB |
|---|---|---:|---:|---:|---:|---:|
| BOOT01 S4 | 7 → 7 | −1.30 → −1.30 | −54.39 → −71.08 | 1.25 → 29.88 | −49.09 → −53.92 | −67.55 → −83.67 |
| BOOT01 S5 | 6 → 6 | −1.62 → −1.61 | −54.95 → −71.64 | 1.25 → 35.32 | −59.81 → −64.70 | −74.71 → −90.79 |
| BOOT04 短場 | 7 → 7 | −4.66 → −4.66 | −53.97 → −70.40 | 1.24 → 32.46 | −58.27 → −58.62 | −66.95 → −82.83 |
| BOOT04 長場 | 1–8，逐 burst 一致 | −4.62 → −4.60 | −54.25 → −70.75 | 1.24 → 32.21 | −58.40 → −58.70 | −67.38 → −83.16 |

**成對改善量。** 每個 burst 先算差再取中位數，因此可能與上表兩欄中位數相減略有差異。

| 場次 | Range 底下降 | PSLR 增加 | 直接路徑 Doppler 底下降 | 遠離主峰 Doppler 底下降 | 相鄰穩態窗差分背景下降 |
|---|---:|---:|---:|---:|---:|
| BOOT01 S4 | 16.70 dB | 28.63 dB | 4.83 dB | 16.12 dB | 16.15 dB |
| BOOT01 S5 | 16.69 dB | 34.07 dB | 4.89 dB | 16.08 dB | 15.85 dB |
| BOOT04 短場 | 16.43 dB | 31.21 dB | 0.35 dB | 15.88 dB | 15.56 dB |
| BOOT04 長場 | 16.55 dB | 30.97 dB | 0.04 dB | 15.86 dB | 15.72 dB |

名義處理增益為 `10 log10(24,360 / 580) = 16.23 dB`，扣去零 RE 的計數比為 **16.20 dB**。再依每個有效 RE 的實際 X、每載波有效符號數及歸一化 Hann 權重，令單位獨立白雜訊的輸出變異數為 `sum |weight / X|²`，兩路變異數比給出 **16.14 dB**。長場 range 底逐對改善 16.21–16.85 dB，遠離主峰的 Doppler 背景改善 15.57–16.23 dB。相鄰穩態窗取複數差後除 √2 的結果也接近此值。殘留通道變化仍會進入差分。[逐 TX 理論與實測分布](products/SUMMARY.json)

34 個 burst 的 DMRS 最強旁瓣均在主峰的 **±290 bins**。每六載波中相鄰兩個 pilot 的梳狀配置在 1,740/6=290 處有強副峰，單一整數延遲的理想幅度比約為 cos(π/6)，即 −1.25 dB。full-grid 的主要優勢是解除這個距離模糊，峰值幅度在兩法間最多只差 0.023 dB。BOOT04 長場直接路徑的 Doppler 底改善範圍為 **−2.06 至 +3.67 dB**。強靜態回波的跨窗起伏與有限窗頻譜洩漏也進入該切面，現有資料無法把各自占比拆出。[S5 range 與 RD 圖](products/01_s5_aperture.png) · [34 個 burst 的改善量](products/02_sense_gain.png)

## 2. COMM 的 w0 能否作為感測觀測

**在這兩場 BOOT04 的靜態 conducted 資料中，可以。** 同一 COMM burst 內，兩法都在 32/32 對觀察到相同的 w0/w1 range 峰位。在 w1 的峰值 bin 比較，DMRS 的 w0/w1 絕對相位差中位數 0.118°、最大 0.417°，絕對峰值強度差中位數 0.018 dB、最大 0.063 dB。Full-grid 分別為 **0.019°／0.066°** 及 **0.004／0.044 dB**。w0 的全格 EVM 中位數 6.77%（6.19–8.38%），w1 為 6.80%（6.33–8.11%）。這些數值支持保留 w0 作單窗 range／CFR，其他開機或 OTA 要另外量測。[逐窗比較](products/COMM.tsv) · [複數 range profiles](products/COMM_PROFILES.npz)

對鄰近 SENSE 的比較以**實際先後順序**選窗。每個 COMM w0、w1 都對前一個 SENSE w15，另對後一個 SENSE w0 與 w1。兩場最末 COMM 各缺後向參考，合計有 32 個前向、30 個後向參考。強度比較各自峰值。相位比較在同一個 SENSE 峰值 bin，雙方在該 bin 均距自己的峰值 ≤6 dB 才列入強 tap 相位統計。表列合計數與絕對差中位數。全部弱 tap 數值、以各自峰值計算的相位和各窗 tick 也保存在 TSV。

| 參考 | 方法 | COMM w0／w1 與 SENSE 同峰位 | 峰值強度差 w0／w1 | 可判讀的共同 tap，各 w | 共同 tap 相位差 w0／w1 |
|---|---|---|---|---|---|
| 前 SENSE w15 | DMRS | 各 1/32 | 0.414／0.409 dB | 4/32 | 0.207°／0.144° |
| 前 SENSE w15 | full-grid | 各 1/32 | 0.423／0.423 dB | 4/32 | 0.137°／0.133° |
| 後 SENSE w0 | DMRS | 各 2/30 | 0.383／0.392 dB | 8/30 | 0.154°／0.203° |
| 後 SENSE w0 | full-grid | 各 2/30 | 0.400／0.405 dB | 9/30 | 0.198°／0.231° |

對前 SENSE 的峰位差為 **−6 至 +5 bins**，w0 和 w1 都出現。角色切換後最強 bin 改變，但同一 COMM burst 的 w0 與 w1 對得很準。此處 range 是基頻 FFT 窗的未校準延遲座標，無法將跨 burst 的位移直接換成實物移動。全數 32 對均落在同 burst 的描述性條件內（峰位差 ≤1 bin、強度差 ≤3 dB、相位差 ≤20°）。弱 tap 比較保留為不可判讀。[全部 32 對](products/03_comm_vs_sense.png) · [同峰與相差六格的實例](products/05_comm_profiles.png) · [複數陣列與身分對照](products/PROFILE_INDEX.tsv)

## 3. COMM 與方案 B 的 Doppler 取樣條件

| 取樣方式 | 相鄰窗距 | 首末觀測跨度 | 常規 FFT 頻率格距 |
|---|---:|---:|---:|
| 現行 COMM，2 窗 | 0.503646 ms | 0.503646 ms | 992.761 Hz |
| SENSE 或連續 B，16 槽 | 0.503646 ms | 7.555 ms | 124.095 Hz |
| SENSE 或連續 B，64 槽 | 0.503646 ms | 31.730 ms | 31.024 Hz |

245.76 MHz RF 計數器每 123,776 ticks 為一槽，等間隔取樣率約 1,985.52 Hz。兩點 FFT 只有 DC 與折返頻率兩格。有足夠相干性時仍可量一個相位差。上表為 FFT 格距，Hamming 主瓣寬度另影響雙目標可分辨性。[RF 時序量測](products/COMM_TIMING.tsv)

- **真實空檔。** 短場兩個 COMM 起點相隔 2.316 s。長場 30 個 COMM 共 60 窗，首末 53.584 s。29 個起點間隔為 1.656–2.675 s，中位 1.793 s，相當於約 3,560 個槽（範圍 3,287–5,311）。29/29 都有非零的槽格餘數。按已取 60 個槽估算，COMM 對該區間的覆蓋率約 **0.0564%**。長場前 SENSE w15 到 COMM w0 的中位空檔也有 0.750 s。把資料首尾相接會把秒級空檔壓成 0.504 ms。用整段長度直接宣稱約 0.019 Hz 解析度，也缺少連續觀測依據。
- **跨 burst 相位。** 在長場，僅由全部 SENSE 穩態窗選出的固定直接路徑 bin 為 5。30 個 COMM w1 中只有 4 個在該 bin 距各自峰值 ≤6 dB，29 次相鄰轉換中，兩端均夠強者為 **0**。若每一對改用前一個 COMM w1 的峰值 bin，有 6/29 對夠強，其 full-grid 絕對相位差中位 0.088°、最大 0.274°。因此部分成對觀測很穩，整段 60 窗仍缺少單一共同延遲參考。弱 tap 的相位散布無法證明 RF 相位隨機重置。[實際間隔與固定 tap 相位](products/04_comm_clock.png)
- **方案 B。** 若資料格或已知格依固定 RF 節拍實際發出，每槽保存 TX grid 身分、launch tick、RX 窗及 IQ，就能用該槽自己的 X 算一個通道觀測。連續 16／64 個可配對且相干的資料或重播槽，都可以組成表中的正常慢時間孔徑。缺失需按 RF tick 標記，延遲原點與相位仍需量測。現在的 COMM 可以補充零散觀測。若要在這些不規則樣本上估頻，需要另做延遲對齊、相位參考與非均勻取樣的歧義驗證。此次沒有方案 B 的實機資料。[12/03 方案 B，時槽身分與 RX 對應](../../docs/B_CONTINUOUS_SLOT_DESIGN.md)

## 圖片身分與重現

每張 PNG 圖腳列出場次、窗範圍、來源清冊名稱與其完整 SHA-256。下列清冊逐列給出 TX SHA、RX raw SHA、seq 和 tick。以場次、burst、w 可回查原始檔及 byte offset。PNG 自身的完整 SHA 位於 [SUMMARY.json](products/SUMMARY.json) 與 [REVIEW.json](REVIEW.json)。

| 圖 | 實際使用的窗 | 該圖的來源清冊 |
|---|---|---|
| [1　S5 的兩種 RD](products/01_s5_aperture.png) | BOOT01 S5 w0–63，64 窗 | [64 筆 SHA](products/01_s5_aperture_inputs.tsv) |
| [2　全部 SENSE](products/02_sense_gain.png) | BOOT01 S4、S5 及 BOOT04 短長兩場全部 SENSE，592 窗 | [592 筆 SHA](products/02_sense_gain_inputs.tsv) |
| [3　COMM 對相鄰 SENSE](products/03_comm_vs_sense.png) | BOOT04 全部 COMM w0、w1 及各自前一 SENSE w15，96 窗 | [96 筆 SHA](products/03_comm_vs_sense_inputs.tsv) |
| [4　COMM 的 RF 時間與相位](products/04_comm_clock.png) | BOOT04 長場 COMM w0、w1 共 60 窗，另用同場 450 個 SENSE 穩態窗決定共同 tap | [510 筆 SHA](products/04_comm_clock_inputs.tsv) |
| [5　COMM range profiles](products/05_comm_profiles.png) | BOOT04 長場 COMM burst 18、14 的 w0、w1 與前一 SENSE w15，分別為首個同峰及首個最大絕對偏移案例 | [6 筆 SHA](products/05_comm_profiles_inputs.tsv) |

完整比較共 432 列，包含兩種方法、兩個 COMM 窗與前後參考。`COMM_PROFILES.npz` 以 complex128 存放 156 個唯一觀測各自的 1,740-bin 原始複數 profile，兩個陣列的名稱為 `DMRS` 與 `FULL`，列序採 `PROFILE_INDEX.tsv`。另在新目錄從實收 IQ 完整重算一次，18 份輸出的 SHA 和查核 JSON 均相同。重現時使用未存在的輸出目錄。

```bash
PY=/home/lab609/.venv/bin/python3
A=results/fullgrid_rd_20261207_001
D=$(mktemp -d /tmp/helix-fullgrid-XXXXXXXX)
MPLCONFIGDIR="$D/mpl" OPENBLAS_NUM_THREADS=1 "$PY" -B "$A/analyze.py" "$D/products"
OPENBLAS_NUM_THREADS=1 "$PY" -B "$A/verify.py" "$D/products" "$D/REVIEW.json"
```
