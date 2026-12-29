# 2026-12-24 ZCU208 九次開機總結（A2，conducted 與 OTA，joint V1 首次上板）

2026-12-24 晚上寫，依收據與操作者當晚口述，板子已斷電。失敗的開機照實列出，所有場次都列，沒有挑選。

**共同條件：**
- 卡片 P3PDUA_A2（BOOT `9a90142c…`）。九次開機都用 K1 [p3_card_a2_ota_20261215_001/put_K1.json](../results/p3_card_a2_ota_20261215_001/put_K1.json)（SHA `09b701de…`）。
- 天線幾何（`--ota-geometry`）：雙 VERT2450 直接接板約 13 cm、水平平放、彼此平行、指向遠離路由器。
- 參數：64 窗、空 burst 連續上限 10、`--keep 1000`、`--renewals 1`。
- 各開機目錄的 `sha256sum -c SHA256SUMS.txt` 全部通過：BOOT01 8、02 12、03 12、04 25、05 12、06 58、07 45、08 42、09 45 檔。
- 入口依 SUMMARY 格式判斷：
  - BOOT02–05 是 `scripts/demo-day`，standard 門檻、單場；
  - BOOT06–09 是 `scripts/demo-day-joint --mode ota --gate-profile weak-atten --sequence …`。
- 每次上板都經使用者當場授權。

**實驗環境條件與已知限制（以後的實驗與 demo 都適用）：**
- ZCU208 旁邊很近的地方一直放著一台 ASUS Wi-Fi 路由器。實驗室網路靠它，不能關。
  - 今晚沒有做關閉 Wi-Fi 的對照。
  - 之後的實驗與 demo 也都在 Wi-Fi 開著的環境進行。
- OTA 各場都有頻率形狀相近的額外雜訊（見第 4 節）。**首要懷疑為鄰近的 Wi-Fi 路由器，未做關閉對照，因此未證實。**
- 10 dB 衰減器比以往多約 4–5 dB 損耗，所以 BOOT06–09 用 weak-atten 門檻（臨時措施，見 DECISIONS 12/24）。
  - weak-atten 的開機結果不併入 standard 開機統計。

## 1. 結論

| 開機 | UART 開機 | 入口／門檻 | 結果 |
|---|---|---|---|
| BOOT01 | （未記錄，15:50:36 收尾） | demo-day conducted | **未完成**：USB-UART 沒接。`uart recorder exited 1`（找不到 `/dev/serial/by-id/usb-Xilinx_ZCU208_…-if01-port0`），gate 沒有執行 |
| BOOT02 | 15:53:53 | demo-day conducted／standard | **gate FAIL**：SNR 21.76 dB、EVM 最大 10.68%（8 窗超過 10%） |
| BOOT03 | 16:03:17 | demo-day conducted／standard | **gate FAIL**：SNR 22.42 dB（EVM 最大 8.07%） |
| BOOT04 | 16:24:20 | demo-day conducted／standard | gate PASS（35.25 dB）。tdm 300 s 完成，CRC 0／174。**實際是無衰減器直連**，不得與 10 dB 場次比較（見第 2 節） |
| BOOT05 | 16:43:13 | demo-day ota／standard | **gate FAIL**：SNR 21.70 dB、EVM 最大 10.44%（13 窗超過 10%）；沒有換線、沒有 V3 |
| BOOT06 | 18:05:22 | demo-day-joint `--sequence joint,tdm,joint`／weak-atten | gate PASS（21.75 dB）。三場都完成。**操作者隨意走動、開風扇，第 1 場轉過天線，不可用於走動／靜止比較** |
| BOOT07 | 18:39:22 | demo-day-joint `--sequence joint,tdm`／weak-atten | gate PASS（27.27 dB）。兩場都完成 |
| BOOT08 | 19:04:02 | demo-day-joint `--sequence tdm,joint`／weak-atten | gate PASS（25.95 dB）。第 1 場 tdm 完成。**第 2 場 joint 在 RF 前失敗**：MATLAB 登入過期，`MATLAB encoder exited`，`STOPPED_IN_RUN_2` |
| BOOT09 | 19:26:52 | demo-day-joint `--sequence tdm,joint`／weak-atten | gate PASS（28.03 dB）。兩場都跑到結束；第 2 場 joint **CRC 17／171，連續 5 次失敗停場** |

