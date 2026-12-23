# Joint V1 上板入口：授權記錄 joint、開放 conducted 與 OTA（2026-12-23 晚間）

範圍：只做離線與 loopback。沒有上板、沒有發 RF、沒有用 sudo、沒有寫 SD、沒有動 tailscale serve、沒有改 PL 與韌體、沒有 push。上一期見 [joint_v1_impl_20261223_001](../joint_v1_impl_20261223_001/REPORT.md)。

## 先看這裡

### 能不能上板

**入口已開放：`scripts/demo-day-joint --mode conducted` 與 `--mode ota`，`--schedule joint|tdm`。每一場仍要操作者在終端當場逐題回答 yes。** 沒有任何題目預先回答，續期也每次重問。

- **授權記錄 joint（使用者核准，視為修正授權紀錄，不另加其他檢查）：**
  - `--schedule joint` 時，RF_AUTH.json 記錄 `joint = {schema: P3_JOINT_V1, tbs_per_burst: 1, replays: 64}`。
  - 問題文字用 [BOARD_AUTH_DRAFT.md](../joint_v1_impl_20261223_001/BOARD_AUTH_DRAFT.md) §2。
  - `--schedule tdm` 沿用 `scripts/p3-session` 原本的問題，RF_AUTH 沒有 joint 欄位。
  - native（`demo_prep_005/native_joint2`）在 authorize() 第一步核對 RF_AUTH 與 config：
    - 一邊有 joint、另一邊沒有，就不符；schema、tbs_per_burst、replays 任一項不同，也不符。
    - 不符時在碰板子之前停下：`P3C_STOP_BEFORE_BOARD: JOINT_AUTH_MISMATCH`。
- **conducted 與 OTA 用同一條 64 窗 demo 管線：**
  - 兩者只差 native 的環境檢查。
  - OTA 沿用 native_a2 原文。
  - conducted 要求 `CONDUCTED`、總衰減 10 dB、無天線，與 a2_host_001/tdm 相同。
- **測試：**20／20 通過（§2）。

### 沒測到或測不到的項目

- **實體授權路徑沒有跑過：**
  - conducted 的 `--day-recorders` 四題，加上 joint_authorize 的實板問答。
  - OTA 的 `--ota-boot-gate`。
  - native 的 PHYSICAL_CONDUCTED／PHYSICAL_OTA 路徑本身。
  - loopback 只驗了 writer 輸出的 RF_AUTH（W1–W6，用真的 K1、零 RF），以及 native 在 OFFLINE_SHIM 下對同一份記錄的核對（A_*）。
- **COMM 配額用完，在 V3 上限下到不了：**
  - V3 的上限是 COMM = SENSE = 秒數，native 也強制這一點：改成 COMM 12 時，native 回 `V3_TIME_AND_ROLE_BOUNDS` 拒絕（Q_COMM3）。
  - loopback 一個 COMM TB 要超過 1 s：Q_COMM 40 s 只用了 30／40；Q_COMM2 每張 JPEG 2 TB，也只用了 37／40。
  - 實板更慢：12/22 BOOT02 300 s 只用了 118 COMM。
  - 所以 COMM 配額用完時的 Host 判斷只有單元測試涵蓋：
    - `demo_prep_003/test_role_budget.py`：COMM_QUOTA_EXHAUSTED。
    - `joint_budget`：COMM 用完時拒絕 JOINT。
  - Q_COMM 與 Q_COMM2 都以 SECONDS_LIMIT 正常結束、RX 已關。
  - joint 下 SENSE 的用量永遠 ≥ COMM，所以一定是 SENSE 先用完，見 Q_JOINT。
- **conducted 不設 A2 TRACK：**與 `scripts/demo-day --mode conducted` 相同，換線與 TRACK 只在 OTA。
- **續期提示文字沒改：**仍是 lease.py 原文。
- **其他沒做的：**
  - Dashboard 截圖。
  - 實板 burst 週期下的備援占比、OTA 通道下 RD 參考的品質、實板 pcap 與磁碟成長：這三項仍是 UNKNOWN。

