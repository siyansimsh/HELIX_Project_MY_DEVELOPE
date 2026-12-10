# OTA live demo（Host 端）— ota_demo_001（2026-12-11）

目標：老師報告的 live demo 改在 OTA 下進行，同一條鏈路同時顯示解碼影像與感測結果。
範圍：只改 Host。全程未連板、未發射 RF、未改 PL／BOOT／韌體、未寫 SD；學弟的程序與 UDP 10000–10002 未碰（開跑前以 `ss` 確認埠空閒）。
本頁所有驗證都是 shim 或封存資料的離線重播，不等於上板資格。

## 1 入口（A.1）

單一入口是 `scripts/demo-day --mode ota`；離線預演用 `--mode ota-offline`。兩者都必須帶 `--ota-geometry`，否則參數檢查就拒絕，不會碰 lock 或 sudo。

```
scripts/demo-day --mode ota --ota-geometry "雙 VERT2450 相距約 13 cm、面對面、離地 1 m" [--windows 64] [--empty-burst-limit 10]
```

流程：
1. UART／tcpdump 記錄器。與 conducted 相同。
2. conducted boot gate（S4）。與 conducted 相同，總衰減 10 dB。
3. 換線。終端要求移除 conducted 衰減、接上雙 VERT2450（外接 0 dB、無放大器），同時印出幾何描述。只有輸入 `yes` 才繼續，其他輸入或 Ctrl-C 結束本場。答案寫入 `L/SWAP.json`：geometry、時間、gate 收據、`rf_operations 0`。
4. 獨立 V3 OTA demo：`demo.py --ota --ota-demo --ota-geometry G --windows N --empty-burst-limit K`。
   - 手機相機沿用 `--phone-origin`。
   - OTA 的 RF 授權照舊在同一終端逐題回答 yes，題目裡帶入幾何描述。p3-session 規定 OTA 不得搭配 `--day-recorders`，所以這一段不走 recorder handoff。授權邏輯沒有改。
5. Tailscale Serve 8443（手機），結束時清理並復原；產出 `SUMMARY.md`（多一行 OTA demo：換線、幾何、窗數、空 burst 清單）與 `SHA256SUMS.txt`（加入 `SWAP.json`、`RF_AUTH.json`、`INJECTIONS.json`）。

`--mode conducted`／`offline` 的程式路徑不變，見 §6 的回歸結果。

## 2 空 burst 政策（A.2）

**只在 OTA demo 生效。** 條件是 `demo.py --ota-demo`。這時 native 設定會帶 `ota_demo={schema P3_OTA_DEMO_V1, empty_burst_max_consecutive N}`，預設 N=10，可設 1–1000。

**Native。** 新建兩個執行檔，放在新目錄，原有的 OTA native 只讀不改：

| 映像 | 新 native | 來源（未改） | 控制組重建 |
|---|---|---|---|
| P3PDUA | `native_p3pdua`（d551b068…） | `demo_prep_003/native_ota`（0cc781f7…） | 逐 byte 相同 |
| P3PDUA_A2 | `native_a2`（0d2d9499…） | `a2_host_001/ota`（decdd573…） | 逐 byte 相同 |

- 建置腳本：`scripts/build_native.py`。它照 `a2_native.py` 的作法，複製 `effective_sources`，每處文字修改都必須剛好比對到一次，再重跑收據記錄的建置指令。`--control` 不做任何修改，用來證明建置指令能重現原本的執行檔。
- 修改內容（只在 `ota_demo` 存在時生效）：
  - `window_census.inc`：一個 stamp 都沒有（也就沒有 IQ）的 burst，原本以 `NO_IQ_OR_WINDOWS` FAULT。現在改成照常寫 `WINDOWS.json`（`stamp_count 0`、`empty_burst true`），這個 burst 跳過 stamp epoch 檢查（下一個 burst 仍以上一個非空 burst 的最後 tick 為參考），並記入清單。連續 N 個空 burst 就設停止旗標。
  - `tdm_session.hpp`：等該 burst 的收據寫完，再以 `requested_stop`、`end_reason CONSECUTIVE_EMPTY_BURSTS` 正常結束。這不是 FAULT，RF stop 與清理流程不變。
  - `p3_session_main.cpp`：終端收據加 `ota_demo`，含上限、總數，以及每個空 burst 一列（burst、角色、連續數、`observed_ns`）。
