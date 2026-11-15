# Roadmap 與驗收狀態

最新：[TCR1 AXI／Host控制](TX_REGISTER_CONTROL.md)完成actual Host→file IPC→AXI→原TX設定/TCC1，27instances、14profile/5Host banks與410交易；Host1551123/1123、source948。下一步同SDK/HSC/MAC→原IFFT/CP/FIR的完整continuous合流、正式control transport/supervisor及新composition OOC/CDC/timing；25ms、firmware/DMA、實板影片/RD仍待。以[精簡現況](CURRENT_STATUS.md)為準，下列保留各階段歷史。

先前 [原C／完整FFT／RXR1／單MAC同次閉環](PS_DATA_NATIVE.md)已完成8個fresh HRC/HRE/C/HRT、11,437 PS callbacks／137 targets／一grid／24FCS，三路完成8／4／12正確；C控制與FFT資料重疊。下一步完整legacy engines、aggregate faults/IRQ、新top OOC/CDC、正式SoC map/reset/USER政策、realBSP／完整韌體及physical PNR；實體DMA、continuous RF／長時／25ms仍未驗收。現況以 [CURRENT_STATUS](CURRENT_STATUS.md)為準；下列為歷史階段收據。

先前 [Lifetime observed assembly](LIFETIME_OBSERVED_ASSEMBLY.md)已完成新gate/scoped model WNS+1.292與六wrapper案例；當時saved HRE/AXM缺口由上述階段補上。

先前 [Observed DMA control](OBSERVED_DMA_CONTROL.md)完成HDS前置順序、poll/retire/ACK與A53部分連結；後續full-lifetime wrapper已由上述階段補上。

先前 [HRT full-packet event CSR](HRT_WIRE_EVENT_CSR.md)完成ABI v2與14 RTL units／三個component案例；DMA前置順序已由上述HDS整合補上。

先前 [DMA duplex control](DMA_DUPLEX_CONTROL.md)完成RX/HCT/TX單actor supervisor及MM2S backend候選。MAC事件後續已接HWE；actual MMIO／IRQ、完整韌體與physical／RF仍待完成。

最新階段：[DMA RX owner／cold-clock](DMA_RX_OWNER.md)。兩profile有界冷啟動、實收長度與buffer owner負向測試、真實BSP A53 partial link已完成；下一步完整韌體、TX owner／supervisor／IRQ與actual AXM MMIO，再進整板實作與當次授權的有界上板驗證。

