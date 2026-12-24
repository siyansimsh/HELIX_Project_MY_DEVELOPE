# demo-day-joint：開機門檻 profile（weak-atten）與同一次開機連續多場（2026-12-24）

範圍：只改 `scripts/demo-day-joint`，新增 `results/demo_prep_005/boot_gate_profile.py`。runbooks 原檔、`scripts/demo-day`、demo_prep_003／004、native 都沒改。沒有上板、沒有發 RF、沒有 sudo、沒有 push。direct0 方案已取消，沒有實作。

## 先看這裡

- **回算符合預期**（§2）：weak-atten 下，12/24 BOOT02、03、05 為 PASS，12/16 BOOT01 與 12/22 BOOT01 為 FAIL。standard 與原程式逐欄完全相同。舊收據沒有改，舊的 FAIL 維持 FAIL。
- **測試：**本期 10／10 PASS（[TESTS.json](TESTS.json)）；12/23 的 test_joint2 回歸 20／20（[REGRESSION_TESTS_1223.json](REGRESSION_TESTS_1223.json)）。
- **實板上仍未驗證：**
  - 每場重問 OTA 授權題：loopback 的 V3 是 shim，不問授權題。
  - 同一次開機跑完一場 native 後，TRACK 是否仍為 ON：每場後的讀回就是為此設的檢查。
  - tailscale Serve 8443 跨場保持：loopback 用本地 TLS proxy 代替。
  - 手機實際重新配對的操作。

## 1. 改了什麼

### `--gate-profile standard|weak-atten`（所有 mode，預設 standard）

- **門檻怎麼換：**
  - `demo_prep_005/boot_gate_profile.py` 從檔案原樣載入 `runbooks/p3_p0/boot_gate.py`，SHA 釘選 `64926cae…`。
  - 只替換模組的 `LIMITS`，其他檢查（S4 transport、stamp、覆蓋、K1、身分）都是原程式。

| profile | SNR 中位數 | 每窗 EVM | 相位 | gate_statistics |
|---|---|---|---|---|
| standard（預設） | ≥ 23 dB | ≤ 10% | ±20° | STANDARD |
| weak-atten | ≥ 20 dB | ≤ 14% | ±20° | SEPARATE_NOT_IN_STANDARD_BOOT_STATISTICS |

- **profile 記在哪裡：**
  - BOOT_GATE.json 與 S4_SCORE.json 都記 `gate_profile`、`gate_limits`、`gate_statistics`。
  - offline 的 BOOT_GATE.json 由 demo-day 寫，demo-day-joint 在寫入時補上同樣三欄。
  - SUMMARY 的 gate 行寫「開機門檻 weak-atten（SNR 中位數 ≥ 20 dB、每窗 EVM ≤ 14%、相位 ±20°；衰減器劣化時的臨時門檻，不併入 standard 開機統計）」；standard 也寫明門檻。
- **對後續流程的影響：**verdict 仍是 PASS／FAIL，所以後續的 TRACK、換線與 `p3-session` 的 OTA 授權流程不變。

### `--sequence S1,S2,…`（只限 ota／ota-offline，最多 10 場，每項 joint 或 tdm）

- **整個開機只做一次的：**gate、A2 TRACK ON、換天線。UART、tcpdump、Serve 8443 全程保持，最後一場結束才收尾。
- **每一場各自獨立的：**
  - 新的 R 目錄、新的 V3 程序。
  - 實板時 demo.py `--boot-dir` 會走 `physical()`，重新寫一份 RF_AUTH：joint 用 joint_authorize.py 的文字，tdm 用 p3-session 原文字。
  - 續期與 SUMMARY 段落也是每場各自的。
- **第 2 場起的 Serve：**
  - 核對 Serve 仍是第 1 場加入的唯一增量（`run{NN}_pre.json`），不再重加。
  - 新 V3 的手機後端綁同一個 127.0.0.1:18765。
  - V3 啟動指令與第 1 場相同：SEQ3_r 第 1 場與第 3 場的 TDM_CONFIG 只差 run_id。
- **每場結束後（最後一場除外）：**
  1. native 收據 `rx_enabled_after` 為 false、`cleanup_error` 為空。
  2. 讀回 A2 TRACK，必須是 ON、K=2，收據為 `A2_TRACK_ON_after_runNN.json`。
  3. 顯示「準備第 N 場（N/總數，--schedule …，秒數）？輸入 yes 繼續，no 收尾 (yes/no)」。輸入 yes 才繼續；輸入 no 或其他文字就正常收尾。
- **停止後續場次並提示斷電的條件：**任何一場 FAULT、RX 沒關、TRACK 讀回不符。CRC 失敗、DEGRADED、正常到時都不算 FAULT。最後一場仍走 demo-day 原本的收尾（RX 核對、TRACK post 讀回、Serve 移除）。
- **SEQUENCE.json 每場記錄：**
  - 場次序號與排程。
  - 距離開機的時間：開始、RF 授權起點、結束。基準是 UART 冷開機那一行，主機 CLOCK_MONOTONIC。
  - 終因、場後檢查結果，以及每一題的回答。
