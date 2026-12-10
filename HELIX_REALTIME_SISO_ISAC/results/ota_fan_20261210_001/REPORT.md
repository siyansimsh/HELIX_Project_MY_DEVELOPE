# 12/10 OTA 風扇：同次開機的關／開與漂移對照

**結論：這次未偵測到塑膠扇葉。** 16 窗時，風扇 OFF→ON 的全 range 非零 Doppler 能量差 −0.08 dB，固定 bin 6 差 +0.85 dB。同一設定下 OFF→OFF2 的漂移對照差 +0.18／+0.41 dB，與 OFF→ON 的差同一量級。64 窗時固定 bin 9 差 −7.87 dB，但這個數字的方向與風扇相反（ON 較低）。它來自 OFF64 在該 bin 的 0 Hz 附近漂移洩漏：±31 Hz 有 −72.4 dB，ON64 同位置為 −88.1 dB。所以這不是風扇特徵。三組比較的全 range 頻譜都由一個與風扇無關的 +840～+870 Hz 單邊 spur 主導，OFF、ON、OFF2 的 spur 位準相同。

限制：
- UART 在開機後才開始記錄。uart.tsv 第一行是 17:46:57 的 CSR 讀回，不含開機 banner，所以這次開機沒有完整的開機文字紀錄。開機關卡 PASS 的依據是 BOOT_GATE。
- 風扇轉速沒有量測，檔位與距離由操作者記錄，收據中沒有。
- 各 burst 之間不是獨立的開機重複。

## 場次（BOOTSESSION P3PDUA_20261210_BOOT01）

- 卡片：P3PDUA `af817d3b…f4cb`，沿用 12/07 放入的卡；K1 讀回為 `results/p3_lab_P3PDUA_20261210_BOOT01/put_K1.json`。
- 開機關卡：S4 PASS，BOOT_GATE SHA `c348e7b1…`，五場共用。
- 接線：VERT2450 雙天線 OTA，外接衰減 0 dB，無放大器。V3 使用 OTA native build（`demo_prep_003/native_ota`，BUILD_RECEIPT `405f62f6…`）。每場 120 s，`sense_every 1`。

| 場次 | 時間 | 窗數 | 檔位／距離（操作者） | 納入／預留 | 排除原因 |
|---|---|---:|---|---:|---|
| fan_off | 17:49 | 16 | 關，20–40 cm | 92／120 | 28 incomplete aperture |
| fan_on | 17:55 | 16 | 2 檔，20–40 cm | 87／120 | 32 incomplete、1 irregular seq/ticks |
| fan_off2 | 18:04 | 16 | 關，20–40 cm | 89／120 | 31 incomplete |
| fan_on_g4_10cm_w64 | 18:39 | 64 | 4 檔，10 cm | 74／119 | 45 incomplete |
| fan_off_10cm_w64 | 18:44 | 64 | 關，10 cm | 63／120 | 57 incomplete |

被排除的 burst 多數是 RX 窗數不足：16 窗時只收到 12–15 窗，64 窗時只收到 59–63 窗。12/09 conducted A 為 145／145 全部納入，相比之下 OTA 的排除率高很多（23–48%）。原因未查，列為待辦。

## 結果

| 分析目錄 | 比較 | 窗數／Doppler 格距 | 固定 bin | 全 range（dB） | 固定 bin（dB） |
|---|---|---|---:|---:|---:|
| `P3PDUA_20261210_BOOT01_fan_rd` | OFF → ON（2 檔） | 16／124.095 Hz | 6 | −0.082 | +0.852 |
| `P3PDUA_20261210_BOOT01_drift_rd` | OFF → OFF2（漂移對照） | 16／124.095 Hz | 6 | +0.184 | +0.412 |
| `P3PDUA_20261210_BOOT01_fan_g4_w64_rd` | OFF64 → ON64（4 檔） | 64／31.024 Hz | 9 | +0.274 | −7.869 |

- 16 窗時，固定 bin 6 有 56–67% 的非零能量集中在 ±248 Hz 內，最大值在 ±124 Hz。OFF、ON、OFF2 三場都如此，屬於低頻漂移洩漏。
- 64 窗時，OFF64 在 bin 9 有 44% 的能量落在 ±62 Hz 內，ON64 只有 8%。−7.87 dB 主要反映 OFF64 的漂移洩漏。
- 全 range 頻譜：16 窗的最大值在 +868.7 Hz（−49.9／−50.0／−49.8 dB）。鏡像 −868.7 Hz 只有 −53.2 dB，與中位數 −53.1 dB 相同，所以是單邊 spur。64 窗時位於 +837.6 Hz（−51.7／−51.9 dB），相鄰格 +806.6 Hz，鏡像 −837.6 Hz 為 −59.2 dB，同樣接近中位數 −59.3 dB。spur 在 OFF、ON 兩場的位準相同，與風扇無關。
- 12/09 conducted 的 +868.7 Hz 格也比中位數高 0.7–0.9 dB；那批資料的底噪高約 6 dB。兩者可能同源，未定論。
- 收據 `P3PDUA_20261210_BOOT01_drift_rd/energy.json` 與它的圖把第二組（fan_off2）標成「Fan ON」，這是舊版腳本固定使用 OFF／ON 標籤造成的。原收據不改，更正版另存於 [drift_rd_relabeled/](drift_rd_relabeled/)：數值與原收據逐值相同，只有標籤改為「Fan OFF repeat」。

## 固定 range bin 為何是 6 和 9

固定 bin 取基準場（第一個位置參數）「未扣平均的靜態 |range profile|²」的最大值。range 軸是每個窗對 1,740 個子載波做 IFFT 得到的，與窗數 N 無關；N 只影響平均的窗數和 Doppler 格距。