| 工作單元 | 狀態 | 完成條件／下一步 |
|---|---|---|
| H0 repository audit／隔離／Checkpoint | 已實作 | 原子 generation、resume-check、recover-docs、pause；故障注入測試 |
| H1 Saved RF → Dashboard | Host replay 通過 | 同源 raw／TB／JPEG／CFR、Browser onload、Camera/RF bypass 負向 |
| H2 HTTPS Camera ingress | 既有HTTPS接runtime service；正式getUserMedia／upload UI的Chrome假裝置6 CRC／6 onload，本機CA／SAN／LAN address／角色通過 | 真實手機信任CA、遠端可達性與實體鏡頭仍需現場驗證 |
| H3 Canonical Camera TX encoding | 共用RuntimeCoordinator／CLI start-runtime，HTTPS Camera→單encoder process→dynamic native TX、early-END／空END／V1回歸通過 | 限synthetic loopback；跨TB nrDLSCH重用、長期資源與Host效能未完成 |
| H4 Persistent Host decoder／Dashboard | 單MATLAB process動態72 Saved RF jobs；rolling已接新Camera／synthetic UDP，9 CRC／3 onload與HTTPS假鏡頭6 CRC／6 onload；有界compact proof在slot退休後驗證同批次 | 原service仍max12 TB，未達continuous RF；System object跨TB重用及長期穩態未完成 |
| H5 Sensing processing | Synthetic 座標／拒絕 gates 通過 | 實測 RF tick、sequence、epoch、相位與 leakage qualification 尚缺 |
| P1 Persistent native TX/RX | guard 16/16、原10/10與runtime admission 9/9真實Host UDP／synthetic peer通過 | 尚無 physical entry；補 Board Lease、BOOT/session、readback/E1 與新授權 |
| P2 多框 RTL／packet metadata | ISQ1 TX observer XSim18情境；C++ reader／guard74 callback cases、31-bank核對、cookie起點、candidate實檔barriers與standby stop通過 | symbolic register frontend14個RTL情境／C++ adapter51 cases已驗證；RXM1 Host27 cases、RTL24情境／13grids／156包／43 BRAM component synthesis已驗證；reference fullFFT／vendorFIFO邊界及frame CDC／UDP-IP serializer16情境已隔離模擬；SDK4個compiled loopback比較通過；RXS1 22情境及RXR1 10個AXI情境／actual Host-XSim控制、兩window3grids36包／durable failure evidence已驗證；完整FFT→Ethernet同路徑24source／23selected／276frames與8個final-LAST STOP、3個fault cases及localhost23raw已通過；registered fault levels已令model-clock OOC Critical3→0，scoped33FF／14single-bit／5bounded-bus rules已核對；Gray／bundled warnings仍在，physical SDK／base map及實板clock／transport、sample／phase／routed timing未完成；不得覆寫 P3 BOOT |
| P2-b MAC owner與進度期限 | 新RTL main3／unit25／timeout-bank2、48FCS；OOC5152LUT／12273FF／52BRAM及同DCP2272paths已核對 | Critical0仍有2261 warnings；完整FCG1/FFT/MAC同次simulation已另完成；physical clock/reset／SDK／MTU／PNR待完成 |
| P2-c 完整FCG1／FFT／MAC同次整合 | 六個XSim cases、2 healthy grids／24 RX＋25 legacy／49 FCS、partial abort identity與兩STOP fence；463 Host tests | 後續完整TX/RX MAC OOC／scoped review已完成；實板接點／SDK／physical clocks/CDC／PNR與RF未驗證 |
| P2-d FCG1 Host設定前置 | 新Host owner、14模型＋4actual artifact checks、四個Host→converter/guard/原VHDL AXI情境PASS；full Host070 495/495 | 預設25ms deadline未放寬；實際file fixture用5s/2s simulation budgets，late SEAL仍FAILED、0後續owner I/O；尚未接同次Host→full FFT/RXR1/MAC、實板SDK／base map |
| P2-e 同次Host configured RX/MAC | ConfiguredSessionController重用FCG1/RXR1；新actual full FFT→original MAC的2 received raw與同次tap完全一致、24RX＋2legacy／26FCS、9banks、兩個STOP/finalTERM fence及1045word partial fault清理PASS | 原P2-d的Host→full path缺口由本列補上；symbolic/file transport10s simulation budget不授予production25ms，physical SDK/base map／actual P3/endpoint／整板PNR仍待完成 |
| P2-f Canonical理想OFDM數值／JPEG | 原FFT core math relative RMS0.06131%、wrapper input/shift/crop exact；同批full FFT/MAC→Host raw grid EVM0.1876%、12FCS/3banks、fresh MATLAB 3CB/TB CRC及TB/JPEG SHA通過，Host072 523/523 | 限1個已保存canonical TB與ideal IFFT/CP；不是原TX RTL/ADC/RF、long-term/live camera/phase/RD資格。原post-analysis failure及saved analysis分開，未重跑已完成DSP |
| R1 Conducted bounded session | 未授權／未執行 | 新 session/BOOT/recovery、明確時長與 TX/RX 上限、停止契約 |
| R2 OTA Camera＋fan sensing | 未授權／未執行 | 真實 live video／RF bypass、phase qualification、fan 四階段與實測 metrics |

最新[完整FFT／MAC OOC](FULL_MAC_XGMII_SYNTHESIS.md)已映射FCG1／原FFT／RXR1／owner及原TX-RX MAC：15799LUT／30753FF／74BRAM／36DSP、blackbox0。同DCP371接線、1254個actual C-pin clocks、26first-stage／10bounded buses／1949actual source bits與53437 cells不變已驗證。原Host067為473/473、431source pins／588terminal registry／owned0；本次診斷後Host068為477/477，詳細pins見最新診斷audit；一次synthesis、兩次同DCP review，原post-DCP query failures保留。Model WNS+.041／WHS+.033、415input/666output無IOdelay與13 CDC warnings不授予physical資格。