- **磁碟：**
  - 啟動時用「每場上限 × 場數」檢查可用空間，每個 V3 仍自己執行每場上限。
  - control.pcap 依增量計費（Retention 記初值），前面場次的 pcap 不會吃掉後面場次的額度。
  - 300 s＋續期 1 次時，每場 11,142 MiB，3 場合計 33,426 MiB。
- **SUMMARY 與 SHA256SUMS：**
  - 每場用 demo-day 原本的 summary() 產生一段，另存為 `SUMMARY_runNN.md` 與 `SHA256SUMS_runNN.txt`。
  - 再合併成 SUMMARY.md：開頭寫序列、門檻、合計磁碟，以及需要時的斷電提示，接著是各場段落。
  - SHA256SUMS.txt 涵蓋各場檔案、SEQUENCE.json 與場間收據。
- **手機：**
  - 配對碼屬於各場 V3，換場後要重新配對。
  - 手機頁收到 401／410 會清掉憑證並顯示配對框（web/phone/phone.js 第 42 行），所以不用重新載入，直接輸入 dashboard 上新的 PIN 或掃新的 QR。
- **`--shim-fault-run N`：**loopback 測試專用，只限 ota-offline 加 `--sequence`。它讓第 N 場的 V3 加上既有的 shim 參數 `--fault-burst 2`。

## 2. 回算（[RESCORE.json](RESCORE.json)，[scripts/rescore.py](scripts/rescore.py)）

- **做法：**30 個留有 S4 原始資料的 gate，各用三種方式重新評分：原 boot_gate.py、wrapper standard、wrapper weak-atten。輸出在 `rescore/<boot>/`；只讀舊收據，舊收據沒有改。
- **standard：**
  - 與原程式逐欄完全相同（verdict、reasons、SNR、各窗數值、tap、counts）。
  - 與舊收據比較：離散欄位相同，浮點數相對差 ≤ 1e-9。舊收據用較舊的 numpy 算，例如 EVM 9.949168117713645 對 …638。
- **weak-atten：**

| 開機 | 舊收據（standard） | weak-atten | SNR 中位數（dB） | EVM 最大（%） | 預期 |
|---|---|---|---|---|---|
| 12/24 BOOT02 | FAIL（SNR、EVM） | **PASS** | 21.757 | 10.682 | PASS |
| 12/24 BOOT03 | FAIL（SNR） | **PASS** | 22.421 | 8.067 | PASS |
| 12/24 BOOT05 | FAIL（SNR、EVM） | **PASS** | 21.700 | 10.441 | PASS |
| 12/16 BOOT01 | FAIL | FAIL | 12.499 | 29.367 | FAIL |
| 12/22 BOOT01 | FAIL | FAIL | 13.676 | 23.552 | FAIL |

- **其餘 25 個：**standard PASS 的在 weak-atten 下也都是 PASS。12/24 BOOT04 為 35.25 dB、2.19%。
- **這些只是回算。**12/24 BOOT02／03／05 的收據仍是 FAIL，那幾次開機沒有進行任何後續場次。

## 3. 測試

### 本期（[TESTS.json](TESTS.json)，[scripts/test_seq.py](scripts/test_seq.py)）

| 測試 | 結果 |
|---|---|
| unchanged_files | boot_gate.py、demo-day、p3-session、003 demo.py、native_joint2 的 SHA 不變；005 demo.py 與 c67f4faa0a 相同；runbooks、demo-day、p3-session、003、004 沒有 git 變更 |
| wrapper_profiles | standard 的 LIMITS 等於原值，weak-atten 為 20／14／20；不明的 profile（例如 direct0）被拒 |
| rescore | §2 |
| cli_guards | 下列情況都回 rc 2 並印出說明：`--sequence` 搭 conducted 或 offline、與 `--schedule` 同時給、項目不是 joint／tdm、超過 10 場、`--gate-profile direct0`、`--shim-fault-run` 用於實板或單場；12/23 的兩個錯誤訊息原文仍在 |
| weak_atten_joint（WJ2） | ota-offline joint 60 s：gate PASS（weak-atten），BOOT_GATE.json 與 S4_SCORE.json 記 profile 與門檻，SUMMARY 寫明，SECONDS_LIMIT，JPEG 35／RD 35，SHA rc 0 |
| weak_atten_tdm（WT） | ota-offline tdm 60 s：同上，JPEG 33／RD 34 |
| standard_default（SJ） | 不給 `--gate-profile`：standard、STANDARD，其他照舊 |
| sequence_three（SEQ3_r） | 見下 |
| sequence_no_before_second（SEQ_NO） | 第 2 場前答 no：只跑 1 場，`OPERATOR_NO_BEFORE_RUN_2`，rc 0，沒有斷電提示，RX 已關，Serve RESTORED，SHA rc 0 |
| sequence_fault_stops（SEQ_FAULT） | 第 2 場 FAULT（`P3_TX_FAULT_STOP_CAMPAIGN`）：第 3 場沒有開始（沒有第 3 個 R，也沒有「準備第 3 場」，plan 剩下 1 個 yes 沒用到），`STOPPED_IN_RUN_2`，rc 1。SUMMARY 與終端都有斷電提示，第 2 場 RX 已關，Serve RESTORED，沒有殘留 native，SHA rc 0 |