- 與 weak-atten 回算一致：BOOT02、03、05 在 standard 下 FAIL，在 weak-atten 下會 PASS。
  - 見 [gate_profile_weak_atten_20261224_001](../results/gate_profile_weak_atten_20261224_001/REPORT.md)。
  - 收據維持 FAIL。
- 同一個衰減器配置下，開機 SNR 前後兩群：
  - BOOT02、03、05、06 是 21.7–22.4 dB；
  - BOOT07、08、09 是 26.0–28.0 dB。
  - 原因沒有記錄，未知。
- **12/29 更正（BOOT04 排程）：**上表 BOOT04 列的「tdm 300 s 完成」應為 **joint 300 s 完成**（174 個 JOINT＋1 個備援 SENSE），原句保留。依據見第 3 節表格下方的更正。
- **12/29 更正（BOOT02–05 的入口）：**共同條件中「BOOT02–05 是 `scripts/demo-day`」與上表 BOOT04 列的「demo-day conducted」，原句保留，以本條為準：
  - **BOOT04 的入口是 `scripts/demo-day-joint --schedule joint`**（conducted，standard 門檻；當時還沒有 `--gate-profile`）。
    - 依據：本場 TDM_CONFIG.json 的 `build` 指向 demo_prep_005/native_joint2，`schedule` 是 `joint`。`scripts/demo-day` 執行的是 demo_prep_003/demo.py，不會產生 joint。
    - 12/23 版的 demo-day-joint（c67f4faa0a）沿用 demo-day 的 SUMMARY 格式，所以當晚只看 SUMMARY 格式會誤判成 demo-day。
  - **BOOT02、03、05 的入口無法從收據確認。**這三次 gate 都沒過，沒有 V3 session；開機目錄（BOOT_GATE、BOOT_NOTES、RECORDERS、SUMMARY 等）也沒有記錄用的是哪個入口。

## 2. 開機與 BOOT_GATE

| 開機 | BOOT_GATE | SNR 中位數 | EVM 最大（w1–w15） | 相位最大 | 直達 tap | 原因 |
|---|---|---|---|---|---|---|
| BOOT01 | NOT_COMPLETED | — | — | — | — | recorders 階段失敗 |
| BOOT02 | FAIL | 21.76 dB | 10.68% | 0.37° | 5 | steady pilot SNR or coverage、EVM |
| BOOT03 | FAIL | 22.42 dB | 8.07% | 0.31° | 4 | steady pilot SNR or coverage |
| BOOT04 | PASS | 35.25 dB | 2.19% | 0.04° | 7 | — |
| BOOT05 | FAIL | 21.70 dB | 10.44% | 0.44° | 6 | steady pilot SNR or coverage、EVM |
| BOOT06 | PASS（weak-atten） | 21.75 dB | 10.09% | 0.48° | 4 | — |
| BOOT07 | PASS（weak-atten） | 27.27 dB | 5.01% | 0.19° | 3 | — |
| BOOT08 | PASS（weak-atten） | 25.95 dB | 5.65% | 0.25° | 8 | — |
| BOOT09 | PASS（weak-atten） | 28.03 dB | 4.19% | 0.14° | 5 | — |

- standard 門檻：≥23 dB、≤10%、±20°。weak-atten：≥20 dB、≤14%、±20°。
- BOOT_GATE.json 的 `gate_profile` 與 `gate_limits` 只在 BOOT06–09 出現。
- **BOOT01：**
  - `PRECHECK.json` 寫 `uart recorder exited 1`；uart.log 是 FileNotFoundError，也就是 USB-UART 沒接。
  - SUMMARY 提示的 uart 錄製程序 PID 2471431，晚上檢查時已不存在。
