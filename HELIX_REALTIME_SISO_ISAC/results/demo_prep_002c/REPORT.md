# V2.2｜Host 交接延遲、基準校準與離線驗收

相同 HTTP 來源、單一 native session、N=16、同盤完整資料包等量寫入下，每場 30/30 張 JPEG、30 張 RD。暖態 V2.1 **3.155／3.496 s**、V2.2 **1.991／2.364 s**（平均／p95）。平均縮短 36.9%，p95 縮短 32.4%。V2.2 平均每秒 0.502 張 JPEG 及相同張數的 RD。28 個暖態間隔有 8 個超過 2 s，最長 3.111 s。實板逐輪低於 2 s 仍待驗證。[機器收據](REVIEW.json) · [版本差異](DIFF.md) · [上板步驟](RUNBOOK.md)

## 為什麼原有基準不能混用

同一計時邊界使用 PUBLICATIONS 的 COMM 第 2 次發布到最後一次發布間的相鄰間隔，包含其間的 encoder、感測與通訊、產品及發布，排除暖機與收尾。下表為線性插值 p95。實機 BOOT02 的 28 筆排序後第 26、27 筆為 3.543441、3.798143 秒。下取整得到 3.543 秒，線性插值得 3.709 秒，平均均為 3.397 秒。[全部原始間隔](TIMING.json)

| 場次 | 暖態區間數 | 平均／p95 s | SENSE raw 同步 ms | COMM 產品 ms | 兩次發布之和 ms |
|---|---:|---:|---:|---:|---:|
| 12/04 V2 shim | 28 | 1.007／1.189 | 50 | 442 | 26 |
| 12/07 早段 V2 shim，限四 CPU、無人工競爭 | 7 | 10.960／12.432 | 1065 | 3493 | 906 |
| 12/07 V2 實板 BOOT01 | 22 | 4.717／5.175 | 541 | 1634 | 287 |
| 早段 V2.1 shim，限四 CPU＋人工負載 | 28 | 7.642／8.099 | 132 | 3035 | 502 |
| 今晚 V2.1 實板 BOOT02 | 28 | 3.397／3.709 | 40 | 1363 | 172 |
| 本次 V2.1 主對照 | 28 | 3.155／3.496 | 24 | 1302 | 163 |
| 本次 V2.2 主驗收 | 28 | 1.991／2.364 | 33 | 474 | 162 |

同版本 V2 的 1.007→10.960 s，收據直接定位到 SENSE raw barrier 50→1,065 ms、COMM 產品 442→3,493 ms，兩次發布合計 27→906 ms。這三欄對應約 4.95 s，另有其餘擷取、編碼、持久化與交接。12/04 沒有同場 CPU 親和性、BLAS、swap 活動或逐次 fsync 記錄。「無負載」是沒有人工競爭者，該場仍限制 CPU 16–19。只能確認變慢的階段，不能用今晚的 swap、別人的程序或當時未量測的磁碟狀態替 12/04 指定唯一原因。

| V2.1／V2.2 的 SYSTEM 暖態 | 全機 load1 | CPU busy／iowait % | NVMe 寫 MB/s／每筆平均等待 ms | Python fsync 聯集 ms／輪 | MATLAB decode ms |
|---|---:|---:|---:|---:|---:|
| v21_loaded | 7.79 | 21.0／5.0 | 1.95／17.1 | 6300 | 195.4 |
| v21_phys | 4.62 | 15.2／3.8 | 3.02／13.1 | 2680 | 136.8 |
| v21_normal | 5.48 | 15.7／3.7 | 3.26／11.8 | 2570 | 136.3 |
| v22_normal | 8.74 | 16.5／3.7 | 3.95／13.0 | 1331 | 137.1 |

受壓 shim 與實板相比，每輪 Python fsync 聯集約多 3.62 s，與總落差 4.25 s 同量級。聯集包含其他執行緒可並行的時間，不能當作可直接扣除的獨占阻塞。同期 worker 只多約 59 ms。控制組取消人工競爭、恢復自然親和性後，MATLAB 接近實板的 137 ms。原壓測另外強制 OMP=1，使用 fixtures 直接入列。今晚採實際 HTTP 與逐張取件。先前的「合併負載」適合壓力測試。

只改一個因素的 V2.1 短場亦使用相同 HTTP、封包寫入、OPENBLAS=1 與 9 張 JPEG，各有 7 個暖態間隔。
- 限 CPU 16–19的平均／p95 是 3.411／3.835 s。
- 相同四 CPU 再加兩個各 70% duty 的競爭者的平均／p95 是 3.180／3.514 s。
- 回到自然親和性的平均／p95 是 3.218／3.542 s。

