# fsync 延後寫入：C、D 組補充量測（loopback，不改原始碼）

- 日期：2026-12-17
- 前一份：[fsync_eval_20261216_001/REPORT.md](../fsync_eval_20261216_001/REPORT.md)，見第 5、7 節。那一份比較的是 A（嚴格）和 B（全部 fsync 變成空操作）。
- 使用者決定（12/17）：
  - 現在開始實作延後寫入，但 12/23 demo 一定用現有版本。
  - 實作前先跑 C、D 兩組，用結果選出最小改法。
  - 先回報選出的改法，等使用者看過才開始改程式。
- 範圍：純主機 loopback shim。沒有上板、沒有 RF、沒有碰 SD 卡、沒有用 sudo，也沒有動 tailscale serve。**沒有修改任何原始碼。**

## 1. 結論

**C 組（只改 Python）就夠，D 組多出的收益不值得現在重建 native。**

| 組別 | 內容 | 發布間隔平均（兩場） | 比 A 少 |
|---|---|---|---|
| A | 嚴格（現況） | 1.624 s | — |
| C | Python 只保留續期、STOP、授權的 fsync，native 維持嚴格 | 0.782 s | **−0.842 s** |
| D | C，再加上 native 只保留 RF 帳本、續期接受、授權消費與收據的 fsync | 0.580 s | **−1.044 s** |

- **C 組。**
  - 降低 0.842 s，超過 0.5 s 的門檻。
  - 改動只在 Python 端：demo.py 加 demo-day，不需要重建 native。
  - 符合決策規則的「建議實作」：收益 ≥ 0.5 s，而且改動 ≤ 3 個檔。
- **D 組。**
  - 只比 C 再少 0.20 s。
  - 代價是要新增 sync_trace、改 build_native.py、重建一次 native。
- **建議：** 先實作 C 版本。D 等 C 在實板上的數字出來後再評估。

**loopback 沒有 RF，只能看相對差異。** 12/16 實板 A 是 2.474 s，loopback A 是 1.62 s。實板上手機每 1.0 秒才上傳一張，所以實板的發布間隔不會低於 1.0 s。C、D 在實板上的絕對數字要另外驗證。

## 2. 方法

### 2.1 組別與順序

- **順序：** C1 → A1 → D1 → A2 → C2 → D2，交錯執行以減少前後漂移。
- **時間：** 2026-12-17 12:50–13:23。
- **參數：** 與 12/16 相同，只把秒數改成 300：

  ```
  demo_prep_003/demo.py --ota --ota-demo --windows 64 --image P3PDUA_A2 --keep 1000 --disk-mib 4096
                        --sense-every 1 --upload-period 1.0 --jpeg-tbs 1 --seconds 300 --extend 300 --port 0
  ```

  - 30 個 `--producer-jpeg` 輸入檔。
  - 不帶 `--boot-dir`，所以走 `OFFLINE_SHIM`。
  - stdin 是 pipe，所以續期提示不會有人回答。

### 2.2 攔截方式（外部攔截，不改原始碼）

C 和 D 都把 `PYTHONPATH` 指向一個只放了 [tools_record/sitecustomize.py](tools_record/sitecustomize.py) 的暫存目錄。

**Python 端（C、D 都用這個 sitecustomize）：**
- `os.fsync` 和 `os.fdatasync` 換成有條件的包裝，用 `/proc/self/fd` 取得路徑。
- **保留真的 fsync**（對應前份報告的 P9 與授權）：
  - 從 `demo_prep_003/lease.py` 發出的呼叫；
  - `LEASE.json`、`STOP_REQUEST.json`、`END.json`；
  - `authorizations/` 目錄以及其中的 `renew_N`、`declined_N`、`accepted_N`；
  - `RF_AUTH*`、`AUTHORIZATION*`；
  - 以上檔案在 atomic_json 階段的暫存名稱 `.<名稱>.<亂數>`；
  - 緊接在保留檔案之後、同一執行緒的那一次父目錄同步。
- 其他所有 Python 呼叫點直接返回。前份報告的 P1–P8 都在這個範圍內。

