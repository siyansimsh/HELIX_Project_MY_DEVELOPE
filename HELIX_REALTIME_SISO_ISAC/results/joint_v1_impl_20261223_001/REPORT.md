# Joint V1 實作與 loopback 驗證（2026-12-23）

範圍：只做離線與 loopback。沒有上板、沒有發 RF、沒有用 sudo、沒有改 PL 與韌體、沒有動 tailscale serve。現有檔案的 SHA 都沒變（§3.1）。依據 [joint_grid_feasibility_20261223_001 §4](../joint_grid_feasibility_20261223_001/REPORT.md)。

## 先看這裡

### 能不能上板

**loopback 功能面全部通過，但上板入口依指示保持關閉，開入口前還有一件事要先決定。**

> 後續（2026-12-23 晚間）：使用者核准由 RF_AUTH 記錄 P3_JOINT_V1、native 核對，並開放 `--mode conducted` 與 `--mode ota`。實作與 loopback 結果見 [joint_v1_board_entry_20261223_001](../joint_v1_board_entry_20261223_001/REPORT.md)。下面「能不能上板」一節描述的是當時的狀態。

- **已驗證的部分：**
  - 計數：一個 JOINT 算 1 SENSE＋1 COMM＋64 grids，native、Host、RF_RESERVATIONS 三方一致。
  - 身分核對：7 個負向案例都在扣 RF 額度之前被擋下。
  - 狀態分開：rd_state 與 comm_state 分開記錄，連續 CRC 失敗只看 comm_state。
  - 續期 yes／no 與 STOP 都正常。
  - 一場 `demo-day-joint --mode ota-offline` 完整跑完，SHA256SUMS 核對 PASS。
- **實收資料的佐證：**用正式 MATLAB worker 解 12/14 A2 OTA 的 w1，OFF 通過 118／120、WALK 通過 118／120（§5）。
- **開入口前要先決定：**現行 RF_AUTH（P3_TDM_RF_AUTH_V3）沒有記錄 joint。native 的 joint 設定目前只由 Host 寫入，授權本身應記下 `P3_JOINT_V1`，native 再核對兩者一致。這屬於授權流程的修改；本期依「不新增安全機制」沒有做。授權文字草稿見 [BOARD_AUTH_DRAFT.md](BOARD_AUTH_DRAFT.md)。
- **實板上仍是 UNKNOWN 的項目：**
  - OTA 通道下以相機資料波形當 RD 參考的品質。
  - 實板 burst 週期下的備援占比。
  - 實板的 pcap 與磁碟成長。

### joint 對 tdm：影像間隔與 RD 頻率（loopback，n=2）

- **設定：**
  - 兩種排程都用同一組設定：同一個 native（`demo_prep_005/native_joint`）、300 s、producer 週期 1.0 s、30 張 fixture、`--keep 1000`、`--disk-mib 11142`。
  - 執行順序交錯：T1 → J1 → T2 → J2。
- **間隔怎麼算：**暖態間隔 = 相鄰發布時間差，去掉第一段（同 TIMING.json）。

| 場次 | 影像數 | 暖態影像間隔 中位／平均／p95（s） | RD 圖數 | 暖態 RD 間隔 中位／p95（s） | 影像頻率／RD 頻率（Hz） | grids |
|---|---|---|---|---|---|---|
| T1 tdm | 169 | 1.686／1.732／2.213 | 170 | 1.699／2.214 | 0.570／0.573 | 11,220 |
| J1 joint | 181 | 1.641／1.620／1.974 | 181 | 1.641／1.974 | 0.621／0.621 | 11,584 |
| T2 tdm | 168 | 1.704／1.749／2.156 | 168 | 1.688／2.116 | 0.565／0.565 | 11,088 |
| J2 joint | 181 | 1.637／1.621／1.984 | 181 | 1.637／1.984 | 0.619／0.619 | 11,584 |

