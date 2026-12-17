# 評估：demo 當天只在場次結束時 fsync 一次（2026-12-17，只做評估，未改原始碼）

## 結論

**建議 12/23 照現有版本跑，改動留到報告之後再做。**

這個建議來自使用者給的決策規則：

- **收益條件成立。** loopback A/B 中，JPEG 發布間隔平均從 1.637 s 降到 0.484 s，少了 1.153 s。
- **改動範圍條件不成立。** 實板 native 在 physical 模式下拒絕 LD_PRELOAD（native_a2/p3_session_main.cpp:133），所以 native 端的 fsync 只能改原始碼再重建，無法從外部攔截。能在實板生效的最小版本要動 4 個檔，外加重建一次 A2 OTA native，超過「約 3 個檔」。

另外有三個因素讓實際風險比檔案數看起來更大：

1. **B 是收益上界。** B 組連 RF 用量帳本（`RF_RESERVATIONS.tsv`）的 fsync 都拿掉了。這筆在 triggerTX 之前、在關鍵路徑上，每張 JPEG 約 0.28–0.30 s。草案會保留它的嚴格模式，所以實際收益會比 B 少。
2. **用量會跟著循環速度加快。** 循環變快後，磁碟用量和 RF grid 的消耗也等比例加快。demo-day 的 `disk_budget` 是用每秒 5 MiB 估的。12/16 BOOT03 跑 600 秒已經用到上限的 84.6%，循環變快後會先撞到 DISK_LIMIT。
3. **驗證機會只有一次。** 12/22 是唯一的實板驗證機會，距離 12/23 只有一天。

只改 Python 的版本是 2 個檔，符合範圍條件，但這次的 A/B 沒有量它的收益（見第 5 節的補充量測選項）。

**loopback 沒有 RF，只能看相對差異。** 實板的絕對數字會不一樣：12/16 BOOT03 實板的 A 是 2.474 s，loopback 的 A 是 1.637 s。實板上手機每 1.0 秒上傳一張，也會成為間隔的下限。

## 1. 量測條件

- **範圍與限制。** 只用 loopback shim：不碰板卡、不發 RF、不寫 SD、不用 sudo、沒有動 tailscale serve。
- **開始前的埠與程序檢查。** UDP 10000–10002 和 TCP 8765／18765 都沒有被占用。每場開始前和結束後，[ab_run.py](scripts/ab_run.py) 都會再查一次，結果記在 [AB_RESULTS.json](AB_RESULTS.json)，四場都是空的。也沒有其他 `p3_continuous_session` 在跑。dashboard 和相機服務用的是隨機埠。
- **共用主機的狀態。** 其他帳號的 Vivado GUI 和一個常駐程序（約 20% CPU）一直在跑，只看沒碰。每場開始前，先等 Dirty＋Writeback 低於 128 MiB，再量 10 秒閒置磁碟：
  - 忙碌度 0.4–5.4%
  - 寫入 0.1–1.3 MB/s

  量測期間這個 session 沒有做其他大量寫入。
- **每場的設定。**
  - 每場是一個新的 `results/demo_prep_003/demo.py` session，參數和 12/16 demo 相同：
    `--ota --ota-demo --image P3PDUA_A2 --windows 64 --keep 1000 --sense-every 1 --upload-period 1.0 --jpeg-tbs 1 --seconds 150 --extend 300`
  - 另外加了 `--disk-mib 4096`，兩組相同，用來避免 DISK_LIMIT 提早停場。
  - 輸入用既有的 HTTP file producer，送 30 張固定 JPEG（`demo_prep_002/mixed30_final/fixtures`，1,862–2,356 bytes，12/16 手機影像的中位數是 2,335 bytes）。producer 會等 encoder 取走才送下一張，所以這裡沒有手機 1.0 秒上傳間隔的下限。
  - 續期提示不回答，到期自然結束（SECONDS_LIMIT）。
  - 執行順序是 A1 → B1 → A2 → B2。
