# HELIX 重建 C 設計與驗收計畫

2026-12-01（臺北）。**設計起點是 B002；正式參考與回退仍是重建 A。** C 先解開 TX/RX 開機 epoch、增加 PS 可讀的就緒與 C17 觀測，再處理具名 methodology 警示和 DSP 路徑。下列驗收是後續工作，本輪只查閱既有 RTL、XDC、報表及雜湊。**B4.1 由 Codex 建置，須等 Claude Code 獨立複審通過才可上板**；既有 Codex 複審是交付證據。B4.1 沿用 A 的 PL，C 的設計與其上板分開決策。[B002 驗收](../codex_rebuild_b_signoff_001/REPORT.md) · [B4.1 分區](../lab_20261130_001/boot/BOOT_B41_MANIFEST.json) · [既有複審](../codex_b4_review_002/REVIEW.md)

交付前已見 Claude Code 對 BOOT `97083f92…` 發出獨立複審，結論為「有條件可上板」。K1 要求寫卡後、卸載前用 O_DIRECT 讀回並核對完整 SHA；現場依 K1–K4 與當次授權辦理。這項判定只涵蓋 B4.1 的控制讀取。[Claude 獨立複審 §8](../claude_b41_review_001/REVIEW.md)

## 1　凍結起點與 GPIO 新判準

| 物件 | C 要看的身分或數值 |
|---|---|
| B002 routed DCP | `e45703227ee1a8c7676416f5a7053abdd7e48babbcb2273ed81f89f9c4b7e19c`。WNS +0.003、WHS 0.000、WPWS +0.129 ns，280,257/280,257 條需繞線的 nets 已全繞。 |
| B002 實際輸入 | 117 個 mount 逐一比 SHA，含 B002 的 stream manager `0b64f6b9…`。closure.xdc 為 `8e5bf268…`，EFFECTIVE.xdc 為 `d3638f6d…`。由 board/MANIFEST、RECIPES 依序套 A、B overlay，再疊獨立的 C overlay；每個換件保留前後 SHA、合成讀入清單與最終 link 身分。 |
| 正式參考與歷史 | A 為 `c213540ad1737cffcf89255347884d56bac06f1eed46e58d56acb13fb643e4dc`。B002 原判定 18/19、methodology FAIL 的 GATES.json 保留，SHA-256 `ea76c374c45d68df25f3e6a53a9009bf16387d45d40ab52c87c47c3989507c2e`。 |

**GPIO 新判準（已決定，供 C 及後續驗收）。** 同時要求「缺 output delay 且沒有使用者例外」為 0，以及「缺 delay 但有例外」的端點集合恰為 `GPIO_0_tri_o[0]/C11`、`GPIO_0_tri_o[1]/B12`，兩者 LVCMOS12。維持 SPI SDO 讀回取樣窗內選擇線穩定的契約，逐一核對生效的 false path、實際 writer 與順序；若用途改變，重開板外時序分析。保存工具原始 headline（B002 為 2）、分項、具名端點及 TIMING-18。B002 的保存報表符合新判準，本決策沒有改寫舊 FAIL 或升格 B002。[實際子件](../codex_rebuild_b_signoff_001/LINK_A_B.tsv) · [原始關卡](../codex_rebuild_b_signoff_001/GATES.json) · [check_timing](../ps_board_113_integrated_rtl_rebuild_b_002_gates_001/work/CHECK_TIMING.rpt) · [GPIO pin](../ps_board_113_integrated_rtl_rebuild_b_002_gates_001/work/GPIO.tsv) · [A、B overlay 入口](../../board/rebuild_b/OVERLAY.tsv)

## 2　TX 與 RX native cold qualification

採四檔合併草稿 `765de034…`。在 TX 與 FFT/RX 的 `legacy_reset_lifetime.sv` 保留共用參數預設 0，只在兩個 native mount 的 `helix_fft_native_lifetime.v` 指定 262,144。兩實例在 PS 設定域看經同步解除的 release、冷事件已清後的**連續有效拍數**，約 2.62 ms。未滿窗又 reset 就重新計數，首次 armed 後則保留原本的非同步故障鎖存、RF 端 release 與真正 warm reset 行為。TX 的過早 epoch 可經 owner 的 F_RESET 進 watchdog F_REQUEST；RX 早起可留下 FCG1 F_RESET，晚起則可能 FCG1 沒有 fault 卻無法應答。只驗 PFS1 沒有 emergency 會漏掉後者。[四檔 diff](../../firmware/rebuild_c_drafts/TX_RX_COLD_QUAL.diff) · [TX 機制與板級模型邊界](../codex_f1_mechanism_001/REPORT.md) · [RX 實際讀取與故障組](../codex_rebuild_b_plan_001/rx01/JUDGMENT.json)