- **joint 比 tdm 快一點：**
  - 影像與 RD 的頻率都高約 9%（0.62 對 0.57 Hz）。
    - **更正（2026-12-23 晚間）：**影像更新率依暖態平均間隔計約 **+7%**（T1→J1 1.732→1.620 s、T2→J2 1.749→1.621 s，即 +6.9%、+7.9%）；RD 頻率約 **+9%**（0.573→0.621、0.565→0.619 Hz，即 +8.4%、+9.6%）。上一行的「影像頻率高約 9%」是用 (張數−1)／發布跨度算的，已被本更正取代。新一期的數字見 [joint_v1_board_entry_20261223_001](../joint_v1_board_entry_20261223_001/REPORT.md)。
  - 暖態間隔的平均短約 0.12 s，p95 短約 0.2 s。
  - joint 每張影像都和該 burst 的 RD 同源（181／181）。
- **都是 loopback 的數字，不能直接當成實板結果：**
  - loopback 的瓶頸是 Host 串列處理（擷取、RD、解碼、發布），不是 RF 時間。
  - joint 的優勢主要來自編好的 JPEG 不必等前一個 SENSE 做完（§6）。
- **CRC 與 DEGRADED：**四場 CRC 失敗都是 0（169／181／168／181），DEGRADED 0。
- **配額沒用到上限：**四場都以 SECONDS_LIMIT 結束，配額上限是 300。
- **備援 SENSE 在 A/B 裡是 0：**每個 burst 週期約 1.6 s，比 producer 的 1.0 s 長，所以相機一直有待送的 JPEG。其他場次的備援占比：

| 場次 | 備援 SENSE | 占比 |
|---|---|---|
| INJ | 0／36 | 0 |
| RENEW | 1／24 | 4.2% |
| DJ1 | 1／79 | 1.3% |

  備援都發生在開場時，原因是 `NO_NEW_JPEG`。

### 測試失敗或沒做的項目

- **失敗：無。**
- **測試過程中出過、已處理的問題：**
  - 第一次冒煙測試 FAULT：`runs/smoke_joint`，原因是 `camera burst source identity`。
    - 原因：解碼器收結果時，共用的 `validate_archive` 固定呼叫 COMM 用的 `tdm_grid.bind`。
    - 修正：在 005 程序內把這個名稱換成分派函式，JOINT 交給 `bind_joint`，其他照舊；共用檔案沒有改（§2.3）。修正後的 `runs/smoke_joint_2` 正常。
  - 測試 `adjacent_waveforms_and_jpegs` 第一次 FAIL，是斷言寫錯。INJ 的 burst 6 是刻意的「RD 跳過、CRC 通過」，影像和 RD 本來就不同源。改正斷言後 12／12 通過。
  - C 項腳本第一次把 frame101 套件路徑寫錯，發生 FileNotFoundError，MATLAB 沒有啟動。修正後重跑完成。
- **沒做（依指示或本期範圍外）：**上板、RF、授權流程修改（RF_AUTH 綁定 joint）、效能最佳化。
- **沒涵蓋到的測試：**
  - 配額用盡（300 burst／300 s）時的 joint 行為，loopback 沒有跑到上限。
  - native 端「COMM 額度用完但 SENSE 還有」時 JOINT 的等待，只做了 Host 端的單元測試，native 的等待條件只經過 diff 審查。
  - `demo-day-joint --schedule tdm` 沒有實際跑，只跑了 `--schedule joint`。
  - 備援占比在接近手機節奏（週期短於上傳間隔）下的數字。
  - V1 RD 熱圖（診斷區，預設收起）的新軸標示只做了 HTTP 內容檢查，沒有截圖。OTA 主面板有截圖（§8）。
- **003 既有文字在 joint 下的語意問題（不改 003，只記錄）：**
  - 「每 1 張 JPEG 配 1 個 SENSE」（lease.js）在 joint 下不精確。
  - 瀑布圖的「N 個 SENSE burst」在 joint 下也包含 JOINT burst。

## 1. 實作內容

新目錄與新入口，現有檔案一律沒有改。

