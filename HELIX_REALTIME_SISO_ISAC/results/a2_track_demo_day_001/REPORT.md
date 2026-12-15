# demo-day：A2 自動設定 TRACK ON 與 `--keep`（2026-12-15，離線）

使用者 12/15 批准的 Host 修改，設計見 [LAB_20261215_SUMMARY](../../docs/LAB_20261215_SUMMARY.md) §6.1、§6.2。這次沒有碰板卡、沒有發 RF、沒有 commit。

## 1. 修改

| 檔案 | 內容 |
|---|---|
| `scripts/demo-day`（`306db843…` → `2871c3da…`） | A2 TRACK 題與讀寫、V3 後讀回、SUMMARY 的 TRACK 行；`--keep`、`--renewals` 與磁碟預算；啟動前檢查磁碟空間 |
| `runbooks/p3_p0/OTA_DEMO.md` | 追加「A2 映像：demo-day 自動設定 TRACK ON」「保留全部 JPEG」兩節 |
| `runbooks/p3_p0/DEMO_DAY_CHEATSHEET.md` | 步驟 2 加上 `--keep 1000 --renewals 1`；步驟 8 加上 DISK_LIMIT 說明；新增 G 節「A2 卡」；F 節備援的場次變數由 `M` 改為 `T`，避免和掛載點 `M=/mnt/sd` 衝突 |

`a2_track.py`、`test_a2_track.py`、demo.py、native、PL 都沒有改。

### demo-day 的行為

只有 `self.a2 = (--mode ota 或 ota-offline) 且 --image P3PDUA_A2` 時才有以下行為。P3PDUA、conducted、offline 都不會進入這些程式碼。

1. `run()` 的順序：`gate()` → `track_on()`（只限 A2）→ `swap()` → `v3()`。
2. `track_on()`：
   1. 確認 gate PASS，而且沒有執行中的 stage。
   2. 印出「conducted gate PASS，RF 已停。A2 TRACK 將設為 ON（寫 PL 暫存器、不發 RF）？(yes/no)」，讀取的方式與換線題相同。
   3. 寫入 `A2_TRACK_AUTH.json`。答案不是 `yes` 時，以 `InterruptedError('A2 TRACK not authorized')` 結束。
   4. 用 `ss -H -uan` 檢查 UDP 10000–10002（本機或對端埠），用 `ps` 檢查有沒有 `p3_continuous_session`。結果記進 AUTH；有任何一項被占用，就以 `A2 TRACK precheck` 結束。
   5. 執行 `a2_track.py read --expect off --k 2`，產生 `A2_TRACK_OFF_pre.json`。verdict 必須是 PASS。
   6. 執行 `a2_track.py set --mode on --k 2`，產生 `A2_TRACK_ON_set.json`。verdict 必須是 PASS，而且 `after.requested` 和 `after.applied` 都要是 `{enable: true, k: 2}`。
   7. 每一步都不重試，逾時 40 秒，在獨立的 session 中執行，所以 Ctrl-C 不會打斷正在進行的暫存器交易。
   8. 失敗時以 `A2_TRACK: …` 結束，不會進入 V3。
3. `cleanup()` 在確認 native 的 RX 已關、清理完成之後，移除 Serve 之前，呼叫 `track_post()`。
   - 只要曾經寫過暫存器（`set` 已經執行），就讀一次 `read --expect on`，產生 `A2_TRACK_ON_post.json`。V3 是成功、FAULT、Ctrl-C，或在授權階段結束，都一樣會讀。
   - native 沒有驗證通過、10 秒內沒有結束，或 10000–10002 仍被占用時，跳過讀回，標成 `SKIPPED`。
   - 讀回失敗不會改變 V3 的結果。
4. SUMMARY 的 OTA 區塊多一行 `A2 TRACK · 授權 … · pre … · set … · post … · Δ misses、losses、early、late`。
   - 差值是 set 與 post 兩次 `after` 讀回相減，模 2¹⁶，算法同 `a2_session_judge.track_delta`，只報告。
   - 步驟沒有 PASS 時，附上 a2_track 的輸出。
   - `SHA256SUMS.txt` 納入四份 `A2_TRACK_*.json`。
5. `--keep N`（預設 8）與 `--renewals R`（預設 0）：
   - 上限計算：`disk_budget = max(2048, ceil(1.25 ×（總秒數 × 5.0 + min(N, ceil(總秒數 × 0.4)) × 1.8) + 64))` MiB，總秒數 = seconds + R × extend。
   - 只有 keep 或上限不是 8／2048 時，才會傳 `--keep`、`--disk-mib` 給 demo.py，SUMMARY 也才會多一行說明。
   - 啟動前，`results/` 的可用空間要至少是上限加 1024 MiB，否則 `p.error`，不會建立任何目錄。

## 2. 離線驗證（不碰板卡、不發 RF；全部只用 localhost 與 shim）