- **B 組「沒有 fsync」的做法。** 沒有改任何原始碼，記錄在 [tools_record/](tools_record/)：
  - **Python**：`PYTHONPATH` 前面加上 scratchpad 裡的 [sitecustomize.py](tools_record/sitecustomize.py)（SHA `de2cf101…`），把 `os.fsync` 和 `os.fdatasync` 換成空函式。系統原本的 sitecustomize（apport）照常執行。
    - Telemetry 啟動時會把 `os.fsync` 包上計時，包到的是空函式，所以呼叫次數照常記錄、時間趨近 0。
    - 涵蓋第 2.2 節 P1–P12 的所有 Python 呼叫點，以及群組提交（`Batch.finish` 呼叫 `timing.fsync`）。
  - **native**：主機沒有安裝 eatmydata，所以沒有安裝任何套件，改在 scratchpad 編了一個同類的 LD_PRELOAD [nofsync.c](tools_record/nofsync.c)（SHA `70329607…`），讓 `fsync`、`fdatasync`、`syncfs`、`sync`、`sync_file_range` 直接回傳 0。
    - `capture.py:34` 會把 native 的 LD_PRELOAD 整個覆寫成 shim，所以由同一個 sitecustomize 在 Popen 時把它附加到 shim 後面。
    - native 經 `-Wl,--wrap=fsync` → `__real_fsync` → libc 的動態符號呼叫 fsync，攔得到。
  - **MATLAB worker**：本身不呼叫 fsync，靠 movefile 發布，所以不需要處理。
  - **涵蓋驗證**：B 組單次 fsync 最大 0.2 ms（Python）／0.0 ms（native），A 組是 1,284／330 ms。所有有記錄的呼叫點都被攔到了。
- **磁碟忙碌度的算法。** 取自同場的 `SYSTEM.jsonl`（1 Hz）。這是 nvme0n1 整個裝置的 /proc/diskstats 差值，包含其他帳號的 I/O。
- **與「每場至少 120 秒」要求的偏差。** 每場整場都有 165–170 秒，但 B 組跑太快，150 個 SENSE 和 150 個 COMM 的預算（`demo.py:230`，`limits` 等於秒數）在第 77 秒就用完了。之後 session 閒置到期限結束。
  - B 組的暖態窗只有約 71 秒，但有 148 個間隔樣本；A 組是 141 秒、86 個樣本。
  - 兩場 B 的平均只差 0.002 s，A 只差 0.012 s，所以結論不受影響。要補 B 的 120 秒，需要用 `--seconds 300` 重跑一輪。

## 2. A：呼叫點盤點（唯讀）

**範圍：**
1. `scripts/demo-day --mode ota`
2. → `results/demo_prep_003/demo.py --ota --ota-demo`（import 鏈：demo_prep_002d → 002c → 002b，以及 `src/helix_isac`）
3. → A2 OTA native `results/ota_demo_001/native_a2/p3_continuous_session`

**次數與時間的來源。** 取自 12/16 BOOT03 實板收據（600 秒、239 張 JPEG）的兩份既有 trace，用 [scripts/classify_trace.py](scripts/classify_trace.py) 按呼叫點歸類，結果存在 [BOOT03_FSYNC_SITES.json](BOOT03_FSYNC_SITES.json)。四場 loopback 的同樣分類在 `runs/*/FSYNC_SITES.json`。

**BOOT03 總量：**
- **native**：3,155 次，合計 183.4 s，平均每張 JPEG 767 ms。native 只有單一執行緒序列呼叫，所以合計就是阻塞時間。
- **Python**：16,862 次，呼叫時間相加 1,641 s，時間聯集 317 s，平均每張 JPEG 1.33 s。Python 端大多是 32 執行緒並行的群組提交（`demo.py:271`），彼此重疊。

