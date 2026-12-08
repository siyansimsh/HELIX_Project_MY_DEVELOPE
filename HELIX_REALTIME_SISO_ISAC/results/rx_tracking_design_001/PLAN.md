# P3PDUA RX tracking mode（方案 A）設計審查稿

2026-12-09，待核准。適用於同一節點的有限 replay、4.900 GHz、BW_LOW、30 kHz SCS、TX/RX 7.2x。建議把追蹤放在 SSB 的 `packet_sync`，讓正確的 IQ 在正確的實際 RF 拍進 demod。預設關閉，可在同一映像、同一次開機切回既有模式。

## 1　為何把 marker 固定在第一窗的節拍上

| 依據 | 已觀察到的量 | 對設計的意義 |
|---|---|---|
| 12/08 檔案場與手機場 | 1/61、5/165 個 SENSE 降級，共 20 份缺 IQ。六個 burst 都有完整 16 筆 stamp、lost=0。其餘 220 個 SENSE 完整。板端 sent 等於收到及存下的份數。 | 20 個以 pcap 對時推定的缺 IQ 序位全對應 123,744-tick 短間隔。IQ 封包沒有 seq，六次異常也沒有同一事件的 ILA，故保留「早到時 demod 忙碌」為待驗因果。[逐筆配對與替代配對][loss] |
| 以各 burst 自己的 w0 為錨點重算 | 兩場 226 個 SENSE、3,616 筆，含 w0。定義 `r[i]=tick[i]−tick[0]−i×123776`。−32、0、+32 三類分別 **25、3,568、23 筆**。 | 固定 ±32 閉區間涵蓋這兩場所有已登記的窗。相對首窗的偏差，與相鄰兩窗的間隔差，是兩種不同統計。[檔案場原始 stamp][filewin]、[手機場原始 stamp][phonewin] |
| 正常 S4 的 ILA 校準 | p6 的 IDLE=0、PROCESS=1。marker 在 capture 第 1,024 及 124,800 拍。第 124,768 拍仍為 PROCESS；124,792 是上一框最後有效拍，124,793 回到 IDLE。 | 早 32 ticks 會落在上一框末符號的處理區間。該正常 capture 在 124,768 實際沒有 marker。可用這個拍位寫出能反證設計的測試。[校準與 CSV 身分][cal]、[逐拍摘錄][ila] |

RF 時脈為 245.76 MHz，一個 slot 是 **123,776 ticks（503.646 µs）**，含 30,944 個 61.44 MS/s 複數樣點，等於 15,472 個雙樣點有效拍。32 ticks 是 8 個基頻樣點、4 個雙樣點拍，對應一個 PSS 候選間隔。FFT 2048、CP1 400、CP2 144、14 個 symbols。沿用「初次同步、之後追蹤時間」的分工；123,776、確認窗與 K 都是本平台參數。NR 的正式規格分別說明 cell search 與 tracking reference signal。[既有方案][prior]、[NR cell search §4.1][nrsearch]、[NR tracking §5.1.6.1.1][nrtrack]

## 2　每一個 marker 何時能出現

**接線位置。** 現有接收鏈只啟用 PSS0，可通過的 cell ID 為 0。cell-ID valid 與 threshold valid 共同產生事件，經 `packet_sync` 鎖存到下一個有效 IQ 拍。令 `C` 表示該事件依原管線對齊後，舊邏輯本來會送 marker 的有效拍。追蹤模式保留這條觀察路徑，實際選出的開窗脈衝同時驅動 I[0]／I[16]、slotCounter 和 `SSB_syncOut`。既有 timestamp 單元繼續在同一物理事件記 seq/tick。資料 RAM 的讀距、I/Q 排列和 stamp 的管線偏移都沿用基線。[有效 cell ID][cellid]、[PSS 判決][pss]、[marker 與 IQ][packet]、[wrapper][ssb]、[實際 stamp][stamp]

