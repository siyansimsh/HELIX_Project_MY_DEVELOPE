# 延後寫入（--deferred-sync）實板 A/B：2026-12-21

- 日期：2026-12-21 18:48–19:34，ZCU208，卡片 P3PDUA_A2（BOOT `9a90142c…9334`），沒有換卡、沒有寫 SD。
- 前置：
  - [DEFERRED_SYNC_NOTES.md](../../runbooks/p3_p0/DEFERRED_SYNC_NOTES.md)：延後寫入模式的說明。
  - [fsync_eval_20261217_001](../fsync_eval_20261217_001/REPORT.md)：loopback 量測，選定 C 版本。
  - [deferred_sync_impl_20261217_001](../deferred_sync_impl_20261217_001/REPORT.md)：實作與 loopback 驗證。
- 開機紀錄：[LAB_20261221_SUMMARY.md](../../docs/LAB_20261221_SUMMARY.md)。
- **12/23 demo 照舊使用現有的 `scripts/demo-day`。** 本報告不改變這個決定。

## 1. 結論

| 項目 | boot1 嚴格（`demo-day`） | boot3 延後寫入（`demo-day-deferred --deferred-sync`） | 差（boot3−boot1） |
|---|---|---|---|
| 暖態 JPEG 發布間隔 平均／p95 | 2.612／3.426 s（n=109） | 1.609／2.406 s（n=180） | −1.003／−1.020 s |
| image age 平均／p95 | 4.110／4.939 s（n=111） | 2.536／3.323 s（n=182） | −1.574／−1.616 s |
| fsync 聯集，每張 JPEG（暖態窗） | 1,681 ms | 476 ms | −1,205 ms |
| 　其中 Python 聯集 | 1,359 ms | 6.8 ms | −1,352 ms |
| 　其中 native 合計 | 856 ms | 469 ms | −387 ms |
| 磁碟忙碌度（nvme0n1 整機，暖態窗） | 56.0% | 27.6% | −28.4 點 |
| JPEG／RD（300 秒） | 111／118 | 182／189 | — |
| COMM CRC 失敗 | 1／112（0.89%） | 4／186（2.15%） | 見第 4 節 |
| DEGRADED | 21／234（8.97%） | 42／376（11.17%） | 見第 4 節 |
| SHA256SUMS（開機目錄） | PASS（29 檔） | PASS（29 檔） | — |
| 拒絕續期 `declined_1.json` | 有，`decision: no` | 有，`decision: no` | — |
| 收尾 `syncfs` | — | PASS，0.053 s | — |

- **延後寫入在實板上跑通了。**
  - 授權、續期拒絕、收尾、SHA 都正常。
  - `syncfs` PASS，保留的 fsync 有 16 次，0 次失敗。
  - 拒絕續期的收據 `declined_1` 也走了保留的 fsync。
- **計時方向和 loopback 一致。**
  - loopback 的 C−A 是 −0.842 s（12/17），這次實板是 −1.003 s。
  - fsync 每張 JPEG 少了 1,205 ms，大部分來自 Python 端（1,359 → 6.8 ms）。native 端仍然逐一阻塞，每張 469 ms。
- **這只是單次比較，不能歸因：**
  - 兩種模式各只跑一場。
  - 兩場都是 OTA，通道不受控制。
  - 兩場的開機品質不同（gate SNR 26.5 vs 28.6 dB），時段也不同，其他帳號的 I/O 也在變。
  - 所以本表的差異，包括 CRC、DEGRADED 以及計時，**都不能歸因到延後寫入**。
  - fsync 時間是這次改動直接作用的量，量到的減少和機制相符；但端到端的間隔和年齡，仍然只是一次比較。
- **「拒絕續期」改為已在實板驗證**（第 5 節）。
  - 12/16 BOOT03 只驗證了 yes 路徑，no 沒有紀錄。
  - 今天嚴格模式和延後寫入模式各驗證一次 no。
  - 舊文件不改，結論只寫在本報告和 LAB_20261221_SUMMARY。

## 2. 場次與條件

**三場共同條件：**
- 卡片：A2 BOOT `9a90142c`。
- K1：[put_K1.json](../p3_card_a2_ota_20261215_001/put_K1.json)。
- 天線：OTA，雙 VERT2450 直接接板約 13 cm，水平平放、彼此平行、指向遠離路由器。
- 參數：`--seconds 300 --upload-period 1.0 --keep 1000 --renewals 1`。
- 每場前都冷開機，並通過 conducted gate。

