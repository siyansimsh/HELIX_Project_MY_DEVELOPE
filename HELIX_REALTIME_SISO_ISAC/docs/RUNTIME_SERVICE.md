# 可操作的有限 Host Camera service

`RuntimeCoordinator` 已從 QA script 抽出，接上 CLI、既有 HTTPS／token Camera API、canonical encoder、native dynamic jobs、decoder 與獨立 Dashboard。瀏覽器不是 coordinator 的 child dependency，服務沒有瀏覽器也能啟動、等待輸入、正常結束或停止。

目前唯一 adapter 是 `SYNTHETIC_UDP_LOOPBACK`。HTTP(S) 可供 Camera／viewer 連入；native control/data 仍硬編碼到127.0.0.1。沒有 physical RF 入口、BOOT attestation 或 RF authorization；實體手機、conducted／OTA及實測RD未完成。操作見 [RUNTIME_HOST_SERVICE.md](../runbooks/RUNTIME_HOST_SERVICE.md)。

## 唯一協調實作

- `backend/runtime_coordinator.py::RuntimeCoordinator`：擁有 encoder、decoder、native process、synthetic peer、Dashboard 與合作式 stop watcher；延續原 immutable session／transaction chain／END／credits／final capture reconciliation。
- `cli.py::start_runtime/serve_runtime`：啟動獨立 coordinator process，先登記 PID identity，再發佈 config-bound `LAUNCH_ADMITTED.json`；child 未看到正確 enrollment 不啟動 workers。啟動前的 profile／binary／TLS／容量檢查不建立 listener 或輸出。
- `capture/synthetic_peer.py`：原 `tests/native_udp_emulator.py` 的唯一 protocol peer 本文移入套件；舊 test module 僅 re-export，digital model 沒有重寫。原始本文與新增模組逐 byte 相同，最終稽核另核對。
- `scripts/test-runtime-camera`：改為對同一 coordinator 加 QA callbacks，負責合成 canvas／Chrome 與測試操作，不再維護第二套資料迴圈。

共用 MATLAB／lib／include／RTL 沒有修改；native binary沿用 `runtime_native_build_001`，SHA `84176d9ff8fb3c009ab8afe83f021376d706af01cfa1b7b040572ab8169dd663`，沒有 rebuild／reflash。原 P3 25ms gate 不變。每個 run 的 `SOURCE_ARCHIVE.json`、`EXECUTED_COORDINATOR.py` 與 upstream build／worker descriptors識別實際執行版本；之後的 checkout／commit不能取代它們。

## 生命週期與結果

| 狀態 | 含義 |
|---|---|
| CLI `STARTING` | supervisor已登記，workers仍初始化；只是呼叫端觀察窗結束，不能因此重啟或重用root |
| `ENCODER_PREPARING`／`ENCODER_STARTING`／`DECODER_STARTING`／`NATIVE_STARTING` | SESSION保存實際啟動階段；沒有Camera payload預綁 |
| `READY`／`RUNNING` | encoder、decoder、native均READY後才啟動HTTP服務；Camera HTTP upload開始產生內容 |
| `DRAINING` | frame／TB預算或idle觸發END，不再取Camera pending做TX，消費已admission jobs |
| `MONITORING` | native／encoder／decoder已正常收尾，頁面繼續監看；preview可繼續upload，RX轉STALE／WAITING，回覆明示TX INPUT CLOSED |
| SESSION `STOPPED` | 程序與資源已收尾；`result`另列PASS、display skips、COMPLETE_NO_INPUTS、STOPPED_BY_REQUEST或FAILED，不把operational stop當PHY驗收 |
| `INTERRUPTED_OR_UNKNOWN` | process、cleanup或控制證據不足；保留原root與診斷，不force-kill或自動開始新run |

`--duration` 是READY以後的有界活動／監看時間，5..240秒且不短於idle；`--idle`為5..60秒。初始化不計入這個活動窗，但MATLAB READY／IPC與native本身仍有有限deadline。`--wait-ready 0`立即回STARTING；指定正值最多觀察180秒，觀察逾時不會重新啟動服務。

容量仍最多12 frame slots／12 TB，native window2、decoder in-flight2、encoder一張in-flight、三個fanout queue各2。超額整張拒絕；Camera pending2／256張／64MiB JPEG上限保留。這不是無限RF串流或counter wrap合格；尚無自動session rollover。