| 狀態／事件 | 可見的 marker 與狀態轉移 |
|---|---|
| OFF | 選舊 `C`。以舊版的 IQ、marker、valid、TLAST 和 FIFO 寫入逐拍比對，含原本會失敗的早到情形。 |
| ACQUIRE | 在有效接收 burst 內，第一個合法 `C` 且兩路 IQ 對齊才開 w0。把同一拍當作 `t0`，清 miss streak，進 TRACK。起算前若少了一次 PSS，從下一個真的 `C` 起算，保留缺少的窗。 |
| TRACK | 第 j 個預測中心 `M=t0+j×123776`。中心兩路樣點有效、上一框已送完且 burst 仍有效，就在 **M** 開一次。PSS 只在 `[M−32,M+32]` 確認原先那個 PSS 身分。多個候選只計一次，取離中心最近、等距取早者。早到不提前，晚到不延後，窗外事件不改錨點。 |
| 單次漏確認 | 只要上述實體開窗條件成立，M 照常送出。於 M+32 **先納入該拍候選**，再判 hit/miss。hit 清 streak；miss 加一。收到較晚的確認也無須回填 IQ、倒填 stamp 或撤回已開的窗。 |
| 第 K 次連續 miss | 第 K 個中心已開，M+32 結算後失鎖，中止後續預測。等上一框有效 TLAST，距上一個實際 marker 至少一 slot，再用新的合法 `C` 重擷取。同一脈衝只能消耗一次。重新取得的 t0 另起相干時段。 |
| burst 尾端、資料中斷、reset | 有限傳送區間結束即禁止**新**窗，讓已開的最後一框照常送完。若 RX 停用或本地 reset，依原流程收尾。中心沒有對齊樣點、或上一框仍未完，當拍不開、不記 stamp，取消追蹤；一個被截斷的已開窗保留原始證據。待合法條件重擷取，不能順延一拍假裝準時。 |

**建議 K=2，可選 1–4。** 單次 PSS 遺失仍可連續取樣，連續第二次未確認即退出。K=1 會因一次漏判重做擷取，K=3 會再放行一個未確認槽。K=2 從最後確認的中心到判定失鎖約 1.01 ms。歷史 20 次缺 IQ 仍有 PSS stamp，能用來選 ±32，不能用來估 K 的最佳值。這版採 12/09 要求的「準時開窗、PSS 確認鎖定」，更新了 12/07 草案「本槽有確認才開」的語意。[原草案 §A][prior]

**IQ 有效與前框結束。** 舊 RAM 在 I/Q 同時有效時才寫，讀位址與輸出 valid 則跟 I 路走。TRACK 的有效性須把兩路資料來源與既有 RAM 延遲對齊，包含首次 enable 後的有效歷史；不能單看當拍 I-valid。用本地已送出的最後有效拍／TLAST 判前框結束，XSim 同時觀察下游 p6，驗證此判據涵蓋真正的 demod 完成。若兩者會分岔，或在支援的輸入節奏無法證明 IQ 對齊，先回報，不逕自加跨模組 busy 回授。固定 T 僅在本次 LOW profile 套用；其他 profile 走舊路徑。[RAM 寫入及讀出條件][ram]、[demod FSM][demod]

**有限 burst 是必要邊界。** V3 在送 TX 前 enable RX，收完 drain、配對並 POP stamp 之後才 disable。若只看 RX enable 或只從第一個 PSS 數 N 槽，前者會在串流結束後多開，後者在首槽漏偵測時仍可能補出假尾窗。既有 ILA 也證明閒置時 ARESETN 可能一直為 1。[V3 收發順序][burst]、[閒置與有效訊號][probes]

