# RX Context 保存與 ACK

`scripts/rxr1-control-worker` 的 event sink 與 `scripts/full-rx-socket-worker` 現在會在接收事件 JSON 中保存 `context` 與 `received_mask`。Context 直接來自該事件；未觀察到 Context 時保存 `null`，不補造 tick、epoch 或 phase。raw bytes、部分封包的原始 index、status 與 binding 均沿用原路徑。

原順序保持為 raw／fragment 寫入、事件 JSON 寫入、最後 ACK。JSON 保存失敗時，實際 controller 不會 ACK 或清除 pending event。這項修改只保存接收端已持有的資料，不賦予來源新的時間或相位資格。

## 同批證據

- `results/rx_context_current_units_001` 與 `rx_context_current_socket_001` 保存原程式缺少 `context` 的負控制；只接受指定的 `KeyError: 'context'`，其他錯誤不視為成功。
- `results/rx_context_candidate_units_002` 的四項 Host 檢查涵蓋完整事件的 raw／Context 在 ACK 前保存、部分事件的 mask／fragment indices、缺少 Context 保持 null，以及 JSON 寫入失敗不 ACK。測試透過原 sink 的 AST 與實際 controller ACK 路徑，使用明確的 callback models，不代表完整 RTL worker 驗收。
- `results/rx_context_candidate_socket_001` 執行完整 socket worker，使用同一批已保存 RTL 輸出：23 grids、8 windows、276 UDP datagrams。`worker_output` 保留每個 raw、事件 JSON、ACK 與 `SOCKET_QA.json`。輸入的 RTL arrival spacing 沒有保留，屬 localhost／Host 檢查。
- 初版候選單元有一項把空 pending queue 的 tuple `()` 誤寫成 list `[]`。失敗保存在 `rx_context_candidate_units_001`；`rx_context_retention_preparation_004` 只修正此測試預期，兩個 worker 與 socket 測試的 bytes 和已通過版本相同。

兩個新測試模組為 `tests/test_rx_context_retention.py` 與 `tests/network_rx_context_checks.py`。前者納入一般 discovery；後者只在 `scripts/test --network <新的收據路徑>` 執行，避免一般單元入口自動開啟 localhost socket。

## 未完成的來源整合

現有完整 RX fixture 的時間／phase 欄位仍接零；保存這些欄位不代表它們有效。RF input tick、clock epoch、phase epoch、source SOF 與選取 grid 的 token 關聯、CP／pilot 關聯及 Range-Doppler adapter 仍待驗證。本次 RTL／localhost 證據的 `physical_transport_qualified`、`rf_time_qualified` 與 `phase_coherence_qualified` 保持原本的 false。

Host 單元含超過 JavaScript 精確整數範圍的 Context 值，只驗證 Python JSON 保存的精確性；尚未驗證瀏覽器中的大整數處理或科學資料時間軸。此處也沒有新增 RF、CRC 評估、板卡、部署或接線操作。

被動 input 觀測候選與原版／候選雙實例 bench 保存在 `results/rx_input_time_probe_preparation_002/PREPARATION.json`。`rx_input_time_probe_validation_001` 已實際編譯／XSim／Host PASS：4個完整 grids、48720個 output words逐byte相同，6次trigger／first-input及invalid trigger後延後valid均核對。原始VHDL與正式完整RX wrapper尚未套用；已觀察到原core缺少I/Q共同valid fence，時間／phase資格仍為false。

`RUNNER_PREPARATION_002.json` 與 `ADMISSION_GUARD_CHECK_002.json` 保留準備當時的範圍；正向編譯、模擬與子程序生命週期另由新validation root證明。001保留，002修正模擬子目錄停止請求的狀態分類。兩個被動觀測埠不會自行產生有效RF tick、phase或source-SOF token，也沒有修正原始I/Q valid約束缺口。

所有來源SOF的Context佇列隔離候選在`results/rx_input_context_queue_preparation_001/`。`rx_input_context_queue_validation_001` 已實際PASS：12個單元情境、37次retirements，涵蓋24來源／23選取、滿載交換、overflow／underflow、abort、counter耗盡及reset遮罩舊RAM。512-bit metadata為人工opaque模式；尚未接真實VHDL／RXM1。所有來源SOF均須退列，FIFO本身仍不能證明core一對一、pipeline flush或真實clock/phase。