- 沒有 `ota_demo` 時，三處都走原路徑。
- **只放寬「零 stamp、零 IQ」這一種情形。** 有 IQ 卻缺 stamp（`RX_STAMP_ABSENT`）、drain 錯誤、多窗或遺失等，照舊 FAULT。12/10 的 off_w64、off_w64_r2、fan_g4_shield_w64 都是 `first_error NO_IQ_OR_WINDOWS`，正是這一種。

**Host。**
- `capture.Radio` 把 `ota_demo` 寫進 native 設定，並要求 build receipt 帶同一 schema。
- `RollingProducts` 遇到 `empty_burst` 時，先核對三件事：確實在 OTA demo 模式、stamp 為 0、`drain_received` 為 0。之後發布 `state DEGRADED`、`delivery EMPTY_BURST` 的事件。
  - COMM 空 burst：該影格記為失敗（後續 chunk 停送，與 CRC gap 相同），照常做群組提交（驗證空 pack、sync、連結 `BURST.json`）。
- `TDM_RECEIPT.json` 的 `ota_demo` 有兩份清單：native 列出的每個空 burst，以及 Host 發布的每個空 burst（事件號與收據路徑）。
- `InjectionBoard` 新增 `--empty-burst K`，只限 shim：讓第 K 次 triggerTX 不開 RX 窗。

| shim 場次 | 注入 | 結果 |
|---|---|---|
| `shim_isolated_001` | P3PDUA，burst 3（SENSE）、6（COMM） | 2 個 DEGRADED，繼續到 `SECONDS_LIMIT`；JPEG 12、RD 13 |
| `shim_consecutive_001` | P3PDUA，N=3；burst 2，5、6、7 | burst 5–7 連續 3 個 → `STOPPED CONSECUTIVE_EMPTY_BURSTS`；native 非 FAULT、RX off |
| `shim_a2_isolated_001` | A2 OTA demo，burst 3、4 | 2 個 DEGRADED（SENSE、COMM），繼續到 `SECONDS_LIMIT` |
| `shim_ota_run_regression_001` | ota_run（無 `--ota-demo`），burst 3 | `FAULT NO_IQ_OR_WINDOWS`，原 native_ota，行為不變 |
| `shim_conducted_regression_001` | conducted，burst 3 | `FAULT NO_IQ_OR_WINDOWS`，native_final，行為不變 |

## 3 Dashboard 版面（B.3–B.5）

**哪些場次用新版面。** `TDM_CONFIG.rf_setup == VERT2450_OTA` 時，`demo_prep_003/viewer.py` 送出 OTA 版面；OTA demo 與 OTA 實驗都適用。conducted 版面完全不變：頁面不含 `ota.js` 與 `<details>`，§6 有實測。

**主頁四格。**
- 接收影像；
- Range–Doppler；
- Doppler 瀑布圖；
- 等化星座。

CFR 振幅、CFR 相位、V1 RD 熱圖（±36 bin）和指標列都移到「診斷」`<details>`，預設收起。V1 的所有元素 id 都保留，`app.js` 不必修改；停止鈕、租約、手機 QR 這些注入元素也照舊。

**處理：`demo_prep_003/ota_live.py`。**
- 以 `SourceFileLoader` 載入 `scripts/ota-fan-rd2`，直接呼叫它的 `cell_power`、`tap_mask`、`Axes`。
- 窗資料取法、matched filter、子載波 IFFT 和收件規則（COMPLETE、N 窗齊、無 missing IQ、seq／tick 等距、逐窗身分），都與 `ota-fan-rd` 的 loader 相同。
- 每個 burst 用自己的直達 tap：t_b = argmax |slot-mean profile|²，位準以 dBc 表示（相對 S_b）。
- 三種模式：
  - 原始：不扣靜態，|FFT_slot(profile)/N|²；
  - MTI：= ota-fan-rd2 `original`，每個 range bin 扣跨 slot 平均；
  - MTI＋amp_mean：= ota-fan-rd2 `amp_mean`，先依 tap±1 的 |c_k| 逐 slot 正規化振幅，再做 MTI。這是 OTA 的預設模式。
