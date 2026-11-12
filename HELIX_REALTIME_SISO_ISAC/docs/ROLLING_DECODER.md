# 常駐 decoder：動態 jobs 與有界 slots

此元件讓同一個MATLAB process／同一份已初始化decoder profile持續接收工作，不再預列1..12個expected_jobs。第一個來源binding是明確指定的Saved RF manifest；重解碼同一份raw仍只有原本的一個historical acquisition，不能當成新的acquisition、Camera TX或continuous RF。

既有`start-runtime`仍使用最多12 TB的native／finite協調器。此元件尚未接入該協調器，也沒有解除原P3 counter／RF／BOOT閘。

## 動態握手

1. 啟動設定只有profile、session ID、2..4個slot、ACK等待與worker lifetime（目前7200秒上限），沒有max_jobs或expected_jobs清單。未發布工作時等待END／ABORT／lifetime，不另以job idle timeout退出。READY前沒有slot payload。
2. Host為每個job配全域ordinal及唯一decode job ID，slot為ordinal modulo slot_count。精確整數範圍之外拒絕；測試job數不是worker的預列容量。
3. 既有PayloadWriter保存raw／archive，再保存canonical JOB。Host另外發布config-bound REQUEST，包含ordinal、slot、JOB SHA與previous REQUEST SHA。
4. MATLAB依序等待下一個ordinal。舊generation marker只等待；future ordinal、錯session／config／chain／path停止，不跳號或補資料。
5. 沿用`FiniteDecoderSession`的CRC／CFR數值／TB／JPEG驗證及產品fsync。Host保存slot COMMIT，之後ACK綁DONE、REQUEST與COMMIT；MATLAB核對後才增加accepted_count。
6. MATLAB完成該job所有檔案存取後發布CONSUMED，綁同一ordinal／slot／request／done／ack／commit。Host核對並同步此witness後才有權重用slot。

END_INPUT綁實際submitted count、config SHA及最後REQUEST SHA。正常完成仍需所有ACK、CONSUMED、WORKER_EXIT.accepted_count與實際OS退出一致。既有合作式ABORT／CLI stop及整個操作epoch沿用；source preflight期間的stop不能變成晚啟動。

生成的MATLAB rolling overlay仍以SHA固定的canonical stream worker為來源，從`function decoder = build_decoder`開始的DSP本文逐byte相同。`nrDLSCHDecoder`仍依canonical在每個packet建立；本工作不宣稱已完成該System object跨TB重用。

## 保留與退休

只有目前2..4個slot保留完整產品。slot帶session／ordinal／config的OWNER，Host只退休本run新建的slot；歷史原始raw、其他run、source tree不移動、不刪除。每次退休前重新核對完整檔案inventory與已釋放generation；陌生檔案、symlink、變更／缺少產品、錯誤witness皆停止並保留現場，不刪除該slot。

退休會移除此slot已消費的暫存產品。這是本元件的明示retention，不是所有job產品都永久保存的實驗archive。過去ordinal的產品不可用時，不能拿重用路徑上的新檔案冒充它；全域ordinal、SHA與retention狀態是識別依據。

此session只保留64筆job摘要、64筆事件、最多slot_count筆entries及64KiB stdout tail；退休時同步移出指向舊generation的entry。另外保留累積submitted／verified／ACK／CONSUMED／CRC／retired計數與hash-chain heads。沒有無界job schedule、history list或stdout檔案。stdout reader獨立drain，退出及reader終止不足時保持UNKNOWN。

歷史摘要超出64筆會明列evicted count；只有當前slot的COMMIT含完整產品descriptor。新rolling receipt使用獨立schema，不能冒用舊finite replay manifest來宣稱所有產品仍可重放。

## Host驗證入口

```bash
HELIX_REALTIME_SISO_ISAC/scripts/test-rolling-decoder \
  --manifest HELIX_REALTIME_SISO_ISAC/results/saved_004_manifest.json \
  --root HELIX_REALTIME_SISO_ISAC/results/my_rolling_saved_001 \
  --jobs 72
```

測試driver對單一process動態提交工作，沒有重啟MATLAB或將多個finite runs串接。它另保存明示有限測試的觀察／資源samples；這些test harness紀錄不是production的無界history。每個root只能使用一次。`--scenario stop_ready`、`stop_pending`、`unowned`分別測實際CLI stop與陌生artifact不刪除。

這證明持續Host處理的元件契約；尚未證明長時間穩態資源、真實連續acquisition、RF sequence／epoch、phase coherence或實測RD。

## 保存的72-job證據

`results/rolling_decoder_72_001`在同一個MATLAB process、一次decoder初始化內完成72 submitted／72 verified CRC／72 ACK／72 CONSUMED；保留兩個generation、退休70個，recent job summaries為64筆、evicted8筆。FrameAssembler為1個completed JPEG及71個stale fragment，正確保留「同一歷史acquisition」分母。

測試driver的採樣最大值為32個hot files、2,845,210 hot bytes、2個slots、64筆jobs、64筆events與2筆entries；它是採樣值，不是所有瞬間的peak或長期RAM／磁碟資格。該版driver沒有保存完整Host window起訖，因此processing rate為METHOD_NOT_COVERED，不能用MATLAB與Host不同clock或檔案mtime補算。

READY stop為0 submitted；pending stop為2 submitted／1 verified與ACK／1 unconsumed，worker accepted1／attempted2。陌生artifact測試在兩筆成功job後保留預期FAILED與`UNOWNED_KEEP.txt`，未發第三筆。正常空END為0 jobs／0 CRC evaluation／0 frame，不能當成資料PASS。