| C 候選靜態／模擬驗收 | 預期 |
|---|---|
| 舊 FSBL 高低脈衝，ADC 與 DAC 時脈分別早起、晚起；另測 F1 單次釋放 | 每側 guard 首次只開一次，FCG1 的真實 AXI 讀取有握手、RRESP=OKAY、ID `0x46434731`、fault=0。保留舊序列可有 F2 記憶位的結果 `0x53470120→0x53470121`，F1 為 `0x53470100→0x53470101`。同時查 TX owner、watchdog、RF causes 與首因 bank。 |
| N−1、N、N＋1 拍與同步解除邊緣；短 reset、停鐘後再恢復、warm reset 在首筆軟體讀取前及進行中的 AXI／seal 時發生 | 分開記 raw、同步 release、count、armed 的實際 edge。資格窗內不開新 epoch；資格完成後 reset 必須撤銷 guard、保持 fault，舊交易不能在新狀態下成功。停鐘期間保留既有異步捕捉，需時脈的診斷按域標記。 |
| OOC 與整合 | TX、RX native 各重建一件，核對 counter 寬度、初始化、同步級間 setup/hold、新 reset 的 recovery/removal。用 FCG1、PFS1、TX owner 的實際連接驗證。B002 各子 DCP 的 SHA 取自 link 清單。 |

既有 TX 草稿 5/5、RX 情境 11/11 是模型中的不同分母。若將來合法舊 FSBL 的第一次高平台也能長過資格窗，單憑時間無法區分 cold 與 warm；此時保留 F1，回到交棒訊號設計。F1D 的 55.5 ms 是軟體計時間隔，PL 腳位在整段的電位仍未量到。[TX、RX 驗證邊界](../codex_rebuild_b_plan_001/REPORT.md)

## 3　PFS1 ready CSR 與 C17 觀測

**0xB0030204 的介面依既有草稿凍結。** 由 PS → M25 → PFS1 的本地 AXI slave 回覆。HPM1 用 PS 暫存器輸出 armed 和 bridge fault；PFS1 分開以三級同步器取樣實際的 run_udp_resetn 和 HPM target_resetn。讀值為 `0x52440100 | flags`：bit 0 UDP release、1 HPM startup_armed、2 target release、3 bridge fault、4 PFS IRQ；低 byte 的 bit 5–7 保留 0。PS clock 走動、M25 已解除 reset 且前筆 R 已消費時，本地接受 AR 後即產生回覆；RREADY 背壓期間 RDATA/RRESP 穩定。合法讀取無副作用。FW 以已知 C 映像白名單、有限等待時間讀低五位，`0x07` 只代表所列狀態已被觀察。target 隨時可能退出，其他 slave 的 timeout／ATB 仍需獨立處理。A、B002、B4、B4.1 均禁止試讀此位址，舊解碼可鎖存 local fault。[六檔 diff](../../firmware/rebuild_c_drafts/READY_CSR.diff) · [舊解碼第 49–84 行](../../board/rebuild_a/rtl/helix_pfs1_0/platform_status_csr_emio_feedback_candidate_002.sv) · [既有 34 項 XSim 檢查](../codex_rebuild_b_plan_001/ready01/RECEIPT.json)

**C17 採 fail-safe 並增加故障後可讀性。** 保留 armed 後 raw reset 的非同步置位、run_udp/run_rf 停機、不可軟體清除的首因、既有 veto 和 snapshot。新增的診斷線只能進 PS 觀測端；比較 B002/C 的 fault→release、permit→寫入／publication 邏輯錐與時序。單純丟 block lock、GT 產生 RX reset、時脈停止是三個獨立事件；純停鐘且尚未觸發原 fault 的行為按基準保留。建議 C 用另一個 **RO word +0x20C**，沿用 +0x204 ABI 與既有 +0x208 非法位移反例。+0x20C 是本計畫的提案，須先完成全位址解碼與 FW 白名單核對。[raw tap／release／首因](../../board/rebuild_a/rtl/helix_pfs1_0/platform_fault_fence_shared_s02.sv) · [目前未接出的 block_lock，第 669 行](../../board/bd/cwd/udp_stack_0/overlay/udp_stack_64b_top.v) · [GT reset 請求與 block lock](../../board/bd/cwd/udp_stack_0/seed_eth/hdl/eth_10g_v1_0.v) · [既有負例，第 61 行](../codex_rebuild_b_plan_001/ready_tb.sv)