提案用已同步的實際 RX enable，加上 UPS **最後有效資料串流的電位**界定可開新窗的區間。候選 net 為 `TxUpsampleIFS_5G_IP_0/m00_axis_tvalid`，由 `b2_validOut` 驅動。P3PDUA 的有限 LOW replay 契約已有連續有效拍、最後一拍後轉 idle 的檢查。只在 SSB 增加該電位的觀察輸入；週期與首窗都由 RX 決定。新窗禁用時，最後一框剩餘 IQ 照常流動。這個設計適用本機 TX/RX conducted A/B，未來獨立或雙節點 TX 應另行界定 burst。[TX 實際輸出][txnet]、[有限 replay 的尾端契約][txend]

**施工前第一個可決定去留的量測**是把同一份 TX 向量、真實 TX-valid 與完整 RX detector 放到同一時間軸。量 N=1/2/16/64 的首個／末個合法中心和下一個靜默中心；同步後的 burst 起訖須分別涵蓋合法中心及其 ±32 確認窗，且在第一個靜默中心前已關閉。記錄最小邊界餘裕、跨域延遲、驗證範圍內的接收鏈延遲。掃描 gate 在餘裕內的位置，RX 樣點相同時 marker/tick 須逐拍相同。若基線 net 或界限無法證明，**停在邊界驗證並回報**；不得以 TX 開始時間冒充測距原點，也不得讓第 17／65 個窗進 FIFO。

## 3　最小 RTL 與軟體介面

| 位置 | 核准後的修改 |
|---|---|
| SSB 子件 `packet_sync.vhd` | 從建置釘選版本製作隔離 overlay。新增 RF 域 ACQUIRE/TRACK、17-bit slot 倒數、確認窗與 streak。在原本嵌 marker 及 slotCounter 的共同位置選新／舊脈衝。使用 RF clock 計時，預解碼下一拍的中心及兩個端點。沿用原 IQ RAM。[來源釘選][pin]、[實際舊 RTL][packet] |
| `SSB_TOP_v2_wrp.vhd`、SSB 外層 wrapper、整合 Tcl | 傳入有限 TX-valid、實際 RX enable，接 cfg 和狀態。先在 linked 設計證明 net、時脈及極性，若跨域用單 bit 註冊電位同步；同域則直接用域內暫存器。cfg/統計分別用整組握手跨域。調整 SSB OOC 的埠與父層連線。保留 SSB 到 demod 與 timestamp 的既有連線。[SSB 實例][ssb]、[整合][link]、[既有 CDC／FIFO][tele] |
| `SSB_AXI_LITE.vhd` | 在既有 `0xB0009000` 4 KiB 內用完整 `[11:2]` 解碼下表；保留原來 +00…0C 及 +10…24（含 POP 與 lost）。舊版讀新位置為零。候選映像身分核對後才由目前的 register owner 操作。[AXI 解碼][axi]、[外層地址][addr] |
| 沿用的子件／Host | PSS、AGC、OFDM demod、TX/UPS、stream_manager、A53 drain 及 256 深度 96-bit stamp FIFO 的功能沿用。候選上板前才需以既有流程登錄 BOOT SHA、加入 tracking 設定與驗收讀值；以既有 owner 在 burst 外完成，不另開控制 socket。[demod FSM][demod]、[drain][drain]、[Host census][census] |

以下位址與格式為待核准 ABI。四個新字在基線的完整解碼均未分配。唯讀欄位無讀取副作用。

| 位址 | 欄位與規則 |
|---|---|
| `0xB0009028 TRACK_CFG` RW | bit0 EN、[2:1] K−1。reset `0x2` 即 OFF/K=2；`0x3` 即 ON/K=2。僅 byte 0 的 WSTRB 有效。寫入的是要求值；在兩個 burst 之間、上一框完成後整組套用。 |
| `0xB000902C TRACK_STATUS` RO | bit0、[2:1] 回讀已生效 EN/K；[4:3] 為 OFF／ACQUIRE／TRACK／收尾（0/1/2/3），[7:5] 連續 miss；bit8 記最近一次 burst 是否有資料節拍／未收尾衝突，至下次 burst 開始才清。其餘位元讀零。 |
| `0xB0009030 TRACK_COUNT` RO | [15:0] 確認窗結束且未命中總數，[31:16] 因達 K 失鎖總數。正常結束 burst、停 RX、未完整走完的確認窗不列入 K 失鎖。 |
| `0xB0009034 TRACK_OFFSET` RO | [15:0] 早到確認總數，[31:16] 晚到確認總數；精準命中或未命中均不加，同槽只加一次。兩個字的 16-bit 統計都以 RF epoch 歸零、模 65,536 遞增，在 burst 前後取差。 |