**欄位說明：**
- 「發布依賴：是」表示程式先等這個 fsync 回來，才發布 event／LATEST、才放行 RF job、或才 triggerTX。
- 「當機損失」只指主機斷電或 kernel panic。程序崩潰時 page cache 還在，不會因為少了 fsync 而丟資料。
- 主機當機時，ext4（data=ordered）會遺失最近約 5–30 秒的寫入。這台主機的 `dirty_expire_centisecs` 是 3000，也就是 30 秒。

### 2.1 native

底層原語在 `research/HELIX_E1_ATTENUATION_ENTRY_20261108_001/acquisition_001/source/barrier_repro_core.hpp:46-68`：`write_all` 寫完就 fsync；`exclusive_text` 會同步檔案和父目錄。

| # | 檔案:行號（`ota_demo_001/native_a2/`） | 寫什麼 | 階段 | BOOT03 次數／合計（平均） | 發布依賴 | 拿掉後主機當機會損失 |
|---|---|---|---|---|---|---|
| N1 | reservations.hpp:32（由 tdm_session.hpp:83 呼叫） | `RF_RESERVATIONS.tsv` 追加一列 | 每個 burst，**triggerTX 之前** | 480／66.2 s（138 ms） | **是**，只有已落盤的預留才能發射 | 最後幾列 RF 用量：RF 已發射但帳上沒有，屬於授權與用量的證據缺口。**草案保持嚴格** |
| N2 | window_census.inc:63 | `WINDOWS.json`（窗數、stamp、missing_iq） | 每個 burst 收完 | 479／57.4 s（120 ms） | 是，Python 讀它決定 DEGRADED 後才發布 | 最近 burst 的窗普查 |
| N3 | drain.hpp:83-84 | SENSE 的 `raw/iq.bin` 和 `raw/` | SENSE drain 後 | 482／8.4 s | 是，在 BURST.json 之前 | 最近 SENSE 的 IQ |
| N4 | burst.hpp:125 | SENSE 的 `Grid.index.json` | SENSE | 241／10.9 s | 是 | 索引 |
| N5 | tdm_session.hpp:104-107 | SENSE 的 `BURST.tmp` → `BURST.json` | SENSE 結束 | 240／8.0 s | **是**，Python 看到 BURST.json 才做 RD | BURST 收據 |
| N6 | N2、N4、N5 的父目錄同步 | `Burst_N/` | 每個 burst | 1,200／30.6 s | 是 | 目錄項 |
| N7 | reservations.hpp:39-47 | 每 32 個 burst 預建目錄，同步 `p3_run/` | 每 32 個 burst | 18／1.0 s | 是，在預留之前 | 空目錄 |
| N8 | tdm_session.hpp:14-18 | `USAGE.json` | 開始、結束 | 2／0.0 s | 否 | 儀表板用的用量投影 |
| N9 | lease.inc:32 | `authorizations/accepted_N.json` | 續期 yes | 1／0.1 s | 是，續期要等它才生效 | 續期接受收據。**保持嚴格** |
| N10 | p3_session_main.cpp:248、251、511 | `RF_AUTH.json.consumed`、`AUTHORIZATION_CLAIM.json`、`P3_SESSION_RECEIPT.json` | 開始、結束 | 合計 12／0.7 s（含 N11） | 是，授權只能消費一次 | 授權消費與終態收據。**保持嚴格** |
| N11 | reservations.hpp:51-57 | 未發布 COMM 的 raw、index、ready | 錯誤或收尾 | 同上 | 否 | 中斷時的 COMM 證據 |

COMM burst 的 IQ、`Grid.index.json`、`CAPTURE.ready.json` 在 native 端只 stage、不同步（burst.hpp:126、tdm_session.hpp:108-110），改由 Python 的 P3 群組提交一起同步。

### 2.2 Python

基本原語：

