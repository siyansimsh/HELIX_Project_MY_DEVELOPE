# PS fault CSR 與 IRQ-first mixed actor stop

本階段新增 PFS1 邏輯 CSR、C `platform_fault_guard` 與衍生 `ps_platform_status_island`，把原 `platform_fault_fence` 的 PS-domain IRQ／448-bit snapshot 接到同一個 HMS actor。C先停止pending交易，再收集已跨域且凍結的bank；UDP停止時不等待bank，也不讀UDP-domain的HWE／LWE介面。

原HMS／HPR／HDTX／HMW／HWE／HLE與所有原RTL不改。新guard library以`DT_NEEDED`／固定RUNPATH使用原mixed actor library，該actor沒有重編。資料／cache／裝置callbacks仍為Host fakes，SM回傳亦為模型；這是離線邏輯整合，沒有實體base／GIC／firmware／DMA halt／quiescence或RF資格。

## 原缺口與新介面

原fence已把IRQ及14個32-bit words透過既有CDC帶到PS domain，但只有RTL輸出bus，沒有C可讀的CSR。原fault tail等IRQ與snapshot都到達後才呼叫stop。UDP停止時，raw reset可以先讓PS收到IRQ，而snapshot須等UDP恢復才能送出。

新CSR獨立使用PS clock與PS AXI reset，保持同配置lifetime的nonce與snapshot；parent run_udp_resetn不會把這個讀取埠關閉。Snapshot有效後多等一個PS edge凍結於CSR內；輸入bank改變／deassert、snapshot無IRQ、非法存取、重複bind與暖AXI reset都留下sticky local fault。Local fault以PS category15交原fence，IRQ亦留在PS domain，沒有新增任意多bit跨域採樣。

| Offset | PFS1 邏輯內容 |
|---|---|
| `0x00 / 0x04` | ID `0x31534650`／version `0x00010000` |
| `0x08` | bit0 bound、bit1 IRQ、bit2 local bank captured、bit3 local fault |
| `0x0c` | local fault：1暖AXI reset、2存取／WSTRB、4bind／write、8bank protocol |
| `0x10..0x14` | immutable lifetime nonce |
| `0x18 / 0x1c` | staged mask／bank words=14 |
| `0x20` | 唯一command=1 bind；沒有ACK／reset／rearm |
| `0x28..0x2c` | bind前stage nonce，需完整WSTRB及兩word |
| `0x100..0x134` | 14-word held bank；未captured不可讀 |

Bank低到高：三個64-bit owner completed、三個64-bit owner enqueued、raw reset flags、first cause vector。這是數位MAC owner的fenced觀察，不能當作HPR／HMS完成回覆或真實RF_STOP證明。Nonce為新配置內的軟體lifetime綁定，不是BOOT identity。

## C guard

HMS完成wire-source attachment、首次arm之前初始化與bind guard。後續由`hpf_arm`／`hpf_step`包住同一個HMS actor，每次前後檢查PS狀態。Raw callbacks必須回報邏輯AXI transport結果並自行具有界限；CPU load完成不等於已觀察RRESP，實體abort／stalled-MMIO仍待BSP處理。

`hpf_poll`讀到IRQ後，第一個動作就是`hms_stop`；在它之前不讀nonce或bank。Stop毒化原C consumers及RX／TX owners，並將pending HCT回覆失敗一次。若bank尚未到，回傳1；稍後只可poll收集bank，arm／step不再產生I/O。Bank到達後讀兩遍14words，核對nonce／status／不可變性、completed<=enqueued及cause後回傳2。Stop reason保持HMS_CANCEL，硬體cause vector另存，不把兩者當同一個根因。

Guard也對read/write callback失敗、deadline／clock回退、非法status／nonce或bank計數採永久fail-stop。它不從bank補寫應用完成數，也不清除不確定的DMA buffer lifetime。硬體可能仍有prefetch或AXI burst，軟體abort並不提供quiescence。

## Fresh fault matrix

每個fault root先完成一筆fresh控制回覆，再建立第二筆pending交易；沒有FFT輸入。先前完成prefix固定保留為HMS1／HPR1、MAC owner `[1,0,0]`，pending回覆不增加完成數。正常root另完成一整個新FFT grid。

| Case | 注入／觀察 |
|---:|---|
| 0 | 正常9混合回覆、完整FFT／單MAC |
| 1 | HRT partial MM2S後MAC RX reset |
| 2 | Legacy reply4已commit、MM2S前MAC RX reset |
| 3 | Legacy reply4入MAC queue後RF reset |
| 4 | UDP停鐘、pending HRT、MAC RX reset；PS讀IRQ先stop，UDP恢復後讀bank |
| 5 | RF停鐘與RF reset |
| 6 | HRT數位TERM可見後UDP reset，尚未retire的transaction仍不計完成 |
| 7 | PS AXI reset；local reset fault／nonce保留 |
| 8 | 實際RX pipeline的UDP payload length error，FCS有效，raw reset未注入 |
| 9 | PS AXI clock暫停，MAC RX reset；PS恢復後收IRQ／bank |

