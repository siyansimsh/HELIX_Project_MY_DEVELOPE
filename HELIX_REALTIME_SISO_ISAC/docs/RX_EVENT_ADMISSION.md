# RX event admission 候選與差分證據

975-source 候選處理 RF 同拍控制路徑：tap event → Context current fault → capture fence → producer BRAM write enable。968-source standalone routed 基準為 RF setup WNS −0.265 ns、148 個違例端點；路由完成、hold 違例為 0。這是獨立模型，尚未綁定實際 RFDC／PS／PHY clock、reset 或 I/O。

## 變更與成立條件

新增六個隔離模組：`rx_window_context_admission`、`rxs1_admission_capture_fence`、`rxm1_admission_producer`、`rxs1_admission_session_candidate`、`rxs1_admission_register_candidate`、`rxr1_admission_context_mac_path_candidate`。只有完整 Context/MAC 候選 top 改用它們，原 guard／fence／producer／session／register／network 模組保留，供既有路徑與差分比較使用。

候選以 `event_fire=1` 為條件預先計算資料接收資格，並讓最終 `event_fire` 只在出口合併。沒有新增 pipeline cycle，沒有放寬 RF period、設置 multicycle 或切斷故障路徑。

- Context guard 的實際 `current_error`、fault bits、enqueue／retire、timeout、counter、ordinal、held Context 及全部 sequential updates 保留。額外 admission predicate 用原始 `event_sof` 取代 `event_fire && event_sof`，不將當拍 upstream error 再串入該計算。
- 在實際 `event_fire=1` 時，tap 定義保證 `tap_source_faults=0`；guarded VHDL core 的 output valid 經 `core_resetn` 遮罩，`core_input_fault` 亦必為 0。設定與已同步 network fatal 仍直接加入 admission predicate，不會延遲到下一拍。
- 因此，在有效 event 上，新的 `source_admission_fault` 必須與實際 `source_faults!=0` 相同。沒有有效 event 時，admission predicate 可不同；診斷、fault latch、bank response 一律使用原實際 fault vector。
- Capture fence 保留原診斷 `current_error`。其輸出以 event 為真時計算的資格合併，不能改變 `selected_fire`。START／STOP／reset／nonce／cookie／exhaustion 仍參與同拍判斷。
- Producer 只在 RAM write predicate 使用 admission fault；所有故障與 abort ledgers、bank 狀態、資料格式、序列與輸出狀態更新使用原式。`input_fire=1` 時，admission fault 與原 source fault 零值判斷必須一致。

這是條件式組合邏輯的等價論證與模擬證據，不是 formal verification 工具證明。未驗證的條件不能由離線 PASS 推成實板保證。

## 固定 profile 與計數單位

原任務固定 1,740 個 active subcarriers。參考 core 的 NFFT=2,048、SSR=2；一個 64-bit export word 為 little-endian int16 `I0,I1,Q0,Q1`，含兩個複數子載波，因此每 symbol 的 870 words 對應 1,740 個 active subcarriers。每 grid 為 12,180 words／24,360 complex samples／97,440 bytes，涵蓋 14 symbols；兩筆本次 Host `.bin` 的實際大小與保存 SHA 均核對。

`PROFILE_WORD_SAMPLE_AUDIT_001.json` 固定原任務、core、tap、producer、numeric reader、schema、fixture 與兩筆本次 Host bytes。模型名義關係為 245.76 MHz × 2 complex samples/word ÷ 8 cycles/accepted word ÷ 2,048 = 30 kHz SCS；這是模型設定的一致性核對，沒有新增實體取樣時脈、RF profile 或數值解碼資格。後續紀錄須區分 words 與 complex samples。

## 已保存的證據