- `src/helix_isac/storage.py:61-89` 的 `atomic_bytes`／`atomic_json`：依序寫暫存檔、fsync、replace、fsync 父目錄。
- `src/helix_isac/durable_payloads.py:57-92` 的 PayloadWriter：每個檔和整條目錄鏈都 fsync。
- `results/demo_prep_002d/comm_group.py:9-12` 的 `sync_path`。
- `results/demo_prep_002c/exchange.py:12-45` 的群組提交 `Batch`：batch 範圍內的 fsync 先登記，batch 結束時才用 32 個執行緒一起執行。

| # | 檔案:行號 | 寫什麼 | 階段 | BOOT03 次數／呼叫相加 | 發布依賴 | 拿掉後主機當機會損失 |
|---|---|---|---|---|---|---|
| P1 | demo_prep_003/demo.py:347-353 → 002b/controller.py:149-172；src/helix_isac/communication/encoder_session.py:91-207；demo_prep_003/encoder.py:52、81-126 | encoder 群組 `batch('encoder','taken','encode_times')`：generation_N 約 25 個檔與目錄（ADMIT、JOB、TB、Waveform、DONE、ACK、RING_*、WORKER_*、CONTROLLER_EVENTS…），以及 `taken/`、`encode_times/` | 相機編碼，與 SENSE 重疊 | 7,429／834.4 s | **是**，demo.py:353「所有 inode 同步完才放行 RF job」 | 最近一代 encoder 的 IPC 與波形，也就是 JPEG→TB→波形的出處鏈 |
| P2 | src/helix_isac/communication/camera.py:55-66 | 相機 ingress：`camera.jpg`、`TB_N.tb`、`FRAME.json` 與目錄 | encoder 取件 | 1,440／125.1 s | 是，這是 encoder 的輸入 | 最近被取走的相機原檔 |
| P3 | demo_prep_002d/comm_group.py:22-59；demo_prep_003/capture.py:92-98（COMM 空 burst 也走同一群組） | COMM 群組，包含：<br>• Burst 的 `iq.bin`、`Grid.index.json`、`CAPTURE.ready.json`、`raw/` 和目錄<br>• `decode_proof/N.zip`（002c/proof.py:36-39）<br>• `frames/N.jpg`（002b/controller.py:125）<br>• `decode_inputs/`（:112）<br>• `decoder/STREAM_STATE.json`（rolling_decoder.py:299）<br>做完後 `os.link` 建立 `BURST.json`，再同步 Burst 目錄（comm_group.py:55-57） | COMM 解碼後 | 3,603／421.9 s | **是**，在 event 之前 | 最近 COMM 的 IQ、解碼證據和 JPEG |
| P4 | demo_prep_003/capture.py:112-123；002c/workers.py:77-79 | SENSE 的 `batch('maps')`：`original_dB.npy`、`POLARITY.json`、目錄 | SENSE RD 後 | 960／87.4 s | **是**，capture.py:113 規定 event 之前要落盤 | 最近的 RD 陣列 |
| P5 | 002b/controller.py:139-146 | `events/N.json`，接著 replace `LATEST.json` symlink，再 fsync session 根目錄 | **發布本身** | 1,440／42.9 s | 是，這就是發布點 | 最近的 event；LATEST 可能指向尚未落盤的 event |
| P6 | demo_prep_003/capture.py:46-50 | `JOB_N.json`（含 fsync 根目錄） | 每個 burst 交給 native | 958／65.5 s | 否，native 只需要 rename 後讀得到 | job 交接紀錄 |
| P7 | src/helix_isac/communication/rolling_decoder.py:254 → durable_payloads.py:28-35 | 解碼 slot 的目錄鏈，一路同步到 anchor `results/` | 每個 COMM（`decoder.slot_prepare_publish`） | 481／19.5 s | 是，在解碼之前 | slot 的目錄項 |
| P8 | demo_prep_003/viewer.py:105-108 | `display_loads/N.json`（瀏覽器的 onload 回報） | HTTP 執行緒 | 478／42.0 s | 否 | 顯示時刻的證據 |
| P9 | demo_prep_003/lease.py:21、41、98、106 | `STOP_REQUEST.json`、`LEASE.json`、`declined_N`、`renew_N` | 續期、停止 | 10／0.5 s | 是，續期與 STOP 的語意依賴它 | 授權與停止紀錄。**保持嚴格** |
| P10 | src/helix_isac/communication/camera.py:84-90 | `REPLACED.jsonl` 整場只在結束時 fsync 一次 | 收尾 | 1 | 否 | 這是「場次結束時 sync 一次」的既有先例 |
| P11 | demo_prep_003/demo.py:163、184、524、527（`summarize`、`report`） | `PUBLICATIONS`、`TIMING`、`TDM_RECEIPT`、`CYCLE_TIMING` | 收尾 | 個位數 | 否 | 終態收據 |
| P12 | scripts/demo-day:603-605 | `SHA256SUMS.txt` 用 `write_text` 寫出，**沒有 fsync**，接著 `sha256sum -c` | demo-day 收尾 | 0 | — | 現況本來就沒有持久化 |

