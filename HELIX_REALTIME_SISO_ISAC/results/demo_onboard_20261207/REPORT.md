# P3PDUA conducted demo 實機分析｜2026-12-07

**同一次冷開機，三場 demo 經 RF 成功傳回 32 張 JPEG（CRC 32/32，重組 JPEG 與輸入逐 byte 相同），發布 56 張原始 Range–Doppler 圖，56/56 的全圖峰值在 0 Hz。** 每個已發布感測 burst 都用專案既有的 `check_agc_polarity` 從 raw 重算。896 個有時戳配對的窗中，對 w1 反相與窗內反相各為 0。連續供圖的場次 (c) 每發布一張新 JPEG 加一張 RD，暖態平均 **4.717 s**，同口徑 localhost 為 **1.007 s**。最大的兩項落差是通訊解碼與 JPEG 處理，以及感測擷取內的檔案同步。[驗證總表](REVIEW.json) · [逐輪耗時](cycles.tsv) · [逐 burst 耗時](bursts.tsv)

## 實驗條件與單位

ZCU208、XM655，4.900 GHz，BW_LOW、30 kHz SCS、QPSK、LDPC 490/1024、TX/RX Split 7.2x。DAC → 10 dB → ADC 靜態傳導。BOOTSESSION 為 `P3PDUA_20261207_BOOT01`，BOOT `af817d3b…`，demo native `c2ed4d66…`，資格測試 Host `36e03ef1…`。輸入是 lab 主機 PIL 產生、透過 HTTP 投稿的 **160×90 測試 JPEG**，成功接收的 JPEG 為 1,647–2,490 bytes。送圖腳本在每次 HTTP 回覆後 sleep，設定一秒不代表精準的 1 Hz 來源。每個通訊 TB 使用 2 窗，解碼 w1；每個感測 burst 對同一份 frame101 播 16 窗。研究範圍為單一冷開機、有限 TDM、靜態通道；攝影機實拍、OTA 與動態目標另待實驗。[RFDC 與 PL 讀回](../tdm2_30_20261207_180847/native.log) · [卡片與 boot_gate](../p3_lab_20261207_P3PDUA_boot1/BOOT_GATE/BOOT_GATE.json) · [影像來源](../p3_lab_20261207_P3PDUA_boot1/cam_push.py)

## 三場結果與速率

| 場次 | 結束原因 | JPEG（CRC）／RD | 整場 wall s | 整場 JPEG fps／RD Hz | native session s | native 期間產出 JPEG fps／RD Hz |
|---|---|---:|---:|---:|---:|---:|
| (a) 2 輪 | GRID_LIMIT | 2/2／2 | 63.251 | 0.032／0.032 | 14.317 | 0.140／0.140 |
| (b) 30 輪、供圖提前結束 | INPUT_END | 6/6／30 | 106.872 | 0.056／0.281 | 71.867 | 0.083／0.417 |
| (c) 持續供圖 | SECONDS_LIMIT | 24/24／24 | 149.631 | 0.160／0.160 | 121.247 | 0.198／0.198 |

整場分母從 controller 啟動到終態，包含 MATLAB 啟閉、等待相機、回答授權等。native 分母取 `session_seconds`，包括初始化及收尾。(c) 的授權上限是 **120 s**；以此名義預算計是 0.200 fps／Hz。其授權時鐘啟動前另花 18.636 s，terminal 後至整場結束花 9.703 s。(a)、(b) 同兩項分別為 37.457／11.428 s、25.939／9.018 s。這些前置時間缺少單獨的操作員答題時戳。[場 (a)](../tdm2_20261207_175642/TDM_RECEIPT.json) · [場 (b)](../tdm2_30_20261207_180310/TDM_RECEIPT.json) · [場 (c)](../tdm2_30_20261207_180847/TDM_RECEIPT.json)

