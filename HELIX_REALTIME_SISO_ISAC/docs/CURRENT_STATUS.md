# HELIX 目前狀態

更新：2026-11-14T10:32:30.829193+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `d674874f44f69e87692abbc042aac9346287d04b`。
Checkpoint：`20261114T103230_8f671ddc`；source pins：692。

Exact4.900GHz/30kHz continuous SISO ISAC持續開發：reset cone局部STA已通、新PS入口2348筆同次RX MAC callbacks已驗；接續128-bit上游/正式SoC與realBSP/IRQ/韌體

## 已完成的驗收門檻

- 完整exact4.900GHz/30kHz continuous SISO ISAC目標ACTIVE；SD-FEC/P3 query已通，原P3開檔額度0，BOOT/session仍UNKNOWN。
- PS reset改raw pin事件捕捉、PS startup armed、兩保留bits三stage同步至control，target reset四edge釋放；移除PS register→control async PRE。007十八cases含CTRL從未起鐘/PS停鐘/queued CDC request短reset，target0。
- 新PS入口接回同次RX/HRE/HDS/AXM/HWE/原MAC鏈：2348個C callbacks逐筆比對實際PS/正確target lane握手、address/data/strobe/response與單一actor serial；不做時間近鄰配對，serial不是device echo。
- 仍為12freshHRC/11actualHRE/10actualAXM/8正常control+1SLVERRerrorreply=9FCS，原VHDL3writes/3reads。wrongpeer/shortfakeDMA/已完成CPwrite但錯LAST fenced不重送保持；actualHWE fatal case4經IRQ到PSport，未接GIC。
- 新OOC003 fsvg1517/136LUT/580FF/0blackbox，CDC8Info/0Critical/0Warning；原始model STA WNS+5.035/0FAIL，舊-0.153跨clock PRE路徑移除且無新增自訂timing exception。Physical reset/IO/PNR仍未qualified。
- 整合001僅新fixture wire宣告順序compile FAIL保持，002另存PASS；007 archive未編譯fixture修正有精確差異證據、compiled inputs皆同。舊artifact tests綁原audit，現版checks接續；原nonjoint analyzer AST相同、C/A53無重編。
- Host113737/737、692source prepost相同、1097registry終止/owned0。80shared/6歷史/3protected/license/P3/native/BSP/14generatedposthash與歷史prefix保持，原binds/receipts不覆寫。
- DMA/cache仍fake、fileIPC與modelclock不是實體MMIO/IRQ/firmware或25ms。正式128-bit上游/SoC mount/target island、長時容量與continuous RF video/真實camera-phone/相干fan RD仍未驗收；新板卡/RF/部署0。

## 前五個 blockers

1. 新PS aperture/CDC已接完整同次模型鏈，尚缺128-bit AXI4 protocol/width conversion、正式address/reset schema與SoC mount。FCG1/RXR1/ISQ1三target island未正式掛接；ISQ1仍只在隔離fixture讀ID。
2. RealBSP DMA/cache/MMIO、deferred IRQ含idle fault、CPU data-abort/stalled-MMIO、persistent static buffers與startup/main/linker未完成。PS IRQ port不代表GIC/CPU handler已驗收。
3. 局部reset recovery模型已修至WNS+5.035/0FAIL；仍需physical clocks/reset pulse-width/IO/整板PNR、舊29CDCwarnings/KEEPcritical與兩P3 MACaliases處理。局部CDC0Critical不取代整板資格。
4. Production12TB長時容量及Host end-to-end25ms未qualified。本次12個model attempts wall28.837～16726.470ms含fileIPC/fsync/停clocks/模擬成本，不能當實體latency或quiescence。
5. Current BOOT/session UNKNOWN；continuous RF video/真實camera-phone/相干fan RD未驗收。新板卡/部署/RF/接線須當次明確授權。

## 下一個安全動作

核對本機PS128-bit AXI4與既有interconnect的protocol/width schema，在全新results project建立可審閱上游conversion與明確address/reset配置，整合FCG1/RXR1/ISQ1三target island及正式SoC mount；不以參考BD證明BOOT。接續realBSP singleactor/static buffers/cacheDMA/GIC deferred IRQ含idle fault/abort/startup/main/linker，再驗長時容量/25ms/整板PNR。原P3開檔額度0；新板卡/部署/RF/接線須當次明確授權。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261114T103230_8f671ddc/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
