# HELIX Real-Time SISO ISAC

目前 [原C／完整FFT／RXR1／單MAC同次閉環](docs/PS_DATA_NATIVE.md)已完成8個fresh HRC→actual HRE→原C→HRT、11,437 PS callbacks／137 targets／一grid／24 FCS；三路完成數8／4／12正確，C交易與FFT資料重疊。下一步完整legacy engines、aggregate faults/IRQ、正式SoC／BSP及新top OOC/CDC/PNR；實體DMA／長時／25ms／continuous RF尚未驗收。恢復先讀 [CURRENT_STATUS](docs/CURRENT_STATUS.md)。下列歷史階段依各自收據解讀。

先前 [Lifetime observed assembly](docs/LIFETIME_OBSERVED_ASSEMBLY.md)完成六wrapper案例、三domain停鐘reset／preoffer與新scoped model WNS+1.292／0FAIL／HWE300timed。當時saved HRE/AXM缺口已由上述同次閉環補上；模型時序仍不授予整板資格。

先前 [Observed DMA control](docs/OBSERVED_DMA_CONTROL.md)已完成HDS commit/readback→DMA→MAC event→retire→ACK及A53部分連結；完整lifetime wrapper缺口由上述新階段補上，並不代表實體DMA／整板已驗收。

先前 [HRT full-packet event CSR](docs/HRT_WIRE_EVENT_CSR.md)以ABI v2提交／讀回96-byte HRT，逐beat匹配後才進原MAC；14 RTL units與三個component案例通過。當時DMA前置順序缺口已由上述observed HDS補上。

先前 [DMA duplex control](docs/DMA_DUPLEX_CONTROL.md)已接RX／HCT／TX單actor supervisor與MM2S backend候選，15個Host fake-hook案例及A53 partial closure通過；MAC事件來源後續已接HWE。實際MMIO／IRQ、韌體與physical／RF仍待完成。

恢復先讀 [CURRENT_STATUS.md](docs/CURRENT_STATUS.md)。最新 [DMA RX owner／cold-clock 整合](docs/DMA_RX_OWNER.md)加入實收長度、cache／buffer 使用權與真實 A53 BSP backend：native9/9、兩個 cold-clock profiles／68 wire，以及 A53 partial link。完整 firmware、實際 DMA／IRQ、整板 PNR、25ms 與 continuous RF 尚待完成；各階段數字依各自收據保存。

最新[完整FFT／MAC OOC與scoped review](docs/FULL_MAC_XGMII_SYNTHESIS.md)已映射原FCG1／FFT／RXR1／TX-RX MAC：15799LUT／30753FF／74BRAM／36DSP、黑盒0；同DCP371接線／1254個C-pin clocks／1949個bus source bits已核對。[同次Host設定／RXR1／full FFT-MAC](docs/CONFIGURED_HOST_CONTROL.md)亦已通過：2個received grids與同次tap逐byte一致、26 wire/FCS、9 banks及partial fault清理；原FCG1 Host四AXI情境保持。目前590source pins，Host096完整612/612 PASS；[C外部fault candidate](docs/CONTROL_EXTERNAL_FAULT.md)以79 actors／75個callback位置完成保存回應重播，後續[同次MAC/C事件](docs/LEGACY_CONTROL_EVENTS.md)已完成離線送達，production SDK／整板仍未接。[SD-FEC實際診斷](docs/SDFEC_P3_DIAGNOSTIC.md)與P3唯讀開檔已成功；[額外一次P3接點查詢](docs/P3_BOUNDARY_CURRENT.md)已完成，TX7292筆前後相同、MAC889個C-pin clocks核對；兩個原MAC aliases仍待離線追查，額度剩餘0。Physical clocks／整板PNR／continuous RF仍待完成。恢復先讀[精簡目前狀態](docs/CURRENT_STATUS.md)。 後續[同次返程閉環](docs/LEGACY_RETURN_CHAIN.md)已核68wire/FCS（6PS/58SM/2HRT）與2matching C digital TX completions；實際firmware/PHY與TX fault組合仍待驗收。

