# 完整 FCG1／FFT／Context／MAC 候選

966-source新增四個隔離RTL候選，原有完整RX與MAC tops保持原位。`rx72_configured_context_mac_candidate` 重用原 `fft_config_bridge`，在真正AXI clock converter、設定讀回與SEAL之後，才允許釋放資料reset；RF、UDP、control模型時脈分別為4.069010416、6.4與10 ns。

資料路徑為 guarded VHDL FFT → all-source grid tap → window Context關聯 → RXR1/RXS1 → datagram CDC → Ethernet serializer → frame owner →原始MAC。`rx72_context_mac_path_candidate` 重用960-source候選的核心／tap／guard，I與Q valid分別輸入。`rxr1_context_mac_path_candidate` 將512-bit frozen Context拆成既有metadata欄位，STOP仍等待最後RX MAC TERM，不能以serializer完成取代。

網路只輸出已同步到RF domain的sticky fatal level，加入Context guard的upstream faults；guard自身fault不回授到該upstream輸入。這保留原本UDP fault向量的本地觀測與RF level同步分工，尚未授予mapped CDC或實體reset資格。

`rx72_configured_context_mac_xgmii_candidate` 包含原始TX/RX MAC，沿用單一模型 `udp_clk`。實體RX/TX clocks、PHY／PCS／PMA、ARP、板卡I/O與AXI位址未在這個候選指定。其獨立elaboration只檢查埠與階層綁定；完整行為測試另以同一MAC組合的fixture加入明示final-LAST gate，觀察實際XGMII輸出。

`source_context` 必須已在RF domain，於 `observed_window_source` 提供該來源視窗的Context；它沒有自動跨時脈，也不會自行產生ADC tick或相位epoch。guard在所有來源SOF、capture selection之前退列。封包產生器於selected SOF凍結欄位，不能用後續live metadata覆蓋舊grid。

本輪fixture使用超過2^53的schema-valid tick測試精確保存，時基及phase欄位是明示TB assertion。真ADC／decimation sample clock、sync/CFO/CPE/NCO applied-sample epochs、grid內相位變更偵測、一對一未觀察core fault與production session恢復仍待建立。

新 `configured_context_mac_fixture`／`configured_context_host_tb` 沿用實際Host對FCG1與RXR1兩個symbolic AXI windows的控制。實際驗證兩個健康grid／24個RX封包、2個legacy封包與26次Ethernet FCS，包含quiet資料reset、兩次STOP最後MAC TERM，以及第三個grid的post-SEAL設定fault。Context以明確window ordinal及實際wire bytes核對Host保存事件，不採附近時間戳配對。

`configured-control-worker` 的保存順序為raw寫入、包含Context／received mask的事件JSON寫入，最後由原controller ACK。此次變更不改原transport期限、ACK契約或native binary。

準備與差異在 `results/rx_context_mac_preparation_001/`；執行root為 `results/rx_context_mac_validation_001/`。最終 `RECEIPT.json`、`QA.json`、`CONTEXT_MAC_QA.json` 與同批獨立分析均已PASS；[終態稽核](../results/rx_context_mac_validation_001/TERMINAL_AUDIT_001.json)核對966份來源前後相同、9個origin真正WAIT_RETURNED=0、結束owned0。runner保留實際parent wait並協同停止，不因觀察逾時重啟作業。

同輪admitted inputs按phase為15360／15360／2445 pairs；健康輸出共24360 words，第三個grid在1044個selected words後中止。3個來源Context均先於來源SOF建立並按ordinal退列，quiet資料reset未重新使用舊token；第三個fault後guard faults=48（UPSTREAM16／ABORT32），封包／MAC完成計數維持24。9個實際banks及兩次STOP TERM fence均核對。兩筆Host事件的全部Context欄位與received mask=4095精確保存。這些數字屬當次模型結果，不是實體RF因果或production恢復資格。

此輪沒有重新開啟原P3 DCP，也沒有產生新IP、板卡、RF或部署操作。完整FCG1／MAC模型PASS仍不等於長時供料、production25ms、RF_STOP、完整CDC／佈局繞線、即時影片或相干Range-Doppler驗收。
