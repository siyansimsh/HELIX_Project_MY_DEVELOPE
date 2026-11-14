# HELIX 目前狀態

更新：2026-11-14T10:12:07.690638+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `3e5726a05515eb513c28cace696cc9dbc3e4fd87`。
Checkpoint：`20261114T101207_041a7919`；source pins：688。

Exact4.900GHz/30kHz continuous SISO ISAC持續開發：PS decode/CDC fabric16cases與局部OOC已驗；接續reset recovery、正式SoC/同次RX MAC閉環與realBSP/IRQ/韌體

## 已完成的驗收門檻

- 完整exact4.900GHz/30kHz continuous SISO ISAC目標ACTIVE；SD-FEC/P3 query已通，原P3開檔額度0，BOOT/session仍UNKNOWN。
- 新增ps_control_fabric：32-bit AXI-Lite aperture跨PS/control clocks；page0 AXM/page1 HWE，其他DECERR、unaligned SLVERR且不碰target；AW/W獨立、全域一筆outstanding。無實體base。
- 現版006三modelclocks16cases PASS；actual AXM/HWE CSR與AXT1→ISQ1 window3 ID read/release及HWE nonce777 bind通過。另20組lane交錯讀寫與stall無重複effect；新fabric尚未接回完整RX/MAC閉環。
- 001實際抓到停PSclock短reset未清channel；PS reset-release及VALID gating修正後通過。002/003 TB delta sampling races、004/005舊PASS及synth001解析FAIL均保留；原RTL/原收據不追補。
- PS timeout回SLVERR後仍保持已active target VALID，late B/R只drain一次、不覆蓋error、不重送；已完成write但reset遺失B仍effect1。Warm reset永久poison bridge lifetime；不是RF_STOP。
- 新OOC使用BD/XPR同part fsvg1517，137LUT/572FF/0blackbox、CDC6Info/0Critical/0Warning。Timing仍FAIL：lifetime_started→ctrl_warm_reset/PRE recovery -0.153ns/1endpoint，未加例外；舊29CDC/KEEP問題保持。
- Host112729/729、688source prepost相同；1081registry終止/owned0。80shared/6歷史/3protected/license/P3/native/BSP/14generatedposthash及完整PROGRESS prefix保持。
- 128-bit上游轉換/正式SoC mount、realDMA/cache/MMIO/IRQ/完整firmware與physical IO/PNR/25ms/長時容量仍未驗收；continuous RF video/真實camera-phone/相干fan RD未完成。新板卡/RF/部署0。

## 前五個 blockers

1. 新PS fabric component與actual ISQ1 fixture已驗，但尚未掛入正式SoC或同次RX/HDS/AXM/HWE/MAC閉環；128-bit AXI4 protocol/width轉換、明確mapped bases及FCG1/RXR1/ISQ1 target island仍需整合。
2. RealBSP DMA/cache/MMIO、deferred IRQ含idle fault、CPU data-abort/stalled-MMIO、persistent static buffers與startup/main/linker未完成。新bridge週期上限不代表整條PS MMIO或CPU abort有界。
3. 新fabric reset recovery -0.153ns/1endpoint未結案；physical clocks/reset/IO/整板PNR、舊29CDCwarnings/KEEPcritical與兩P3 MACaliases仍待處理。局部CDC0Critical不是整板資格。
4. Production12TB長時容量與Host end-to-end25ms未qualified；既有25.186～1862.187ms是含fileIPC/fsync/停modelclocks的12個model attempts，不能替代production latency或quiescence。
5. Current BOOT/session UNKNOWN；continuous RF video/真實camera-phone/相干fan RD未驗收。新板卡/部署/RF/接線須當次明確授權。

## 下一個安全動作

先追查新fabric lifetime_started→ctrl_warm_reset/PRE recovery的INIT/monotonic/reset cone，以可審閱RTL或精確約束處理，不做blanket cut；把新PS入口接回同次actual RX/HDS/AXM/HWE/MAC鏈，補128-bit AXI4轉換/正式map與ISQ1 target island，再接realBSP singleactor/static buffers/deferred IRQ/abort/startup/main/linker。原P3開檔額度0；新板卡/部署/RF/接線須當次明確授權。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261114T101207_041a7919/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