| C17 觀測量提案 | 來源、有效性與讀法 |
|---|---|
| tap_armed、三個 raw sticky 位元、snapshot_valid | 從現有 tap 的 armed 本身與 UDP／RX／RF 各鎖存輸出觀測。跨域逐位同步讀取獨立旗標，保留原 448-bit bank 的握手與 first cause 優先序。多個旗標近同時到達時回報並存，先後順序未知。 |
| RX、UDP clock 各自的 seen/fresh | 建議以持續運作的 PS clock 發出單一 outstanding toggle challenge，在各自真實 clock 回送同步 ACK；每個域分開記錄「尚無有效 ACK／近期 ACK／已過期」。初始化 ACK 不得算一次活動；重新啟動需看到新要求的回覆才恢復 fresh。在 PS 拍數中，過期門檻須容納一次最慢輪詢間隔、完整 CDC 往返與相位裕量，並小於診斷允許的最長過期時間。掃門檻前後各一拍；長時間逾時後的遲到 ACK 不直接恢復 fresh，須再完成一輪新 challenge。在 PS clock、M25 reset 或匯流排失效時，讀取本身不可用。 |
| PHY block lock、RX watchdog reset request、實際 RX reset | block lock 的最後同步電位須連同 RX freshness 解讀；對短 request 在來源域設單調 sticky 見證再同步。真正 armed 後 RX reset 由既有 raw bit1 見證，避免以 PS 輪詢捕捉脈衝。PHY 沒有能代表實體 SFP carrier 的輸入時保留 UNKNOWN。診斷 sticky 僅在重新配置時清除。 |

建議新 word 的低位依序配置為 b0 armed、b[3:1] raw[2:0]、b4 snapshot_valid、b5/b6 RX seen/fresh、b7/b8 UDP seen/fresh、b9 最後 block lock、b10 reset request seen、b11 RX reset 有效的同步電位；高位另定版本標記。PS 同一筆 AR 鎖住整個回覆，此字是不同同步延遲的觀測值。PHY 和 UDP clock 被停掉時，PS 仍能讀 ready、raw sticky 與過期狀態。待 link 恢復，armed 後的既有 terminal fault 持續，新 grant、RAM 寫入及 publication 仍被擋。自動重訓後恢復服務屬不同契約。[C17 取捨與事件順序](../codex_b4_review_001/REVIEW.md)

**整合與負例。** 重建 HPM1、PFS1，更新 IP ports、component 記述、wrapper/stub、BD 與上層 netlist；若採上述 PHY 見證，另重建 udp_stack 並在正確 RX/UDP 域接線。用完整 M25、real HPM1 reset、實值 qual、RREADY 背壓、連讀、未對齊、未知位移測試；有效 strobe 寫入 RO 須依舊契約報錯，零 strobe 保留 no-op。以舊 bank、nonce、masks、IRQ 做讀前後對照。C17 交錯 armed 前後、失鎖但 clock 在走、reset pulse、兩域獨立停／復、同時 PS/ATB/watchdog fault、LWE ACTIVE／DONE 未 retire 及在途 grant。先前合法 grant 依既有本地 veto 順序驗收；禁止本地 veto 生效後新增寫入／發布。記錄首因有效前後、fresh 過期與資料不足，各自立項。新 probes 的跨域首級與 normal timed 後級皆需具名 CDC 核對。

## 4　PDRC-190 與 TIMING-28

