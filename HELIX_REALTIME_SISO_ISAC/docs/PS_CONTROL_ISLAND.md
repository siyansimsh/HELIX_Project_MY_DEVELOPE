# PS39／128-bit／三目標 island／HWE／MAC 整合

`ps_control_island.sv`是新的production control mount：39-signal HPM1 adapter→既有vendor128→32／AXI4→Lite／40-bit guard／PS CDC→page0共用AXM三target island；page1保留外部HWE CSR接點。`ps_island_integrated_002`把它接上既有完整RX／HRE／HDS／HWE／原MAC模型，沒有使用TB的AXM替代目標，也沒有重建原C／A53 binary。

FCG1使用實際clock converter／guard與原VHDL configuration registers，RXR1是完整session／producer／frame CDC，ISQ1包含實際binding／sequence core／snapshot。**本批沒有FFT datapath或RXR1 payload送入共用MAC**；RXR1只讀ID/version及錯誤情境。這些缺口仍在完整系統主線上。

## 同次控制資料與身份

新root共**11,507筆PS callbacks**，cases分別10,921／58／271／58／199；加55個RX injection、53個HRT attempts、5個finish與1個TX-domain fixture stimulus，共11,621個IPC commands。每筆callback核對source128／Lite40／target12的實際握手、DWORD lane／WSTRB／response與ID，沒有時間近鄰配對。FFFF→0000的source ID roundtrip保持。

**55fresh HRC／54actual HRE／53actual AXM／51正常control＋1actual SLVERR error reply＝52完整wire/FCS frames**。錯誤peer由實際RX guard拒絕，HRE96但fake DMA95在backend前拒絕，已完成CPwrite後錯誤HRT末word仍被攔在88bytes、0wire／無fake IOC／pending只失敗一次、不重送。原VHDL跨cases3writes／3reads；正常case退休51筆。

正常case先完成FCG1 profile與RXR1 ID/version，再以fresh HRC對ISQ1 bind不同nonce `99aabbcc00000404`；fixture在獨立7.4ns TX clock送commit／release／start／complete各一次。隨後cookie77的完整32-word frozen bank由**32個新的HRC／HRA與原MAC frames**逐字回傳，與同次硬體模型bank相符。Fabric-cycle兩words只記錄觀察值，其他固定欄位另核對預期；fixture TX events不是原TX waveform或RF時間關聯。AXM、HWE、RXR1與ISQ1 nonce沒有混成BOOT identity。

## PS adapter與 ownership

`ps_hpm1_control_entry.sv`的39個logical signals在名稱／方向／寬度上符合本機PS XCI。AWUSER／ARUSER各16bits明確終止，PS不存在的AWREGION／ARREGION接0；runtime逐筆保存變動USER值並核對region常數。`ALLOW_USER_DROP`預設0，只有明確設定1才允許elaboration。這是明示的trusted-control metadata處理政策，**不是master認證、access-control或安全資格**；正式SoC仍須決定平台政策。

Test map仍是明確的`0x00B0020000`、BASE_VALID預設false；原BD25MI／segments與實體base allocation沒有改動。HWE IRQ仍是目前PS port的事件來源，RXR1／ISQ1 idle faults的完整通知與GIC／deferred handler還未掛接。

原Host fake DMA trace最多256個events。本批沒有擴充trace或更改C binary：每次callback另由既有公開`hdd_info` API取得TX owner state、已完成前綴與HCT pending。每筆24-word HWE immutable readback都觀察到TX_FILL／completed=job−1／pending1，ACK則觀察到TX_IDLE／completed=job−1／pending0；trace飽和後仍逐筆核對。這是fake DMA model ownership證據，沒有實體cache／DMA／MMIO資格。

## 中止的第一輪與模型傳遞調整

`ps_island_integrated_001`因逐筆request fsync，Host actor被觀察到等待`jbd2_log_wait_commit`；當時117.1秒／1329callbacks的進度不足以支持既定600秒完整scope。Agent僅對該root提出協作停止，原worker／runner皆保存STOPPED_BY_REQUEST，並另記來源為Agent fixture修訂，**不是使用者pause或global stop**。部分資料不計入本次PASS。

002只將新fixture的model request改為close後atomic rename，省去逐筆fsync；完整51筆正常control、DUT、C binary與600秒simulation group budget保持。Source／receipt仍封存，未宣告model傳遞的power-loss資格或實體25ms效能。Production `storage.atomic_bytes`與原fixtures未改。新stdout1146bytes、missing-file warnings0。

## 原始 mapped 資源與後續 constraints review

以下記錄原 synthesis／唯讀 review 的限制；後續 [有效 model constraints 與 copied-IP review](PS_MOUNT_CDC_REVIEW.md)已完成 16 組 6.4 ns／2,932 timed paths、13 個保留警告的逐項分類與三個 IP 的實際輸出 containment。原 FAILED 收據與生成偏離均保留，沒有重跑 synthesis 或完整控制模型；physical／SoC 資格仍未完成。

`ps_island_mount_synth_001`在新root複製兩個PS IP與FCG converter XCI，初始copy的gen_directory改為本地；Vivado又將FCG copy改回相對路徑，9個generated files落在子專案根目錄`fft_cfg_ip.gen`。恢復檢查抓到這項偏離後，原位保留、另存SHA archive並加入精確ignore；原14項加本次9項共23個post hashes已核，preimages未完整取得。後續generation仍須修正輸出目錄控制，不能只改JSON gen_directory。Component parameters與所有原IP輸出SHA保持。新mount OOC為**9493LUT／21828FF／47.5BRAM／0DSP／0blackbox**。外部FFT slave／HWE／MAC不在此OOC內。

原始model STA顯示WNS+0.076ns／WHS+0.046ns／0failing endpoints；CDC37Info／0Critical／17Warning（CDC-2×4、CDC-5×1、CDC-15×12），沒有新增自訂timing exception。Warnings位於保留的RX frame FIFO同步器／Gray pointer／frame pointer，尚未waive。

唯讀開啟的是這份新MOUNT DCP，primitive mapping前後一致、沒有resynthesis或write_checkpoint；**沒有開原P3 DCP**。補充check_timing顯示1197inputs／380outputs無IO delay；沒有no_clock或unconstrained internal endpoints。十條bus-skew constraints皆為3003ns，與vendor XPM handshake無clock時1001ns×3的fallback相符；本次腳本在synth後才create_clock。大於100-bit bundle的vendor fallback max-delay亦不能作有效model-clock預算。

因此這批只取得resource mapping，**model CDC／timing尚未閉合**。需在這份新DCP上校正clock／constraint建立順序、核對每條bundle及實際source bits，再處理FIFO的17warnings；不能以raw正slack或fallback的MET授予整板資格，也不追溯改寫舊收據。

## 接續主線

有效 model-clock bundle／FIFO review 與 copied-IP containment 已由後續階段完成。[同top PS資料／MAC模型](PS_DATA_MAC_ISLAND.md)另接完整FFT/RXR1與單一三路owner，通過一個grid／17FCS；該輪由PS BFM驅動，原C dispatcher與完整legacy engines尚未接回，不能合併為本頁原C模型的同次結果。接續補完整C/HRC閉環、正式SoC candidate與明確address/reset／IRQ契約、新top OOC/CDC/PNR；接realBSP DMA/cache/MMIO、persistent buffers、GIC/deferred IRQ／CPU abort與startup/main/linker。完整continuous目標ACTIVE。