- **BOOT04 接線更正：**授權題答的是「總衰減 10 dB」，實際是 DAC → 同軸線 → ADC 直連，沒有衰減器。
  - 操作者已在開機目錄留下 [OPERATOR_TOPOLOGY_CORRECTION.md](../results/p3_lab_20261224_P3PDUA_A2_boot4/OPERATOR_TOPOLOGY_CORRECTION.md)（SHA `9fdea792…`，已確認存在）：「本場 gate 與 SNR 不得和 10 dB 場次比較，也不計入 10 dB 開機品質統計。」
  - S4_AUTH、RF_AUTH、SUMMARY 中的「總衰減 10 dB」以這份更正為準。原收據沒有改。

## 3. 各場結果

時間都從該次開機的 UART 起點算。CRC 分母是做過 CRC 判定的 COMM／JOINT burst。

| 開機-場 | 排程 | 開始／RF 起點／結束 | 終因 | JPEG／RD／DEGRADED／取代 | CRC 失敗（連續最大） | 空 burst | 暖態發布間隔 平均／p95 | ingress→發布 平均／p95 |
|---|---|---|---|---|---|---|---|---|
| 04 | tdm（conducted 直連） | — | SECONDS_LIMIT | 174／175／0／121 | 0／174（0） | 0 | 1.660／2.533 s | 3.860／5.642 s |
| 06-1 | joint | 105.7／149.5／762.2 s（含續期 1 次） | SECONDS_LIMIT | 344／351／104／240 | 6／350（1） | 5（#122、#319–#322） | 1.723／2.239 s | 3.830／4.577 s |
| 06-2 | tdm | 784.3／818.0／1129.5 s | SECONDS_LIMIT | 132／137／35／160 | 2／134（1） | 0 | 2.224／3.120 s | 3.672／4.462 s |
| 06-3 | joint | 1138.9／1179.6／1490.0 s | SECONDS_LIMIT | 171／175／38／122 | 3／174（1） | 0 | 1.699／2.468 s | 3.837／4.919 s |
| 07-1 | joint | 74.3／121.8／432.3 s | SECONDS_LIMIT | 176／182／63／115 | 5／181（1） | 0 | 1.658／2.100 s | 3.704／4.542 s |
| 07-2 | tdm | 447.8／480.4／790.5 s | SECONDS_LIMIT | 129／138／67／158 | 2／131（1） | 5（COMM #69、#77、#147、#157、#159） | 2.251／3.998 s | 3.617／4.718 s |
| 08-1 | tdm | 62.4／132.7／442.9 s | SECONDS_LIMIT | 137／141／37／156 | 2／139（1） | 0 | 2.136／2.553 s | 3.595／4.285 s |
| 08-2 | joint | 450.5／—／465.3 s | `RuntimeError: MATLAB encoder exited` | 0／0／0／0 | — | — | — | — |
| 09-1 | tdm | 52.4／94.4／404.9 s | SECONDS_LIMIT | 139／143／20／154 | 3／142（1） | 0 | 2.109／2.558 s | 3.547／4.376 s |
| 09-2 | joint | 410.3／441.3／746.7 s | **CONSECUTIVE_CRC_FAILURES** | 154／173／38／120 | **17／171（5）** | 0 | 1.806／2.897 s | 3.853／5.068 s |