| 項目 | C 的最小變更 | Routed 關卡 |
|---|---|---|
| PDRC-190，2 筆 | 只處理 Ethernet RX FIFO 的 bad_frame、good_frame 各自 sync2→sync3。B002 的來源分別在 SLICE_X12Y301、SLICE_X10Y298。保留 ASYNC_REG、級數、原時脈與功能。先查兩級 fanout、控制集合、SLICE 相容性及 incremental reuse 是否固定住兩級；對這四個 FF 優先做局部相對同 SLICE 放置，依合法性選位置，維持兩條鏈彼此獨立。 | 讀回四個具名 FF 的實際 LOC/BEL、C→D data delay、setup/hold 與相關時脈。原兩鏈 slack 分別為 +5.914/+0.062、+5.900/+0.136 ns。目標是兩條都同 SLICE、這兩筆警示消失，無新同步鏈退化；另核對解析時間，無器件參數與切換率時 MTBF 保留 UNKNOWN。無合法位置則保留風險交決策。 |
| TIMING-28，3 筆 | 改 B002 clock-group XDC 的 selector，用 `get_clocks -of_objects [get_pins <精確 GTYE4_CHANNEL 輸出腳>]` 分別取得 RXOUTCLK、TXOUTCLK、TXOUTCLKPCS；由 B002 CLOCK_PROPS.tsv 定位三腳，每腳與 clock 均恰一個。沿用 RX 對 {TX,TXPCS} 關係。 | 比對 source pin、GT cell/channel、master clock，週期依序 6.400/6.400/6.206 ns。三筆警示及 TIMING-7 應為 0；保留 39 個具名 GT 配對展開 min/max 的 78 keys、四個 row15 CLR、兩方向 FIFO 6.4 ns skew、CE 與同步後級正常分析。TX 與 TXPCS 間原有關係維持。 |

兩項均可先沿用原子 DCP，在整板約束／實體實作驗證，無需改 GT IP 或另建 primary clock。C 的其他功能若改了層級，依同一來源 pin／端點重新建立對照。仍單列既有 TIMING-9、MTS TIMING-2/4、PL SYSREF 的外部 min/max 資料缺口。[原警示第 10048–10075 行](../ps_board_113_integrated_rtl_rebuild_b_002_gates_001/work/METHODOLOGY.rpt) · [三個 clock 的 source、master 與週期](../ps_board_113_integrated_rtl_rebuild_b_002_gates_001/survey/CLOCK_PROPS.tsv) · [B002 後級路徑](../ps_board_113_integrated_rtl_rebuild_b_002_gates_001/work/SYNC_DOWNSTREAM.tsv)

## 5　DSP vt_single_sync，先處理 SSB_LBM

以下是從 B002 的 EXC_RECORD、EXC_PATHS 與 effective XDC 交叉取得的 **14 個 -from scope**。表中為同時脈報表筆數、其中 datapath >4.069 ns 的筆數、最長 ns，每個 endpoint 僅記所選最差路徑。原 false path 下沒有可判定 setup 違例的 slack。對每個 scope 的配對 **-to** 也要審，否則移除末級 -from 後，首級→次級仍可能被 -to 蓋住。[原始逐例外表](../ps_board_113_integrated_rtl_rebuild_b_002_gates_001/survey/EXC_RECORD.tsv) · [原始逐路徑表](../ps_board_113_integrated_rtl_rebuild_b_002_gates_001/survey/EXC_PATHS.tsv) · [篩選實作第 124–135 行](../../tests/rtl/rtl_rebuild/rebuild_b_signoff.py)

| IP／B002 例外 ID | 同鐘／超界／最長 ns | 首查端點及處置方向 |
|---|---:|---|
| SSB_LBM／39 | 858／232／5.249 | 長度設定通往 payload、FSM、ready 與資料 CE/D；先拆設定擷取與執行比較，詳下。 |
| OFDM_MOD／36 | 247／24／4.598 | 先還原 dataOut_im 正常 STA；查 mode 生效邊界與輸出資料／valid 對齊。 |
| TxUpsampleIFS／32 | 1,353／5／4.142 | 最長到**子件外** owner_allows_commit、faults；保留同拍 veto、grant 和 commit 優先序。先做單拍收斂／上游控制預解碼。 |
| FILTER_DS／49 | 327／3／4.220 | 查跨階層 BRAM WEA；若需暫存，要同時對齊位址、資料及有效位，保留停寫邊界。 |
| packetizer_RT／2 | 337／0／2.811 | FSM CE/D，保留每一合法 slot 僅一次 start。 |
| SSB_TOP_v3_write_tag／4 | 325／0／3.323 | 相關器資料 CE 與 tag／valid。 |
| rx_controlled_buffer／6 | 33／0／0.829 | fifo_full 與同步兩級；驗 full、背壓、reset。 |
| OFDM_demod／8 | 76／0／2.371 | symbol counter 同步 reset 與 frame 對齊。 |
| demapper／34 | 145／0／2.270 | 計數與資料 CE，核對 symbol／bit 輸出。 |
| PTRS／51 | 414／0／3.099 | 估計暫存器 reset 與有效樣本。 |
| MMSE_EQ／53 | 70／0／1.570 | wrEn 與 FSM，核對資料更新時點。 |
| LDPCdecoder／55 | 586／0／3.297 | valid 鏈與 CB 邊界。 |
| CFO_correction／58 | 203／0／2.161 | AXIS 輸出 I/Q 與 valid。 |
| CE_5G_NR／60 | 220／0／3.583 | nVar 與估計鏈；核對 DMRS/RE 座標及有效資料。 |
| **總數** | **5,194／264** | 4.069 ns 是本表統計門檻，各路徑仍以實際 launch/capture 邊緣、時脈及角落簽核。 |

