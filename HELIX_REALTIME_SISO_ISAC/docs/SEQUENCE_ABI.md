# ISQ1：隔離 TX sequence／reset epoch 候選

這是新增的 Host／RTL observation 元件，沒有板卡 transport、AXI-Lite address map、RX datagram metadata 或 RF entry。原native binary、12 TB runtime／14 measured static上限、25ms P3 gate、reference RTL與BOOT均不改。不能用這個元件的序號、magic或nonce當部署／BOOT身分，也不能據此宣布continuous RF或相位相干。

## 來源與事件

SHA-pinned reference為`research/HELIX_P3_INTEGRATED_BUILD_20261110_001/src/p3_event_bridge.sv`，SHA `02e81511f92f2fa2381aecfc5b4c08c6bfb382c635eaf0db3d97eacf2cd723d0`。`sequence/reference.py:generate`僅改module名、增加輸出ports與三個combinational taps；sequential P3邏輯逐byte保留。生成diff與source/candidate pins保存在fresh結果root，原source不動。

| Wide counter事件 | 同RF clock的來源predicate | 意義 |
|---|---|---|
| commit | `grid_commit` | reference preload commit事件；有fault時仍保留所觀察次數 |
| release | `grid_release` | 第一筆downstream accepted word的release事件 |
| start | `rf_resetn && out_valid && !streaming` | reference P3增加starts的同一分支 |
| complete | `rf_resetn && expect_idle && !out_valid && cp_finished && !sticky_fault` | reference tail qualification的同一predicate；非fragmenter完成或類比RF靜音 |

reference `scripts/prepare_sources.py`把`rf_clk`接`aclk`、`rf_resetn`接`aresetn`，AXI側為`s00_axi_aclk`。這是reference wiring觀察，沒有驗證當前部署或實際reset脈衝。候選所有wide counters與epoch都在同一`rf_clk`；輸入nonce必須已在該domain穩定，沒有擅自把AXI multiword組合直接接入。

## Reset與instance

`rf_resetn`是同RF clock取樣的TX soft reset。RF clock必須持續運作，reset至少覆蓋一個有效posedge；若reset完全發生於停鐘區間，本候選無法記錄，不能給予資格。每次新觀察到的low interval只增加一次64-bit epoch，清該epoch的事件counter；不清epoch、fabric cycles、bound nonce、lifetime faults或在途CDC。reset打斷pending事件時，保留舊fault epoch及RESET_PENDING。epoch／fabric counter飽和時保持最大值並fault，不作modulo。

FPGA configuration會重新初始化這些FF。`instance_nonce`須由未來受治理的Host adapter在TX reset保持期間綁定一次、非零、RF-domain穩定；之後變更是lifetime fault。nonce不是熵來源、BOOT identity或經驗證的session authority。重新configuration／重新綁instance需要新的外部manifest／session證據。現有實板尚未接入這條binding路徑。

Host `SequenceGuard`必須先看到disarmed、idle、四counter為0的baseline，再看到相同instance／epoch的armed zero snapshot。reserve只建立離線預期token `(instance,epoch,next_sequence)`，不發命令；收到四counter相同且busy=0才判完整output-complete。epoch變更、skip、reorder、回退、未reservation事件、stale cookie或fault均保存first error並停止該guard。不能在同一guard重建baseline或自動reset／rearm。

## 固定wire layout

32個little-endian unsigned 32-bit words，共128 bytes。64-bit欄位低word在前。未定義欄位必須為0；parser拒絕不同size、version、domain與capabilities。1024-bit snapshot使用XPM允許的最大WIDTH；此大小是候選ABI，不是既有MMIO位址配置。

| word | 欄位 |
|---|---|
| 0 | `0x49535131`，ISQ1格式識別 |
| 1 | `0x00010020`，version1／32 words |
| 2 | flags：bit0 RF reset deasserted、bit1 instance bound、bit2 P3 busy、bit3 P3 permit |
| 3 | current epoch／lifetime／當拍P3與事件fault mask |
| 4..5 | bound instance nonce |
| 6..7 | reset epoch |
| 8..9 | Host request cookie，由snapshot port加入 |
| 10..11 | fabric cycles，未校準、不是RF sample ticks或共同slow-time |
| 12..13／14..15 | wide commits／releases |
| 16..17／18..19 | wide starts／completions |
| 20 | 同一RF snapshot的原始P3 status word |
| 21 | capabilities=`0xF`：TX sequences、reset epoch、fabric cycles、fault history |
| 22 | domain=1，reference DAC fabric observation |
| 23 | reserved=0 |
| 24..25 | last fault epoch |
| 26 | 該fault epoch累積mask |
| 27 | 不由TX reset清除的lifetime faults |
| 28..31 | reserved=0 |

fault bits：0 P3 fault、1事件次序／同拍多事件、2 counter耗盡、3 instance不符／非法binding、4 fabric cycles耗盡、5 epoch耗盡、6 reset打斷pending。Host先處理當前fault，再檢查cookie／epoch／完成計數；歷史較舊epoch的fault仍保留，不能追溯洗去，但不自行授權新campaign。