**暖態**沿用第二版報告的 JPEG 第 2 次發布至最後一次發布，固定「一張 JPEG＋一張 RD」。實機 (c) 共 22 個間隔，平均 4.717 s（**0.212 fps、0.212 Hz**），p50 4.669 s，p95 5.175 s；shim 共 28 個，平均 1.007 s（0.993 fps、0.993 Hz），p95 1.189 s。(b) 前六輪有通訊，後 24 輪都是 SENSE 加一個 NO_INPUT_HOLD，後者平均 **1.552 s／輪，0.644 RD Hz**，p95 1.792 s。這也解釋了為何不能把 (b) 的 30 張 RD 當成 30 次相機更新。[發布紀錄](../tdm2_30_20261207_180310/PUBLICATIONS.json) · [同口徑 shim](../demo_prep_002/TIMING.json)

## 每輪的 3.710 秒差額花在哪裡

下表是暖態每輪平均毫秒，列與列互斥。發布時刻取 `PUBLICATIONS.published_ns`（更新 LATEST 之後），整輪包含前一張 JPEG 發布到下一張 JPEG 發布的全部時間；最後一列是尚未被前面計時器覆蓋的區間。所有計算與單筆資料附於 [bursts.tsv](bursts.tsv)、[cycles.tsv](cycles.tsv)、[封包時間及身分](wire.tsv) 和 [統計 JSON](timing_and_identity.json)。

| 一張 JPEG＋一張 RD | Shim ms | 實機 (c) ms | 差額 ms |
|---|---:|---:|---:|
| SENSE native 擷取 | 137 | 1,192 | +1,055 |
| COMM native 擷取 | 25 | 255 | +230 |
| 相機取件、編碼、驗證 | 178 | 617 | +439 |
| 通訊來源綁定、decoder、CRC、JPEG 產品 | 442 | 1,634 | +1,192 |
| RD 計算、驗證與產品寫出 | 48 | 123 | +75 |
| 兩次 event 與 LATEST 發布 | 26 | 287 | +261 |
| 兩次 capture_end 至 Python 取到收據 | 9 | 102 | +93 |
| 其餘輪內排程與交接空檔 | 141 | 507 | +366 |
| **合計（四捨五入前相加）** | **1,007** | **4,717** | **+3,710** |

![暖態等邊界比較](warm_cycle.png)

**擷取內部。** 下表細項有包含關係，不跨列相加。PCAP 的 DONE 驗收區間取最後一次 POP 後的 status 請求至對應 DONE32 回覆；88 個完成的 burst 都只進行一次完成輪詢。它量到 Host 何時確認數字，DAC 內部完成的絕對時刻無法由此取得。每個 raw 的收包、寫檔本身與終態讀取合併計時；另用相鄰 receive call 的間隔估計 raw 寫入＋記帳時間，這個子項不包含最後一份 raw，也不是獨立的 write syscall 量測。[drain 實作](../../src/helix_isac/capture/p3/drain.hpp) · [DONE32 判決](../../src/helix_isac/capture/p3/burst_guard.inc)

| 每 burst 暖態平均 ms | 實機 SENSE／COMM | Shim SENSE／COMM |
|---|---:|---:|
| 建目錄、基線及配置，至 TX 命令起點 | 105.65／104.42 | 12.67／8.15 |
| 送 trigger／drain 並等 READY | 0.21／0.38 | 0.20／0.06 |
| Host upload | 0.107／0.058 | 0.057／0.053 |
| PCAP 首末上傳 UDP | 0.081／0.100 | — |
| PCAP 首末 RX 資料包 | 7.995／0.911 | — |
| Host 收完、逐份寫 raw、收 drain 終態 | 9.65／1.80 | 24.29／3.15 |
| 上項內相鄰收包呼叫間隙合計 | 1.87／0.11 | 1.47／0.10 |
| **raw 檔案群同步** | **541.33／64.04** | **49.54／6.42** |
| stamp 讀取、POP 與 raw SHA 驗證 | 28.69／1.16 | 6.61／0.66 |
| 上項內單算 POP 命令送出之總和 | 0.054／0.007 | 0.070／0.011 |
| PCAP 完成狀態至首次 DONE32 回覆 | 2.007／0.083 | — |
| PCAP 最後 FIFO 空回覆至 disableRX 命令 | **503.54／82.51** | — |

