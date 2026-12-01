# P3P 離線 Range–Doppler（原規格第六節）

`scripts/p3p-rd` 使用本次已知 TX grid 及等化前 RX grid。兩者都按 LE int16 的 I0 I1 Q0 Q1 解包，除以各自尺度 16384／1024，再選 symbol 2 的 580 個 DMRS。pilot 位於每六載波的第 0、1 個，依真實位置放回 1740 個 bins。以複數 Y/X 求 CFR，採頻率 Hann 及 Range IFFT；已核對的等距 RF 開窗，每個 pilot 與開窗的固定偏移在差分時消去。每個 pilot 在 slow-time 減均值抑制靜態雜波，再做 Hann 與 Doppler FFT。非均勻時戳、缺窗、來源不明、epoch 或相位不可信時保留單窗 range，並附上無法輸出 Doppler 的原因。

命令皆在子專案執行，輸出指定全新目錄。

```bash
PY=/home/lab609/.venv/bin/python3
$PY scripts/p3p-rd --nov12 --output results/rd_nov12_new
$PY scripts/p3p-rd --synthetic 100 --window 32 --hop 8 --output results/rd_synthetic_new
$PY scripts/p3p-rd --session results/p3p_burst_test_002/three --output results/rd_n3_new
```

`range.npz` 含每窗 CFR、複數 delay profile、seq、tick_valid 與 RF ticks；`rd_*.npz` 與最後一張圖均帶來源標籤。保留 static 可加 `--keep-static`。全部結果只使用 SYNTHETIC 或 REPLAY。已存實板 session 的預設結果為有條件的逐窗配對。若日後取得獨立證據，`--review` 可讀 `P3P_WINDOW_PHASE_REVIEW_V1`：native receipt SHA、獨立證據 descriptor、同事件驗證、clock rate、phase epoch、sync/CFO/CPE/NCO review、預先選定的靜止參考 range bin，以及每筆 seq、tick、raw_sha256。參考 tap 的振幅須高於 range 中位數 4 倍且相位展距 ≤0.35 rad，這是本原型的拒收門檻；單靠同相位無法證明資料身分。

| 離線輸入 | 判讀 |
|---|---|
| 11/12 歷史 TX、97,440 B raw 及獨立保存的 MATLAB DMRS product | 580/580 pilot；用理想 pilot 重算之最大 CFR 誤差 1.15×10⁻¹⁶，改用實際定點 TX 差 1.31×10⁻⁵。只有一個窗，RF 時戳與跨格相位皆未知，Doppler 留空。 |
| SYNTHETIC 100 窗，靜態洩漏＋移動反射 | 預設 32 窗、hop 8，共出 9 張圖。最後 peak 在第 37 range bin（相對 106.25 m）、+186.14 Hz。靜態 DC 分量抑制 130.47 dB 為此量化模型值。 |
| 座標與解析度 | 52.2 MHz 格點對應 2.872 m/bin。實際 sparse mask＋Hann 的 −3 dB 全寬 4.139 m，第 290 bin 的 comb 副峰僅低 1.25 dB；絕對距離未校準。模型相鄰窗 123,776 ticks／245.76 MHz，32 點 Doppler 間隔 62.05 Hz，−3 dB 寬 92.27 Hz。 |
| 更新率與反例 | 模型 RF 視窗更新節奏 248.19 maps/s；本次 100 窗離線運算含存圖約 12.76 maps/s，瀏覽器實際更新率未知。N=3、漏 metadata、漏 IQ、相位跳變、非等間隔均無 Doppler；純靜態案例去雜波後無可辨 peak。 |

[9 個案例的收據](../results/p3p_rd_test_002/RECEIPT.json) SHA-256 `0d55d70338e7352ee6d3b06d114732b4dff13d596eeba76132ac4025e0d0f3d6`。[合成 RD 圖](../results/p3p_rd_test_002/moving/last_rd.png) · [11/12 單窗結果](../results/p3p_rd_test_002/nov12/RD.json)。