其他（啟動時的 ingress、decoder overlay 等）：63 次／2.2 s。

**loopback A1（150 秒）的同樣分類：**
- native 每張 JPEG 合計 0.57 s，其中 N1 是 0.30 s。
- P1 和 P3 加起來占 Python 呼叫時間的 82%（505.9／618.8 s）。

[runs/A1/FSYNC_SITES.json](runs/A1/FSYNC_SITES.json)

## 3. 改法草案（未實作）

**目標：**
- 預設維持現在的嚴格模式，只有 demo 時才開。
- 場次結束時 sync 一次，之後才算 SHA256SUMS。
- CRC、SHA、descriptor 核對、DONE32、授權這些檢查全部不動，只改「何時落盤」。

### 3.1 參數

- `scripts/demo-day` 新增 `--deferred-sync`，預設關閉。開啟時把同名參數傳給 `demo.py`。
- `demo.py` 把模式寫進 `TDM_CONFIG.json`（`durability: STRICT | SESSION_END`），並在 `TDM_RECEIPT.json` 記錄收尾 sync 的耗時與結果。

### 3.2 Python（只改 `demo.py`，約 30 行）

- 在建立 Telemetry 之前（`demo.py:268`），把 `os.fsync` 換成一個有條件的包裝：
  - 用 `/proc/self/fd` 取得路徑。
  - `authorizations/`、`LEASE.json`、`STOP_REQUEST.json`、`END.json` 仍然呼叫真的 fsync（對應 P9 和 N9 的語意）。
  - 其他路徑直接回傳。
- 不需要動 storage、durable_payloads、comm_group、exchange、camera 這些模組。它們都是透過 `os.fsync` 呼叫，Telemetry 也只是包裝 `os.fsync`。
- 收尾放在 `run()` 的 `finally`、native 結束之後：
  1. 還原真的 `os.fsync`。
  2. 對 session 根目錄所在的檔案系統做一次 `syncfs`（用 ctypes 呼叫 libc 的 `syncfs`，比全域 `sync` 範圍小）。
  3. 檢查回傳值。
  4. 失敗就把終態寫成 `FAULT: SESSION_END_SYNC_FAILED`。
  5. 接著照原本的方式寫 PUBLICATIONS、TIMING、TDM_RECEIPT。這些仍然是嚴格模式。

### 3.3 native（實板必須重建）