SENSE 的 16 窗在約 8 ms 已到網卡，接下來光是 raw 群同步就花 **541 ms**。FIFO 已驗空到 disableRX 之間另有 **504 ms**，原始碼顯示這段會產生 16 份 Grid 描述、逐檔同步再同步目錄。這給出 Grid 持久化路徑的區間上界，沒有為每個系統呼叫單獨計時。Shim 的整個 SENSE capture 在扣除已計項目後只剩 43.84 ms，實機有 506.80 ms。累計相鄰 capture 邊界，(c) 暖態 COMM 結束到下個 SENSE 開始平均 2.039 s，SENSE 結束到 COMM 開始 1.246 s；這兩個間隔**包含**上表的產品、發布、編碼等時間。每份 BURST 重複列出的 `preflight_ms` 是 session 級初始化值，逐輪加總會高估成本。[逐檔同步實作](../../src/helix_isac/capture/p3/tdm_files.hpp) · [FIFO 驗證後的 Grid 發布](../../src/helix_isac/capture/p3/burst.hpp#L103) · [native 交接順序](../../src/helix_isac/capture/p3/tdm_session.hpp#L66)

**MATLAB 與發布。** (c) 暖態編碼外層 617 ms，worker 的 canonical encode 平均只有 **21.7 ms**（shim 20.3 ms）。通訊產品 1,634 ms，內含 decoder job 到驗證完成平均 **818 ms**（shim 258 ms）；兩者均含 Host 工作。rolling slots 保存的最後兩個 MATLAB job 本體各 **136／130 ms**，其中通道估計／等化／PTRS 約 101／93 ms、高階 LDPC 約 8.5／7.7 ms。其餘 22 個 job 的純 MATLAB 細分已隨 slot 輪替，無法從最後兩個值填回整場。Python 綁定、raw 複核、IPC、狀態快照、持久化與 JPEG 輸出串行；每個 event 與 LATEST 又各寫一次 atomic JSON。記錄能定位到這些階段，缺少當時 iostat、排程 trace 和每個 fsync 的歷時，無法把差額歸給某個磁碟程序、CPU 負載或畫面渲染。首次工作另有暖機成本，(c) 第一個 encode 約 5.02 s，shim 的第一個也是約 5.05 s。[decoder 保留的 job 計時](../tdm2_30_20261207_180847/decoder/jobs/SLOT_01/analysis/split7_2x/PERSISTENT_EVENTS.json) · [encoder](../tdm2_30_20261207_180847/encoder/ENCODE_RECEIPT.json) · [Host 發布路徑](../demo_prep_002/demo.py#L130) · [atomic 檔案與目錄同步](../../src/helix_isac/storage.py#L61)

## TX、DONE32、RX、RD 與極性

用各 run 的 `LOW_TIME_OBSERVER.csv.meta.json` 兩端 monotonic／realtime anchors 限定同一份 PCAP 內的 session，各段只有一次 initPlatform；依 triggerTX／READY／完整上傳／drain terminal／disableRX 的次序分組。再核對 on-wire 完整 SHA、每一份 12 個 UDP 片段的內容與 raw，以及每一筆已發布 Grid 的 stamp、seq、tick、lost。身分取自位元組與交易，沒有用最接近的時間猜配對。PCAP 時差在同一捕獲時鐘內計算，Host 階段用 monotonic；不拿兩種時鐘估 DAC 延遲。[稽核程式](audit.py) · [封包明細](wire.tsv)

| 場 | 線上 SENSE／COMM 上傳 | 收到並逐 byte 核對的 raw | 完成且核對 DONE32 的 burst | 最後已驗 DONE32 | 原始 RD 峰值 |
|---|---:|---:|---:|---:|---:|
| (a) | 2／2 | 36 | 4/4 | 36 | 2/2 在 0 Hz |
| (b) | 30／6 | 492 | 36/36 | 492 | 30/30 在 0 Hz |
| (c) | 25／24 | 448 | 48/49 | 432 | 24/24 在 0 Hz |

三場 **57 筆 SENSE** 線上 payload 的 SHA 都是 frame101 `1ad8311218a3e8c30b6138b7d371e2b2e12d48ff130a6a088a7b087e08afa5a2`；**32 筆 COMM 有 32 個不同 SHA**，每筆等於當次 encoder 收據指定的 waveform／chunk。88 個已完成 burst 的 DONE32 從各場基線 0 連續累加，SENSE 一次 +16、COMM 一次 +2。32 個通訊 TB 的 RX SHA、輸入 TB SHA、重組 JPEG 與原輸入一致。所有 56 個感測產品均關閉 Host 極性校正，另從已核 SHA 的原始 dB 陣列搜尋二維峰值，得到 56/56 在零 Doppler。[逐筆 TX SHA 與 DONE32](wire.tsv) · [原始 RD 及來源範例](../tdm2_30_20261207_180847/maps/SENSE_0047/POLARITY.json)

**(c) 最後一筆要單列。** Burst 49 上傳完成時距 deadline 約 9.75 ms。線上確有 frame101、16 份 raw 和成功終態 `0xD4D00010`。之後直接進 cleanup，0 次 stamp POP，也沒有後續 DONE32 讀回。授權記帳 448，最後已驗 DONE32 432。對 Burst 49 實際呼叫 checker，得到 `0 Grid receipts, expected 16`；未發布第 25 張 RD。另對原始封包順序的 16 個 raw 用同樣的 tap 與 symbol 算式檢查，未見反相，這個補充分析以舊翻轉案例與本場完整 burst 比對過；**正式配對、RF tick、最後 DONE32 增量仍為 UNKNOWN**。[checker 原始結果](polarity/c_49.json) · [raw-only 補充](tail_raw_only.json) · [該筆收包時序](../tdm2_30_20261207_180847/p3_run/Burst_49/transport/Packet_15_transport.json)

**修正前後可用於論文的對照。** 在相同 checker 下，12/03 的 P3PD BOOT02，A1 有 6/16 窗內翻轉。RDGUI 三個 burst 中，共 6/48 窗的靜態 tap 相對 w1 反相，7/48 窗發生窗內翻轉，兩類可能重疊；第三個 burst 的峰值為 +248.19 Hz。12/07 P3PDUA 的 boot_gate 為 PASS，w1–15 pilot SNR 中位數 **28.35 dB**；S5 為 64/64，三次 RDGUI 共 9 個 burst 均 16/16、原圖零 Doppler。S4、S5 與 RDGUI 的 11 段共 **224 窗**，兩種翻轉各 0。再加上 demo **56 段、896 窗**，合計 **1,120 個具有不同 raw SHA 的已配對感測窗**，兩種翻轉各 0。每個 burst 以自己的 w1 為相對相位參考。demo 的 840 個 w1–15 中，pilot SNR 中位 28.09 dB、最大絕對 tap 相差 0.40° 以內、最大全 grid EVM 5.27%。結論限定在這次良好冷開機的靜態 conducted 條件；跨開機效果及真實移動目標需獨立資料。[12/03 原始對照](../p3pd_boot_variation_001/REPORT.md) · [逐 burst checker 結果](polarity/index.json) · [12/07 測試身分](REVIEW.json)

## Host 改善順序與預估

1. **先壓低 raw／Grid 的同步成本。** 在同一檔案系統以每 burst 一份可索引的 raw 容器和一份 Grid 清單寫入，保留每窗 offset、長度、SHA 與原始順序，完成時間戳核對及資料同步後才原子發布。現有分析器需要 Packet/Grid 檔名時，提供相容 reader 或離線拆出原檔。暖態每輪 raw sync 合計 605 ms，另有驗空至 disableRX 的 586 ms。若原型把這兩個區間合計縮短 50–80%，模型得到 **3.76–4.12 s／輪（0.243–0.266 fps／Hz）**。後一區間是上界，應以同盤實測驗證。
2. **將解碼與跨程序交接拆開量，再合併持久化。** 在來源驗證、slot prepare／commit／ack、worker 計算、atomic file／directory sync 各自加單調計時；對可重建索引減少重寫，把下一張已接收 JPEG 的純計算放到目前感測等待期，限制同時寫盤的工作。若只重疊 encoder 外層的 50–100%，約 **4.10–4.41 s／輪**。另一個獨立情境是將 COMM 產品 1.634 s 與 shim 0.442 s 的差額收回一半，可省約 **0.596 s／輪**；這是交接優化目標，現有資料不足以保證。既有 shim 把三個階段同時寫同一磁碟反而約 2.21 s／輪，應先用保存 raw 對照，保留 CRC、SHA、stamp 驗證與終止順序。[舊平行對照](../demo_prep_002/REPORT.md)
3. **簡化產品發布。** 同一個完整 event 持久化一次，以輕量 LATEST 指向最新已完成的 event，確保重啟可重建、dashboard 仍看得到完整產品。兩次發布合計 287 ms；若改善 50–80%，單項約 **4.49–4.57 s／輪**。上列各項會競用磁碟，不將個別估值相加。先以同一張 JPEG 的發布到下一張發布驗收，再比較 p95 與 STOP／期限中止的收據完整性。[估算輸入](timing_and_identity.json) · [估算結果](REVIEW.json)

歷史 0.98 fps 推估只把舊 RF burst 的 guard 區間代入 shim，保留 shim 的其他 Host 成本。本次連原始記錄同步、decoder 交接、LATEST 發布都實測變慢，使該估計不適用於當晚。無須以更改 PL 或調整 RF 時序解釋這 3.710 s 差額。[舊估算方法](../demo_prep_002/timing.py)

## 操作性：相機何時開始送

(b) ingress 共接受 **34** 張，encoder 消費 6 張（ID 15、23、26、30、33、34），Host 在 TX 前丟 28 張。FIFO 只保留兩張。授權時鐘啟動前已收到 13 張，至少 11 張已被覆蓋；第一次 encode 前已收到 16 張，至少 14 張已被覆蓋。另 14 張在首次取件之後才被覆蓋。暖機與逐題授權的起點未各自記錄，不能把 28 張全歸因於回答問題。後 24 輪都有感測與 NO_INPUT_HOLD 事件。(c) 的 producer 持續送，109 張接受、83 張被替換、24 張消費、收尾仍留 2 張；持續供圖解決了輸入耗盡，但輸入速率仍超出消費速率。[場 (b) ingress](../tdm2_30_20261207_180310/ingress/RECEIPT.json) · [兩張佇列與取件實作](../../src/helix_isac/communication/camera.py#L76)

**建議保留授權前的相機預覽與 MATLAB 暖機，改在授權完成、deadline 建立後才讓 producer 開始正式送圖。** 目前 demo 先等一張 pending 才進問答，所以只把外部 producer 改成等授權，會讓 controller 仍等到 camera_wait；應把「預覽就緒」與「正式第一張」拆開。可讓 Host 發出本場 ready 訊號，producer 回第一張，等待僅限剩餘授權時間。首圖等候計入原 deadline；逾時、STOP 及四種上限沿用。做功能展示時保留兩張新鮮畫面；需要精確驗證 30 個不同檔時，讓檔案 producer 等 encoder 取走再送下一張。後者能避免主動丟圖，但 30 張在目前吞吐下未必能在 120 s 內完成。[相機與授權順序](../demo_prep_002/demo.py#L237) · [producer 行為](../p3_lab_20261207_P3PDUA_boot1/cam_push.py)

## 論文／簡報用圖說

**圖 1．4.900 GHz SISO ISAC 傳導展示。** 主機將 160×90 測試 JPEG 經 RF 回傳，接收端完成 CRC 與影像重組，感測時段使用已知 grid 產生未校正的 Range–Doppler 圖。下圖為場 (c) 最後發布的 COMM_0048、已接收影像 #098 及 SENSE_0047 的零 Doppler 峰。畫面由正式 dashboard 離線重播同一場實機產品取得；授權用量包含末筆未發布的感測 burst。畫面上的相對距離以峰值為零點。[截圖收據](dashboard_capture.json)

![實機收據的 dashboard 離線重播](dashboard_c.png)

**圖 2．Host 暖態週期成本。** 相同發布邊界下，實機平均 4.717 秒，localhost 平均 1.007 秒。圖中七項互斥，時間以整輪平均計；以 (c) 的 22 個暖態間隔計，相機與 RD 各更新 0.212 次／秒。[簡報用圖](warm_cycle.png)

本次只讀取歷史輸入並在本目錄產生分析、收據及截圖。重算入口依序為 `check_windows.py`、`audit.py`、`dashboard_capture.py`、`finalize.py` 與 `timing_figure.py`；截圖使用 127.0.0.1 的唯讀 viewer。