固定四核再加 CPU 負載，並未重現 7.642 秒。這些是依序短場，保留當時的 load 與磁碟統計。三場的舊 condition.json 有沿用通用 load 字串的標示錯誤，已用每秒記錄的實際 affinity 與壓測腳本的競爭者數，在 REVIEW.conditions 明列更正，原收據保留。即使配置相同，跨時段也有變異。早段人工競爭、有效可用 CPU 及同步等待要分開解讀。NVMe 統計屬整機，包含其他工作。

實板前後快照 swap 使用 2,041.2／2,040.9 MiB，仍有約 37,432／36,486 MiB 可用記憶體。VS Code 的瞬時 CPU 是 113.3%／187.5%，另一常駐服務是 20.0%／18.8%。這些數字按單核計。歷史 SYSTEM 沒留 pswpin/out 或實際程序 affinity／BLAS 環境。V2.1、V2.2 新暖態對照的 pswpin/out 分別為 1/0 與 0/0 頁。swap 佔用很高，這兩個場次均未出現持續換頁。歷史快照無法證明某個 GUI 造成長尾。[實板前](../p3_lab_20261207_P3PDUA_boot2/host_state_before.txt) · [實板後](../p3_lab_20261207_P3PDUA_boot2/host_state_after.txt)

**以後的主基準。** 同 BOOT／輸入 30 個 JPEG、每 TB 兩窗、SENSE N=16、每輪一張 RD，使用本機 HTTP `--wait-taken --interval 0.1`、原儲存卷與完整 pcap。Shim 以對齊首個 raw 的同盤資料包寫入模擬，兩次 30 張均寫 58,881,624 bytes，沒有模擬 kernel capture 或 RF 資料的實際雜訊。兩版使用同一 MATLAB、venv、OPENBLAS=1，自然使用 20 個邏輯 CPU，本次 OMP/MKL 未設定。記錄實際環境與可用記憶體、swap 進出、load、diskstats。各場依序跑並交錯版本或重複控制組。樣本數、p95 算法、負載和來源類型隨表附上。四核心加壓另外列。

## 交接與同步

Encoder 先將來源 TB 和 job 暫檔寫完，fsync 後用 link/unlink 發布，再以暫存 JSON、replace 及父目錄 fsync 公布 ADMIT。MATLAB 檢查 job 與來源 SHA，編碼後用 movefile 發布 DONE。Python 驗證 waveform、DONE、TB 對應，發布 ACK 與 ENCODE_JOB。Decoder 在雙 slot 間輪替，以 CONSUMED、已釘選 inventory 和 slot owner 核對前代後才退休。新 JOB、REQUEST 指向這次的 raw。MATLAB 回 DONE，Python 核對 native 身分、原始 IQ、DMRS、CRC、TB、JPEG，再寫 COMMIT 和 ACK。MATLAB 檢查 ACK／COMMIT 才釋放 slot。[encoder](../../src/helix_isac/communication/encoder_session.py) · [rolling decoder](../../src/helix_isac/communication/rolling_decoder.py) · [CRC 與 ACK](../../src/helix_isac/communication/decoder_session.py) · [payload writer](../../src/helix_isac/durable_payloads.py)

| 暖態階段平均 ms | V2.1 實板 | V2.1 同條件 shim | V2.2 同條件 shim |
|---|---:|---:|---:|
| encoder.slot_prepare_admit | 241.0 | 208.1 | 5.3 |
| encoder.wait_verify_ack | 510.8 | 514.0 | 36.1 |
| decoder.source_verify | 179.0 | 173.6 | 3.0 |
| decoder.slot_prepare_publish | 620.2 | 598.2 | 70.4 |
| decoder.wait_validate_ack | 510.0 | 474.2 | 195.4 |
| decoder.slot_commit | 54.2 | 49.8 | 1.7 |
| SENSE.native_handoff | 461.3 | 379.9 | 871.4 |
| COMM.native_handoff | 429.5 | 364.4 | 371.0 |
| rd.verify_compute_save | 112.6 | 108.6 | 111.2 |

實板依發布邊界每輪約 95.8 次 Python fsync，平均每次 44.6 ms。全體呼叫時間相加為 4271 ms，合併重疊時間為 2680 ms。native 為每輪 26.2 次，合計 939 ms。先前 1,423／312 ms 約為 PERF_BREAKDOWN 的三種 row（cycle/0、SENSE、COMM）平均，不能解讀成單次 fsync，Python、native 或巢狀 spans 也不能直接相加。

