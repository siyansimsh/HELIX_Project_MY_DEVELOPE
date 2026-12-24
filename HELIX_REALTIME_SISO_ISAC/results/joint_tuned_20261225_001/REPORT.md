# joint 備案版 --tuned（demo_prep_007）：驗證報告

2026-12-25。全部是離線與 loopback：不發 RF、不碰板卡、不改 PL／BOOT、不用 sudo。**這不是實板結果。**
入口：`scripts/demo-day-joint --tuned`。不加 `--tuned` 時，仍是 12/24 的版本（demo_prep_005，加 `--deferred-sync` 時是 demo_prep_006）。

## 1. 改了什麼

| 項目 | 內容 | commit |
|---|---|---|
| 1 重解 | w1 CRC 失敗時，依 DM-RS SNR 選其他時窗，最多再解 3 次。「只用 w1」與「含重解」分開記錄 | 6fefad9799 |
| 2 感測顯示 | 原 RD 保留；另加去除靜止背景的 RD（固定色階）、q_b 曲線、額外雜訊／不完整標記 | 63e38d6e55 |
| 3 native 延後寫檔 | native_tuned：SENSE／JOINT burst 的 iq.bin、WINDOWS.json、Grid.index.json 不做 fsync，場次結束時由 syncfs 一次寫入 | dd2591c473 |
| 4 處理時間 | OPENBLAS_NUM_THREADS=1；JOINT 的 RD 與感測在 worker 執行緒上計算，同時主執行緒解碼，兩邊都完成後才發布 event | d1ae4e5d19 |

CRC、SHA、RF 上限、授權問題、停場規則都不變。連續失敗停場以重解後的最終結果計算，門檻仍是 5。

## 2. native fsync 保留／延後表

逐一列出 native_joint2 的 fsync，依原始碼位置與 native_sync.tsv（`--wrap=fsync` trace）核對。

| 檔案（原始碼位置） | 用途 | 處理 |
|---|---|---|
| RF_RESERVATIONS.tsv（reservations.hpp write_all） | 每次 TX 前記帳 RF 用量 | **保留** |
| raw/iq.bin＋raw/ 目錄（drain.hpp） | SENSE／JOINT 的 IQ 資料 | **延後** |
| WINDOWS.json＋Burst 目錄（window_census.inc） | SENSE／JOINT 的窗統計 | **延後** |
| WINDOWS.json（TDM 的 COMM burst） | COMM 的窗統計，屬於 COMM 群組流程 | **保留** |
| Grid.index.json＋Burst 目錄（burst.hpp） | SENSE／JOINT 的 IQ 索引 | **延後** |
| BURST.tmp＋目錄＋rename 後目錄（tdm_session.hpp） | 每個 burst 的收據，Python 依它開始處理 | 保留（分不清楚） |
| USAGE.tmp（publish_tdm_usage） | 用量起訖 | 保留 |
| AUTHORIZATION_CLAIM.json、RF_AUTH.json.consumed | 授權消耗 | **保留** |
| authorizations/accepted_N.json（lease.inc） | 續期 | 保留 |
| WINDOW_FAULT.json、Grid_N.json、PREPARE_AND_PRIMING.json | 故障與舊流程 | 保留 |
| 建立目錄（new_directory、prepare_directories） | p3_run、根目錄 | 保留 |
| sync_unpublished_capture | COMM 群組 | 保留 |
| P3_SESSION_RECEIPT.json | native 最終收據 | **保留** |

- **Python 端：**沿用 006 的機制。STOP、END、lease、授權相關檔案都是即時 fsync。
- **Python 的 TDM_RECEIPT.json、JOINT_SUMMARY.json：**
  - 在 run() 結束時寫入，接著由場次結束的 syncfs 寫入磁碟（這次 loopback 的 syncfs 花 0.08–0.15 s）。
  - syncfs 失敗時，TDM_RECEIPT 會以 FAULT 重寫，並使用真正的 fsync。
- **每個 burst 的 fsync 次數（loopback）：**SESSION_END 是即時 4 次、延後 6 次；STRICT 是 10 次，與 native_joint2 相同。
- **12/24 boot11 joint（實板）：**這 6 次 fsync 每個 burst 合計約 0.49 s。實板上實際能省多少，要上板才知道。
- **完整 diff：**[native_tuned.patch](../demo_prep_007/native_tuned/native_tuned.patch)（4 個檔案）。
- **建置：**編譯指令與 native_joint2 相同，只換目錄。編譯 log 只差在行號。重編兩次，binary 都是 c828f69a…。

## 3. 第 4 項：rd 為什麼變慢

- **原因：**
  - demo-day 把環境變數照原樣傳給 V3，沒有設 OPENBLAS_NUM_THREADS，所以 numpy 使用 20 執行緒的 OpenBLAS。
  - 歷來的 loopback 與 benchmark 腳本都有設 OPENBLAS_NUM_THREADS=1，所以從沒在測試中出現。