- physical 模式拒絕 LD_PRELOAD（p3_session_main.cpp:133），所以要修改 `__wrap_fsync`。
- `results/demo_prep_002b/sync_trace.cpp` 已經有 002b 留下的 `OFFLINE_SYNC_EXPERIMENT` 延後同步實作，但它只用在離線診斷二進位，而且做法是保留 dup 的 fd、到結尾才 fsync。在 600 秒場次裡，被保留的 fd 會讓已被 retention unlink 的 inode 無法釋放。
- 草案改成：新增一份 `ota_demo_001/native_a2_deferred/sync_trace.cpp`，**不修改 002b 的原檔，以免影響既有建置收據**。
  - 讀到環境變數 `HELIX_DEFERRED_SYNC=1` 時，除了 `RF_RESERVATIONS.tsv`（N1）、`authorizations/`（N9）、`RF_AUTH.json.consumed`、`AUTHORIZATION_CLAIM.json`、`P3_SESSION_RECEIPT.json`（N10）之外，其他呼叫照常寫進 trace，但不真的 fsync。
  - Python 收尾時的 `syncfs` 會一併涵蓋 native 寫的檔。
  - `capture.py:33` 用 `os.environ` 組 native 的環境變數，所以 demo.py 只要設好環境變數就行，不必改 capture.py。
- 需要修改 `ota_demo_001/scripts/build_native.py`：新增 variant `OTA_DEMO_A2_DEFERRED`，產出新目錄、新 binary 和新 BUILD_RECEIPT。
- demo.py 選 build 的地方要多一個分支。

### 3.4 demo-day（約 15 行）

- 參數透傳。
- `disk_budget` 要依新的循環速度重新估。目前用的是每秒 5 MiB，B 組實測的寫入速率約是 A 的兩倍。
- 收尾的 `SHA256SUMS.txt` 寫完後要 fsync 一次。這是現況的缺口（P12），**和這個參數無關，嚴格模式下也該補**。

### 3.5 改動範圍

**實板生效版本：**
- 4 個檔：demo.py、demo-day、新的 sync_trace.cpp、build_native.py。
- 外加重建一次 native，並更新 images／BUILD_RECEIPT 的身分。
- 約 80–100 行，不含測試。

**只改 Python 的版本：**
- 2 個檔（demo.py、demo-day），約 45 行。
- 收益沒有量到，只能確定小於 B 的上界。native 那段在 loopback 每張 JPEG 約 0.57 s，而且是序列執行，這個版本完全不會影響它。

### 3.6 可能出錯的地方

1. **主機當機時遺失最近的資料。** 只遺失最近約 30 秒，但 LATEST、event 可能指向還沒落盤的檔，重開機後 SHA 會對不上。這只影響主機當機；程序崩潰不受影響。
2. **寫入錯誤延後才出現。** EIO 和延遲配置時的 ENOSPC 通常在 fsync 時才回報，延後後要到收尾 `syncfs` 才看得到。這時 event 已經發布出去了。`Retention.admit` 的空間檢查還在，但它看的是檔案大小，不是寫回結果。
3. **預算消耗速度改變。** 循環變快，RF grid 預算消耗也加快：B 組 150 秒的預算在第 77 秒用完。磁碟用量也跟著加快。這兩點要和 `disk_budget`、`--keep`、`--renewals` 一起重新估，不然可能比預期更早遇到 DISK_LIMIT 或 GRID_LIMIT。
4. **改寫 `os.fsync` 的時機。** 一定要在 Telemetry 建立之前完成，因為 Telemetry 在初始化時就會抓 `os.fsync`。另外，包裝函式靠路徑判斷保留哪些檔的嚴格 fsync，路徑判斷寫錯就會把授權檔也跳過。這兩點都需要專門的測試。
5. **native 重建的風險。** 要重建 native，而且只有 12/22 一次實板驗證機會。重建如果出錯，demo 當天就要退回舊 binary，因此 demo-day 要有明確的切換方式（預設關閉，本身就是退路）。
6. **收尾 sync 會讓結束變慢。** `syncfs` 要等 dirty 資料寫完。依 B 組約 12 MB/s 的寫入速率，最多約 30 秒的量，估計是幾百 MB、一兩秒內完成。這個數字沒有量測過，要在 12/22 驗證。

## 4. B：A/B 結果

依 A1 → B1 → A2 → B2 的順序執行，每場整場 165–170 秒。

