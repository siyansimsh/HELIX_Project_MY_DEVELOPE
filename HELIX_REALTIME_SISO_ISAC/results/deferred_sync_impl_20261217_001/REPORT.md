# 延後寫入（C 版本）實作與 loopback 驗證

- 日期：2026-12-17
- **12/23 demo 不使用。** 12/23 照現有的 `scripts/demo-day` 和 [DEMO_DAY_A2_OTA.md](../../runbooks/p3_p0/DEMO_DAY_A2_OTA.md) 執行。
- 使用者 12/17 的決定：
  - 採用放法甲：新增兩個檔，現有的 `scripts/demo-day`、`demo_prep_003/demo.py` 和 native 目錄一行都不改。
  - 依 [fsync_eval_20261217_001](../fsync_eval_20261217_001/REPORT.md) 選出的 C 版本實作。
- 範圍：
  - 只用 loopback：沒有上板，沒有 RF，沒有碰 SD 卡，沒有用 sudo，沒有動 tailscale serve。
  - ota-offline 會在 `127.0.0.1:8443` 開一個本地 TLS proxy，這是 demo-day 原本的離線預演行為。
- 使用說明：[DEFERRED_SYNC_NOTES.md](../../runbooks/p3_p0/DEFERRED_SYNC_NOTES.md)

## 1. 結論

| loopback，300 秒，ota-offline | 現有 `scripts/demo-day`（E2） | `scripts/demo-day-deferred --deferred-sync`（N3） | 差 |
|---|---|---|---|
| 暖態 JPEG 發布間隔 平均／p95 | 1.628／1.970 s | 0.725／0.876 s | **−0.903／−1.094 s** |
| image age 平均／p95 | 3.681／5.511 s | 1.694／1.969 s | −1.987／−3.542 s |
| JPEG／RD | 180／181 | 300／300 | |
| COMM CRC | 失敗 0／180 | 失敗 0／300 | |
| demo-day 的 SHA256SUMS.txt（`sha256sum -c`） | PASS（27 檔） | PASS（27 檔） | |
| 量測端 SHA256SUMS（8 檔） | PASS | PASS | |
| 逐事件核對 | PASS（receipt 361、frame 360、proof 180） | PASS（receipt 600、frame 599、proof 300） | |
| fsync 聯集／JPEG | 1,320 ms（Python 1,151、native 533） | 252 ms（Python 6.8、native 245） | |
| 磁碟忙碌度／寫入／flush | 72.5%／6.8 MB/s／20.9 次/s | 32.5%／13.1 MB/s／13.0 次/s | |
| 磁碟峰值 | 1,441 MiB | 2,387 MiB | |
| 終態 | STOPPED SECONDS_LIMIT | STOPPED SECONDS_LIMIT，`DURABILITY.json` syncfs PASS | |

- 新模式的發布間隔降低 0.90 s，和 C 組量測的 −0.84 s 一致。
- 兩場的 CRC、SHA256SUMS、逐事件核對全部通過。
- 續期 yes、續期 no、STOP 都在 loopback 實際觸發，而且確認這些呼叫是真的 fsync（第 4 節）。
- 現有 demo 用的 native、demo-day、demo_prep_003/demo.py 的 SHA，以及 demo-day 的 16 行參數定義，開始前和結束後都相同。
- 這些 PASS 都是在沒有發生主機當機的情況下得到的，只能證明程式行為和資料內容沒有改變，不能證明斷電時的安全性。
- 只有一場對一場，而且 loopback 沒有 RF，只能看相對差異。12/16 實板嚴格模式是 2.474 s，而且實板的手機上傳週期 1.0 s 是下限。

## 2. 改動

**新增的檔案。** 沒有修改任何既有的檔案。

