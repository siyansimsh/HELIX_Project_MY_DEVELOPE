# 完整 SDK／TCC1／TX DSP 候選

這一階段把已驗的 TCR1/TGP1/TCC1 元件接入同一個原 SDK/HSC/MAC 與完整 IFFT/CP/FIR 模型。執行入口是 `scripts/test-platform-fault --mode tx-continuous-dsp --root <新的結果目錄>`。未有當次 PASS 收據、數值與 cadence 證據前，不能宣稱 continuous 完成。

## 同次控制與資料

控制命令由 Host 經實際 MAC RX、PS/DMA 模型、HSC 與原 C `readReg`/`writeReg` handler 進入符號地址路由，再由 AXI BFM 存取 TGP1/TCR1。TGP1 的 RF-facing AXI 接到真正 DSP wrappers 裡的兩個原 VHDL slaves；沒有額外放置不驅動運算路徑的設定副本。

每次控制讀取從原 C/SDK TX buffer 取得四個實際回覆位元組，經 MM2S 模型送進原 legacy UDP/MAC。Host 再核對該筆命令期間唯一新增的完整 MAC frame、UDP payload 及 FCS，傳回解析的 wire value。軟體 offset 關聯、DMA/cache 模型與真正 MMIO/IRQ 資格分開。

兩個不同 canonical grids 經 24 個實際 MAC RX UDP fragments、原 stream manager/fifo 到 TCC1 admission，再進 grid buffer、IFFT/CP、upsample FIFO/FIR，最後保存數位 DAC trace。輸入為每框 12180 個 64-bit words，CP output 15472 words，DAC 123776 words；不能用先前元件 fixture 的 `4/3/6` 取代。

006 與後續 MAC ingress002 的已保存版本使用原單框 `tx_buffer_top`。現有候選使用子專案的 `tx_continuous_grid_buffer.sv`，配置兩個完整 12180-word bank，讓一框輸出時另一框仍可收集。每框完整收妥才公開給下游；只在首筆輸出握手產生 release。TLAST、KEEP、總收集 deadline 與 sticky fault 都保留，RAM 不清零，reset 以 publication metadata 隔離舊資料。原共用 P3 buffer 不改。

新元件的 `tx_grid_buffer_units_003` 已通過 16 項 XSim 測試；入口為 `scripts/test-platform-fault --mode tx-grid-buffer-units --root <新的結果目錄>`。滿容量、並行收送、重用、回壓、錯誤與 reset 的單元資格不涵蓋完整 SDK/MAC、CDC、DSP 數值或實板。`tx_continuous_mac_grid_001` 是另一輪相同 24 封包的 A/B 診斷，資料經原 SDK/MAC，但 TCC1 控制直接走 AXI；不能將它當成完整 SDK 控制驗收。

## Ownership 與 reset

UPS wrapper 只衍生新的 ownership 邊界：移除 `p3_event_bridge` component/instance 及舊 permit/busy ports，導出原 `p3_starvation_s` 與 R3，原 arithmetic/FIFO/FIR mapping 保留。每個修改都保存完整 diff，並可逆還原成原 wrapper。原檔與共用 bitstream 不改。

舊 P3 ARM key 不寫入。TCC1 的 commit/release 來自 buffer 的真實握手，CP events 來自 OFDM→UPS，DAC events 來自真正 filter output。舊 D3 status 不套用於新 owner；TCC1 44-word bank 是獨立協定，fixture 的 C1 摘要也不是 BOOT 身份。

`rf_local_resetn` 的來源是既有 lifetime/reset release；原 `triggerTX` 控制 stream-manager transfer 初始化。此來源關係不等於已證明當次 epoch 穩定，仍須從 bootstrap/ARM/END/final 的實際 bank 核對。

不逐框等待 P3 drain。目前完整 SDK 候選在 ARM 後先呼叫 `prepare_end(2)`，只準備 END 的 staging；第二框實際 admission 完成後才呼叫 `end(2)`，其首筆 I/O 是 SUBMIT。仍以原 RF core 的 finished 與完整 frozen bank 驗證完成；所有模型 RF clocks 保持不中斷，TCC1 `F_HOLE`、輸出樣本數與資料路徑均保留。

## END 準備與提交

SDK007 已保存的同批觀測顯示，兩個 canonical grids 共 194880 bytes 完整，247552 個 DAC words 的 247551 個相鄰間隔全部為一個 RF model cycle；六級計數到 2 後，core 回報 `F_HOLE=32`。當時 END 的 12 個 staging words 與 native MASK=4095 已完成，但 Host MASK callback 尚未完成，沒有 END SUBMIT。這是該有限兩框模型的收尾失敗，整輪維持 FAILED。詳見 [同批分析](../results/tx_grid_buffer_validation_001/FULL_SDK_007_END_FAILURE_ANALYSIS_001.json)。