- 底噪：該 burst 同族 MTI 圖（原始與 MTI 用 MTI；MTI＋amp_mean 用自己），對所有非零 Doppler 格、全部 range bin 取中位數。
- 色階：底噪 +12 至 +42 dB。+12 dB 以下顯示為背景色。
- 縮放：預設開啟，範圍是 t_b ±8 個 range bin、|f| ≤ 300 Hz。關閉時顯示 t_b −8 至 +56 bin 與全部 Doppler。
- 瀑布圖：每個 SENSE burst 一列，取該 burst 直達 tap 的 Doppler 剖面，處理與 RD 的模式相同。最新一列在最上方，保留 60 個 burst。
  - 不完整 aperture 畫灰列；OTA demo 的空 burst 畫紅列。
- 快取：每個 burst 只計算一次。只保留最近 2 個 burst 的完整圖；更早的只留瀑布列。

**API 與前端。**
- `/api/ota?event=&mode=&zoom=` 回傳 JSON；`ota.js` 每 900 ms 重繪一次。
- 網址 `?event=N` 會把四格都固定在第 N 號事件，用於截圖。`?mode=`、`?zoom=` 設定初始選項。

## 4 離線重播與數值比對（C.6）

### 方法

1. 在同一程序內，以 `viewer.serve` 讀取封存的 run 目錄，由 headless Chrome 截圖。每張截圖固定在一個事件；同名 JSON 存 `/api/ota` 的內容。腳本：`scripts/replay_screens.py`。
2. 重播前後比對 run 目錄的清單（路徑、大小、mtime_ns）：walk 9,099 個檔、off 9,114 個檔，前後完全相同。

**用詞說明。** 這裡的「重播」是 Dashboard 逐事件讀取已封存的產品。IQ 沒有經 emulator 重新串流，因為 shim emulator 只能重送單一 grid。

### 數值比對（`RD2_CHECK.json`：PASS）

- 範圍：ota-fan-rd2 V3 在 `ota_rd2_v3_regression_20261210_001/walk/ANALYSIS.json`（script sha 5fa13193…，與現行檔相同）中採用的那些 burst。
- 方法：對這些 burst，取 dashboard 逐 burst tap 列的平均。
- 結果：與 `spectrum_tap_dbc` 的最大差 ≤ 1.4e-14 dB，`floor_cell_median_dbc` 的差為 0。`original` 對 MTI、`amp_mean` 對 MTI＋amp_mean 皆如此。
- 採用的 burst 與每個 burst 的 tap 也與 ota-fan-rd2 相同：
  - WALK：61 個，另有 59 個不完整 aperture 跳過；
  - OFF：69 個，另有 51 個跳過。
- ±31 Hz（MTI＋amp_mean，平均後）：WALK −44.0／−44.4 dBc，OFF −66.5／−66.6 dBc；兩者與 ANALYSIS.json 相同。

### 截圖（`replay_001/`）

| 截圖 | RD 的 ±31 Hz（底噪以上 dB） | 瀑布圖中 ±31 Hz 任一格超過 +12 dB 的 burst |
|---|---|---|
| walk_r2，事件 205（burst 103），MTI＋amp_mean | +45.6／+45.1 | 22／32 |
| walk_r2，事件 119（burst 60），MTI＋amp_mean | +29.8／+26.2 | 20／33 |
| off_direct，事件 240（burst 120），MTI＋amp_mean | +1.4／+0.9 | 4／38（burst 65、67、71、88） |
| off_direct，事件 240，MTI | +19.3／+19.6 | 38／38 |

說明：瀑布圖的分母是 60 列中的有效列；其餘是不完整 aperture 的灰列。