**native 端（只有 D 用）：**
- 用 LD_PRELOAD 載入 [tools_record/keepsync.c](tools_record/keepsync.c)，在 scratchpad 編譯，SHA `e19a3529…`，沒有收入 commit。
- 和 12/16 B 組一樣，由 sitecustomize 在 Popen 時附加到 capture.py 設定的 shim `LD_PRELOAD` 後面。
- **保留真的 fsync**：
  - `RF_RESERVATIONS.tsv`（N1）；
  - `accepted_*`（N9）；
  - `*.consumed`、`AUTHORIZATION_CLAIM.json`、`P3_SESSION_RECEIPT.json`（N10）；
  - 緊接在這些檔案之後的父目錄同步。
- 其他 native 呼叫點（N2–N8、N11）直接返回。
- native 從 libc 只匯入 `fsync`（`nm -D`），所以只包裝這一個符號。

**保留紀錄：** 每次保留的呼叫都記進 `runs/<場次>/KEEP_SYNC.tsv`，彙總在 `KEEP_SYNC.json`。

**先用測試檔驗證過兩個工具。**
- 第一版的父目錄規則太寬：同步 `authorizations/` 目錄後，下一次無關的根目錄同步也被保留。
- 修正後改成：只有保留的是一般檔案時才記下父目錄，而且只套用在緊接著的下一次呼叫。
- 這次六場用的是修正後的版本。

## 3. 結果

**欄位定義**和前份相同：
- 暖態窗：第 2 張到最後一張成功發布的 JPEG。
- fsync：Python 與 native 合計的時間聯集，換算成每張 JPEG。
- 磁碟：暖態窗內 nvme0n1 整個裝置的數值。

| 場次 | 組別 | JPEG／RD | 暖態窗（s） | 發布間隔 平均／p95（s） | image age 平均／p95（s） | fsync 聯集／JPEG（ms） | 其中 native（ms） | 磁碟忙碌度 | 寫入 MB/s | flush/s | CRC 失敗 | SHA256SUMS | 逐事件核對 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C1 | C | 300／300 | 244 | 0.825／1.139 | 1.957／2.576 | 343 | 338 | 35.2% | 11.8 | 12.0 | 0／300 | PASS（8 檔） | PASS |
| A1 | A | 180／180 | 289 | 1.633／2.020 | 3.709／4.451 | 1,301 | 531 | 71.1% | 6.9 | 21.9 | 0／180 | PASS（8 檔） | PASS |
| D1 | D | 300／300 | 173 | 0.582／0.685 | 1.361／1.546 | 66 | 59 | 11.6% | 14.3 | 4.5 | 0／300 | PASS（8 檔） | PASS |
| A2 | A | 182／182 | 289 | 1.614／1.932 | 3.656／4.227 | 1,289 | 531 | 68.2% | 6.9 | 21.9 | 0／182 | PASS（8 檔） | PASS |
| C2 | C | 300／300 | 219 | 0.739／0.884 | 1.726／1.954 | 259 | 253 | 32.8% | 13.0 | 12.9 | 0／300 | PASS（8 檔） | PASS |
| D2 | D | 300／300 | 172 | 0.578／0.687 | 1.353／1.515 | 63 | 56 | 10.6% | 14.3 | 4.0 | 0／300 | PASS（8 檔） | PASS |

**兩場平均：**

| | A | C | D | C−A | D−A |
|---|---|---|---|---|---|
| 發布間隔平均 | 1.624 | 0.782 | 0.580 | **−0.842** | **−1.044** |
| 發布間隔 p95 | 1.976 | 1.012 | 0.686 | −0.964 | −1.290 |
| image age 平均 | 3.683 | 1.842 | 1.357 | −1.841 | −2.326 |
| image age p95 | 4.339 | 2.265 | 1.530 | −2.074 | −2.809 |
| fsync 聯集／JPEG（ms） | 1,295 | 301 | 64 | −994 | −1,231 |
| 磁碟忙碌度（%） | 69.6 | 34.0 | 11.1 | −35.6 | −58.5 |

**核對：**
- 六場的 CRC 都是 0 失敗，DEGRADED 都是 0。
- 終態都是 `STOPPED SECONDS_LIMIT`，結束碼都是 0。
- SHA256SUMS（8 檔）：依 demo-day 的檔案清單產生，再跑 `sha256sum -c`，六場都 PASS。
- 逐事件核對：receipt、window_census、rd、frame、decoder_proof 的路徑、大小和 SHA 都一致，六場都 PASS。C、D 組各檢查 receipt 600、frame 599、decoder_proof 300。
- 和前份一樣，這些 PASS 都是在沒有發生主機當機的情況下得到的，只能證明程式行為和資料內容沒有改變，不能證明斷電時的安全性。

