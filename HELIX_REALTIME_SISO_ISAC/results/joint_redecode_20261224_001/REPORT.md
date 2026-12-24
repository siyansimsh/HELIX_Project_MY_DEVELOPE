# joint 換時窗重解：12/24 OTA joint 41 次 CRC 失敗的離線驗證

2026-12-24 深夜，離線。只讀 session 收據與 raw IQ，沒有 RF、沒有上板。**沒有接進 demo**：demo_prep_005、006 與 demo-day-joint 都沒有改。

## 1. 規則（解碼前固定）

- **對象：**12/24 全部 OTA joint 場次中，即時解碼 w1（receive ordinal 1，即 raw/iq.bin 的檔案位置 1）CRC 失敗的 JOINT burst。
  - 場次：BOOT06 第 1、3 場，BOOT07 第 1 場，BOOT09 第 2 場，BOOT10 第 1 場，BOOT11 第 2 場。
  - 共 41 次失敗。BOOT08 第 2 場在 RF 前失敗，沒有資料。
  - 已用 decode proof 的 raw SHA 核對：BOOT09 joint 的 171 次即時解碼都是檔案位置 1。
- **候選：**同一個 burst 已收到的其他窗。
- **選窗：**[scripts/select_windows.py](scripts/select_windows.py)，只用收到的 grid 在 580 個 DM-RS RE 的值，以及公開的 DM-RS 參考符號。
  - DM-RS 參考符號由 [scripts/export_dmrs.m](scripts/export_dmrs.m) 以 nrPDSCHDMRS 匯出，見 DMRS_PUBLIC.json；DM-RS 只在 symbol 2，成對相鄰。
  - SNR 估計 = 平均 |h|² 對成對差的一半；依 SNR 由高到低最多取 3 窗。
  - 不讀資料 RE、不讀 TX 資料 grid、不讀預期 TB 或 JPEG。
- **解碼：**[scripts/redecode_batch.m](scripts/redecode_batch.m) 在同一個 MATLAB 行程裡，對每一窗呼叫一次未修改的 `matlab/helix_host_backend.m`（decode）。
  - phy 與 public_dir 取自該 session 自己的 decode proof JOB.json。
  - 這個 decode 和即時 rolling worker 的解碼函式除了計時探針外逐行相同。
- **判定：**[scripts/evaluate.py](scripts/evaluate.py)，依 r1→r2→r3 的順序，第一個 CRC 通過就停。
  - 通過後才讀 event 的 `expected_tb_sha256` 比對 TB SHA。
  - CRC 通過但 TB 不同的情形另計為 false pass。
- **對照：**每次失敗的 w1 也離線重解一次，必須再次失敗。

## 2. 結果（「只用 w1」與「含重解」分開）

| 場次 | CRC 判定數 | 只用 w1：失敗（連續最大） | 含重解：失敗（連續最大） |
|---|---|---|---|
| BOOT06 第 1 場 | 350 | 6（1） | 0（0） |
| BOOT06 第 3 場 | 174 | 3（1） | 0（0） |
| BOOT07 第 1 場 | 181 | 5（1） | 0（0） |
| BOOT09 第 2 場 | 171 | **17（5）→ 停場** | **0（0）** |
| BOOT10 第 1 場 | 168 | 6（1） | 0（0） |
| BOOT11 第 2 場 | 158 | 4（1） | 0（0） |
| 合計 | 1,202 | 41 | 0 |

- **w1 對照：**41／41 離線再次失敗，與即時結果一致。
- **救回：**41／41。37 次由 r1 救回，4 次由 r2 救回，沒有用到 r3。
- **TB SHA：**41 次救回全部等於預期 TB，false pass 0。
  - 123 個候選窗中，115 個通過 CRC，115 個 TB 都正確。
  - 沒通過的 8 個中，7 個的 DM-RS SNR 正常（13.4–16.7 dB），表示被 symbol 2 以外的雜訊打到；另 1 個是 8.4 dB（BOOT09 #172 的 r3，該 burst 只收到 7 窗）。
- **BOOT09 最後一分鐘**（233.96 s 起，37 個 JOINT）：
  - 只用 w1 時失敗 13 次；含重解後是 0 次。
  - 13 次中 11 次由 r1 救回，2 次由 r2 救回（#155、#169）。
- **連續 5 次停場規則**（沒有改）：加入重解後 BOOT09 joint 的連續失敗最大是 0，**不會觸發**。
  - 但即時 session 在 #173 已停場，之後若繼續會發生什麼不知道。這裡只計實際送出的 burst。

## 3. 每次多花的時間

| 項目 | 中位數 | 最大 |
|---|---|---|
| 選窗（Python，該 burst 全部窗的 DM-RS SNR） | 64 ms | 173 ms |
| 離線每次解碼呼叫（MATLAB wall time，含每次載入 public_phy 與 build_decoder） | 0.141 s | 2.0 s（第一次呼叫） |
| 即時 worker 解碼一窗（該 burst w1 的 live job.begin→job.end） | 186 ms | 209 ms |
| 估計即時多花＝選窗＋實際嘗試次數 × 即時一窗 | 252 ms | 437 ms |

- 估計值只用在失敗的 burst（12/24 joint 是 41／1,202）。
- 估計沒有算進排隊：重解若和下一個 burst 的解碼搶同一個 worker，實際延遲可能更長。
- 選窗的 Python 是把整個 burst 都轉成 float64 再算，還沒有最佳化。

## 4. 限制

- 41 次中有 14 次，w1 本身的 DM-RS SNR 在該 burst 中位數的 3 dB 以內：雜訊沒有打到 symbol 2。
  - 所以 DM-RS 估計不能用來預先判斷 w1 會不會失敗，重解仍要由 CRC 失敗觸發。
- 只有一天、一個環境（Wi-Fi 路由器一直開著）的資料。
- 沒有測試即時系統下的排程與資源競爭。
- 「含重解」的 CRC 是離線結果，不能併入即時 CRC 統計。

## 5. 檔案

- DMRS_PUBLIC.json；SELECTION.json（選窗與每窗 DM-RS SNR；grid 檔放在 scratchpad，SHA 有記錄）。
- MATLAB_TIMES.json（每次呼叫的秒數）、REDECODE.json（每次失敗與每場的統計）、attempts.tsv（164 次解碼，每次一列）。
- scripts/：export_dmrs.m、select_windows.py、prepare_jobs.py、redecode_batch.m、evaluate.py。
- SHA256SUMS.txt。
- **重跑方式：**
  - 先用 select_windows.py 選窗，再用 prepare_jobs.py 產生工作檔，然後以 `matlab -batch` 執行 redecode_batch.m，最後用 evaluate.py 統計。
  - 要先設 `MATLAB_PREFDIR` 為新的空目錄。第一次以預設偏好目錄執行 MATLAB 時，曾發生一次 malloc 崩潰（非 license 錯誤）。
