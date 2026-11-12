# HELIX Real-Time SISO ISAC 本機交接

更新：2026-11-13T07:12:52.051735+08:00；狀態：**ACTIVE**；generation：`20261113T071252_a9198b85`。

恢復請讀 README → 本文件 → state/CHECKPOINT.json → PROGRESS → Git status／最近 commits → 最後收據。
執行 `scripts/helix-isac resume-check`，先處理 mismatch／不明程序，不能自動重發 RF。

目前目標：Exact4.900 GHz／30kHz SISO ISAC：ISQ1隔離TX sequence／epoch Host與XSim已驗證，接續C++ snapshot adapter與RX metadata

已完成：

- 獨立子專案、完整 TASK／README／架構／roadmap／runbook／實驗索引，開發限子專案；既有 dirty files 保留
- flock＋原子 checkpoint generations、source/HEAD/docs 核對、recover-docs、合作式 stop/pause 與 PID namespace／terminal witness
- 歷史 _004 Saved RF raw→CRC→P0 TB→JPEG 與同 raw 的 580 CFR 數值核對；歷史 6 個 descriptors SHA 未變、claims 不重跑
- 分離 Camera Preview／接收影格、HTTPS／viewer-camera-control token、Origin/Host gate、bounded workers/queues/spool、多 Camera wire ID
- 單 MATLAB process 的 canonical encoder／decoder、ACK accepted_count 與正常退出；synthetic sparse DMRS RD 座標／RF timing-phase 拒絕 gates
- 隔離 native value-owned owner／原始 P3 guard 候選：16/16 synthetic control、10/10 真實 Host UDP＋synthetic peer 情境；literal loopback only
- Native source／init／SSB timing／stream MSS／cleanup 副作用 audit 與 actual CLI cooperative stop；沒有 shared production source、BOOT 或 RF 修改
- 本機恢復 commits ab7403bad、0f4c98d1c、c16d13a68cdae63abc1093875ad5af4c4a43cd86；沒有 push
- 有限 native capture input 綁 config/TX/peer/raw/public PHY，capture ID 改用 CONFIG_DESCRIPTOR_V1，legacy 可讀且同 capture 不重複計數
- Saved RF／Synthetic 共用新鮮 MATLAB decoder；CRC PASS 後才用 canonical assembler 重組，frame 綁所有 accepted fragment，pending／duplicate／gap 與 CRC fail 分開
- Native 2 raw→2 CRC/TB/JPEG→同批次 desktop 與390px Chrome逐張 onload／camera bypass；CLI synthetic start/status/stop/resume 通過
- Saved RF 共用引擎回歸：2 jobs CRC PASS、1 historical acquisition、1 completed frame；同批次 Chrome 顯示通過
- 混用 decode roots 的舊總索引已另存更正並撤換，原檔保留；驗證器會拒絕 raw/JPEG 相同但批次不同
- 前一輪 70/70 Host/network 通過；44 owned registry records 皆終止、6 歷史 descriptors 未變；新 RF／部署／板卡命令各0
- 本機 finite capture/decode/display 恢復 commit 08d4d481f8391894e4017f0b4336e8f5c0c7afdb 已保存；無 push，commit 後 checkpoint 已刷新
- Camera job 逐 TB 平坦化已接 native，原P0 index與所有waveform保留、最多12 TB且超額在network前拒絕；舊單TB manifests相容
- 兩張各3TB合成JPEG：一次encoder process／2frame jobs、native一次初始化／7TX／6RX／6raw，10/10 loopback情境通過
- 新鮮MATLAB 6/6 CRC/TB SHA、2完整JPEG；每張PENDING/PENDING/COMPLETE，桌面與390px同批次onload綁3個fragment
- 實際decoded TB out-of-order／缺片不補圖後框恢復與80/80 Host/network通過；56 registry records終止、6歷史descriptors不變；新RF/部署/板卡命令各0
- 多TB Host整合本機恢復commit 91c6e4c2eae6f8c98f2cdc1567d90c519101d2c5 已保存，無push
- Python controller抽為FiniteDecoderSession；MATLAB/DSP不改，READY後逐筆stage/publish/collect，最多2筆未消費且滿額不丟job
- 真實MATLAB6/6 CRC／2完整frame／同批次Chrome onload、READY前0job與窗口2回壓通過；仍使用預綁saved captures，沒有新acquisition
- READY停止0submitted／6unsubmitted；pending停止1validated／1unconsumed／4unsubmitted；實際CLI stop、matching terminal與worker error優先保留通過
- Saved RF serial wrapper經新class：2CRC jobs／1historical acquisition／1JPEG；90/90 Host/network通過，61 registry records終止，6歷史identities未變
- Decoder submission本機恢復commit c0637c860b3ccf1b4ae393d2150461ec67a3e261 已保存，無push
- 僅synthetic UDP的static stream plan預綁未來交易，raw尚不存在即可啟動decoder；實際grid仍需完整/P3/model核對，不能由預知model補檔或冒用Saved RF
- Native新增window2 credits（原25ms P3 gate不變）、封存compiled main及新binary；原10/10及4/4 credit timeout/錯身分/stop邊界通過
- 新的native acquisition與MATLAB已交錯：第一張JPEG完成時owner仍running且Grid4/5未產生；6/6 CRC/TB、2frames、final native/peer/capture reconciliation通過
- 第一張後實際CLI stop停止native與MATLAB：4raw captured／3jobs validated／3jobs unsubmitted，沒有Grid4/5或第二張補圖；同批次整批後Chrome顯示通過
- 最終103/103 Host/network通過；79 registry records終止，6個歷史descriptors不變；新RF／部署／板卡命令仍各0
- 有限stream overlap本機恢復commit fda5146031f8cdaab958390bbf49216386059502 已保存，無push
- 新增DashboardService：capture期間validated observations非阻塞fanout，先啟動HTTP／Chrome；browser不控制native credits、原頁面polling不改
- 四張預編碼合成JPEG／12個新synthetic UDP grids：native一次init／13TX／12RX／10credits，MATLAB12/12 CRC與accepted_count=12，完成4JPEG
- 實際時間Chrome有4個同批次onload；第一張顯示時native仍running且Grid4..11不存在，沒有virtual time／受控逐張feeder／browser pacing
- 另一路canvas Camera ingress共28次、最後RX後仍6次且接收狀態STALE；preview／upload未進TX，不把此證據當dynamic Camera TX
- held-renderer負向：renderer仍阻擋時12筆acquisition／decode完成，communication容量2／drop9；三actor實際CLI stop及standby Chrome stop正常收尾
- 修正Camera snapshot持receiver lock等待spool、LatestQueue full/get競態與HTTP斷線二次BrokenPipe；Chrome獨立watcher合作式Browser.close並核對terminal identity
- 最新116/116 Host/network通過；92 registry records皆terminal、6個歷史descriptors不變；新RF／部署／板卡命令各0；執行source與舊caption截圖保留
- Capture期間Dashboard本機恢復commit 3bdc3bfe2a0e96c67cd31fd96a3fdfaea83aacb4 已保存，無push；commit後checkpoint與source／HEAD已刷新
- Runtime Camera→encoder→native→decoder／Dashboard新Host整合：所有owners READY時來源0，之後實際Chrome HTTP upload逐筆編碼與transaction chain；原生10/10及runtime admission 9/9邊界通過
- 單TB runtime6/6 CRC／6JPEG／5onloads（frame16無onload保留明確分母）；另多TB runtime9/9 CRC／3JPEG／3onloads與第一張先於最後capture通過。DSP原檔未改，decoder僅生成IPC overlay
- Runtime稽核與整合完成：encoder／native／decoder只預綁有限slot與profile，owner READY時0Camera／0measured TX／0raw；之後的實際Chrome HTTP upload經canonical encoder、immutable transaction chain與新native／decoder
- Runtime normal END可在容量未滿時收尾；真實MATLAB one-frame early-END／empty-END／V1 legacy共3/3通過，6個legacy waveforms SHA完全相同；共用DSP不改、僅生成SHA-pinned IPC overlay
- 四actor實際CLI stop通過：第一張後2raw／2submitted／1validated／1unconsumed／10未admission容量；待命stop為0Camera／encode／decode／measured TX，只有priming1
- Controller故障注入保留預期FAILED原因；managed_peer先等native cleanup再關peer，native first_error／cleanup_error空、RX disabled，四actors terminal／HTTP停止
- Finite Host metrics已保存同Host時鐘分母：單TB 8275B／6decoded／5onload／25.282716197s，多TB19980B／3frame／9CRC／30.479402461s；非RF throughput或實體camera fps
- 最新134/134 Host/network通過；134 registry records均terminal、5組執行source archives已核對、80個shared source hashes及6歷史descriptors未變；RF／部署／板卡命令各0
- Runtime Camera完整來源整合本機恢復commit 23c2a0ac92949d7f613c8cfdda49f128229810ce 已保存，無push；commit後checkpoint／source／HEAD已刷新
- RuntimeCoordinator服務已有新CLI start-runtime／status／stop／pause；短鎖發布停止後在鎖外等待，啟動pause與fresh namespace resume通過
- 新HTTPS service以實際getUserMedia／capture／upload UI取得Chrome假裝置：6 CRC／6JPEG／6onloads，同Host LAN IP／CA／SAN／角色／Origin／Host與有界TLS檢查通過；沒有系統或裝置trust安裝
- 空輸入正常END：0 encoder／decoder jobs與0 CRC evaluation，只有1 priming；service supervisor退出由origin PID missing witness確認
- 共用RuntimeCoordinator與CLI start-runtime／status／stop／pause已完成；HTTP(S)在owners READY後才接來源，有限資料完成後MONITORING與preview-only upload不增加TX
- Stop短鎖發布請求／鎖外等退出，操作epoch跨preflight與QA建置沿用；stop during preflight拒絕supervisor Popen。Detached supervisor由origin terminal witness核對，不捏造OS exit code
- 原QA driver已改為共用coordinator callbacks，synthetic peer原文移入唯一套件實作且逐byte相同；新QA多TB9 CRC／3 frame／3onload通過，無native rebuild／共用DSP修改
- HTTPS正式getUserMedia／capture／upload UI以Chrome fake_device_0完成6 CRC／6 frame／6onloads；CA／SAN／served leaf／Host LAN address／角色／Origin／Host／TLS共11 checks通過，無trust安裝／實體手機驗收
- 空END 0 encoder／decoder jobs與0 CRC evaluation，無REPLAY_MANIFEST；startup pause→PAUSED resume-check→fresh root/session resume→READY stop通過
- 共用coordinator指定故障保留EXPECTED FAILED；0 data jobs、native first_error／cleanup_error空、RX disabled與所有child matching terminal；不是CRC失敗
- onload獨立1024筆ledger避免一般256-event ring擠出，每個HTTP request綁自身accepted event；retention與強制並發交錯回歸通過。合法大JPEG在JOB staging前整張budget拒絕
- 最新148/148 Host/network通過；registry152 rows均terminal，另核對4個supervisor／18個child witnesses與6組執行source archives；80個shared hashes與6歷史descriptors不變，新RF／部署／板卡命令各0
- 共用RuntimeCoordinator／HTTPS／CLI／pause-resume本機恢復commit 4d981248bd115728683481ab654c33580ac8c192 已保存，無push；commit後checkpoint／source／HEAD已刷新
- 保存基線與兩個新HTTPS run的stage profile，按ordinal／同clock配對；舊DMRS缺測標METHOD_NOT_COVERED，完整來源warm-cache離線profile不冒充原production timing
- 新增有界stage wall／thread CPU及context-local file／directory fsync計時；原SHA核對、atomic rename及全部durable writes保留，fsync錯誤仍傳遞且舊檔不被取代
- encoder seal／collect_finish拆開，保留serial finish；新HTTPS末筆ordinal5在END之後提交／驗證且早於encoder實際terminal，drain期間繼續decoder及credits
- 新HTTPS6 CRC／6 frame／6onload、11角色／CA／SAN／TLS checks；多TB另9 CRC／3 frame／3onload；Chrome仍為假鏡頭，無physical camera／remote phone驗收
- 實際CLI stop發生於encoder sealed／still-running／not-complete，1 grid CRC成功保留且四child matching terminal；新正常空END為0 jobs／0 CRC evaluation／priming1、無REPLAY_MANIFEST
- 觀測203次atomic writes共28.547818660s，其中file fsync19.095872665s及directory fsync9.327651194s；狀態snapshot改每5秒、phase／source／IPC／ACK／credit仍立即durable，不宣稱穩態增益
- 最新157/157 Host/network通過；registry171 rows均terminal、另核對3 supervisor／19 child matching witnesses與5 source archives；80 shared hashes／6歷史descriptors不變，新RF／部署／板卡命令各0
- Host timing／非阻塞encoder drain本機恢復commit 765d564df3dc7ecaff9eeb793ebafb98c47c94fb 已保存，無push；commit後checkpoint／source／HEAD已刷新
- 有界PayloadWriter已接Camera JPEG／TB、encoder staged TB／JOB及decoder raw／archive／manifest；每檔fsync後不可覆寫link，合併同目錄sync，新建目錄由leaf到results anchor同步，原FRAME／ADMIT／JOB在barrier後發布
- 每批最多256檔／8MiB／4 workers，目錄cache2048且核對device／inode；iterator／目錄預算、重複／symlink／越界／已存在輸出在寫入前拒絕，batch錯誤後保留root且拒絕繼續
- 稽核發現canonical MATLAB fclose／movefile未明確fsync；Host在encoder／decoder產品SHA核對後、ACK前補sync_existing，正常WORKER_EXIT亦先同步再final receipt；未改canonical DSP／native binary
- 四個真實Host child在file fsync／payload publish／directory fsync／test marker後exit，matching terminal與前三者STAGED_UNADMITTED_NO_REPLAY通過；非拔電或完整power-loss驗證
- 新HTTPS正式假鏡頭6 CRC／6 JPEG／6onload、11安全／TLS checks；多TB另9 CRC／3 JPEG／3onload，實際drain期間CLI stop為1已驗證CRC且正常空END為0 CRC evaluation／priming1
- 新Saved RF Host decoder兩jobs CRC PASS／1 JPEG／1 historical acquisition，未重跑acquisition或RF claim；獨立保存worker／persistence adapters來源綁定
- 新有限Host window為7725 JPEG bytes／6frames／27.158116245s，含首張暖機、不含process startup；另五組saved-byte writes中位serial348.961026ms／batch317.398101ms，不宣稱穩態改善
- 170/170 Host/network通過；registry191 rows均terminal、2 supervisor／20 child matching witnesses、4 runtime source archives及fault／Saved來源綁定核對；80 shared hashes／6歷史descriptors未變，新RF／部署／板卡命令各0
- Bounded durable payload／IPC本機恢復commit 64e74735f0304acb05c947c203ddeb021742d1a7 已保存，無push；commit後checkpoint／source／HEAD已刷新
- 新增RollingDecoderSession：不預列expected_jobs／max_jobs，同一MATLAB process動態接REQUEST、使用global ordinal與2..4 owned slots；生成overlay的canonical DSP本文逐byte相同，重用共用FiniteDecoderSession CRC／CFR／TB／JPEG及產品barrier
- REQUEST／COMMIT／ACK／CONSUMED綁config與各自SHA，worker明示釋放後才重用generation；只退休本run有OWNER且inventory未變的hot slot，陌生artifact停止保留，不刪歷史來源
- Rolling component摘要64筆／事件64筆／entries依slots／stdout tail64KiB，保留累積CRC／ACK／CONSUMED與chain heads；retired產品明示UNAVAILABLE，不按同名路徑重放；source preflight期間stop不晚啟動
- 真實MATLAB單process72 submitted／72 CRC／72 ACK／72 CONSUMED，一次decoder初始化；兩slot退休70、摘要64／evicted8。仍同一歷史acquisition，FrameAssembler為1JPEG／71stale，不是72新acquisitions或RF連續串流
- 另四-slot window單process16 jobs／16 CRC／退休12；READY實際CLI stop為0submitted，pending stop為2submitted／1verified／1unconsumed；正常空END 0CRC／0frame，陌生檔expected FAILED且payload保留
- 共享驗證hooks原finite Saved RF入口新回歸2jobs CRC PASS／1historical acquisition／1JPEG；新rolling receipt獨立schema，舊finite replay reader拒絕冒用，尚未接入native／Camera coordinator
- Reference P3 source audit保存四4-bit counters與32-bit snapshot欄位、構造wrap／reset零word alias；明列非runtime status／非BOOT身份，原guard、native12／14限制、RTL均未放寬
- 184/184 Host/network通過；199 registry rows均terminal，8個matching child witnesses、7組完整執行source archives與8個retained products的CRC／CFR／TB再核對；80 shared hashes／6歷史descriptors未變，新RF／部署／板卡命令各0
- Rolling decoder／counter source契約本機恢復commit 5f84eaa85f0ce2483f01e3bc540581890923e4c1 已保存，無push；commit後checkpoint／source／HEAD已刷新
- RollingDecoderSession已接RuntimeCoordinator的新Camera／synthetic UDP，start-runtime預設rolling／明確finite fallback；每筆重新核對session／transaction／grid／raw／frame／chunk，native12 TB不變
- Runtime每筆最多512KiB／全批最多6MiB compact proof：raw／TB／DMRS／JPEG與原始IPC副本；credit綁封存實際ACK、REQUEST／COMMIT chain及CONSUMED核對後才退休，channel MAT只保留hot slot
- 新多TB同process9 CRC／9 ACK／9 CONSUMED、退休7、3 JPEG／3 actual onload；正式HTTPS getUserMedia假鏡頭另6 CRC／6 JPEG／6onload、退休4與11個本機TLS／存取checks
- Running encoder／native時實際CLI stop為2submitted／1verified CRC／1unconsumed；MATLAB原始return1／STOP_FAILED／AbortRequested保留。正常空END 0jobs／0CRC evaluation／priming1，無replay；另一sealed-stop與running-stop證據分開
- 明確finite mode新多TB回歸9 CRC／3 JPEG／3onload；retirement-aware stage profile與Host metrics通過，新HTTPS window7575 JPEG bytes／6frames／36.826598741s，不宣稱穩態或公平跨run增益
- 199/199 Host／network通過；222registry rows均terminal，25matching process witnesses、6組執行source archives、80shared hashes與6歷史descriptors核對；執行版本差異明列，新RF／部署／板卡命令各0
- Rolling新Runtime Camera／retention-aware display本機恢復commit fbefbcd45de829f3060bb91ab3ce4db4dfe8eea1 已保存，無push；commit後checkpoint／source／HEAD已刷新
- Reference P3的clock／reset／4-bit counter來源稽核完成；新observer只在子專案，生成overlay僅加event taps、原sequential邏輯逐byte保留；工作樹reference／guard／native binary不改
- 新增ISQ1 32-word TX snapshot：64-bit sequences／independent soft-reset epoch／instance nonce／request cookie／fabric cycles／last fault epoch；XPM request/response full handshake、bank凍結至matching release，錯cookie／busy／fault皆停止
- 現版XSim18情境／31個匯出banks與20個P3 monitor handshake frames跨4-bit wrap；held bank、valid hole、reset在途舊epoch／fault history、停鐘／錯release、constructed32-bit carry／64-bit飽和通過；沒有I/Q datapath或RF
- CLI stop三個版本分開：001只證明live PID startup；002與現版003在第一個完整monitor frame匯出且PID live後stop，matching terminal／無整批PASS；未執行frames不計失敗，沒有CRC或RF claim
- 工具launcher／unwrapped binary與3個生成simulation kernels執行前後SHA核對；每筆compile input pin、6組source archives與版本差異保存；動態libraries未完整封存，未宣稱CDC／routed timing／RX metadata資格
- 219/219 Host／network通過；264 registry rows均terminal、42 matching witnesses、187 source hashes、80 shared hashes與6歷史descriptors核對，原native12TB／25ms及binary不變，新RF／部署／板卡命令各0