| 檔案 | 行數 | 內容 |
|---|---|---|
| [results/demo_prep_004/demo.py](../demo_prep_004/demo.py) | 190 | 直接用 demo_prep_003 的 `parser()` 和 `run()`，加上 `--deferred-sync`（預設關閉，關閉時等於 003）。開啟時：<br>• 在 `run()` 之前把 `os.fsync`／`os.fdatasync` 換成有條件的版本，Telemetry 在 `run()` 裡才建立，所以拿到的是換過的版本；<br>• `run()` 回傳後（native 已結束、收據已寫完）還原真的 fsync，做一次 `syncfs(2)`；<br>• 寫 `DURABILITY.json`，內容是模式、每一次保留的呼叫、跳過次數和 syncfs 結果；<br>• syncfs 失敗時把結果和 `TDM_RECEIPT.json` 改成 `FAULT SESSION_END_SYNC_FAILED`。 |
| [scripts/demo-day-deferred](../../scripts/demo-day-deferred) | 145 | 把 `scripts/demo-day` 當模組載入，只替換它的模組層級名稱：`DEMO`、`disk_budget`、`Day`。`Day` 子類別覆寫 `stage` 和 `summary`：<br>• 一律做 P12：寫完 SHA256SUMS.txt 後 fsync 這個檔和 boot 目錄；<br>• 加 `--deferred-sync` 時：V3 改跑 demo_prep_004 並帶旗標；算 SHA256SUMS 之前再做一次 syncfs，失敗就列入「清理未完成」、結束碼非 0；`--disk-mib` 改用 `deferred_disk_budget`。 |
| [results/demo_prep_004/test_deferred.py](../demo_prep_004/test_deferred.py) | 339 | 24 項單元測試（第 3 節） |
| [runbooks/p3_p0/DEFERRED_SYNC_NOTES.md](../../runbooks/p3_p0/DEFERRED_SYNC_NOTES.md) | 93 | 使用說明，開頭註明「12/23 demo 不使用」 |

**保留嚴格 fsync 的項目。** 規則和 C 組量測時的 sitecustomize 相同：

- `demo_prep_003/lease.py` 發出的所有呼叫：LEASE、續期 yes／no、`request_stop`（也就是 STOP）。
- 檔名：
  - `LEASE.json`、`STOP_REQUEST.json`、`END.json`；
  - `authorizations/` 目錄與其中的檔案（`renew_N`、`declined_N`、`accepted_N`、`initial`）；
  - `RF_AUTH*`、`AUTHORIZATION*`；
  - 以上檔案在 atomic_json 階段的暫存名稱 `.<名稱>.<亂數>`。
- 緊接在保留檔案之後的那一次父目錄同步。
- 讀不到路徑的描述子。

**不受影響的部分：**
- native 是另一個程序，完全不受影響。RF 帳本、授權消費、P3 收據的 fsync 都維持嚴格。
- 實板的 `p3-session authorize` 也是另一個程序，同樣不受影響。
- CRC、SHA、descriptor 核對都沒有動。
- RF 額度沒有動：300 秒時是 300 SENSE、300 COMM、19,800 grids。測試裡有一項鎖住這組值。

**`disk_budget`（暫定，之後要用實板校正）：**
- COMM 張數取上傳週期的上限，也就是 1／`--upload-period`。
- 寫入速率依同比例放大：5.0 × (1/upload) ／ 0.4，1.0 s 時是 12.5 MiB/s。
- 例子：DEMO_DAY_A2_OTA.md 的參數（keep 1000、renewals 1）現行是 4,354 MiB，新模式是 10,789 MiB；預設參數現行是 2,048 MiB，新模式是 4,770 MiB。
- N3 的峰值是 2,387 MiB，在上限之內。

## 3. 單元測試（24 項全部通過）

`/home/lab609/.venv/bin/python3 -B results/demo_prep_004/test_deferred.py`

- **鎖住依賴（7 項）：**
  - SHA：demo-day、demo_prep_003 的 demo.py 和 lease.py、002b 的 telemetry.py、src 的 storage.py、native。
  - 簽名：`run(a)`、`parser()`、`request_stop(root, reason)`、`Lease.publish(self)`、`Day.__init__(self, args, stack)`、`Day.stage(self, cmd)`、`Day.summary(self, reason)`、`main()`、`disk_budget(seconds, extend, renewals, keep)`。
  - 原始碼錨點：
    - Telemetry 在 `run()` 內建立；
    - Telemetry 的 `__init__` 抓 `os.fsync`；
    - atomic_json 暫存檔的命名方式；
    - lease 的檔名；
    - `Day.v3` 的指令組法；
    - SHA256SUMS 的路徑；
    - `cleanup()` 在 `summary()` 之前。
  - 常數：RATE、GROUP、COMM_FRAMES、MARGIN、DEMO_DISK_MIB。
  - RF 額度。
- **保留規則（7 項）：**
  - 檔名表；
  - renew、declined、LEASE 保留，events 跳過；
  - lease.py 的 STOP；
  - lease.py 發出的任何呼叫；
  - 父目錄規則只套用在緊接著的下一次，而且只有保留的是檔案時才套用；
  - Telemetry 抓到的是包裝後的 fsync；
  - 讀不到路徑時維持嚴格。