[共享RX router](docs/SHARED_CONTROL_RX.md)已接原MAC與完整C控制鏈：21Host／8reply／13未受理、8個legacy frames逐拍保留，另11個queue/fault/stall units保存。新OOC2206CLB LUT／3328registers。後續原RF/ARP與新SM雙向bounded fixture已完成；[ASCII consumer候選](docs/LEGACY_ASCII_CONSUMER.md)完成14命令／46checks／10000任意byte輸入與6筆保存PS重播。後續[同次MAC/C fixture](docs/LEGACY_CONTROL_EVENTS.md)完成6PS／2HRE／1router fault確認、1真實RTL register transaction，pending HRT不代填TX completion；實際DMA/firmware與返程網路／持續吞吐仍未接。

後續[理想OFDM數值與同批JPEG](docs/FFT_NUMERIC_OFDM.md)已將已保存canonical grid經原FFT／MAC／Host／新鮮MATLAB解碼，3/3 CB與TB CRC PASS、TB與160×90 JPEG SHA相同；12actual wire/FCS、3banks及same-run raw核對，grid EVM0.1876%。原TX RTL／RF未模擬、沒有新camera或browser驗證；原assembler-method failure與0新simulation／decode的saved analysis分開保存。Host072完整523/523 PASS。

新增[HRC1 控制候選](docs/REGISTER_RPC.md)：已查明原SDK write無裝置ACK、read只有四bytes且預設timeout200ms。Portable C handler與Python明確lifetime／window／sequence的localhost互通24checks PASS，FCG1 configure/verify28筆、RXR1 open/PREPARE83筆與真實durable barriers完成；register值仍為callback models，未接firmware／實板或放寬25ms。

後續[Control DMA metadata envelope](docs/CONTROL_ENVELOPE.md)已補上候選完整封包／peer契約：14個新RTL情境、6份actual envelopes／576bytes→C dispatcher的22checks通過；OOC427LUT／1020registers／黑盒0。原DMA/ASCII與shared UDP未改，尚未接實體length／peer reply routing或truthful bus backend。

新增[explicit-peer reply/MAC候選](docs/CONTROL_REPLY.md)：可重用HRC/legacy/RXM1三來源boundary已通過17情境、10wire/FCS與7localhost payloads；沿用pinned C回覆，未執行新register backend。OOC表列1874CLB LUT／2618registers／4.5BRAM，MAC外接；同筆live RPC、firmware/DMA及實體clock/reset仍待完成。

後續[AXI transaction engine](docs/AXI_TRANSACTION_ENGINE.md)已通過22情境／32 frozen banks與native decoder核對；10筆直接連FCG1／原VHDL／RXR1 frontend的模擬交易包含SLVERR，六個timeout在late completion後維持失敗。Engine-only OOC335LUT／879FF，Host079完整544/544；PS-facing frontend的後續整合見下段，physical clock/reset與實板驗證仍待完成。

新增[AXM1 mailbox與native backend](docs/AXI_MAILBOX_BACKEND.md)已補上symbolic PS-facing frontend：fresh C HRC→實際RTL mailbox/engine/FCG1或RXR1→C reply完成15筆與五類backend failure，15個RTL units及550/550 Host tests通過。Mailbox＋engine OOC1345LUT／1946FF；HRE/HRT/MAC的後續fixture整合見下段，physical MMIO hooks與firmware/DMA仍未整合，25ms／實板資格保持未驗證。

後續[同筆控制交易](docs/CONTROL_TRANSACTION.md)已完成fresh localhost→RTL HRE→C/AXM→HRT/shared MAC→原MAC wire→Host：13requests／12HRE／11backend交易／11control replies，另2expected no-reply，13FCS含2saved background frames。Host081556/556；該輪起點是decoded UDP boundary，新RX parser整合見下段，DMA/firmware/MMIO未接。當次Host fixture回覆40～825ms超過25ms，不授予production或RF資格。

新增[原 MAC RX/IP/UDP接收與完整校驗](docs/CONTROL_RX_INGRESS.md)：建構Ethernet/XGMII經原RX MAC/parsers→完整UDP校驗→HRE/C/AXM→TX/Host，21requests有8reply、13個異常／不符契約樣本在C前拒絕；另2frame回壓unit，Host082562/562。Endpoint OOC1510LUT／2529FF、零黑盒，MAC/PS外接；legacy/RF/ARP routing與實板仍未接，105～939ms fixture時間不授予25ms資格。