- 有人走動時，RD 與瀑布圖在 ±31 Hz 都清楚可見。
- 無人時，MTI＋amp_mean 底下大致不可見，60 列中 4 列淡淡超過色階底。
- **但只用 MTI 時，無人也會在 ±31 Hz 出現約 +20 dB。** 這是 slot 間增益漂移洩漏到第一個非零 bin，所以 OTA 預設必須是 MTI＋amp_mean。原始模式與 MTI 只差 0 Hz 那一列。
- 全部 burst 的統計（MTI＋amp_mean，±31 Hz 任一格超過 +12 dB）：WALK 38／61（62%），OFF 5／69（7%）。

## 5 處理時間、更新週期與預設窗數（C.7，`TIMING.json`）

**Dashboard 處理時間。** 本機、單執行緒，每個被採用的 SENSE burst 計一次：

| 窗數 | 合計（中位／p95） | 讀 IQ＋matched filter | 三種 RD＋底噪 | 瀑布列 |
|---|---|---|---|---|
| 16 | 5.3／6.0 ms | 3.7 ms | 1.2 ms | < 0.01 ms |
| 64 | 20.6／24.2 ms | 14.5 ms | 5.1 ms | < 0.01 ms |

**更新週期（封存收據）。**

| 項目 | 16 窗 | 64 窗 | 資料來源 |
|---|---|---|---|
| native SENSE burst（trigger 到驗證完 drain） | 152–153 ms | 449–460 ms | 12/10 OTA 實板 |
| SENSE 發布間隔（中位） | 0.61–0.66 s | 0.94–0.95 s | 12/10 OTA 實板，只有 SENSE、無相機 |
| Dashboard 可畫 RD 的間隔（中位／p95） | 0.60–0.68／2.1–2.5 s | 1.03–1.41／3.1–4.9 s | 同上；p95 受 12/10 約 45% 不完整 aperture 拉高 |
| 暖態 JPEG 發布間隔（中位／p95） | 1.92／3.09、2.47／3.72、2.10／2.68 s | 無實板資料 | 12/09–12/10 conducted 手機場次 |
| 64 窗 OTA demo 的 JPEG 間隔（平均／p95） | — | 1.86／2.20 s | shim 乾跑；emulator 時序，不代表實板 |

**建議 OTA demo 預設 64 窗**（demo-day 的 OTA 模式預設即 `--windows 64`）。理由：
- Doppler bin 在 16 窗是 124 Hz，±31 Hz 的走動會落在 MTI 扣掉的 0 Hz bin，無法顯示；64 窗是 31.0 Hz，BOOT02 走動清楚可見。
- 代價是每個 SENSE burst 多約 0.3 s。依 conducted 16 窗、每個影格配 1 個 SENSE 的 2.1 s JPEG 間隔推估，64 窗約 2.4 s。這是估計值，沒有實板量測。
- 若影像更新太慢，可改 `--sense-every 2`，以感測更新率換取影像更新率；dashboard 處理（約 21 ms）不是瓶頸。

## 6 OTA demo 乾跑與回歸（C.8）

**OTA demo 乾跑（`DRYRUN_OTA_DEMO_DAY.json`：16 項全部 PASS）。**
- 指令：`scripts/demo-day --mode ota-offline --windows 64 --inject-empty-burst 5 --inject-empty-burst 9`，在單一 PTY 執行。
- 過程：
  1. 離線 S4 評分 PASS；
  2. 換線題答 yes，SWAP.json 記下幾何；
  3. 沒有 recorder handoff（V3 不產生 PRECHECK）；
  4. Chrome 假相機經 QR／PIN 配對手機頁，解碼 8 張 JPEG；
  5. 兩個注入的 SENSE 空 burst 以 DEGRADED 發布，並列在收據中；
  6. 以 Dashboard STOP 結束；RX off、Serve 復原、SHA256SUMS 驗證通過。
- 截圖：`dryrun_screens_001/`，含影像、RD、瀑布圖（空 burst 是紅列）與星座。shim 的 RD 內容是 emulator 合成資料，沒有物理意義。

**回歸。**

