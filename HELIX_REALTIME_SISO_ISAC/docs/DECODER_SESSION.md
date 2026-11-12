# 有限常駐 decoder：逐筆提交與消費

`communication/decoder_session.py::FiniteDecoderSession` 從原 controller 抽出啟動／提交／消費／收尾。既有 MATLAB worker、encoder、DSP、public PHY 與歷史收據未修改；`decoder_core.py` 保留來源 preflight 與 Saved RF／synthetic adapter，原 `decode_finite` 改為呼叫同一個 session 的 serial wrapper。

| API | 契約 |
|---|---|
| constructor | 預先驗證1..12筆有限source、profile、expected TB/JPEG與capture／synthetic stream plan binding；建立fresh root及固定job slots，尚不複製raw／發佈job |
| start / context enter | 共享operation lock，核對較新的STOP_ALL後才啟動及登記child；等待真正READY，一個MATLAB process／profile初始化 |
| publish(source) | 僅READY後接受；static為下一筆預綁source，runtime為下一筆已native admission／Grid核對的source；重新核對raw SHA再stage／原子發佈JOB |
| collect(wait=True/False) | 按提交順序消費DONE；核對CRC、raw/TB/DMRS、P0及frame，才發ACK ACCEPT／RECORD_CRC_GAP。非阻塞模式尚無DONE回傳None，不能計CRC失敗 |
| finish | 全部提交且消費後才可完成；核對WORKER_EXIT accepted_count、正常exit、frame gaps；stream另需final capture reconciliation，才輸出manifest與DECODE_RECEIPT |
| request_stop / close | ABORT、合作式wait，不force-kill；分開submitted／unsubmitted／unconsumed，不把未提交工作算CRC fail；保留既有worker error優先於後來stop |

物件由單一controller owner使用。最多2筆已發佈但未完成controller消費／ACK的job，可設定為1；滿額丟出`DecoderBackpressure`，新job不落盤、counter不前進、既有兩筆不丟棄。它不是RF TX重試機制。raw、archive、events、rows與pending數均受目前12-job session上限約束。

`CONTROLLER_EVENTS.json` 使用Host monotonic，記錄READY、JOB_PUBLISHED、JOB_VALIDATED_AND_ACKED、WORKER_COMPLETE。`host_job_to_validated_ms`包含排隊／Host驗證，不能稱DSP執行時間或RF latency。SOURCE_IDENTITY同時pin新session與binding adapter；第一批執行後的controller版本另有`EXECUTED_CONTROLLER.py`／`SOURCE_ARCHIVE.json`，不能用同名working-tree檔案取代執行身分。

## 實際驗證

- `decoder_session_001`：真正READY時尚無jobs目錄／JOB檔，之後六筆saved synthetic raw逐筆提交；前兩筆未消費時第三筆被回壓，峰值2；6/6 CRC/TB PASS、2張3-TB完整JPEG、accepted_count=6、正常退出。這是新鮮Host解碼，沒有新acquisition。
- `DECODER_SESSION_DISPLAY_TRACE_001.json`：同一個新decode root的兩張JPEG實際Chrome onload，各綁3個fragment；Camera bypass及STALE通過。
- `decoder_session_stop_ready_001`：0 submitted／6 unsubmitted／0 CRC jobs／0 JPEG。
- `decoder_session_stop_pending_001`：2 submitted／1 validated／1 unconsumed／4 unsubmitted；第一個TB CRC PASS但frame仍PENDING，沒有補JPEG、沒有JOB_002。
- `decoder_session_operator_stop_001`：實際CLI stop對登記MATLAB child發ABORT並確認停止；controller保存matching terminal witness。
- `persistent_decode_004`：原Saved RF serial wrapper走新class，2 CRC jobs／1歷史acquisition／1完整frame，window峰值1。

合作式ABORT時，未修改的MATLAB worker會以`STOP_FAILED`、`HELIX:Persistent:AbortRequested`、非零process exit回報。controller的`STOPPED_BY_REQUEST`說明已確認的請求停止，不把worker改稱正常COMPLETE。worker若已有其他terminal error，controller仍為FAILED，不因後來stop而隱藏。IPC publication異常另外保存可見JOB檔與不確定旗標。

## Runtime連接更新

第一版只接受完整capture input；現已加入僅限synthetic UDP的static stream plan，允許未來raw尚不存在時先READY，再逐grid驗證／提交。`stream_overlap_001`已證明第一張完整JPEG先於最後native capture，並完成6job／2frame與final capture核對；詳見 [STREAM_OVERLAP.md](STREAM_OVERLAP.md)。

上述static入口仍預綁來源。runtime入口以sources=[]啟動、只保留最多12個slot；Camera→encoder→native transaction／Grid抵達後才publish，正常END可在容量未滿時收尾，unadmitted capacity與未消費job分開。共用MATLAB原檔不改，生成僅IPC／END的overlay，canonical DSP本文逐byte不變。共用coordinator／HTTPS／CLI已完成，`finish_empty()`另核對encoder／native／peer確實零輸入後，讓worker正常0 accepted／0 CRC evaluation退出，不產生REPLAY_MANIFEST；見 [RUNTIME_SERVICE.md](RUNTIME_SERVICE.md)。不得以預知RX model冒充實際RF完整性，或用Host時間推導RF相干slow-time。worker仍max12，canonical `nrDLSCHDecoder`仍逐TB建立；長期資源／DSP物件重用與真正RF資格待完成。整個操作共用admission epoch，避免preflight／建置期間收到stop後又啟動child。
