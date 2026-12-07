# V2.3 Host 效能與完整性驗收

以 localhost 的 9 場、每場 30 張 JPEG 比較。選用 **encoder 與 SENSE 同時開始**。其暖態 84 輪合併平均 **1.718 s**、線性 p95 **1.914 s**、最大 **2.261 s**、逾 2 s **1 輪**。相同條件的 V2.2 平均 2.035 s，改善 15.6%。12/07 的 V2.2 實板值是 2.085／2.301 s；V2.3 的實板分布待當次授權驗證。[逐輪資料](PERFORMANCE.json) · [實板對照](../demo_onboard_20261207_v22/REPORT.md)

## 改動與發布邊界

兩次在不同目錄編譯，native 執行檔逐 byte 相同，SHA-256 為 `93ebb083499fb390638bf956c1db9dfb485cc5470a2a0eb5dab0a008315329f6`。[建置收據](native/BUILD_RECEIPT.json) · [獨立目錄再建置](BUILD_REPRO.json)

1. 每批最多預建 32 個獨占 Burst/raw/transport 目錄，共用一次 p3_run 目錄同步。空目錄代表容量；只有已同步的預留才可觸發。RF_RESERVATIONS.tsv 在新場用 O_EXCL 建立並同步父目錄；之後每筆追加同一 fd，寫完整行並 fsync。記錄 job 與 waveform SHA、run/config、序號、角色、份數、累積各項用量及原 deadline。單次消費沒有退款或續跑；USAGE.json 保留原子替換的儀表板讀值，終態再次持久化。原本的 mode、K1、問卷、單一授權、STOP、deadline、DONE32、時戳、有限 replay 和清理仍走原入口。[native 差異](native.patch) · [預留實作](reservations.hpp)

2. COMM 收齊的每份 raw 立即寫入 iq.bin，通過 drain、stamp、DONE32 與 SHA 才產生私有 CAPTURE.ready.json 交給 decoder。消費者沿用兩次來源驗證、MATLAB CRC/TB/JPEG SHA、COMMIT/ACK 和 proof 封存。raw、index、capture、proof、對應目錄與持久的 decoder 輸出共用一次 batch barrier，按 inode 去重並等待全部 fsync 完成；作業系統仍須分別同步各檔與目錄。成功後用硬連結原子建立 BURST.json、同步 burst 目錄，然後發布 event/LATEST。已命名的 ready 或 zip 在 event 出現前只供工作流程使用。成對 PARTIAL 缺 decoder proof，仍先持久化完整可用 IQ，再發布 HOLD。錯誤／結束時 native 保存未發布 COMM 的 raw 和可用索引，最後一個 burst 若 native 先退出，可能有一次額外同步。主機突然掉電時尚未發布的當代 evidence 可能不全，持久化的授權預留仍已消費。兩個 receipt 名稱共享 inode，應唯讀留存。[COMM 提交](comm_group.py) · [相容 reader](../../src/helix_isac/capture/p3/packed_grid.py)

3. 原 V2.2 控制器、binary 和儀表板入口可繼續使用。V2.3 在新入口保留 V2.2 的單場流程與組件，以三種 encoder 排程做比較。已顯示的事件與下一個工作仍經同一順序；任一模式都會等 encoder 釋放後才送 COMM。[控制器](demo.py) · [建置與來源](native/BUILD_RECEIPT.json) · [回退與實驗流程](RUNBOOK.md)

## 同條件 30 張場

固定同組 30 張、HTTP preview→單場授權後 ready→wait-taken、1×16 SENSE＋1×2 COMM、使用真實 MATLAB workers，OPENBLAS=1、OMP/MKL 未額外設定、自然 affinity 0–19、同一檔案系統。每場以相同封包模板對齊各 burst 第一個 raw，寫 58,881,624 B，作為完整 pcap 的寫入負載。shim 只用 loopback。每場 JPEG 30/30 CRC、30 RD、DONE32=540、零 drop、GRID_LIMIT。暖態從已發布第 2 張起，到第 30 張，取 28 個相鄰間隔；p95 採線性插值。[比較入口](compare_host.py) · [計算與身分查核](analyze.py)

