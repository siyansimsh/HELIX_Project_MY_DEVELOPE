# RX tracking 第一關 — A1 與逐窗確認 A2 的槽身分比較

2026-12-09（台北）。本輪選 **A2** 作為下一次設計審查的候選。於 P3PDUA 有限 replay 的邊界測台，在下述時脈與資料有效條件內，每一筆讀出的 timestamp 都能指定到一個真實 TX 槽，沒有靜默槽、重複槽或超額 POP。此結論限定在設計模型與 XSim。正式 tracking RTL、整板 timing 及實板 ON 長場均待後續決策。[機器判定](REVIEW.json) · [原始設計](../rx_tracking_design_001/PLAN.md)

| 方案 | 能保留哪些真窗 | 使判定不同的實驗 |
|---|---|---|
| A1，在 commit 凍結 N，於實際 DAC 起播時傳送 | 完整播完 N 時可預測缺 PSS 的真槽，槽界不明時跳過 | 宣告 4 槽、實際只播 2 槽而 RX 尚未收到停用，實體 FIFO 多出一筆靜默 stamp。[提前終止](abort/RECEIPT.json) |
| A2，每槽取得含右端的 PSS 後才發布 | 省去跨域 N。首 PSS 缺失就從後一個實際候選開始。鎖定後未確認的槽跳過，連續兩次才回到擷取 | 130 組、1,048 次實體 FIFO POP 逐筆符合真實槽身分。中心在 TX 終止前 16 拍、PSS 在中心後 32 拍的真尾窗仍可保留。距終止只有 1 拍的受測尾窗保守跳過。[槽號](tail_witness/POP.tsv) · [尾窗原始 IQ](tight_frame101/RECEIPT.json) |

**選用的 A2 規則。** 已同步的 TX-valid 首次連續為高 32 個 RX 拍，才用實際 PSS 候選建立中心。令 M 為預測的舊取樣中心。在 M+5 確認中心仍屬同一段 TX-valid，於 M+32 依閉區間的 PSS 與可追溯的配對 IQ 決定是否送出。兩階段之間若觀察到下一個 burst、RX 停用或 soft reset，取消舊的待確認窗。此尾端做法是本次提出的 A2 細化，前提為同步下降沿的最晚可見延遲不超過 5 拍，且連續兩段有限 replay 間可分辨出低電位。整合時需重新驗證這兩個界限。XSim 量得下降沿為 3 或 4 拍。[CDC 數字](cdc_002/RECEIPT.json) · [A2 逐例結果](tail_witness/RECEIPT.json)

P3PDUA 基線 BOOT SHA-256 為 `af817d3bc61ef75b37d3619ee2a5a03fe25e57a03d37dee6b33bc57b272ef4cb`，routed DCP 為 `8482b8f5a6d29fe92a503cf83c4ceac746dba737d428e4e609a9aced93c34cfb`。前次 `43d812709` 的 FAIL 保留。本輪只新增測台、收據與設計文件。[前一輪判定](../rx_tracking_boundary_002/REVIEW.json)

## 判定依據