| V2.2 等待點 | 28 筆平均 ms | p95 ms |
|---|---:|---:|
| Python 等 encoder DONE | 29.79 | 64.87 |
| Python 等 decoder DONE | 168.95 | 232.65 |
| MATLAB 等新 ADMIT | 1955.62 | 2322.17 |
| MATLAB 等 JOB 可見 | 0.08 | 0.08 |
| MATLAB 等 encoder ACK | 10.37 | 10.96 |
| MATLAB 等當代 REQUEST 並確認 | 1793.74 | 2185.94 |
| MATLAB 等 decoder ACK | 30.26 | 41.24 |
| MATLAB 實際編碼 | 18.73 | 44.84 |

等新 ADMIT／REQUEST 的長時間包含上一輪工作與 RF 排程，是空閒 worker 的等候。輪詢間隔是 MATLAB 10 ms、原 Python 20 ms。新 Python 等檔用 inotify，加 100 ms 存活／停止檢查。已到檔案直接讀。COMMIT、來源複核、CRC 和釋放判定仍經原程式。兩個程序只比較自身時鐘的歷時。V2.1 實板沒有保存每個 MATLAB await 的起訖，表中細分為 V2.2 新量測。V2.2 的 encoder join 平均 0.01 ms。準備與 SENSE 重疊也會增加同時寫盤的機會，已反映在 SENSE 交接時間。

**持久化取捨。** 合併同 inode 的寫回，在 encoder 完成本輪、COMM 指令發布前做 barrier。對將退休的 decoder slot，先將已驗 payload inventory、REQUEST、DONE、COMMIT、ACK 原始 bytes 集中到不可變 ZIP_STORED，再同步、釘選並發布 event。30 個 sealed proof 共 12,877,016 bytes。已提交事件可獨立重查全部當代證據。電源中斷時未發布的 scratch 可能只留部分暫檔。先前只試併行 fsync 與重疊，30 張平均 2.467 s。加入 generation 封存後的試跑為 1.904 s，正式含等待點量測為 1.991 s。[完整性檢查](CHECK.json) · [故障案例](fault_cases/CHECK.json)

## 實機存檔重播

| 來源 | SENSE burst／窗 | RD 陣列逐 byte 相同 | 已解碼 JPEG 逐 byte 相同 |
|---|---:|---:|---:|
| [BOOT02](physical_replay/BOOT02_S4/EQUIVALENCE.json) | 4／64 | 7 | 1 |
| [BOOT03](physical_replay/BOOT03/EQUIVALENCE.json) | 2／80 | 2 | 0 |
| [a](physical_replay/a/EQUIVALENCE.json) | 2／32 | 2 | 2 |
| [b](physical_replay/b/EQUIVALENCE.json) | 30／480 | 30 | 6 |
| [c](physical_replay/c/EQUIVALENCE.json) | 24／384 | 24 | 24 |
| [short](physical_replay/short/EQUIVALENCE.json) | 2／32 | 2 | 2 |
| [long](physical_replay/long/EQUIVALENCE.json) | 30／480 | 30 | 30 |

總計 94 個感測 burst、1,552 個窗。97 個 .npy 比完整檔頭及內容，65 張 JPEG 重新經 MATLAB 解碼並比 TB、CRC 及 JPEG 原始 bytes。所有 RD 科學欄位（含每窗極性、遮罩、峰值、原始及選用的校正版）做一致序列化逐 byte 比對。路徑、計時及新的 proof 身分另存。正式 RD 直接從已驗 packed bytes 解出 int16 四元組。早期 legacy 輸入在新暫存區轉換後走同一路徑。BOOT03 只保存 RD。第一次嘗試把 BOOT02 有限 S4 綁在 TDM 檢驗器被拒絕。已保留失敗結果，改用原 S4 session/grid 身分重跑有限及 rolling 解碼後通過。沒有補造 TDM 入場收據。

另以 check_agc_polarity 重算全部 94 個 burst 的逐窗及逐符號判定。62 個 burst 和既有 V2.1 checker 收據的完整判定 SHA 相同。晚間兩場 32 個 burst 則和 V2.1 reader 從原始存檔重算的完整判定逐 byte 相同。[獨立極性判定](POLARITY_REPLAY.json)

## 交付與實板判準

同一顆 native SHA `550d2de7…`，本次版本差異由 Python controller、worker 計時 overlay 與 RD reader 決定。V2.1 入口仍可執行。下一步為當場重新授權兩張短場，再測 30 張。以實機的 mean、p95、max 及超過 2 s 的輪數判斷。目前 localhost 尚有長尾。[上板步驟](RUNBOOK.md) · [可查驗的版本身分](REVIEW.json)