最新[SD-FEC/P3診斷](SDFEC_P3_DIAGNOSTIC.md)與[額外一次實際接點查詢](P3_BOUNDARY_CURRENT.md)已完成；TX7292筆inventory前後相同、36430boundary pins與889MAC C-pin clocks匯出。TX/logic同txoutclk、RX另一rxoutclk，TX資料clk_out1與RX資料clk_out2不同，reset只有接線觀察。兩個原MAC aliases待保存TSV/source/.gen離線追查，額度剩餘0，不再open。舊Tcl失敗及原license根因UNKNOWN保留；SDK/base/firmware/新top reset-CDC/整板PNR與RF未合格，observer仍WIP。Resume先讀[CURRENT_STATUS](CURRENT_STATUS.md)。

下一次 RF 以前，至少先提供可審查的固定 candidate source／binary identity、測試報告與單一有界操作提案。RF 許可不會由 Host 測試或 goal mode 自動取得。教授 demo 的最終 RF 指令尚未存在，當前 runbook 明確限 Host。

## 歷史效能基準

唯讀使用既有 `tools/helix_isac_demo/timing_audit.py`，94 chunks：parent transaction 中位數 3.216538 s（2.862304..6.850074），完整 UDP blocking receive 中位數 0.001014 s（0.000961..0.002335），首 socket→priming 中位數 0.701693 s，post-E1 中位數 0.090343 s。完整逐筆結果在 `results/HISTORICAL_HOST_TIMING_001.json`。

這些是歷史 Host boundaries。不能由差值宣稱 RF airtime、PL starvation 或 kernel 根因。11/11 R1/R2 各 121,772-byte 檔案，acquisition 合計 165.359／174.992 s；以此分母計算的歷史 acquisition-only application rate 約 5.89／5.57 kbps，尚未含 batch decode／組裝及手動操作。現有 demo 不應宣稱 camera live fps。

- P2-g：[HRC1 localhost控制候選](REGISTER_RPC.md)已核對原SDK/firmware缺少交易ACK，portable C＋Python24checks與FCG1/RXR1 callback-model owners完成；尚缺firmware dispatch、deadline-capable truthful bus backend與physical binding，25ms/native finite gates保持。

- P2-h：[Control metadata envelope](CONTROL_ENVELOPE.md)已完成14RTL情境、6份actual96-byte envelope至C dispatcher的22checks與OOC427LUT/1020FF；尚缺實際header/legacy routing、DMA actual length/cache、explicit reply TX與bounded truthful bus backend，physical P3/SDK整合未合格。

- P2-i：[Explicit-peer control reply](CONTROL_REPLY.md)可重用三來源MAC boundary完成17情境/10wire FCS/7localhost reply bytes及OOC表列1874CLB LUT/2618FF/4.5BRAM，原2037 LUT primitive欄位另存計帳更正；仍缺actual DMA/firmware/bus deadline與fresh RPC/P3整板整合。

- P2-j：[AXI transaction engine](AXI_TRANSACTION_ENGINE.md)完成22RTL情境／32 frozen completion banks、native19接受/13拒絕與10筆FCG1/原VHDL/RXR1單clock實際target交易，六份timeout保持失敗且VALID留待late drain。Engine-only OOC335LUT/879FF、Host079544/544；PS-facing frontend/fresh C backend缺口由下一項補上，actual reset/base/clock及完整fresh RPC仍待完成，未授予實板/RF/25ms資格。

- P2-k：[AXM1 mailbox/native backend](AXI_MAILBOX_BACKEND.md)補上coherent PS-facing frontend及fresh C→RTL→C路徑：15RTL units、7bridge cases、15 HRC requests（10取得actual target response含SLVERR／5 backend拒絕）、同次1229筆PS requests核對；OOC1345LUT/1946FF與Host080550/550。HRE-HRT-shared MAC localhost缺口由下一項補上，physical MMIO hooks/firmware/DMA仍未整合；model-clock gated IPC不授予production25ms或實板資格。

- P2-l：[同筆 HRE/C/AXM/HRT/原MAC控制交易](CONTROL_TRANSACTION.md)已補上P2-k的localhost往返缺口：13requests、12HRE/packings、11backend/wire/Host replies、2expected no-reply、13FCS含2saved background；C HCT service有pending reply/explicit TX completion/no replay，1018fixture commands身份核對及Host081556/556通過。Decoded UDP header為起點，RX MAC/UDP parser、DMA/firmware/MMIO與physical binding未接；Host40～825ms全超過25ms，無新OOC或RF資格。

