# HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001

2026-10-19（Asia/Taipei）。**`MP4_16QAM_BWLOW_LIVE_ADAPTER_READY`／`LIVE_NOT_EXECUTED`／`BW_LOW_TIMING_LIVE_UNVERIFIED`**。本輪連板／RF TX／有效live授權皆0。

本輪沿用前輪已封存的16QAM profile、7708-byte有聲片、兩份TB／waveform、production DSP、persistent worker與deferred preview。新增隔離的acquisition／有限worker提交／saved-live後處理接入；未重生waveform，未重跑兩塊synthetic numerical round-trip或12-job benchmark。前輪成功與本輪Host準備分別保存。

## 1. BW_LOW source契約

[BW_LOW核對](bwlow_contract/REPORT.md)／[line與hash證據](bwlow_contract/EVIDENCE.json)：未發現必須停止的BW_LOW、CP、10392或canonical priming設定衝突。這是source與Host契約對齊，不代表新16QAM實際同步／RF已通過。

| 項目 | 明確契約 |
|---|---|
| RF／active route | exact4.900GHz、20dB conducted、BW_LOW／SCS30、n145、TX7.2x→RX7.2x→Host |
| Host application | `HELIX_RX72X_16QAM_GRID_GAIN_V1`、16QAM、490/1024、RV0、1 layer、TBS43032bits／5379bytes、CB6 |
| Native初始化 | 既有QPSK／3CB寄存器與readback不改；TX7.2x bypass native mapper／grid builder，RX7.2x從OFDM出口匯出，Host PHY另由sealed public設定決定 |
| Grid／parser | 1740×14 complex，97440bytes；LE int16 `[I0,I1,Q0,Q1]`，RX還原尺度1024；12個data datagrams＝11×8192＋7328。5379-byte TB不是RX transport長度 |
| TX量化 | 整grid components×16384×sqrt(5)/3，之後原half-away rounding／saturation／packing；作用含DMRS、PTRS及embedded SSB，未改pilot、LLR或RFDC gain |
| OFDM | FFT2048、第一CP400、後續CP144、14symbols、slot30944；沿既有HELIX計數，不另宣稱標準normal-CP slot |
| 同步／priming | 沿用ssb_sync10392；canonical QPSK RX-disabled priming，SHA `b16cfc06ad881b0ca3d8a4b3dcbd8dbd6c8c3afc1950669bb4297bd0e443e29b`，不作application或decoder輸入 |

TX7.2x的active SSB來自Host grid。Standalone SSB text雖與QPSK同hash，不能據此說active SSB幅度不變；整grid gain相對未縮放grid約−2.553dB。實際BW_LOW PSS／SSB lock、AGC、接收品質、CRC與有效goodput均留待另行授權的實板試驗。

| Wire index | Offset | Valid bytes | Padding | Prepared TB SHA |
|---|---:|---:|---:|---|
| 0 | 0 | 5315 | 0 | `72b1b324707fe3f3183fa3b3fa80b730178e8925b93733f9d8f6cb45e2296e41` |
| 1 | 5315 | 2393 | 2922 | `f83201bd1863463e5afcb466dd64389aa0aae958a2a3f8adce2087bb474748ca` |

兩塊與原片身分均由前輪sealed plan／receipts取得。原片SHA `e92bb50c9ec11c912a33efde8b61b5332a52817f46b1fd6595c8f1c19348f7df`；本輪沒有新的RF recovered影片或影音播放結果。

## 2. 隔離接入與固定gate

新 [acquisition builder](candidate/mp4_acquisition_adapter.py) 重用sealed successor C++ source、lib objects、recorder、全UDP PCAP與classifier。每塊仍原order A的 **RX-disabled priming→fragment completion barrier→enableRX→measured TX→一次triggerRX／collect→cleanup**；barrier25ms／原UDP200ms與失敗分類保留，未加reset／flush／sleep／status-read變體。`ApplicationHardware`、barrier core及base byte-identical；native初始化與Host application metadata分開。

新 [batch入口](candidate/run_live_batch.py) 從sealed兩塊plan取得各自waveform／TB／reference及原wire index。未來的新授權須綁proposal、current session、BOOT、20dB、板卡獨占、UART、輸出namespace、固定額度及UTC期限。批次與每筆child都核對parent authority／claim；批次單次claim在板端操作前fsync，持有既有共用board lock。每塊啟動前再核對授權hash／期限，不能延續舊campaign或到期額度。

[worker adapter](candidate/live_worker.py) 使用同一個MATLAB process、一次正確16QAM固定初始化。有限job清單在啟動前固定index／attempt／output／profile；每次capture完成、PCAP/raw／manifest／classifier／usage通過後才發布hash-bound COMMIT及JOB。原數值函式從`build_decoder`起與既有adapter byte-exact，兩條LDPC／CRC、Normalized min-sum、10iterations與獨立TB狀態不變；reference只供Python事後比對。

Fresh decode→CB6／TB CRC→chunk／bytes／SHA→正式receipt→PENDING／DATA_READY→ACCEPT，才允許下一塊acquisition。圖從該job保存的raw／channel／summary生成，不重decode；preview失敗保留已驗證資料。transport／CRC／identity／例外則停止，保留先前結果與usage、完整stdout／stderr／traceback，無retry／restart。

[獨立saved-live後處理](candidate/mp4_live_postprocess.py) 只接受本批sealed `LIVE_POSTPROCESS_HANDOFF.json`，重新核對本次capture與worker的raw、PCAP、manifest、DONE／ACK、COMMIT、CRC／DATA_READY及共享RUN_CONTEXT。正式使用既有`application.assemble`／anti-copy／native media validator按wire index重組；不拿TX／synthetic／歷史decoded答案補live資料。原compiled HOST_ONLY候選與production synthetic-only入口均未解除guard。