**SSB_LBM 的首個判別實驗。** B002 實際掛載 SSB_LBM DCP `63eb83ae…18054`；本輪依其溯源紀錄重算 9/9 來源 SHA 相符。232 筆超界紀錄均由 `b1_fg1[2].vt_single_sync_inst_1/dff_reg[1]/C` 啟動，163 到 CE、69 到 D。最慢到 `b2/PAYLOAD_i_reg[3]/CE`。AXI slv_reg0 傳至 b0_TX_control，逐 bit 同步到 m00_axis_aclk，bits 15:0 提供 payload 長度、18:16 提供餘數。TX_BLOCK_TOP_v2 在送資料的 FSM 逐拍比較 PAYLOAD_i 與長度，影響計數、ready、last 及 I/Q 選擇。bit 2 是這份最差路徑表的共同來源；需展開其餘位元、同一端點的其他 launch 與 reconvergence 才能選修法。[子件來源第 85 列](../ps_board_113_integrated_rtl_rebuild_004_provenance_002/PROVENANCE.tsv) · [AXI 寫入第 254、415 行](../../../fpga/IP_REPO/5G_TESTBED/SSB_LBM/src/TX_BLOCK_AXI_LITE.vhd) · [同步與欄位第 228、355 行](../../../fpga/IP_REPO/5G_TESTBED/SSB_LBM/src/TX_BLOCK_TOP_WRP.vhd) · [FSM 第 186–268 行](../../../fpga/IP_REPO/5G_TESTBED/SSB_LBM/src/TX_BLOCK_TOP_v2.vhd)

1. **先恢復可分析性。** 在受控分析副本逐 IP 移除寬泛 -from/-to；依實際異步來源，只對真正首級 D 選擇合宜 CDC 約束。第一級 Q→次級 D、末級 Q→同域使用者全部回到正常 setup/hold。多位元長度／餘數須證明原子性，逐 bit 兩拍同步本身沒有整字一致性保證。逐 path group 保存 start/end pin、clock、consumer CE、跨 IP 負載、寫者、reset、優先級、有效例外和 uncovered/timed/ignored 分母。每個 scope 先給正常單拍 STA 一次判定機會。
2. **何時可以 multicycle。** 僅在可證明 launch 後第 N 個目的邊緣以前，所有有效 consumer 都不能取用新值，且整字穩定到取樣後，才對精確的設定擷取 FF 配對給 MCP。須列出 capture enable／commit 或 req/ack、第一個合法取樣 edge、N 的來源、同一目的所有寫者／模式、reset／abort 規則；用 assertion 掃任意相位和最短合法連續更新。同一時脈、同緣的一般情形核對 setup N 與配套 hold N−1，對照改前後的邊緣報表；相異或相關時脈需另推導。僅軟體通常很慢、或 `ceil(5.249/4.069)` 都不能成立。目前沒有任何一組已核准 MCP。
3. **何時改 RTL。** SSB 優先評估在已定義的交易開始邊界，把完整長度／餘數一次載入 active profile，直到結束／取消；跨域可用 held-data + req/ack，先明定運行中寫入的既有語意和下一個生效邊界。逐拍使用的長度比較、資料 CE、ready、last 保持單拍；若 slack 仍負，先試預計算終點／剩餘拍數、局部複製同值控制或切分比較。必須新增一拍時，讓 data/valid/keep/last、背壓、計數與 grant/cancel 同步推進。同步器級間、首拍即使用的設定、流控、reset、fault、RAM 寫入或 veto 不因設定更新稀少而放寬。若流水線會推遲禁止寫入的契約，改上游結構或停在該候選重新設計。
4. **驗收與 Q3。** 以 B002 子件為對照，先用可辨識的 lane/序號及獨立 scoreboard 驗 beat、I/Q 排列、首尾／餘數、單格／連格、最低合法長度與邊界、下游背壓、傳送中背靠背更新和 reset/stop。刻意以跨 bit 進位的兩組合法長度檢查混合字。再用保存的 Q3 4096-byte fixture 對照已接受的載入資料、ssbIn 與同交易的 grid 輸出，區分載入、長度、封包邊界及時序假說。Q3 的現象與 232 筆之間的因果仍 UNKNOWN；RTL XSim 驗功能，C 的 routed STA 驗時序。其餘 13 IP 依表採同一分類流程；有新 latency 的 IP 另驗對應功能與系統序列。**未分類、無證明 MCP 或仍隱藏的同鐘路徑均阻擋進 TX 階段。** [Q3 fixture 與物理界線](../../docs/LAB_HOST_READINESS_20261129.md) · [原 scoped XDC](../../../fpga/IP_REPO/5G_TESTBED/SSB_LBM/src/constraints.xdc)