| 場次（執行順序） | 排程 | 平均 s | p95 s | 最大 s | >2 s / 28 |
|---|---|---:|---:|---:|---:|
| [baseline22](baseline22/session/TDM_RECEIPT.json) | V2.2 對照 | 2.001 | 2.362 | 2.428 | 12 |
| [overlap1](overlap1/session/TDM_RECEIPT.json) | encoder 與 SENSE 同時開始 | 1.734 | 1.896 | 2.261 | 1 |
| [stagger1](stagger1/session/TDM_RECEIPT.json) | 完成 SENSE native 後才啟動 encoder | 1.837 | 2.075 | 2.429 | 4 |
| [stagger2](stagger2/session/TDM_RECEIPT.json) | 完成 SENSE native 後才啟動 encoder | 1.749 | 2.076 | 2.122 | 4 |
| [overlap2](overlap2/session/TDM_RECEIPT.json) | encoder 與 SENSE 同時開始 | 1.723 | 1.939 | 1.994 | 0 |
| [baseline22_end](baseline22_end/session/TDM_RECEIPT.json) | V2.2 對照 | 2.069 | 2.521 | 2.732 | 19 |
| [sync1](sync1/session/TDM_RECEIPT.json) | encoder 先算，批次 fsync 等 SENSE native 結束 | 1.896 | 2.159 | 2.456 | 5 |
| [overlap3](overlap3/session/TDM_RECEIPT.json) | encoder 與 SENSE 同時開始 | 1.696 | 1.900 | 1.930 | 0 |
| [sync2](sync2/session/TDM_RECEIPT.json) | encoder 先算，批次 fsync 等 SENSE native 結束 | 1.932 | 2.101 | 2.145 | 10 |

![暖態各次發布間隔。水平短線是該場均值。](warm_cycles.png)

| 排程（合併各場） | SENSE 交接 ms | COMM 交接 ms | encoder.join ms | encoder fsync 與 SENSE 交接重疊 ms | native 預留／layout ms¹ | native fsync 次／輪 | native fsync 時間聯集 ms／輪 | COMM 群組 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| encoder 與 SENSE 同時開始 | 774.7 | 178.7 | 0.0 | 507.7 | 345.8 | 9.4 | 709.2 | 246.3 |
| 完成 SENSE native 後才啟動 encoder | 262.1 | 210.2 | 2.4 | 0.0 | 262.8 | 9.4 | 387.2 | 273.3 |
| encoder 先算，批次 fsync 等 SENSE native 結束 | 663.3 | 178.3 | 0.0 | 0.0 | 256.6 | 9.4 | 615.8 | 242.6 |
| V2.2 對照 | 888.3 | 411.5 | 0.0 | 507.7 | 480.0 | 26.2 | 1088.2 | 0.0 |

¹ 取兩角色的 native job_verify_end 到 start；V2.2 在 start 之後才建目錄，因此另在逐輪資料列 after_reserve_to_wave_check_ms。COMM 群組與其他 spans 有巢狀／跨執行緒重疊，各欄不可相加。V2.2 此群組欄的 0 代表該版無此事件。完整延後組與重疊組先做 A/B/B/A，再跑只延後同步／重疊／只延後同步；共享主機自然負載仍會變動。第一場 conditions 的舊 harness 選擇值填 21，該場實際 TDM_RECEIPT 與控制器是 V2.2，場末另以新版 harness 重測 V2.2。

| 合併暖態樣本 | n | 平均 s | p95 s | 最大 s | >2 s |
|---|---:|---:|---:|---:|---:|
| encoder 與 SENSE 同時開始 | 84 | 1.718 | 1.914 | 2.261 | 1 |
| 完成 SENSE native 後才啟動 encoder | 56 | 1.793 | 2.092 | 2.429 | 8 |
| encoder 先算，批次 fsync 等 SENSE native 結束 | 56 | 1.914 | 2.130 | 2.456 | 15 |
| V2.2 對照 | 56 | 2.035 | 2.441 | 2.732 | 31 |

