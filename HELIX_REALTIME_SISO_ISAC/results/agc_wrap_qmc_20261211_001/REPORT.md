# AGC 回繞檢查、QMC ×2 安全條件與增益 CLI

日期：2026-12-11。全程離線：不連板、不寫 SD、不發射 RF，沒有碰 UDP 10000–10002 與他人程序，沒有開 Vivado／XSim。
前一份：[AGC／接收增益現況調查](../agc_gain_survey_20261211_001/REPORT.md)。

## 0. 結論

**QMC ×2 是否安全：在下列條件下安全。**

1. **只限 OTA**，13 cm 直接接板，不外接放大器。CLI 在 conducted 一律拒絕 `set`。
2. **映像必須是 P3PDUA 或 P3PDUA_A2**。這兩個映像的增益上限是 0x7FF；P3PD／P3PDU 在增益超過 ×8 時會翻轉極性。CLI 會檢查。
3. **DSA 讀回 raw 27（0 dB）**，否則什麼都不寫。CLI 會檢查。
4. **寫入後立刻讀回**：gain code 16382、gain 啟用、相位暫存器為 0 且相位未啟用；QMC2 那場結束後要再讀一次，最後 restore 並讀回。
5. **事後確認沒有回繞**：用 `agc_gain_judge.py` 檢查 QMC2 那場，`wrap_like = 0` 且 \|v\| ≥ 32000 的計數為 0。
6. **注意 grid 外的強訊號**。ADC 頻寬內、但不在 grid 中的強訊號看不到。QMC ×2 下，ADC 單一分量到 −24.1 dBFS（2,049 codes）就會回繞；目前的 OTA 分量 RMS 約 22 codes，離這個門檻還有 25.9 dB。如果另外接 LNA（+15–20 dB），裕度只剩約 6–11 dB，所以 LNA 不能和 QMC ×2 一起用。

其他項目：
- **既有資料沒有回繞跡象**：conducted 368 窗、OTA 74,086 窗，飽和、極性突變、類回繞的計數全部是 0。檢查方法本身能偵測到單一個回繞樣點：三組注入自測都被抓到（第 1 節）。
- **增益 CLI**：[agc_gain.py](../../runbooks/p3_p0/agc_gain.py)，含讀回與收據；setQMCsettings 的相位問題以「比對變動的 block → 明確寫 0 → 讀回」處理。loopback 模型測試 23 項 PASS。
- **判讀工具**：[agc_gain_judge.py](../../runbooks/p3_p0/agc_gain_judge.py)，輸出位準、缺窗率、同步失敗與 wrap 計數。用真實 OTA run 的縮放副本測試，10 項 PASS。
- **Runbook**：[OTA_FAN_FIRST.md](../../runbooks/p3_p0/OTA_FAN_FIRST.md) 新增第 5 節「QMC ×2」與第 6 節「Vref 階梯」。**Vref 階梯目前不能執行**：每場 preflight 都會把 AGC 字重寫成 `0x80000320`，需要 OTA session 端支援，這部分沒有做（第 4 節）。
- **PL 最小改法**：寫成交接備忘 [docs/AGC_PL_GAIN_FUTURE_MEMO.md](../../docs/AGC_PL_GAIN_FUTURE_MEMO.md)，標為未來工作（bistatic／MIMO 需要），不實作。

## 1. 回繞檢查（[WRAP_CHECK.json](WRAP_CHECK.json)，[scripts/wrap_check.py](scripts/wrap_check.py)）

PL 交給 Host 的是 AGC 之後、經兩級降採樣與 FFT 的 frame101 grid，AGC 的時域輸出本身沒有存下來。一個回繞的 AGC 樣點約有 2^16 codes 的誤差，經 FFT 後會變成整個 OFDM 符號上平坦的寬頻誤差。相對每個 RE 的訊號，這個誤差在 conducted 約 −12.6 dB、OTA 約 +1.3 dB、OTA 加 QMC ×2 約 −4.7 dB，都遠高於雜訊底。

### 判準