## 6　整合順序、輸出與升格條件

| 階段（後續另行授權） | 可獨立完成的工作 | 進入下一階段所需證據 |
|---|---|---|
| ① 基線與設計定版 | B002 的 117 個 mount、overlay、製作來源及 BD/XCI 對照；分開定稿 cold qual、ready/C17 ABI、DSP 擷取契約及 GPIO 新判準。 | 逐項列預期換件、介面連線、允許改動的時序例外；以 BOOT manifest 的 PL 分區身分選擇 CSR 白名單，同一板號可載入多版映像。 |
| ② 單元／跨域功能 | 先做 native 與 PFS/HPM/PHY 測台、計時邊界；DSP 首件用 SSB_LBM，依量測決定各 IP 是否改 RTL。 | 有具體反例的 B002 對照、候選逐值結果、試次與時脈／角落、各事件的單一交易身分。只調整 XDC 的項目以 STA/CDC 量測。 |
| ③ OOC 與 native 整合 | 兩個 native、HPM1、PFS1、引出 PHY 診斷的 udp_stack 及有 RTL／封裝 XDC 變動的 DSP 子件才重建。對新增 ports 重生所需 BD 上層、stub/IP 產物，確認無黑盒／懸空；其他子件逐 SHA 沿用。 | OOC compile order、實值參數、子件與 top manifest、每個換件差異。以 B002 routed 作 incremental reference 做整板 link/opt/place/route，記實際 reuse；OOC 或舊 DCP 的數字不可代替 C 的整板報表。 |
| ④ 整板候選／決策 | 用新 evidence root 保留 C 自己的 DCP、effective XDC、端點表、完整 STA/DRC/CDC/methodology、讀回與功能 diff。 | 下列項目都有判定才交付候選；升格由使用者決定。 |

**整板放行矩陣。** (a) 零 routing errors、setup／hold／recovery／removal／pulse-width 全數通過，固定路徑與 DRC 比對。(b) 承接 A 九關、B002 的具名 66 BRAM、ADC PIP、692 bank 記錄、32 watchdog windows、F2、row7、veto 44 ENARDEN＋104 有效 WEA。veto ≤3922 ps 才沿用舊覆蓋；3922 ps 以上且 ≤4069 ps 需以新上界驗 816 案；超過 4069 ps 或端點缺漏即停。(c) 保留 B002 第 7 列兩鐘相位 32 案及 027 兩份 97,440-byte 數位格的身分比較，針對 C 新候選做對照，歷史實驗與 RF claims 保留。(d) 三種 waiver 視圖逐端點比對、無非預期新 Critical，查 PDRC-190、TIMING-28、GT/FIFO 絕對到達與 skew、新 GPIO 判準；每一 DSP 例外變更附具名證明，報告所有殘餘警示。(e) C 的啟動、ready、C17、DSP 交易回歸完整；功能 PASS、routed signoff、實板資格分開記錄。任一硬性條件未滿足則留候選、列出失敗端點與影響，正式參考繼續使用 A。[B002 機讀關卡](../codex_rebuild_b_signoff_001/GATES.json) · [B002 數位兩格比對](../rebuild_b_027_regress_001/RECEIPT.json) · [veto 判定器](../../tests/rtl/rtl_rebuild/veto_gate.py)