- **重現**（[rd_slowdown/BLAS_THREADS.json](rd_slowdown/BLAS_THREADS.json)）：
  - 取 12/24 boot9／10／11 joint 共 18 個 burst，同一時段交替量 3 輪。量測時主機 load average 8–10，有其他使用者。
  - compute() 中位數：預設 532 ms（53–1051），單執行緒 56 ms（48–65）。
- **12/24 實板的對照：**
  - 延後寫入的 boot10／11 四場：rd span 中位數 380–505 ms，主機 CPU 忙碌 37–46%。
  - 嚴格寫入的 boot6–9：rd span 105–216 ms，CPU 忙碌 14–15%。
  - 兩組差這麼多的機制**未證實**。今天嚴格寫入的 005 在 loopback 也有 rd 694 ms，所以嚴格寫入一樣會受影響。
- **修正：**007 的 demo.py 在 import numpy 之前設 OPENBLAS_NUM_THREADS=1，只影響 007 這個程序。

## 4. 正確性（[equivalence/EQUIVALENCE.json](equivalence/EQUIVALENCE.json)）

12/24 boot7、9、10、11 的 joint 存檔，共 678 個 JOINT burst（實際 RF，只讀）：

- **RD 陣列：**
  - 12/24 live（005，預設 BLAS）存下的 original_dB.npy，與新路徑（單執行緒 BLAS、worker 執行緒）重算的結果，**678／678 逐位元相同**。
  - 其中 3 個 burst 兩邊都沒有 RD 陣列。
- **RD metadata：**只有 windows[].evm_pct 不同，最大相對差 2.9e-15，來自 BLAS 加總順序；其他欄位全部相同。
- **解碼器輸入：**
  - 每個 decode_inputs 項目都比對了 005 bind_joint 與 007 bind_joint7 交給解碼器的 w1。兩者 **678／678 相同**，也都與 12/24 live 的 decoder/w1_cache 檔案相同。
  - 解碼器本身（rolling MATLAB worker）沒有改動。
- **沒做的部分：**沒有在 MATLAB 上重解存檔 burst，因為解碼器的封存檢查會寫入原 session 的 w1_cache。
- **q_b：**在 OPENBLAS=1 下，與 segment_rd 的 per_burst.tsv 逐位元相同（boot7 110／110、boot9 126／126）。
- **loopback：**每個 CRC 通過的 event，rx_tb_sha 都等於 expected_tb_sha256。這裡的 TB 每場都不同，所以不能拿新舊兩場直接比。

## 5. 故障測試（[faults/FAULTS.json](faults/FAULTS.json)，最終程式，shim）

| 情境 | 結果 |
|---|---|
| w1 損壞（burst 3、4、12）、缺窗、空 burst、缺 w1 | w1 3 次失敗 → 3／3 從第 0 窗救回。缺 w1 走 NO_W1 hold、不重解。空 burst 是 EMPTY。syncfs PASS |
| w1 連續 5 次損壞 | 只用 w1：連續 5 次失敗；含重解：0 次失敗。不停場（SECONDS_LIMIT） |
| 全部時窗損壞（burst 2–6） | 每個 burst 再試 3 窗，全部失敗。最終連續 5 次失敗 → CONSECUTIVE_CRC_FAILURES 停場 |
| STOP（20 s 時 SIGINT） | CTRL_C 停場。STOP_REQUEST、END 都寫入。native 收到 OPERATOR_STOP |
| 續期 yes → no → STOP | renew_1、accepted_1、declined_2 都在。native 的 accepted_1 是即時 fsync |
| syncfs 失敗（EIO） | FAULT SESSION_END_SYNC_FAILED，exit 1。DURABILITY.json 記錄 errno 5 與 native 的延後次數 |
| demo-day-joint --tuned --mode ota-offline --sequence joint,tdm | 兩場都完成，用的是 native_tuned、OPENBLAS=1、PARALLEL、SESSION_END。joint CRC 33／33。手機配對正常，舊 token 被拒（401） |

另外：單元測試 test_tuned 24／24、006 18／18、004 24／24、serve_scope 16／16。

## 6. 速度（[speed/SPEED.json](speed/SPEED.json)）

- **設定：**loopback shim，每場 180 s。producer 在主機取走上一張 JPEG 1.0 s 後才送下一張，所以影像間隔約 1.0 s 是上限。
- **順序：**2026-12-25 03:51–04:27 交替執行：005 J、007 J、006 J、005 T、007 T、006 T、007 J、005 J、007 T、005 T。
- **主機狀況：**load average 約 4–10，有其他使用者。今天這顆硬碟的 fsync 也慢，RF_RESERVATIONS 每次約 100 ms。
- **定義：**
  - 手機到顯示 ＝ 該張影像的 event 發布時間 − 主機收到這張 JPEG 的時間（FRAME.json 的 host_received_monotonic_ns，同一個時鐘）。
  - 各數值都是「中位數／p95」。