新增[完整legacy RX整合](docs/LEGACY_RX_INTEGRATION.md)：原ARP/IP/UDP與RF stream-manager接回原MAC/shared router，兩個bounded burst各1553 input/output words、三次transfer與control queue fault通過。原fragmenter在保存的負向fixture有1536→1622words／86次hidden captures；隔離candidate修正，原檔不改。兩份component OOC零blackbox，但stream-manager有41個model interclock setup fails（WNS -0.418ns），仍待CDC／physical review；ASCII命令、C fault實際送達及firmware未接。

後續[新SM CDC／雙向整合](docs/LEGACY_CDC_REVIEW.md)已將41個endpoints分成36Gray／4reset／1組合RX-enable，修正Critical CDC-10；兩個clock profiles各1553 upload／113 constructed-return words exact。新SM OOC884LUT／1298FF／2BRAM／零黑盒，限定review保留36Gray與101級間timing，只切5個單bitfirst stages，unplaced WNS+2.962ns/setup0/Critical0；8個Gray warnings保留，physical/reset/整板PNR及C事件／firmware仍待完成。

固定主線：exact 4.900 GHz、BW_LOW、30 kHz SCS、1740 subcarriers、QPSK 490/1024、TX7.2x → RX7.2x → Host。

恢復先讀 [CURRENT_STATUS.md](docs/CURRENT_STATUS.md)，再執行 `scripts/helix-isac resume-check` 並核對所需收據。精簡狀態包含目前版本、已完成門檻、前五個 blockers 與下一個安全動作，每次 checkpoint 自動刷新並保存 SHA；不要手動修改 generated 文件。只有追查特定實驗才開 [完整交接](docs/HANDOFF_CURRENT.md)、[PROGRESS](docs/PROGRESS.md) 或 [實驗索引](docs/EXPERIMENT_INDEX.md)。既有歷史保留；新 PROGRESS 只追加新增／變更摘要，完整測試清單仍在每世代 checkpoint。 每輪收尾請依實際收據更新 checkpoint 的 `status_summary.accepted_gates` 與 `status_summary.blockers`；一般自動刷新會保留這份優先序摘要，避免舊 writer 蓋掉新決策。完整任務在 [TASK.md](docs/TASK.md)。後續可要求「讀取 `HELIX_REALTIME_SISO_ISAC/docs/CURRENT_STATUS.md` 並繼續」；原本的 HANDOFF 恢復指令仍會先導向精簡狀態。

[FCG1 FFT configuration](docs/FFT_CONFIG.md) 已把實際 vendor AXI Clock Converter、原暫存器讀回／seal 與資料 reset release 接上 full RX candidate。14設定情境＋4完整路徑情境、另2個零輸入 fault 情境完成 XSim；保存 trace 修正分析確認2 grids／24 frames與同次 tap bytes一致，fault後不輸出 partial grid。原 analysis FAILED 與修正收據分開保存，沒有重跑已完成模擬。配置路徑的後續 OOC mapping 見下方；physical CDC／platform與RF資格仍未完成。

後續 [Configured RX OOC／限定 review](docs/CONFIGURED_RX_SYNTHESIS.md) 已映射這份新增配置路徑：13430 LUT／29326 FF／65 BRAM tiles／36 DSP，黑盒0。同DCP核對26條 single-bit exceptions、10組仍 timed buses、1942實際source FF／1956 timed destinations及418常數driver；Critical0，保留 warnings與268／381未約束I/O。這補上前述OOC mapping，physical clock/reset／full CDC／routed timing與RF資格仍未完成。

[Platform／MAC尾端](docs/PLATFORM_INTEGRATION.md) 已保存20份來源接線、31條位址宣告與P3基底lineage，原MAC另以24份保存frames完成逐byte／FCS核對及bad／oversize負向測試。最後ingress LAST早於XGMII TERM945個model cycles；該早期replay未含同次RXR1 STOP；後續完整同次驗證已見上方FCG1／MAC整合。Host實體介面MTU快照1500，長RXM1需8348且fronthaul未選定。目前保留pinned P3基底；[實際接點盤點](docs/P3_BOUNDARY_CURRENT.md)已取得clock/net，兩個MAC aliases仍待離線追查，實際endpoint與新candidate reset/CDC/PNR尚未完成；沒有實板或RF資格。