| 檔案 | 內容 |
|---|---|
| [demo_prep_005/build_native_joint.py](../demo_prep_005/build_native_joint.py) | 以 `ota_demo_001/native_a2` 的有效原始碼與紀錄的 3 個 g++ 步驟重建 native。`--control` 不改原始碼（對照組）。 |
| [demo_prep_005/native_joint.patch](../demo_prep_005/native_joint.patch) | native 對 native_a2 的 diff（110 行，3 個檔案）。 |
| `demo_prep_005/native_joint/` | binary `ed0f0b9a82fcf252…`，variant JOINT_V1_A2，schema P3_JOINT_V1（BUILD_RECEIPT.json）。 |
| `demo_prep_005/native_control/` | binary `00a06b290be1ae07…`，對照組（§9）。 |
| [demo_prep_005/joint.py](../demo_prep_005/joint.py) | `joint_reference`、`bind_joint`、`install_archive_dispatch`、JointBudget、JointRetention、JointRadio、JointDecoder、JointProducts、JointBoard（loopback 注入）。 |
| [demo_prep_005/demo.py](../demo_prep_005/demo.py) | 003 demo.py 加 `--schedule tdm\|joint`；diff 見 [demo.patch](../demo_prep_005/demo.patch)。 |
| [demo_prep_005/ota_live.py](../demo_prep_005/ota_live.py) | 原樣載入 003 ota_live，加入 JOINT burst 的通道與直達路徑格位。 |
| [demo_prep_005/viewer.py](../demo_prep_005/viewer.py)、[joint.js](../demo_prep_005/joint.js) | 原樣載入 003 viewer。新增 joint 狀態列與 `/api/joint`；兩張 RD 圖的距離軸改成相對直達路徑。 |
| [demo_prep_005/base.py](../demo_prep_005/base.py) | 003 的匯入順序，再把 005 放到最前面。 |
| [scripts/demo-day-joint](../../scripts/demo-day-joint) | 原樣載入 demo-day，V3 改跑 005，帶 `--schedule`；只接受 `--mode ota-offline` 與 `--image P3PDUA_A2`；磁碟上限用 `joint_disk_budget`。 |

### 1.1 native 改了什麼

- **JOINT 只在設定有 joint 區塊時才接受：**
  - 設定有 `joint.schema == P3_JOINT_V1` 時，job 才能是 `role JOINT`。
  - 沒有 joint 區塊時，`TDM_JOB_IDENTITY` 照舊拒絕 JOINT。
- **JOINT 的處理方式：**
  - 重播份數與 SENSE 相同，都是 sense_n＝64。
  - 先等 SENSE 與 COMM 額度都有剩，接著計數：senses +1、comms +1、grids +64，另外記 joints。
  - BURST.json 依 SENSE 的嚴格寫法寫出。
- **波形核對：**
  - 原本「SENSE 只能是 frame101」（`TDM_SENSING_X`）保留，仍然只套用在 SENSE。
  - JOINT 走 `check_camera_wave`：核對這次編碼收據的 SHA 與路徑，chunk 的波形必須是這次 job 的波形。
  - 另外要求 `JOINT_ONE_TB`：收據只能有 1 個 TB，chunk 必須是 0。
- **收據：**
  - census 與空 burst 紀錄的 role 用實際 role。
  - 終端收據加上 `joint.bursts`，USAGE 加上 `used.joint_bursts`。

### 1.2 Host 的資料流（joint 排程）

1. **送出 job：**
   - 有已編好或正在編碼的 JPEG 時，等它編好，送出 `JOB_n`：role JOINT，波形是該 TB 的 grid，綁定 `encoded` 與 `chunk 0`。
   - 都沒有時，改送 frame101 SENSE，事件標上 `joint_fallback`（原因是 `NO_NEW_JPEG` 或 `CAMERA_NOT_ADMITTED`）。這種 burst 不計入 joint 統計（決定 1）。
2. **發布 JOINT 時，先做身分核對。**`joint_reference` 要求下面四份紀錄指向同一個 grid，否則以 `RD reference identity` 拒絕：
   - JOB_n
   - RF_RESERVATIONS 的 JOINT 列（job SHA、wave SHA、份數）
   - 編碼收據（恰好 1 個 TB、chunk 0）
   - 每個收到的 row 的 tx_waveform

   要拿來當 RD 參考的波形，也必須和這個 grid 相同。
3. **RD：**缺窗規則與 SENSE 相同：missing_iq 或少於 2 窗時是 `RD_SKIPPED`，rd_state 為 DEGRADED。其餘情況用 003 的 `polarity.compute` 算 64 窗，參考是本次 grid。存檔、fsync 完成後，才更新 latest_rd。
4. **通訊：**w1（接收序 1）在就解碼（決定 2），不要求 64 窗齊全，綁定方式見 `bind_joint`。
   - CRC 通過：影像更新。
   - CRC 失敗：影像停在上一張，記 `CRC_GAP_HOLD`。
   - w1 不在：記 `NO_W1`／`W1_MISSING_HOLD`。