## 1. 改了什麼

所有修改都在新檔或 005 的副本。`scripts/demo-day`、`scripts/p3-session`、demo_prep_003／004、`ota_demo_001/native_a2`、`a2_host_001/tdm` 的 SHA 都沒變（`unchanged_files` 測試）。

| 檔案 | 內容 |
|---|---|
| `demo_prep_005/build_native_joint2.py` → `native_joint2/`（`aaa79f1e…`） | native_a2 原始碼＋上一期 joint 修改（不變）＋授權修改：`--physical` 接受 PHYSICAL_OTA 與 PHYSICAL_CONDUCTED；新增 `joint_authorization()`（核對 RF_AUTH 的 joint 與 config）；環境檢查依 mode 分 OTA／conducted；OFFLINE_SHIM 的 config 帶 `authorization` 時只做同一個核對（loopback 測試用）。diff 只有這些（`native_build_diff`：6 處修改、8 檔相同）；原始碼差異見 [native_joint2.patch](../demo_prep_005/native_joint2.patch)（對 native_joint，69 行，只有 p3_session_main.cpp） |
| `demo_prep_005/joint_authorize.py`（新） | 讀 `scripts/p3-session`（SHA 釘選 `2edde8c1…`），套 3 處精確替換後執行：加 `--joint`；寫入 joint 欄位；finite_replay 與 terminal_renewal 換成 BOARD_AUTH_DRAFT §2 文字。p3-session 原檔不動 |
| `demo_prep_005/demo.py` | 實體路徑：joint 用 joint_authorize.py，tdm 用 p3-session。取消 `--boot-dir` 拒絕；實體模式要求 `--image P3PDUA_A2`、OTA 要求 `--ota-demo`；注入參數與 `--shim-authorization` 只限 shim。conducted 的 `rf_setup='CONDUCTED_10DB'`、`dashboard='OTA_PANELS'` |
| `demo_prep_005/joint.py` | `VARIANT='JOINT_V1_A2_AUTH'`；`RF_SETUPS=('VERT2450_OTA','CONDUCTED_10DB')`；核對 native 收據的 `physical_modes` |
| `demo_prep_005/viewer.py` | lease.js 的排程說明與瀑布圖「SENSE burst」字樣改為依 `window.JOINT_SCHEDULE` 顯示（只改 005 副本，demo_prep_003/lease.js 不動） |
| `scripts/demo-day-joint` | `MODES=('conducted','ota','offline','ota-offline')`；conducted 與 offline 也傳 `--windows`、`--empty-burst-limit`；開場訊息分實板與預演 |

## 2. 測試（[TESTS.json](TESTS.json)，20／20 PASS）

上一期的 12 項全部用 native_joint2 重跑，另加本期 8 項。

