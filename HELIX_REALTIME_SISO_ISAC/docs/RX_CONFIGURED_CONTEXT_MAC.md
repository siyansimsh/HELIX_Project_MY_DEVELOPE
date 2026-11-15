# 完整 FCG1／FFT／Context／MAC 候選

最新 admission 控制路徑候選與 968-source routed 基準，見 [RX_EVENT_ADMISSION.md](RX_EVENT_ADMISSION.md)。本文下列結果保留各自來源身份；執行中作業與當前門檻以 CURRENT_STATUS 及終態收據為準。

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

## OOC 與 held-Context 後續候選

966-source的 `rx_context_mac_synthesis_001` 已完成完整資源映射：黑盒0、371個MAC接點與1025個Context／獨立Q-valid連線、63 RAMB36及14 RAMB18、36 DSP48。`rx_context_mac_cdc_review_001` 在同一新DCP上完成26個scoped單bit與10個bounded bus規則，1951個實際來源、1965條timed paths與409個constant-driver witnesses涵蓋2374個目的端；14條alias均有同net證據。Critical CDC為0，但full physical CDC仍未qualified。

該版未佈局setup **WNS −1.665 ns、TNS −3009.068 ns、2839個違例端點**。最差路徑由configuration guard fault經tap event、Context輸出遮罩與metadata有效性檢查，到producer RAM enable，共22個logic levels／5.368 ns。完整資料在 `results/rx_context_mac_cdc_review_001/TIMING_FINDING_001.json`；這個失敗與原DCP保留，沒有放寬RF clock或將該路徑設成false path。

968-source新增 `rx_window_context_held` 與其20-case bench，完整MAC候選改用 `held_context`。它只移除512-bit資料輸出上的當edge retire/error mux；enqueue／retire／fault／reset／timeout與ordinal控制維持原邏輯。資料即使在retire無效或fault時仍保持，使用端只能在來源SOF通過原有fence時採用；原mask guard及unconfigured完整top保持原位。

這版已完成20個單元／31次retirements、相同完整FCG1／MAC／Host健康回歸，以及5個獨立完整FCG1／FFT／MAC故障模型，共19個origin WAIT_RETURNED=0。故障涵蓋整grid/SOF suppression、I/Q缺失、window前資料reset、pending GS reset與最後來源word當edge fault，全部serializer／enqueue／completion檢查為0；最後一項來源完成而capture停在12179 words並保存abort sequence1。故障fixture的額外source fault OR是明示simulation injection，沒有把它當作實際FCG1 locked-write或RF故障原因。

負向fixture各case完成時關閉trace，但UDP trace程序仍繼續到全輪結束，產生723470筆無效file-descriptor warnings。各case的bank／JSON與完成點檢查通過；完成點後的trace寫入不納入驗收或延伸時間資格。原log與分類保存在 `rx_context_held_mac_fault_validation_001/TRACE_LIFETIME_FINAL_CLASSIFICATION_001.json`，沒有為清理log重跑已完成情境。未來fixture應等所有case完成後再統一關檔。

968-source的模型收據分別在 `rx_context_held_units_001`、`rx_context_held_mac_validation_001`、`rx_context_held_mac_fault_validation_001`。新OOC與scoped review分別在 `rx_context_held_mac_synthesis_001`、`rx_context_held_mac_cdc_review_001`，各有兩個origin WAIT_RETURNED=0、owned0；資源與連線、1951／2374個CDC witnesses及Critical0均通過，沒有沿用966的資格。

新setup WNS為 **−1.172 ns**、TNS −1826.110 ns、2794個違例端點，hold WHS為0.033 ns。相同時脈及scoped約束下，WNS改善0.493 ns、最差路徑縮短到18個logic levels，但時序仍未收斂。新最差路徑是profile／tap／Context current fault經selected_fire到producer RAM write enable；4.823 ns中1.046 ns為logic、3.777 ns為未佈局的routing估計。原報告與新 `TIMING_FINDING_001.json` 均保存；後續需有明確模型時脈來源的實作驗證，再依實際路徑判斷控制邏輯是否需要進一步調整。這不是實體clock／RF／BOOT資格。執行狀態以CURRENT_STATUS與各root終態收據為準。