- **收尾（3 項）：** syncfs PASS、真的呼叫一次 syncfs、syncfs 失敗時轉成 FAULT 並改寫收據。
- **demo-day-deferred（7 項）：**
  - 磁碟上限的數值；
  - **新模式的順序是 syncfs → summary → SHA256SUMS → P12 fsync；**
  - 嚴格模式只有 P12，沒有 syncfs；
  - syncfs 失敗會回報；
  - V3 指令會帶旗標，誤用舊 demo.py 時會報錯；
  - `main()` 已經切換 `DEMO` 之後的 V3 指令（N2 的回歸測試）；
  - `main()` 的參數處理和預設關閉。

## 4. loopback 驗證

### 4.1 續期 yes、續期 no、STOP（S1，直接跑 demo_prep_004/demo.py）

- **腳本：** [scripts/session_checks.py](scripts/session_checks.py)
- **參數：** `--seconds 70 --extend 30`，其餘和 C 組相同。
- **執行經過：**
  - 15.9 s：續期提示出現，回答 yes。native 寫出 `accepted_1`。
  - 45.9 s：第二次提示，回答 no，產生 `declined_2`。
  - 48.1 s：送 SIGINT，觸發 STOP。
  - 終態 `STOPPED CTRL_C`，JPEG 50 張，CRC 0／50。
- **核對（全部 PASS）：**
  - `DURABILITY.json` 保留了 23 次呼叫，全部成功：
    - `.renew_1.json.*` 和 `authorizations/`；
    - `.declined_2.json.*` 和 `authorizations/`；
    - `STOP_REQUEST.json`；
    - `.LEASE.json.*` 6 次，每次接父目錄；
    - `initial.json`；
    - 兩個 `END.json`。
  - syncfs PASS。跳過 3,675 次。
  - 這 23 次都能依路徑和時間對到 Telemetry 的 `python_fsync` 紀錄，耗時中位數 49.8 ms、最短 14.1 ms。跳過的呼叫中位數 0.012 ms。
  - native 的 trace：`accepted_1.json` fsync 的 rc 是 0（16.5 ms）；`RF_RESERVATIONS.tsv` 101 次，中位數 18.9 ms；native 全部 673 次的 rc 都是 0。
- **授權消費。** 只有實板（physical）模式才會由 native 寫 `RF_AUTH.json.consumed` 和 `AUTHORIZATION_CLAIM.json`，shim 模式不會產生，所以 loopback 測不到。新版本完全不改 native，這部分的 fsync 和現行相同。Python 端的授權紀錄 `authorizations/initial.json` 有實際保留。
- **核對標準改過兩次，紀錄在 SESSION_CHECK.json 的 `check_history`：**
  1. 第一版只用路徑比對 Telemetry。session 根目錄因父目錄規則保留了 1 次，其他幾百次都跳過，用路徑分不出來，結果 FAIL。
  2. 第二版改用路徑加時間比對，但要求跳過的呼叫 p99 < 1 ms。實測 p99 是 1.89 ms、最大 7.7 ms，原因是 32 個同步執行緒搶 GIL 和排程，不是寫進磁碟，結果 FAIL。
  3. 第三版改成「中位數 < 0.1 ms，且 p99 低於最快的那次保留呼叫」，結果 PASS。

### 4.2 現有 demo-day 對 demo-day-deferred（ota-offline，各 300 秒）

- **腳本：** [scripts/day_compare.py](scripts/day_compare.py)
- **方式：**
  - demo-day 要求互動終端，所以用 pty 驅動。S4 四題、A2 TRACK、換線題都回答 yes；續期題不回答，場次到期就結束。
  - JPEG 用既有的 localhost producer 從外部送入：`demo_prep_002b/producer.py` 的 `send`，送 30 張 fixture。
- **參數（兩場相同）：**

  ```
  --mode ota-offline --image P3PDUA_A2 --k1 tests/fixtures/a2_offline_K1.json --ota-geometry "loopback …"
  --seconds 300 --upload-period 1.0 --keep 1000 --renewals 1 --port 0
  ```

  `OPENBLAS_NUM_THREADS=1`，沒有 LD_PRELOAD 或 PYTHONPATH。
- **結果：** 見第 1 節。
- **N3 的順序核對：**
  - `TDM_RECEIPT.json` 寫在 syncfs 開始之前。
  - demo_prep_004 的 syncfs 耗時 0.021 s，demo-day-deferred 的 syncfs 耗時 0.015 s，終端有印出「場次結束 syncfs 完成」。
  - `SHA256SUMS.txt` 在 syncfs 結束 0.44 s 後才寫出。
  - SUMMARY 的第一行是「COMPLETE · 延後寫入 SESSION_END」。
  - 新模式的 A2 TRACK pre／set／post 全部 PASS，Serve RESTORED，RX enabled after False，和現有版本相同。

