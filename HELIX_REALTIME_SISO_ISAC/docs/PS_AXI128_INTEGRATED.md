# 同次 AXI128 控制鏈與 IPC 探測器

`ps_axi128_integrated_001`把已驗的vendor AXI128 entry接回完整原RX／HRE／HDS／AXM／HWE／原MAC模型，C actor／binary與model clocks／deadline不變，沒有保存request或AXM response來驅動新執行。沿用`ps_axi128_ip_002`生成IP與已雜湊的SDK libraries，沒有重做IP generation／C／A53／synthesis。

## 實際完整路徑

同次新HRC→原Ethernet RX／HRE96→fake RX DMA owner／HDS／HCT→AXI128 DWORD narrow→vendor128→32／完整AXI4→Lite→40-bit guard→PS/control CDC→AXM／actual FCG1原VHDL或RXR1→HRA／HRT→24-word immutable readback→fake TX DMA→HWE／原MAC→retire／ACK。

共**2,375個IPC commands**：2,348個CSR callbacks，另有12個RX fixture注入、10個HRT attempts與5個finish。CSR callbacks按case分別1762／58／271／58／199。每筆都有source128、Lite40、target12三層實際AW/W/B或AR/R，核對同一callback serial、完整address、有效DWORD lane、WSTRB、read data、response與AXI ID。沒有用時間近鄰配對。

Source AXI ID刻意取`(0xfff0+serial)&0xffff`，case0 callbacks15／16跨`FFFF→0000`，requested與returned ID都正確。這是vendor入口實際model的16-bit ID roundtrip；內部AXI-Lite沒有ID，以單一actor及明確callback／beat序綁定target，serial不是device echo，更不是BOOT身分。

Source 40-bit address為明確**test-only base `0x00B0020000`**加AXM page0或HWE page1與symbolic offset。各callback均size2／len0，WSTRB按byte lane移位；narrow read未使用的RDATA bytes不比較。沒有建立實板base或正式PS sideband/schema／SoC mount。

## 控制結果與 ownership

**12fresh HRC／11actual HRE／10actual AXM／8正常control＋1實際SLVERR錯誤回覆＝9完整wire/FCS**，原VHDL跨cases3writes／3reads。同case0八筆連續操作完成FCG CP/bins/seal/readback與RXR ID/version，HWE retired8／HDS completed8；每筆24個immutable readbacks在該筆TX cache prepare／start之前，ACK時HCT pending0／TX idle且HDS completed仍為前綴。

Wrong-peer仍有bootstrap CSR callbacks，但沒有HRE或AXT1 control transaction；fakeDMA95對actualHRE96在backend前拒絕。RXR1未latch read的actual RRESP2經frozen AXT1 bank形成一個完整error reply，退休後service保持fault，不能算健康control success；PS CSR的B成功不等同AXT1 target健康。

另一CPwrite已完成一次，但HRT最後word錯bit被HWE攔在88bytes，0wire／無fake IOC／pending failed一次且不重送。Case4 actual HWE fatal也經vendor入口的IRQ路徑到PS port，其他四case最後PS IRQ0。沒有GIC／CPU handler／實體RF_STOP資格。

## 檔案探測器與 stop 範圍

新simulation-only `request_file_probe.vhd`以`file_open`的status唯讀檢查同case／serial request與BRIDGE_EXIT。Dispatcher仍需實際open／scan七欄並確認reqseq；probe不生成request、HRC、reply或completion，也不改clocks／deadline。新simulation stdout為**1,143bytes，IPC missing-file warnings0**；舊32-bit執行約180MB的stdout完整保留。這是log量改善，不是實體latency或可歸因的Host速度改善。

獨立`request_file_probe_002`檢查未發布不ready、wrong serial2不接收、matching serial1才ready，以及pending serial3時收到stop仍保持ready_serial1，不假造新ready。此小型probe測試沒有執行controller／MAC，也沒有寫project pause／global stop；不能拿它代替整條runner／C actor active-stop資格。首版001因XSim mixed-HDL不支援wildcard port `.*`於elaboration失敗，改explicit port mapping後002另存PASS；完整AXI128模型本來即採explicit mapping，未重跑它。

## 已保留與仍缺的證據

Production entry／guard／fabric bytes與先前局部OOC相同；原1550LUT／2088FF／CDC8Info／WNS+4.981保留其entry-only模型範圍。本次沒有新的全assembly synthesis／DCP open，不能把舊entry slack套到新增的完整SoC／target／legacy assembly。

PS10ns、control6.4ns、RX8.2ns、RF10ns為gated model clocks；C now仍取control-cycle模型，非實體A53 clock。12個Host attempts（含reject/short）wall time242.836～23763.289ms，含file IPC/fsync／模擬與停model clocks，不能作25ms資格。RX/TX DMA/cache仍明確fakes，ISQ1 window3仍未掛入這份full control fixture；本批HRC target為1／2。

後續完成正式PS sideband/address/reset schema、FCG1/RXR1/ISQ1三target island與SoC mount，再接realBSP singleactor／persistent buffers／DMA/cache／GIC deferred IRQ含idle fault／data-abort／stalled-MMIO／startup/main/linker。Physical clock/reset/IO/bus-skew／整板PNR、舊29CDC warnings／KEEP critical與兩P3 MACaliases、長時容量／Host25ms及continuous RF video／真實camera-phone／相干fan RD保持未驗收。

本次新板卡／RF／部署／原P3 DCP開檔／FFT datapath／NR CRC均0。完整目標ACTIVE；恢復先讀[CURRENT_STATUS](CURRENT_STATUS.md)，元件與六CSR cases見[PS_AXI128_ENTRY](PS_AXI128_ENTRY.md)。

後續[三目標control island](CONTROL_ISLAND.md)已另完成179筆AXM交易、完整RXR1 session與獨立TX ISQ1快照；尚未掛回本份128-bit完整鏈，不追補本份原fixture的target覆蓋範圍。
