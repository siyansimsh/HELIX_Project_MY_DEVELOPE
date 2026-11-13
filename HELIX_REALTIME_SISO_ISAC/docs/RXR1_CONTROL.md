# RXR1 symbolic register 與 durable session controller

RXR1 將 [RXS1 admission／status port](RXS1_SESSION_RECEIVER.md) 接到真正的 AXI4-Lite slave。`rxs1_register_candidate.sv` 包含 RXS1 session、producer 與 frame CDC；後續 [registered CDC](REGISTERED_CDC.md) 已修改候選的fault export，producer及資料ABI保持。Host `rxr1_control.py` 透過 read/write callback 發命令；現版 integration test 的 callback **實際驅動 XSim AXI BFM**，沒有用 callback register model 代替 DUT。

這仍是隔離候選。沒有實板 base address、SDK/MMIO backend、BoardLease、RF arm/reset 指令或 BOOT identity。RF nonce binding 與 reset 是 wrapper 外部 inputs；fixture 在初始 RF reset 時提供固定 nonce，不能當正式 initialization reuse。資料來源是三份既有 vendor-reference synthetic grids，沒有重跑 FFT、RF acquisition 或 CRC。完整 FFT→producer→CDC→UDP/IP/Ethernet serializer top 尚未接通。

## Symbolic 4KiB register window

| Offset | Access | 欄位 |
|---|---|---|
| `0x000`／`0x004` | R | RXR1 map ID `0x31525852`／version `0x00010000` |
| `0x008`／`0x00c` | R | live STATUS／sticky faults |
| `0x010/014` | W | command cookie LO／HI staging |
| `0x018/01c` | W | expected nonce LO／HI staging |
| `0x020/024` | W | prepared ticket cookie LO／HI staging |
| `0x028` | W | COMMAND |
| `0x02c` | R | six staging bits：cookie、nonce、ticket 各 LO／HI |
| `0x030` | W | CANCEL，full-strobe value1，不等待 mailbox ready |
| `0x040..07c` | R | 16-word frozen RXI1 context，需 INFO held |
| `0x100..17c` | R | 32-word frozen RXS1 bank，需 bank_valid |

STATUS bits0..6：frontend ready、bank_valid、any_fault、info_held、pending command、cancelled、underlying port ready。其他 bits 為0。`ready` 要求 underlying ready、沒有 pending／INFO／fault；不能用它推定 RF bound 或 BOOT 身份。

AW 與 W 可分別先到，各保存一次。B／R backpressure 時 payload 與 VALID 保持，最多各一個 pending response。Aligned 32-bit access；full WSTRB 執行，zero WSTRB 無副作用，其餘 partial strobes 回 SLVERR。未知／unaligned／未 held 的 bank 或 INFO read 回 SLVERR＋0，留下 fault。正常 reads 不清狀態。Protocol-only BFM 檢查不等於完整 AXI compliance qualification。

| COMMAND | 行為 |
|---|---|
| 1／2／3／4 | PREPARE／START／STOP／SNAPSHOT，沿用 RXS1 operations |
| 5 | matching held-bank RELEASE |
| 6／7 | INFO_LATCH／matching INFO_RELEASE |

1..4 要求六個 staging bits 全部寫入、非零且嚴格增加的64-bit cookie、非零 expected nonce。START ticket 非零；其他 operation 明確 stage ticket0。成功 issue 消耗全部 masks；B response 只代表 frontend 接收命令，仍須等 bank_valid。RELEASE 只 stage cookie LO／HI，須 matching last accepted cookie 與 held bank，沒有 fault 或 INFO；不可釋放其他 owner 的 bank。

INFO_LATCH 要求沒有既有 INFO、dirty staging 或 generation exhaustion，允許保存 fault 診斷；不授予健康資格。INFO_RELEASE 需 stage matching generation；fault 狀態不允許重新 stage／釋放 evidence。INFO bank 在 matching release 前不改寫。

| RXI1 words | 內容 |
|---|---|
| 0／1 | magic `0x31495852`／layout `0x00010010` |
| 2／3 | latch edge 的 STATUS／faults，STATUS 的 info_held 尚為0 |
| 4..5／6..7 | context generation／last accepted source-command cookie |
| 8..9／10..11 | held bank cookie（無 bank 為0）／AXI bus epoch |
| 12／13／14／15 | capabilities15／bank words32／last accepted source operation／reserved0 |

Fault bits：decode1、strobe2、stage4、command8、underlying port16、explicit cancel32、warm AXI reset64、counter exhaustion128。任何 frontend error 也會發出 retained cancel level；同一 issue edge 有 invalid AR 時阻擋 START。Cancel 不清 frozen bank、不 autoheal。

