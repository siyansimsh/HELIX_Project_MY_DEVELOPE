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

## 9. 更正（2026-12-25，附加；上文原句保留）

第 8 節「感測顯示的限制」把去除背景 RD 的 Doppler +27 格水平線寫成「固定干擾」，並接著寫「干擾來源首要懷疑為鄰近的 Wi-Fi 路由器」。這兩句**對這條線不成立，已被本節取代**：

- **頻率：**64 窗的 Doppler 格寬為 31.024 Hz，+27 格 = 27 × 31.024 ≈ **837.6 Hz**。
- **來源：**這就是 12/10 已記錄的固定單邊 spur，不是 Wi-Fi 干擾。12/10 的紀錄見 [ota_fan_20261210_001/REPORT.md](../ota_fan_20261210_001/REPORT.md)「全 range 頻譜」一段與 docs/EXPERIMENT_INDEX.md 的 spur 列。當時的觀察：
  - 64 窗位於 +837.6 Hz，16 窗位於 +868.7 Hz；
  - 鏡像頻率在底噪；
  - 跨 range 平坦、加性；
  - 風扇開與關的位準相同。
- **本次存檔的核對（唯讀，sensing/<boot>_joint/motion 的 *_static_removed_dB.npy，逐格取各 burst 的中位數）：**

  | 場次 | burst 數 | +27 列 49 個距離格的範圍 | +26 列 | +28 列 | −27 列（鏡像） | 其他列中位數 |
  |---|---|---|---|---|---|---|
  | boot7 | 120 | −63.6～−61.7 dB | −67.8 | −72.0 | −75.2 | −75.1 |
  | boot9 | 139 | −70.9～−68.9 dB | −74.1 | −76.5 | −77.7 | −77.7 |
  | boot10 | 206 | −63.1～−61.5 dB | −68.1 | −72.7 | −76.2 | −76.2 |
  | boot11 | 141 | −63.2～−62.2 dB | −68.1 | −72.2 | −74.9 | −74.9 |

  - 每隔 5 個 burst 取樣、找距離平均最強的列：boot11 29／29、boot10 40／42、boot7 23／24、boot9 22／28 落在 +27。
  - 特徵與 12/10 的描述一致：跨距離平坦（49 格只差 1.0～2.0 dB）、單邊（鏡像在底噪）、比其他列高 7～13 dB。
- **未知的部分：**
  - 837.6 Hz spur 的物理來源仍未查明；12/10 只排除了風扇。
  - 額外雜訊 burst（EXTRA_NOISE 標記）的來源本報告沒有判定，本節也不改變這一點。

## 10. Dashboard 版面調整（2026-12-25，附加；只改前端顯示）

- **改動範圍：**只改 demo_prep_007 的 viewer7.py（頁面版面與 CSS；TDM 的 CRC 顯示計數加入 COMM）與 tuned.js（繪圖）。
  - 沒有改任何計算、CRC、SHA、RF、授權或停場邏輯；demo.py、joint7.py、sensing7.py、native 都沒動。
  - 003–006、native_joint2、demo-day 也沒有改。
- **版面：**
  - 第一屏：一行狀態，下面左邊是接收影像、右邊是原有的 RD（MTI＋amp_mean、±8 格、±300 Hz，ota.js 不變）。
  - 第二排：移動強度（dB）曲線與 Doppler 瀑布圖。第三排：等化星座。
  - 去除背景 RD、q_b 完整定義、joint／tuned 細節、RD 極性與感測策略行，都移到「診斷」，預設收起。
- **狀態行：**
  - joint：影像與 RD panel 實際畫的是同一個 burst 時顯示「影像與 RD 來自同一個 burst（N）」，否則分開顯示兩個 burst 編號；另有 CRC 通過數／總數、重解救回數、連續失敗數／5。
  - TDM：分開顯示影像 burst 與 RD burst，重解欄顯示「TDM 不適用」。
  - RD burst 取自 /api/ota 的 rd.burst，也就是 RD panel 實際畫的那個 burst。不用事件記錄的 rd_source，因為最新 burst 不完整時 panel 會沿用上一個完整的 burst。
    - 例：boot11 tdm 事件 185，rd_source 是 185（INCOMPLETE_APERTURE），panel 畫的是 183。狀態行顯示「RD burst 183（最新 burst 185：INCOMPLETE_APERTURE …）」。
- **兩張新圖：**
  - canvas 像素依顯示尺寸 × devicePixelRatio 設定，座標字 14 px，不再被拉伸。
  - 曲線標題改為「移動強度（dB）」。
- **第一屏量測（1920×1080、縮放 1、不捲動，[scripts/screenshot_layout.py](scripts/screenshot_layout.py)，結果在 [screenshots_layout/LAYOUT.json](screenshots_layout/LAYOUT.json)）：**
  - 重播畫面：影像、RD 與兩者說明行的最低點 1003 px。
  - 顯示授權行、RF 用量行與停止鍵的 live 形態：1014 px。
  - loopback live 的實際頁面（[speed_layout/live/](speed_layout/live/)）同樣是 1014 px。
  - 所有 canvas 的像素尺寸都等於顯示尺寸；診斷預設收起。
  - 截圖：boot11 joint t150、t290，boot11 tdm t150，各附一張「診斷展開」的整頁補充圖。
    - boot11 tdm 的感測產物由 offline_sensing.py 另算到 [sensing_layout/boot11_tdm](sensing_layout/boot11_tdm/SOURCE.json)，原 session 前後逐檔 SHA-256 相同。
    - t290（事件 153）的 RD 幾乎全暗，舊版截圖同一事件也一樣（底噪 −74.1 dBc），屬資料本身，與版面無關。
- **影像間隔（loopback 60 s、producer 0.06 s，每場都開 headless 瀏覽器在 dashboard 上）：**
  - 方法：舊前端（git HEAD 的 viewer7.py／tuned.js，在 scratchpad 執行）與新前端依「舊、新、新、舊」交替，joint 與 tdm 各 4 場；腳本在 [scripts/layout_ab/](scripts/layout_ab/)。

  | 排程 | 前端 | 影像間隔中位數／p95 | 手機到顯示中位數 |
  |---|---|---|---|
  | joint | 舊 | 0.650／0.860 s | 1.891 s |
  | joint | 新 | 0.634／0.872 s | 1.847 s |
  | tdm | 舊 | 0.751／1.071 s | 1.905 s |
  | tdm | 新 | 0.769／1.032 s | 1.908 s |

  - 各場中位數：joint 舊 0.653、0.644，新 0.648、0.619；tdm 舊 0.769、0.736，新 0.772、0.755。
  - 新舊差異落在同版本兩場之間的差距內，看不出變慢。8 場都是 SECONDS_LIMIT 正常結束，CRC 失敗 0。
  - 收據：[speed_layout/SPEED_AB_OLD.json](speed_layout/SPEED_AB_OLD.json)、[SPEED_AB_NEW.json](speed_layout/SPEED_AB_NEW.json)。
- **測試：**test_tuned.py 28／28，含新增的 4 項版面測試。
