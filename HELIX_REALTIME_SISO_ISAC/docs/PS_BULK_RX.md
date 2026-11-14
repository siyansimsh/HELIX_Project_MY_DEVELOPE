# PBM1 bulk RX：容量、模式提交與記憶體映射

Exact4.900GHz／30kHz continuous SISO ISAC的初始化，必須接收canonical4032-byte SSB與原Host最多8192-byte datagrams。本文件記錄新增`ps_bulk_rx_path`、PBM1 CSR、RAM-friendly packet store與32768-byte frame FIFO的元件階段；非bulk仍限制ASCII127。該批收據未涵蓋完整legacy UDP／FFT頂層；後續derived完整頂層整合見[PS_BULK_FULL_TOP.md](PS_BULK_FULL_TOP.md)，原127／512-byte路徑與舊證據保留。

## 邊界與模式

元件輸入是已解碼UDP-PS的header／DATA／KEEP／LAST／USER，以及上游已驗證的HRE stream；輸出是共用ETH S2MM的AXIS。CSR、admission、arbiter與FIFO目前都在UDP reference common-stream clock。**CSR尚無PS實體base、PS AXI clock converter或GIC接線。**表中位址都是12-bit邏輯offset。

| Offset | 意義 |
|---|---|
| 0x00／0x04 | PBM1 `0x314d4250`／version `0x10000` |
| 0x08 | bound1、bulk2、enter-ready4、leave-ready8、deferred-header16、fatal32 |
| 0x0c／0x3c | CSR faults／datapath faults，均sticky |
| 0x10／0x14 | committed lifetime low／high |
| 0x18／0x1c | committed upload ID low／high |
| 0x20 | committed total bytes |
| 0x24／0x28 | remaining ingress／DMA AXIS bytes |
| 0x2c | staged-field mask，五欄完整為31 |
| 0x30／0x34 | bulk MAX8192／FIFO bytes32768 |
| 0x38 | write1 ENTER；write2 LEAVE；無reset／rearm／clear |
| 0x40／0x44 | staged lifetime low／high |
| 0x48／0x4c／0x50 | staged upload ID low／high／total bytes |

首次ENTER需非零life／upload、非零且16-byte aligned的total≤262144；後續必須同life、upload嚴格增加。五個stage欄位各寫一次，再一次commit，WSTRB0是noop，partial strobe／重寫／非法commit為fault。已提交life不因暖reset清除或自動採用新值。

ENTER必須排空admission、arbiter與frame FIFO，沒有incoming header／HRE。FIFO以直接input/output LAST counters關閉status-good-frame延遲造成的假idle窗口。原`axis_fifo DEPTH`以KEEP byte units計算；32768相當於4096個64-bit beats。

bulk模式只接受min(8192, remaining)的完整packet，KEEP／LAST／USER或長度錯誤不發布該packet，並保持fatal fence。HRE在bulk時背壓。所有bulk bytes已admit後若下一命令header到達，先持有一個header並背壓payload；只在LEAVE後按ASCII127規則重播，不把命令解讀為SSB。

LEAVE需兩個remaining為0且整個元件的stream路徑排空，可保留下一命令header或待送HRE。硬體只證明stream邊界，**不證明S2MM IOC／DDR可見性、cache、DMA1 loader完成或RF_STOP**。軟體必須在HSU核對完整canonical、loader真正完成後才寫LEAVE。這個HSU／hfs控制backend尚未接上。

## RAM與本階段結果

前版`axis_frame_admission`的conditional RAM reads推導成LUTRAM。新`ps_bulk_packet_store`保留原狀態機、header/KEEP/LAST檢查與兩個packet slots，改用一個明確同步RAM讀埠、一個寫埠；未reset輸出data，但VALID／published初值為0。完整derivation diff保存於本階段results，原模組未修改。

最終16個RTL情境通過，與改寫前全部16份DMA輸出逐byte相同。涵蓋canonical4032、8192/8192/16、ASCII127／128 drop-recover、延後header、in-flight輸出／HRE拒絕ENTER、partial／missing stage、life／upload重用、提早LEAVE、bad length／KEEP／USER、停鐘暖reset、缺LAST timeout，以及57344-byte流量背壓與第二次upload。

4032-byte packet在最後input beat後等507 cycles才完成第二層整包FIFO發布；舊fixture只等8 cycles的FAIL保留。大流量案例實際背壓2859 cycles，未丟資料。這些都是model cycles，不是實體延遲或25ms資格。

最終OOC使用`xczu48dr-fsvg1517-2-e`，報告6.4ns model clock：**1265 LUT、1211 registers、4 RAMB36、2 UltraRAM、0 DSP、0 blackboxes**。前版為5000 LUT、0 BRAM／2 UltraRAM，admission的block-RAM屬性無法套用。兩版報告與DCP均保留；原P3未開啟。mode bound／bulk、admission VALID／published與FIFO VALID等7個指定mapped registers的INIT=0已逐項核對；這不構成所有初始化／power/reset或BOOT資格。

第一個OOC的Vivado本身成功、license checkout正常；Python資源條件因admission為LUTRAM及FIFO為URAM而FAILED。後續改正admission讀埠，FIFO接受實際dedicated BRAM／URAM，沒有把LUTRAM冒充BRAM。最終worker return0、receipt為`MAPPED_REVIEW_REQUIRED`；共用runner對這種review status的CLI exit1不是Vivado失敗，不重跑已完成工作。

## 證據與限制

`results/ps_bulk_validation_001/ACCEPTED_UNITS.json`與`ACCEPTED_OOC.json`是正式入口。Units001/002 compile FAIL、003過早觀察VALID FAIL、004舊RAM版PASS、005新RAM版PASS；OOC001資源assert FAIL／tool成功、002 mapped review，均不覆寫。

兩個PASS模擬各把實際DMA輸出在XSim結束後交給已封存HSU C library；4032與16400 bytes的最終buffer SHA一致。這是**saved RTL→C replay**，mode／ACK wire completion／loader仍是fixture，沒有concurrent C/RTL firmware actor，也沒有真實DMA。完整Host135回歸961/961通過，正式QA在一般回歸前後SHA不變。

尚未接原legacy UDP parser／完整FFT top、PS AXI clock crossing／base、reserved DDR／真實RX owner/cache、hfs／HSU／DMA1/LBM及受控handler。OOC只有局部synthesis resource與指定INIT檢查，沒有place／route、完整I/O/reset/CDC或clock closure；報告也明確提示無input delay的ports不納入CDC分析。沒有新增IPgen、FFT grid、CB/TB CRC、板卡、部署、RF或原P3開檔。

下一步把此元件接進derived legacy PS／DMA RX頂層，再建立PBM1 readback backend與HSU/hfs的同actor切換／ACK retirement／raw routing，擴充reserved RX allocation。保留HPM1既有25targets／SM M03／reference DMA stream clock，B0020000仍未配置；板卡／部署／接線／RF須當次明確授權。

後續完整頂層整合已有新的獨立收據：見 [PS_BULK_FULL_TOP.md](PS_BULK_FULL_TOP.md)。本文件的 units／OOC 舊收據維持原證據範圍。