| | 005 joint（2 場） | **007 joint（2 場）** | 005 tdm（2 場） | **007 tdm（2 場）** | 006 joint（1 場，參考） | 006 tdm（1 場，參考） |
|---|---|---|---|---|---|---|
| 影像張數 | 85、87 | 90、92 | 78、79 | 157、159 | 134 | 134 |
| 影像間隔 s | 2.011／2.481 | **1.114／1.449** | 2.157／2.773 | **1.092／1.558** | 1.241／1.916 | 1.227／1.762 |
| 手機到顯示 s | 4.468／5.565 | **0.870／1.454** | 3.874／5.146 | **0.662／2.101** | 1.993／3.471 | 1.813／2.874 |
| RD 間隔 s | 2.011／2.481 | **0.517／0.883** | 2.161／2.771 | **0.676／1.361** | 1.236／1.822 | 1.211／1.747 |
| 主機 CPU 忙碌 | 39%、36% | 20%、18% | 36%、34% | 18%、17% | 50% | 49% |

各步驟（ms，中位數／p95）：

| 步驟 | 005 joint | **007 joint** | 006 joint | 005 tdm | **007 tdm** | 006 tdm |
|---|---|---|---|---|---|---|
| encode | 725／1041 | 227／370 | 218／252 | COMM 738／923 | COMM 242／534 | COMM 226／314 |
| capture | 473／727 | 116／131 | 183／344 | SENSE 184／312 | SENSE 119／138 | SENSE 177／365 |
| rd | 694／1045 | 92／115 | 490／937 | SENSE 502／907 | SENSE 156／274 | SENSE 494／918 |
| decode | 424／556 | 276／342 | 245／296 | COMM 397／623 | COMM 203／228 | COMM 206／237 |
| motion（只有 007） | — | 74／243 | — | — | SENSE 61／169 | — |
| rd＋decode 牆鐘（並行） | — | 286／364 | — | — | — | — |
| publish | 70／160 | 1／1 | 1／1 | SENSE 189／626 | SENSE 2／4 | SENSE 5／9 |
| capture 結束→發布 | 1344／1702 | 359／484 | 827／1389 | SENSE 723／1275 | SENSE 193／402 | SENSE 540／954 |

- **007 碰到上限，005 沒有。**
  - 007 的影像間隔在 joint 與 tdm 都約 1.1 s，已經碰到 producer 的 1.0 s 上限。
  - 005 是 2.0–2.2 s，沒碰到上限。
- **007 joint 多出的 RD：**每 180 s 約 90 張影像，但有約 180 張 RD 圖。新照片還沒到時，空檔會跑 fallback SENSE。
- **並行後的時間：**JOINT 的 RD 與感測都在解碼期間完成。rd＋decode 的牆鐘時間（286 ms）約等於 decode 本身（276 ms）。
- **影像編碼是否被拖慢：**
  - 007 的 encode 中位數比 006 多 9–16 ms。
  - p95 較高：joint 370 對 252、tdm 534 對 314。
  - 006 只跑 1 場，原因未查證。007 的處理量也比較大（RD 圖多約一倍）。
  - 影像間隔仍在上限附近，沒有看到因此變慢。
- 這些是 loopback 數字；實板的 capture 還包含 RF 與實際 fsync。不比較 joint 與 tdm 誰比較好。

## 7. 感測顯示（第 2 項，摘要；詳見 sensing_eval/EVAL.json）

- **走動減靜止（乾淨 burst 的中位數）：**boot7 +4.1 dB、boot9 +2.0 dB、boot11 +3.7 dB。boot10 −0.5 dB，看不出差別。
- **額外雜訊會讓曲線誤升：**boot10、boot11 靜止段中被標記的 burst，比乾淨的高 +5.2／+3.4 dB。所以被標記的點畫成空心、不連線。
- **截圖：**放在 [screenshots/](screenshots/)，共 9 張：
  - boot11_joint_t060_event0029、t150_event0078、t290_event0153
  - boot7_joint_t150_event0087、t290_event0175
  - boot9_joint_t150_event0090、t290_event0169
  - boot10_joint_t150_event0098、t290_event0208

## 8. 未解決

- **全部只在 loopback 驗證。**實板上 native 延後寫檔能省多少、重解的額外延遲、感測曲線在現場是否看得出差別，都要上板才知道。
- **延後寫入的代價：**場次中途若斷電或當機，BURST.json 已寫入磁碟，但它指向的 iq.bin／WINDOWS.json／Grid.index.json 可能還沒寫入。正常結束時由 syncfs 補上，syncfs 失敗則判為 FAULT。
- **解碼結果：**只驗證到解碼器輸入相同；沒有在 MATLAB 上重解存檔 burst。
- **RD metadata：**evm_pct 有 ≤3e-15 的相對差異。
- **rd 變慢的機制：**12/24 嚴格寫入與延後寫入兩組 rd 差異的機制未證實（20 執行緒 BLAS 是已證實的原因，修正後與負載無關）。
- **影像編碼的 p95：**007 比 006 高，原因未查。
- **感測顯示的限制：**
  - boot10 看不出走動與靜止的差別。
  - 每場去除背景後的 RD 都有一條 Doppler +27 格的固定水平線（固定干擾）。
  - 干擾來源首要懷疑為鄰近的 Wi-Fi 路由器，未做關閉對照，因此未證實。