5. **事件內容：**每個事件都記下列欄位：
   - `rd_state`、`comm_state`
   - `image_source`、`rd_source`：burst、事件、role、波形 SHA
   - `same_burst`
   - `joint`：burst、JOB、收據、波形 SHA、JPEG SHA、預期 TB、tbs=1、replays=64、reservation
   - `direct_path`（§8）
   - 事件 state 只有在 rd_state COMPLETE 且 comm_state CRC_PASS 時才是 COMPLETE。CRC 連續計數只看含 `crc` 的事件，所以 RD 為 DEGRADED 不會計入。
6. **保留：**JOINT 群組在 OTA 下全部保留（同 SENSE），包含 IQ、RD 陣列、解碼證明、JPEG、TB、波形與 w1 cache。
7. **統計：**新增 JOINT_SUMMARY.json，內容有影像與 RD 的間隔和頻率、JOINT 計數、備援占比與原因、native joint 計數。STAGES.jsonl 記錄每個事件的各階段時間（§6）。

tdm 排程照 003 的流程，用同一個 native，但設定裡沒有 joint 區塊，所以 native 會拒絕 JOINT。為了 A/B，tdm 用的類別也一樣，SENSE 與 COMM 事件同樣記 rd_state、comm_state、direct_path 與 STAGES。

### 1.3 兩個要說明的實作選擇

- **共用 `tdm_grid.bind` 的程序內分派。**
  - 解碼器收結果時，`capture.validate_archive` 會在呼叫當下 import `tdm_grid.bind`，而它只接受 COMM。
  - 005 在 JointDecoder 建立時，把這個名稱換成分派函式：JOB 的 role 是 JOINT 才交給 `bind_joint`，其他呼叫原函式。
  - 只影響 005 自己的程序；`src/` 沒有任何檔案被改。
- **「沒有新 JPEG」的判定：**
  - 相機有待送影像，或正在編碼時，等編碼完成後送 JOINT，不送備援。
  - 兩者都沒有時，才送備援 SENSE。

## 2. 四個決定與 A–E 的落實

| 項目 | 落實方式 | 驗證 |
|---|---|---|
| 決定 1：沒有新 JPEG 時送 frame101 SENSE | 事件標 `joint_fallback`，不計入 joint 統計；JOINT_SUMMARY 和 dashboard 列出占比 | RENEW、DJ1 各 1 次（開場），INJ 與 A/B 都是 0 |
| 決定 2：有缺窗但 w1 在，照樣解碼 | `bind_joint` 只要求 w1 完整與 tx 身分 | INJ burst 6（缺 1 窗）：RD_SKIPPED，CRC 通過，影像更新 |
| 決定 3：一個 JOINT 算 1 SENSE＋1 COMM＋64 grids | native 與 JointBudget 都依此計數 | `counting_one_joint_one_tb`：J1、J2、INJ、RENEW 四場的 native 用量、終端收據、RF_RESERVATIONS 與事件數全部一致 |
| 決定 4：只接受 ota-offline | demo-day-joint 保留那行 `--mode` 檢查；005 demo 拒絕 `--boot-dir`；授權文字見 [BOARD_AUTH_DRAFT.md](BOARD_AUTH_DRAFT.md) | `--mode ota` 時 rc 2 |
| A：rd_state 與 comm_state 分開 | 見 §1.2 第 4、5 點；dashboard 狀態列顯示影像 burst、RD burst、各自的波形 SHA，以及是否同一個 burst | INJ 逐事件核對（§3.3）；`/api/joint` 測試 |
| B：輪流 3 張以上的 JPEG，相鄰波形不同；拿前一個波形當 RD 參考必須被擋 | 30 張 fixture 輪替 | J1、J2 各 181 個 JOINT，181 種波形、30 種 JPEG，相鄰全部不同；N7 與 `joint_reference_identity` 的負向測試都被擋（§3） |
| C：用正式 worker 解 12/14 的 w1 | 見 §5 | OFF 118／120、WALK 118／120 |
| D：各階段時間 | STAGES.jsonl | 見 §6 |
| E：joint 磁碟上限 | 見 §7 | 300 s＋續期 1 次：11,142 MiB |