- **12/29 更正（04 列的排程）：**表中 04 列的「tdm（conducted 直連）」應為 **joint（conducted 直連）**，原句保留；同列其他數字不變。
  - 依據（只讀 V3 session `tdm3_phone_day_p3_lab_20261224_P3PDUA_A2_boot4_1798100646024780712` 的原始資料）：
    - TDM_CONFIG.json（SHA `2440b307…`）：`schedule` 是 `joint`，`joint.schema` 是 `P3_JOINT_V1`，備援規則為 `FRAME101_SENSE_WHEN_NO_NEW_JPEG`。`build` 指向 demo_prep_005/native_joint2。
    - RF_RESERVATIONS.tsv（SHA `749e581b…`）：175 列，其中 174 個 JOINT、1 個 SENSE（第 1 個 burst），每列都是 64 窗。175 列的 config_sha256 都等於本場 P3_SESSION_CONFIG.json 的 SHA（`625f4d6b…`）。
    - TDM_RECEIPT.json：`joint.schedule` 是 `joint`，174 個 JOINT、1 個備援；用量 `joint_bursts` 174、`sensing_bursts` 175、`total_grids` 11200（＝175×64）。
    - RF_AUTH.json 帶有 `P3_JOINT_V1`。
    - [lab_20261224_review_001](../results/lab_20261224_review_001/REPORT.md) 的 noise/…boot4…/bursts.tsv 一樣是 174 個 JOINT＋1 個 SENSE、全部 64 窗。
  - 目錄名開頭的 `tdm3_` 是所有 V3 session 共用的前綴，不代表排程。
  - 表下方「joint 與 tdm 的暖態發布間隔」只比較 OTA 各場，原本就沒有算入 04，所以數字不受這項更正影響。

- 各場的 RX enabled after 都是 False，Serve 都是 RESTORED，記錄器退出碼 uart 0、pcap 0。
- 場間檢查：BOOT06–09 每場結束都是 `RX_OFF_TRACK_ON`（RX 已關、TRACK 讀回 ON K=2）。
- A2 TRACK 的 pre／set／post 每場都 PASS。BOOT06–09 在開機目錄有 `A2_TRACK_ON_after_runNN.json`。
- **joint 與 tdm 的暖態發布間隔**（只是描述，各場條件不同）：
  - joint 四場（06-1、06-3、07-1、09-2；08-2 沒有資料）是 1.66–1.81 s；
  - tdm 四場是 2.11–2.25 s。
- **BOOT06 操作者補充**（[OPERATOR_ACTIVITY_NOTE.md](../results/p3_lab_20261224_P3PDUA_A2_boot6/OPERATOR_ACTIVITY_NOTE.md)，SHA `6841961c…`）：
  - 三場都沒有依照「靜止／走動／靜止」分段，期間隨機走動並使用風扇，時間未記錄。
  - 第 1 場約 300–600 s（續期後）用手改變過兩支天線的方向。
  - 三場都不得用於走動對靜止的分析。第 1 場 300 s 後的 CRC、DEGRADED 不得與其他場次比較。
  - 第 2、3 場開始前，天線已轉回水平平放、彼此平行（口述）。
  - 第 1 場 #319–#322 連續 4 個空 burst 落在轉天線的時段。
- **BOOT08 第 2 場：**
  - 第 1 場 tdm 正常結束、場間檢查通過，第 2 場 joint 啟動 MATLAB 編碼器時失敗。
  - encoder/matlab.log 是 0 byte，decoder 也以 returncode 1 結束、沒有輸出。
  - 根因依使用者判斷是 R2025b 的 MathWorks 登入過期，啟動時跳出登入要求；收據本身無法獨立確認這一點。
  - 沒有 RF 授權（`authorizations/initial.json` 不存在），也就沒有發 RF。
  - 依 `--sequence` 規則顯示斷電提示並收尾。
- **BOOT09：**
  - 兩場的手機都用行動網路，不是實驗室 Wi-Fi。
  - 操作者表示現場沒有其他無線設備在用；ASUS 路由器照常開著。

## 4. 事後探索性分析（看過資料後才做）

- 使用者當晚的分析：[joint_board_20261224_001](../results/joint_board_20261224_001/README.md)
  - 包含 crc_time_check.py、noise_hits.py、noise_hits.txt、兩個 crc_time TSV，以及五場的 SEGMENTS.json／per_burst.tsv。
  - noise_hits.txt 裡的 `demo_day_shim` 段落是零 RF 排練，不列入。
- 獨立覆核：[lab_20261224_review_001](../results/lab_20261224_review_001/REPORT.md)，作法和 noise_hits.py 不同。