**中止和失敗的嘗試。** 都保留，沒有刪：

- **E1（現有 demo-day，15:34）：** 驅動沒處理 S4 的四題 yes/no，卡在第一題。我送 SIGINT 給自己啟動的 demo-day，它依原本流程收尾，SUMMARY 記錄「S4: SIGINT」，沒有進到 V3。
  - 留下：`runs/E1/` 和 `results/demo_day_shim_20261217_P3PDUA_A2_boot1/`。
  - 修正驅動後重跑為 E2。
- **N2（demo-day-deferred，15:41）：** 抓到實作的 bug。`stage()` 擋「誤用舊 demo.py」的防護是拿 `dd.DEMO` 比對，但 `main()` 已經先把 `dd.DEMO` 換成 004，所以 004 自己也被擋掉。
  - 結果 V3 沒有啟動，沒有 native，也沒有 RF。
  - demo-day 依原本流程收尾，SUMMARY 記錄「V3: deferred V3 must start demo_prep_004」，SHA256SUMS 仍然驗證通過。
  - 修正方式：載入時先存下 `DEMO_STRICT`，防護改和它比對；另外加一項回歸測試，模擬 `main()` 換掉 `DEMO` 後的狀態。
  - 留下：`runs/N2/` 和 `results/demo_day_shim_20261217_P3PDUA_A2_boot3/`。
  - 修正後重跑為 N3。
- **既有的錯誤訊息。** 每場收尾時都會印一段 `test_a2_track.py` 的 `OSError: Bad file descriptor`，是 loopback 模型關閉時接收執行緒的例外。現有 demo-day 的 E2 也有，不是這次改動造成的。

## 5. 開始前與結束後的核對

- **SHA：** 開始前和結束後，`results/ota_demo_001/native_a2/` 的 17 個檔、`scripts/demo-day`、`results/demo_prep_003/demo.py` 都相同：
  - native：`0d2d9499…`
  - demo-day：`2871c3da…`
  - demo.py：`8323b8b9…`
- **demo-day 參數：** 16 行 `add_argument` 定義前後完全相同。
- **沒改的文件：** DEMO_DAY_A2_OTA.md 和 DEMO_DAY_CHEATSHEET.md 沒有改。git status 裡沒有其他既有檔案被修改；工作樹原本就有的 `test-p3pd-live-rd`、`rd_loop.py` 修改沒有動。
- **埠與程序：**
  - 每場開始前和結束後，UDP 10000–10002、TCP 8765、18765、8443 都沒有被占用。
  - 結束後沒有 `p3_continuous_session` 在跑（用 `pgrep` 確認）。
  - 收尾時用 `ps | grep -c` 計數曾經得到 2，那是我自己 shell 的命令列，裡面含有這個字串，不是 native。

## 6. 檔案

**收入 commit：**
- 新增的 4 個檔（第 2 節）。
- `scripts/session_checks.py`、`scripts/day_compare.py`。
- `runs/S1_renew_yes_no_stop/{SESSION_CHECK.json, DURABILITY.json, demo.log}`。
- `runs/{E2,N3}/{METRICS.json, SHA256SUMS.txt, DEMO_DAY_SHA256SUMS_CHECK.json, DEMO_DAY_SUMMARY.md, POST.json, PRE.json, demo.log}`，以及 `runs/N3/DURABILITY.json`。
- `runs/N2/{DEMO_DAY_SUMMARY.md, DEMO_DAY_SHA256SUMS_CHECK.json, POST.json, PRE.json, demo.log}`。
- `runs/E1/{PRE.json, demo.log}`。

**留在本機、沒有收入 commit：**
- S1 的 session，約 405 MiB。
- demo-day 產生的 boot 目錄 `results/demo_day_shim_20261217_P3PDUA_A2_boot{1,2,3,4}`。
- V3 目錄：
  - `results/tdm3_ota_demo_demo_day_shim_20261217_P3PDUA_A2_boot2_…`（E2，1.5 GiB）
  - `results/tdm3_ota_demo_demo_day_shim_20261217_P3PDUA_A2_boot4_…`（N3，2.4 GiB）
- `runs/*/session`、`runs/*/boot` 這兩個符號連結，指向上面這些目錄。