| 測試 | 結果 |
|---|---|
| unchanged_files | 釘選 SHA 全部相同（另加 lease.js、p3-session、demo-day `2871c3da`、a2_host_001/tdm、舊 native_joint `ed0f0b9a`） |
| 上一期 11 項（identity、bind、budget、injection、renewal、counting、OTA panel、tdm direct path、HTTP、stages） | 全部 PASS。INJ：rd_state 與 comm_state 分開；CRC5 以 CONSECUTIVE_CRC_FAILURES 停；RENEW yes→no→SIGINT |
| native_build_diff | 6 處修改、8 檔相同，binary `aaa79f1e…` |
| auth_writer（[WRITER_CHECK.json](runs/AUTH/WRITER_CHECK.json)） | W1 joint：問題文字與 BOARD_AUTH_DRAFT §2 逐字相同，joint={P3_JOINT_V1,1,64}，schema V3。W2 tdm：原文字、無 joint；W1／W2 只差 `joint`。W5 釘選不符被拒；W6 答 no 不寫檔；K1 未變 |
| native_auth_binding | A_OK（joint＋W1）跑完，16 JOINT。A_JT（joint＋tdm 記錄）、A_TJ（tdm＋joint 記錄）、A_R16（replays 16）、A_V0（schema V0）都是 `P3C_STOP_BEFORE_BOARD: JOINT_AUTH_MISMATCH`，預留 0 |
| quota_end | Q_SENSE：SENSE 40／40 用完，SECONDS_LIMIT。Q_JOINT：7 JOINT＋33 備援＝SENSE 40／40，COMM 7。Q_COMM 30／40、Q_COMM2 37／40（未達，見上）。Q_COMM3：native `V3_TIME_AND_ROLE_BOUNDS` 拒絕、無 p3_run。全部非 FAULT 的場次 RX 已關、預留與 grids 一致。test_role_budget PASS |
| demo_day_joint_runs | DJ1 joint／ota-offline 77 JPEG／77 RD；DT1 tdm／ota-offline 63／64；DC1 joint／offline（conducted 預演）78／78；DC2 tdm／offline 70／70。都是 120 s、SECONDS_LIMIT、SHA256SUMS rc 0、Serve RESTORED、RX 已關。DC1 的 V3 問卷出現「同一個 TB 在一個 burst 內重播 64 次」，DC2 為原文字 |
| mode_guard | `--mode bogus` rc 2；缺 `--schedule` rc 2。conducted／ota 本身沒有執行（沒有板子） |
| dashboard_wording | joint（J1、DC1）`JOINT_SCHEDULE=true`、`JOINT_REPLAYS=64`；tdm（T1、DC2）false／null |
| segment_analysis | §4 |

- **DJ1 第一次執行失敗：**
  - MATLAB encoder 自己崩潰（`malloc(): unaligned tcache chunk detected`），不是 license 問題，也不是本期程式。
  - 原場保留在 `runs/DJ1_matlab_crash`，對應 session `tdm3_ota_demo_demo_day_shim_20261223_P3PDUA_A2_boot2_1798037212375730508`。
  - 重跑一次 PASS，對應 boot6。
- **12/23 晚間 `demo-day-joint` 的 loopback 場次（不是實板開機）：**
  - `results/demo_day_shim_20261223_P3PDUA_A2_boot2`～`boot6`，以及對應的 `tdm3_*_demo_day_shim_20261223_P3PDUA_A2_boot{2..6}_*`。
  - boot2 是 DJ1 崩潰那場；boot3–5 分別是 DT1、DC1、DC2；boot6 是 DJ1 重跑。

## 3. joint 對 tdm（loopback，native_joint2，n=3）

設定和上一期相同：300 s、producer 1.0 s、30 張 fixture、`--keep 1000`，執行順序 T1→J1→T2→J2→T3→J3。暖態間隔＝相鄰發布時間差，去掉第一段。

| 場次 | 影像／RD | 暖態影像間隔 中位／平均／p95（s） | RD 頻率（Hz） | grids | 備註 |
|---|---|---|---|---|---|
| T1 tdm | 158／158 | 1.821／1.864／2.476 | 0.530 | 10,428 | 執行期間主機有其他工作，偏慢 |
| J1 joint | 180／181 | 1.617／1.634／1.858 | 0.607 | 11,584 | 備援 1（開場） |
| T2 tdm | 174／174 | 1.621／1.685／2.104 | 0.585 | 11,484 | |
| J2 joint | 186／183 | 1.578／1.585／2.028 | 0.624 | 11,904 | 3 個 JOINT burst STATUS_PARTIAL |
| T3 tdm | 171／171 | 1.660／1.723／2.254 | 0.574 | 11,286 | |
| J3 joint | 186／186 | 1.574／1.566／1.833 | 0.640 | 11,904 | |