**SEQ3_r（`--sequence joint,tdm,joint`，各 60 s）：**
- 三場都以 SECONDS_LIMIT 結束，JPEG 40／32／37。
- 距離開機的時間：3.8→82.7 s、83.4→163.8 s、164.4→242.9 s。
- 第 1、2 場後都是 `RX_OFF_TRACK_ON`；兩次 TRACK 讀回都是 PASS，ON、K=2。
- 兩題「準備第 N 場」都答 yes。
- 整個開機只有一次 UART／tcpdump 就緒、一次 TRACK 題、一次換線題。
- Serve 的 `run02/03_pre` 與 `_added` 都等於第 1 場加入後的狀態；最後 `restored` 等於加入前。
- 第 1 場與第 3 場的 TDM_CONFIG 只差 run_id。
- SUMMARY 有 3 段。磁碟合計 20,373 MiB，即 3 × 6,791（60 s＋續期 1 次）。
- 手機每場都經 8443 重新配對（200）。前一場的 token 回 401 pairing required。之後每秒上傳一張，每場 57 張 200，場結束時 410。

### 12/23 回歸

- **結果：**`joint_v1_board_entry_20261223_001/scripts/test_joint2.py` 20／20 PASS，用最終版 demo-day-joint 跑。
- **第一次跑：**
  - 它把結果寫回該期 `TESTS.json`。我已用事先備份還原，與 commit c67f4faa0a 相同（`git diff` 無差異），本期結果另存為 REGRESSION_TESTS_1223.json。
  - 該次 mode_guard 失敗：它用 regex `MODES = \(` 找 MODES 那一行，而我把 `SEQUENCE_MODES = (` 放在前面。已把 `SEQUENCE_MODES` 移到 `MODES` 之後，行為沒有改變。
- **舊 SHA256SUMS：**該期 SHA256SUMS.txt 中 `scripts/demo-day-joint` 那一行現在不符，屬預期，因為本期修改了這個檔；該期版本在 c67f4faa0a。

### 其他保留的場次（不列入測試）

- **WJ：**手機檢查在 Serve 加入前就開始，回 ConnectionRefused。driver 已修正為等 8443 頁面可用。
- **WJ_r：**唯一一張手機 JPEG 撞上 20 fps 限制，回 409；之後 driver 加了重試。
- **SEQ3：**每場手機只上傳 1 張；配對後檔案 producer 被手機取代，所以每場只有 2 張 JPEG。流程本身三場都正常。
- 這三場的流程都完成，SHA rc 0。

### loopback 用的 demo-day-joint 版本

- 跑 loopback 時的檔案與最終版只差 `SEQUENCE_MODES` 這一行的位置：
  - 回推的 SHA：`b2fbfda5…`。
  - 最終版：`b7afe840…`。
- cli_guards 與 12/23 回歸是用最終版重跑的。

## 4. 執行指令（上板時；每一步都要使用者當場授權）

先照 [DEMO_DAY_A2_OTA.md](../../runbooks/p3_p0/DEMO_DAY_A2_OTA.md) §1 做 preflight，在終端 2 只看不動。conducted gate 時接 DAC → 10 dB → ADC；換線提示時改接雙 VERT2450。`--gate-profile weak-atten` 只在衰減器仍劣化時使用，換到正常衰減器後拿掉這個參數（回到 standard）。

**OTA joint**（終端 1，需 sudo）：
```bash
cd /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC
scripts/demo-day-joint --schedule joint --mode ota --image P3PDUA_A2 --gate-profile weak-atten \
  --k1 results/p3_card_a2_ota_20261215_001/put_K1.json \
  --ota-geometry "雙 VERT2450 直接接板約 13 cm、水平平放、彼此平行、指向遠離路由器" \
  --seconds 300 --upload-period 1.0 --keep 1000 --renewals 1
```

**OTA tdm：**同上，把 `--schedule joint` 換成 `--schedule tdm`。

**同一次開機連續多場：**把 `--schedule …` 換成 `--sequence joint,tdm,joint`，其他不變。每場後依提示輸入 yes 或 no。
- 可用空間至少要有 3 × 11,142 MiB 加 1 GiB。
- 每場會重新顯示手機配對碼，手機要重新配對。