| 收據 | 情境 | 結果 |
|---|---|---|
| [DRYRUN_A2_NORMAL](DRYRUN_A2_NORMAL.json) | `ota-offline --image P3PDUA_A2 --k1 tests/fixtures/a2_offline_K1.json --keep 1000 --renewals 1`，TRACK 答 yes，手機假相機 6 張，按 dashboard STOP | **PASS**，18 項 |
| [DRYRUN_A2_DECLINE](DRYRUN_A2_DECLINE.json) | TRACK 答 `no` | **PASS**：在換線前結束；沒有 pre、set、post 收據，沒有 SWAP，沒有 V3，Serve 沒有加上 |
| [DRYRUN_A2_UDP_BUSY](DRYRUN_A2_UDP_BUSY.json) | 回答 TRACK 題時，127.0.0.1:10001 已被占用 | **PASS**：AUTH 記錄了 `:10001`；以 `A2 TRACK precheck` 結束，沒有寫暫存器 |
| [DRYRUN_P3PDUA_DEFAULT](DRYRUN_P3PDUA_DEFAULT.json) | `ota-offline` P3PDUA 預設 | FAIL，屬於 **driver 的錯誤**：幾何字串本身含有「A2 TRACK」，檢查條件寫得太寬。收據保留不改 |
| [DRYRUN_P3PDUA_DEFAULT_r2](DRYRUN_P3PDUA_DEFAULT_r2.json) | 同上，把檢查改成 `A2 TRACK · 授權` | **PASS**：沒有 TRACK 題，沒有 A2 檔案；keep 8、上限 2048 MiB，與修改前相同 |
| [REGRESSION_OTA_DEMO_P3PDUA](REGRESSION_OTA_DEMO_P3PDUA.json) | 原有的 `ota_demo_001/scripts/dryrun_demo_day.py`（未修改），注入空 burst 3、4 | **PASS**，16 項全過 |
| `scripts/test-demo-day --case decline`／`udp-busy`／`normal --frames 8` | conducted 的 offline 模式 | 三項都 **PASS**（終端輸出，沒有另存收據） |

A2 正常場的重點：
- 讀回：pre 為 OFF K=2 `DISABLED`；set 寫入值 3，讀回 ON K=2 `SEARCH`；post 為 ON K=2。
- 三份收據的寫入交易都只碰 `TRACK_CFG`。
- 檔案時間順序：AUTH < set < SWAP < V3 `TDM_CONFIG` < post。
- V3 使用 `ota_demo_001/native_a2`，image 為 `P3PDUA_A2`。
- TDM_CONFIG：keep 1000、cap 3925 MiB（預演是 240 秒加續期一次）。
- SHA256SUMS 驗證通過。

**driver**：[scripts/dryrun_a2.py](scripts/dryrun_a2.py)。做法和 `ota_demo_001/scripts/dryrun_demo_day.py` 相同：一個 PTY，Chrome 假相機，`tests/demo_day_browser.js`。
- a2_track 在 `ota-offline` 下連到 `test_a2_track.A2Model` 的迴路模型（127.0.0.1 的臨時埠）。模型的 R0／R1 設成 S4 寫入的 LOW profile 值 10392／30945。
- 這次的預演產生了以下目錄：`demo_day_shim_20261215_P3PDUA_A2_boot1–3`、`demo_day_shim_20261215_P3PDUA_boot1–6`，以及對應的 `tdm3_*_demo_day_shim_20261215_*`。
- 沒有跑 `scripts/test` 全套；`a2_track.py` 沒有修改，所以沒有重跑 `test_a2_track.py`。

## 3. 只有實板才能驗證

1. **S4 結束後的 UDP 10000**：實板上 S4 的 native 結束後，10000 是否已經釋放；以及 `ss`／`ps` 的檢查面對真實 socket 時是否正確。離線時 a2_track 用的是臨時埠。
2. **PL 是否套用 TRACK_CFG**：TRACK_STATE 的 applied 是否等於 3，取決於 S4 寫入的 R0／R1 是否為 LOW profile。離線模型直接假設是。12/14 手動流程在同一個時間點設定 ON，結果是 PASS。
3. **demo-day 的實板 A2 路徑從未跑過**：包括真實 A2 K1（`O_DIRECT`）的 `check_k1`、在 demo-day 中執行 A2 的 `boot_gate.py run`，以及 `demo.py --boot-dir … --ota-demo --image P3PDUA_A2`。
4. **`ota_demo_001/native_a2`（OTA demo 版 A2 native）沒有在實板上跑過。** 12/14 的四場 A2 OTA 用的是 `a2_host_001/ota`，沒有加 `--ota-demo`。12/14 `_r2` 那種「上傳晚於 25 ms」的 DRAIN FAULT，在這個 native 上也可能發生。
5. **計數差值**：shim 的模型不會推進計數器，所以預演的 Δ 都是 0。實板的 misses、losses、early、late 只能在上板時觀察。
6. **磁碟估算**：keep 1000 的實際用量要上板量；上限有 1.25 倍的餘量。

## 4. 結論

- A2 的 TRACK 步驟、授權題、失敗時的結束路徑、V3 後的讀回、SUMMARY、SHA，在離線預演都依設計運作。
- P3PDUA 的 `ota-offline` 與 conducted 的 offline 回歸都沒有變。
- 第 3 節列的項目要在今晚上板時確認。