初始 AXI reset 清 channels／staging，首次 clock-observed low interval 得到 bus_epoch1。曾運作後的 reset 留 lifetime fault；即使完整 pulse 發生在 AXI 停鐘期間也由 async event latch 保留。這不等於 RF 立即停止：cancel 仍需 control/RF clocks 傳遞，physical pulse width／CDC／reset tree 尚未合格。沒有 clear-fault、rebind 或 RF-reset 命令。

## Host owner、durable barrier 與失敗

`RegisterOwner(exchange, sink)` 是單一 actor。Transport callback 收到 kind／symbolic offset／value／同一 absolute deadline，回 `Reply`；offset 是 software association，AXI B/R 本身不回傳 address。新 owner 先核對 map、零 staging、無 orphan bank／pending／INFO，latch 完整 RXI1，保存後 matching release。上次 operation 只有0或 STOP 才可乾淨 bootstrap；不收養 orphan PREPARE、RUN 或 snapshot。新的 PREPARE／START 仍各自必要，不從第一包猜 sequence。

每次 operation 有 intent → frozen observation → release → terminal。Sink 收到 record 及 raw prefix blobs，必須完成 durable 保存並回傳可核對 descriptor。讀取完整 bank、驗 schema／fault／identity、保存 raw words 與 mask 後才能 release；partial read、late、SLVERR、callback／sink failure 仍保存已讀 prefix，不補讀缺位。Terminal sink failure 不抹掉已完成的 frozen-bank barrier。

每個 owner 只保留最後一個 attempt，最多1024筆 transport rows、32個 bank words、16個 INFO words；每個 polling loop最多512次，亦可能先碰到整體 I/O budget。單次 operation 共用一個 deadline，不延長每個 poll。預設25ms；**XSim file bridge 明確使用5s callback deadline**，這是模擬 IPC，不是實測 SDK goodput／25ms transport qualification，原 native12TB／25ms gates 不變。Callback 必須自行執行 deadline，owner 無法搶先中斷 blocking callback。

First error 之後不再發普通 I/O，只嘗試一次獨立 bounded CANCEL。`FRONTEND_WRITE_ACCEPTED_RF_STOP_UNKNOWN` 僅表示 cancel write 的 B response 成功，不能宣告 RF 已停。Cancel transport 失敗／late 另記，不覆蓋 first error。Caught callback reentry 仍 poison 外層操作。

`SessionController` 做 PREPARE → 預開 UDP socket／overflow option → START → validated Binding → Receiver。事件經 caller 的 durable event sink 後才 ACK。STOP 使用實際 fenced bank；egress completion 不等於 Host drain，因此另有 `drain()` 與 caller 明示 collection deadline 後的 `finish()`。正常 STOP／新 PREPARE 可同 instance 恢復；fault 不 rearm。

Failure sink 保存 pending raw、partial payload、rejected prefix、last status、bounded wire log 與 cancel result，保持未 ACK prefix。Failure sink 自己失敗時保留原錯誤及 `failure_sink_error`，不宣稱已 durable 保存。重新 START 前清除舊 receiver reference，避免失敗 cleanup 只關舊 socket 而遺漏新 FD。Sink 的 storage retention、exclusive physical lease 與現有 rolling decoder／Dashboard 接線仍屬外層整合，不能由 callback descriptor 推定整個 pipeline 具有 power-loss 或無限 storage 資格。

## 實際 control／data integration

`scripts/test-rxr1-control --root results/<fresh-root>` 在子專案 results 下保存完整 source archive、vendor XPM／FIFO reference、工具、XSim kernels、PID terminal receipts、每份實際 AXI request/reply 與 durable barriers。路徑需全新；明確依賴已保存 `rx72_boundary_004` 三份 raw，不做 mock fallback。

File bridge 的 transient mailbox 使用 atomic rename，沒有逐 register fsync；真正 intent／frozen raw／terminal／event barrier 使用 atomic writes＋fsync。SV BFM 分開 AW/W、交錯先後及 B/R stalls。Actual producer/CDC 每 packet LAST handshake 後關檔；有界 relay 等一個 grid 的12包均關檔，再送127.0.0.1。**不保存 RTL packet spacing**，不作 NIC／RF airtime 或 continuous transport timing資格。

現版 `rxr1_control_005`：10個 protocol-only frontend cases；實際 Host 驅動 OPEN、兩個 PREPARE／START／STOP windows，first sequence1→3，重組3份 raw／36包／36540 accepted words，逐 byte 核對三份既有 reference。另開 owner 讀到 last-cookie6、再 PREPARE first4；停 RF clock 後 START cookie8 timeout，cancel write被接收，復鐘後 `ever_after_mark=0`／新增 accepted tokens0。最終 session faults24、frontend faults48 是此**刻意取消**留下的 fault；正常 window 的健康 banks 與 cancellation evidence 分開保存。新 acquisition／CRC evaluation 各0。