獨立rolling decoder元件已以單process完成72 Saved RF jobs及有界slot退休，但尚未接進本RuntimeCoordinator。它不擴大此入口的12 TB容量，也不能把歷史raw重解碼當成Camera／RF連續acquisition，見 [ROLLING_DECODER.md](ROLLING_DECODER.md)。

分階段計時、encoder非阻塞drain與五秒狀態snapshot節奏見 [HOST_PERFORMANCE.md](HOST_PERFORMANCE.md)。HTTP狀態取記憶體中的當前值，CLI磁碟snapshot可能落後一個保存週期及I/O時間；phase transitions／stop及來源、交易證據仍立即durable。

Camera／encoder／decoder現使用有界payload保存：最多4個短期file workers，所有payload file與directory barrier完成後才發布原FRAME／ADMIT／JOB，MATLAB產品另在ACK前同步。故障／中斷只保留未admission檔案，不自動重播；契約與power-loss限制見 [DURABLE_IPC.md](DURABLE_IPC.md)。

正常空輸入END會讓encoder與decoder都以0 accepted／0 CRC evaluation正常退出，native只有priming1／measured0；不產生REPLAY_MANIFEST或影格PASS。這與使用者停止、timeout_no_data、完整grid CRC failure分開。

## Stop／pause／恢復

舊CLI會在持admission lock時等待workers退出；runtime啟動也需要此lock，可能形成等待迴圈。現在只在鎖內寫STOP_ALL／ABORT／STOP_REQUEST，釋放後最多等待45秒；新owner的admission在同鎖內重新核對操作起始epoch。stop發生於preflight期間時，連supervisor的Popen也會被拒絕。QA建置也沿用整個操作的起始epoch。

coordinator的獨立watcher在startup或blocking READY等待期間可送ABORT；signal、CLI及本機control-role HTTP stop都走合作式收尾。native先在peer仍存在時cleanup，之後才關peer；錯誤與cleanup不足保持FAILED／UNKNOWN。

`pause`在確認停止後保存PAUSED，恢復先resume-check，再用**新root／新session**明確start-runtime。不能把已消耗claim、舊Camera spool、decoder jobs、RF authority搬到新session。`test-runtime-lifecycle`只測專案的pause/resume，不會呼叫goal pause；測試結束恢復ACTIVE。

Detached supervisor無法證明自己的OS退出；Host origin context的CLI在PID已消失／被重用且SESSION終止後，保存matching terminal witness。其returncode可能N/A，不能捏造0。MATLAB／native／Chrome child的wait/poll則保存實際exit code。restricted PID namespace看不到Host PID仍是UNKNOWN，需origin context核對；不能以本地/proc缺PID代替終止證據。

## HTTPS與實際頁面驗證

`coordinator_https_001`使用正式頁面的pair、getUserMedia、capture、JPEG toBlob及HTTP upload。Chrome以明示fake media device取得160×90／2fps來源；不是另一支JS直接POST fixture，也沒有手動給RX面板圖檔。收到的6個JPEG與各自admitted Camera payload一致，onload綁同批次raw／CRC／TB／frame。

