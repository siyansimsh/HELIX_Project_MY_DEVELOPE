# AXM1 mailbox 與 native backend

本文件記錄AXM1階段；後續[同筆 HRE/C/AXM/HRT/MAC控制交易](CONTROL_TRANSACTION.md)已補上decoded UDP boundary起點的localhost fixture往返。下文尚未整合的完整網路路徑指本階段，physical RX parser／MMIO／firmware/DMA及production25ms仍未完成。

`axi_mailbox_002` 已把新建C HRC request接到native backend，再經symbolic PS AXI-Lite mailbox、未修改的AXT1 engine、FCG1 guard／原VHDL暫存器或RXR1 frontend，最後由C核對同筆completion並產生HRA。這補上[AXT1](AXI_TRANSACTION_ENGINE.md)上一輪只消費saved banks的缺口。現版15個RTL unit情境、7組C bridge cases、15筆fresh C HRC requests與550/550完整Host tests通過；沒有physical MMIO、firmware/DMA或完整HRE/HRT/MAC網路往返。

```mermaid
flowchart LR
  A[Fresh HRC bytes] --> B[Unchanged C HRC handler]
  B --> C[Native AXM backend]
  C -->|Fixture PS AXI hooks| D[AXM1 mailbox]
  D --> E[Unchanged AXT1 engine]
  E --> F[FCG1 + original VHDL / RXR1]
  F -->|Actual simulation R/B| E
  E --> G[Frozen bank / held view]
  G --> C
  C --> H[HRA bytes]
```

實際PS hooks由Python file bridge驅動RTL BFM，所有R/B response與read data均來自這次模擬；C exchange直接接入原HRC function pointer，沒有Python register-value model或saved bank補值。fixture在等待file IPC時停止其10ns model clock，因此model microsecond deadline不涵蓋Host等待時間。這是fresh C呼叫路徑，不是實體MMIO或fresh UDP RPC；原25ms／native12TB gates未放寬。

## PS-facing ABI