| 場次 | 入口 | 結果 | 列入比較 |
|---|---|---|---|
| boot1 | `scripts/demo-day` | 300 秒，`SECONDS_LIMIT`；續期答 no | 是（嚴格） |
| boot2 | `scripts/demo-day-deferred --deferred-sync` | 手機沒連上，JPEG 0。操作者按 dashboard 停止，`DASHBOARD_STOP` | **否** |
| boot3 | `scripts/demo-day-deferred --deferred-sync` | 300 秒，`SECONDS_LIMIT`；續期答 no | 是（延後寫入） |

- **boot2 不列入比較。**
  - 依操作者回報，手機沒有連上。收據顯示相機收到 0 張（`ingress/RECEIPT.json` 的 `camera.accepted` 為 0），有 16 筆 `CAMERA NO_INPUT_HOLD`，COMM 0。
  - RF 在 19:22:32 開始，17.5 秒後被 dashboard 停止，共發了 SENSE 17 個 burst、1,088 grids。RX 已關、Serve RESTORED。
  - 收據無法判斷手機為什麼沒連上。
  - 收尾 `syncfs` PASS（0.063 s），保留的 fsync 9 次，0 次失敗，其中有 `STOP_REQUEST.json`。所以 **STOP 的保留規則也在實板觸發過一次**。
- **檔案身分。**
  - boot1 和 boot3 都執行 `results/ota_demo_001/native_a2/p3_continuous_session`（依 `p3_run/engine/executed_command.txt`）。
  - 整理時（12/21 lab 後）的 SHA：
    - native：`0d2d9499…`
    - demo-day：`2871c3da…`
    - `demo_prep_003/demo.py`：`8323b8b9…`
    - 以上都和 test_deferred.py 鎖定的值相同。
  - boot2、boot3 的 `DURABILITY.json` 記錄的入口是 `demo_prep_004/demo.py`（`dd6d57fc…`），base 是 `demo_prep_003/demo.py`（`8323b8b9…`）。
  - boot1 沒有 DURABILITY.json，SUMMARY 也沒有「延後寫入」字樣，和嚴格入口相符。

## 3. 方法

- **分析腳本：**[scripts/analyze.py](scripts/analyze.py)。
  - 對三場 session 只讀，所有輸出寫在本目錄。
  - 結果存在 `ANALYSIS.json`。
- **量測：**用 [measure.py](../fsync_eval_20261217_001/scripts/measure.py)（fsync_eval_20261217_001）量 boot1、boot3，方法和 12/17 loopback 相同。
  - `runs/<場次>/session` 是指向 V3 root 的符號連結。
  - 每場的輸出：`runs/<場次>/METRICS.json`，以及 session 部分的 `SHA256SUMS.txt`。
- **暖態窗：**第 2 張到最後一張成功發布的 JPEG。boot1 是 284.7 s，boot3 是 289.7 s。
- **fsync 的算法：**
  - Python 端取 `HOST_TIMES.jsonl` 的 `python_fsync` 列，native 端取 `native_sync.tsv`，都裁切到暖態窗。
  - 「聯集」是把重疊的時間只算一次。
  - 延後寫入模式下，被跳過的呼叫也會記成一列，耗時接近 0。
- **磁碟：**取 `SYSTEM.jsonl`（約 1 Hz）中 nvme0n1 整個裝置的差值。
  - 這個值包含 tcpdump、UART 記錄器和其他帳號的 I/O。
  - 兩場結束時的 loadavg 都約 11。
- **SHA：**在三個開機目錄各跑一次 `sha256sum --quiet -c SHA256SUMS.txt`。

## 4. 結果

### 4.1 SHA256SUMS

| 場次 | 開機目錄 `sha256sum -c` | measure.py session 部分 | 逐事件核對（路徑、大小、SHA） |
|---|---|---|---|
| boot1 | PASS，29 檔，rc 0 | PASS，7 檔 | PASS：receipt 234、window_census 234、rd 236、frame 231、decoder_proof 112 |
| boot2 | PASS，28 檔，rc 0 | — | — |
| boot3 | PASS，29 檔，rc 0 | PASS，7 檔 | PASS：receipt 376、window_census 376、rd 377、frame 374、decoder_proof 186 |