**欄位定義：**
- 暖態：和 `TIMING.json` 相同，從第 2 張成功發布的 JPEG 算到最後一張。
- fsync：Python 與 native 合計的時間聯集，換算成每張 JPEG。
- 磁碟：同一段暖態窗內，nvme0n1 整個裝置的數值。

| 場次 | 組別 | JPEG／RD | 發布間隔 平均／p95（s） | image age 平均／p95（s） | fsync 聯集／JPEG（ms） | 磁碟忙碌度 | 寫入 MB/s | flush/s | SHA256SUMS | 逐事件核對 |
|---|---|---|---|---|---|---|---|---|---|---|
| A1 | 嚴格 | 88／88 | 1.631／1.855 | 3.818／4.713 | 1,304 | 72.4% | 6.6 | 22.3 | PASS（8 檔） | PASS（receipt 176、frame 175、proof 88） |
| B1 | 無 fsync | 150／150 | 0.483／0.544 | 1.184／1.330 | 0.09 | 5.0% | 11.9 | 0.8 | PASS（8 檔） | PASS（receipt 300、frame 299、proof 150） |
| A2 | 嚴格 | 88／88 | 1.643／1.871 | 3.813／4.325 | 1,337 | 72.6% | 6.6 | 22.2 | PASS（8 檔） | PASS（receipt 176、frame 175、proof 88） |
| B2 | 無 fsync | 150／150 | 0.485／0.537 | 1.190／1.750 | 0.09 | 5.2% | 11.9 | 0.6 | PASS（8 檔） | PASS（receipt 300、frame 299、proof 150） |
| **差（B−A，兩場平均）** | | | **−1.153／−1.322** | **−2.628／−2.979** | −1,320 | −67.4 點 | | | | |

**其他觀察：**
- 四場的 CRC 都是 0 次失敗（A 各 88 次解碼、B 各 150 次），DEGRADED 都是 0，終態都是 `STOPPED SECONDS_LIMIT`，結束碼都是 0。
- 磁碟峰值：A 約 700 MiB，B 1,193 MiB。換算每張 JPEG 的用量相近，B 的高峰來自單位時間產出的 JPEG 較多。
- 每場閒置基準：忙碌度 0.4–5.4%，寫入 0.1–1.3 MB/s。

**SHA256SUMS 與逐事件核對的做法：**
- SHA256SUMS 依 demo-day 的檔案清單與方法（[measure.py](scripts/measure.py) `sums`）產生，再跑 `sha256sum -c`。
- 逐事件核對：每個 event 指向的 receipt、window_census、frame、decoder_proof、rd，都用 `checked()` 比對路徑、大小和 SHA。

**這個 PASS 能證明什麼。** B 組在**沒有發生主機當機**的情況下通過。fsync 只影響斷電或 kernel panic 時已寫入的資料能不能保住，所以這個 PASS 只能證明：拿掉 fsync 沒有改變程式邏輯和資料內容，不能證明斷電時的安全性。

**loopback 和實板不能直接比較：**
- loopback 沒有 RF 空中時間、網路和板卡延遲：12/16 BOOT03 實板 A 是 2.474 s，loopback A 是 1.637 s。
- 實板上手機每 1.0 秒上傳一張，會成為下限；這裡的 producer 沒有這個限制。
- 因此 1.153 s 這個差距不能直接搬到實板，只能說明「fsync 占 loopback 循環的大部分」。

**B 是收益上界。** B 也拿掉了 N1（RF 帳本），但草案會保留它。loopback 中 N1 每張 JPEG 0.30 s，實板 0.28 s，都在 triggerTX 之前的序列路徑上。

## 5. 依決策規則的建議

- **條件 1：發布間隔平均降低 ≥ 0.5 s。** loopback 的上界降低了 1.153 s，成立。保留 N1 之後，扣掉的上限也只有約 0.3 s，仍然成立。
- **條件 2：改動範圍小（例如 ≤ 3 個檔）。** 實板生效版本是 4 個檔加一次 native 重建，**不成立**。只改 Python 的版本是 2 個檔，但收益沒有量測。