區分 packet_sync 的每次 RX 操作 reset 與 stamp 的硬體 epoch reset；重擷取、切 OFF、正常 disable 不清 seq/tick/lost，也不抹去剛完成 burst 的診斷值。控制位在 AXI→RF 方向以同一個快照套用；RF→AXI 狀態與計數整組更新，Host 在 idle 後雙讀至一致，且只在 applied 值符合時開始下一場。現有 POP 使用獨立寫脈衝。[epoch 連線][link]、[stamp FIFO 與快照][tele]

## 4　時序與建置策略

基線 BOOT 為 `af817d3bc61ef75b37d3619ee2a5a03fe25e57a03d37dee6b33bc57b272ef4cb`，routed DCP 為 `8482b8f5a6d29fe92a503cf83c4ceac746dba737d428e4e609a9aced93c34cfb`。原板 WNS **+0.004 ns**、WHS **+0.009 ns**、TNS／THS 均 0。最差 setup 在 4.069 ns 的 `clk_out2_design_1_clk_wiz_0_0`，由 OFDM ILA read-address 到 BRAM，97.8% 資料延遲在繞線。最差 hold 在 TX UPS FIR。新增的 RX 扇出或重新擺放也有機會改變這兩條路徑。[分區與 DCP][boot]、[setup／hold][route]、[最差 setup 明細][setup]

- 在 RF 域使用局部 17-bit 固定倒數及預解碼，避免把 64-bit timestamp 減法、CSR、統計加法或跨域回應放在 marker→IQ 的路徑。以原輸出暫存級共同驅動資料與 stamp；預先計算控制不增加 OFF 的可見延遲。RF 域跨來的電位只扇出到追蹤決策，統計獨立更新。
- 重建 SSB 一個 OOC，然後做整板 link/opt/incremental place/route。沿用 P3PDU pre-opt linked 組成時，須明確掛回 P3PDUA 的 AGC 子 DCP（`1454c5cf…`），再置換 SSB、連必要的兩個觀察訊號。以 P3PDUA routed DCP 作 incremental 參考。核對其他子件、約束、ILA probes、BOOT 的 FSBL/PMUFW/app 身分；封裝時留存新的 bit、DCP、LTX 和 BOOT SHA。[基線建置 Tcl][build]、[AGC 子件收據][child]
- 整板條件為 **WNS/WHS ≥0、TNS/THS=0**、路由完整，新增的 CDC 有合法同步器、tracking 的資料與控制路徑有約束。報告最差路徑、增量重用率和資源差。若 routed timing 失敗即停並交出 failing path；不放寬 XDC、不改其他子件。

## 5　XSim 計畫與反例

由獨立 scoreboard 標記輸入 IQ 樣點序號，以 RF clock 的物理拍數及已知輸入候選建立預期。分別觀察候選、實際 marker、demod IDLE/PROCESS、兩路 IQ、14 個符號、FFT 輸入/TLAST、stamp 入列及輸出 97,440 B grid。只令 stamp 漂亮、讓資料由別的取樣點開始，必須測成失敗。兩種 CSR 組態都須跑基線相同設定；舊測台曾用 R0=10447，另以 12/08 的實際 R0=10392、R1=30945、demod `0x00392190` 驗證，各自和相同設定的基線比較。[既有 RX 測台][rxtb]、[12/08 讀值][uart]