| 項目 | 判準 |
|---|---|
| 飽和 | grid 分量 \|I\| 或 \|Q\| ≥ 32000（另列 ≥ 16384） |
| 極性突變 | 每個符號對 burst 中位數的複數比例，相位 > 160° |
| 寬頻超量 | 殘差中位數比同 burst 基準高 > 6 dB，且 > 50% 子載波升高 |
| 空窗 | 符號比例 < −10 dB 的窗。訊號不在，不算加性誤差，另外計數 |
| 類回繞 | 寬頻超量，且比例在 ±3 dB 內、窗非空，且 90% 超量能量要用 ≥ 1,000 個子載波才能涵蓋（白色）。不符合最後一條的寬頻超量算作干擾 |

### 結果

每個 burst 的第 0 窗是 AGC 鎖定暫態，另外計數。

| 資料 | 窗數 | 分量數 | ≥32000 | ≥16384 | 極性突變 | 類回繞 | 空窗 | 干擾符號 | grid 最大 \|v\| |
|---|---|---|---|---|---|---|---|---|---|
| conducted（12/09 boot1/2 的 S4 與 tdm3、12/10 BOOT01/02 S4，6 組） | 368 | 17.9 M | 0 | 0 | 0 | 0 | 0 | 0 | 1,974 |
| OTA（12/10 BOOT01/02 有 raw 的 17 場，其中 3 場 FAULT 沒有窗） | 74,086 | 3.61 G | 0 | 0 | 0 | 0 | 1,058 | 597 | 3,424 |

- **干擾符號**：n90 為 245–773 個子載波，峰值集中在子載波 610–630 附近，而且在連續符號上出現。這是已知的窄頻干擾，不是回繞。唯一的例外是 BOOK 場的 n90 最大值 1,034，但它的比例或擴散不符合類回繞的其他條件。
- **注入自測**：把一個回繞樣點的等效誤差注入真實 burst 的一個符號，三組都被判為類回繞。

| 注入組 | 超量 | n90 |
|---|---|---|
| conducted BOOT02 S4（AGC 輸出 RMS 708） | 17.59 dB | 1,465 |
| OTA off_w64_direct（RMS 144） | 17.33 dB | 1,469 |
| 同上，假設 QMC ×2（RMS 288） | 11.43 dB | 1,333 |

- **峰均比**：用 contiguous 映射加 4 倍過取樣做 IFFT，先對 DAC 向量驗證（PAPR 10.80 對 10.91 dB）。分量峰值／RMS 的最大值是 4.67（walk_r2），高於高斯分布在 1e-9 機率下的 4.32，裕度計算取 4.67。

## 2. 峰值裕度（WRAP_CHECK.json `margins`）

**典型情況（AGC 輸出端）**：分量峰值 = RMS × 4.67 × 寬頻因子。寬頻因子是 grid 外的雜訊：conducted 1.016、OTA 1.227。

| 情境 | AGC 輸出 RMS | 分量峰值 | 到 32767 的裕度 |
|---|---|---|---|
| conducted，Vref 800（QMC 1 或 2，AGC 會吃回） | 719 | 3,361 | 19.8 dB |
| OTA 13 cm，QMC 1 | 177 | 826 | 32.0 dB |
| OTA 13 cm，QMC 2 | 354 | 1,653 | 25.9 dB |
| OTA BOOK，QMC 2 | 299 | 1,397 | 27.4 dB |

**最壞情況（增益頂在上限）**：在 ADC 端看，要多大的輸入才會回繞。門檻 = 32768 ÷ (7.996 × QMC)。

| 情境 | ADC 分量 RMS | 回繞門檻 | 裕度 |
|---|---|---|---|
| conducted，QMC 1 | 80.6 | 4,098（−18.1 dBFS） | 20.7 dB |
| conducted，QMC 2 | 80.6 | 2,049（−24.1 dBFS） | 14.7 dB |
| OTA，QMC 1 | 22.1 | 4,098 | 32.0 dB |
| OTA，QMC 2 | 22.1 | 2,049 | 25.9 dB |

conducted 加 QMC 2 在數字上仍有 14.7 dB 的裕度。CLI 照樣拒絕 conducted，理由有兩個：conducted 的 AGC 本來就會把增益吃回去，加 QMC 沒有好處；而且 conducted 的已驗證條件不應改變。

## 3. 增益 CLI 與測試