`TxRegisterOwner.prepare_end(sequence)` 回傳保留的 cookie，並保存 `END_STAGED_NOT_SUBMITTED` 收據。它不送 SUBMIT、不宣稱 END 已在 RF 域生效，也不消耗 `last_cookie`。同一 owner 的下一個 TCC 操作必須是相同 sequence 的 `end(sequence)`；其他操作、已知 nonce/epoch/bus epoch/cookie 改變或準備收據變動都會拒絕並中止該次 owner，執行至多一次 best-effort CANCEL。該寫入仍不等於已證明實體 RF_STOP。

準備時的 absolute deadline 涵蓋 staging、期間的資料傳送與提交後的 bank/release，提交不能重設這份預算。沒有背景 timer；呼叫方與正式 supervisor 仍須負責等待期間的 deadline/stop。提交後仍須讀完並保存 44-word bank、驗證命令身分與 profile，再使用匹配 cookie release；逾時、錯誤或 stale bank 不會重試或 release。

Host 行為檢查 26/26 與當時完整 Host/localhost 回歸 1138/1138 通過。加入 RX Context 保存後，目前955-source的整合回歸為1143/1143，見 `results/end_rx_context_host_full_001/RECEIPT.json`。`tx_register_010` 以實際 AXI/BFM 驗證 27 instances、410 transactions、5 Host banks；新增 PREPARE_END terminal 後共有 7 個 terminal attempts，原五次命令提交數不變。原收據保存在 `results/tx_prepared_end_host_units_001`、`results/tx_prepared_end_host_full_001` 與 `results/tx_register_010`；Host／AXI門檻的資格維持各自範圍。

## SDK008 有限兩框同批驗收

`results/tx_continuous_dsp_008/RECEIPT.json` 已取得完整 PASS。CONFIGURE22、OPEN100、ARM73、PREPARE_END16、END55、FINAL SNAPSHOT71筆控制交易分別經原 SDK／MAC wire／native 接點核對。END首筆為SUBMIT、先於此的最後一框實際admission已完成，原absolute deadline保持不變。FINAL bank的六級計數全為2，finished成立，fault／bridge fault皆0，釋放後MASK為0。7個工具／actor及runner共8個origin均為真正 `WAIT_RETURNED=0`，結束owned0；955份來源前後一致。

同批24360個canonical grid words、30944個OFDM words及247552個DAC words已核對；247551個相鄰DAC間隔全為一個RF model cycle。保存traces再以原封不動的數值oracle核對28個IFFT symbols：EVM為 `4.7237052251129965e-5`，其餘七個檢查階段逐值一致，沒有fit／alignment search或新的XSim。完整身份與收據見 [有限模型驗收節點](../results/tx_prepared_end_rx_context_integration_001/FULL_SDK_008_ACCEPTANCE_001.json)。

初次saved numeric runner在載入oracle時因缺repository的 `tools` import path失敗，尚未進入數值比較；`tx_continuous_dsp_numeric_008` 的FAILED收據保留。新 `run_sdk008_numeric_002.py` 只補明確的repository search path，結果保存在新root `tx_continuous_dsp_numeric_008_002`，原runner／oracle／traces不改。這項數值PASS沒有重跑SDK008，也不改寫SDK007的FAILED結果。

此兩框 case 是一般 END staging/提交 API 的整合案例。持續串流仍須驗證長時供料、網路 flow control、MAC 錯誤 fence，以及接近真正收尾時如何選定並提交最終 sequence，不能以預先固定 END(2) 取代長時目標。

## 證據邊界

`0x7e000000` / `0x7e001000` 是明確宣告的 bench C address tokens，用於 profile/command 路由，不是正式 SoC MMIO base。原 SM handler 地址保留。Host deadline 採已觀測的 UDP model cycles 換算；blocking file callbacks 另有 wall budget，不授予 production 25 ms 或 RF_STOP 資格。

003 的控制讀回 wall time 中位數為 32.904 秒；依已通過元件路徑的 264 次必要讀回估算，僅讀回即需約 8687 秒，超過原 3600 秒總上限。003 已透過合作式停止保存部分結果，整輪狀態為 `STOPPED_BY_REQUEST`，不是完整 PASS。後續新結果目錄的離線 group wall budget 設為 14400 秒；模型時鐘、25000 µs 操作 deadline 與連續輸出檢查均不改變。這是離線執行資源配置，四小時也不代表保證完成時間。

完整 IFFT frequency input/output、scaled、CP、FIR input/output、grid、DAC、stage events、原 C handler journal、實際控制 wire frames 與 durable owner barriers 都分別保存。XGMII trace 只略過 frame 外的完整 idle words，frame 中非法 idle controls 仍保留供獨立 decoder 拒絕。

SDK008已閉合有限兩框模型的控制、同批數值與cadence門檻。多框/負向案例、長時吞吐量、MAC error fault fence、正式 control transport/supervisor、OOC/CDC/timing、firmware/DMA 與 physical gates仍待；影片與相干 Range-Doppler也未完成。板卡、部署、RF 與接線操作需當次明確授權；原 P3 DCP 開檔額度為 0。