獨立4KiB symbolic window，未配置physical base；32-bit aligned full-strobe writes。AW/W獨立接收，B/R在backpressure期間保持；zero strobe為no-op，其餘partial strobe、重複stage、未知／unaligned存取與不完整command皆poison frontend。Malformed AR與SUBMIT同拍時阻擋提交。這些自訂checks參考[AMD PG267 AXI protocol checks](https://docs.amd.com/r/en-US/pg267-axi-vip/AXI-Protocol-Checks-and-Descriptions)；沒有使用AXI VIP或授予完整protocol compliance。

| Offset | Read | Write |
|---|---|---|
| 0x00 / 0x04 | AXM1 `0x314d5841`／version `0x10000` | — |
| 0x08 | status：bound1、engine request-ready2、bank-valid4、draining8、view-held16、fault32、exhausted64、pending128 | — |
| 0x0c / 0x10 / 0x14 | frontend faults／engine faults／stage mask | — |
| 0x18..0x1c | accepted count64 | — |
| 0x20 | — | command1 BIND、2 SUBMIT、3 LATCH、4 RELEASE |
| 0x24 | MAX_CYCLES，現版default4096 | — |
| 0x28..0x2c | retained bound nonce64 | — |
| 0x30..0x34 | retained view sequence64 | — |
| 0x38 / 0x3c | held-view engine/frontend fault snapshot | — |
| 0x40..0x44 | — | nonce64 stage |
| 0x48..0x4c | — | tag64 stage／release tag64 |
| 0x50 / 0x54 / 0x58 | — | operation／logical target window／byte offset |
| 0x5c / 0x60 / 0x64 | — | value／strobe／budget cycles |
| 0x68..0x6c | last committed tag64 | — |
| 0x100..0x15f | 24-word AXT1 view，僅view-held時可讀 | — |

所有64-bit欄位低word在前。Frontend faults：DECODE1、STROBE2、STAGE4、COMMAND8、PS_RESET16、EXHAUST32；engine fault ABI不變。PS-side write OKAY只代表mailbox接受該write，不能取代target response。

BIND需只有nonce兩word完整stage、非零nonce及未綁定的clean engine。SUBMIT需10個request words各stage一次、nonce吻合、engine-ready且沒有pending/view，接受後清mask並固定engine inputs。Engine另檢查literal request與strict tag；invalid physical offset即使由raw PS提交，也只產生BAD_REQUEST，沒有target bus。accepted count與tag/context是本元件狀態，不是BOOT或slave address echo。

LATCH需pending＋engine bank-valid、空stage及未持有view。它原子複製24-word bank與當時fault snapshots，view sequence加一；持有期間不能覆寫或再提交。讀完整bank後仍需核對live faults，不能只信snapshot。RELEASE需只stage matching tag兩words，並與committed tag／view bank tag一致；matching release清pending/view與engine bank-valid，sticky faults不清。故障後raw診斷仍可讀持有view，沒有software reset／rearm／自動收養。

`s_resetn`是PS通道reset，清PS channel與未提交mask，同時retain warm-reset fault、ownership與held bank/view；它不重置下游engine。停鐘短脈波也鎖存notice。`cfg_resetn`仍是AXT1的configuration／warm-reset notice，不能當作實際整板AXI reset契約。實體reset tree、cold-init／powerup與多clock接線未完成。

## Native backend 與 deadline

`axi_mailbox_backend.c`不包含MMIO位址。呼叫者提供明確nonce、cycle budget、max calls、clock及read/write hooks；需擁有單一actor，並維持HRC各target ABI的offset政策。現版C bootstrap只接受default4096 capacity與完整clean fresh state，不採用既有bound、accepted、tag、view或fault。nonce來源與physical build/session仍需外層核對。

每筆交易先核對clean status、nonce、tag、accepted count與view sequence，再stage literal fields、只提交一次。取得held view後讀fault snapshot、sequence及24words，再次核sequence／status／live faults，並呼叫未改`axp_decode`。只有matching release及postchecks完成後才向HRC提供可信data／actual response。SLVERR／DECERR保持真實response並poison；HRC status0/effects3代表backend正常回報這個錯誤response，不能解讀為target OKAY。

每次hook前後檢查monotonic clock與absolute deadline，並限制每個bind/exchange的I/O次數（API96..4096，fixture128）。故障、clock error、hook failure、unknown bank或超限後poison，後續零新I/O；不retry/rebind。Hooks必須自行限制blocking時間，C無法中斷卡住的MMIO primitive，現版沒有production wall-time／25ms保證。

`submit_attempted`在進入SUBMIT hook前設置，回覆遺失時仍保留write可能已執行。`axm_diagnostics`不做I/O，保存tag、已讀bank prefix、words_read與completion_seen；必須以有效長度判讀。若已看到coherent target completion但release hook失敗，C仍保留completion_seen與原bank，exchange失敗且output參數不變。此時HRC status6/effects1不能證明target沒有完成；需合併backend診斷，不能自動重送。

## 已執行與限制

| 驗證 | 實際結果 |
|---|---|
| 15 RTL units | 完整stage、AW/W先後與B/R stalls、held view/release、partial／zero strobes、duplicate stage、wrong nonce/rebind/release、unheld/unaligned access、concurrent bad AR、停鐘PS reset、pending mutation、physical offset拒絕 |
| Current fresh C path | 15 HRC requests；10筆FCG1/原VHDL/RXR1完成回覆（含1 SLVERR），5筆backend failure；另1組拒絕adoption/rebind的bootstrap case |
| Fault cases | timeout後actual late SLVERR、讀bank中PS reset、SUBMIT回覆遺失、commit前model clock跳至逾期、status可見性注入令128-call上限停止；故障後C/HRC零新I/O |
| Same-run saved analysis | 1229筆fixture PS requests逐份核原request／reply，按明確sequence區間對上C HRC、10-word stage、LATCH bank與HRA；不以時間鄰近配對，零新增simulation/native/backend/network |
| Native saved transcript test | 另以保存的first-request PS transcript重播C backend，注入release hook失敗；保留completion_seen1／24words、outputs不變、poison後零新I/O。不是新RTL或fresh request驗證 |
| OOC | mailbox＋engine1345 CLB LUT（全logic）、1946registers、0BRAM/DSP/blackbox；downstream targets外接 |
| Host080 | 550/550 PASS，492source pins pre/post相同；695global registry均STOPPED_WITNESSED／owned0 |

`001`為首版PASS，含fixture output declaration initializer warnings；`002`將這些初始化改為明確initial block，增加unknown-counter拒絕與15份unit count輸出，再取得現版PASS。DUT/C backend未因此更動，兩版來源與收據分開保存。Saved analysis初版把release tag writes併入request staging，在分析assertion停止；更正分類後PASS，沒有因此重跑RTL/C。

OOC保留5warnings：兩個unused temporary sequential elements、parallel synthesis criterion、HD.CLK_SRC未設及空blackbox集合。Model10ns的unplaced WNS+7.668ns／WHS+0.072ns只是estimate；108input／136output bits無I/O delay，未place/route，沒有physical reset／timing資格。File IPC等待的missing-file warnings屬fixture輪詢；沒有用其數量推論RTL或RF fault。

來源／工具／binary／kernel／逐筆PS files／matching terminals及更完整索引見[EXPERIMENT_INDEX](EXPERIMENT_INDEX.md)。Shared80／歷史6／protected3／native binary／P3與guard／14 inherited generated post hashes保持，preimages UNKNOWN；沒有新FFT/MAC／CB-TB CRC／板卡／RF／部署／NIC操作，也沒有額外開P3 DCP。

```bash
HELIX_REALTIME_SISO_ISAC/scripts/test-axi-mailbox \
  --root HELIX_REALTIME_SISO_ISAC/results/NEW_AXI_MAILBOX_ROOT
HELIX_REALTIME_SISO_ISAC/scripts/test-axi-mailbox --synth-only \
  --root HELIX_REALTIME_SISO_ISAC/results/NEW_AXI_MAILBOX_SYNTH_ROOT
```

入口只接受fresh root，使用既有owned runner／persistent pause／source archive與matching parent wait。下一步需把HRE dispatcher、此backend與HRT reply/共用MAC接成同筆fresh control request，並補actual DMA長度／cache／IRQ/error與firmware build身份；physical base與actual P3 clock/reset仍UNKNOWN，額外P3唯讀query待明確授權。完整continuous RF video／visualization／相干fan RD仍未完成，goal ACTIVE。
