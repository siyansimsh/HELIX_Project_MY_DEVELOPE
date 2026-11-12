# 有限 Host 管線效能

本文件只處理 Host／synthetic UDP 的控制器與 MATLAB 成本。它不提供 RF airtime、實體鏡頭 fps、相干 slow-time 或 OTA latency。

## 可重現的保存資料分析

```bash
HELIX_REALTIME_SISO_ISAC/scripts/runtime-stage-profile \
  --runtime HELIX_REALTIME_SISO_ISAC/results/coordinator_drain_https_001/RUNTIME_RECEIPT.json \
  --output HELIX_REALTIME_SISO_ISAC/results/MY_STAGE_PROFILE_001.json
```

output 必須不存在。分析器先核對同批次 Camera／encoder／native／decoder／browser 證據，再按 ordinal 配對 Python controller events，讀取每個 DONE 指向的 MATLAB events。另以已保存末筆 grid 做五次完整來源核對與一次 cProfile，明示為**新的 warm-cache 離線量測**；不能追溯當成原 run 的 production timing。

Python Host monotonic、MATLAB Java nanoTime、native steady_clock、camera 與 browser clocks 不跨域相減。MATLAB 只在同一 job 內配對 begin/end。舊 worker 的 `job.begin` 位於 DMRS 匯出之後，因此舊收據的 DMRS duration 是 METHOD_NOT_COVERED，而非零毫秒。

## 計時覆蓋範圍

`HOST_STAGE_TIMING.json` 保存同一 coordinator thread 的 stage wall time／thread CPU、總呼叫數及最多512筆 spans。無結果且小於1ms的快速 collect polls不佔span容量，仍計入總數／總時間；超出容量會明列evicted，不能假設所有span仍在。例外保留原物件，timing另記失敗類型。

stage totals 是 inclusive duration，checkpoint 可位於 persist 之內，不能直接相加成端到端延遲。`atomic_write_totals` 由 context-local observer 分別量測 file fsync、rename、directory fsync，巢狀呼叫只歸入最內層stage。它不覆蓋 MATLAB、native 或 HTTP Camera thread 的寫檔；沒有observer時仍執行相同的durable writes。

所有 Camera inputs、admissions、transactions、DONE／ACK、credits、final receipts、checkpoint仍保留原子保存與檔案／目錄fsync。沒有以mtime或cache取代來源SHA核對。

## 封存與退出

encoder `seal()` 發佈END_INPUT後立即返回，停止接受新Camera；coordinator同時封存native TX ledger，持續提交、驗證decoder jobs及發credits。`collect_finish()`只poll worker receipt與OS process，不呼叫blocking wait；worker receipt已存在而OS尚未退出時仍不得完成。

`finish()`保留給serial callers的blocking介面。drain維持30秒deadline及合作式stop，錯誤／accepted_count不符仍失敗；正常MONITORING必須等encoder實際退出、native final reconciliation與decoder退出全部成立。

## 狀態保存節奏

來源／交易證據仍逐筆durable。運作中的SESSION、Dashboard RECEIPT與timing snapshot改為每5秒保存；phase transitions與停止仍立即保存。HTTP `/api/status`讀取記憶體中的當前狀態，CLI讀取的磁碟snapshot可能落後一個保存週期及該次I/O時間。stop watcher仍每50ms檢查請求，不等待5秒節奏。

比較不同run時須保留JPEG bytes、frame／grid／onload分母、暖機與window。單次有限Host run的變快不能升級為穩態效能保證，或證明歷史延遲的唯一根因。實際收據與數字見本文件後續結果及EXPERIMENT_INDEX。

## 2026-11-13 保存結果

| run | JPEG bytes | CRC／frames／onloads | first admitted Host ingress 到 last validated grid |
|---|---:|---|---:|
| coordinator_https_001，既有基線 | 7,251 | 6／6／6 | 35.729517353 s |
| coordinator_profile_https_001，加入stage及DMRS計時／非阻塞drain | 7,633 | 6／6／6 | 38.256240176 s |
| coordinator_drain_https_001，另加入fsync計時／五秒snapshot | 7,461 | 6／6／6 | 34.775026512 s |

三次都是動態Chrome假攝影機的不同資料，只各一次，含首張canonical編碼暖機、不含process startup；不得把表中差值當成可保證的改善幅度。新增計時也有保存成本，保留中間run，不只挑較快數字。

末次6個grid的MATLAB decode job合計1,492.631ms、DMRS匯出157.895ms；兩者在各job的同一MATLAB clock內量測後才相加。舊基線的DMRS段缺測。末筆grid完整來源核對的五次warm-cache離線profile另存；沒有移除完整核對或加入metadata cache。

末次controller各stage內共觀測203次atomic writes，合計28.547818660s，其中file fsync19.095872665s、directory fsync9.327651194s，占這批atomic wall time約99.56%。巢狀寫入只歸入一個stage；此分母涵蓋被observer覆蓋的startup／處理／收尾寫入，**不是**上表34.775秒window，也不含其他thread或MATLAB／native寫入。這直接量到fsync syscall等待，沒有隔離磁碟硬體、排程器或其他I/O的原因。

`coordinator_drain_https_001`的decoder ordinal5在encoder END_INPUT之後提交、驗證，且都早於encoder WORKER_COMPLETE observation；encoder仍由matching OS terminal確認正常退出。證據為同一Python Host monotonic clock的事件，沒有跨clock相減。結果見 `COORDINATOR_DRAIN_ANALYSIS_001.json`；下一個效能工作是設計可復原的durable IPC批次提交，先保持crash／stop／來源身份契約再量測，不能直接取消fsync。

後續已新增有界payload barrier，並補上Host在MATLAB產品ACK之前的明確fsync，詳見 [DURABLE_IPC.md](DURABLE_IPC.md)。舊版上文的durable描述適用Python atomic writes；canonical MATLAB原本的fclose／movefile本身不是fsync證明，不能追溯升級舊產品的power-loss資格。

`durable_https_001`的新正式HTTPS假鏡頭run為7,725 JPEG bytes／6 CRC／6 frame／6onload，first admitted Host ingress到last validated grid為27.158116245s、到last onload為27.717913525s，含首張暖機而不含process startup。資料不同，仍各只有一次，不宣稱穩態速度改善。stage中170筆serial atomic writes與26批payload operations分開保存；後者包含62個先前未明確fsync的MATLAB products／WORKER_EXIT，不能只報serial次數下降。

六次encoder admission共12個新檔案；六次decoder admission共18個新檔案；encoder產品barrier18個檔案、decoder產品barrier42個檔案，另有兩筆WORKER_EXIT。file fsync併行總時間可能超過批次wall time，需讀`payload_batch_totals`而非沿用203筆serial writes的占比。Camera HTTP thread的批次仍不在coordinator stage observer內。原來源SHA、完整CRC／CFR／TB／JPEG核對與final reconciliation保留。