boot2 比其他兩場少一檔，是因為沒有 `REPLACED.jsonl`：那一場沒有收到任何相機 JPEG，所以沒有取代紀錄。

### 4.2 計時、fsync、磁碟

| 項目 | boot1 嚴格 | boot3 延後寫入 |
|---|---|---|
| 暖態 JPEG 發布間隔 平均／p95／最大 | 2.612／3.426／6.552 s | 1.609／2.406／3.645 s |
| 全場 JPEG 發布間隔 平均／p95（SUMMARY） | 2.612／3.418 s（n=110） | 1.608／2.403 s（n=181） |
| COMM 循環 暖態 平均／p95 | 2.498／3.178 s | 1.566／2.104 s |
| image age 平均／p95／最大 | 4.110／4.939／8.252 s | 2.536／3.323／6.172 s |
| fsync 聯集 暖態合計 | 183.2 s（暖態窗的 64%） | 85.6 s（暖態窗的 30%） |
| fsync 聯集／JPEG | 1,681 ms | 476 ms |
| Python：暖態呼叫數／聯集／JPEG | 7,914／1,359 ms | 12,926／6.8 ms |
| native：暖態呼叫數／合計／JPEG | 1,497／856 ms | 2,416／469 ms |
| 單次最長 Python／native | 1,336／1,170 ms | 155／1,263 ms |
| 磁碟忙碌度 | 56.0% | 27.6% |
| 寫入 MB/s、flush/s、寫入 await | 8.0、15.1、21.0 ms | 11.7、7.0、6.2 ms |
| 取代（相機張未被取走就被新張取代） | 178 | 109 |

- **參考 12/16 BOOT03（實板嚴格，600 秒）：**暖態間隔 2.477 s、fsync 1,608 ms/JPEG、磁碟 56.6%。boot1 和它接近。
- **boot3 的間隔仍高於手機上傳週期 1.0 s。** native 端每張 469 ms 的 fsync 仍在序列路徑上；這部分是 12/17 報告的 D 版本要處理的，本次不做。

### 4.3 磁碟用量（用來校正 disk_budget）

| 場次 | storage 峰值 | 磁碟上限 | 占比 | 峰值／300 秒 |
|---|---|---|---|---|
| boot1 | 1,767.7 MiB | 4,354 MiB | 40.6% | 5.9 MiB/s |
| boot3 | 2,873.6 MiB | 10,789 MiB | 26.6% | 9.6 MiB/s |
| boot2（17.5 秒，無 JPEG） | 210.8 MiB | 10,789 MiB | 2.0% | — |

- `deferred_disk_budget` 用 12.5 MiB/s 當作暫定上界。boot3 實測是 9.6 MiB/s，**低於這個上界**。
- 這只是一個資料點，現在不改模型。
- 兩場都沒有淘汰（retired 0）。

### 4.4 RF 用量

| 場次 | RF 期間 | SENSE／COMM／grids（上限 300／300／19,800） |
|---|---|---|
| boot1 | 19:06:08.472 → 19:11:08.472（300 s） | 118／116／7,784 |
| boot2 | 19:22:32.056 → 19:22:49.530 STOP（17.5 s） | 17／0／1,088 |
| boot3 | 19:28:45.275 → 19:33:45.275（300 s） | 189／187／12,470 |

- 兩場的 RF 預算都沒有用完，所以 loopback 報告提到的「循環變快、預算提早用完」這次沒有發生。
- 三場結束後 `rx_enabled_after` 都是 false，Serve 都是 RESTORED，記錄器退出碼都是 uart 0、pcap 0。

### 4.5 CRC 與 DEGRADED（附分母）

| 指標 | 分母 | boot1 | boot3 |
|---|---|---|---|
| COMM CRC 失敗 | 做過 CRC 判定的 COMM（`crc.decoded`） | 1／112 = **0.89%**（#108） | 4／186 = **2.15%**（#39、#231、#341、#349） |
| CRC 連續最大（停場門檻 5） | — | 1 | 1 |
| DEGRADED 合計 | SENSE＋COMM 事件（不含 CAMERA 事件） | 21／234 = **8.97%** | 42／376 = **11.17%** |
| SENSE DEGRADED（窗數不完整） | SENSE 事件 | 16／118 = 13.6% | 37／189 = 19.6% |
| 缺少的 SENSE 窗 | SENSE 事件 × 64 窗 | 164／7,552 = 2.17% | 65／12,096 = 0.54% |
| COMM DEGRADED | COMM 事件 | 5／116 = 4.3%（PARTIAL_HOLD 4、CRC_GAP_HOLD 1） | 5／187 = 2.7%（CRC_GAP_HOLD 4、PARTIAL_HOLD 1） |

