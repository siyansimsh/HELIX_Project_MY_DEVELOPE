# 11/30 Host 上板準備候選 001 · Codex／Claude 共用交接

2026-11-29。狀態 READY_FOR_OPERATOR_REVIEW、NOT_DEPLOYED、RF_NOT_VALIDATED。本輪授權是 Host 開發與離線驗證。最終凍結待使用者決定。操作入口見 [Quick Start](../runbooks/lab_nov30/QUICK_START.md) 與 [完整清單](../runbooks/lab_nov30/COMBINED.md)。交付副本位於 `results/lab_readiness_20261129_001/kit/`。該根下的 `READINESS.json`、`KIT.sha256`、`validation_002/RESULT.json`、`validation_002/source_pins.json` 共同定位本版來源與收據；實際現場結果須另開根。

## 版本與工程差異

整板分支 feature/20261113-realtime-siso-isac @ 4dfe414fa4cc086c56535bbdf895a8e3ca7aaf46；A1 的獨立 worktree `/home/lab609/HELIX_a1_firmware_wt` @ 071927a6b9fa9e3c194ee0f84b45188f1096ace9。ELF 建置自 4b708dca683d6882bd199cdea7c4cdfaf424bfe5。封裝及 build flags 分別見 `/home/lab609/HELIX_fw/boot/a1_stage1_002/BOOT_MANIFEST.json`、`/home/lab609/HELIX_fw/logs/build_stage1_001.log`。既有兩份 lab checklist 與舊兩支 probe 全部保留。

|新來源，以子專案為根|替代的舊行為與此次驗收|
|---|---|
|lab/nov30/protocol.py|Host probe LF-only、自由文字 → 固定命令、型別、參數分母、明確 NUL、精確 4-byte LE reply。|
|lab/nov30/probe.py|舊 read/rx/arm 輸出訊息後繼續 → 單向關卡、每筆獨立目錄、雙埠驗來源與長度、durable ARM intent、一次發送、RX 原始資料與 pre/post CSR、三次擷取、600 秒負載與最多額外 4 秒收尾、tick、pause。|
|lab/nov30/images.py|逐映像檢查檔案或讀回檔。由操作員依 A/B vs A1 依賴做決定。|
|lab/nov30/uart_review.py|以 A1 banner 或原 app 的 LMK 為有身分的 app 標記，GPIO init 為終點。只有具名 FSBL handoff 才報其估計時間；缺標記或跨兩次開機不給合格時序。|
|lab/nov30/q3.py|新增 deterministic LBM packing、單 control datagram 的記憶體 mock、RX8 ADC 頻譜判讀。實體 TX BLOCKED。|
|tests/lab_nov30/{parser_fixture.c,sdk_fixture.cpp,parser_checks.py}|在記憶體中執行原 SDK serializer、原 A1 C parser 與 watchdog command bodies；BSP／owner／GPIO／MMIO／DMA 回覆替身。|
|tests/lab_nov30/{probe_checks.py,signal_checks.py,kit_checks.py,run_offline.py}|按案例保留命令、回覆、raw、輸出與預期；檢查 UDP adapter、文件命令參數與拒絕路徑，保存驗證來源 SHA。|
|runbooks/lab_nov30/{QUICK_START,COMBINED}.md|修正 SHA 分流、S1.6–11、三次獨立擷取、S0-1 證據歸因、NO_REPLY、reason 7/8、備份與還原。|

## 命令、ARM、RX

`../lib/cmd_manager.cpp:21` 的 sendCmd 傳送 message.size()，零參數案例是「名稱、空格、LF」。有參數的 SDK caller 名稱已帶空格，逐參數後又有空格，再加「空格、LF」。A1 的 `udp_driver.c:98` 到 `udp_dma_driver.c::recv(u8*,u16)` 用 64-byte 命令接收 buffer，沒有回傳實際字數，也沒有明確附上字串終止符。`cmd_parser.h` 定義 local buffer 128；`cmd_parser.c:166` 只用空格切第一個 token；`cmdParseArg` 使用空白、逗號、tab、CR/LF 與 base-0 整數轉換，某些錯誤輸入仍會 dispatch。Host 對外只建構合法參數。SDK payload 不含 NUL；新 Host 逐 byte 保留 SDK prefix 並傳送自己的 NUL，總長 ≤64。`sendUDPcmd` 透過一個 u32 的記憶體表示送 4 bytes。新 Host 驗完整來源 IP/port 與恰好 4 bytes；發現過短、過長、失步就停。原命令函式的回傳值與 parser 回傳值並不直接表示 action 完成。