- P2-m：[原RX MAC/IP/UDP＋完整HRC校驗](CONTROL_RX_INGRESS.md)補上P2-l的header來源缺口：21建構Ethernet/Host requests有8reply與13reject（MAC FCS1/IP checksum1/guard11），另2frame回壓unit，683command identity與Host082562/562。新endpoint OOC1510CLB LUT/2529FF/0blackbox，MAC/PS/C外接；RF/ARP/legacy routing及physical DMA/firmware/MMIO/clock-reset/PNR仍未整合，105～939ms Hostfixture不授予25ms或RF資格。

- P2-n：[Shared MAC RX router](SHARED_CONTROL_RX.md)完成兩個whole-frame control slots、legacy raw AXI逐拍保留及原MAC/HRE/C/AXM/target/TX鏈21Host/8reply/13未受理、8legacy frames。11-unit prefix在outer002 FAILED中獨立保存，003同DUT/TB沿用，未重跑units；001宣告compile fail與002 invalid-lane oracle fail保留。OOC2206LUT/3328FF/0BRAM/DSP/blackbox、16warnings及79input/773output無IOdelay；Host085571/571。下一步原legacy consumers、MAC mixed-burst容量與C caller fault通知，再進firmware/DMA/MMIO/overlay；不授予physical/25ms/RF資格。

- P2-o：[C 外部 fault candidate](CONTROL_EXTERNAL_FAULT.md)以新通知介面完成79 actors／75個callback位置／7904 callbacks保存回應重播，pending identity與完成寫入紀錄保持，fault後無重執行。原C/RTL與MAC收據保持；實際router訊號送達、legacy consumers與firmware仍待整合，非RF_STOP或hook preemption。

- P2-p：[完整legacy RX／RF upload](LEGACY_RX_INTEGRATION.md)接回原MAC/ARP/IP/UDP、stream-manager AXI與vendor slice/FIFO。原fragmenter保存負向1536→1622words／hidden86；隔離candidate兩情境各1553words、3transfers、113LAST、正常與滿controlqueue通過，原檔保持。Separate UDP OOC1621LUT/2738FF/1.5BRAM、SM920/1169/2、零黑盒；SM有41個interclock setup fails/WNS-.418ns，未waive／未PNR。Host088583/583，後補monolithic synthesis cooperative-pause控制流程與Host090584/584、556sourcepins。下一步逐endpoint CDC核對與C事件／ASCII／firmware整合，非持續吞吐或實板資格。

- P2-q：[新SM CDC與雙向整合](LEGACY_CDC_REVIEW.md)逐一核41endpoints=36Gray/4reset/1combinational RX-enable，registered INIT0 source/receivers修正Critical CDC-10；RX亦採ownership fragmenter。兩profiles各1553upload/113constructed-return、queuefault/stalls/3transfers exact。新OOC884LUT/1298FF/2BRAM/0黑盒，限定約束8Graybus+5singlebit，36Gray與101級間timed，WNS+2.962/setup0/Critical0、8warnings保留/no waiver/group；fullEDIF只差serialization timestamp。Host091591/591/current565pins；C事件/ASCII/DMA/firmware/actual clocks/reset/PNR/RF未完成。

- P2-r：[ASCII consumer](LEGACY_ASCII_CONSUMER.md)原parser四項ASan負例已確認；隔離候選保留14命令grammar與原convData ABI，46邊界checks／10000任意byte輸入、6筆保存PS至原readReg body＋Host stub完成。Host092非網路586項通過、11項socket-denied保留；同581source的Host093 localhost11/11通過。原DMA只回傳status，實收長度/BSP/cache/IRQ/ownership、同次MAC/C fault送達與返程Ethernet仍需接；原firmware/RTL/DCP不改，未取得RF或25ms資格。

- P2-s：[同次MAC/C事件](LEGACY_CONTROL_EVENTS.md)原MAC/legacy UDP/雙向SM＋C actor完成9個event ACK：6新PS、2新HRE、1router fault；同次127個RTL mailbox callbacks、1原VHDL register write、1pending HRT，第二HRE零新增I/O拒絕、0TXcompletion。Fault後2PS與每批1553upload/113constructed return維持。Host095604/604、586sources。實際DMA/firmware fault、返程Ethernet/TXcompletion、持續容量及physical clock/reset/PNR未完成；無新FFT/CRC/synthesis/P3open/RF。