## 3. 測試結果

### 3.1 現有檔案沒有變

`test_joint.py::unchanged_files` 的核對方式：

- **已知 SHA 的檔案，比對 SHA 前綴：**

| 檔案 | SHA 前綴 |
|---|---|
| demo_prep_003/demo.py | 8323b8b9 |
| native_a2 binary | 0d2d9499 |
| 003 ota.js | b26d37b6 |
| 001 app.js | 6c0211a1 |
| 003 viewer.py | d563272e |
| 003 ota_live.py | 5da2e431 |

- **以下目錄沒有任何 12/23 之後修改的檔案：**demo_prep_003、004、002、002b、002c、002d、001（含 web）、ota_demo_001/native_a2。
- **已追蹤的檔案（scripts/demo-day、demo-day-deferred、src/helix_isac）：**`git diff` 只有 rd_loop.py，那是 12/03 起就存在的工作樹修改，不是這次的變更。
- **12/14 兩場來源資料：**沒有任何 12/23 的寫入。

### 3.2 native 與 Host 的負向測試（[native_negative.py](scripts/native_negative.py)，7／7 PASS）

每案都檢查同樣四點：被拒絕、錯誤碼正確、被竄改的 burst 沒有出現在 RF_RESERVATIONS（沒扣 RF 額度）、`rx_enabled_after=false`。

| 案 | 竄改內容 | 擋下的位置與錯誤碼 |
|---|---|---|
| N1 | JOINT 的 grid 換成 frame101（收據照舊） | native `TDM_CAMERA_WAVEFORM` |
| N2 | 第 2 個 JOINT 帶第 1 個 JOINT 的 grid | native `TDM_CAMERA_WAVEFORM` |
| N3 | 收據改成列兩個 TB（重新 pin） | native `JOINT_ONE_TB` |
| N4 | 收據 pin 的 SHA 錯誤 | native `pinned file mismatch` |
| N5 | tdm 排程（沒有 joint 設定）把 COMM 改成 JOINT | native `TDM_JOB_IDENTITY` |
| N6 | SENSE 帶相機 grid | native `TDM_SENSING_X` |
| N7 | Host 拿上一個 JOINT 的 grid 當 RD 參考 | Host `RD reference identity` |

### 3.3 loopback 情境（[run_loopback.py](scripts/run_loopback.py)）

| 場次 | 設定 | 結果 |
|---|---|---|
| INJ | joint 60 s；burst 3、4、12 的 w1 注入雜訊；burst 6 的窗 10 不給 IQ；burst 8 是空 burst；burst 10 從窗 1 起不給 IQ | 36 個 JOINT，影像 31、RD 33，逐事件結果見下表 |
| CRC5 | joint 60 s；burst 2–6 的 w1 注入雜訊 | 第 6 個 burst 後以 `CONSECUTIVE_CRC_FAILURES` 停止，連續 5 次，RX 已關 |
| RENEW | joint 70 s，續期 30 s | 第 1 次提示答 yes：產生 renew_1、accepted_1，上限升到 100；第 2 次答 no：declined_2；送 SIGINT 後以 STOPPED CTRL_C 結束，RX 已關 |
| smoke_joint_2 | joint 30 s，3 張 fixture | 12／12 個 JOINT 都 CRC 通過、RD 完整、影像與 RD 同源 |
| DJ1 | `scripts/demo-day-joint --schedule joint --mode ota-offline`，120 s，以 12/17 的 pty 驅動執行 | rc 0，SECONDS_LIMIT；JPEG 78、RD 79、CRC 0／78、DEGRADED 0；demo-day 的 SHA256SUMS `sha256sum -c` 結果 rc 0；Serve RESTORED；RX 已關；備援 1 次 |

INJ 逐事件結果：

| burst | rd_state | comm_state | 影像來自 | RD 來自 | CRC 連續數 |
|---|---|---|---|---|---|
| 3 | COMPLETE | CRC_FAIL | 2 | 3 | 1 |
| 4 | COMPLETE | CRC_FAIL | 2 | 4 | 2 |
| 5 | COMPLETE | CRC_PASS | 5 | 5 | 0 |
| 6（缺 1 窗） | DEGRADED | CRC_PASS | 6 | 5 | 0 |
| 8（空） | EMPTY | EMPTY | 7 | 7 | 不計 |
| 10（無 w1） | DEGRADED | NO_W1 | 9 | 9 | 不計 |
| 12 | COMPLETE | CRC_FAIL | 11 | 12 | 1 |