| 身份／結果 | 證據與範圍 |
| --- | --- |
| 968 routed 模型 | `rx_context_model_pnr_001/SAVED_RESULT_AUDIT_002.json`；43,867/43,867 nets routed、routing errors 0、hold 0 違例；setup 仍失敗。兩項 vendor FIFO LUT 與一項 no-routable-loads DRC warning 保留。 |
| 968 routed scoped CDC | `rx_context_model_route_witness_001/TERMINAL_AUDIT_001.json`；1,951 個來源、1,965 條直接 timing paths、243 個常數目的端，完整覆蓋 2,208 個目的端；14 個 alias。166 個裁切 FF 均有 INIT0/GND 證據，包括 RF 160 與 AXI-lite AW/AR 各 3。兩個 origin WAIT_RETURNED=0；原 P3 零新增開檔。 |
| 975 差分單元 001 | `rx_context_admission_units_001`；測試 task 引用了後宣告的 `phase`，編譯失敗，未進入模擬。收據、來源快照與兩個實際非零 origin waits 保留。 |
| 975 差分單元 002 | `rx_context_admission_units_002/TERMINAL_AUDIT_001.json`；只修測試宣告順序及輸出埠初始化，RTL 不變。原 20 個情境與 3 組各 4,096 狀態矩陣皆 PASS，共 23 cases。guard 差分 8,867 次／event cofactor 4,771 次；fence 差分 8,192 次及 494 次接受；producer 差分 8,192 次及 1,019 次 RAM write。原 31 retirements／23 selected 計數保留，四個 origin WAIT_RETURNED=0。 |
| 975 完整 FFT／MAC／Host | `rx_context_admission_mac_validation_001/TERMINAL_AUDIT_001.json`；24 RX packets、26 FCS、2 Host Context、9 banks、兩次 STOP TERM，第三 fault 沒有新增封包，actual event cofactor assertions PASS；九個 origin WAIT_RETURNED=0。11,482 個 request-file 輪詢警告及 344 個健康 fixture 關檔後 trace 警告另存分類，完成點後區間不納入資格。 |
| 975 五項完整 capture faults | `rx_context_admission_mac_fault_validation_001/TERMINAL_AUDIT_001.json`；五個情境皆零序列化／enqueue／completion，最後 word 維持來源完成 1、capture 12179、abort sequence 1。新 fixture 的 11 個 trace 寫入點在各 case 關檔後停止寫入，斷言與計數器繼續運作；五次關檔 marker 核對、invalid file descriptor warnings 0；六個 origin WAIT_RETURNED=0。 |
| 975 新完整 OOC | `rx_context_admission_mac_synthesis_001/TERMINAL_AUDIT_001.json`；0 blackboxes、371 MAC／1025 Context 接點、680 個 Context 狀態 FF、77 block RAM，兩個 origin WAIT_RETURNED=0。 |
| 975 新 scoped CDC | `rx_context_admission_mac_cdc_review_001/TERMINAL_AUDIT_001.json`；26 個單 bit／10 個 bounded bus 規則，1951 個來源／1965 條 timed paths／409 個常數目的端，覆蓋2374個 pre-opt 目的端；Critical 0，兩個 origin WAIT_RETURNED=0。 |
| 975 standalone clock model | `rx_context_admission_model_clock_001/TERMINAL_AUDIT_001.json`；35,047 個原 clock leaf sinks 保持（RF 24,589／UDP 6,932／CTRL 3,526），原 logic/type/INIT 不變，僅加 3 個 CE 固定 1 的 BUFGCE 與 VCC；兩個 origin WAIT_RETURNED=0。 |
| 975 standalone P&R | `rx_context_admission_model_pnr_001/SAVED_RESULT_AUDIT_001.json`；43,891/43,891 nets routed，routing errors 0；setup WNS +0.009 ns、TNS 0／0 違例，hold WHS +0.010 ns／0 違例，pulse 0 違例；兩個 origin WAIT_RETURNED=0。 |
| 975 routed scoped CDC | `rx_context_admission_model_route_witness_001/TERMINAL_AUDIT_001.json`；1,951 來源／1,965 直接 timed paths＋243 常數目的端覆蓋 2,208 目的端，14 aliases；兩個 origin WAIT_RETURNED=0。166 個裁切 FF 均有本版 pre-opt INIT0/GND 證據。 |

準備、來源前後 SHA、差異與快照分別保存在 `results/rx_context_admission_preparation_001`、`_002` 及 `rx_context_admission_mac_preparation_001`。975 個來源釘選包含既有相依參考檔；這個數字不是功能完成度。

## 尚未完成

新候選的單元、完整健康與五項 fault 回歸已以相同 source SHA map 彙整在 `rx_context_admission_preparation_002/INTEGRATED_ACCEPTANCE_001.json`，共十九個 origin WAIT_RETURNED=0。新 OOC／scoped CDC 又各有兩個實際 origin WAIT_RETURNED=0，沒有沿用 968-source 的資格。後續健康 fixture 在新 RTL 變更需要回歸時，亦應使用關檔後停止 trace 寫入的處理；不為清理 log 重跑本次完成模型。

新未佈局 RF setup 為 **WNS −0.570 ns、TNS −906.102 ns、2681 個違例端點**，hold WHS 0.033 ns／0 違例；同階段舊 968-source 為 WNS −1.172 ns，改善 0.602 ns。兩份 scoped constraint Tcl 的 bytes 相同，clock periods 不變。該階段最差路徑為設定 `guard/faults_reg[2]` 到 capture fence `prepared_reg`，18 logic levels／4.621 ns，其中 routing 3.639 ns 為未佈局估計。`TIMING_FINDING_001.json` 保存此比較，不能與 routed 數字直接比較。

後續本版 final route 已通過受約束內部路徑的 setup／hold／pulse 檢查，且 `no_clock`、`constant_clock`、`unconstrained_internal_endpoints`、`multiple_clock`、`generated_clocks`、`loops`、`latch_loops` 均為 0。最差路徑改為 producer BRAM 到 `m_data_reg[28]`，setup 裕量僅 0.009 ns。928 個 input ports／871 個 output ports 仍沒有 I/O delay；三個 BUFGCE 位置由工具在 standalone 模型中選取，未綁定實際平台時脈。兩項 vendor FIFO LUT equation warnings 及一項 no-routable-loads DRC warning 保留，沒有宣稱 DRC／methodology signoff。

`rx_context_admission_model_route_witness_preparation_001/STANDALONE_MODEL_ACCEPTANCE_001.json` 以相同來源 SHA map 彙整十九個功能模型 origin 與五組各兩個 implementation/query origin，共二十九個實際 WAIT_RETURNED=0。Source bundle SHA-256 為 `ecdc2f8e44c309d6f32fc16a9328a1724c0185423445f32002b2cb4d3e8c122c`。此結果凍結一個可供平台整合的候選，沒有建立整板時序、完整 physical CDC、長時間串流或 RF 資格。

真 ADC tick、sync/CFO/CPE/NCO applied-sample epochs、實體 clock/reset/I/O、不同 PHY RX/TX clocks、長時間串流與 SoC MMIO/IRQ/BSP/DMA/cache/MMU/GIC 仍未完成。Host／XSim／standalone routed 模型都不代表 live video、相干 RD、BOOT 或 RF 驗收。本輪沒有板卡、部署或 RF 操作。