- **joint 較快：**
  - 依暖態平均間隔算的影像更新率：+14.1%（T1→J1）、+6.3%（T2→J2）、+10.0%（T3→J3）。
  - RD 頻率：+14.6%、+6.7%、+11.6%。
  - T1 有負載干擾，只看 T2／T3 兩組時約 +6～+10%，和上一期更正後的 +7%／+9% 一致。
- **CRC 與 DEGRADED：**
  - 六場 CRC 失敗都是 0；DEGRADED 只有 J2 有 3 個。
  - J2 的 event 136、169、176 有 64 個 stamp，但只有 8–11 窗有 IQ（`missing_iq` 53–56）：CRC_PASS、RD_SKIPPED。
  - 原因未定，看起來是 loopback 的 datagram 遺失。
- **配額沒用到上限：**六場都以 SECONDS_LIMIT 結束。
- **磁碟：**
  - joint 每 burst 擬合 8.09 MB，加固定 3.65 MB，取自 J1–J3、INJ、RENEW、CRC5 六點。
  - 低於 `demo-day-joint` 的 BURST_BYTES 8.7 MB，所以 300 s＋續期 1 次的上限 11,142 MiB 足夠。

## 4. 分段分析（上板前固定）

腳本：[scripts/segment_rd.py](scripts/segment_rd.py)，SHA-256 `985f01c2f4606e1db745555bb9eee33a457f5a86873a28a0cd61509544aa00a7`。定義寫在檔頭 docstring，之後不改；要換分析就另開新檔、取新名。每份 SEGMENTS.json 都記錄這個 SHA，`segment_analysis` 測試也會核對。

- **時間：**
  - t0 = initial.json 的 deadline_ns − seconds，也就是 dashboard 剩餘秒數倒數的起點。
  - burst 時間 = BURST.json start_ns − t0。
- **分段：**
  - A 無人：0 ≤ t < 95 s。
  - B 走動：105 ≤ t < 195 s。
  - C 無人：205 ≤ t < 300 s。
  - 每個轉換點前後各排除 5 s；t ≥ 300 s（續期時間）也排除。
- **用哪些 burst：**
  - joint 用 JOINT，tdm 用 SENSE；備援 burst 不計入。
  - 必須是完整 aperture：COMPLETE、64 窗、missing_iq 0、stamp 連續、iq.bin SHA 相符。
- **每個 burst 的量：**
  - 用 original 方法，參考波形是該 burst 自己的 TX grid：JOINT 用相機 TB grid，SENSE 用 frame101。
  - 直達 tap = argmax P[DC]。
  - q = (P[±1] + P[±2]) ／ P[DC]，在直達 tap 上取值，對應 ±31.024 與 ±62.048 Hz。
- **統計：**
  - 每段取 q 的線性平均，以 dB 表示。
  - 對比：B−A、B−C、C−A、B−(A∪C)。
  - burst bootstrap 95% CI：10,000 次，seed 20261223。
- **驗證**（[SEGMENT_VALIDATE.json](SEGMENT_VALIDATE.json)，[scripts/segment_validate.py](scripts/segment_validate.py)）：
  - 用同一份逐 burst 程式重算 12/14 A2 OTA 的 229 個 burst（OFF 113、WALK 116）。
  - 與 [joint_grid_feasibility_20261223_001/per_burst.tsv](../joint_grid_feasibility_20261223_001/per_burst.tsv) 的最大相對差 3.96e-16，tap 全同，對比 8.939 dB。PASS。
- **loopback 能跑**（`segments/<T1..J3>/`）：
  - 每段 45–60 個 burst；J1 排除 1 個備援，J2 排除 3 個 PARTIAL。
  - 每段 q 都約 −123.79 dB，對比的絕對值 ≤ 0.002 dB。identity loopback 沒有通道，這個結果符合預期。
- **上板後執行：**
  ```
  $PY -B results/joint_v1_board_entry_20261223_001/scripts/segment_rd.py results/<V3 session> --out results/<新目錄>/segments
  ```