### 4.1 BOOT09 joint 的 CRC

- 17／171 次失敗，以 `CONSECUTIVE_CRC_FAILURES` 停場（#169–#173 連續 5 次）。
- 約 256 s 後惡化：
  - 0–256 s 只有零星 4 次（44.95、88.37、99.42、209.2 s）；
  - 256.1 s（#149）起，45 個 burst 內失敗 13 次；
  - 264.8 s 起每個 burst 缺 28–57 窗。
- 兩份分析都得到這個結果。

### 4.2 走動對靜止

以 12/23 事先固定的 segment_rd.py 原樣計算。B−(A∪C) 的 95% bootstrap 區間不校正時間相關與多重比較。

| 場次 | 排程 | B−(A∪C) dB [95% CI] | 備註 |
|---|---|---|---|
| 06-1 | joint | −4.22 [−6.20, −2.21] | **不可用**：隨機走動、開風扇、轉天線 |
| 06-2 | tdm | −1.35 [−3.18, 0.40] | **不可用**：隨機走動、開風扇 |
| 06-3 | joint | −6.47 [−10.70, −1.09] | **不可用**：隨機走動、開風扇 |
| 07-1 | joint | +12.99 [5.80, 17.88] | |
| 07-2 | tdm | +13.85 [8.09, 16.99] | |
| 08-1 | tdm | +2.32 [0.42, 3.95] | |
| 09-1 | tdm | **+3.64 [−1.05, 6.59]** | 區間含 0 |
| 09-2 | joint | **+10.81 [5.10, 14.61]** | C 段只有 26 burst（256 s 後大量缺窗被排除） |

- BOOT07–09 是否照 100–200 s 走動，沒有逐場的操作紀錄。
- 樣本少、條件不同，joint 與 tdm 的差異不下結論。

### 4.3 額外雜訊（覆核結論）

- **OTA 各場都有頻率形狀相近的額外雜訊：成立。**
  - 15 場 OTA（12/14–12/24）的額外雜訊集中在同一組頻帶（12 帶中第 0、3、4、5 帶，第 4 帶約 +20 dB）。
  - 各場與參考形狀的 r 都 ≥ 0.979。
  - 12/14 第一次 OTA 起就有，不是 12/24 才出現。
  - 這個形狀不跟通道頻譜走，比較像外加的訊號；這只是形狀上的判斷，不是證明。
- **conducted BOOT04 沒有這種形狀：成立。**
  - 它的額外雜訊窗全部是每個 burst 的第 0 窗，而且全頻帶平坦，屬於固定位置的現象，和 OTA 的不同類。
  - 限制：conducted 對照只有一場，而且是直連。
- **12/22 BOOT02（tdm）第一分鐘與 12/24 BOOT09 joint 最後一分鐘是同類事件：有支持。**
  - 所有場次裡，額外雜訊窗 ≥ 10% 的分鐘只有這兩段（18.98% 與 14.55%）。
  - 兩段的形狀 r = 0.949。
  - 兩段都同時出現大量缺窗（485、847）與 CRC 失敗（3／16、13／33）。
  - 兩段的雜訊都擴散到平常那組頻帶的兩旁。
  - 只有兩例。
- **CRC 與 w1：**
  - 12/24 OTA 全部 40 次 CRC 失敗，解碼用的 w1 殘差都比底噪高 ≥ 6 dB；12/14–12/22 的 10 次也一樣。
  - w1 正常卻失敗的情形是 0 次。
  - 失敗的 joint burst 通常只有 4–13 窗被打到。
- **來源：**首要懷疑為鄰近的 Wi-Fi 路由器，未做關閉對照，因此未證實。

## 5. 沒有記錄或不能判定的項目

- BOOT01 的開機時間（UART 沒接）、各次開機之間的斷電與冷卻時間。
- BOOT02–05 與 BOOT06–09 開機 SNR 相差 4–6 dB 的原因，例如接頭或衰減器狀態。
- BOOT07–09 每場實際的走動時段。
- 額外雜訊的來源（Wi-Fi 路由器未做關閉對照）。
- BOOT08 第 2 場 MATLAB 失敗的直接證據：日誌是 0 byte，根因依使用者現場判斷。