- **口徑。**
  - TDM_RECEIPT 的 `degraded` 是全部事件中 `state=DEGRADED` 的數目：boot1 21、boot3 42，和 SUMMARY 一致。
  - `events` 欄位（236、377）包含 CAMERA 事件（2、1），這些不是 RF 事件，所以分母排除。
  - CRC 的分母和 SUMMARY 相同，用 `decoded`。PARTIAL_HOLD 的 COMM 不做 CRC 判定，所以不在分母裡。
- **SENSE 缺窗的分布。**
  - boot1：有 3 個 burst 缺 42–48 窗，占 164 窗中的 137；其餘 13 個缺 1–8 窗。
  - boot3：37 個 burst 都只缺 1–10 窗，大多是 1–2 窗。
  - 兩場的 `missing_iq` 都是 0。
- **A2 TRACK（set→post，只報告）：**
  - boot1：Δ misses 63、losses 23、early 31、late 115。
  - boot3：Δ misses 64、losses 9、early 163、late 155。
  - pre／set／post 三場都 PASS。
- **不能歸因。** 各場只跑一次、OTA、通道不受控，CRC 和 DEGRADED 的差異**不能歸因到延後寫入**。
  - 延後寫入不改 native、RF、CRC 判定，也不改 descriptor 核對（DEFERRED_SYNC_NOTES 第 2 節）。
  - boot3 的循環比較快，同樣 300 秒內事件較多，暴露在通道變動下的機會也較多。

### 4.6 收尾 syncfs 與保留的 fsync（DURABILITY.json）

| 場次 | `syncfs.status` | 耗時 | 保留的呼叫（失敗） | 跳過的呼叫 | 保留項目 |
|---|---|---|---|---|---|
| boot3 | **PASS**（rc 0） | **0.053 s** | 16（0） | 13,207 | LEASE.json ×4、`initial.json`、**`declined_1.json`**、`authorizations/` 目錄、END.json ×2、encoder、session 根目錄 |
| boot2 | PASS（rc 0） | 0.063 s | 9（0） | 283 | LEASE.json、`initial.json`、**`STOP_REQUEST.json`**、`authorizations/`、END.json ×2、encoder、session 根目錄 |

- 實板上的 `syncfs` 耗時（0.05–0.06 s）落在 loopback 的範圍內（0.02–0.17 s）。這段在 RF 停止之後才執行。
- **boot3 有兩次 `syncfs`，兩個數字量的不是同一段（依程式碼確認）：**
  - **DURABILITY.json 的 0.053 s：**V3 程序內的那一次。
    - 程式：`results/demo_prep_004/demo.py` 的 `finish()`（第 133–149 行）。
    - 時機：`v3.run(a)` 返回後執行，這時 native 已結束、收據已寫完。
    - 量法：`time.monotonic_ns()` 夾住 `syncfs(root)`，對象是 V3 root 所在的檔案系統。
  - **終端印出的 0.029 s：**demo-day-deferred 的那一次。
    - 程式：`scripts/demo-day-deferred` 的 `DeferredDay.summary()`（第 93–98 行）。
    - 時機：比前一次晚。V3 程序結束後，demo-day 先執行 `cleanup()`（停 V3、還原 Serve、停 UART／tcpdump 記錄器），再呼叫 `summary()`；這次 `syncfs` 在 SUMMARY.md 和 SHA256SUMS.txt 寫出之前。
    - 量法：`time.monotonic()` 夾住 `syncfs(boot)`，對象是開機目錄所在的檔案系統。
  - **兩次是同一個檔案系統**（兩個目錄的 `st_dev` 都是 66306）。所以第二次刷的是第一次之後新寫入的資料，例如 DURABILITY.json、Serve 快照、記錄器最後的寫入，以及同時間其他程序的寫入。
  - **0.029 s 只出現在終端**，沒有寫進任何收據；這個值取自操作者記錄的終端輸出。