本子專案優先重用 `tools/helix_isac_demo`。歷史 11/11 MP4、11/12 單 JPEG RF 結果保留原位；新輸出只寫本子專案 results 的新目錄。Saved RF Replay 是本次 Host 重播，不能計為本次 RF 驗證。當前新 RF、部署與接線授權均為無。

可執行的目前入口：

```bash
HELIX_REALTIME_SISO_ISAC/scripts/helix-isac resume-check
HELIX_REALTIME_SISO_ISAC/scripts/test
HELIX_REALTIME_SISO_ISAC/scripts/helix-isac status
HELIX_REALTIME_SISO_ISAC/scripts/helix-isac stop
```

啟動／HTTPS Camera／驗證見 [Host Demo Runbook](runbooks/HOST_DEMO.md)，證據見 [EXPERIMENT_INDEX](docs/EXPERIMENT_INDEX.md)。目前有 Saved RF Dashboard、HTTPS/token Camera ingress、canonical QPSK prepare、有限常駐 encoder／decoder、Synthetic RD 與 P3 guard 候選。真實手機、persistent RF／OTA／風扇 RD 尚未完成；不得將 Host PASS 當成這些項目的驗收。

環境：Python 3.10、NumPy、Pillow；新鮮 encode／decode 另需既有 MATLAB＋5G Toolbox，browser proof 需已安裝的 Chrome，native candidate test 需 g++；native session build 另用既有 Boost Property Tree 與 OpenSSL headers/library。沒有安裝全域套件、修改系統 trust 或 firewall。

已新增只接受 loopback 的 native Session owner，10 個真實 Host UDP／synthetic peer 情境通過；來源與限制見 [NATIVE_SOURCE_AUDIT.md](docs/NATIVE_SOURCE_AUDIT.md)。這仍不是實板 RF 入口。

有限 native capture → 新鮮常駐 MATLAB decode → CRC/TB/JPEG → Dashboard 已接通，並有同批次桌面／390px Chrome 顯示證據。來源與多 TB attribution／更正規則見 [CAPTURE_STREAM_CONTRACT.md](docs/CAPTURE_STREAM_CONTRACT.md)。新 loopback acquisition 已能與 decoder／Dashboard 交錯；真實相機 RF 尚未接通。

多 TB 已完成 Host 整合：每張各3 TB的合成 JPEG，原兩張／6 TB 桌面及390px同批次顯示通過；新四張／12 TB 用於 capture 期間的實際 Chrome 驗證。仍不是 continuous RF 資格。

常駐 decoder 提供 READY 後逐筆 publish／collect 與最多2筆 in-flight 回壓；synthetic stream plan 已接通有限 native acquisition／decode 交錯。預編碼的 `live_dashboard_001` 有12/12 CRC／4/4同批次onload，renderer停滯不阻塞acquisition。見 [REALTIME_DASHBOARD.md](docs/REALTIME_DASHBOARD.md) 與 [STREAM_OVERLAP.md](docs/STREAM_OVERLAP.md)。

runtime Camera HTTP upload → canonical encoder → immutable TX ledger → native UDP → 新鮮 decoder／Dashboard已接通：原多TB9 CRC／3 onload及另一單TB6 decoded／5 onload分母見 [RUNTIME_CAMERA_TX.md](docs/RUNTIME_CAMERA_TX.md)。

共用`RuntimeCoordinator`提供`start-runtime/status/stop/pause`及HTTPS getUserMedia／upload頁面，已有有界payload保存、產品fsync-before-ACK與非阻塞encoder drain。已保存的Chrome假鏡頭run有6 CRC／6影格／6 onload，多TB另有9 CRC／3影格／3 onload；這條協調器仍限12 TB的finite synthetic loopback。見 [Durable IPC](docs/DURABLE_IPC.md)、[Host效能](docs/HOST_PERFORMANCE.md)、[Runtime service](docs/RUNTIME_SERVICE.md) 與 [操作runbook](runbooks/RUNTIME_HOST_SERVICE.md)。