### [agc_gain.py](../../runbooks/p3_p0/agc_gain.py)

`read`、`set`、`restore` 三個動作都會寫收據 `AGC_GAIN_CLI_V1`，內容包括：前後的原始值與解碼值、寫入清單、交易紀錄、判定、原因。收據以 `x` 模式開檔，不會覆寫既有檔案。

**讀取範圍**：
- AGC 字 `0xB0016000`；
- DSA `0xB00DC244`／`0xB00DC248`；
- ADC tile 2 四個數位 block 的 QMC 暫存器：UPDT、CFG、OFFSET、GAIN、PHASE。

**寫入**：
- **Vref**：寫 `0x80000000 | V` 並讀回。收據會註明：下一場 preflight 會把它覆蓋掉。
- **QMC，app 法**：送 `setQMCsettings 0 2 0 1 <g>`，格式與 `cmd_manager::sendCmd` 相同；接著：
  1. 讀回全部 block，找出實際變動的 block；
  2. 對每個變動的 block 明確寫 PHASE = 0；
  3. 觸發 tile event；
  4. 讀回確認相位為 0 且未啟用。

  若沒有任何 block 變動，表示韌體因為未初始化的相位參數超出 ±26.5 而拒絕了指令，此時判為 FAIL，什麼都沒改。
- **QMC，reg 法**：直接對 `--blocks` 指定的 block 寫 CFG、PHASE、GAIN、UPDT，再觸發 tile event。

**拒絕條件**：
- conducted 下的任何 `set`；
- P3PD／P3PDU 上的 QMC 變更；
- 增益不在 [1.0, 1.99988] 內；
- DSA 不是 raw 27。

`restore` 會把 set 收據中的 `before` 原值寫回，並逐一核對。

### 測試結果

- **[AGC_GAIN_CLI_TEST.json](AGC_GAIN_CLI_TEST.json)：23 項 PASS。** 測試用 loopback 模型模擬 cmd_parser 的 readReg／writeReg，以及 75bc63fc 的 setQMCsettings 語意：offset −5、TILE 事件、相位參數超出範圍時拒絕、不回覆。驅動實際寫哪些 block 是模型參數（`[0, 2]`，另外測 `[0, 1]`），CLI 必須靠讀回找出來。涵蓋案例：
  - 冷讀；
  - 參數拒絕 6 項；
  - app 法 PASS，相位由 0x123 寫成 0 並讀回；
  - 指令位元組與原生格式逐字相同；
  - `--expect-qmc`／`--expect-vref`；
  - restore（在 conducted 下也允許）；
  - reg 法與其 restore；
  - 拒絕覆寫收據；
  - app 被拒絕時判 FAIL；
  - 對應改成 `[0, 1]` 時仍能找到；
  - DSA 不是 27 時在寫入前就 FAIL；
  - 遺失 gain 寫入、遺失 phase 寫入時都判 FAIL；
  - 接受 A2 映像。
- **[AGC_GAIN_JUDGE_TEST.json](AGC_GAIN_JUDGE_TEST.json)：10 項 PASS。** 取 `P3PDUA_20261210_BOOT02_off_w64_direct_b` 前 12 個 burst 的暫存副本，把 grid 乘上不同倍率：
  - ×2 → CLAMP_CONFIRMED，delta 6.02 dB；
  - ×1 → AGC_IN_RANGE；
  - 缺後一場 QMC1、或參考漂移 → INCONCLUSIVE；
  - 注入一個 32100 的值 → WRAP_SUSPECT；
  - Vref ×0.5／×0.25 → IN_RANGE（−6.0／−12.0 dB）；
  - 位準不變 → CLAMPED；
  - 重複的 800 參考 → 漂移檢查生效；
  - 混合 → CLAMPED+INCONCLUSIVE。

  原始 run 只讀不改。

腳本雜湊記在兩份測試收據中：

| 腳本 | SHA-256 前 12 碼 |
|---|---|
| agc_gain.py | `0c3dd69def3d` |
| test_agc_gain.py | `b515a94e9b98` |
| agc_gain_judge.py | `fcf425fc353e` |
| test_agc_gain_judge.py | `04e2b4109977` |