版本原位保留：001 是 fixture 階層 elaboration FAILED，未開始 SV cases；002 在 PREPARE 第28 word 後 file-bridge deadline，partial mask `0x0fffffff`；003 完整 bank 已保存但 release 後 deadline；004 OPEN／PREPARE／START 通過、輸出24包，Host 保存2個 PARTIAL_GRID_GAP＋13個 STALE_UNVERIFIED，未完成 grid。004 逐包 relay fsync 的完整 send spacing 未保存，不推論 RF 掉包；005 改有界 grid relay 並加入 failure evidence／send time。各收據不追補成現版 PASS。

`tests/test_rxr1_control.py` 有21個 callback／socket fault model tests＋3個 actual artifact checks。Model 覆蓋每個 INFO／bank word 與 command staging 失敗、deadline、I/O cap、late+fault priority、orphan、錯 association／SLVERR、sink failure、cancel、FD cleanup、first-error 保留；**模型不是額外 RF／RTL acquisition**。

OOC source／resource、假設 clock constraints 下 CDC report、完整 Host regression 與最終 identity audit 分開存收據。Physical base／SDK callback deadline、完整 FFT/serializer top、ADC／RFDC integration、實體 endpoint／MTU、CDC constraints／placement／routed timing、TX association、RF time／phase 與實測 Camera／fan RD 驗收仍未完成。

現版完整回歸 `HOST_NETWORK_TESTS_049.json` 為352／352 PASS。`rxr1_synth_001` 為47 RAMB36E2＋1 RAMB18E2（47.5tiles）、4152LUT／11666 registers、4個 INIT0 FDPE。假設 RF4.069010416ns／UDP6.4ns／control10.6ns 且各為 asynchronous clock group 的 synthesis timing為 WNS+0.687ns／WHS+0.048ns，但819個 input bits／122個 output bits沒有I/O delay；沒有place／route或physical clock binding。

CDC report列 CDC-10 Critical3、CDC-2 Warning4、CDC-5 Warning1、CDC-15 Warning2260、CDC-3 Info7。初版三個Critical是 `control/udp_faults`、`transport/m_faults`、`transport/s_faults` 聚合到接收domain synchronizer前的組合邏輯。2260個clock-enable warnings包含3條XPM bundled buses的1024＋1024＋200 bits與FIFO12 bits。該版未waive；後續 [REGISTERED_CDC](REGISTERED_CDC.md) 已用source-domain registered sticky levels、current behavior回歸與限定instance constraints處理。Code-only OOC的Critical先降為0，physical CDC／routed timing仍未合格。

`RXR1_CONTROL_FINAL_AUDIT_001.json`為 `PASS_SCOPED_CDC_UNRESOLVED`：核對358目前sources、349 prior hashes全數保持、5 source archives、28 matching tool witnesses與390 terminal registry rows，owned0。80 shared hashes、6歷史descriptors、P3／guard／native及先前14份generated post hashes保持；UNKNOWN preimages不追補。本輪無新RF、部署、板卡命令或NIC設定變更。

目前current-source integration為`rxr1_control_008`；005／006完整保留為前版來源。新6-event FF mapping與pre/post CDC見`REGISTERED_CDC.md`，不能由初版4-event資源推定現版身份。

後續[完整 reference RX→Ethernet](FULL_RX_PATH.md)已另建立同次 FFT／tap／本 frontend／RXS1／producer／CDC／serializers 的候選，含實際 AXI BFM 配置／控制、276 frames 與最終 Ethernet LAST 的 STOP-blocked witnesses。這補上本文初版尚缺的隔離 full path，並未接 physical register backend。新 `udp_path_faults` 將局部 Ethernet faults 併入 RXS1 word27；本文原 Host-XSim file bridge 仍使用保存 raw，兩種來源不可混稱。

接口重驗 `_007` 的正常3 raw／36 packets 已保存，但 late START 情境在200ms simulation deadline 內尚未完成 staging，逾時 request443 尚待回覆時，新 CANCEL444／445 覆寫單一 current mailbox；SV 正在等443，後續無法確認。整體 FAILED、cancel 為 ATTEMPTED_NOT_CONFIRMED，不能當已取消或RF停止。該 root／partial bank mask0／failure evidence 原位保留。

`_008` 改用已完成 atomic rename 的獨立 `REQUEST_<sequence>.hex` FIFO，SV 按次序讀取，不以新請求覆寫未完成請求。停鐘情境使用1s simulation-only deadline並明確要求 COMMAND START 的實際回覆，避免 staging逾時冒充 queued START。結果 START issued=true、CANCEL frontend write accepted、復鐘 ever_running／new accepted 都0；10個frontend情境與3 raw／36 packets亦PASS。這不是把 production 25ms gate 放寬；canonical owner 預設與native gates都未改，Host file bridge不授予實板deadline資格。