DJ1 的 boot 目錄與 V3 目錄依 demo-day 慣例建在 results/ 頂層，`runs/DJ1/boot`、`runs/DJ1/session` 是指向它們的連結：

- `results/demo_day_shim_20261223_P3PDUA_A2_boot1`：名稱的 boot1 只是場次編號，不是實板開機。
- `results/tdm3_ota_demo_demo_day_shim_20261223_P3PDUA_A2_boot1_1798020857464085074`

### 3.4 單元與整合測試（[test_joint.py](scripts/test_joint.py)，12／12 PASS，[TESTS.json](TESTS.json)）

| 測試 | 內容 |
|---|---|
| unchanged_files | §3.1 |
| joint_reference_identity | INJ 每個 JOINT 都核對通過；拿前一個 grid 或 frame101 當參考，各 35 次全部被擋 |
| bind_joint_matches_decoded_source | 33 個解碼來源都綁到 w1 的 raw SHA |
| budget_joint_counts | 每個 JOINT 扣 64 grids；COMM 或 SENSE 額度用完都會拒絕 JOINT |
| injection_states | §3.3 的逐事件結果，加上 CRC5 |
| renewal_and_stop | RENEW 的授權檔與停止結果 |
| adjacent_waveforms_and_jpegs | 見 §2 B 列 |
| counting_one_joint_one_tb | 決定 3 |
| ota_panel_joint_and_axis | JOINT 進 OTA 面板；軸標示字串；直達格位等於面板計算值；burst 6、8、10 在瀑布圖是空白列 |
| tdm_sense_direct_path | tdm 的 SENSE 事件格位等於面板計算值 |
| dashboard_http | `/`、`/ota.js`、`/app.js`、`/joint.js`、`/api/joint`、`/api/ota`、`/api/state` |
| stages_recorded | J1 與 T1 每個完整事件都有各階段時間 |

## 4. A/B 細節

數字見文首表格；分析腳本是 [analyze.py](scripts/analyze.py)，結果在 [ANALYSIS.json](ANALYSIS.json)。

- **joint 的影像到發布時間反而稍長：**從擷取結束到發布，joint 的中位數約 0.70 s，tdm 的 COMM 約 0.64 s。原因是 joint 一個 burst 要先做 RD 再解碼。
- **joint 送出 JPEG 的等待短很多：**從編好到送出，joint 約 0.19 s，tdm 約 0.86 s（§6）。
- **磁碟：**session 位元組 T1 1.43 GB、J1 1.47 GB（181 個 burst，全部保留）。

## 5. C：用正式 worker 解 12/14 A2 的 w1（[formal_w1_12_14.py](scripts/formal_w1_12_14.py)）

- **worker：**demo 用的同一套正式 worker（002c FastDecoder → RollingDecoderSession → helix_isac_stream_worker.m），沒有套用 demo 的 idle deadline 修改。
- **資料處理：**原始資料唯讀，每個 burst 的 pack 先經 `Packed` 驗證，w1 另存到 `C_formal_w1/<scene>/replay_w1/`。
- **比對方式：**不把預期 TB 交給解碼器，解出來之後再和 frame101 的 TB（`2bcfa391…`）比對。
- **MATLAB：**正常啟動，沒有 license 錯誤，兩場各約 90 s。

| 場次 | burst | w1 raw 與 crc.tsv 相同 | 正式 worker 通過 | crc.tsv（獨立解碼）通過 | 一致 | 不一致的窗 |
|---|---|---|---|---|---|---|
| OFF（TDM3_1797255456361849533） | 120 | 120 | 118（98.3%） | 118 | 120／120 | 無 |
| WALK（TDM3_1797255757396457658） | 120 | 120 | 118（98.3%） | 117 | 119／120 | B38 w1：正式 worker 通過，獨立解碼未通過 |