### 未在實板驗證（UNKNOWN）

- app 指令在實板上是否被接受（取決於未初始化堆疊上的值）；
- 驅動實際寫入的 block（`[0, 2]` 是依 rfdc_v11_1 推得）；
- tile event 觸發後 QMC 是否立即生效；
- QMC 設定在一整場 session 期間是否維持（runbook 要求 QMC2 場後讀回）；
- QMC ×2 下的閒置假觸發率。

## 4. Vref 階梯的限制

`configure_rx_blocks → set_rx_agc_param(true, 800)` 在每一場 session 的 preflight 都會寫 `0x80000320`。結果是：
- `agc_gain.py set --vref` 只在兩場之間有效；
- session 進行中，CLI 拿不到 UDP 10000。

能在 preflight 之後覆寫 AGC 字的只有 `results/p3_session_ab_002` 的 A/B host，但它限 conducted，而且只接受四個值。

OTA 的 Vref 階梯需要三個前置條件，都需要另行授權：
1. OTA native 和 `demo.py` 能在 preflight 之後寫入並讀回指定的 AGC 字；
2. 重建 OTA Host build；
3. 通過 shim 測試。

Runbook 第 6 節已寫好前置完成後的順序與判讀指令。依調查的估計，OTA 即使 Vref 降到 200 也仍然頂在上限，三階都應該判為 CLAMPED。要確認是否頂到上限，第 5 節的 QMC A/B 不需要新的 build，可以直接用。

## 5. 收據與檔案

| 檔案 | 內容 |
|---|---|
| [WRAP_CHECK.json](WRAP_CHECK.json)、[scripts/wrap_check.py](scripts/wrap_check.py) | 回繞檢查、注入自測、峰值裕度 |
| [AGC_GAIN_CLI_TEST.json](AGC_GAIN_CLI_TEST.json) | CLI loopback 測試 |
| [AGC_GAIN_JUDGE_TEST.json](AGC_GAIN_JUDGE_TEST.json) | 判讀工具測試 |
| [runbooks/p3_p0/agc_gain.py](../../runbooks/p3_p0/agc_gain.py)、[test_agc_gain.py](../../runbooks/p3_p0/test_agc_gain.py) | 增益 CLI 與其測試 |
| [runbooks/p3_p0/agc_gain_judge.py](../../runbooks/p3_p0/agc_gain_judge.py)、[test_agc_gain_judge.py](../../runbooks/p3_p0/test_agc_gain_judge.py) | 判讀工具與其測試 |
| [runbooks/p3_p0/OTA_FAN_FIRST.md](../../runbooks/p3_p0/OTA_FAN_FIRST.md) | 第 5、6 節 |
| [docs/AGC_PL_GAIN_FUTURE_MEMO.md](../../docs/AGC_PL_GAIN_FUTURE_MEMO.md) | PL 最小改法交接備忘 |

**重現方式**（在 `HELIX_REALTIME_SISO_ISAC` 目錄執行；`--output` 必須是新路徑）：

```bash
PY=/home/lab609/.venv/bin/python3
"$PY" -B results/agc_wrap_qmc_20261211_001/scripts/wrap_check.py --output <新路徑>/WRAP_CHECK.json
TMPDIR=<暫存目錄> "$PY" -B runbooks/p3_p0/test_agc_gain.py --output <新路徑>/AGC_GAIN_CLI_TEST.json
TMPDIR=<暫存目錄> "$PY" -B runbooks/p3_p0/test_agc_gain_judge.py --output <新路徑>/AGC_GAIN_JUDGE_TEST.json
```

## 6. 追加（2026-12-11）：時域注入自測

**問題**：第 1 節的三組注入自測是在**頻域 grid** 上做的。做法是用解析式算出單樣點回繞經 FFT 後的等效誤差（每個 RE 幅度相同、相位呈線性斜率、能量取頻內占比 52.2/491.52），直接加到 grid 上。這等於假設了「時域單點 → FFT 後平坦寬頻」，沒有實際跑過降採樣、CP 與 FFT 視窗。