`rx_input_reset_probe_validation_001` 的四項raw reset觀測亦已PASS。GS0期間retained read與raw FFT input-present各65個edges，FIFO reset為0；RF reset後首個release有1個raw present edge，GS仍0時有9個，先在IDLE清read再reset的fixture則為0。raw input-present不等於FFT acceptance、資料損壞或安全恢復資格。current BD的GS為常數1，因此GS切換情境屬隔離壓力測試；fixture的雙reset bootstrap未授予production恢復資格。

`rx_fft_window_probe_validation_001` 已實際PASS：8個被動ports、4個連續grids、56個symbols、57344個FFT input pairs及48720個輸出words。Host依完整且唯一的Re/Im bytes查回原始input pair，核對direct／CP FIFO來源與未修改reference輸出。第一筆FFT來源相對第一筆CP輸入的model-cycle偏移為704、704、792、796；不能套固定clock偏移填tick。這是該模型的sample provenance，尚未建立真ADC／decimation／sample-clock epoch或物理window／phase資格。

四組均在955-source下完成，25個origin皆為真正WAIT_RETURNED=0、結束owned0；詳見[隔離觀測驗收](../results/rx_fft_window_probe_preparation_001/RX_OBSERVATION_ACCEPTANCE_001.json)。下一步須在隔離candidate處理I/Q fence、reset read／FFT pipeline flush與core一對一，再把正確window來源Context接到所有來源SOF、且在capture selection之前退列。原IP、DCP、BOOT與歷史收據保持原位；正式完整RX的時間／phase欄位目前仍為0。

新增的 `rx72_guarded_core.vhd`／`rx72_guarded_core_wrp.vhd` 已在957-source下通過隔離回歸：4個正常grids／56symbols／57344個FFT input pairs／48720個輸出words保持原版bytes，並驗證I-only／Q-only valid當edge fence與sticky fault、真FIFO read期間GS／RF reset後無殘留raw input。reset另明確清read、FFT-shift／後段valid與LAST；fault當下遮罩輸出VALID。lane fault只由明確RF reset清除，未建立整個session的恢復資格。原先955份來源hash全部未變，舊完整RX top仍未改接此candidate。

新 `observed_window_source` 在原b0 data register之前標記第一symbol的第一筆direct FFT來源，測試用實際input pair bytes核對該事件；它本身沒有產生ADC tick。7個origin WAIT_RETURNED=0與owned0見 [guarded core驗收](../results/rx_guarded_core_validation_001/TERMINAL_AUDIT_001.json)。同一健康模型的SOF皆早於下一個window-source，延遲分別9910／9910／10930／10931個model cycles，供後續one-pending關聯fence設計使用；尚未實作missing-SOF fence，也沒有core一對一、完整metadata flush、真sample-clock／phase或physical timing資格。

## 後續版本與完整 MAC 整合

上述 prepared／pending 敘述保留各輪當時的證據範圍。960-source 的 `rx_window_context_guard` 與 `rx72_context_path_candidate` 已完成20項guard單元、24來源／23選取grid／276個實際RTL封包／23個Host Context，以及5項capture fault整合。全部17個origin wait回傳0，錯誤情境輸出封包為0，詳見[聯合驗收](../results/rx_context_integration_preparation_001/INTEGRATED_ACCEPTANCE_001.json)。這輪沒有包含新Context的完整FCG1／MAC組合，時間仍是testbench assertion。

接續966-source新增隔離的完整設定／MAC候選，並讓 `configured-control-worker` 也在事件JSON保存Context與received mask。其測試結果獨立記錄，不能將960-source的PASS直接套用；設計、入口與目前限制見 [完整Context／MAC整合](RX_CONFIGURED_CONTEXT_MAC.md)。當前執行狀態以 [CURRENT_STATUS](CURRENT_STATUS.md) 及該次收據為準。