## 3. 離線驗證與build身分

正式 [candidate_003 BINDING](acquisition_candidate_003/BINDING.json)／[build receipt](acquisition_candidate_003/BUILD_RECEIPT.json)，binary SHA `707f1673c4b81b7a4b9936676e13b21ac3af200753a7a55abc3457184ebada1f`。最終build／guard review見 [ACQUISITION_REVIEW_FINAL](ACQUISITION_REVIEW_FINAL.json)；[RESULT](RESULT.json)／[SOURCE_IDENTITY](SOURCE_IDENTITY.json)封存完整索引。[必要diff](SOURCE_DIFF.patch)包含新candidate檔案、隔離C++／child與worker封套差異，以及本輪文件更新；既有11份parent application／generator／worker／analysis／DSP source全部未變，見 [preservation](INHERITED_SOURCE_PRESERVATION.json)。

- [Acquisition／compiled child](tests/acquisition_003/TEST_RESULT.json)18項，加上[parent authority](tests/parent_authorization_003/TEST_RESULT.json)8項，合計26/26；包括兩份實際compiled layout／context，以及缺authority、過期parent、非法日期、descriptor與profile錯配拒絕。
- [Batch排程與authority gates](tests/BATCH_DISPATCH_RESULT_002.json)：16/16局部mock測試；第一塊transport／CB6／TB／identity／DATA_READY失敗均不送第二塊。
- [Worker](tests/LIVE_WORKER_MOCK_RESULT_003.json)：12項mock檢查通過，含transport→commit、6CB、identity、STOP cleanup、preview分層、helper hash與原數值core exact。
- [Saved-live handoff](tests/POSTPROCESS_TEST_RESULT.json)：12項mock檢查通過，包含缺塊、來源錯配、COMMIT／ACK／DATA_READY錯誤與preview failure。實際assembler重組測試用了既有保存TB與mock媒體，明列為mock，不算新decode、RF或影音結果。
- [跨模組整合](tests/MOCK_ONLY_cross_module_001/TEST_RESULT.json)：實際worker初始化／archive／consume／finish→handoff→正式assembler，只有capture來源、MATLAB backend、preview／media為明列mock；7708bytes／SHA exact且preview FAILED不抹去DATA_READY。
- [實際CLI inactive拒絕](tests/INACTIVE_CLI_001/RESULT.json)：在Host/network preflight前退出，未建立live namespace／claim，未啟動worker或acquisition。
- [MATLAB初始化負測](worker_envelope_negative_001/RESULT.json)：一個process成功載入16QAM固定設定，故意錯COMMIT SHA後以JobIdentity拒絕；attempt_count=0、accepted_count=0，無decoded TB。預期worker exit1是負測PASS；完整logs保留。

初版acquisition candidate_001發現新增metadata時重寫原JSON scalar型別，002改為只插入新metadata並保留原值／型別；最終候選再補齊直接child的parent authorization與期限核對。各版source／binary／測試保留，舊版不作最終READY入口。必要重編均因source／gate修改，未因結果目錄重編。

**舊QPSK界線：**舊binary、sealed sources與pins未被本輪覆寫。原140個runtime pins目前137個符合，p0／application／profiles三項是前輪既有共享source變更；舊wrapper在current workspace仍會按原gate拒絕，不能宣稱已恢復可直接執行。前輪TB2688／payload2624相容性與歷史RF成功保留，未更新舊plan expected hashes掩蓋版本差異；新16QAM候選有自己完整的pins。

## 4. 單一待授權批次

Batch ID固定 `HELIX16QAM_TWO_CHUNK_001`，順序[原Chunk0、原Chunk1]。兩塊全通過後，才以本批decoded TB重組7708bytes／原SHA及原生影音解碼；人工播放另列。

| 提案上限 | 數量 |
|---|---:|
| acquisition processes | 2 |
| persistent MATLAB processes | 1（與acquisition分開） |
| TX reservations／triggerTX | 4／4 |
| triggerRX | 2 |
| retries | 0 |

[PROPOSAL](proposal_001/PROPOSAL.json)已封存並通過Host check；本輪只保存 [inactive模板](proposal_001/AUTHORIZATION_INACTIVE.json)，`live_execution_authorized=false`。[OFFLINE_READINESS](OFFLINE_READINESS.json)只封存離線條件，不提供RF授權。尚無有效新授權、live claim或live結果。待授權命令列於 [PENDING_LIVE_COMMANDS](PENDING_LIVE_COMMANDS.md)；操作前必須取得下一輪明確授權與當時session資料。本輪未執行有效授權的live命令。

本輪實際用量：3個隔離C++候選build（均因明列source修正）；1個MATLAB初始化負測process、0個TB numerical decode、0次waveform generation、0次新的native媒體解碼；全部有效RF／acquisition／authorization額度為0。

## 5. 停止與剩餘限制

READY只表示Host條件已備妥，可進行這一筆有界實板試驗；BW_LOW動態同步、16QAM RF數值、長期穩定性與live goodput尚未驗證。首次實板若transport／CRC／identity失敗立即停止，不以結果不足追加TX／retry。未改RTL、BOOT、ARM firmware、native M-QAM demapper、SD-FEC或decoder math；未安裝套件、執行XSim、64QAM、ARQ、全campaign、OTA、sensing或播放器串流。

**最終 MP4 Demo：30秒／480p／有聲／TX7.2x→RX7.2x／逐步支援16QAM、64QAM／最終即時串流。** 目前7708-byte短片仍只作功能驗證。結案後停止，等待新的兩塊live授權。
