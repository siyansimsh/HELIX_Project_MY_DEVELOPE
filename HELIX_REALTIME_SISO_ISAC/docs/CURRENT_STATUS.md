# HELIX 目前狀態

更新：2026-11-14T12:35:10.005614+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `25ff978574dfb940165e27ca9567c06fc4a626f7`。
Checkpoint：`20261114T123510_f018a671`；source pins：724。

Exact4.900GHz/30kHz continuous SISO ISAC持續開發：PS39/128bit production三target完整控制鏈已通；先修新mount有效model constraints，再整合RXR payload/fullFFT/sharedMAC與正式SoC/BSP

## 已完成的驗收門檻

- Exact4.900GHz/30kHz continuous SISO ISAC目標ACTIVE；SD-FEC checkout/P3 query已通，原P3開檔額度0，BOOT/session UNKNOWN。本批新板卡/RF/部署0。
- 新ps_hpm1_control_entry與ps_control_island把39signal PS boundary/vendor128→32/Lite/guard/CDC、production AXM三target與外部HWE接回完整原RX/HRE/HDS/原MAC模型。11507callbacks逐筆P128/Lite40/target12與ID wrap通過。
- 同次55fresh HRC/54actual HRE/53AXM，51正常control＋1actual SLVERR error reply＝52完整FCS；錯peer/短RX/末word錯bit保持拒絕，CPwrite一次不重送。ISQ1 cookie77完整32words由32fresh HRC/HRA frames回傳，獨立TX clock四events各1。
- PS39名稱/方向/寬度符合本機XCI；USER16明確終止、REGION接0，ALLOW_USER_DROP預設0須顯式1，不授予master存取控制。Test base B0020000非physical allocation；原BD25MI/segments未改。
- 保留原C/A53，fake trace仍256events；飽和後以公開owner API核每筆24word readback時TX_FILL/已完成前綴/pending1及ACK時TX_IDLE/pending0。第一輪Agent局部協作stop保留，002原子rename省逐筆fsync而全scope通過，非user pause/斷電/25ms資格。
- 新mount OOC9493LUT/21828FF/47.5BRAM/0DSP/0blackbox；raw WNS+0.076/WHS+0.046/0FAIL、CDC37Info/0Critical/17Warning。新ownDCP唯讀mapping不變；10bus-skew為3003ns vendor無clock fallback、1197inputs/380outputs無IOdelay，model timing尚未閉合。 Viv…（詳見 checkpoint）
- Host117769/769 PASS，724source prepost、1151registry終止/owned0；80shared/6歷史/3protected/license/P3/native/BSP/23generatedposthash及PROGRESS prefix保持。新synthesis1；無新IP generation/C/A53/FFT/NRCRC。
- Production三target完整控制鏈缺口已閉合；有效model constraints/FIFO CDC review、RXR1 payload與完整FFT到同一MAC、正式SoC/map/reset/IRQ、realBSP/完整firmware、physical/長時/25ms/continuous RF video/真實camera-phone/相干fan RD仍未完成。

## 前五個 blockers

1. 新mount在synth後才建model clocks，10條XPM bus-skew落在3003ns fallback；需以已生成的新DCP校正有效clock/bundle budgets與source-bit coverage，再處理17FIFO CDC warnings。Raw正slack不是model timing閉合。 未來IP generation另須限制FCG輸出目錄，不能只改copy JSON gen_directory…（詳見 checkpoint）
2. RXR1 payload與完整原FFT尚未掛入此共用MAC/ownership；正式SoC BD/base/reset/IRQ mount未完成。PS USER終止政策已顯示但沒有master access-control資格；1197in/380out無IO delay，physical clocks/PNR及舊29CDC/KEEP/兩P3 aliases待處理。
3. RealBSP DMA/cache/MMIO、aggregate target idle faults到PS IRQ/GIC/deferred handler、CPU abort/stalled-MMIO、persistent static buffers及startup/main/linker未完成。現有DMA/cache與TX events仍是models。
4. 現有production12TB容量之外的長時運作、Host end-to-end25ms、完整power-loss/cross-process recovery未qualified。Buffered model IPC與gated clocks不作實體latency或goodput證據。
5. Current BOOT/session UNKNOWN；continuous RF video/真實camera-phone/相干fan RD未驗收。新板卡/部署/RF/接線須當次明確授權；原P3開檔額度0。

## 下一個安全動作

針對新ps_island_mount_synth_001/MOUNT.dcp與已保存own-DCP reports修正model clocks/XPM fallback constraint建立順序，逐bundle實際source bits核有效max-delay/bus-skew與17FIFO CDC warnings，不重跑已通的完整控制模型。再把RXR1 payload及完整原FFT掛入同一MAC/ownership，建立正式SoC BD/base/reset/USER政策/IRQ契約，補realBSP static buffers/DMA/cache/MMIO/GIC/deferred IRQ/abort/startup/main/linker與physical PNR。就緒後才提出有界實板25ms/長時/RF video/sensing驗證；原P3開檔額度0，新板卡/部署/RF/接線須當次明確授權。 未來再genera…（詳見 checkpoint）

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261114T123510_f018a671/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