| 項目 | 結果 |
|---|---|
| `scripts/test-demo-day --case normal --frames 8`（conducted 的 offline 流程） | PASS；8 次 yes/no，SUMMARY 與先前相同，沒有 OTA 那一行 |
| ota_run（`--ota`，不加 `--ota-demo`）無注入 | STOPPED SECONDS_LIMIT（原 native_ota） |
| ota_run 與 conducted 注入空 burst | FAULT NO_IQ_OR_WINDOWS（不變） |
| 原 native 執行檔 | native_ota、a2 ota、native_final、a2 tdm 四個 sha256 皆與 BUILD_RECEIPT 相符 |
| demo_prep_003 測試：test_ota_auth | 6 項 OK |
| demo_prep_003 測試：test_role_budget、test_policy、test_leases、test_native_wait | PASS（`regression_001/`） |
| demo_prep_003 測試：test_dashboard | 失敗，**本輪之前就存在** |
| 參數檢查 | `--ota-demo` 缺 `--ota`、缺 geometry、上限 0：皆拒絕且不建目錄；demo-day 在 ota 模式缺 geometry、正式 OTA 帶注入、非 ota 模式（offline）帶 geometry：皆由 argparse 拒絕 |
| Host 測試套件（`HOST_TEST.json`） | 1,131 項：1 FAIL、8 ERROR，沒有一項由本輪造成（見下） |

Host 測試套件 9 項失敗的分類：
- 2 項是 CLAUDE.md 已列的 test_runner 問題（釘選舊的 cli.py SHA）。
- 7 項是歷史 evidence 測試，它們釘選系統工具的身分：
  - `/usr/bin/python3.10`：12/08 apt 升級到 3.10.12-1~22.04.19，記錄在 dpkg.log；
  - `/usr/bin/x86_64-linux-gnu-as`。
- 9 項都沒有涉及 demo_prep_003、demo-day、ota-fan-rd2 或 ota_demo_001，分類記在 `REGRESSION.json`。

test_dashboard 失敗的原因：自 44c6adda 起，`/api/lease` 會讀 `TDM_CONFIG.json`，而這個測試的 fixture 沒有該檔，請求中斷，提醒文字永遠不出現。本輪的 viewer diff 沒有碰 `/api/lease`。補上 `TDM_CONFIG` 後即可正常回應，已實測；修正不在本輪範圍。

## 7 限制與未驗證（UNKNOWN）

- 沒有實板 OTA 搭配相機的場次。64 窗下的 JPEG 間隔只有估計值。
- 換線步驟與 Serve 的組合只在 shim 走過，正式 OTA 尚未在板上跑過這個入口。
- OTA 授權題（含幾何）在 shim 中不會出現，所以 demo-day 底下的那段問答沒有實際走過。目前的依據有兩項：
  - `test_ota_auth` 已涵蓋題目內容；
  - 已用 PTY 實測：`start_new_session` 的孫程序能從繼承的終端讀到回答。conducted 的 V3 問答本來就走這個方式。
- 實板上的空 burst 是否都屬於「零 stamp、零 IQ」：12/10 的 3 場 FAULT 都是，但其他形態仍會 FAULT。
- 底噪與色階（+12／+42 dB）依 BOOT02 兩場選定。換場地或幾何後可能需要調整，目前寫死在 `ota_live.COLOR_DB`。

## 8 檔案

- Native：`native_p3pdua/`、`native_a2/`（BUILD_RECEIPT、來源、建置 log）、`scripts/build_native.py`
- Host：`demo_prep_003/{demo.py,capture.py,viewer.py,ota_live.py,ota.js}`、`scripts/demo-day`
- 驗證腳本：`scripts/{compare_rd2,replay_screens,timing_survey,dryrun_demo_day}.py`
- 收據：`RD2_CHECK.json`、`replay_001/REPLAY.json`（含 8 張截圖）、`TIMING.json`、`DRYRUN_OTA_DEMO_DAY.json`、`dryrun_screens_001/`、`REGRESSION.json`、`HOST_TEST.json`
- shim 場次（大型 IQ 不進 git）：`shim_*_001/`、乾跑的 `results/demo_day_shim_20261211_P3PDUA_boot1`、`results/tdm3_ota_demo_demo_day_shim_20261211_P3PDUA_boot1_*`
- 手冊：`runbooks/p3_p0/OTA_DEMO.md`