**保留的 fsync（KEEP_SYNC.json）：**
- C 每場 12 次，全部成功：
  - LEASE.json 3 次；
  - `authorizations/initial.json` 和目錄；
  - session 根目錄 4 次；
  - 兩個 `END.json` 和它們的目錄。
- D 每場 616 次，全部成功：
  - 除了 C 那 12 次之外，還有 native 的 `RF_RESERVATIONS.tsv` 601 次；
  - `P3_SESSION_RECEIPT.json` 和它的目錄；
  - 根目錄 1 次。
- D 的 N1 仍是真的 fsync：601 次合計 17.8 s，平均約 30 ms。A 是 361 次合計 49.0 s，平均約 136 ms。差別來自 D 的磁碟幾乎空閒。

**觀察：**
- **C 的 native 仍會阻塞。** C 只拿掉 Python 端，native（N1–N7）仍是逐一執行的 fsync，每張 JPEG 253–338 ms，單次最長 0.93–1.10 s。這也是 C 兩場差異較大的原因：發布間隔 0.825 和 0.739 s，p95 1.139 和 0.884 s。D 兩場只差 0.004 s。
- **快的組先用完預算。** RF 預算是每授權秒 1 個 SENSE 加 1 個 COMM，所以 300 秒的場次有 300 個 SENSE 和 300 個 COMM。C 約在 245 秒前、D 約在 175 秒前就用完，之後閒置到 300 秒。暖態窗仍然都至少 172 秒，滿足「至少 120 秒」。
- **磁碟峰值。** A 是 1,432／1,448 MiB（180 張），C、D 都是 2,385 MiB（300 張），每張約 8 MiB，三組相同。`--keep 1000` 時不會淘汰，所以峰值和 JPEG 張數成正比，和組別無關。換算成每秒的寫入量：A 約 4.9 MiB/s，C 約 9.7–10.9 MiB/s，D 約 13.8 MiB/s。

## 4. 沒有覆蓋到的保留路徑

loopback 沒有人回答續期提示，也沒有 STOP 請求或授權檔消費（shim 模式），所以下列保留規則**這六場沒有實際觸發**：

- Python：`renew_N`、`declined_N`、`STOP_REQUEST.json`
- native：`accepted_N`（N9）、`*.consumed`、`AUTHORIZATION_CLAIM.json`（N10）

這些規則只用第 2.2 節的測試檔驗證過。實作時要針對這些路徑寫專門的測試，例如用 ota-offline 回答續期 yes／no，或送出 STOP 請求。

## 5. 選出的最小改法：C 版本（只改 Python）

**符合使用者 12/17 的實作規則：**
- 參數預設關閉。開啟時中途不 fsync，場次結束時 `syncfs` 一次，之後才算 SHA256SUMS。
- 續期、STOP、授權保留嚴格 fsync。
- RF 帳本（N1）在 native 端，C 版本完全不碰它，所以它本來就維持嚴格。
- CRC、SHA 檢查完全不動。

**內容：**
- **Python 端：** 依前份報告第 3.2 節，在 Telemetry 建立前換成有條件的 `os.fsync`，保留規則與本次 sitecustomize 相同。場次收尾時（native 結束之後）：
  1. 對 session 根目錄所在的檔案系統做一次 `syncfs`；
  2. 檢查回傳值，失敗就把終態寫成 FAULT；
  3. 把模式（`durability`）和收尾 sync 的耗時記進收據。
- **P12：** demo-day 寫完 `SHA256SUMS.txt` 後 fsync 檔案和目錄。只在新模式加，現有 demo 用的路徑不動。
- **`disk_budget`：** 目前的模型是 `RATE_MIB_S=5.0`、`COMM_FRAMES_S=0.4`，來自 12/14 BOOT02 的嚴格模式。新模式下循環變快，提議改成：
  - `COMM_FRAMES_S` 取上傳週期的上限 `1/upload_period`，1.0 s 時是 1.0 frame/s；
  - `RATE_MIB_S` 依同樣比例放大：5.0 × 1.0／0.4 = 12.5 MiB/s。

  以預設 300 秒、keep 8 計算：嚴格模式是 max(2048, 1957) = 2048 MiB，新模式約 4,770 MiB。這是保守的上界，實際值要用實板量測校正。
- **native：** 不重建，沿用 `results/ota_demo_001/native_a2/p3_continuous_session`，所以不會產生新的 native 路徑。如果日後要做 D，新的 native 一定建在新目錄，不覆蓋現有檔案。