`validation_002/parser/dispatch.jsonl` 可見舊 `776441726d0a` → return 1、無 dispatch；SDK `776441726d200a` 在有外部 NUL 的 fixture 可 dispatch；新 `776441726d200a00` 即使後接非零舊資料仍到 `a1_cmd_wdArm`，並記錄 sendUDPcmd(0)。編譯用了該 ELF 的 `-DA1_TEST_COMMANDS`，原 A1 檔逐 byte 比對 ELF build commit；以 GCC 原生 Host 連結硬體替身。UART printf 格式與 handler pointer 等原始碼編譯警告保留於 build.log。這一層沒有執行 A53 ELF、GIC、FreeRTOS 或實體 DMA。

依 `a1_wd_owner.c::a1_wd_arm/a1_wd_service`、`a1_cmd.c`，pre 必須 ID、version、status、faults、startup、owner state、fatal 與 timeout 全通。Startup 精確集合容許 F2 bit5；pre 低位必須 01／21，post 07／0F／27／2F。ARM 前先排他建立並同步一個 per-boot intent；同一 session 的後續發送被拒。ACK 不明保存 OUTCOME_UNKNOWN，ACK 非零直接失敗。ACK=0 之後核實控制層與 owner 都已見第一個 heartbeat。wdStat 17 僅為 A1 build 常數。S1.11 的 150 ms 前須有同一 boot 的 60 ms PASS；NO_REPLY 與 UART reason 分別記錄。

UDP 分包依 SDK 8192-byte MSS，RX8=8×8192；7.2x=11×8192+7328。每個交易記 UUID、分母、ACK、每包長度與 SHA、整體 raw、時間、post/read 錯誤。已排隊的非預期控制或資料、錯來源、錯長度、reset-history bit 改變均拒絕。Legacy wire 沒有 on-wire acquisition ID／每包序號；UUID 是 Host 證據身分，無法藉此直接證明每筆 RF 資料的來源或排除等長片段替換。獨占排程和逐筆停止仍必要。

## Q3 的物理邊界與使用者決定