新增[常駐Host decoder](docs/ROLLING_DECODER.md)：動態jobs／有界slots，同一MATLAB process完成72個Saved RF jobs，另四-slot window16 jobs、CLI stop、空END與陌生artifact保留通過。`start-runtime`現在預設接rolling decoder，新的Camera／synthetic UDP多TB批次9 CRC／3 JPEG／3 onload，正式HTTPS假鏡頭批次6 CRC／6 JPEG／6 onload；slot退休後可由明確有界的raw／TB／DMRS／JPEG與原始IPC副本驗證同批次顯示。`--decoder-mode finite`保留舊入口。原native12 TB與[4-bit counter／epoch限制](docs/COUNTER_SEQUENCE_CONTRACT.md)未解除，實體手機、continuous RF／RD及長期穩態資格仍未完成。

新增[ISQ1隔離sequence ABI](docs/SEQUENCE_ABI.md)：TX64-bit events／soft-reset epoch／request-cookie frozen bank，XSim18情境及20個P3 monitor handshake frames跨4-bit wrap通過；沒有I/Q datapath或RF。[C++ reader／guard](docs/SEQUENCE_NATIVE.md)已有74個callback-model cases、31-bank cross-language核對、明確cookie起點與真實candidate file／directory fsync；新增[register frontend／adapter](docs/REGISTER_FRONTEND.md)：symbolic AXI4-Lite、instance CDC、retained-cookie frozen context，14個RTL情境與51個compiled cases通過；尚無實板base map／SDK transport、RX wire／phase metadata與整合CDC／timing資格，既有binary與finite gates維持。

新增[RX metadata來源稽核／RXM1 Host候選](docs/RX_METADATA.md)：14份source pins、帶grid／packet identity的獨立格式與最多4-grid重組。27個unit cases、1,000個synthetic grids及保存RF bytes的Host構造header換序重組通過；Host證據本身不構成producer／實體transport／RF ticks或phase資格，未接原native或解除finite gate。

另完成[RXM1隔離RTL producer](docs/RXM1_RTL.md)：兩bank accepted-event擷取、完整capture後封包化，現版24個SV情境／13grids／156包與Host逐byte核對，43 BRAM OOC resource synthesis及首grid後live XSim standby CLI stop通過。後續[reference RX72邊界](docs/RX72_BOUNDARY.md)已接未修改的完整FFT／wrapper與vendor FIFO simulation models，核對1-based SC／symbol、whole-grid LAST及I/Q marker bytes；實板top／transport、clock/reset／CDC、routed timing與RF資格仍未完成。

新增[RXM1 datagram transport](docs/RXM1_TRANSPORT.md)：保留TLAST的frame CDC與原UDP/IP/Ethernet serializers已通過16個隔離情境、144個checksum／原bytes核對；5 RAM blocks與兩個INIT0 FDPE只屬OOC resource mapping。原SDK的4個compiled loopback cases確認只改MSS仍不支援連續多grid，接續datagram receiver／RX status bootstrap；實板MTU／top／CDC／routed timing／RF資格仍未完成。

新增[RXS1 fenced session／datagram receiver](docs/RXS1_SESSION_RECEIVER.md)：原producer／frame CDC已接三clock PREPARE／START／STOP與lifetime cancel，22個隔離情境核對同instance first sequence1→3及新epoch first1。Host以實際banks綁定有界UDP owner，明確ACK已保存的events，分開記錄partial／未觀察tail／kernel overflow；後續RXR1／full path見下方，實體SDK／RF資格仍未完成。

新增[RXR1 AXI／durable controller](docs/RXR1_CONTROL.md)：10個frontend情境、實際Host→AXI→RXS1→producer/CDC→localhost，兩視窗接收3份raw／36包及late START cancel通過；352項Host回歸PASS。初版OOC曾有3個CDC Critical，後續registered-level處理見下方；實板SDK／base map與RF資格未完成，完整FFT/serializer候選見下方。

[Registered CDC](docs/REGISTERED_CDC.md)已在未套新instance rules的OOC移除3個Critical；6個fault-level情境、current transport16／RXS1 22及actual Host/RTL control回歸通過。另核對33個receiving FF、14個single-bit及5組仍timed的bounded bus；Gray／bundled warnings、實體clock/reset、placement／routed timing與RF資格仍未完成。