| 測組 | 刺激及明確通過條件 |
|---|---|
| 舊模式／正常 | OFF 對 P3PDUA 逐拍與逐 byte 等效，包含原有早到反例。ON 用同一 TX 與無抖動 PSS 跑 N=1、2、16、64；首 marker 同拍、其餘精確等距、正常 raw 與舊版相同、seq 無跳號。已知 X 與 COMM 均驗；比較 TX DAC 序列及既有 N=16/64 回歸。[舊版 RX16][rx16]、[RX64][rx64] |
| ±32 與邊界 | 交替 −32/0/+32、同槽多候選、不同首窗相位、六個降級 burst 的 stamp 型態。外側 ±33 做 RF 拍級單元測試，全鏈再用可實現的有效拍（例如 ±40）。窗口含兩端，M+32 當拍命中優先；窗外不計。ON 輸出中心、樣點身分和 seq 全對；相同合成早到在 OFF 可重建 busy 未接納。 |
| 漏 PSS／重擷取 | 第一窗漏、單漏、K−1/K/K+1、漂移出窗、不同 cell、整段無 PSS、失鎖後真 PSS 分別早到／合法。K=1/2/3/4 掃描，逐槽比預期 marker、streak、計數與新的 RF 錨點。K 次確認失敗後禁止再預測；在舊框仍忙時不得重入。 |
| 有限 burst／異常輸入 | N=1/2/16/64，交替 SENSE↔COMM，尾窗缺確認、首窗缺失後才取得鎖、TX 完成至 Host 關 RX 間隔延到 25 ms 以上。每個授權區間最多 N 窗，閒置 stamp=0，舊尾端 IQ/TLAST 完整。掃 TX/RX 時脈相位與 gate 邊界，注入 I/Q valid 氣泡、不對稱、未完尾框；禁止在假樣點補 stamp。 |
| CSR／重設 | AXI 非同步時脈、WSTRB、相鄰位址及不相干高位、active 時改 K／OFF、RX soft reset、epoch reset、計數回繞與 FIFO 滿。確認設定原子生效、FIFO 原 lost/POP 語意、無新增隱性清除。 |
| 相干與通訊 | 檢查 CP1/CP2、每個符號 FFT 樣點和 raw SHA。早晚 8 個樣點在標稱最短 CP 144 之內，但多徑與原 FFT 窗位置仍消耗餘裕；相位斜率與靜態 RD 須用真實 IQ 檢查。PSS 確認不移動已鎖定的取樣位置。COMM CRC、TB/JPEG SHA 與 held-out TX 參考一致。 |

## 6　同卡上板驗收（另行授權）

