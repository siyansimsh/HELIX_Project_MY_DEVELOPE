# RXS1 接收起點、排空 fence 與 datagram owner

本單元將原 `rxm1_producer`／`rxm1_datagram_cdc` 接到新的RF admission fence及RF／UDP／control三clock frozen status port。Host由實際RTL banks建立nonce／epoch／first sequence binding，再逐份接收RXM1 UDP datagrams。**不是從首包、最近Host ordinal或鄰近timestamp猜起點。** 本輪只有隔離RTL與Host loopback；沒有實際register address map、SDK control transport、完整FFT／UDP serializer top或部署／RF資格。

## 控制流程與資料邊界

```mermaid
sequenceDiagram
  participant H as Host controller
  participant C as Control mailbox
  participant R as RF fence / producer
  participant U as UDP egress observer
  H->>C: PREPARE(cookie, expected nonce)
  C->>R: Stable XPM request
  R->>R: 關閉新grid admission，等待所有bank排空
  R->>U: RF frozen bank / committed packet count
  U->>U: 等待delivered與selected egress完成數相同且idle
  U->>C: Frozen PREPARED ticket
  C-->>H: nonce / epoch / next sequence / faults
  H->>H: 保存ticket，預先開啟有界UDP socket
  H->>C: START(new cookie, prepared ticket cookie)
  C->>R: 核對同nonce / epoch / reserved sequence
  R->>R: 等下一個完整SOF才admit
  C-->>H: Frozen START acknowledgement
```

Fixture nonce固定只供simulation；實體owner必須提供fresh per-instance nonce並另保有BOOT／build／lease身份，不能由bank magic或Git HEAD推定。

`rxs1_session_candidate.sv`包含原producer、frame CDC、`rxs1_capture_fence`與`rxs1_status_port`，producer保持，後續 [registered CDC](REGISTERED_CDC.md) 僅調整隔離CDC候選的fault export。Input仍須來自已核對的RX72 accepted-event邊界；本輪刺激是保存的vendor reference grid bytes及其已確認的SOF／LAST位置，沒有重跑FFT或RF。Gate不驅動上游TREADY；未admit的source body被忽略，RUN開始亦等到SOF。這是選定capture window，不是free-running ADC或未選期間零掉資料的證明。

STOP在同edge阻止新SOF，已開始的grid繼續到LAST，再等producer complete banks與整條選定egress排空。正常STOP不reset RF／CDC、不改nonce。相同instance可再PREPARE，保留epoch並取得下一個sequence；quiet RF reset只能在disarmed／drained後建立新epoch ticket。source grid若缺LAST或clock停住，不能捏造STOP完成。

PREPARE時RF必須 `observed_starts==observed_sent`、producer output inactive，且 `source_committed==12*observed_sent`。RF凍結後不再admit；UDP再等待delivered、selected egress完成數均等於該固定值及egress idle，才給QUIESCENT ticket。多bit命令／banks使用安裝的真實XPM handshake model，資料在握手期間保持。

本次selected egress是**直接AXI packet consumer**，其counter在實際last-beat handshake增加；尚未接到[先前UDP/IP/Ethernet serializers](RXM1_TRANSPORT.md)。因此`egress_completed`不是實體MAC／Host到達確認。完整top將來必須將此觀察接到同一條RXM1 egress；不能混入其他UDP traffic或以SDK ACK代替。

SNAPSHOT及START acknowledgement的RF／UDP欄位是同cookie序列化的**各domain局部sample**，不是共同物理時刻。START之後資料可能先於慢速status讀回到達，Host不以較舊active snapshot的issued count拒絕已收到的後續資料；只有fenced STOP才能限定該owner的結束sequence。

## Command mailbox、cancel 與 frozen bank

Control port是抽象valid／ready／bank介面，沒有宣告實板base address。`command_cookie`為非零、嚴格遞增64-bit；`command_nonce`須明確等於bound producer。32-word bank保持到matching `release_cookie`，未release不能覆寫。操作如下：