驗證與收據（下列 PASS 的證據層級不會自動升級）：

- HISTORICAL_EVIDENCE_INDEX_001：PINNED_READ_ONLY；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/HISTORICAL_EVIDENCE_INDEX_001.json`
- GUARD_RECEIPT：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/finite_guard_002/GUARD_RECEIPT.json`
- NATIVE_SESSION_TESTS：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/native_session_tests_006/NATIVE_SESSION_TESTS.json`
- OPERATOR_STOP_RECEIPT：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/native_operator_stop_driver_001/OPERATOR_STOP_RECEIPT.json`
- DECODE_RECEIPT：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/native_decode_002/DECODE_RECEIPT.json`
- NATIVE_DISPLAY_TRACE_002：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/NATIVE_DISPLAY_TRACE_002.json`
- NATIVE_MOBILE_DISPLAY_TRACE_001：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/NATIVE_MOBILE_DISPLAY_TRACE_001.json`
- DECODE_RECEIPT：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/persistent_decode_003/DECODE_RECEIPT.json`
- SAVED_DISPLAY_TRACE_001：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/SAVED_DISPLAY_TRACE_001.json`
- LIFECYCLE_RECEIPT：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/native_cli_lifecycle_001/LIFECYCLE_RECEIPT.json`
- CAPTURE_STREAM_FINAL_AUDIT_001：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/CAPTURE_STREAM_FINAL_AUDIT_001.json`
- NATIVE_CAPTURE_DECODE_BROWSER_CORRECTION_001：SUPERSEDED_MIXED_DECODE_ROOTS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/NATIVE_CAPTURE_DECODE_BROWSER_CORRECTION_001.json`
- Synthetic JPEG fixture：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/multitb_camera_001/FIXTURE_RECEIPT.json`
- Persistent canonical encoder：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/multitb_encode_001/ENCODE_RECEIPT.json`
- Native loopback suite：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/multitb_native_001/NATIVE_SESSION_TESTS.json`
- Explicit six-grid input：PINNED_INPUT；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/multitb_capture_input_001.json`
- Fresh persistent decoder：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/multitb_decode_001/DECODE_RECEIPT.json`
- Exact-batch desktop display：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/MULTITB_DISPLAY_TRACE_001.json`
- Exact-batch 390px display：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/MULTITB_MOBILE_DISPLAY_TRACE_001.json`
- Historical/process audit：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/MULTITB_FINAL_AUDIT_001.json`
- Incremental MATLAB submission：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/decoder_session_001/SESSION_TEST_RECEIPT.json`
- Same-batch Chrome display：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/DECODER_SESSION_DISPLAY_TRACE_001.json`
- Stop after READY：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/decoder_session_stop_ready_001/SESSION_TEST_RECEIPT.json`
- Stop with pending job：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/decoder_session_stop_pending_001/SESSION_TEST_RECEIPT.json`
- Actual CLI operator stop：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/decoder_session_operator_stop_001/SESSION_TEST_RECEIPT.json`
- Saved RF serial-wrapper regression：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/persistent_decode_004/DECODE_RECEIPT.json`
- Source/process/history audit：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/DECODER_SESSION_FINAL_AUDIT_001.json`
- Credit-capable native build：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/stream_native_build_001/BUILD_RECEIPT.json`
- Native baseline regression：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/stream_native_regression_001/NATIVE_SESSION_TESTS.json`
- Credit negative boundaries：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/native_credit_tests_001/CREDIT_TESTS.json`
- New native / MATLAB overlap：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/stream_overlap_001/OVERLAP_RECEIPT.json`
- Dual-actor CLI stop：STOPPED_BY_REQUEST；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/stream_overlap_stop_001/OVERLAP_RECEIPT.json`
- Same-batch Chrome display：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/STREAM_OVERLAP_DISPLAY_TRACE_001.json`
- Source / process / history audit：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/STREAM_OVERLAP_FINAL_AUDIT_001.json`
- Four-frame synthetic fixture：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/dashboard_camera_001/FIXTURE_RECEIPT.json`
- Four-frame canonical encoder：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/dashboard_encode_001/ENCODE_RECEIPT.json`
- New acquisition/decode/Dashboard：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/live_dashboard_001/OVERLAP_RECEIPT.json`
- First actual onload before final capture：WITNESSED；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/live_dashboard_001/FIRST_BROWSER_ONLOAD_BEFORE_FINAL_CAPTURE.json`
- Exact-batch real-time display：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/LIVE_DASHBOARD_DISPLAY_TRACE_001.json`
- Stalled renderer independence：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/stalled_dashboard_001/STALLED_RENDERER_PROOF.json`
- Three-actor CLI stop：STOPPED_BY_REQUEST；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/live_dashboard_stop_001/OVERLAP_RECEIPT.json`
- Standby Chrome stop / HTTP disconnect：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/chrome_realtime_probe_003/PROBE_RECEIPT.json`
- Final Chrome command wrapper：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/chrome_realtime_probe_004/PROBE_RECEIPT.json`
- Final history / process audit：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/LIVE_DASHBOARD_FINAL_AUDIT_001.json`
- Runtime Camera source/display trace：PASS_WITH_DISPLAY_SKIPS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/RUNTIME_CAMERA_DISPLAY_TRACE_001.json`
- Runtime multi-TB Camera trace：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/RUNTIME_CAMERA_MULTITB_DISPLAY_TRACE_001.json`
- Runtime multi-TB strict all-display trace：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/RUNTIME_CAMERA_MULTITB_ALL_DISPLAY_TRACE_001.json`
- Runtime native regression：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/runtime_native_regression_001/NATIVE_SESSION_TESTS.json`
- Runtime native admission boundaries：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/runtime_native_boundaries_001/RUNTIME_NATIVE_TESTS.json`
- Runtime-capable native build：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/runtime_native_build_001/BUILD_RECEIPT.json`
- Normal/empty END and V1 encoder regression：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/runtime_encoder_protocol_001/RUNTIME_ENCODER_TESTS.json`
- Four-actor CLI stop：STOPPED_BY_REQUEST；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/runtime_camera_stop_001/RUNTIME_RECEIPT.json`
- Idle four-actor CLI stop：STOPPED_BY_REQUEST；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/runtime_camera_idle_stop_001/RUNTIME_RECEIPT.json`
- Controlled controller-fault cleanup：EXPECTED_FAILED_ALL_OWNERS_TERMINAL；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/runtime_camera_fault_001/RUNTIME_RECEIPT.json`
- Single-TB finite Host metrics：PASS_WITH_DISPLAY_SKIPS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/RUNTIME_CAMERA_HOST_METRICS_001.json`
- Multi-TB finite Host metrics：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/RUNTIME_CAMERA_MULTITB_HOST_METRICS_001.json`
- Runtime source/history/process audit：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/RUNTIME_CAMERA_FINAL_AUDIT_001.json`
- CLI empty runtime normal END：COMPLETE_NO_INPUTS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/coordinator_empty_001/RUNTIME_RECEIPT.json`
- HTTPS UI getUserMedia fake-camera integration：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/coordinator_https_001/SERVICE_QA_RECEIPT.json`
- HTTPS roles/CA/SAN/Host/Origin/TLS bounds：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/coordinator_https_001/HTTPS_ACCESS_TESTS.json`
- Same-service runtime display trace：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/coordinator_https_001/SERVICE_DISPLAY_TRACE.json`
- Startup pause/fresh resume lifecycle：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/coordinator_lifecycle_001/LIFECYCLE_RECEIPT.json`
- Common coordinator multi-TB QA：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/COORDINATOR_MULTITB_DISPLAY_TRACE_001.json`
- Controlled common-coordinator fault：EXPECTED_FAILED_ALL_CHILDREN_TERMINAL；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/coordinator_fault_001/RUNTIME_RECEIPT.json`
- Finite HTTPS Host metrics：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/COORDINATOR_HTTPS_HOST_METRICS_001.json`
- Final Host/network regression：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/HOST_NETWORK_TESTS_029.json`
- Coordinator source/history/process audit：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/COORDINATOR_FINAL_AUDIT_001.json`
- 保存基線stage profile：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/COORDINATOR_STAGE_PROFILE_BASELINE_001.json`
- 新增計時HTTPS profile：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/COORDINATOR_STAGE_PROFILE_INSTRUMENTED_001.json`
- 完整drain／fsync profile：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/COORDINATOR_STAGE_PROFILE_DRAIN_001.json`
- Host comparison／drain交錯：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/COORDINATOR_DRAIN_ANALYSIS_001.json`
- 新HTTPS假鏡頭integration：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/coordinator_drain_https_001/SERVICE_QA_RECEIPT.json`
- 新HTTPS安全與TLS checks：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/coordinator_drain_https_001/HTTPS_ACCESS_TESTS.json`
- 新有限Host metrics：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/COORDINATOR_DRAIN_HOST_METRICS_001.json`
- 新多TB同批次display：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/COORDINATOR_DRAIN_MULTITB_DISPLAY_001.json`
- 實際drain期間CLI stop：STOPPED_BY_REQUEST；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/coordinator_drain_stop_001/RUNTIME_RECEIPT.json`
- 新正常空END：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/coordinator_drain_empty_001/EMPTY_END_TEST.json`
- 完整Host/network回歸：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/HOST_NETWORK_TESTS_030.json`
- 來源／歷史／process最終稽核：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/COORDINATOR_DRAIN_FINAL_AUDIT_001.json`
- Payload process-crash及saved-byte比較：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/durable_payload_tests_001/PAYLOAD_TEST_RECEIPT.json`
- 新durable HTTPS假鏡頭整合：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/durable_https_001/SERVICE_QA_RECEIPT.json`
- 新durable HTTPS角色／TLS checks：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/durable_https_001/HTTPS_ACCESS_TESTS.json`
- 新durable stage profile：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/DURABLE_STAGE_PROFILE_001.json`
- 新durable stage analysis：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/DURABLE_STAGE_ANALYSIS_001.json`
- 新durable Host metrics：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/DURABLE_HOST_METRICS_001.json`
- 新durable多TB display：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/DURABLE_MULTITB_DISPLAY_001.json`
- 新durable實際CLI stop：STOPPED_BY_REQUEST；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/durable_stop_001/RUNTIME_RECEIPT.json`
- 新durable正常空END：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/durable_empty_001/EMPTY_END_TEST.json`
- 新durable Saved RF decode：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/durable_saved_decode_001/DECODE_RECEIPT.json`
- 完整Host/network回歸：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/HOST_NETWORK_TESTS_031.json`
- durable來源／歷史／process最終稽核：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/DURABLE_FINAL_AUDIT_001.json`
- Rolling兩job握手：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/rolling_decoder_smoke_001/ROLLING_TEST_RECEIPT.json`
- Rolling單process72-job：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/rolling_decoder_72_001/ROLLING_TEST_RECEIPT.json`
- Rolling四-slot16-job：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/rolling_four_slots_001/ROLLING_TEST_RECEIPT.json`
- Rolling READY CLI stop：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/rolling_stop_ready_001/ROLLING_TEST_RECEIPT.json`
- Rolling pending CLI stop：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/rolling_stop_pending_001/ROLLING_TEST_RECEIPT.json`
- Rolling陌生artifact保留：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/rolling_unowned_001/ROLLING_TEST_RECEIPT.json`
- Rolling正常空END：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/rolling_empty_001/ROLLING_TEST_RECEIPT.json`
- 原finite入口新回歸：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/rolling_finite_regression_001/DECODE_RECEIPT.json`
- P3 counter source audit：SOURCE_AUDITED_WRAP_AMBIGUOUS_NO_GATE_RELAXATION；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/CONTINUOUS_COUNTER_AUDIT_001.json`
- 完整Host/network回歸：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/HOST_NETWORK_TESTS_032.json`
- Rolling來源／retention／process最終稽核：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ROLLING_DECODER_FINAL_AUDIT_001.json`
- Rolling新Camera多TB，同批次display，9 CRC／3 frame／3 onload：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/rolling_runtime_multitb_001/RUNTIME_DISPLAY_TRACE.json`
- Rolling多TB compact proof，退休7 generations：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/rolling_runtime_multitb_001/decoder/COMPACT_INDEX.json`
- Rolling HTTPS getUserMedia假鏡頭，6 CRC／6 frame／6 onload：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/rolling_runtime_https_001/SERVICE_QA_RECEIPT.json`
- Rolling HTTPS compact proof，退休4 generations：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/rolling_runtime_https_001/decoder/COMPACT_INDEX.json`
- Retirement-aware stage profile：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/rolling_runtime_https_001/HOST_PROFILE.json`
- 有限Host timing／7575 received JPEG bytes／6 frames／36.826598741s：HOST_FINITE_WINDOW_NOT_RF；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/rolling_runtime_https_001/HOST_METRICS.json`
- 正常空END，0 CRC evaluation／priming1：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/rolling_runtime_empty_001/EMPTY_QA_RECEIPT.json`
- 首張後stop；encoder／native已退出，非running-stop證據：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/rolling_runtime_stop_001/RUNTIME_RECEIPT.json`
- Running owners實際CLI stop，2 submitted／1 CRC／1 unconsumed：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/rolling_runtime_stop_pending_001/RUNTIME_RECEIPT.json`
- 明確finite mode多TB回歸，9 CRC／3 frame／3 onload：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/rolling_runtime_finite_001/RUNTIME_RECEIPT.json`
- 199／199 Host／network tests：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/HOST_NETWORK_TESTS_033.json`
- Rolling runtime最終來源／程序／歷史identity稽核：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ROLLING_RUNTIME_FINAL_AUDIT_001.json`
- Reference clock／reset／counter來源稽核：SOURCE_AUDITED_NOT_DEPLOYMENT_ATTESTATION；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/SEQUENCE_ABI_SOURCE_AUDIT_001.json`
- 初版XSim17情境，保留output初始值warning：PASS_SCOPED；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/sequence_abi_xsim_001/SEQUENCE_ABI_RECEIPT.json`
- Explicit initial／cold-state版XSim18情境：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/sequence_abi_xsim_002/SEQUENCE_ABI_RECEIPT.json`
- 現版XSim18情境／20 monitor frames／3 sealed kernels：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/sequence_abi_xsim_003/SEQUENCE_ABI_RECEIPT.json`
- Live PID startup-stop，未證明simulation time前進：PASS_STARTUP_ONLY；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/sequence_abi_stop_001/STOP_QA_RECEIPT.json`
- 第一個完整monitor frame後且PID live的CLI stop：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/sequence_abi_stop_002/STOP_QA_RECEIPT.json`
- 當前sealed版本第一個monitor frame後CLI stop：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/sequence_abi_stop_003/STOP_QA_RECEIPT.json`
- 219／219 Host與localhost network回歸：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/HOST_NETWORK_TESTS_036.json`
- Sequence最終source／kernel／terminal／historical稽核：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/SEQUENCE_ABI_FINAL_AUDIT_002.json`

未完成與限制：

- 有限Host service／HTTPS已接通；實體手機／平板的遠端可達性、CA trust與實際鏡頭尚未現場驗證。Chrome假裝置與單一leaf SPKI QA不等於裝置信任安裝
- 有界payload／產品barrier／rolling compact proof已接通，但長期RAM／storage／穩態live video未驗證。新6frames／7575 JPEG bytes／36.826598741s含首張暖機，與舊不同資料不作公平效能比較；完整power-loss資格未驗證
- RuntimeCoordinator／native仍最多12 TB（static14 measured）／25ms；ISQ1僅隔離TX observation，尚未接C++ native／實際register address map與instance binding。沒有continuous RF資格；Camera spool256／64MiB及onload1024與有限compact export預算維持
- 原單TB runtime6 decoded／5 onload的frame16確切未顯示原因仍UNKNOWN，不能由新service6／6或callback修正追溯宣告根因已修復
- MATLAB process／profile重用，不代表nrDLSCH／nrDLSCHDecoder跨TB物件重用；需先量測再保留DSP等價回歸
- Native只有literal loopback entry；physical Board Lease／本次RF授權／BOOT-session-recovery／NIC-MTU／E1-readback gates待實作驗證
- 多框RTL／FIFO／RFDC／CDC／routed timing未合格，wire無RF sample ticks／sequence／sync-CFO-CPE-NCO epoch；data-aided mapping／phase coherence／leakage-range校準／OTA video／fan RD與實測RF metrics未驗收
- Saved rolling退休產品明示不可用；Runtime僅在原≤12 TB範圍保留compact raw／TB／DMRS／JPEG，channel MAT退休後不可用。未提供長期完整prefix archive或跨slot power-loss resume。72-job舊測試缺完整同Host window，rate為METHOD_NOT_COVERED；採樣hot files／bytes不是長期peak資格
- ISQ1只有RF-clock取樣的TX soft-reset epoch及fabric cycles；reset須被有效clock edge觀察，停鐘期間完整reset可能不可見。instance nonce不是BOOT identity；未接RX grid／packet sequence、drop／overflow、RF sample ticks與sync/CFO/CPE/NCO phase epoch，整合CDC／routed timing待做。XSim20 frames只有握手事件，非I/Q datapath

下一個安全動作：先讀SEQUENCE_ABI與SEQUENCE_ABI_FINAL_AUDIT_002。建立隔離C++ frozen-bank reader／SequenceGuard，跨XSim匯出banks核對；對每word read失敗、wrong/stale cookie、request／response timeout、release失敗與fault優先做有限deadline／first-error測試。再定義RX grid／datagram／phase metadata與整合CDC／timing；實際address map／instance binding／physical authority未合格前不接板卡、不放寬原native12TB／25ms gate。

硬體：本輪沒有新 RF、BOOT 部署、板卡命令或接線變更。當前實體板卡狀態 UNKNOWN；歷史 session 不等於當前資格。
11/11 已完成 47-chunk campaigns、11/12 `_001`～`_004` single JPEG claims 不重跑、不繼承授權。
新 RF 需要本次有界授權、lease、BOOT/session/recovery 與 P3 完成／fault 契約。

本輪追蹤程序：0。詳細身份／SHA／Git dirty list 見 CHECKPOINT.json。

暫停：停止展開新工作，使用 `scripts/helix-isac pause` 保存；無法確認的操作標記 INTERRUPTED_OR_UNKNOWN。
後續對話只須說「讀取 `HELIX_REALTIME_SISO_ISAC/docs/HANDOFF_CURRENT.md` 並繼續」。