1. 同張卡、同次開機、同一候選 SHA、4.900 GHz、conducted 10 dB、無天線／放大器。記錄 BOOT/Host/K1、UART、pcap、波形 SHA、CSR requested/applied 與有效授權。先在 OFF 做現行 boot_gate，再於 idle 切 ON/K=2 做 S4 N=16；兩者均須有 16/16 及正常 cleanup。以 S5 N=64 確認長 burst 無多窗。boot_gate 維持原先的 SNR/EVM、極性與靜態 tap 判準，w0 照存。[既有 boot_gate][gate]
2. 用相同 producer、frame101、SENSE N=16、COMM N=2 的 V3 長場做 A/B。建議 OFF 也收 300 個 SENSE 供同分母比較，保留所有故障；正式 ON 驗收為**一場連續至少 300 個 SENSE**。300 輪按已量測 1.781 s／輪僅暖態就約 534 s；依既有規則取足夠的有界授權或現場明確續期。長場前為 300 對 SENSE／COMM 安排足夠留存及空間，避免原始 range bin 或 IQ 在評分前已滾動淘汰。[12/08 長場][phonerun]
3. ON 的 300 個 SENSE 必須 **0 DEGRADED、0 PARTIAL、0 FAULT**。至少 **4,800 份 raw、4,800 筆實際 stamp、4,500 個 burst 內相鄰差值全部恰為 123,776**，每一個 burst 分別核算。另查每筆 seq、lost=0、無尾窗殘留、drain sent=received=raw=N、DONE32 增量 16/2、RD 產品及 COMM CRC/JPEG SHA。COMM 同樣檢查其兩窗間隔與數量。把 early、late、miss 及 K 失鎖的計數差與資料完整度分欄記錄，可辨識「曾靠預測度過漏 PSS」的場次。若 300 前終止或無法還原分母就記未達，不剔除壞 burst 拼滿 300。跨 burst 的 TDM 空檔保留實際 tick；現有 V3 census 的 ±64 容忍不能取代這個逐筆精確驗收。[V3 census][census]
4. **跨 burst 的 range 原點另作配對。** 使用現有相同 DMRS、窗函數、1740-bin range IFFT 和相同峰值選法。取畫圖平移前的 bin，計算帶正負號的最短環狀差。12/07 兩場 `COMM w1 − 前一 SENSE w15` 共 32 對，範圍 **−6…+5 bin**、中位 −0.5、|差| 的 p95 5.45 bin。相鄰 SENSE 的整 burst 峰值，限同場共 30 對，也是 −6…+5、中位 +0.5、|差| 的 p95 5。OFF/ON 分別以兩種口徑報 min/max、中位、|差| p95、|差|≤1 的比例和有效分母；w0 分列。另保留 conducted 未平移 RD 之 Doppler 峰值及相位。每個 burst 都重新取得首個 PSS，因而槽內等距並不保證跨 burst 原點漂移也會消失。[逐窗對照][rangecomm]、[SENSE 峰值][rangesense]

## 7　工時與四天停損

T0 為操作者核准施工的時間（台北時間），截止 T0+96 小時。下表是經過時間預算，模擬與工具等待計入四天。

| T0 起算 | 工作及交件條件 |
|---|---|
| 0–12 h | 核對建置身分、兩個觀察 net、時脈、有限 TX-valid 的首尾餘裕；先做第一節反例與 burst 邊界試驗。若無法可靠區分末窗與靜默，立即回報。 |
| 12–32 h | SSB 局部 RTL、原子 CSR、單元 XSim、K 與切回 OFF 的逐拍比對。 |
| 32–56 h | 完整 N=2/16/64 鏈路、資料逐字及漏窗／重擷取反例。保留失敗向量。單元結果出來後可準備 OOC 輸入。 |
| 56–80 h | 一個 SSB OOC 加整板 incremental implementation，檢查路由、setup/hold 及變更範圍。任何 routed timing 不收斂即停。 |
| 80–96 h | 對齊 XSim/routed/image 的來源 SHA、封裝與分區回讀，交付 XSim 分母、時序及待上板映像，預留交接時間。 |

到 T0+96 h 若未同時取得完整 XSim 通過、整板 timing 通過及可核對身分的映像，停止施工，交出最後成功步驟、失敗或未完成項、工具收據與重現輸入。排隊與失敗不重設期限。既有 P3PDUA 是退路；硬體驗收在另一個授權場次進行。

