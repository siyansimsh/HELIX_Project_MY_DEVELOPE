# DMA RX／HCT／TX control supervisor

新增 `dma_tx_owner.{h,c}`、`dma_control_supervisor.{h,c}` 與 `dma_tx_xaxidma.{h,c}`。沿用原RX owner、HCT／AXM core及真實歷史BSP，接收實收長度→原C解析／AXM→獨立HRT buffer→MM2S→獨立MAC完成事件→退休pending。Host執行使用fake DMA/cache/clock/wire事件與保存AXI回應；A53只編譯／部分連結，沒有target execution。

## 使用權與完成條件

TX為單actor，`IDLE → FILL → DMA → WIRE → DONE → IDLE`。DMA與MAC完成可按任意先後順序觀察，但必須兩者都成立，且MAC事件精確匹配lifetime／sequence。重複、錯身分、失敗或late event都保留fault；DMA完成後buffer仍持有，直到HCT完成記帳與精確retire。

MM2S IOC表示DMA傳輸的完成狀態，沒有包含後續MAC frame TERM或peer ACK。[AMD MM2S_DMASR](https://docs.amd.com/r/en-US/pg021_axi_dma/MM2S_DMASR-MM2S-DMA-Status-Register-Offset-04h)。不能只憑IOC把原HCT pending credit為正常TX。新supervisor不以TX buffer釋放、C pending清除或軟體epoch充當RF_STOP／硬體quiescence。

RX與TX CPU allocations、DMA bus地址範圍，以及已知owner／supervisor／HCT狀態儲存區均須分離。CPU只在FILL寫TX；完整allocation先做cache prepare，實際提交96-byte HRT。RX與TX callback或提交失敗、錯誤＋IOC、取消、deadline／clock regression都鎖住兩個owners。既有pending只能退休為failed一次，不重送已執行的C命令。即使硬體可能仍在使用buffer，軟體也沒有reset／reuse API。

Supervisor目前是單CPU輪詢，不是atomic ISR／thread API；真實IRQ必須先排隊再交由owner處理。HCT仍可能在AXM callback內執行，無法由此程式搶先中斷卡住的實體AXI。Idle RX等待不套用transaction timeout；交易budget從軟體觀察RX完成開始，最大25000us，並在HCT後、DMA提交後及完成前重新檢查。這不是Host end-to-end或實際RF 25ms驗收。錯誤回覆可在無外部fault且符合deadline時正常送完一次，之後service仍保持fault。

## 真實A53 backend與目前缺口

TX backend使用已初始化的歷史ETH MM2S，核對simple／非Micro／32-bit地址／64-bit stream／無DRE／單通道／26-bit length。IRQ enables與殘留IOC/error拒絕；完成前保存SR，再W1C IOC。沒有自動reset共用DMA，也沒有MAC事件來源。

`hdma_a53_clock_us`以ISB＋CNTPCT_EL0讀counter，使用BSP frequency換算；不呼叫EL3可能啟用global timer的vendor XTime_GetTime。Counter是否可存取、已啟用與頻率是否符合目前平台仍待實板證據。此backend只交叉編譯，沒有在Host執行硬體指令。

目前lifetime／sequence MAC事件只由測試hook提供。需要建立對應原HRT stream與實際MAC完成／fault的保存CSR，才能填入真實來源，不能由附近timestamp或只有counter增量猜交易。Actual AXM MMIO／新CSR map／peer／IRQ、完整startup/main/linker與current BOOT尚未整合。

## 執行與連結證據

| Results root | 範圍 |
|---|---|
| dma_duplex_001 | 15個C整合案例PASS；三個新candidate與兩vendor objects完成。完整vendor SG/debug程式引入malloc／xil_printf，closure checker FAIL，原結果保留。 |
| dma_duplex_002 | 沿用三個candidate，只重編兩vendor為function sections；全部67個原有／新project public symbols明確作root。GC移除未使用SG allocation/debug，原nm-only checker仍FAIL。 |
| dma_duplex_validation_001/link_analysis_001 | 只對002 ELF做一次唯讀readelf -rW；96筆relocations、0 live undefined。raw UND仍有_sbrk/xil_printf，但無任何relocation引用，不刪除或隱藏它們。Saved analysis另存PASS，0重編／重跑C。 |
| dma_duplex_003 | 補CPU/bus/HCT storage重疊拒絕後，15 C案例再驗PASS；沿用4個objects，只新編supervisor。完整67 public roots保留、98 relocations／0 live undefined，raw unused UND2保留，runner PASS。 |

只保留有實際引用的vendor sections，沒有提供fake libc、_sbrk或printf成功stub。原RX partial的11個輸入objects以SHA保留；新partial增加三個candidate與兩vendor，加上toolchain libc/libgcc archives。原DMA/core/cache public functions均留存，沒有用GC刪掉project入口。Metadata parser拒絕缺測、malformed與實際undefined relocation。

001／002 FAIL沒有升級；舊saved analysis parser原始路徑後來因incremental build改動，已從封存版本重建精確舊bytes並核對原SHA，保存HISTORICAL_PARSER_SOURCE_001.py與correction。原QA／ELF／query不改。

這仍是ET_REL partial object，沒有startup、main、linker placement或可部署firmware；partial closure不表示已完成整板／RF功能。無新XSim、FFT、NR CRC、synthesis、DCP query或板卡／部署／RF。

## 下一個安全動作

建立能把HRT lifetime／sequence與原MAC完成／fault相連的CSR／讀取backend，接actual AXM MMIO及新平台memory map與IRQ deferred delivery。再建立完整韌體與整板clock/reset／IO／PNR候選，繼續持續容量、25ms、RF影片與相干感測驗收。原P3開檔額度0；新上板／部署／RF／接線保留當次明確授權。
