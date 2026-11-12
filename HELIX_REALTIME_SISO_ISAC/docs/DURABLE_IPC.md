# 有界 payload 保存與 IPC 放行

本候選只接 Host／synthetic loopback。它保留各個 canonical TB、JPEG、waveform、raw、MATLAB products 與原有 FRAME／ADMIT／JOB／ACK／CREDIT 格式。沒有替換 DSP、RF 入口或已保存的歷史成果。

## 保存順序

| producer／consumer | 資料 barrier | 後續放行標記 |
|---|---|---|
| Camera → encoder | JPEG與所有P0 TB各自fsync；發布不可覆寫的檔名；共同目錄及新建目錄的parent entries同步 | FRAME.json保存完成後才加入pending |
| Python → MATLAB encoder | staged TB與JOB共同保存；所有檔案、目錄barrier完成，再檢查stop | ADMIT；worker先等待ADMIT才讀JOB |
| MATLAB encoder → Python／native ledger | DONE／waveforms.json／每個waveform核對SHA，再同步產品與目錄 | Python ACK，之後ENCODE_JOB與原TX transaction chain |
| Python → MATLAB decoder | receiver raw、archive raw、archive manifest共同保存並核對raw SHA | 原JOB，worker才開始解碼 |
| MATLAB decoder → Python／native credits | 實際CRC／CFR／TB／JPEG核對；backend summary、events、DMRS summary／MAT、channel MAT、decoded TB（存在時）與DONE同步 | Python ACK；coordinator之後才發CREDIT |
| MATLAB normal exit → final receipt | 核對accepted_count與實際OS退出，再同步WORKER_EXIT | 原ENCODE_RECEIPT／DECODE_RECEIPT |

Checkpoint、正常／停止收據與各放行標記仍使用原`atomic_json`，沒有放到背景queue或省略file／directory fsync。所有內容來源仍核對SHA，沒有以mtime或快取取代檔案身份。

## PayloadWriter

`durable_payloads.py::PayloadWriter`同步處理一批有限檔案：最多256個、8MiB、4個file workers；同一writer只允許一批in flight。每批使用的ThreadPoolExecutor在返回／拋錯前等待workers退出，沒有跨批次背景writer或無界工作queue。

建立新檔時，workers先在目的目錄寫private temporary files並各自fsync；所有worker成功後才逐檔link到正式檔名。link拒絕已存在的檔案，不覆寫其他owner或先前產物。所有必要directory fsync完成後才返回，由caller發布原有IPC marker。

同一目錄一批只需同步一次；新建目錄則由leaf到既有anchor同步parent entries。constructor要求既有durable anchor；正式結果使用專案results，獨立temp fixtures使用各自既有temp root。已同步目錄的device／inode會核對，cache最多2048筆，只用於目錄barrier管理，不是來源內容cache。

MATLAB產品已由canonical worker產生，`sync_existing`核對descriptor、同步既有inode，並重讀SHA及檢查inode／size後才返回。產品內容不重寫。

## 失敗與恢復邊界

批次不是多檔原子交易。檔案publish或目錄sync途中失敗，可能留下部分正式payload；marker不存在時，一律是STAGED_UNADMITTED，不算accepted／CRC fail，也不補齊、回滾或自動重播。可清理的只有本次程序仍持有的temporary files；已發布payload保留為證據。

有side effect的批次失敗後，writer拒絕繼續，需保存原root並開始新session。stop在payload barrier後仍會重新檢查，不得繼續發布ADMIT／JOB。file／directory fsync錯誤會傳回原例外，不能改成成功或用後來的stop掩蓋。

`test-durable-payloads`以四個獨立Python child在file fsync之後、payload publish之後、directory fsync之後、admission marker之後直接exit；保留各root、明確expected exit與matching terminal witness。這是實際**程序中斷**測試，不是拔電、重啟或storage fault qualification。完整專案仍不具備跨所有MATLAB／native／session祖先目錄的整體power-loss證明；舊收據不能追溯升級。

## 計時與操作

```bash
HELIX_REALTIME_SISO_ISAC/scripts/test-durable-payloads \
  --root HELIX_REALTIME_SISO_ISAC/results/my_payload_tests_001
```

只能使用新root，且不能有其他owned session。測試包含四個預期nonzero exit的child與五組交錯順序的saved-byte寫檔比較；不呼叫MATLAB或RF。完整runtime仍用原`test-runtime-service`／`test-runtime-camera`操作入口。

`HOST_STAGE_TIMING.json`另列`payload_batch_totals`，區分create與sync_existing。`file_fsync_sum_ns`是並行workers的時間總和，可能大於該批staging wall time；不能相加成端到端延遲，也不能沿用舊serial atomic的fsync占比公式。thread CPU仍只量coordinator thread，未含worker CPU。

在`durable_payload_tests_001`，同一保存JPEG與3個TB共4個檔案，五組含test ADMIT但不含root setup的中位數serial348.961026ms、batch317.398101ms。它沒有MATLAB產品barrier或Camera並發負載，不能當成live video增益。加入fsync-before-ACK亦可能增加整體工作量，必須以新runtime實際資料量、CRC／frame／onload分母及Host window另行量測。

設計依據：[Linux fsync(2)](https://man7.org/linux/man-pages/man2/fsync.2.html)說明file同步不保證directory entry已同步；[Python 3.10 concurrent.futures](https://docs.python.org/3.10/library/concurrent.futures.html)定義worker上限與shutdown等待語義。兩者不是實體儲存裝置或RF的驗收證據。