- P2-t：[同次返程閉環](LEGACY_RETURN_CHAIN.md)HRT獨立owner lane，ARP/PS/SM return共用另一lane至一原MAC；68wire/FCS=2HRT/6PS/58SM/2ARP，C在matching digital TERM後退休兩筆pending，正常finalfault0/pending0/seq2。Case0有679MACstallcycles，case1測RXfault/0MACstall，組合未qualified。Execution001 static-task race FAIL、002模型與C七commands0但舊分析條件FAIL保持；saved analysis另存PASS不重跑。Host096612/612、590pins；實際DMA/FW、TX error/cancel、physical timing與持續吞吐/RF未驗收。

- P2-u：[返程fault／cancel與C owner](LEGACY_RETURN_FAULTS.md)五個新同次案例，107wire／430callbacks／4原VHDL writes；同邊緣fault不creditTERM、late callback拒絕、兩個C取消時點sticky fault保持，RXqueuefault＋79stall及故障後兩PSreply完成。MACfault的prefix／buffered19／未接受6與8/56bytes部分MAC frame分開保存；非RF_STOP。下一步完整return assembly OOC／clock/reset/CDC與actual DMA／BSP／cache／IRQ／buffer ownership，仍無實板／25ms／持續RF資格。

- P2-v：[完整legacy RX／return assembly OOC](LEGACY_ASSEMBLY_MAPPING.md)新增oneMAC＋sharedRX／legacyUDP／雙向SM／return top，11148LUT／13368FF／26BRAM／0黑盒。1043bits=968共網/65別名/9常數/1未使用LAST，13426clock pins/8947reset endpoints。首次resource後queryFAIL保留，新ownDCP readonlyquery另存，無resynth／P3open。新top尚未behavioral／independentreset；CDC Critical0但29warnings、setup41/WNS-.327與KEEP屬性critical保留。Host098627/627；下一步newassemblyfixture＋scopedCDC及XSA/Vitis/BSP/DMA length/IRQ/ownership綁定，仍非physical/RF資格。

- P2-w：[Canonical assembly行為與reset lifetime](LEGACY_ASSEMBLY_BEHAVIOR.md)實際新top兩cold profiles/正常與RXqueuefault新68wire，202callbacks/2原VHDL writes，1553upload/113return各兩批exact。Fixture posedge-ready race001FAIL保留，negedge固定READY後002PASS；001三completed resetprobes/9FCSframes沿用不重跑，非同次C/reset閉環。RXreset中斷HRC無HRE／stickyfault、RFreset後自動恢復無fault，UDPreset則fault1/fence；下一步retained domainreset lifetime/fence與C owner通知。Host099636/636，原OOC/CDC/timing問題與actualFW/RF門檻保持。

- P2-x：[Retained reset lifetime／destination-domain release](LEGACY_RESET_LIFETIME.md)五新MAC/C案例110wire／505callbacks／5VHDLwrites；暖reset causes2/4/1保持且拒絕late success。初版外層OOC11177LUT/13372FF/26BRAM含111Critical rule observations/WNS-2.010，原分析FAIL不改；修正版採各domain非同步失效／兩edge解除與local handshake masks，另34check unit保留。首次fixture teardown FAIL保存，002完整PASS；舊7guard units與34check unit不重跑，與新五案例分開。Host101646/646/current622source。Actual BSP/DMA/IRQ/cache/ownership/peer、physical timing/PNR、25ms/RF_STOP與持續RF仍未qualified。

- P2-y：[Lifetime scoped model timing／historical A53 BSP](LEGACY_LIFETIME_TIMING.md)四次own-DCP query，44FAIL→0/WNS+2.633/Critical0，36Gray／105級間／2同clock reset仍timed；4個限定CLR例外，EDIF/INIT/ASYNC屬性保持，29warnings/KEEPcritical仍存。實測launch反相FDCE INIT0，SM reset兩級FDRE INIT1符合reference，RF停鐘cold contract未覆蓋。歷史BSP1109files、DMA IDs0/1與GIC121/122已綁，私有CMake overlay不改SDK/系統；11A53objects＝6保留＋5新，未link firmware或接actualDMA/IRQ/cache/ownership。Host103657/657/current627sources；full goal ACTIVE，無原P3open/板卡/RF。