這是Chrome假裝置，不是實體攝影機。測試profile只為指定leaf的SPKI設allowlist，沒有全域忽略憑證錯誤、安裝系統CA或裝置trust；另以Python SSL實際驗證CA／SAN／served leaf，並確認未信任CA時拒絕。測試方法依據 [Chromium certificate verifier](https://chromium.googlesource.com/chromium/src/+/bff9ec6/services/network/ignore_errors_cert_verifier.h) 與 [media test switches](https://chromium.googlesource.com/chromium/src/+/master/content/public/common/content_switches.cc)；它不能證明手機trust或getUserMedia現場可用。

本輪讀到Host動態LAN IP為192.168.50.227。測試client目的地只有127.0.0.1與Host自身192.168.50.227，驗證listen／Host allowlist／SAN與角色；listener綁0.0.0.0，不是另一台裝置或Wi-Fi路徑驗收。沒有對板卡IP發任何命令。SAN／allowed-host需隨實際IP更新，不從歷史檔名推定。

HTTPS listener改為延後到有16個slot／5秒timeout的handler做handshake。程式稽核指出舊handshake可能發生在worker timeout之前；新測試讓一個TCP client不送ClientHello，另一個HTTPS request仍在0.003883秒完成。這個數字是新實作的測量，沒有宣稱已測得舊版延遲。

## 顯示證據與並發

一般事件環形緩衝區仍為256筆；獨立的onload ledger最多1024筆，與既有display-client budget一致。後續Camera preview事件不再擠掉已回報的onload；verifier用最後frame的available Host timestamp核對後續Camera事件。舊收據保留fallback讀法。

每個HTTP display request現在取自己的`Pipeline.browser_display()`回傳event。舊callback在response送完後讀全域最後event，並發時可能錯綁另一個client。以兩個response的barrier強制交錯，回歸確認A／B仍各自綁自己的event。這不構成前一輪frame16無onload的根因證明；那筆歷史6 decoded／5 onload的UNKNOWN與原收據保留。

## 實際收據

以下路徑相對`results/`，SHA／bytes見[EXPERIMENT_INDEX.md](EXPERIMENT_INDEX.md)。

| 證據 | 結果 |
|---|---|
| `coordinator_empty_001/RUNTIME_RECEIPT.json` | COMPLETE_NO_INPUTS；encoder／decoder 0jobs／0CRC evaluation，native priming1／measured0，無REPLAY_MANIFEST |
| `coordinator_https_001/HTTPS_ACCESS_TESTS.json` | 11/11本機CA／SAN／leaf、未信任CA拒絕、角色、Origin／Host、無RF route、Host LAN address、本機control gate、TLS併發檢查通過 |
| `coordinator_https_001/GETUSERMEDIA_DEVICE.json` | fake_device_0、160×90、frameRate2、secure context；physical_camera=false |
| `coordinator_https_001/SERVICE_DISPLAY_TRACE.json` | PASS；6 CRC／6完整frame／6 onload，wire IDs `1,10,18,23,33,39`；第一張顯示先於最後capture，最後RX後16次保存的Camera ingress |
| `coordinator_https_001/SERVICE_QA_RECEIPT.json` | PASS；實際CLI start/status、本機HTTP stop accepted與CLI exit確認；沒有trust安裝／實體手機／RF資格 |
| `coordinator_lifecycle_001/LIFECYCLE_RECEIPT.json` | PASS；啟動中pause、PAUSED resume-check、fresh root/session恢復、READY停止；所有data jobs為0 |
| `COORDINATOR_MULTITB_DISPLAY_TRACE_001.json` | 共用coordinator經原QA入口：9 CRC／3frame／3 onload，沒有第二套資料controller |
| `coordinator_fault_001/RUNTIME_RECEIPT.json` | 預期FAILED，保留指定controller故障；0 submitted／validated，native正常cleanup／RX disabled，所有child有matching terminal witness |
| `HOST_NETWORK_TESTS_029.json` | 148/148 Host／network PASS；含preflight stop拒絕Popen、display retention、並發request identity及大JPEG整張budget拒絕 |
| `COORDINATOR_FINAL_AUDIT_001.json` | registry152 rows均terminal；另核對本輪4個supervisor／18個child witnesses、6組source archives，80個shared hashes與6歷史descriptors未變 |

Camera queue在HTTPS run為76 accepted = 6 consumed + 68 replaced before TX + 2 pending；輸入sealed後仍有preview uploads，沒有增加native TX。`COORDINATOR_HTTPS_HOST_METRICS_001.json`記錄7,251個received JPEG bytes／6frames／6 CRC grids，Host處理窗35.729517353秒，約1,623.53bit/s與0.16793 decoded frame/s。分母從第一筆admitted FRAME receipt的Host timestamp到最後驗證，含canonical暖機、不含process startup，不能當穩態／RF goodput或實體camera fps。

輸入尺寸回歸另發現合法大JPEG可能先撞到canonical helper的64-TB上限而變成worker分類錯誤。runtime現在先按剩餘session TB容量整張拒絕，再驗證可admission payload；實際640×360 noise JPEG經CameraIngress產生超過64 TB的unit確認0 submitted／0 staged JOB，不將容量拒絕計成CRC failure。這是Host admission測試，沒有啟動新native或RF。

接續需剖析Host source validation、encoder／decoder／DMRS／保存各階段，補長期有界spool／身份管理與效能，再研究跨TB DSP重用及超過12／14筆限制所需的counter／RTL／timing契約。RX wire仍無RF sample ticks／sequence／phase epoch；實測RD、conducted／OTA與最終教授RF demo均未完成。新RF、部署與接線仍需當次明確授權。