## 6. 下一步

1. MATLAB 啟動檢查：上電前確認 MATLAB 能非互動啟動、5G Toolbox 可用。`--sequence` 第 2 場起，編碼器失敗時保留板卡狀態，等使用者修好再重試。
2. demo_prep_005 加上 `--deferred-sync`。
3. **延後寫入版上板後，優先做「joint 換時窗重解」的離線驗證。**在 Wi-Fi 不能關的環境下，這是目前唯一的改善手段。
   - 12/24 資料的離線驗證另外做，結果另存新目錄。
   - 依據是第 4.3 節：失敗時通常只有少數窗被打到。
   - 「只用 w1」與「含重解」的 CRC 分開統計。

## 7. 補充：BOOT10、BOOT11（延後寫入，2026-12-24 深夜補寫）

本節依收據與操作者口述補寫。前面第 1–6 節寫的是 BOOT01–09，內容不變。

| 開機 | UART 開機 | 入口 | 結果 |
|---|---|---|---|
| BOOT10 | 20:38:05 | demo-day-joint `--sequence joint,tdm,tdm,joint --gate-profile weak-atten --deferred-sync` | gate PASS（24.02 dB、EVM 最大 7.74%，以 weak-atten 判定）。第 1 場 joint、第 2 場 tdm 完成。**第 3 場在 RF 前停止**：同一台主機的 Tailscale Serve 設定有變動，demo-day 拒絕繼續。**不是板卡問題。**`STOPPED_IN_RUN_3`，第 4 場沒有執行 |
| BOOT11 | 21:00:52 | demo-day-joint `--sequence tdm,joint --gate-profile weak-atten --deferred-sync` | gate PASS（24.36 dB、EVM 最大 7.44%，以 weak-atten 判定）。tdm、joint 兩場都完成 |

- **BOOT10 第 3 場的 Serve 變動**（遮去主機名後比對 phone_serve/ 快照）：
  - 第 3 場開始前，443 埠多了一個別人的路徑 `/dcic/`，指向其他使用者的檔案；
  - 我們的 8443 項目沒有變；
  - demo-day 的檢查要求「除了本場的 8443 之外完全不變」，因此停場，收尾也以 `RESTORE_CONFLICT` 拒絕清除 8443。
- **BOOT11：**收尾時 443 埠多了別人的 `/hls/` 路徑，同樣是 `RESTORE_CONFLICT`。BOOT11 的兩場都已正常結束，不受影響。
  - BOOT11 開始時 Serve 裡沒有 8443，表示 BOOT10 留下的 8443 在兩次開機之間已被清除。
  - BOOT11 結束後 8443 項目是否還在，收據沒有記錄（未確認）。
- **BOOT10 第 1 場 joint：**
  - 約 250 s 後手機停止送圖：最後一個 JOINT 在 250.04 s 發布，之後 50 個 burst 都是備援 SENSE。原因未確認。
  - 速度比較只用手機正常送圖的時段（< 250 s）。
- **延後寫入紀錄**（DURABILITY.json）：
  - BOOT10：syncfs 0.042 s、0.180 s；
  - BOOT11：syncfs 0.178 s、0.254 s；
  - 每場保留 fsync 16 次，略過 9,443–15,088 次。
- MATLAB 上電前檢查：兩次開機都通過（MATLAB_PRECHECK.json）。
- 開機目錄 `sha256sum -c`：BOOT10 51 檔、BOOT11 47 檔，全部通過。

### 7.1 12/24 全部 OTA 場次（嚴格與延後寫入分開）