- PS control fabric：[16-case aperture/CDC/actual registers](PS_CONTROL_FABRIC.md)已驗；局部OOC完成，reset recovery -0.153ns保持未qualified。接續正式SoC／128-bit轉換／同次閉環與realBSP，不授予實板資格。

- PS control integration：[十八case reset cone與2348筆同次PS握手](PS_CONTROL_INTEGRATED.md)完成；局部OOC WNS+5.035/0FAIL，舊-0.153模型路徑已移除，無自訂cut。接續128-bit轉換／正式map與SoC mount／realBSP，physical/RF仍未驗收。

- PS AXI128 entry：[vendor conversion／guard／actual CSR](PS_AXI128_ENTRY.md)六case與saved-trace analysis完成；局部OOC WNS+4.981/0FAIL。33source requests含1explicit reset-abort，test map非實體；接續完整HDS/MAC鏈、正式SoC／BSP／IRQ。

- AXI128 full model：[2348筆同次vendor128/Lite/target/RX HDS MAC](PS_AXI128_INTEGRATED.md)完成，ID wrap與immutable readback/ACK保持；IPC probe及其pending stop另存。接續正式sideband/map/reset/SoC三target island與BSP/IRQ/firmware，不代表physical或RF資格。

- Control island：[同一AXM／三實際targets](CONTROL_ISLAND.md)四case／179banks、RXR1完整session12datagrams／97440bytes與獨立TX ISQ1快照完成；接續128-bit＋HWE/MAC整合與PS USER/REGION adapter／正式SoC。Physical/BSP/RF仍未驗收。

- PS control mount：[39signal／128bit／三target／HWE／原MAC同次鏈](PS_CONTROL_ISLAND.md)11507callbacks／52FCS／完整ISQ1 bank回傳，Host117769/769。OOC9493LUT21828FF47.5BRAM；raw正slack不構成閉合，10條3003ns fallback／17CDC warnings及physical IO待處理。

最新 legacy 整合：[完整 legacy streams 與原 C／full FFT／單 MAC 同次模型](PS_LEGACY_STREAM.md) 已通過 `ps_legacy_stream_004`，ARP1／PS1／SM return2取代任意背景封包，完成 prefix仍為8／4／12。正式 SoC／BSP／fault IRQ／physical／continuous RF目標尚未完成。

後續 [platform fault fence與PS bank](PLATFORM_FAULT.md) 已以7個完整頂層案例核對 reset／停鐘後的pending HRT失敗與完成prefix保留，另10個guard units；PS-domain IRQ／bank可交給原C actor停止。仍非實體CSR/GIC/DMA/RF_STOP，PS/control reset與protocol fault矩陣、SoC/BSP/physical/continuous目標待完成。

最新 [parser error觀測與header recovery／PS-control reset](PLATFORM_PROTOCOL.md)：7個新完整頂層案例已通，實際header drop後原C可回覆下一命令；payload錯誤進入fence，但已量測到partial PS words，尚需formal ingress/BSP契約。Reference BD的SM M03/B000A000與既有25targets已唯讀核對，未改實體map／BOOT／RF。

最新 [PS／RF整包驗證與放行](FRAME_ADMISSION.md)：16個gate units與6個完整頂層案例已通，修補晚到USER error前資料已交consumer的缺口。PS128拒絕／127實收交原C，RF8192逐byte通過／非對齊與8200拒絕；同top完整FFT97440B與prefix保持。正式SoC／BSP的實收長度、共用DMA dispatch ownership、physical與continuous RF仍未驗收。

[單一PS RX owner分派](PS_RX_DISPATCH.md)完成HRE／ASCII共用接收buffer的C候選：5筆實收19/96/127/15/96、reply4/96/4/0/4，HRE序號獨立；截短tail／reply ownership／failed completion等12情境通過。Host830/830，新A53兩object與保留11 partial link。PL合流、回覆route／CDC與正式deadline／BSP／firmware／physical仍未驗收。

[單一ETH DMA路徑](PS_DMA_BRIDGE.md)已在reference共同stream clock下整合HRE/ASCII合流、單RX C owner、MM2S HRT/4byte分流；24units、同次完整FFT97440B與24FCS/prefix8,4,12已通。PS AXI控制clock仍分開，不額外替reference同域資料加CDC。Formal supervisor/BSP/CSR/GIC/firmware/physical仍待，初期FAIL與async保存資料分析分開留存。

