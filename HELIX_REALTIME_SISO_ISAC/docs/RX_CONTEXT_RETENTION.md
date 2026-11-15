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

被動 input 觀測候選與原版／候選雙實例 bench 保存在 `results/rx_input_time_probe_preparation_002/PREPARATION.json`，預計比較4個完整 grids、48720個 output words，並觀察6次 trigger／first-input。這仍是未編譯候選，原始 VHDL 與正式完整 RX wrapper 尚未套用。

後續使用同目錄的 `run_probe_validation_002.py <fresh results root>`；只有 owned0 才能啟動。`RUNNER_PREPARATION_002.json` 僅證明168個來源綁定、mocked Tcl 控制流程與隔離停止 predicate；`ADMISSION_GUARD_CHECK_002.json` 只執行唯讀 admission 模式，沒有驗證正向子程序生命週期或 XSim。001保留，002修正模擬子目錄停止請求的狀態分類。兩個被動觀測埠不會自行產生有效 RF tick、phase 或 source-SOF token，也沒有修正原始 I/Q valid 約束缺口。

所有來源SOF的Context佇列隔離候選在`results/rx_input_context_queue_preparation_001/`（`PREPARATION.json`與`CONTRACT.md`）。512-bit metadata以早於output SOF的first-input token傳遞，capture沒有選取的grid仍須退列。12個宣告單元情境與runner已備妥，但尚未編譯／執行，也未接入真實VHDL／RXM1；FIFO本身不能證明core一對一、pipeline flush或真實clock/phase。

reset來源審查與四項動態觀測的準備在`results/rx_input_reset_probe_preparation_001/`。GlobalStart未直接接fifo/FFT reset，b0 reset分支未指派FIFO read；這些是來源事實，不能據此宣稱已觀察到資料損壞。新6-port候選逐byte反向可還原原檔，尚未compile/sim。raw input-present與真正FFT acceptance分開；先觀察read期間的GS/RF reset及release，再決定恢復與token lifetime策略。