缺少RX grid／packet sequence、datagram completeness、drop／overflow、RF sample ticks、sync/relock／CFO／CPE／NCO phase epoch。capabilities沒有宣稱這些欄位；不可填Host timestamps或logical decoder ordinal代替。

## 凍結讀取與CDC

`isac_snapshot_port`是抽象register邊界。AXI-clock側一次latch非零遞增cookie，busy期間拒絕新latch；cookie經64-bit XPM full handshake送RF。RF在request到達時捕捉整份state，加入同一cookie，再以1024-bit full handshake送回AXI。只有matching response才發布bank_valid。Host可逐word讀同一凍結bank，直到相同cookie的release；不依賴讀兩次high word或重試拼接。錯release保留原bank並設sticky command fault；cookie重複／零值亦拒絕。

兩個方向皆完成完整send／receive／deassert握手後才啟下一次transfer。TX soft reset不重置任一CDC；在reset前捕捉的舊epoch可在reset後送達，仍明示舊epoch，不改寫為新資料。reset之後的新request才能證明其捕捉時刻的新狀態；snapshot不是對接收當下所有後續硬體變化的保證。RF clock停止時不產生response，Host必須用有限deadline停止，不能補造快照或重發當成同一觀察。

XPM握手語義依[AMD官方XPM_CDC_HANDSHAKE文件](https://docs.amd.com/r/2021.1-English/ug1344-versal-architecture-libraries/XPM_CDC_HANDSHAKE)及本機Vivado2022.2的`data/ip/xpm/xpm_cdc/hdl/xpm_cdc.sv`。每次測試另pin實際vendor source及glbl SHA。XSim使用真實vendor model；functional asynchronous-clock simulation不是metastability、CDC報告、implementation timing或板卡資格。

## 驗證與下一步

```bash
HELIX_REALTIME_SISO_ISAC/scripts/test-sequence-abi \
  --root HELIX_REALTIME_SISO_ISAC/results/my_sequence_abi_001
```

driver先封存本次來源，生成reference overlay，依序compile／elaborate／simulate三個testbench。每個child有PID／namespace／start_ticks與terminal witness；CLI stop發布marker，simulator每100us模擬時間檢查合作式停止。compiler步驟不可中斷時先等該步退出，再拒絕下一步；不force-kill。每個root只用一次。

現版另pin每個compile input、工具launcher／unwrapped binary與生成的三個`xsimk` simulation kernels；工具與kernel在執行前後都重新核對SHA。這不是整套動態library的封存。`sequence_abi_xsim_003`為目前的執行身份版本；`sequence_abi_stop_003`使用同版runner，在第一個完整monitor frame後stop，raw輸出與partial banks保留，未執行的剩餘frames不算失敗。

測試包括20個真正跑完reference 15,472 CP words／123,776 output beats及tail的frames、四位元counter wrap、held bank、valid hole、reset中的在途舊snapshot與新epoch、錯release／busy latch／stale cookie／停RF clock，以及明示constructed seed的32-bit carry與64-bit飽和。seed不是實際觀察數十億frames。匯出hex bank由Host codec／guard重新解析；trace沒有RF或類比資料。

這20個frames是P3 monitor的valid／ready／TLAST事件stimulus，沒有CP／OFDM／FIR／FIFO的I/Q數值資料，也不是完整TX datapath simulation。`sequence_abi_xsim_001`先驗證17情境；編譯器對output declaration的初始值警告後，改為explicit initial並新增cold-state檢查，`sequence_abi_xsim_002`為18情境及31個匯出bank。原收據／執行來源均保留。`sequence_abi_stop_001`僅證明live simulator process的startup-stop，沒有模擬時間已前進的證據；`sequence_abi_stop_002`才在第一個完整P3 frame bank已匯出且PID仍live後stop，兩者不合併成同一資格。

隔離[C++ reader／guard](SEQUENCE_NATIVE.md)已完成74個compiled callback-model cases、保存的31-bank C++／Python核對及23份真實barrier candidate檔案；沒有重新跑本單元的20個XSim monitor frames。新增[symbolic register frontend／adapter](REGISTER_FRONTEND.md)已以frozen context提供retained last_cookie及core ACK nonce，14個RTL情境／51個C++ cases通過；不以時間猜起點。[RXM1 Host候選](RX_METADATA.md)另完成來源稽核、帶身份packet codec／bounded reassembly；實體map／SDK transport、真實RX producer來源／sample及phase metadata、整合CDC／timing仍待完成。新增[RXM1隔離RTL producer](RXM1_RTL.md)只完成component模擬與resource synthesis，不改本TX ABI或實際部署。原native binary與12 TB／25ms gate保持。

現版`HOST_NETWORK_TESTS_036.json`為219/219 PASS；`SEQUENCE_ABI_FINAL_AUDIT_002.json`核對264 registry rows均terminal、42 matching process witnesses、6組source archives及187個目前source hashes。80 shared hashes、6歷史descriptors、原reference P3／guard與native binary均未變。各執行版本與目前來源差異另列，舊版未封存kernel SHA或未證明simulation time的範圍不追溯升級。