[Legacy逐筆MAC完成來源](LEGACY_COMPLETION.md)：LWE1／被動origin queue／C consumer已通16units、8C測試與完整reference-clock單DMA／FFT／MAC頂層；lane1完成4包中PS ticket6只有1包，非總數或時間戳配對。Host848/848，一個A53 object、未link firmware。接續HPR＋HDS deadline／HDTX owner＋HWE／LWE正式mixed supervisor，再完成CSR base／GIC／BSP／physical。

[共用PS mixed supervisor](PS_MIXED_SUPERVISOR.md)：HPR/HMS/HDTX/HMW/HWE/LWE單actor已完成fresh9回覆／97440B／24FCS，control6/7/8對globalTX7/8/9。22native（19Host fake owner/fault＋3保存CSR元件重播）、2A53 objects，Host875/875；接續platform fault bank/IRQ→同actor stop與fulltop fault matrix、受控handler adapter／硬體DMA quiescence，再完成SoC/BSP/firmware/physical。

[PS fault CSR／C guard](PLATFORM_GUARD.md)：PFS1與14word held bank／nonce、IRQ先stop後收bank已接mixed頂層，UDP停止仍由PS clock推進CSR；12RTL/12C/1A53 object、9fresh fault及1normal full-grid通過，Host892/892。Case08舊固定等待窗FAIL保持，新bounded等待實測20PSedges，未改RTL/C或重跑已通case。接續受控handler／硬體DMA halt-quiescence，SoC/base/GIC/BSP/firmware與OOC/physical仍待。

DMA隔離階段：見[DMA_QUARANTINE.md](DMA_QUARANTINE.md)。完成真實HMS/owner gate與建構CR/SR的19個C情境、2A53物件及partial、Host132915/915；實際MMIO/AXI停止與RF_STOP仍未驗。下一步整合IRQ guard排程、真實backend受控寄存器模型、handler分階段SSB/ACK契約，再接SoC/BSP/firmware與physical。

[Fault scheduler](FAULT_SCHEDULER.md)已接PFS guard與DMA隔離層：16C/1A53、2fresh fulltops與Host133935/935；UDP停鐘時PS先停止兩側再讀bank，正常97440B/24FCS/9回覆保持。實際backend C經Host seam存取明示RTL DMA CSR模型，尚非實體停止。接續原handler受控回覆與分階段SSB/ACK/trigger契約，SoC/DDR/cache/CPU abort/firmware與newtop physical。

[SSB分階段接收候選](SSB_UPLOAD.md)：18C/2A53、原Host函式純loopback兩資料案例與Host134957/957通。當前canonical4032B/Host每包8192，PS admission/DMA127與FIFO512不相容；下一步先補排空/commit/readback的bulk mode與足夠frame FIFO/保留RX allocation，保持非bulk ASCII127，再接hfs/HSU/原handler與DMA1 loader。沒有新RTL/RF/部署。

[PS bulk RX](PS_BULK_RX.md)完成新元件容量/模式：32768-byte frame FIFO、ASCII127/bulk8192、一次commit/readback與延後header；16RTL與兩profile saved C replay通，Host135961/961。原memory read型態導致LUTRAM，獨立新store重構後4BRAM/2URAM/1265LUT。2次OOC保留、16份舊/新stream byte相同。下一步接derived legacy PS/DMA fulltop與PBM1 C backend/HSU/hfs/reservedRX，再firmware/SoC/physical。

PBM1 已接入完整 parser／FFT／DMA 模型；驗證與剩餘 owner／firmware 門檻見 [PS_BULK_FULL_TOP.md](PS_BULK_FULL_TOP.md)。

HSC／HBM 已完成 Native32、A53 objects 與兩個完整 RTL session 模型；下一步見 [SSB_SESSION_CONTROLLER.md](SSB_SESSION_CONTROLLER.md) 的 unpaced burst／實體 backend／firmware 門檻。

[TX數位鏈](TX_REFERENCE_CHAIN.md)已驗固定profile grid frontend兩不同canonical grids、7fault與獨立admission六units。019違反原P3單框契約FAILED保持；完整020與saved numeric正式PASS，IFFT57344樣本RMS約4.724e-5，其餘stage exact至FIR/DAC495104樣本。框間22410模型cycles，尚非無間隙continuous owner；saved019兩credit ledger僅離線可行性證據。Host1451047/1047與TX final audit通、source908／owned0；下一優先既定TX7.2x完整grid→P3 buffer→原IFFT/FIR的同SDK/HSC/MAC整合，再完成continuous owner、SoC/firmware、clock/reset/CDC/PNR與conducted/OTA。