採用的重疊排程每輪 native fsync 從 26.2 減至 9.4 次；COMM.native_handoff 從 411.5 降至 178.7 ms。COMM 與 proof 的群組提交平均 246.3 ms，已計入整輪發布間隔。

只延後同步，encoder fsync 與 SENSE.native_handoff 的平均交集從 507.7 降到 0.0 ms；SENSE 交接縮短 111 ms，整輪平均卻從 1.718 增至 1.914 s。兩組 encoder.join 的平均都低於 0.1 ms。把同步移出感測交接只改善局部時間，所以下一場預設採用「encoder 與 SENSE 同時開始」。A/B 在同一部共用主機做交錯重複量測，每場有自己的負載、swap、檔案系統快取及寫回時機；所列差值限於這次工作負載。

## 實機存檔的逐 byte 重播

| 場次 | 感測 burst／窗 | RD 完整 .npy | JPEG |
|---|---:|---:|---:|
| [BOOT02](physical_replay_verified/BOOT02/EQUIVALENCE.json) | 4／64 | 7 | 1 |
| [BOOT03](physical_replay_verified/BOOT03/EQUIVALENCE.json) | 2／80 | 2 | 0 |
| [a](physical_replay_verified/a/EQUIVALENCE.json) | 2／32 | 2 | 2 |
| [b](physical_replay_verified/b/EQUIVALENCE.json) | 30／480 | 30 | 6 |
| [c](physical_replay_verified/c/EQUIVALENCE.json) | 24／384 | 24 | 24 |
| [short](physical_replay_verified/short/EQUIVALENCE.json) | 2／32 | 2 | 2 |
| [long](physical_replay_verified/long/EQUIVALENCE.json) | 30／480 | 30 | 30 |

七組共 94 個感測 burst、1,552 窗、97 份原始及選用的校正 RD 陣列、65 張實際接收 JPEG。比對 .npy 檔頭及內容、整張 JPEG bytes、CRC/TB SHA、RD 數值和每窗／每符號極性。舊有限 S4 使用自己的來源身分，其餘 COMM 使用封存的實板 raw 重新解碼，並經 V2.3 聯合發布。路徑、時鐘及新一代 proof 有各自的身分。第一次整合遇到舊版摘要只含 path/SHA、沒有 size 的格式；保留該次重播，正式收據核對原始 SHA 並在新目錄完成。[總核對](ARCHIVE.json) · [獨立極性檢查](POLARITY_REPLAY.json) · [重播來源程式](replay_saved.py)

## 負例與下次上板

逐筆將預留 fsync 返回時間與 shim DRAIN_READY 的單調時鐘相比，核對 60 筆 job／份數／上傳 SHA、每場 30 個 decoder proof。單獨注入預留檔 fsync EIO，保守記帳 16、drain=0、上傳=0。SENSE 及 COMM 各注入開窗多於 IQ，均在原 burst 以 BURST_EXTRA_WINDOW_OR_LOSS 停止；成對 PARTIAL 依原規則持續。COMM 群組寫回失敗時不發布該 COMM，後續上傳為零。原七項授權逐項拒絕、角色／grid／秒數上限、STOP_REQUEST、native SIGINT、錯誤 TX SHA、proof 篡改均分別核對。此處為 shim 與檔案系統故障注入，未做實體斷電測試。[故障驗證](FAULTS.json) · [預留失敗](CHARGE_FAILURE.json) · [原授權與上限測試](fault_cases/limits/VERIFIED.json)

下次沿用同一開機的 K1、boot_gate PASS 與完整 pcap。先另授權 2 張，再另授權 30 張；逐筆查用量、raw/index/proof、發布週期及長尾。實測 0 輪逾 2 s 才構成該場的逐輪達標。原 V2.2 使用獨立目錄、入口與授權。[上板步驟](RUNBOOK.md) · [版本與 SHA](REVIEW.json)