| 寫入 | 場次 | 排程 | 暖態 JPEG 間隔 平均／p95 | CRC 失敗（連續最大） | 額外雜訊窗 ≥4× | 走動對比 B−(A∪C) dB [95% CI] |
|---|---|---|---|---|---|---|
| 嚴格 | 06-1 | joint | 1.723／2.239 s | 6／350（1） | 2.42% | 不可用（隨機走動、轉天線） |
| 嚴格 | 06-2 | tdm | 2.224／3.120 s | 2／134（1） | 2.91% | 不可用 |
| 嚴格 | 06-3 | joint | 1.699／2.468 s | 3／174（1） | 2.16% | 不可用 |
| 嚴格 | 07-1 | joint | 1.658／2.100 s | 5／181（1） | 1.13% | +12.99 [5.80, 17.88] |
| 嚴格 | 07-2 | tdm | 2.251／3.998 s | 2／131（1） | 1.80% | +13.85 [8.09, 16.99] |
| 嚴格 | 08-1 | tdm | 2.136／2.553 s | 2／139（1） | 2.39% | +2.32 [0.42, 3.95] |
| 嚴格 | 08-2 | joint | — | —（RF 前失敗） | — | — |
| 嚴格 | 09-1 | tdm | 2.109／2.558 s | 3／142（1） | 3.52% | +3.64 [−1.05, 6.59] |
| 嚴格 | 09-2 | joint | 1.806／2.897 s | 17／171（5，停場） | 3.86% | +10.81 [5.10, 14.61] |
| 延後 | 10-1 | joint | 1.489／2.187 s（< 250 s，n=159） | 6／168（1） | 2.76% | +4.54 [0.79, 7.24] |
| 延後 | 10-2 | tdm | 1.396／1.996 s | 4／213（2） | 2.48% | +3.47 [1.29, 5.66] |
| 延後 | 10-3 | tdm | — | —（RF 前停止，Serve 變動） | — | — |
| 延後 | 11-1 | tdm | 1.824／2.923 s | 6／166（1） | 2.99% | +2.16 [−0.34, 4.47] |
| 延後 | 11-2 | joint | 1.906／2.508 s | 4／158（1） | 2.25% | +14.60 [5.79, 18.53] |

- 對照：conducted BOOT04（嚴格、直連）是 1.660／2.533 s，CRC 0／174。額外雜訊窗只有 w0 固定位置的 1.56%。
- 額外雜訊與 CRC：12/24 OTA 全部 60 次 CRC 失敗（joint 41、tdm 19）發生時，w1 都被額外雜訊打到（≥ +6 dB）。
  - 額外雜訊窗 ≥ 10% 的分鐘只有 BOOT09 joint 240–300 s，BOOT10、11 沒有。
- **不做 joint 與 tdm 的優劣結論。**場次順序、時間、寫入模式、走動是否照表、手機送圖、開機 SNR 都不同，每種條件只有 1–4 場。
  - 暖態間隔：嚴格寫入下 joint 場 1.66–1.81 s、tdm 場 2.11–2.25 s；延後寫入下 joint 場 1.489、1.906 s，tdm 場 1.396、1.824 s。兩種寫入模式下的相對關係不一致，而且都混雜了時間與條件，不能歸因於排程；
  - 走動對比在 joint 與 tdm 都有大有小。
- 嚴格與延後寫入之間的差異同樣不下結論：BOOT10、11 的開機 SNR（24.0、24.4 dB）比 BOOT07–09（26.0–28.0 dB）低 1.6–4.0 dB，也是不同時段。
- 覆核與計算：[lab_20261224_review_002](../results/lab_20261224_review_002/REPORT.md)。
  - 使用者當晚新增的探索性腳本與輸出：joint_board_20261224_001 的 boot10_*、boot11_*、stage_times.py／stage_times.txt，見該目錄的 README。

### 7.2 待查

- BOOT10 joint 約 250 s 後手機停止送圖的原因。
- 延後寫入下 joint 的 capture 時間（BOOT10 中位數 396 ms、BOOT11 665 ms），以及 BOOT11 tdm 約 200 s 後變慢。另外分析。
- 8443 清理：BOOT11 收尾時因他人新增路徑而拒絕清除，目前 Serve 狀態沒有記錄。
