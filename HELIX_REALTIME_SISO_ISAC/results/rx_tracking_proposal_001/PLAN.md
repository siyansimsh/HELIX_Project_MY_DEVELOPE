# P3PDUA RX 開窗與 OFDM 接納設計提案

**建議優先驗證固定節拍加 PSS 確認的追蹤方案 A。** 它同時涵蓋固定 X 感測所需的等間距 slow time，以及相機 TB 每次實際被接納的資料完整性。進入施工的依據應是 ILA 確實拍到有效 marker 落在上一框的 PROCESS，或得到足以改變選型的其他證據。這份交付止於設計。

## 可追溯的邊界

- 實板 BOOT03 第一場 SENSE 有 16 筆 stamp、14 份 IQ、READY 正常、終態 0xD4D1000E。資料推估漏 seq 18／24；這兩次候選都提早 32 ticks。可核對的是 tick、pcap、raw 和板端 sent。兩個候選當拍的 FSM 狀態仍待 ILA。若 ILA 拍到完整 grid 已交付下游，應回到排空問題。[故障證據](../demo_onboard_20261207_v22/drain.json) · [ILA 診斷程序](../ila_demod_busy_plan_001/PLAN.md)
- 讀回 0xB0007000=0x00392190，FFT 2048、CP1=400、CP2=144、14 symbols。每 slot 共 30,944 個 61.44 MS/s 複數樣點，SSR=2 為 15,472 個有效拍；正常每 8 個 RF clock 一拍，合計 **123,776 ticks＝503.646 µs**。−32 RF ticks 是 −130.21 ns、−8 樣點、−4 個雙樣點拍，亦即一個 7.68 MHz PSS 候選間距。實際的 service 需求用有效拍數衡量；valid 中斷會拉長 RF clock 時間。[P3 收據與來源釘選](../p3plus_rtl_plan_001/PLAN.md) · [PSS 定點證據](../p3pd_snr_pss_model_001/REPORT.md)
- RF-domain 的 PSS pulse 經 packet_sync（已核對 P3 建置副本與來源 SHA 同為 3bf8f186…）鎖存，遇到 valid 才在 I[0]/I[16] 打 marker、開窗；新 marker 有優先權，可能提前重啟原 slotCounter。demod 只在 IDLE 且 valid∧marker 時起框，PROCESS 到末符號最後一個 valid 才回 IDLE。marker 若正好落在 PROCESS 的最後一拍，VHDL 也仍走 PROCESS 分支。ADC 的連續 IQ 資料流 不可停，wrapper 對輸入 ready 接常數 1。[SSB 綁定](../../src/rtl/p3plus/SSB_TOP_v2_wrp.vhd#L407) · [packet_sync 建置來源](../p3plus_rtl_plan_001/evidence/pinned_rx_compile.json) · [demod FSM][fsm] · [wrapper][wrp]
- 現有 stamp 是 SSB 實際開窗 RF 邊緣，seq/tick/lost 由 256 深、96-bit async FIFO 過 AXI；lost 記錄這個 FIFO 寫入失敗。IQ UDP 沒有 in-band seq。任一候選須維持相同的實際窗與 IQ 順序，不能靠跳過多出的 stamp 來對齊。保留 DONE32、兩份的 COMM（w0、w1）、drain N、25 ms 終態、FIFO POP 和 boot_gate 的原有判準。[RF timestamp](../../src/rtl/p3plus/stamp_from_trigger.sv) · [FIFO](../../src/rtl/p3plus/telemetry.sv#L16) · [drain](../../firmware/p3pd/drain.c#L61) · [boot_gate](../../runbooks/p3_p0/BOOT_GATE.md)

## A. 首次擷取，之後依固定 RF 時刻且有確認才開窗

1. **ACQUIRE** 只接納第一個合法 PSS／valid；用原 delayIn 和 RAM 對準的 *IQ 首樣點* 確定 epoch。**TRACK** 中以該 epoch 加 k×123,776 推算每個窗，實作可用短的 RF 倒數器與寄存 enable，避免在 RF 關鍵路徑上做 64-bit 比較。窗口中心兩側各容一個候選（初版 ±32 ticks，含端點），同一窗口最多採用一個觀察。兩個等高候選只影響「有見到」；開窗不跟著候選來回跳。
2. 必須能看見較晚的 +32 候選而使用中心位置的 IQ。提案在 RF 域延遲輸出資料和決策，保留可回讀的中心資料；用現有 packet_sync 歷史 RAM 的讀距或短的有效拍緩衝，選一個經 RTL 模擬驗證的固定前視深度（至少涵蓋 32 ticks 加判決 pipeline）。不能等到窗口關閉才從當下樣點開始。第一框與後續框使用相同校準。對外 stamp 採實際選中的 RF 取樣時刻；有 valid 氣泡時顯式保留該筆 tick，不能以處理完成時間或無條件常數回減替代。
3. 窗內無合法 PSS 或對應資料不全，該槽不開窗、不發 stamp。初版建議一次缺確認可保留節拍等待下一槽；**連續兩槽**缺確認則回 ACQUIRE，等新合法脈衝。這個二槽門檻是待 XSim 掃描的設計值。每次 RX 停用／reset 清追蹤；重新 enable 從 ACQUIRE 開始。核對現行 SSB wrapper 的 aresetn、epoch_resetn 與 demod GlobalStart 分域；若 wrapper 沒有可覆蓋每次 enableRX 的現成訊號，需明列增接已在 RF 域同步的 RX enable 或以已核對的 reset 事件作 episode 邊界，不得假定 stamp 時基也要清零。間隔很長的 TDM、N=2 結束、空噪聲不會憑空產生下一份 grid。失鎖重擷取後用實際 tick 判斷是否仍屬同一 Doppler aperture。
4. 正常連續 valid 下，窗首相距恰一 slot，CP 對齊固定；在 CP 內的固定偏移產生可重複的跨子載波相位斜率。不能把「8<144」當作對任意多徑的 ISI 保證，應留出通道脈衝展寬及原本 FFT 窗偏移。RD 使用同一 aperture 的實際 tick、CFR 和相位；缺窗補零遵循既有 Host。
5. **範圍與驗收。** 主要是 SSB packet_sync 與 wrapper 的 marker/stamp 來源，重建 SSB 子件並整合。單一 RF 域，禁止讓新的比較器直接扇出到整條資料路徑；輸出寄存，重核 RAM latency、enable 和 reset 的 CDC。XSim 注入 0／−32／+32、第一窗在兩種候選、邊界相等／差一拍、持續 drift 超出小窗、一／二槽漏偵測、離開後重擷取。獨立 scoreboard 用輸入樣點 ID 與 RF counter 比較 14 symbols、每個 FFT 窗與 stamp；N=2/16/64、長靜默不多開、無 valid／reset 跨窗、SENSE↔COMM 回歸。若單靠定時器仍會在無 valid 時產生 stamp，方案未達標。

## B. 在 demod 前放有界的 trigger 與樣點佇列

- 最小候選是單筆 pending descriptor，含 seq 對應的輸入起點／tick 與**資料歷史索引**。新 marker 到達 PROCESS 時記錄；前框結束後取出同一批樣點，不能只延後 trigger 脈衝。預算至少 4 個有效雙樣點拍的早到差，再加同拍 enqueue/dequeue 和寄存延遲；例如先試 8 拍的記憶體，深度需由占用 trace 證明。相鄰 frame 的 IQ 可能重疊，前框仍需要的樣點不得被 POP 或覆寫。
- 必須交代如何消化 backlog。到達率等於服務率時，若只是 FIFO + 原 valid 節奏，延遲無法自動歸零；多次淨提前、valid stall 或共享樣點重播可能溢位。可評估在 RF 域的空閒 clock 加速重讀已緩存樣點，但要證明 CP FIFO、FFT 接受率及後段 ready 都能支援。若做不到則這一版排隊不能保證 64 份。溢位必須讓既有 RX/drain 終態可判讀，嚴禁把漏 IQ 配到下一個 stamp。
- 主要改 demod wrapper 前的資料／marker buffering，以及和 SSB stamp 的接受契約。若延後接受，tick 須帶原來 IQ 的物理 epoch；相鄰真實時刻仍可能差 123744/123808，**單獨 B 無法達成等距 sensing 或既有嚴格 boot_gate**。有利於保留通訊 frame，以每窗 CP 位置重建才有意義；RD 需使用實際時間並檢查位移相位，不能硬改 tick。
- 驗收量測 FIFO 最大占用、同拍 pop/push、連續最早／最晚、停頓／reset、N=64 高水位、長時間淨到達超額的反例。逐樣點比較 CP/FFT、每 lane TLAST、97,440 B、完整順序。主要 timing 風險在地址回授、資料 mux 與 ready 扇出；同步 RAM/寄存輸出，若同時動 SSB / demod 則兩個子件都需重建。

## C. 在末符號 CP FIFO 排空時接納小幅早到

- 比完整輸入 FIFO 更局部的候選。原 FSM 在最後一段以已保留的 CP FIFO 餵 FFT；輸入的新框首段則會丟棄部分長 CP。只在**最後一個 OFDM symbol、上一框確實正在 FIFO read 尾段、下一框仍在可丟棄的 CP 前段**且 valid∧marker 時，記下新框已走過的有效拍數。照原順序完成上框的 FIFO rd／last／FFT start；轉場時把新框計數初始化到已消耗的位置。同拍 marker 與最後 beat 也要明確接納。只加最後一拍的轉移條件不足以處理早 4 拍。[CP 選擇與 FIFO 輸出][fifo]
- 以 CP2=144 計，最後半段 72 樣點＝36 雙樣點拍；CP1 一半 200 樣點＝100 拍。實測早到量 4 拍落在這兩個理論界內。RTL 的 CP/FIFO 流水與讀出延遲仍需逐拍驗證；若新窗使上游提前封掉舊框的 valid，還要驗明上一框剩餘 read 次數可完成。超出可證範圍須保留原本的失敗證據。此方案可最少改 demod FSM 和局部計數，保留原 SSB tick；通訊可能少漏，感測 aperture 仍有候選跳動、每窗 CFR 可能有相位斜率，原 boot_gate 對非等距仍會 FAIL。只改 stamp 到理想 tick 無法修復 IQ。
- XSim 掃提前 0、1、4、35、36、37 個有效拍和晚到點；核對上一框最後數據與 TLAST、下一框最初 FFT 輸入、CP FIFO 在界面前後的 empty/rd、每個符號的順序及兩格 raw SHA。測試 valid 氣泡、marker 重複、GlobalStart 撤除，與基線無抖動時做逐字對照。時序風險集中在尾段解碼與計數器選擇，可提前一拍登記 phase；不能改其他 IP 的限制來取得餘裕。

## 共同的實作決策點

| 指標 | A 固定節拍 | B 有界排隊 | C 末尾重疊 |
|---|---|---|---|
| 兩個候選間跳動時的等距窗 | 有確認且未失鎖時可達 | 保留原 jitter | 保留原 jitter |
| 通訊／資料風險 | 小窗或 drift 太窄會漏，需調查實際 delay | backlog、共享樣點與有限容量 | 限於可證明重疊的 CP |
| Host/FW 介面 | 保留 +0x10–24、原 POP、seq、lost、drain；只對實際接納開窗 stamp | 需保持 raw/stamp 一對一，接受時延不能改 RF tick | 同域接納，可續用原 ABI，但不能消除 boot_gate 的 tick FAIL |
| 估計規模，未排程 | SSB 中等，需窗口、資料前視與失鎖測試 | 中至大，需驗 throughput 與兩端身分 | demod 局部，小至中，邊界驗證集中 |

P3PDUA 已繞線 WNS +0.004 ns、WHS +0.009 ns、TNS 0；最差 setup 在 4.069 ns 的 clk_out2_design_1_clk_wiz_0_0 域，從 input ILA 讀位址到 BRAM，資料延遲有 97.8% 為 routing。各方案均可能因新增扇出、BRAM 或擺放改變而破壞全板時序。後續獲准才以對應子件 OOC＋整板 incremental 重建，核對 WNS/WHS ≥0、未改時脈約束、無抖動基線 TX DAC / RX raw 逐字相同，再用實際 detector 的 frame101 回歸通訊 CRC、各窗 EVM、靜態原始 RD 0 Hz。此次未跑 XSim／implementation，未產生候選 bitstream。[現行 routed 收據](../p3pduA_agc_fix_001/ROUTE.json)

[fsm]: ../../../research/HELIX_RX72_IDLE_VALID_BOOT_CANDIDATE_BUILD_001/ooc_functional_repair_001/candidate/project/HELIX_exact4900_bwlow_rx6_atomic_candidate_016/HELIX_exact4900_bwlow_rx6_atomic_candidate_016.gen/sources_1/bd/design_1/ipshared/981b/src/OFDM_demod_TOP_v3.vhd#L197
[wrp]: ../../../research/HELIX_RX72_IDLE_VALID_BOOT_CANDIDATE_BUILD_001/ooc_functional_repair_001/candidate/project/HELIX_exact4900_bwlow_rx6_atomic_candidate_016/HELIX_exact4900_bwlow_rx6_atomic_candidate_016.gen/sources_1/bd/design_1/ipshared/981b/src/OFDM_demod_TOP_v3_wrp.vhd#L284
[fifo]: ../../../research/HELIX_RX72_IDLE_VALID_BOOT_CANDIDATE_BUILD_001/ooc_functional_repair_001/candidate/project/HELIX_exact4900_bwlow_rx6_atomic_candidate_016/HELIX_exact4900_bwlow_rx6_atomic_candidate_016.gen/sources_1/bd/design_1/ipshared/981b/src/OFDM_demod_TOP_v3.vhd#L295