後續[完整 reference RX→Ethernet 整合](docs/FULL_RX_PATH.md)已在同次模擬串接完整 FFT／vendor FIFO、RXR1/RXS1、producer／CDC 與共用 serializers：24來源 grids 中明確選取23個、276 frames，8次 STOP 都等待最後 Ethernet LAST；實際 localhost 重組的23份 raw 與同次 tap SHA 一致。Profile abort、短 UDP reset 與計數飽和3個負向情境亦通過。這補上上述單元原先分開驗證的路徑，仍沒有 physical ADC／SDK／MTU／完整 CDC／routed timing 或 RF time／phase 資格。

[Runner lifecycle](docs/RUNNER_LIFECYCLE.md)已為full RX／full faults／RXR1三入口加入owned preflight、matching worker wait及durable completion；持續pause gate與明確 `helix-isac resume` 只恢復Host admission，沒有RF或service自動啟動。原snapshot曾實際蓋掉三筆新收據索引，現版在checkpoint flock內選取保留欄位，並發與live-worker metadata回歸通過。其他legacy standalone runners尚未全面遷移。

[完整RX OOC／CDC review](docs/FULL_RX_SYNTHESIS.md)已取得full FFT→RXS1→Ethernet無黑盒DCP：13225 LUT／28890 FF／65 BRAM tiles／36 DSP；同DCP限定review核對35 receiving FF、15 single-bit paths及5組實際pruned buses，Critical0仍保留warnings。兩個synthesis入口已接owned-worker／pause gate；model clocks、248 inputs／366 outputs無I/O delay及未PNR，仍不授予physical／RF資格。

[返程故障／取消](docs/LEGACY_RETURN_FAULTS.md)新增五個同次MAC/C案例：107數位wire、430新callbacks／4原VHDL writes；fault與TERM同邊緣不產生健康完成，late callback拒絕，兩個C取消時點只清pending並保持fault。RXqueuefault＋79MACstall仍完成legacy replies。故障時19return words仍緩衝、6未接受，保留部分frame；實際firmware／整板與持續RF仍未完成。

[完整legacy RX／return assembly](docs/LEGACY_ASSEMBLY_MAPPING.md)已取得含一原MAC的OOC：11148LUT／13368FF／26BRAM／0黑盒。1043位元逐項分成968共網、65別名、9常數、1未使用輸入LAST；13426clock pins／8947reset endpoints。CDC Critical0仍有29warnings，setup41／WNS-.327與KEEP屬性critical warning保留；新top行為／reset／actualfirmware／PNR仍未qualified。

[Canonical assembly行為/reset](docs/LEGACY_ASSEMBLY_BEHAVIOR.md)新增兩cold profiles與新同次68wire／202callbacks／2原VHDL writes，兩C pending依matching TERM清除。首run READY排程race FAIL保留，修fixture後002PASS；FAILED001內已完成的三reset probes／9frames沿用不重跑，來源與新C run分開。RX／RF reset無retained lifetime fault、UDPreset則有fault，是下一步需補的session缺口；Host099636/636，仍非實際FW／RF_STOP資格。

[Reset lifetime 與 domain release 修正版](docs/LEGACY_RESET_LIFETIME.md)新增五 MAC/C 案例110wire／505callbacks／5VHDLwrites，暖 reset 保留故障且不錯記 TERM 成功。初版 fence OOC 暴露跨 domain Critical；新版本各 domain 非同步失效、兩目的 clock edges 後解除，另有34check unit及來源保留。Host101646/646／622sources；綜合／physical CDC、實際 DMA／BSP／IRQ 與RF資格仍以CURRENT_STATUS及新收據為準。

[Lifetime限定時序／歷史BSP](docs/LEGACY_LIFETIME_TIMING.md)已將新candidate model44failing endpoints收斂為0，WNS+2.633ns；36Graybits／105接收級間及2同clock UDP reset路徑仍timed，前後EDIF僅timestamp不同。歷史A53 BSP1109files與11個object編譯綁定完成，非已連結firmware。Host103657/657/current627source；SM reset INIT1的RF停鐘cold profile、actual DMA/IRQ/cache/ownership、physical/25ms/RF仍未qualified。