**補做**：[TIMEDOMAIN_INJECTION.json](TIMEDOMAIN_INJECTION.json)，腳本 [scripts/wrap_timedomain.py](scripts/wrap_timedomain.py)。`wrap_check.py` 沒有修改，第 1 節的結果與 WRAP_CHECK.json 也保留原樣。

### 模型

1. **注入點**：在 AGC 輸出端（491.52 MS/s）的時域樣點上注入誤差，共四種形狀：
   - 單一分量 −65536（相對於未回繞波形的回繞誤差）；
   - 單一分量 −32768（孤立尖峰回繞，相對於乾淨訊號，最保守）；
   - I、Q 兩個分量各 −65536；
   - 連續 3 個樣點各 −65536。
2. **8 倍降採樣到 61.44 MS/s**：用兩種替代濾波器。RTL 的 FILTER_DS_x8 沒有在這裡執行（不開 XSim）。
   - `ideal`：|f| < 30.72 MHz 的理想低通；
   - `fir`：193 tap Kaiser 低通（β 5.65），在 26.1 MHz 處的增益為 −0.007 dB。

   偵測量是逐子載波相對基準的殘差超量，訊號、雜訊、誤差都經過同一個濾波器，所以頻內形狀會相消；濾波器只影響邊界附近的時間擴散。
3. **去 CP、FFT**：用 frame101 的時槽格式，CP 為首符號 400、其餘 13 個符號各 144 樣點，共 30,944 樣點。每個符號從 CP 結束處取 2048 點做 FFT，子載波 k 對應 bin (k−870) mod 2048。
4. **換算**：grid 單位乘上 a = R ÷（該窗本身頻內時域訊號的 RMS），得到 AGC 輸出 code。R 與第 1 節相同：708、144.1、288.2。
5. **閉環驗證**：把該窗自身的訊號走同一條「內插 → 降採樣 → FFT」路徑，結果與原 grid 比較。誤差為 `ideal` −299 dB、`fir` −60.7 dB，表示時序、bin 對應與縮放都正確。
6. **判定**：把誤差 grid 加到真實 burst 的第 5 窗，再用原封不動的 `wrap_check.check` 檢查。

### 結果（兩種濾波器的結果相同，差異 ≤ 0.02 dB）

| 情境 | 單點 −65536：固定位置（符號中段／視窗末端前 2 點） | 單點 −65536：隨機 128 點中落在 FFT 視窗內者 | 孤立尖峰 −32768：隨機中落在 FFT 視窗內者 |
|---|---|---|---|
| conducted BOOT02 S4（R 708） | 類回繞，超量 17.6／17.3 dB，n90 1,463／1,405 | 108／108 | 108／108 |
| OTA off_w64_direct（R 144） | 類回繞，17.5／17.1 dB | 108／108 | 108／108 |
| 同上，QMC ×2（R 288） | 類回繞，11.6／11.1 dB | 108／108 | **77／108** |

- **與頻域注入一致**：時域單點 −65536 在符號中段的超量，與第 1 節的頻域注入相差 ≤ 0.14 dB（17.61 對 17.59、17.45 對 17.33、11.57 對 11.43）。原先的解析模型因此得到驗證。
- **其他形狀**：I、Q 兩個分量同時回繞（超量 +3 dB）、連續 3 點回繞（+9 dB）都更容易偵測，在所有情境與位置都判為類回繞。
- **落在 CP 內（128 點中 20 點，占時槽 7.3%）**：完全不進 grid，什麼都不會標記。這不算漏檢，而是這類回繞不會汙染 grid；但 grid 上也看不到它。CP 期間的回繞仍會進入 PSS 路徑（7.68 MS/s），這部分本自測沒有涵蓋。
- **極限：QMC ×2 加孤立尖峰 −32768**：漏掉的 31 點**全部仍被標為寬頻超量**，但超量只有 6.02–6.43 dB，剛好在 6 dB 門檻上，n90 也在 1,000 上下，所以被歸到「干擾符號」而不是類回繞。固定位置中的「視窗末端」案例也屬於這一類。

### 對第 0 節結論的修正

第 0 節的偵測能力描述，改為下列條件式說法：