- **兩邊都失敗的窗：**OFF B43、B45；WALK B61、B68。
- **沒有假通過：**正式 worker 通過的 236 個 TB 全部等於 frame101 的 TB。
- **逐筆結果：**[C_formal_w1/w1_compare.tsv](C_formal_w1/w1_compare.tsv)、[SUMMARY.json](C_formal_w1/SUMMARY.json)。
- 可行性報告提過，WALK B38 有其他窗在 12 次迭代下會多通過；這次正式 worker 的 MMSE 加雙路 LDPC 讓 B38 的 w1 也通過。

## 6. D：各階段時間（中位／p95，ms；J1 與 T1，只算 COMPLETE 事件）

| 階段 | J1 JOINT（n=181） | T1 SENSE（n=170） | T1 COMM（n=169） |
|---|---|---|---|
| 編碼（MATLAB encode，含 group commit） | 650／971 | — | 731／1,111 |
| 編好到送出 job | 192／835 | — | 881／1,209 |
| 送出 job 到 burst 開始 | 17／118 | 17／52 | 17／121 |
| 上傳（native upload_ms） | 0.1／0.2 | 0.1／0.2 | 0.1／0.2 |
| 擷取（burst start → capture_end） | 198／695 | 183／582 | 148／197 |
| 身分核對（joint_reference） | 7／10 | — | — |
| RD（計算、存檔、fsync） | 114／216 | 97／112 | — |
| 解碼（bind、worker、驗證、seal） | 417／564 | — | 317／581 |
| 直達路徑格位（§8） | 34／54 | 18／22 | — |
| 發布（事件與 LATEST） | 68／166 | 118／296 | 291／477 |
| 擷取結束到發布 | 711／955 | 258／455 | 637／950 |

J2、T2 的數字相近，見 ANALYSIS.json。只量測，沒有做效能最佳化。loopback 的上傳只是 shim 的記憶體複製，實板值要另外量。

## 7. E：joint 磁碟上限（300 秒＋續期 1 次）

- **最多幾個 burst：**每個 burst（JOINT 或備援 SENSE）都扣 1 個 SENSE 額度，所以 300＋300 秒最多 600 個 burst。
- **每個 burst 都保留 64 窗原始資料**（6,236,160 B IQ），再加 RD 陣列、解碼證明、編碼與解碼檔。
- **實測（loopback）：**5 場 joint 的 session 位元組對 burst 數做線性回歸。

| 場次 | burst | session 位元組 |
|---|---|---|
| J1 | 181 | 1,474,297,872 |
| J2 | 181 | 1,474,310,160 |
| INJ | 36 | 284,803,088 |
| RENEW | 24 | 199,499,792 |
| CRC5 | 6 | 59,994,128 |

  斜率 8,122,126 B/burst，截距 3.3 MB；單場平均最大 10.0 MB/burst（CRC5，短場的固定開銷占比高）。
- **pcap：**實板 control.pcap 會把 IQ 一起錄下。12/21 boot3 是 1,268,016,521 B／12,470 grids，約 101,686 B/grid，換算每個 burst 64 grids 約 6.51 MB。
- **模型（`scripts/demo-day-joint` 的 `joint_disk_budget`）：**

      600 × (8,700,000 + 64 × 101,686) B = 8,702 MiB
      (8,702 + 160 固定) × 1.25 + 64 = 11,142 MiB

  - 8,700,000 是實測斜率加約 7%。
  - 1.25 是 demo-day 的 MARGIN。
  - 對照：demo-day 原本的 tdm 模型在同條件下是 4,354 MiB；12/21 boot3 的 tdm 實板峰值是 2,874 MiB（300 s，沒有續期）。
- **DJ1：**120 s＋續期 1 次的上限算出 7,879 MiB，實際用量遠低於上限。
- **可用空間：**results/ 所在磁碟目前可用 2.1 TB。
- **限制：**模型以 loopback 加 12/21 pcap 校正；實板上的燒錄量要等上板才能確認。

## 8. RD 圖的距離軸（12/23 補充要求：只改顯示與紀錄，不改演算法）

- **兩種排程都改了：**
  - OTA 主面板（ota.js）的距離軸以該 burst 的直達路徑 tap t_b 為 0。
  - V1 熱圖（app.js）以 2D 峰值格為 0。
  - 對齊沿用現有的整數格做法，沒有做小數格對齊。