PS控制入口新增[aperture／clock bridge](docs/PS_CONTROL_FABRIC.md)：16-case AXM/HWE/ISQ register fixture通過；局部OOC 137LUT/572FF/0blackbox、CDC6Info，但reset recovery -0.153ns未結案。正式SoC mount／128-bit上游轉換、realBSP/IRQ/firmware與continuous RF仍待完成。

[PS入口接回同次RX/MAC](docs/PS_CONTROL_INTEGRATED.md)：2348筆callbacks實際經單一PS aperture/CDC/正確target，仍為8正常control+1errorreply/9FCS；reset successor18cases、局部OOC WNS+5.035/0FAIL且無新增自訂例外。正式128-bit轉換/SoC mount、BSP/IRQ/firmware與physical/RF資格仍待完成。

[Vendor AXI128→32/Lite入口](docs/PS_AXI128_ENTRY.md)與40-bit address guard六案例通過，33requests/32完成+1PS-reset-abort、ID16/byte lanes/INCR/partial/alias已驗；entry OOC1550LUT2088FF/CDC8Info/WNS+4.981。Test-only map非實體base；尚未接128-bit完整HDS/MAC鏈或正式SoC，firmware/physical/RF資格保持未完成。

[AXI128接回同次控制鏈](docs/PS_AXI128_INTEGRATED.md)：2348CSR callbacks／16bitID跨FFFF→0000／8normal+1errorreply/9FCS已通；read-only VHDL IPC probe令stdout1143B/0missing warnings，另有pending-stop小型測試。未重跑IPgen/C/A53/synthesis；正式SoC／BSP／physical/RF仍待完成。

[三目標 control island](docs/CONTROL_ISLAND.md)已完成同一AXM對FCG1／完整RXR1 session／ISQ1的179筆模型交易，建構grid12datagrams／97440bytes及獨立TX快照通過；尚未掛回128-bit完整鏈或正式SoC。

[PS39＋production三target完整控制鏈](docs/PS_CONTROL_ISLAND.md)已通11507callbacks／51正常＋1errorreply／52FCS，整個ISQ1 bank經32fresh HRC/HRA回傳。新mount OOC資源已得；3003ns vendor fallback與17CDC warnings仍待有效model-clock review，未掛正式SoC或RF。

最新 legacy 整合：[完整 legacy streams 與原 C／full FFT／單 MAC 同次模型](docs/PS_LEGACY_STREAM.md) 已通過 `ps_legacy_stream_004`，ARP1／PS1／SM return2取代任意背景封包，完成 prefix仍為8／4／12。正式 SoC／BSP／fault IRQ／physical／continuous RF目標尚未完成。

後續 [platform fault fence與PS bank](docs/PLATFORM_FAULT.md) 已以7個完整頂層案例核對 reset／停鐘後的pending HRT失敗與完成prefix保留，另10個guard units；PS-domain IRQ／bank可交給原C actor停止。仍非實體CSR/GIC/DMA/RF_STOP，PS/control reset與protocol fault矩陣、SoC/BSP/physical/continuous目標待完成。

最新 [parser error觀測與header recovery／PS-control reset](docs/PLATFORM_PROTOCOL.md)：7個新完整頂層案例已通，實際header drop後原C可回覆下一命令；payload錯誤進入fence，但已量測到partial PS words，尚需formal ingress/BSP契約。Reference BD的SM M03/B000A000與既有25targets已唯讀核對，未改實體map／BOOT／RF。

目前 [PS／RF整包驗證與放行](docs/FRAME_ADMISSION.md) 已完成16個gate units與6個原parser/C/SM完整頂層案例：錯誤payload在PS／SM前擋住，正常127-byte命令及8192-byte RF逐byte核對；同次完整FFT97440B／25FCS保留正常完成prefix。正式SoC／BSP／DMA長度與ownership、新頂層physical及continuous RF仍待完成。最新可恢復狀態見[CURRENT_STATUS](docs/CURRENT_STATUS.md)。

