# Joint V1 上板授權文字草稿（未啟用）

狀態：**草稿，上板入口未開。** `scripts/demo-day-joint` 只接受 `--mode ota-offline`，`demo_prep_005/demo.py` 拒絕 `--boot-dir`。本文件只提供文字，`scripts/p3-session` 沒有改。使用者看過 loopback 結果並另行決定後，才會接到授權流程。

> 後續（2026-12-23 晚間）：本文第 2 節的兩段文字已由 `demo_prep_005/joint_authorize.py` 原樣用於 `--schedule joint` 的授權題目，RF_AUTH.json 記錄 `joint`（P3_JOINT_V1），由 native_joint2 核對；第 3 節第 1、2 項已依使用者決定完成。tdm 沿用 p3-session 原文字。見 [joint_v1_board_entry_20261223_001](../joint_v1_board_entry_20261223_001/REPORT.md)。下文保留草稿原文。

## 1. 每段的 RF 內容與上限

以 300 秒一段、續期一次 300 秒為例。數字依 `--seconds S`、`--extend E` 等比例計算。native 上限的公式不變：SENSE＝COMM＝秒數，grids＝(64+2)×秒數。

| 段 | 秒數 | SENSE 上限 | COMM 上限 | grids 上限（授權） | joint 實際最多可用 |
|---|---|---|---|---|---|
| 初始段 | 300 | 300 | 300 | 19,800 | 300 burst × 64 ＝ 19,200 grids |
| 續期 1（終端另答 yes） | +300 | +300 | +300 | +19,800 | +300 burst × 64 ＝ +19,200 grids |
| 合計 | 600 | 600 | 600 | 39,600 | 600 burst × 64 ＝ 38,400 grids |

- 一個 JOINT burst 的 RF 內容：**同一個 TB 在一個 burst 內重播 64 次。**
  - 一張相機 JPEG 編成 1 個 TB、1 個 grid，上傳一次，在 64 個窗內重播。
  - 計數：1 SENSE＋1 COMM＋64 grids。
- 沒有新 JPEG 時（相機沒有待送影像，也沒有正在編碼的影像），改發 frame101 SENSE：上傳一次、重播 64 次，計 1 SENSE＋64 grids。
- 每個 burst 都會消耗 1 個 SENSE 額度（JOINT 或備援 SENSE 都算）。所以一段最多 S 個 burst，grids 最多 64×S，低於授權上限 66×S。
- 每個窗間隔 123,776 ticks（245.76 MHz，0.504 ms），一個 burst 約 32 ms，和現行 64 窗 SENSE 相同。

## 2. 題目文字（草稿）

對應 `scripts/p3-session` 現行的 `finite_replay` 與 `terminal_renewal`。`{wiring}` 與 OTA 幾何題沿用現行文字。

- finite_replay（joint）：
  > 整場最多 300 個 burst（每個 64 grids）。每個 JOINT burst 只上傳一個相機 TB 的一個 grid，同一個 TB 在一個 burst 內重播 64 次，計 1 SENSE＋1 COMM＋64 grids；沒有新 JPEG 時改發 frame101 SENSE（64 grids）。本段上限 300 SENSE、300 COMM、合計 19,800 grids（joint 實際最多 19,200），300 秒，{wiring}
- terminal_renewal（joint）：
  > 此段 300 秒；每次只在終端另答 yes 才延長 300 秒，每段續期另加最多 300 SENSE、300 COMM、19,800 grids（joint 每段實際最多 300 個 burst × 64 ＝ 19,200 grids；同一個 TB 在一個 burst 內重播 64 次）

## 3. 開入口前要先決定的事（目前未做）

1. **授權與 native 設定的綁定。** 現行 `RF_AUTH.json`（P3_TDM_RF_AUTH_V3）沒有記錄 joint。native 設定的 `joint` 區塊目前只由 Host 寫入。要上板，授權本身應記下 `P3_JOINT_V1`，native 再核對兩者一致。這屬於授權流程的修改，要另外決定是否做、怎麼做。本期依「不新增安全機制」沒有實作。
2. **上板入口。** 要拿掉 `scripts/demo-day-joint` 那一行 `--mode` 檢查，以及 `demo_prep_005/demo.py` 的 `--boot-dir` 拒絕。兩處都要使用者看過結果後明確授權。
3. **續期答案。** 沿用現行做法：每次只在終端另答 yes 才延長，STOP、CRC 連續 5 次停止、空 burst 上限都不變。
4. **磁碟上限。** `joint_disk_budget(300, 300, 1, keep)`，模型見 REPORT 的 E 節。實板 control.pcap 會把 IQ 一起錄下，已依 12/21 boot3 的每 grid 成長量算入。