## 5. 其他項目

- **上一期 REPORT 更正（第 5 項）：**
  - 影像更新率依暖態平均間隔約 +7%（+6.9%、+7.9%）。
  - RD 頻率約 +9%（+8.4%、+9.6%）。
  - 寫在 [joint_v1_impl_20261223_001/REPORT.md](../joint_v1_impl_20261223_001/REPORT.md) 原句下方，原句標「已被本更正取代」。
  - 該期 SHA256SUMS 的 REPORT／BOARD_AUTH_DRAFT 兩行已更新。
  - 005 的 4 個程式（demo.py、joint.py、viewer.py、demo-day-joint）因本期修改而與該期記錄不符，屬預期；該期版本在 commit bbfd07aeb8。
- **CLAUDE.md：**加一行 joint V1 入口，內容為已開放 conducted 與 ota，每次上板仍需使用者當場授權。
- **12/22 總結：**[docs/LAB_20261222_SUMMARY.md](../../docs/LAB_20261222_SUMMARY.md)，只依收據寫成，另一個 commit。

## 6. 執行指令（上板時；每一步都要使用者當場授權）

先照 [runbooks/p3_p0/DEMO_DAY_A2_OTA.md](../../runbooks/p3_p0/DEMO_DAY_A2_OTA.md) §1 做 preflight，在終端 2 只看不動：UDP 10000–10002、8765／18765 沒被占用，學弟的程序沒有在用板卡，K1 ok，Serve 沒有 8443。

**conducted**（接線 DAC → 10 dB → ADC，不接天線），在終端 1 執行（需 sudo）：

```bash
cd /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC
scripts/demo-day-joint --schedule joint --mode conducted --image P3PDUA_A2 \
  --k1 results/p3_card_a2_ota_20261215_001/put_K1.json \
  --seconds 300 --upload-period 1.0 --keep 1000 --renewals 1
```

**OTA**（先在 conducted gate 通過，換線提示時換成雙 VERT2450），在終端 1 執行：

```bash
cd /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC
scripts/demo-day-joint --schedule joint --mode ota --image P3PDUA_A2 \
  --k1 results/p3_card_a2_ota_20261215_001/put_K1.json \
  --ota-geometry "雙 VERT2450 直接接板約 13 cm、水平平放、彼此平行、指向遠離路由器" \
  --seconds 300 --upload-period 1.0 --keep 1000 --renewals 1
```

- **tdm 對照：**把 `--schedule joint` 換成 `--schedule tdm`，其他不變。
- **磁碟上限：**由 `demo-day-joint` 計算，300 s＋續期 1 次為 11,142 MiB；啟動時檢查 results/ 的可用空間。
- **走動測試（OTA，§4 的定義）：**
  - 看 dashboard 的剩餘秒數：300→200 s 無人，200→100 s 有人走動，100→0 s 無人。
  - 續期提示答 `no`，讓整場剛好 300 s。
  - 結束後跑 §4 的 segment_rd.py。

## 7. 檔案

- `scripts/`：
  - run_loopback.py：各情境，加上 Q_COMM2／Q_COMM3。
  - auth_writer.py、native_negative.py、day_joint2.py、analyze.py、segment_rd.py、segment_validate.py。
  - make_fixtures2.py：產生 2-TB fixture。
  - comm_quota_shim.py：只限 shim，demo.py 不改。
  - test_joint2.py。
- **結果：**ANALYSIS.json、TESTS.json、SEGMENT_VALIDATE.json、segments/*/、runs/AUTH/WRITER_CHECK.json、runs/N*/CHECK.json。
- **session 原始資料**（runs/*/session、results/tdm3_*、demo_day_shim_*）、runs/AUTH 的授權記錄與 binary 都不進 git。
- 雜湊：[SHA256SUMS.txt](SHA256SUMS.txt)。
