# OTA demo 的 COMM CRC 失敗政策 — ota_crc_policy_001（2026-12-14）

範圍：只改 Host，只在 `--ota-demo` 生效。未連板、無 RF、未 commit；native、BOOT、PL 都沒有改。以下驗證都是離線 shim，不等於上板資格。

## 起因

12/14 OTA demo（`tdm3_ota_demo_p3_lab_20261214_P3PDUA_boot1_1797250713199324403`）的第一筆 COMM（Burst 3）CRC 失敗，整場停止。w1 的符號 0–3 被外來脈衝干擾蓋住，DMRS 在符號 2。離線重解當晚 QMC01 八場的 w1，46/960 失敗，全都有干擾。

## 行為

| | OTA demo | conducted、ota_run |
|---|---|---|
| CRC 判定 | 不變 | 不變 |
| 失敗事件 | `state DEGRADED`、`crc false`、`rx_tb_sha null`、`delivery CRC_GAP_HOLD` | `state FAULT`（不變） |
| 影像 | 保留上一張通過的；失敗的 TB 不寫入 `frames/` | 同左 |
| 場次 | 繼續；連續 5 筆以 `STOPPED CONSECUTIVE_CRC_FAILURES` 結束 | 第一筆就 `FAULT CRC_FAILURE`（不變） |

- 計數的分母是「解碼器有給出 CRC 判定的 COMM TB」。空 burst 與缺 IQ 的 COMM 沒有判定，不計入，也不會讓連續計數歸零。通過一筆就歸零。
- 紀錄位置：每筆 COMM 事件的 `crc_policy`（當時累計）、`TDM_RECEIPT.json` 的 `ota_demo.crc`（累計與失敗清單）、`SUMMARY.md` 的「COMM CRC」一行。
- 上限寫在 `demo.py` 的 `CRC_FAILURE_LIMIT = 5`，記入 `TDM_CONFIG.json` 的 `crc_policy`，不寫進 native 設定。沒有命令列選項。

## 驗證

注入方式（`scripts/shim_child.py`）：指定的 COMM burst，兩個 RX 窗換成 Burst 3 的原始 w0、w1（SHA-256 `e406a68e…`），影像輸入用同一場的手機 JPEG。是否失敗由正式 MATLAB 解碼器判定，沒有偽造判定或事件。

| 場次 | 注入 | 結果 |
|---|---|---|
| `shim_001/single` | COMM 1、4 | PASS；繼續到 `SECONDS_LIMIT`，30 筆中 28 張發布 |
| `shim_001/consecutive` | COMM 2–5、7–12 | PASS；連 4 筆後第 6 筆通過，沒有停場；第 7–11 筆連續失敗，於第 11 筆停場 |
| `shim_001/conducted` | COMM 2 | PASS；第一筆失敗即 `FAULT CRC_FAILURE`，沒有新欄位 |
| `shim_001/ota_run` | COMM 2 | PASS；同 conducted |
| `shim_2tb_001` | 每張 2 TB，COMM 4、7 | 影格 2（第 2 塊失敗）與影格 4（第 1 塊失敗）都沒有發布，後面 12 張正常 |
| `DRYRUN_SINGLE.json` | 完整 `demo-day --mode ota-offline`，COMM 1、4 | 16 項 PASS；SUMMARY：失敗 2／8（25.0%）、連續最大 1 |
| `dryrun_consecutive.log` | 同上，COMM 2–7 | SUMMARY：失敗 5／6（83.3%）、連續最大 5、終因正確、RX off、Serve 復原。驅動程式本身以錯誤結束，因為瀏覽器在等第 50 張影像，屬預期 |

回歸：`scripts/test-demo-day --case normal`（conducted 的離線流程）PASS，SUMMARY 沒有 CRC 行；`cases.py` 的 crc、fault、stop 三項與 `demo_prep_003` 的 test_ota_auth、test_role_budget、test_policy、test_leases、test_native_wait 見 `regression/`。

## 限制

- 沒有上板驗證。P3PDUA_A2 映像走同一段 Host 程式，但沒有另外跑 shim。
- 失敗 TB 的原始 IQ 與解碼證據照原本的保留規則，只留最近 8 個 COMM 影格；較早的只剩 JSON 收據。
- 這項修改不會減少 CRC 失敗，只是不因單筆失敗停場。干擾來源仍未證實。