→ **建議 12/23 照現有版本跑，改動留到報告之後再做。**

**如果要在 12/22 前重新判斷**，可以加跑一輪補充量測，同樣只用 loopback、不改原始碼，約 25 分鐘。依 C、A、D、A、C、D 的順序交錯：

- **C 組**：只讓 Python 的 fsync 變成空操作，用來量只改 Python 版本的收益。
- **D 組**：除了 N1、N9、N10 以及 lease、STOP 之外全部變成空操作，對應實板生效版本。
- 三組都改用 `--seconds 300`，順便補上 B 組發布期未滿 120 秒的缺口。

如果 C 組的收益也 ≥ 0.5 s，只改 Python 的 2 檔版本就符合規則，到時可以在 12/22 用實板彩排驗證，參數預設關閉。

**和這次評估無關、但值得補的一項。** demo-day 的 `SHA256SUMS.txt` 寫出後沒有 fsync（P12）。嚴格模式下也該補，改動只有一行。

## 6. 檔案

| 路徑 | 內容 |
|---|---|
| [scripts/ab_run.py](scripts/ab_run.py) | A/B 執行器：埠和程序檢查、Dirty 歸零、10 秒閒置基準、啟動 demo.py |
| [scripts/measure.py](scripts/measure.py) | 每場的指標、SHA256SUMS、逐事件核對 |
| [scripts/classify_trace.py](scripts/classify_trace.py) | 把 fsync trace 按呼叫點（N1–N11、P1–P12）歸類 |
| [scripts/summarize.py](scripts/summarize.py) | 彙總成 AB_RESULTS.json；刻意不收 PRE.json 的程序清單（含其他帳號的程序） |
| [tools_record/](tools_record/) | B 組實際使用的 sitecustomize.py 和 nofsync.c（.so 在 scratchpad 編譯，未收入） |
| [AB_RESULTS.json](AB_RESULTS.json) | 四場的參數、環境、前後檢查與全部指標 |
| [BOOT03_FSYNC_SITES.json](BOOT03_FSYNC_SITES.json) | 12/16 BOOT03 實板 trace 的逐呼叫點統計 |
| `runs/<場次>/{METRICS.json, FSYNC_SITES.json, SHA256SUMS.txt, POST.json, demo.log}` | 每場結果。`session/`（共 3.8 GB）與 `PRE.json` 留在本機，未收入 commit |

## 7. 後續（2026-12-17 附加，使用者決定）

- **12/23 照現有版本跑。** 延後寫入（session 結束才 fsync）、P12、C／D 組補充量測，全部等報告之後再做。
- **報告後實作時的順序：**
  1. 先跑 C、D 組（見第 5 節，loopback、`--seconds 300`、交錯順序），用結果挑出最小改法：C 組收益 ≥ 0.5 s 就只改 Python；不足時才走含 native 重建的 D 版本。
  2. 同一輪補上 P12：demo-day 寫出 `SHA256SUMS.txt` 後補 fsync。嚴格模式也要有。
  3. 一起調整 demo-day 的 `disk_budget`。循環變快後，磁碟用量和 grid 消耗跟著變快（loopback B 組磁碟峰值 1,193 MiB，A 組約 700 MiB），不調整的話實板可能提早撞到 DISK_LIMIT。
  4. 參數預設關閉（維持嚴格模式），先用實板彩排驗證，再決定是否在 demo 開啟。
- 每場的 `runs/<場次>/session/`（共約 3.8 GB）保留在本機，尚未刪除，等使用者看過再決定。
- 實作前先確認：要重建的 A2 OTA native（`results/ota_demo_001/native_a2/p3_continuous_session`）是主機端程式，重建不需要動 PL、bitstream 或 SD 卡。