| Op | 契約 |
|---|---|
| 1 PREPARE | IDLE時保留下一個identity；ticket cookie等於本次command cookie |
| 2 START | 使用新的command cookie，另帶同一張prepared ticket cookie；one use，RF端再核對epoch／issued sequence |
| 3 STOP | 停止新grid、完成在途grid、排空；取消尚未START的ticket |
| 4 SNAPSHOT | 讀取各domain局部狀態，不改admission、不授予quiescence |

錯nonce／cookie、busy command或wrong release均留lifetime fault，healthy-looking舊frozen bank不會因此改寫。Host binding必須另外提供明確的`command_fault`觀察；None不能當成false。Fault優先於stale cookie、epoch差異或表面完成。

`cancel_valid` 不等待 command_ready，將 control fault latch 並撤銷 ticket。當 START request 在 RF 停鐘期間排隊、尚未進入 RF 同步鏈時，case 17 核對復鐘後 `ever_running=0`、接受的 token 為 0。當 request 在停鐘前已部分取樣，38 版的 XSim 注入 4.328 ns fault 路徑延遲後，兩案分別寫入 RAM 1／2 字，各消耗一個 sequence，隨即 abort，送出封包為 0。START 來源授權原型已驗證 CTRL 授權前及同拍取消，實作採用仍待完整回歸與時序驗證。[原版及原型的逐案證據](RX_BOARD_TIMING_REVIEW.md#38-版-txrxr-的復鐘寫入與-start-授權)

已在 cancel 前被接受的完整 prefix 依原契約保留，正在 capture 的資料經 source fault abort。Cancel 後需要 fresh instance 及正式 recovery。正常 STOP／PREPARE 可在同 instance 恢復。

RF reset在prepared／running／stopping期間以async-preset latch保留，包括停鐘時完整短pulse；原producer epoch未看見的pulse也會使新fence fatal。這是component模型與resource mapping，尚無實體pulse width、metastability、完整CDC／routed timing資格。Control mailbox也沒有自己的AXI reset tree或實體frontend；Host關閉socket不等於FPGA停止，未來controller必須核對STOP／cancel結果，timeout仍保留UNKNOWN。

## RXS1 32-word ABI

所有word little endian；64-bit由low word開始。`RXS1` magic不是BOOT identity。

| Words | 欄位 |
|---|---|
| 0／1／2 | magic `0x31535852`／version1／words32 |
| 3 | BOUND1、PREPARED2、RUNNING4、DRAINING8、RF_QUIET16、UDP_QUIET32、FATAL64、START_ACK128、STOP_ACK256、LOCAL_SAMPLES512 |
| 4..5／6..7／8..9 | nonce／RF epoch／command cookie |
| 10..11／12..13 | reserved first sequence／當前RF issued sequence |
| 14..15／16..17 | lifetime admitted grid starts／producer sent grids |
| 18..19／20..21／22..23 | source committed packets／CDC destination delivered packets／selected egress completed packets |
| 24／25／26／27／28 | producer faults／source faults／source CDC faults／destination-path faults（低位CDC，高16位可放Ethernet）／controller faults |
| 29／30..31 | operation／prepared ticket cookie |

RF controller fault values為1 command／binding、2 count exhaustion、4 sensitive RF reset、8 source／producer／CDC fault、16 control/UDP peer fault、32 reserved nonce／epoch改變。UDP controller另用`0x10000` pending protocol、`0x20000` egress count超過fenced source count。兩域狀態不直接逐bit跨域讀取；RF bank先freeze再由UDP補上其局部欄位。

Counter不wrap，最多`floor((2^64-1)/12)` lifetime grids。PREPARE到達容量邊界不能再保留新grid，Host validator亦檢查此界線。Case13只是constructed counter fixture，不是測得數十億或更多frames。Bank尚未包含完整last-aborted／last-rejected診斷tuple、RF sample tick或sync／CFO／CPE／NCO phase lineage；不能據此結案RF根因或宣告相干量測。

## 有界 Host receiver

`transport/rxs1.py::Binding.from_banks`核對實際PREPARE與START banks、expected nonce、兩個command cookies、同ticket及first sequence。Packet header不會建立或改寫binding。`source_kind`是外部provenance，`LIVE_FPGA_UNQUALIFIED`亦不授予RF／BOOT／phase資格；實體candidate身份與RF authority仍需外層證據。

`transport/rxm_socket.py`只接收UDP，不送control／RF命令。先`open_udp()`，在traffic之前設nonblocking、不可繼承FD、明確receive buffer及Linux overflow reporting；再用validated binding建立single-actor owner。可在START ack讀回前先開socket，早到資料由kernel buffer保存；overflow觀察不能等到資料到達後才開啟。現版QA只用127.0.0.1，沒有開實體FPGA socket。

- 每次poll最多64 datagrams，單份接收buffer8320 bytes，`recvmsg_into(MSG_TRUNC)`保留實際wire length及captured-prefix length。
- Assembler最多4 grids／389760 payload bytes；output pending最多8 events，每份complete或partial payload≤97440 bytes。加總retained payload上限1169280 bytes，另有8320-byte receive buffer、最多一份rejected prefix與256筆bounded metadata log；**不是process RSS／暫時copy或整個pipeline peak資格**。
- pending達4先停讀，為最多4筆batch retirement留空間。Caller保存`peek()`事件及bytes、完成durable barrier後，才能ack同一個ID prefix；ack iterable最多讀9個元素以拒絕超過8筆的batch。Counter耗盡前停止，不wrap或刪除未確認事件。
- poll／feed前expire，後續bad packet亦不會丟失剛退休的gap事件。wrong peer／nonce／epoch、truncation、conflicting duplicate、ancillary truncation、socket error／queue overflow皆保留first error、pending與partial payload，關閉Host socket，不autoheal。
- `finish()`是Host socket stop與明示close，不發FPGA STOP。pending太滿會延後final retirement直到caller ack；fault時partial evidence保持。只有matching fenced STOP能產生source-declared未觀察tail的compact range，不把每個未觀察grid推算成12個實測UDP loss或CRC FAIL。

Active snapshot可比目前已收到資料更早；STOP若與已收到的sequence矛盾則fatal。新epoch或新ticket不能自動收養。相同nonce／epoch但早於first sequence的舊包標`STALE_UNVERIFIED`，因為退休payload未保留，不能假稱已驗證duplicate。Wire沒有ticket cookie，仍需要單一exclusive control／data owner及STOP→drain→新PREPARE順序；lease、實體frontend與native／Dashboard整合尚未完成。

## 驗證、版本與界線

`rxs1_session_003`為17 fault/control＋5正常流程，共22個SV情境。實際bindings依序為epoch1／first1、同instance epoch1／first3、quiet reset後epoch2／first1。正常路徑admit4 grids／48720 words、輸出48份實際producer/CDC datagrams，前三grid逐byte等於先前vendor reference packets，第四grid在新epoch保存同一份raw bytes。新acquisition及CRC evaluation各0。

001的normal fixture在第23包commit後過早hold egress，回壓阻止第24包完成而STOP deadline FAILED；16個fault cases僅局部PASS，沒有整批oracle。002改在最後packet commit後hold，21情境PASS；003才新增out-of-band cancel case。各版收據不改寫，failed fixture加入fail-fast診斷。

Socket001是builtin `_socket`沒有獨立`__file__`的preflight FAILED、0 child；修正為builtin標記及Python binary pin。Socket002／003為前版9-case PASS；現版Socket004綁定Session003，使用實際banks／datagrams做9個真實loopback cases：早到包、兩grid反序與duplicate、same-epoch first3 resume、new epoch owner、缺片＋未觀察grid、wrong epoch、truncation、wrong peer、conflicting duplicate及有界socket overflow probe。Receiver重組輸出的raw另存並SHA核對，不從TX補圖。

Overflow probe只送65個Host loopback datagrams並使用小receive buffer，觀察真實`SO_RXQ_OVFL` cmsg後停止；原始drop counter與wire arrivals見現版收據。這證明該Host socket queue發生drop，與模型注入、實體NIC、FPGA／RF loss位置分開。Python3.10未匯出此常數，Linux UAPI header確認為40；builtin `_socket`由實際Python binary身份覆蓋。

Combined OOC synthesis保留producer／CDC banks及三個INIT0 FDPE reset events。現版 `rxs1_synth_002`為47 RAMB36E2＋1 RAMB18E2（47.5 tiles）、2635 LUT／10894 registers；沒有clock constraints、place／route或完整CDC qualification。新的status gate與packet path未接完整reference FFT及UDP/IP/Ethernet serializers，更沒有實板BOOT／RF資格。

UDP reference helper的V2 binding將`compiled_reference_files`更正為`reference_compile_order`；舊V1欄位曾在SDK QA列出candidate SV順序，**實際SDK只編譯其runner receipt中的CPP／header**。原receipts／compile commands保留，這是metadata label更正，沒有追溯改寫執行內容。

```bash
HELIX_REALTIME_SISO_ISAC/scripts/test-rxs1-session --root HELIX_REALTIME_SISO_ISAC/results/my_rxs1_001
HELIX_REALTIME_SISO_ISAC/scripts/synth-rxs1-session --root HELIX_REALTIME_SISO_ISAC/results/my_rxs1_synth_001
HELIX_REALTIME_SISO_ISAC/scripts/test-rxs1-socket --root HELIX_REALTIME_SISO_ISAC/results/my_rxs1_socket_001
```

Root只用一次；現版入口依賴明確保存的reference／RXS1 roots，缺檔或SHA不符即拒絕，沒有mock fallback。後續先接symbolic register frontend／真實可審查的control transport與durable controller，再串完整FFT→producer→CDC→UDP serializers→socket／decoder；仍須實體MTU、integration CDC／routed timing、TX association與RF time／phase資格，原native12TB／25ms閘保持。

現版完整回歸 `HOST_NETWORK_TESTS_048.json` 為328／328 PASS（前版047為326）。`RXS1_RECEIVER_FINAL_AUDIT_001.json`核對349 sources、335 prior hashes保持、7 source archives、20 matching tool witnesses與362 terminal registry rows；唯一prior code變更為UDP reference binding metadata更正。所有上述PASS皆限本文scope，完整ISAC／RF驗收仍未達成。

後續[RXR1_CONTROL](RXR1_CONTROL.md)已將未改RXS1接symbolic AXI frontend與durable single controller，實際Host驅動XSim命令並接收3份reference raw／36包；包含stopped-clock queued START的Host timeout/cancel。實板base／SDK binding仍缺，初版OOC的3個Critical已在後續registered-level候選的code-only OOC降為0；Gray／bundled warnings與physical CDC仍未合格，不能將component control PASS升為RF資格。

現版來源重驗為`rxs1_session_005`（含新udp_path_faults tie0），22情境／4grids48包及cancel／epoch邊界通過；前版003／004原位保留。Fault-level edge tests、6個FDPE與instance constraints見[REGISTERED_CDC](REGISTERED_CDC.md)。

後續[完整 FFT→Ethernet](FULL_RX_PATH.md)已將本文件早期的直接 packet consumer 換為同路徑最終 serializer counter，8個 STOP-blocked witnesses 與276 frames／23同次 raw 通過。候選新增 UDP-domain `udp_path_faults`，本 full wrapper 將 Ethernet faults 放入 word27 高16位；既有 Host 對非零 fault 的拒絕契約及 ABI version 不變。其他 fixture 明確 tie0。上述早期 receipts 的來源／證據層級維持原樣，不能追溯升級。