- **FFT 視窗內的單點回繞（−65536）**：時域注入在 conducted、OTA、OTA 加 QMC ×2 三種情境都 100% 判為類回繞。
- **最保守的孤立尖峰（−32768）**：在 OTA 加 QMC ×2 時位於門檻邊緣，約 29% 會被計入 `interference_symbols`，不會計入 `wrap_like`。
- **CP 內的回繞**：grid 上看不到。

因此，QMC ×2 那一場除了要求 `wrap_like = 0`，還應比較 QMC2 與兩場 QMC1 每窗的 `interference_symbols`。如果 QMC2 明顯變多，就要逐一檢查被標記的符號：超量約 6 dB、n90 約 1,000、而且不集中在子載波 610–630 的，應視為疑似回繞。`agc_gain_judge.py` 的收據已輸出 `interference_symbols`，但判定還沒有納入這項比較；是否把它加入判定，由使用者決定。

既有資料「沒有回繞跡象」的結論不變：
- 時域與頻域兩種自測都確認，FFT 視窗內 −65536 等級的回繞一定會被偵測到；
- 既有 OTA 資料的干擾符號都集中在子載波 610–630，n90 ≤ 773，不符合回繞的寬頻特徵。

## 7. 追加（2026-12-11）：判讀工具加入干擾符號 WARN

使用者決定：`agc_gain_judge.py` 的 qmc 模式加入干擾符號數比較，**只發 WARN，不作 FAIL 閘門**。

**規則**：令 n_g 為 QMC2 那一場的 `interference_symbols`。預期值為兩場 QMC1 的計數各自乘上（QMC2 窗數 ÷ 該場窗數）後的平均。以下任一條件成立就判 WARN：
- n_g > 2 × 預期值；
- n_g − 預期值 ≥ 3。

兩個門檻都可以用參數調整：`--interference-ratio`、`--interference-excess`。

**收據的變化**：
- 新增 `warnings`（文字說明）與 `interference`（state、count、windows、各參考場的計數與窗數、預期值、命中的規則）；
- 每一場另外附上 `broadband_examples`：超量 > 6 dB、非空窗、非第 0 窗的被標記符號，最多 60 筆，含 burst、窗、符號、超量、n90，以及總數 `broadband_examples_total`；
- 判定（CLAMP_CONFIRMED 等）與結束碼都不受 WARN 影響；
- vref 模式不做這項比較。

**測試**：[AGC_GAIN_JUDGE_TEST_002.json](AGC_GAIN_JUDGE_TEST_002.json)，14 項 PASS。原有 10 項全部保留（其中 CLAMP_CONFIRMED 一項加驗干擾欄位），另外新增 4 項：

| 案例 | 結果 |
|---|---|
| 原本的 CLAMP_CONFIRMED（加驗，不計入新增） | 加驗 `interference` 為 OK、`warnings` 為空 |
| QMC2 多 6 個干擾符號 | WARN，兩條規則都命中，判定仍為 CLAMP_CONFIRMED |
| 參考場各 4 個、QMC2 有 7 個（倍數未達 2） | 只命中「多 3 個」規則 → WARN |
| 參考場 4 個、QMC2 也是 4 個 | OK |
| 32100 樣點加 6 個干擾符號 | WRAP_SUSPECT，同時保留 WARN |

干擾符號的做法：在前 n 個 burst 的第 10 窗、第 5 符號，於子載波 400–1399 加上比該 burst 殘差高 20 dB 的複數雜訊。這樣是寬頻、但不是白色（n90 < 1000），`wrap_check` 會把它計為干擾符號。第一份測試收據 [AGC_GAIN_JUDGE_TEST.json](AGC_GAIN_JUDGE_TEST.json) 保留不動，它對應的是修改前的腳本。

**腳本雜湊**（SHA-256 前 12 碼）：

| 腳本 | 雜湊 |
|---|---|
| agc_gain_judge.py | `fca90a4983b3` |
| test_agc_gain_judge.py | `6c1ab13f9222` |

**注意**：12/10 BOOT02 OFF 場次之間的干擾符號數本來就在 4、11、36 之間波動，照預設門檻，兩場正常 OFF 互相比較也會出現 WARN。所以這項只能作為「需要人看一下 `broadband_examples`」的提示，不能拿來判斷回繞。runbook 第 5 節的補充段已經寫明這一點。