Case4的同次收據明確記錄`IRQ=1 / snapshot=0 / UDP stopped=1`，C的`stop_io_calls=1`。第一筆status後，其餘PS CSR讀取都觀察到HMS_FAULT／TX_FAULT，bank reads共28筆且皆晚於stop。PS model time持續前進，UDP clock停止沒有擋住C狀態通道。UDP恢復後同一guard才取得有效bank，沒有重啟交易。

PS reset／停鐘是fixture中的AXI邏輯，不代表實體CPU reset後仍有同一個C actor、記憶體或可恢復狀態。Case6只保留「直接觀察到TERM」與未退列prefix，不把可能缺少最後採樣的partial log冒稱完整RF／wire驗收。

## 結果與失敗歷史

- [12個RTL units](../results/platform_guard_validation_001/ACCEPTED_UNITS.json)：PFS1 bind、IRQ早於bank、bank map／freeze、PS clock停止期間AXI reset、WSTRB、非法read/write、重複bind／stage、upstream bank protocol。
- [12個C測試](../results/platform_guard_validation_001/ACCEPTED_NATIVE.json)：原HMS actor、明示Host DMA／CSR控制callbacks與保存的實際RTL bank；IRQ先stop、delayed bank、錯身分／counter／double-read、I/O與clock錯誤、completed prefix／no-reply保持。StrictC11／UBSan通過，一個A53 relocatable object，未link firmware。
- 10個fresh頂層PASS：9fault profiles＋1normal full-grid。正常同一HPR/HMS/HDTX/HMW/HWE/HLE actor回覆9筆，HWE8／LWE1；81份原VHDL FFT15360inputs／12180selected、97440B同tap，24個FCS及owner8／4／12，C與FFT重疊。Fresh執行沒有由保存request／AXI response／預建HRT驅動。
- Host130 **892/892 PASS**；current818 source pins，unit813／native815／fulltop817分別封存。Fulltop codegen有兩個SHA版本，差異只在case8等待窗；原RTL／C與其餘profiles不改、不重跑。完整歷史與compiler／command／process／matching terminal身分保留。

Native001的strict-Werror `misleading-indentation` compile FAILED，沒有新binary、native測試或A53；修正排版後native002通過。原失敗收據保持原位。

Case08_001使用固定16個PS edge後檢查IRQ，當時IRQ尚未到，外層FAILED且C actor等不到該fixture response。矩陣立即停止，當時case9／normal0均未啟動。Case08_002改為最多1024個PS edge的有界IRQ等待，實際觀察 **20 edges**，完成C stop／bank收集。這支持fixture觀察窗不足，沒有據此宣稱修改或修復RTL。首版FAILED、第二版PASS分開保留，codegen／source archive亦分版。

本階段共有11次fulltop simulation：10PASS與1個payload-window FAILED；9個通過fault案例及該失敗的FFT輸入均0，只有normal0完成一個新arithmetic model grid。沒有把未執行的grid算成CRC失敗。新IP／synthesis／CB-TB CRC／原P3開檔／板卡／部署／RF操作均0。

收據：[final audit](../results/PLATFORM_GUARD_FINAL_AUDIT_001.json)。正常case的runtime library mapping另外保存；preparation prefix仍含原fixture／library descriptors，實際actor由`GUARD_NATIVE_INPUT.json`選擇guard library及其固定的retained actor dependency。

## 接續工作

先完成受控原handler reply adapter與硬體DMA halt／quiescence的buffer契約，再接正式SoC CSR/base、GIC／deferred handler／CPU abort、保留DDR／MMU／cache與完整BSP/startup/main/linker。新完整top的OOC／RAM／INIT／CDC／reset／I/O／PNR仍待驗證。

Reference ETH DMA stream保持UDP `phy_tx_clk`，AXI-Lite才`pl_clk0`；HPM1既有25targets與SM M03／B000A000保持，B0020000未配置。Current BOOT/session UNKNOWN，原P3開檔額度0。Physical25ms、長時多grid、fresh CRC/JPEG、真實camera、continuous RF video與相干fan RD未驗收。板卡／部署／RF／接線操作須當次明確授權，整體目標保持ACTIVE。

後續[DMA_QUARANTINE](DMA_QUARANTINE.md)新增同actor RX/TX backend操作gate與雙側RS/Halted觀察；19C／2A53／Host915通過。此停止器尚未接入本文件fresh RTL fault top／IRQ guard排程，不能將本文件的IRQ-first軟體stop升級為硬體quiescence。