- `TDM_RECEIPT.json` 不是 `FAULT SESSION_END_SYNC_FAILED`，兩場的 SUMMARY 都沒有「清理未完成」。

## 5. 拒絕續期：已在實板驗證

| 場次 | 續期提示 | 答 `no` | `declined_1.json` | LEASE 寫入（相對期限） | 結束 |
|---|---|---|---|---|---|
| boot1 嚴格 | 19:10:08.472 | 19:10:12.703（提示後 4.23 s） | 有：`decision: no`、`number: 1`、`schema: P3_DEMO_RENEWAL_V3`，`previous_deadline_ns` 等於期限 | −59.963 s（RENEWAL_DUE）、−55.725 s（DECLINED）、+0.051 s（EXPIRED） | `SECONDS_LIMIT`，LEASE `EXPIRED` |
| boot3 延後寫入 | 19:32:45.275 | 19:33:22.753（提示後 37.48 s） | 有：內容欄位同上 | −59.986 s、−22.478 s、+0.001 s | `SECONDS_LIMIT`，LEASE `EXPIRED` |

- **兩場的 `authorizations/` 底下都只有 `initial.json` 和 `declined_1.json`**，沒有 `renew_*`、`accepted_*`，所以沒有生效的續期。
- **LEASE 的狀態是從寫入時間推回來的。** lease.py 每次寫 LEASE 都會 fsync，並留下一列 `python_fsync`：
  - 第 2 次寫入緊接在 `declined_1` 確認之後，依程式碼是 `DECLINED`。
  - 最後一次寫入在期限時，是 `EXPIRED`。
  - LEASE 只保留最後狀態，所以 `DECLINED` 這一步是依時間和程式碼推得的，不是直接讀到的。
- **對照 12/16 BOOT03 第 4 節：**
  - 當時 yes 路徑已驗證，no 沒有紀錄。
  - 今天兩種模式都留下了 `declined_1.json`，場次也在原期限以 `SECONDS_LIMIT` 結束。
  - **「拒絕續期未測」改為「已在實板驗證」（嚴格、延後寫入各 1 次）。** 舊文件（LAB_20261216_SUMMARY 等）不改。
- **延後寫入模式下，`declined_1.json` 是保留 fsync 的項目之一（第 4.6 節）。** loopback 的「沒有覆蓋到的保留路徑」中，`declined_N` 和 `STOP_REQUEST.json` 這兩項，今天在實板各觸發一次。

## 6. 限制

1. **每種模式只有 n=1。** 沒有交錯重複，也沒有 conducted 對照。
2. **OTA 通道不受控，開機品質也不同。** gate SNR：boot1 26.52 dB，boot3 28.59 dB。
3. **磁碟數字是整台 nvme0n1 的值。** 其他帳號的 I/O 沒有扣除，兩場結束時 loadavg 都約 11。
4. **沒有測主機當機。** 延後寫入在主機當機或斷電時的風險（DEFERRED_SYNC_NOTES 第 4 節第 1 點）沒有測試，也不能由本次結果證明安全。
5. **boot2 不是有效的比較場次。** 本報告只用它說明收尾 syncfs 與 STOP 的保留規則。

## 7. 檔案

| 路徑 | 內容 | 收入 commit |
|---|---|---|
| `REPORT.md` | 本報告 | 是 |
| `scripts/analyze.py` | 分析腳本（只讀 session） | 是（follow-up commit） |
| `ANALYSIS.json` | 三場彙整數字（24.6 KB） | 是（follow-up commit） |
| `runs/boot1_strict/METRICS.json`、`runs/boot3_deferred/METRICS.json` | measure.py 輸出（2.7 KB、3.7 KB，都小於 100 KB） | 是（follow-up commit） |
| `runs/*/session`、`runs/*/SHA256SUMS.txt` | 指向 V3 root 的符號連結；measure.py 產生的 session 部分 SHA 清單 | 否 |

**session 原始資料留在本機，不收入 commit：**
- `results/p3_lab_20261221_P3PDUA_A2_boot{1,2,3}`
- `results/tdm3_ota_demo_p3_lab_20261221_P3PDUA_A2_boot{1,2,3}_*`
