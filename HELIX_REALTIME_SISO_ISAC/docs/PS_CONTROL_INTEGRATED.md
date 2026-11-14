# PS 控制入口與同次 RX／MAC 閉環

新`ps_control_integrated_002`把兩條直接control-clock BFM改成單一PS側AXI-Lite aperture：C AXM callbacks走page0，HWE callbacks走page1，皆經`ps_control_fabric`的request／response CDC。PS10ns、control6.4ns、RX8.2ns、RF10ns為四個gated model clocks；無實體base、128-bit上游轉換或正式SoC mount。

## Reset cone 修正

初版的`lifetime_started_reg/C → ctrl_warm_reset_reg/PRE` recovery WNS -0.153ns保持於原收據。新版讓**原始reset pins直接捕捉事件**，PS cold-start事件清除後才armed，之後事件不可清。兩個保留事件bits經3-stage XPM array synchronizer送control；PS暫存器不再控制control-domain非同步preset。

Target reset改為原始paired reset非同步拉低、control **四edge**後解除，覆蓋reset-event同步所需的三stage。新request必須等PS startup armed，但warm fault後仍接收新bus request並回SLVERR，避免把已poison狀態轉成READY永不回來。PS reset-release／VALID masking、一次配置一個lifetime、timeout後維持已active VALID並drain late completion、不重試不重綁等契約保持。

`ps_control_fabric_007`十八案例PASS，包含前版十六案例，以及兩個新案例：control從未起鐘，request已留在CDC，PS停鐘期間短暫PS reset或control reset，再先恢復control。兩者target AW/W/AR/B/R均0；PS回來後只有錯誤回覆，沒有接收舊交易。這是數位reset／CDC行為證據；reset最短脈寬、metastability、實體IO／clock tree仍未qualified。

## 同次交易與新入口證據

[整合receipt](../results/ps_control_integrated_002/RECEIPT.json)與[握手核對](../results/ps_control_integrated_002/PS_CONTROL_INTEGRATED_QA.json)保存五個完整案例。**2,348筆C bus callbacks**逐筆對應同次PS與正確target lane的實際handshake：case0..4分別1762／58／271／58／199筆。每個callback以case與單調serial綁定request／reply檔案及`PS_BUS_case.tsv`，核對AW／W／B或AR／R各一次、aperture offset、lane offset、write data／WSTRB、read data與response。別的lane不得有事件。

Serial是單一actor的軟體關聯，不是AXI回傳的device echo。Trace另檢查來源address／data先於target接受、target response先於PS response，不依時間鄰近配對。PS B成功仍不等於AXT1最終target成功：C持續檢查同筆frozen AXT1 bank中的真實target B/R與HRA結果。

同次新HRC→原RX MAC／HRE→HDS/HCT→新PS aperture/CDC→實際AXM／FCG1原VHDL或RXR1→HRT commit/readback→HWE→原TX MAC→retire/ACK已通。12fresh HRC、11actual HRE、10actual AXM，**8正常control＋1實際SLVERR錯誤回覆＝9完整wire/FCS**；原VHDL跨cases3writes/3reads。錯peer不進HRE、fakeDMA95拒絕actualHRE96、已完成CPwrite但錯LAST被fence且不重送均保持。

HWE fatal的case4也經跨clock IRQ到PS port，最後`ps_irq=1`；其他四case為0。這未接GIC／CPU／deferred IRQ handler。Actual ISQ1 window3仍由十八case隔離fixture讀取；完整HRC案例使用window1／2，尚未把三target island正式掛入SoC。

## 局部 OOC 與歷史

`ps_control_fabric_synth_003`使用BD／XPR相同`xczu48dr-fsvg1517-2-e`，136 LUT／580 FF／0 blackbox；CDC8Info／0Critical／0Warning。原始STA **WNS+5.035ns、0failing endpoints**，舊跨clock PRE違例路徑已移除，沒有新增自訂timing exception。XPM原有同步器與bundle約束仍由vendor提供。

這是局部、未place/route且未配置實體IO delays／clock source/skew的模型結果，不取代整板PNR、reset pulse-width／recovery或bus-skew資格。原完整assembly的29 CDC warnings／KEEP critical及兩個P3 MACaliases仍未解決，不能把本次局部CDC0Critical套用到整板。

整合001於RTL compile因fixture宣告順序失敗，尚未elaborate／simulate；修正僅新fixture的wire宣告位置，002另存PASS。十八case007較早執行，archive內含未編譯的初版整合fixture；其所有實際compiled inputs均與現版相同，沒有重跑已完成的十八案例。舊PS fabric artifact tests改綁原final audit來驗證歷史版本，現版compiled-input驗證由新增tests承接，沒有把舊PASS追補成新版。

## 尚未完成

DMA/cache仍為明確Host fakes，C/A53 inputs與binary沿用未重編；沒有實體MMIO、完整firmware或CPU fault處理。12個Host attempts（含reject/short）wall time為28.837～16726.470ms，包含file IPC/fsync／停model clocks與模擬成本；C absolute deadline仍依control-clock模型計時，不能當實機25ms資格。本次simulation stdout約180MB，追查時只取相關行／尾端，不在resume整份讀入。

接續建立128-bit AXI4 protocol/width conversion與正式address/reset schema、FCG1/RXR1/ISQ1 target island及SoC mount，再接realBSP singleactor、persistent buffers、cache/DMA、GIC/deferred IRQ含idle fault、data-abort／stalled-MMIO與startup/main/linker。長時容量、Host25ms、current BOOT、continuous RF video／真實camera-phone／相干fan RD保持未驗收。

本次沒有新板卡、RF、部署、原P3 DCP開檔、FFT datapath或NR CRC。完整目標ACTIVE；恢復先讀[CURRENT_STATUS](CURRENT_STATUS.md)，追查初版見[PS_CONTROL_FABRIC](PS_CONTROL_FABRIC.md)。