後續[單一PS RX owner分派](docs/PS_RX_DISPATCH.md)已在一個實收長度／buffer lifetime上處理HRE與ASCII：12個目前C情境、Host126830/830、A53新增2 objects＋保留11的partial ELF。PL兩路合流／回覆分流／CDC、正式BSP supervisor與firmware仍待整合，非實板DMA驗收。

最新[單一ETH DMA接收／回覆路徑](docs/PS_DMA_BRIDGE.md)已接原C／完整FFT／單MAC：reference BD確認DMA stream與UDP共用phy_tx_clk，預設同步FIFO；24units與同次9筆混合DMA／8HRT＋1ASCII／97440B／24FCS通過。正式supervisor/BSP/firmware與新top physical仍待完成。

[Legacy逐筆MAC完成來源](docs/LEGACY_COMPLETION.md)已接回單DMA／原C／fullFFT頂層：被動origin queue區分共用lane1的ARP／PS／RF，LWE frozen bank與C consumer核對ticket／TX sequence／value；16units、8C測試、同次97440B／24FCS及Host848/848通過。正式mixed supervisor／SoC位址／GIC／firmware／physical仍待整合。

[共用PS mixed supervisor](docs/PS_MIXED_SUPERVISOR.md)已接回fresh單DMA／原FFT／單MAC：同HPR/HMS/HDTX/HMW actor完成9回覆，HWE8/LWE1；RX ticket／control sequence／globalTX分開，immutable readback早於TX submit、ACK晚於retirement。22native測試、2A53 objects與Host875/875通過；fulltop fault矩陣、受控handler、DMA quiescence、SoC/BSP/firmware/physical仍待。

[PS fault CSR與IRQ-first guard](docs/PLATFORM_GUARD.md)已通12RTL units、12C測試及10fresh頂層（9fault／1fullFFT）；UDP停鐘時PS先讀IRQ停止HMS，bank稍後收集，pending不計完成。Host892/892；payload固定16-edge FAIL與bounded觀察20-edge PASS分開保存。Logical CSR／C stop不等於硬體DMA quiescence，SoC/GIC/BSP/firmware/physical仍待。

[共用DMA故障隔離與停止觀察](docs/DMA_QUARANTINE.md)新增RX/TX操作gate，先poison HMS再清兩側RS/IRQ；兩次完整sweep觀察雙側Halted後仍不回收buffer或補算pending。19C情境／2 A53 objects＋partial／Host132915/915通過；原handler同步ACK／bulk接收、guard排程與實體SoC/firmware仍待整合。

[IRQ guard與DMA停止排程器](docs/FAULT_SCHEDULER.md)統一同actor呼叫：IRQ後先經實際backend程式提出雙側停止，才讀nonce/bank；bank與Halted各自驗證。16C、1A53 object、fresh正常9回覆/97440B/24FCS及UDP停鐘案例通過，Host133935/935。Xil_IO導向測試模型，非vendor DMA IP或實板quiescence；handler/SoC/firmware/physical仍待。

[分階段SSB上傳](docs/SSB_UPLOAD.md)完成ACK完成屏障、8192分包/逐byte canonical比對與非阻塞loader，18C/2A53 objects及原Host純loopback4032、16400B通，Host134957/957。已確認初始化缺口：canonicalSSB4032B超過PS127上限，現RX FIFO僅512B；bulk mode/容量/同actor路由仍待，不能宣稱新頂層已支援原初始化。

[PBM1 bulk RX候選](docs/PS_BULK_RX.md)已通16RTL情境、saved RTL→HSU C內容比對與Host135961/961；非bulk保持ASCII127，bulk接4032/8192並延後下一命令header。單同步RAM讀埠後OOC1265LUT/1211FF/4BRAM/2URAM/0blackboxes，7個指定INIT0。原完整UDP/FFT頂層、PS bus CDC/base、reserved DDR與hfs/HSU尚待整合，非實板初始化資格。

完整 parser／FFT／DMA 頂層的 bulk RX 整合與限制見 [PS_BULK_FULL_TOP.md](docs/PS_BULK_FULL_TOP.md)。

HSC／HBM C backend、同一 RX owner 與 fresh LWE ACK16 整合見 [SSB_SESSION_CONTROLLER.md](docs/SSB_SESSION_CONTROLLER.md)。