[STATIC_PROFILES.json](STATIC_PROFILES.json) 顯示，這五場的靜態能量都是落在 bin 4–9 的一段平台：3 dB 內有 5–6 個 bin，1 dB 內有 2–4 個。平台是直通耦合、多徑和固定群延遲共同造成的，bin 間距為 2.87 m，不能當距離讀。平台上各 bin 的差小於 1.5 dB，所以最大值會在平台內跳動：

- fan_off（16 窗）：6
- fan_off2（同設定）：7
- fan_off_10cm_w64：9（bin 4 只低 0.14 dB）
- fan_on：4
- fan_on_g4_10cm_w64：6

因此 6 和 9 的差異不是 N 造成的，是不同基準場在同一平台上取到不同的最大值。12/09 conducted 也一樣：bin 4 與 bin 3 只差 0.006 dB。

## 腳本修正（`scripts/ota-fan-rd`）

- `--windows {16,64}`：預設 16，必須等於兩場的 `sensing_copies`，否則拒絕。已測過：用預設值分析 64 窗場次時，會以「need PHYSICAL_OTA, same run and 16 slots」拒絕。圖的標題與 `energy.json` 會記錄 `windows` 和 `doppler_bin_hz`。
- `--drift-control`：兩場都是風扇 OFF 時使用，標籤改為「Fan OFF」與「Fan OFF repeat」，`energy.json` 記 `comparison: drift_control`。
- 腳本說明與 `energy.json` 的 `fixed_range_bin_rule` 寫明上一節的取 bin 規則。每個條件另記 `static_peak_bins`（靜態 profile 前三大的 bin）。
- 回歸測試：[REGRESSION.json](REGRESSION.json) PASS。用新版腳本在 session scratch 重跑今晚的三組分析與 12/09 conducted 重現，除新增欄位外與原收據逐值相同；只有 drift 的第二組標籤改變。
- 今晚暫用的 `/tmp/ota-fan-rd-64` 未納入 commit。

重現指令（在子專案根目錄執行，最後一個參數用新的輸出目錄）：

```bash
PY=/home/lab609/.venv/bin/python3; R=results/P3PDUA_20261210_BOOT01
"$PY" -B scripts/ota-fan-rd ${R}_fan_off ${R}_fan_on <新目錄>
"$PY" -B scripts/ota-fan-rd ${R}_fan_off ${R}_fan_off2 <新目錄> --drift-control
"$PY" -B scripts/ota-fan-rd ${R}_fan_off_10cm_w64 ${R}_fan_on_g4_10cm_w64 <新目錄> --windows 64
```

## 分析改進選項（只列出，未實作）

1. **慢時間加窗**：目前用 N 點矩形窗，第一旁瓣約 −13 dB，0 Hz 附近的漂移會漏到 ±1～2 格。改用 Hann 或 Blackman 可壓低旁瓣，代價是主瓣變寬（Hann 約 1.5 倍 ENBW）。加窗後的能量要以 ENBW 正規化，才能與舊結果比較。
2. **去線性相位漂移**：目前每個 range bin 只扣複數平均。若 TX/RX 之間有殘餘頻偏或時序漂移，靜態路徑會呈現隨窗線性變化的相位，扣平均後仍留在 0 Hz 附近的格。可以從平台上最強的 bin 估計每個 burst 的共同相位斜率（或一階多項式），從所有 bin 去除後再扣平均。也可以改成逐 bin 一階 detrend。需要注意：真實的慢速目標也會被一起去除。
3. **跨 burst 用中位數取代平均**：目前把各 burst 的線性功率平均。少數 burst 的 AGC 或相位跳變就會拉高結果，例如 OFF64 的 bin 9。改用逐格中位數或截尾平均，並附 bootstrap 信賴區間，就能判斷 ±0.5 dB 級的差異是否顯著。
4. **+840／+870 Hz 單邊 spur 來源調查**：spur 只在正頻率，位準不隨風扇改變。64 窗解析下約 +838 Hz（鄰格 +807 Hz）；16 窗時落在 +868.7 Hz 格。可以依序做：
   - 看它分布在哪些 range bin：全 bin 都有，代表共同調變或 LO／時脈；集中在平台，代表直通路徑上的調變；
   - 量逐 burst 的穩定度與相位連續性；
   - 用 64 窗分析 12/09 conducted 的 raw，確認 conducted 是否也有；
   - 換算週期約 1.19 ms，比對板上、Host、相機或電源已知的週期源；
   - 在無 RF 的 loopback 或 TX 關閉下錄一場，判斷 spur 在 RX 鏈還是 TX 鏈。
5. （附帶）**固定 bin 的規則**：平台內各 bin 相差不到 1.5 dB，argmax 不穩定。可以改成平台能量和（例如靜態 profile 3 dB 內的 bin），或固定整場實驗共用同一組 bin，並記在 `energy.json`。

## 輸入與收據

- 原始場次：`results/P3PDUA_20261210_BOOT01_{fan_off,fan_on,fan_off2,fan_on_g4_10cm_w64,fan_off_10cm_w64}`（raw IQ 全部保留在場內，未進 git）。
- 開機目錄：`results/p3_lab_P3PDUA_20261210_BOOT01`（session.pcap 約 2.0 GB，未進 git）。
- 原分析：`results/P3PDUA_20261210_BOOT01_{fan_rd,drift_rd,fan_g4_w64_rd}`。
- 本目錄：REGRESSION.json、STATIC_PROFILES.json、drift_rd_relabeled/。腳本 SHA 記在兩份 JSON 的 `script` 欄位。