[同SDK的TX7.2x入口](TX72_SDK_INGRESS.md)已通：原C handlers／SM AXI與同一MAC的24個UDP分包，形成兩不同完整grids共24360words，逐byte與LAST相符、drop0。候選reserved status bits定0後，六個fresh legacy execution contexts（五組模擬＋一組OOC mapping）補上現版來源資格；Host146六項失敗保留，Host1471060/1060、source915通過。下一步接同次SDK/HSC/MAC→P3/IFFT/CP/FIR；目前仍未合流、非無間隙continuous或physical/RF資格。

2026-11-15：[同SDK完整TX DSP](TX72_SDK_DSP.md) 已完成上述合流，source918、005兩框247552DAC words、原handler讀回1111/2222，同批numeric及Host1481060/1060通過；四個DSP FAILED roots保持。下一步改為獨立continuous RTL owner，必須補credit/epoch/逐框CP與DAC完成/CDC/fault，框間目前仍有77699模型cycles無valid。SoC/firmware/physical與真camera/RF影片/相干RD仍待。

2026-11-15：[TCC1 continuous owner](TX_CONTINUOUS_OWNER.md) 已通元件35cases／單burst20frames及保存模型七variants（default兩框247552DAC words）；原P3 reference與失敗結果保持。OOC001 blackbox0、3094LUT/1063FF，但4.069ns WNS−3.478ns，尚未timing closure。先優化已觀察到的控制路徑，再補command/status CDC、新ARM/backend、同SDK完整鏈與Host依credit送grid；physical/RF資格不變。

2026-11-15：[TCC1 timing優化](TX_CONTINUOUS_TIMING.md)以bounded stage ledger保留完整64-bit身份與契約；35units/七saved-model variants、644＋724899edges的31-port新舊lockstep及Host1501068/1068通。相同4.069ns OOC WNS由−3.478改善為+0.307ns，setup failing endpoints0、LUT1139/FF1074，未放寬clock或加false path。下一步coherent command/status CDC、新ARM/backend與同SDK完整continuous；PNR/整板/實板資格仍待。

2026-11-15：[TCC1 coherent control](TX_CONTINUOUS_CDC.md)完成實際owner＋vendor XPM的20instances／29banks，ARM效果確認後才開准入，雙704-bit frozen response／stale context／停鐘／reset／cancel已驗。wrapper OOC002 RF內部WNS+0.014ns、CTRL+8.439ns、blackbox0；raw all-clock−0.281ns與1768個CDC warnings仍待scoped review，非whole-wrapper timing／physical資格。下一步CDC約束審查、固定profile frontend/backend與同SDK完整continuous，ACK非RF_STOP。

2026-11-15：[TCC1 mapped CDC review](TX_CONTINUOUS_CDC_REVIEW.md)完成1776端點，1768資料bit均4.069ns受檢、8first-stage例外、14級間受檢；模型整體WNS+.014ns、警告不waive，無新synthesis。review002工具已完成但parser FAILED保持，新analysis001保存資料重驗PASS；未重跑Vivado。新見reset_event LUTAR-1與外部I/O缺約束，下一步先修reset結構，再frontend/backend/fullSDK continuous；physical/RF仍待。

2026-11-15：[TCC1 reset preset](TX_CONTINUOUS_RESET.md)改direct CTRL reset事件與同步cold/warm判斷；26instances／35banks／16probes、舊29banks byte一致，新OOC003/review003確認FDPE PRE只由LUT1反相ctrl_resetn，LUTAR-1消失。1776 mapped跨域端點仍完整，模型整體WNS+.014ns。接續profile frontend/backend與同SDK完整continuous；實體reset/PNR/I-O/RF資格仍待。

2026-11-15：[TGP1 TX profile](TX_PROFILE_BINDING.md)沿同SDK005 recipe核對TX四個實際原slave設定，通過readback/seal後供TCC1 profile身份；新可重用profiled owner通16cases／14banks、28原writes／53reads。RX FCG1與舊P3 ARM未混用。新composition無OOC/timing資格，接續TCC1 register frontend/Host backend及fullSDK continuous、數值與cadence；physical/RF仍待。