- **軸刻度改成公尺：**例如 −23.0 m／0／+23.0 m（±8 格）。說明文字是「距離：相對直達路徑，cΔτ/2，每格 2.87 m，未做絕對校準」。
  - 每格 = c/(2·1740·30 kHz) = 2.8716 m；程式啟動時會檢查它四捨五入後是 2.87。
  - 原本顯示的「tap N（絕對公尺）」改成「直達路徑原始格位 N」。
- **只換標籤文字，原檔不動：**viewer 在送出 ota.js 與 app.js 時做固定的文字替換，每處都檢查只出現一次；兩個來源檔的 SHA 已釘住，檔案沒有改。
- **事件紀錄：**每個 SENSE 與 JOINT 事件都記 `direct_path`：

| 欄位 | 內容 |
|---|---|
| raw_bin | t_b，算法與 ota_live.burst_product 相同的三行；面板不畫的 burst 為 None，並附 reason |
| v1_map_peak_bin | V1 圖的峰值格 |
| definition、range_bin_m、axis | 定義、每格公尺數、軸說明 |
| alignment | INTEGER_BIN |
| compute_ms | 計算時間 |

  測試確認 raw_bin 等於面板的 t_b。loopback 的 identity 模型 RX 等於 TX，所以格位都是 0；實際的格位分布要等 OTA 資料。
- **截圖：**[figures/dashboard_INJ_event3.png](figures/dashboard_INJ_event3.png)（joint，CRC 失敗，影像和 RD 不同源）、[figures/dashboard_T1_event40.png](figures/dashboard_T1_event40.png)（tdm）。

## 9. 編譯器版本與對照組

- **原因：**系統 g++ 在 2026-12-14 從 11.4.0-1ubuntu1~22.04.3 升到 ~22.04.5，所以照紀錄的步驟重建出來的對照組 binary SHA 和 native_a2 不同（`reproduces_base False`）。
- **比對結果：**[CONTROL_COMPARE.json](CONTROL_COMPARE.json)（[control_compare.py](scripts/control_compare.py)）。拿掉 .comment 後逐 section 比對，只有 `.note.gnu.build-id` 不同，`.text` 相同，判定為 `SAME_CODE_EXCEPT_BUILD_ID`。
- **結論：**紀錄的建置步驟在今天的編譯器下仍能產出和 native_a2 相同的程式碼。joint binary 用同一套步驟建置，差異只來自 native_joint.patch。

## 10. 重跑

在 `results/joint_v1_impl_20261223_001/` 執行。每一步都不上板、不發 RF。

    PY=/home/lab609/.venv/bin/python3
    $PY -B ../demo_prep_005/build_native_joint.py ...      # 參數見該檔 docstring
    $PY -B scripts/run_loopback.py INJ CRC5 RENEW T1 J1 T2 J2
    for c in N1 N2 N3 N4 N5 N6 N7; do $PY -B scripts/native_negative.py $c; done
    $PY -B scripts/day_joint.py DJ1 120
    OPENBLAS_NUM_THREADS=1 $PY -B scripts/formal_w1_12_14.py OFF WALK
    $PY -B scripts/analyze.py && $PY -B scripts/test_joint.py
    $PY -B scripts/control_compare.py <scratch dir>

session 原始資料（runs/*/session、C_formal_w1/*/decoder 與 replay_w1）留在本機，沒有 commit。檔案雜湊見 [SHA256SUMS.txt](SHA256SUMS.txt)，共 69 筆：commit 的檔案、兩個 native binary，以及各 run 的 TDM_RECEIPT.json 與 JOINT_SUMMARY.json。在子專案根目錄執行 `sha256sum -c results/joint_v1_impl_20261223_001/SHA256SUMS.txt` 核對。REPORT.md 本身也列在其中，所以之後改報告要重算這一行。

> 後續（2026-12-23 晚間）：`demo_prep_005/demo.py`、`joint.py`、`viewer.py` 與 `scripts/demo-day-joint` 在上板入口一期改過。本表保留 V1 的雜湊，對應 commit `bbfd07aeb8` 的版本，所以對現行檔案核對時這 4 行不符；其餘 65 行與 REPORT.md 都相符。新版的雜湊見 [joint_v1_board_entry_20261223_001/SHA256SUMS.txt](../joint_v1_board_entry_20261223_001/SHA256SUMS.txt)。