[prior]: ../rx_tracking_proposal_001/PLAN.md
[loss]: ../../../results/analysis_20261208_001/DEGRADED.json
[ila]: ../../../results/analysis_20261208_001/ILA.json
[cal]: ../p3_lab_20261208_P3PDUA_boot1/P3PDUA_20261208_BOOT01_ILA_S4_05/CALIBRATION.json
[filewin]: ../tdm3_20261208_195713/p3_run/Burst_13/WINDOWS.json
[phonewin]: ../tdm3_phone_20261208_215813/p3_run/Burst_93/WINDOWS.json
[pss]: ../p3p_build_001/HELIX_exact4900_bwlow_rx6_atomic_candidate_016/HELIX_exact4900_bwlow_rx6_atomic_candidate_016.gen/sources_1/bd/design_1/ipshared/9ecb/src/SSB_TOP_v3.vhd#L222
[cellid]: ../p3p_build_001/HELIX_exact4900_bwlow_rx6_atomic_candidate_016/HELIX_exact4900_bwlow_rx6_atomic_candidate_016.gen/sources_1/bd/design_1/ipshared/9ecb/src/PSS_DETECTION_TOP.vhd#L343
[ram]: ../p3p_build_001/HELIX_exact4900_bwlow_rx6_atomic_candidate_016/HELIX_exact4900_bwlow_rx6_atomic_candidate_016.gen/sources_1/bd/design_1/ipshared/9ecb/src/packet_sync.vhd#L115
[packet]: ../p3p_build_001/HELIX_exact4900_bwlow_rx6_atomic_candidate_016/HELIX_exact4900_bwlow_rx6_atomic_candidate_016.gen/sources_1/bd/design_1/ipshared/9ecb/src/packet_sync.vhd#L149
[ssb]: ../../src/rtl/p3plus/SSB_TOP_v2_wrp.vhd#L407
[stamp]: ../../src/rtl/p3plus/stamp_from_trigger.sv#L5
[burst]: ../demo_prep_003/native_final/burst.hpp#L45
[probes]: ../ila_demod_busy_plan_001/PROBES.tsv#L7
[txnet]: ../../src/rtl/p3plus/TxUpsampleIFS_top_wrp.vhd#L295
[txend]: ../../src/rtl/p3plus/p3_event_bridge.sv#L59
[pin]: ../../src/rtl/p3plus/prepare_rx.py#L38
[link]: ../../src/rtl/p3plus/link.tcl#L29
[tele]: ../../src/rtl/p3plus/telemetry.sv#L16
[axi]: ../../src/rtl/p3plus/SSB_AXI_LITE.vhd#L373
[addr]: ../../src/rtl/p3plus/design_1_SSB_TOP_v3_0_0.vhd#L322
[demod]: ../../../research/HELIX_RX72_IDLE_VALID_BOOT_CANDIDATE_BUILD_001/ooc_functional_repair_001/candidate/project/HELIX_exact4900_bwlow_rx6_atomic_candidate_016/HELIX_exact4900_bwlow_rx6_atomic_candidate_016.gen/sources_1/bd/design_1/ipshared/981b/src/OFDM_demod_TOP_v3.vhd#L197
[drain]: ../../firmware/p3pd/drain.c#L58
[census]: ../demo_prep_003/window_census.inc#L9
[boot]: ../p3pduA_agc_fix_001/BOOT_MANIFEST.json
[route]: ../p3pduA_agc_fix_001/ROUTE.json
[setup]: ../p3pduA_agc_fix_001/worst_setup.rpt
[build]: ../../src/rtl/p3pdua/build.tcl#L49
[child]: ../p3pduA_agc_fix_001/BUILD_INPUTS.json
[rxtb]: ../../tests/rtl/p3pdua/rx.py#L70
[uart]: ../p3_lab_20261208_P3PDUA_boot1/uart.tsv#L24
[rx16]: ../p3pduA_agc_fix_001/RX_normal16.json
[rx64]: ../p3pduA_agc_fix_001/RX_normal64.json
[gate]: ../../runbooks/p3_p0/BOOT_GATE.md#L15
[rangecomm]: ../fullgrid_rd_20261207_001/products/COMM.tsv
[rangesense]: ../fullgrid_rd_20261207_001/products/SENSE.tsv
[phonerun]: ../tdm3_phone_20261208_215813/TIMING.json
[nrsearch]: https://www.etsi.org/deliver/etsi_ts/138200_138299/138213/17.04.00_60/ts_138213v170400p.pdf#page=11
[nrtrack]: https://www.etsi.org/deliver/etsi_ts/138200_138299/138214/17.04.00_60/ts_138214v170400p.pdf#page=52