1. A1 `tx_driver.c::loadSSB/loadLBM` 用 `nSamples` 作 **bytes**，%16=0、FIFO_SIZE=262144。UDP DMA 的 len 是 u16，65536 已超出可表示範圍。TX DMA 是單一 SimpleTransfer；BSP `xparameters.h:133` 的 TX DMA length width=14，普通單次上限 16383 bytes。這些是不同邊界。SDK `udp_transport.cpp:111` 每包至多 8192，`streamer.cpp:135` 命令及 payload 都走 control socket。此 Host fixture 限一個 ≤8192、32-byte 整向量，實際 4096 bytes。複數元素以 signed LE int16 的 I7…0 Q7…0 儲存；SDK `radio_control.cpp:116,412` 另有由 int16 元素數算出的 LBM profile 設定，此候選沒有改寫它。
2. A1 檢查 RUNNING、正確 startup tag、armed、first HB、無 fault 才接受 TX 指令；拒絕回 3。第一個 16 只代表准入，尚未 recvUDP；無第二個成功 ACK。UDP RX 失敗通常是正的 XST_FAILURE，而 `loadSSB` 只測 <0；不能推斷 DDR 收到正確 payload。`tx_dma_driver.c:18` 的 busy 逾時亦可 break 後回成功。loadLBM 在程序內關 START/LOOP、reset、DMA 載入後開 LOOPBACK 並拉高 START；handler 本身可改變發射路徑。`triggerTX` 是另一個 Stream Manager byte count/8 與 bit30 動作，不能補作 payload-complete ACK；沒有驗證過會限制這段 LBM 循環的實體截止／獨立停止。
3. `board/bd/design/design_1.bd:17682` 的 LBM 接 `txBuildGrid.ssbIn`，經 grid/OFDM、upsampling、TX owner；PFS permit 見同檔 17992、29228。TX split switch 影響選路。LBM 內的複數正弦進入 grid builder；頻域 RE 上的旋轉可轉成 IFFT 時域位移／脈衝形狀。它的 element index 不是 DAC 的時間軸。即使 RF center 4.900 GHz 以 3.93216 GS/s 摺回是 +967.84 MHz，仍需 sideband、實際 NCO、Nyquist zone、有效 PL 路徑與 RX 時脈；無法由此宣告物理 RX tone。RFDC 保存表的 DAC0／ADC2 設定分別為 +0.4／−0.4 GHz、×8／÷8；`main.c:45` 註解掉 NCO_init，冷啟 HWH／歷史 P3 無法證明本次工作頻率。RX8 也經 SSB pair→crossbar→combiner（BD 11733、11793），可受同步條件制約。
4. 合成序列 1024 complex、振幅 1024 counts、phase 0，fixture index clock 61.44 MHz、960 kHz，4096-byte SHA `1ce29b69c20f5504400ec43c21083176920d5823b0ff5d491a09f952dc8afb97`。RX8 依 `../matlab/analyze_rx8_pss_correlation.m:70,97` 的 LE I0 I1 Q0 Q1 與 BW_LOW 參考率。每次固定 65536 bytes，16384-point complex FFT，3.75 kHz/bin；扣複數平均值、periodic Hann／sum(window)，在預先指定的 ±1 bin 查 peak；取排除 DC 與主峰各 ±4 bins 後的中位數 power，以 1/(12N) 限定數值底限。要求非 DC 全域最高峰位於指定範圍，且 ≥20 dB。近 rail（|word|≥32752）即拒絕；FPGA／類比前端的較早 clipping 仍未知。此為單頻工程判準。未經確認的實體預期頻率為 null，mock ledger 的 load completion 與 RF 保持 UNKNOWN。
5. Q1 暫定 HFB_DAC_02 → HFB_ADC_02，需現場確認；Q2 TX 10 dB、RX 額外 0 dB；Q3 新短序列，先離線；Q4 預期頻點 ≥20 dB；Q5 原 DAC/VOP 設定，無天線、無放大器。確認接頭與實際輸入功率仍屬現場工作。S1.10 跳過，記 TX 未做。這個工作單元沒有新增隱藏的 live TX 路徑。

## 驗收與交接

正式 Host 執行使用 `/home/lab609/.venv/bin/python3 -IB`，收據 `validation_002/RESULT.json`。四組分母為 parser 26、probe 51、signal/UART 30、kit/CLI 59。逐案開 `probe/<case>/case.json` 可見 mock 實收命令，`wire.jsonl` 是 Host 邊界。壓力正常為 60/60，第二筆 timeout 是完成 1、失敗 1、未做 58；Ctrl-C 是完成 1、中斷 1、未做 58。另有 60/60 RX 但最後讀得 fatal 的整段 FAIL 反例。物理層尚無驗收。舊版 CLI 無索引 wd-stat 的 argparse 問題留下 `CLI_DEFAULT_001_FAILED.log`；已在 kit 回歸檢查。先前開發收據從未改判。

下一步由操作者審查 `READINESS.json` 與 Quick Start；決定凍結後依 G1–G9 授權。若要重現這組 Host 測試，只在另一次授權下從子專案執行 `/home/lab609/.venv/bin/python3 -IB tests/lab_nov30/run_offline.py <全新目錄>`。既有 run、RF claims、checkpoint 與 BOOT 保留。正式狀態更新建議為「Host 候選 001 經離線驗證；Stage 0b 未上板；Stage 1 未執行；Q3 BLOCKED；等待使用者凍結」。待批准才核對 CLI、source pins、generation，交由正式 checkpoint 交易產生狀態檔。不要用 resume-check/status 代替唯讀查核。

Git 白名單見 `results/lab_readiness_20261129_001/COMMIT_WHITELIST.txt`，含上表來源、本文與兩份追加索引。結果只在本機，另備份須由使用者決定；本輪無 Git 提交。