`T=123,776` 個 245.76 MHz RF 拍。TX 計分板獨立記下 DAC-valid 第一拍 `S` 及第一個無效拍 `E`，每個真實槽採半開區間 `[S+jT,S+(j+1)T)`。RX 只取得同步後的上、下緣 `R,F`、對齊的 PSS 候選 `C`、I/Q 有效狀態和本地控制。第一次接納仍需此前連續 32 個高拍，錨點取實際 C。`M` 是要取樣的邏輯中心。表內槽編號從 0 開始。實體 FIFO 使用原版 256×96 非同步 FIFO，逐筆比 seq、tick、lost、所屬 TX 槽與預期中心。被軟重置截斷的 IQ 另記。[計分板](../../tests/rtl/rx_tracking/compare_boundary.py) · [獨立 SystemVerilog 判定](../../tests/rtl/rx_tracking/compare_fifo_tb.sv) · [FIFO 與計時器](../../src/rtl/p3plus/telemetry.sv#L14)

| 邊界測台案例 | A1 | A2 保守版，gate 保持到 M+32 |
|---|---|---|
| 原始五組 admission，含寬度 +1 | 筆數 2、2、2、15、63 | 相同。N=16／64 各保留槽 1–15／1–63，靜默槽 16／64 均無 POP |
| N=2，只有第 0 拍與第 T 拍有候選 | 只讀出真槽 1 | 相同 |
| 首 PSS 缺失，N=2／16／64 | 各 1／15／63 筆 | 相同，首筆的 TX ordinal 為 1 |
| 三個真槽在同一 burst 出現 −32 與 +32 的雙候選 | 每槽一次 | 每槽一次，包含 M+32 當拍才成立的判決 |
| 已鎖定後中途漏一個 PSS，四槽 | 槽 0、1、2、3 | 槽 0、2、3。缺口的 RF 時距保留 2T |
| 連續漏 PSS、K=2，第 4 槽恢復 | 槽 0、1、2、4、5 | 槽 0、4、5 |
| C 落在 M+40 | 第 1 槽按預測取樣，該次確認計 miss | 該槽跳過 |
| 真尾窗中心距物理 TX 結束僅 16 拍 | 兩個真槽都開 | 只開第一個。最後一個確認區間伸進 gate 低電位 |
| 在同步 gate 多出的一拍注入假的靜默 C | 零靜默 POP | 收尾拍重新驗 gate 時為零。只在中心驗 gate 的對照模型多出一筆 |
| RX enable 在右端撤銷、或 packet soft reset 恰在 M+32 | 已在 M 發出的 stamp 保留 | pending 取消，下一個完整真窗正常開 |
| SENSE 119 → COMM 120 → SENSE 121 | 16 → 2 → 16 | 相同。獨立驗出檔案場原始 seq 1079–1112、兩種 TX SHA、34 份 raw 以及三種 CDC 寬度與兩種方案的 204 筆映射 |

上表案例均包含在 39 組情境 × 同步脈寬 −1／0／+1 的 117 組 XSim 試驗。A1 實讀 1,035 筆，A2 實讀 1,026 筆。兩組 seq 各自連續，FIFO 排空且 lost=0。這組案例在相同 RF epoch 中連續切換角色。每個案例各自提供一段 gate，極短交接的真實 XPM 另見下文。每筆可從 [POP.tsv](slot_identity/POP.tsv) 和 [角色、TX SHA、原始 raw SHA 對照](ROLE_BINDINGS.tsv) 回查。[全部案例](slot_identity/RECEIPT.json) · [前一關的原始 FAIL](../rx_tracking_boundary_002/REVIEW.json)

## A1 的起點與限制

原版 TX 在收下 grid 最後一個字、TLAST、collect_count 和期限都正確時 commit，同拍鎖住 `N_eff=max(1,copies_rf)`。frame101 的 N=2 測台實測 commit 在第 12,391 拍，第一個 DAC-valid 在第 21,729 拍，相差 9,338 拍。若在 commit 直接啟動 RX 計時，會把 OFDM 與 UPS 的啟動時間算進第一槽。[TX 接納與鎖存](../../src/rtl/p3plus/tx_buffer_top.v#L53) · [TX 事件計數](../../src/rtl/p3plus/p3_event_bridge.sv#L42) · [實際 TX 測量](tx_start/RECEIPT.json)

評估的傳送方式在 TX commit 鎖住 32-bit N 與一個交替的 burst 標記。第一個 DAC-valid 到達才翻轉 request。N 與標記維持至 RX 擷取並送回 ack。request、ack 各走三級單位元同步器，TX-valid 電位另走已測量的單位元同步路徑。接收端只接受本 epoch 的新 request，每次 burst 只消耗一份描述。普通 RX packet soft reset 保留同一 burst 的 origin 與已使用的槽，並清 pending。共同 epoch 重啟需在 idle 重新對齊 request/ack，等到新的完整 burst。起點以有界到達區間表示。兩案都需在 pre-opt 從 UPS 的 DAC-valid／既有 DONE32 monitor 驅動點接到 RX。P3PDUA 的 routed 外層未使用 pin 已被修剪，仍可從內層 LUT 溯源。A2 只需這一條電位，A1 額外需要整份描述及返回 ack。[連線前的有效 net](../rx_tracking_boundary_001/linked_valid.tsv) · [routed 驅動點](../rx_tracking_boundary_001/routed_valid.tsv)。[傳輸測台](../../tests/rtl/rx_tracking/compare_cdc_tb.sv) · [雙時脈來源與 reset 接線](../rx_tracking_boundary_001/PARENT.tsv)

八次 commit、十種相位，共 80 筆。每次 commit 後均覆寫 requested N，目的端仍取得同一個 frozen N 與標記。量到 gate 上、下緣延遲均為 3 或 4 拍，描述到達延遲為 4 或 5 拍。算槽採較寬的 gate 2–5、描述 3–10 拍。由兩條路徑各自反推 S 的可能整數區間，只有上下界都判成同一個合法 ordinal，且比上一筆大才准。A1 在受測的完整有限 replay 可保留一次漏確認的真槽。若靠近物理槽界而 ordinal 無法唯一確定，該中心跳過。這些是數位相位及 ±1 敏感性結果，實體 CDC 仍須另外驗證。另一次使用多觀察器的 vendor handshake 試驗出現 S-1／S-2 斷言，FAIL 已獨立保留。採信的 CDC 數字來自 request/ack toggle 實驗。[80 筆觀察](cdc_002/RECEIPT.json) · [第一次失敗紀錄](cdc/ATTEMPT.json)

**A1 的反例**。TX 宣告 N=4，兩個完整真槽後提前中止，RX 仍 enabled。以 gate 上升為 0，第 247,549 拍已是第一個靜默拍，gate 到 247,553 才落。A1 在 247,552 預測新窗並留下 FIFO 紀錄。A2 在確認右端放棄該窗。若 RX 已於中心前明確收到停用，兩案均只讀出真槽。此例是注入的 TX 提前終止，與 12/08 的實機故障分開計算。[三組對照的原始 POP](abort/xsim.stdout) · [中止收據](abort/RECEIPT.json)

A1 若另行施工，需在 TX 保持匯流排，RX 加一組擷取暫存器，對 req/ack 第一級、資料最大到達時間與 bus skew 做限定檢查。兩顆時脈同源但網路不同。槽序號以註冊的槽內相位、剩餘次數與預解碼界線計算，可避免在 245.76 MHz 的開窗路徑使用寬乘法、除法或 64-bit 組合比較。其工程負擔跨及 TX、RX 與整合接線。

## A2 的 RAM、marker 與 timestamp

A2 的保守版在 M 先保留該槽，於閉區間 `[M−32,M+32]` 接受一次確認，包含右端當拍。**在 M+32 才對外發出第一個 IQ 有效字與 marker**。TX-valid 必須屬於同一個連續 envelope 且保持到這拍，先前已觀察到的 gate 下降、disable 或 reset 都會取消 pending。未確認的每一槽都跳過。K=2 只決定連續兩次 miss 後回 ACQUIRE。重新擷取仍要求距上一個已發窗口至少 T，每個有效 burst 從自己的實際 C 重新建立錨點。[參考模型](../../tests/rtl/rx_tracking/compare_models.py) · [含假靜默 C 的反例](slot_identity/RECEIPT.json)

只要同步下緣至多比物理尾端晚 5 拍，`M+32 < F ≤ E+5` 保證 `M < E−27`。ACQUIRE 的 32 拍資格保證 M 在 S 之後。同一 burst 中任兩筆的邏輯中心至少相隔 T，同一物理槽最多一筆。此推論也涵蓋未提前通知的 TX 截斷，但一個中心落在有效區間，只證明該次開窗的身分。開窗後若 reset 截斷 IQ，仍須保留 stamp 與不完整資料的原始狀態。gate 只限制開始新窗，正常尾窗的 TLAST 照常送完。[邊界全餘數枚舉](slot_identity/RECEIPT.json) · [已開窗再 reset 的原始字數](ram_edges/RECEIPT.json)

**建議的 A2 尾端判法。** 在相同架構上，另行驗證了較窄的槽界證明。RX 在 M 開始保留同一段 TX-valid，在 M+5 鎖住「本段仍為高」，仍到 M+32 才處理含右端當拍的 PSS 和首字。由同步下緣的設計上界 `F−E ≤ 5`，`M+5 < F` 可直接推出 `M < E`。因此之後觀察到 TX 下緣，可以完成已認證的 pending。若在確認前已辨識到新 burst、RX 停用或 reset，即取消舊 pending。已發出的資料照常送完。這個版本額外依賴 5 拍的整合預算。如果實際 F=E+6，M=E 的靜默中心也可能在 M+5 時仍看見高電位，這會使上述證明失效。若未來無法支持該預算，只能使用較保守的右端 gate 判法或重新評估。

用同一個 FIFO 測台重跑全部 117 組，再加 13 組截止附近／中止／切換的反例，共 130 組、1,048 筆 A2 POP。真尾中心在 E−16 或 E−4、PSS 恰在 M+32 的三種 CDC 寬度都讀出真槽 0、1。依 2–5 拍的下降沿預算，在尾端的界線中，M ≤ E−4 通過同一段 gate 的資格，M ≥ E 全部拒絕。E−3、E−2、E−1 則依當次下降沿而異。E−1 在這三組觀測中均無法唯一證明，保留槽 0 並跳過尾槽。TX 提前中止的三種寬度都沒有靜默 POP。另以一個明確的新 epoch 取消事件模擬第二個角色已出現在舊確認窗內，只留下前一個已完成的真槽。[逐次判定](tail_witness/RECEIPT.json) · [1,048 筆 FIFO 讀值](tail_witness/POP.tsv)

原版封包 RAM 深 16,384 個 64-bit 雙樣點字，位址 14 bit。LOW 模式連續時每 8 個 RF 拍推進一字。32 RF 拍是 4 字，現行 delay 10,392 可改為 10,396，距最大可編碼值 16,383 尚有 5,987 字。若支援其他 delay 設定，需以加寬算術檢查原值 ≤16,379 才能加 4。[生成 RAM 的深度與字寬](../../../research/helix_tx_idle_rx_shadow/simulation/runs/idle_001/zero_idle/model/ip_generated/PACKET_SYNC_MEM/sim/PACKET_SYNC_MEM.v#L121)。原 RAM 的讀指標依 I valid 遞增，寫入依 I、Q 同時 valid。A2 接納前需確認所選 32 拍內有四次配對的位址前進、兩路對齊，且物理出字相位正確。有真的 bubble 時固定 4 個位址不再等價於固定 32 RF 拍。定向測台移除一個有效拍，沒有過濾的輸出有 5 個逐拍差異，其中一例首 Q 序號由 0x649 變成 0x648。正常 SENSE／COMM 各 15,472 個字逐字相同。local reset 在窗內發生時實際中止 payload，共同 epoch reset 後第一個新 seq 為 1。[原始 RAM 控制](../p3p_build_001/HELIX_exact4900_bwlow_rx6_atomic_candidate_016/HELIX_exact4900_bwlow_rx6_atomic_candidate_016.gen/sources_1/bd/design_1/ipshared/9ecb/src/packet_sync.vhd#L116) · [真 RAM 與 FIFO 的七例](ram_edges/RECEIPT.json)

`packet_sync.syncIn` 會先鎖存，再於有效拍輸出。為維持 +32，已知中心可先在內部準備 RAM 的首字，再在輸出級以「先前已命中或當拍右端 C」決定是否對外發布。兩個 I 半字的 bit 0、`syncOut`、demod valid、slotCounter／TLAST 必須指向同一筆資料。內部預先準備的靜默包不得影響 FIFO、demod 或 AGC。正式設計應讓 RAM 持續讀取，保存 pending 與候選首字的相位，上一份已接納的 IQ 持續到 TLAST。測台故意讓私有支路準備一份靜默包，對外的有效字與記錄端均檢查。既有 `p1_rx_records` 直接量到實際 marker 的物理 tick，A2 的原始 tick 因此整體 +32。在固定模式內相鄰完整窗的差仍是 T。若要維持現行對外的絕對 tick，可在 M 先保留原 RF tick，M+32 確認成功才入列及增 seq。另一個選擇是保留物理 tick，在有模式身分的產品中以 64-bit 模數減 32。兩種時間座標要明確記錄。已驗證的是原版 FIFO 的線上讀值及換算。[原版計時器](../../src/rtl/p3plus/stamp_from_trigger.sv#L5) · [原版 SSB 的 timestamp 接線](../../src/rtl/p3plus/SSB_TOP_v2_wrp.vhd#L301)

**reset 後的來源身分另有一個必要條件。** 用 SENSE 的 0x51 填滿真 RAM，local soft reset 後立即寫 COMM 的 0xC2。A2 完成 10,396 次有效寫入時，第一字仍讀到舊的 0x51。第 10,397 次才讀到 0xC2。A1 的分界為 10,392／10,393。只把候選延後 32 拍仍可能讓上一個角色的資料有新 stamp。候選需同時驗證目前 RAM epoch 的資料已覆蓋待讀地址。對本次 LOW 固定 cadence，採 delay+1 次配對寫入，並核對舊／新兩個邊界。若 I 單獨推進、Q 未寫入，須重新建立連續有效歷史或具備等價的位址有效證據。RF epoch 的 seq 與這個 RAM 內容資格分別管理。此例的 PSS 是刻意注入的 reset 邊界刺激。[實際讀出的角色、寫入數與 POP](reset_history/RECEIPT.json) · [原始 XSim](reset_history/xsim.stdout)

A2 的主要 timing 風險在 RX 將最晚 C 合併到第一字 valid／marker，以及對相同被接納事件的扇出。應提早註冊窗口狀態、RAM 已填滿的資格、門控與位址偏移，右端只留下小型 hit 選擇。位址加 4 可在模式／設定載入時先算好。AGC 的 slot_detected 與 slot_finished 也要配成同一個被接納的時段。用固定前端記錄重播可隔離 RAM、demod、stamp，但無法量出改接 AGC 回授後下一個 PSS 的變化。需保留為後續閉迴路驗證。P3PDUA 基線 routed WNS +0.004 ns、WHS +0.009 ns、TNS/THS 0。最差 setup 是 `clk_out2` 的 OFDM ILA 讀址到 BRAM，3.552 ns 中 3.473 ns 在布線。最差 hold 在 TX UPS FIR。本次沒有候選 routed timing 數字。[路由收據](../p3pduA_agc_fix_001/ROUTE.json) · [setup path](../p3pduA_agc_fix_001/worst_setup.rpt)

## N=64 槽身分與既有實機資料

為避免「總數吻合，卻把下一份 IQ 認成上一槽」，另一個測台在 TX 側逐字寫入角色、copy ordinal 與槽內 word ordinal。獨立檢查端從原版 RAM 出來的 Q 字解出標籤，每個已發表的窗必須從 word 0 走到 15,471、準確產生一個 TLAST，再與同一個實體 FIFO 的 POP 相認。依序送 SENSE N=16、COMM N=2、SENSE N=64、COMM N=2，含漏首 PSS、N=64 漏第 27 槽和一個刻意準備的靜默包。兩案共 161 筆、2,490,992 個 64-bit IQ 字通過。此組是可辨認來源的合成 IQ。另兩組採實際上傳波形的數位收發模型。[逐槽與 POP](tagged_iq/IQ_SLOT_POP.tsv) · [逐字驗證收據](tagged_iq/RECEIPT.json)

另從 12/08 兩場 OFF 的 WINDOWS 與既有 pcap 上界，重播 226 個 SENSE／3,616 個候選、225 個 COMM／450 個候選。每個 SENSE 的已登記 C 相對首窗軌跡為 −32、0、+32 各 25、3,568、23 筆，COMM 均在 0。固定每場首窗的合法位置後，兩案都能解釋這些候選，最保守的尾窗右側餘裕分別為 2,361、973 拍。實機的首窗相對 DAC 起播時間只有上界，且 20 份缺 IQ 的內容無從重建。這是歷史相對時間的條件式重播。源端／接收端同座標的測量另由下列 XSim 向量提供。[歷史重播](archive_replay/RECEIPT.json) · [pcap 時界](../rx_tracking_boundary_001/CAPTURE_BOUNDS.tsv)

同一個 replay burst 內的副本可以有相同 TX SHA。這裡用 DAC 有效範圍、槽序號、已綁定的 waveform 與 IQ 字共同做離線歸屬。只憑一個 RF stamp 無法識別另一個發射源，亦不能從這些病例推得雜訊造成的任意錯誤 cell detection 一定能辨識。

在相同 451 個歷史 burst 上，另透過輸入遮罩拿掉每段的第 0 筆候選，假設後續已存的候選內容保持不變。改用第 1 筆重新錨定後，SENSE 剩餘 3,390 個中心的偏差為 0 拍 3,359 筆、−32 拍 24 筆、+32 拍 7 筆，COMM 的 225 個第二槽全為 0 拍。這項離線重算能說明未觀察到 64 拍的相鄰候選擺幅。若日後第一個可用 C 自身偏向一端、另一個真 C 相對新錨點超過 32 拍，A2 仍應跳過該槽。[遮罩與分母](review.py) · [原始各場 stamp SHA](archive_replay/RECEIPT.json)

## 兩個角色的 TX-valid 靠得很近時

在同一 RF epoch 中連續送出 SENSE、COMM，由一條原版 XPM 將真實 TX-valid 傳入 RX。角色交界期間沒有 RX enable、soft reset 或額外角色標籤。尾端 PSS 刺激固定在舊窗 M+32。兩組時脈相位下的結果一致。

| 兩段 TX-valid 的物理低電位間隔 | 觀察與判定 |
|---|---|
| 2 拍 | 數位波形中看得到邊緣，但兩個相位各觸發一次 XPM S-1 穩定度檢查。此間隔無法支持分辨兩個 burst 的假設。[原始失敗收據](role_gap/ATTEMPT.json)、[逐行 XPM 訊息](role_gap/xsim.stdout) |
| 4、8 拍 | 新上升沿先於舊窗右端到達。丟棄舊 pending，兩份 COMM 各歸到自己的槽 0、1，FIFO 共三筆。 |
| 48 拍 | 新上升沿晚於舊窗右端。保留 SENSE 真尾窗，之後 COMM 從自己的首候選擷取，FIFO 共四筆。 |

上述正向組為六次角色切換、20 筆逐槽 FIFO POP、lost=0。4 拍是這組相位試驗覆蓋的最短低電位，任意時脈或任意接續傳輸仍須驗證。12/08 兩場共有 449 對相鄰 burst。以本場 RF stamp、有限 N 及 pcap 的首窗延遲上界，另保留 10 拍不確定度，推得最短 TX 空檔下界 115,722,891 拍（約 0.471 s，第一場第 33 → 34 段）。此數值是基於現行 Host 有限 burst 的間隔下界。將來若改成不分段的連續 TX，便不能沿用。[實際跨域測台](../../tests/rtl/rx_tracking/compare_role_gap_tb.sv) · [相鄰角色的 XSim](role_gap_002/RECEIPT.json) · [歷史 pcap 邊界](../rx_tracking_boundary_001/CAPTURE_BOUNDS.tsv) · [時間界計算](review.py)

## 真實波形的尾窗、解調與時間座標

兩組輸入均由自己綁定的上傳檔產生 DAC 向量，保留播完後實際的 DAC bus。前端採 P3PDUA 的 AGC／PSS 與原始解調器，在固定數位通道及測台的 CFO bypass 下取得各自的基線。frame101 基線另與前一關保存的兩份 raw 做逐 byte 比對。相機 COMM 使用 12/08 第 120 段真正的 TX waveform，與該波形的獨立模擬基線比較。12/08 的實機 raw 只用於原始收據與角色歸屬，模擬與 RF 各自有獨立 SHA。[SENSE 前端](frame101_front/RECEIPT.json) · [COMM TX](tx_comm2/RECEIPT.json) · [COMM 前端](comm_front/RECEIPT.json)

將第二槽的確認推到允許的最後一拍，以同一前端 IQ 重播到兩案。取樣、RAM 出字、FFT 與 FIFO 均由 XSim 中的實際 IP 執行。表中原版 timestamp 是標記前一緣的計時值，所以數值比實際發布拍小一。

| 來源，每組 N=2 | 邏輯 M（RF 拍） | A2 marker 拍 | FIFO 原始 tick | 比較的封包／FFT 字 | 證據 |
|---|---|---|---|---|---|
| SENSE frame101 | 104,933、228,709 | 104,965、228,741 | 104,964、228,740 | 30,944／24,360，差異皆 0 | [frame101 收據](frame101_payload/RECEIPT.json) |
| COMM 相機 TB | 104,933、228,709 | 104,965、228,741 | 104,964、228,740 | 30,944／24,360，差異皆 0 | [comm 收據](comm_payload/RECEIPT.json) |

每窗封包長 15,472 個 64-bit 字，FFT 為 12,180 個 64-bit 字，依實際 wire layout 封為 97,440 B。A2 與同一來源、同一槽的 A1 和原基線逐 byte 相同。表中末字直接取自 FFT 的 TLAST。

| 來源 | TX 槽 | A2 FFT 末拍 | 最後一個 64-bit IQ 字 | raw SHA-256 |
|---|---:|---:|---|---|
| SENSE frame101 | 0 | 231,328 | `ff94ff9aff15ff12` | `d7e8364f5a1a0847292709cfb2dcd88742e89724d23d482aa5f45955fb7d2ff1` |
| SENSE frame101 | 1 | 355,104 | `ff9aff9eff14ff10` | `decb1c6d1b9d7075f50abff8a337f7e7097d355d098b0d5a16017aa6eabc57ee` |
| COMM 相機 TB | 0 | 231,328 | `00fe0069ff900105` | `1a6ec9181807f0ad62ae1f02ee450d6dfd441b6930cf8960cc557fa5820c7a27` |
| COMM 相機 TB | 1 | 355,104 | `01090073ff90010b` | `34b8b0166a364d13899b07020678f645bd31c745a7222426efe3d254e29558a0` |

**只把確認接回現成的 `syncIn` 會再晚 8 拍。** 這個負對照的首字到 M+40 才出現。RAM 只增加 4 字時，錯位的封包字數為 SENSE frame101 30,944／30,944，COMM 相機 TB 30,943／30,944。RAM 改加 5 字再按 +40 比對，可在兩組對齊封包字。這組 +40 替代路徑僅驗到封包 RAM，完整 FFT、stamp 及回授尚待獨立驗證。選用的 +32 方案已逐字核對到上述 raw。[SENSE 四條對照路徑](frame101_payload/RECEIPT.json) · [COMM 四條對照路徑](comm_payload/RECEIPT.json)

**把真正尾窗移到 TX 截止點附近。** 使用同一份 frame101 數位前端記錄，對 IQ 與 PSS 一起施加 40,457 拍的測試延遲，TX 真值表維持原樣。在 E=269,182，真尾窗 M=269,166。M+5 時本段仍有效，M+32=269,198 時同步 gate 已低且右端 C 當拍才為 1。最後一窗仍入列，直至封包末拍 392,966、FFT 末拍 395,561，兩份 raw 與原基線逐 byte 相同。這段人工延遲專用於壓出最緊尾界。自然模擬的傳播時間另由前端收據記錄。[尾端截距試驗](tight_frame101/RECEIPT.json)

## 可重算範圍與下一道關卡

- 在子專案執行 `/home/lab609/.venv/bin/python3 -B results/rx_tracking_boundary_003/review.py` 可從本機保存的收據重算結論。程式會核對角色、SHA、POP 和 raw 的資料來源，已存在的成品只接受逐 byte 相符。前端 IQ 全向量、原始 DAC 與 raw 留在本機實驗目錄。Git 白名單保存設計比較、測台、精簡收據與逐槽索引。[彙整程式](review.py) · [逐槽索引](ROLE_BINDINGS.tsv)
- 主要測台入口依序為 `compare_tx_start.py`、`compare_transport.py`、`compare_boundary.py`、`compare_witness.py`、`compare_role_gap.py`。封包與尾窗使用 `compare_front.py`、`compare_comm.py`、`compare_payload.py`、`compare_delay.py`。所有 XSim 使用 2022.2、單執行緒、nice 10 與隔離的工作目錄。[測台目錄](../../tests/rtl/rx_tracking/) · [專案工具入口](../../tests/rtl/p3pdua/check.py)
- 這裡證明的是讀出一筆 stamp 時，該邏輯中心屬於當時確實在播的 TX 槽。中心通過後發生斷流或 reset，原有 stamp-on-open 仍可能留下不完整 IQ。這不構成可解碼的完整 grid。接收端也無法從 stamp 判定不同空中發射源的身分。實機驗收需分別記錄 stamp、IQ 和 DEGRADED。[reset 反例](ram_edges/RECEIPT.json)
- 未來若獲施工授權，先在連續完整鏈上讓 demod、timestamp、AGC 與兩個半字 marker 共用同一個實際發布事件，驗證 AGC 閉迴路、尾窗完整、正常輸入的 raw 相等及 OFF 模式逐字回歸。待後續 OOC 與整板 WNS／WHS 均非負，才能交付候選映像。跨域時序檢查使用實際兩顆時脈與 pre-opt 的 TX-valid 連線。本輪只沿用已保存的 routed 報表。
- 最終實板門檻為 ON 模式一場連續至少 300 個 SENSE burst、DEGRADED=0。若每個 N=16，共 4,800 筆完整 IQ 與 stamp，每個 burst 內 15 個間隔，共 4,500 個間隔皆須為 123,776 拍。OFF 300 個 burst 的對照選做，基線沿用 12/08 的 226 個 SENSE、6 次 DEGRADED、20 份缺 IQ。跨 burst range 原點以量測值另列，歷史為 −6 至 +5 bin。以單一 burst 內的固定節拍作驗收。跨 burst 原點只報告。[既有基線](../rx_tracking_design_001/PLAN.md)
- 本次在台北 12/10 12:00 的中間期限前得到 A2 邊界證據。96 小時停損仍從 12/09 02:18:43 起算，到 12/13 02:18:43。本輪停在設計選擇。