**檔案的放法：等使用者決定。** 第 6 節列了兩種放法。

**估計：**
- Python 約 40–50 行，demo-day 端約 25–35 行，另加測試。
- loopback 驗證：嚴格模式和新模式各跑 A／B 兩場，比較發布間隔、SHA256SUMS、CRC。
- 實作前後都要核對現有 demo 用的 native、demo.py、demo-day 的 SHA 沒有改變。

**可能出錯的地方：** 和前份報告第 3.6 節相同。C 版本不碰 native，所以第 5 點「native 重建的風險」不適用。

## 6. 待使用者決定：新版本放在哪裡

使用者的規則同時要求「12/23 一定用現有版本」和「現有 demo 用的版本不動」，有兩種放法：

- **甲：新檔，現有檔一行不動（建議）。**
  - 新增 `results/demo_prep_004/demo.py`：薄包裝，換好 `os.fsync` 之後執行 demo_prep_003 的 `run`，收尾做 `syncfs`，並另寫一份 `DURABILITY.json` 收據。
  - 新增 `scripts/demo-day-deferred`：把 demo-day 當模組載入，只換三處：demo.py 路徑、`disk_budget`、SHA256SUMS 之後的 fsync（P12）。
  - 優點：`scripts/demo-day` 和 `demo_prep_003/demo.py` 的 SHA 都不會變，12/23 用的就是 12/16 彩排過的檔案，可以用 SHA 證明。
  - 共 2 個新檔。
  - 風險：包裝層依賴 demo-day 和 demo.py 內部的函式名稱，所以要用測試鎖住這些名稱。
- **乙：在原檔加參數。**
  - `scripts/demo-day` 加 `--deferred-sync`（預設關閉），開啟時改用 demo_prep_004/demo.py，並套用新的 `disk_budget` 和 P12。
  - 優點：只有一個入口，比較直觀。
  - 缺點：12/23 跑的 demo-day 不再是 12/16 彩排時的同一個檔案，只能說預設行為不變，不能用 SHA 證明它是同一個檔。

## 7. 開始前與結束後的核對

- **埠：** 開始前和每場前後，UDP 10000–10002、TCP 8765／18765 都沒有被占用。每場開始前和結束後都沒有 `p3_continuous_session` 在跑。
- **現有檔案的 SHA：** 開始前和結束後都比對了 `results/ota_demo_001/native_a2/` 的 17 個檔、`scripts/demo-day`、`results/demo_prep_003/demo.py`，全部一致：
  - native `p3_continuous_session`：`0d2d9499…`
  - demo-day：`2871c3da…`
  - demo.py：`8323b8b9…`
- **demo-day 的參數：** 16 行 `add_argument` 定義前後完全相同。
- **主機狀態：** 只看不動。其他帳號有常駐程序在跑（約 20–30% CPU），沒有碰它們。每場開始前，10 秒閒置基準是磁碟忙碌度 1.6–10.1%、寫入 0.3–2.2 MB/s。

## 8. 檔案

| 路徑 | 內容 |
|---|---|
| [scripts/ab_run.py](scripts/ab_run.py) | 執行器，從 fsync_eval_20261216_001 複製後改為 A、C、D 三組，預設 300 秒 |
| [scripts/measure.py](scripts/measure.py)、[scripts/classify_trace.py](scripts/classify_trace.py) | 同前份，未修改 |
| [scripts/summarize.py](scripts/summarize.py) | 彙總成 CD_RESULTS.json，加上 KEEP_SYNC.json |
| [tools_record/](tools_record/) | C、D 實際使用的 sitecustomize.py（SHA `15bab774…`）和 keepsync.c（SHA `55545ed8…`） |
| [CD_RESULTS.json](CD_RESULTS.json) | 六場的參數、環境、前後檢查與全部指標 |
| `runs/<場次>/{METRICS.json, FSYNC_SITES.json, KEEP_SYNC.json, SHA256SUMS.txt, POST.json, demo.log}` | 每場結果 |

**留在本機、沒有收入 commit 的：**
- 每場的 `session/`：共 13,086,633,984 B，約 12.2 GiB；A 約 1.4 GiB，C、D 約 2.3 GiB。
- `PRE.json`：含其他帳號的程序清單。
- `KEEP_SYNC.tsv`：內容已彙總在 KEEP_SYNC.json。
