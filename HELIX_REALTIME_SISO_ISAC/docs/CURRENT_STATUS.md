# HELIX 目前狀態

更新：2026-11-14T11:58:58.420088+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `a02df979b2abef5744c7c2da3b94593b8a34f2d9`。
Checkpoint：`20261114T115858_56e6a5e7`；source pins：716。

Exact4.900GHz/30kHz continuous SISO ISAC持續開發：FCG1/完整RXR1/ISQ1三target island已驗；接續PS adapter與128bit完整鏈/正式SoC/realBSP整合

## 已完成的驗收門檻

- Exact4.900GHz/30kHz continuous SISO ISAC目標ACTIVE。SD-FEC checkout/P3 query003已通，原P3開檔額度0，BOOT/session UNKNOWN；新板卡/RF/部署0。
- 上一批128bit同次RX/HRE/HDS/AXM/HWE/MAC模型2348callbacks、8正常＋1errorreply/9FCS保持；本批沒有重跑它，也沒有追補其原fixture的ISQ1覆蓋。
- 新production axi_control_island共用一個AXM/AXT1，window1 FCG1真實clock converter/guard、window2完整RXR1/RXS1 session/producer/CDC、window3完整ISQ1 binding/core/snapshot。四case179banks，正常case176筆。
- 正常FCG1原VHDL2writes/2reads；RXR1實際PREPARE/START/STOP與建構grid12180words，12datagrams重組97440bytes逐位元相符。ISQ1獨立TX clock四events各1、cookie77快照；三個nonce分離，不作BOOT/RF同筆身份。
- Actual RXR unlatched read回RRESP2/engine64；pending FCG1遇1ns bus reset後write只完成一次/frontend16；window4 BAD_REQUEST且0target I/O。兩負例RX session24保持fault，不作健康控制或RF_STOP。
- 唯讀PS BD/XCI已列39signals/128data/40addr/16ID/16USER，原25MI/segments保持；entry缺AWUSER/ARUSER、多AWREGION/ARREGION需正式adapter。未分配physical base。001漏FIFO/002漏XPM皆elab FAIL保留，003另存PASS。
- Host116761/761 PASS、716source prepost相同、1136registry終止/owned0；80shared/6歷史/3protected/license/P3/native/BSP/14generatedposthash與PROGRESS prefix保持。無新IP/C/A53/synthesis/FFT/NRCRC。
- 新island尚未掛回128bit/HWE/MAC完整鏈或正式SoC；本批FCG僅原VHDL registers、RX sink為model/0FCS，無physical clock/phase/25ms資格。RealBSP/完整韌體/整板PNR/長時/continuous RF video/真實camera-phone/相干fan RD仍未完成。

## 前五個 blockers

1. 三實際target island已驗，但仍須正式PS USER/REGION adapter、address/reset schema，掛回128bit入口與HWE/MAC完整鏈，再完成SoC mount。原BD25MI/segments未改，physical AXM/HWE base未分配。
2. RealBSP DMA/cache/MMIO、GIC/deferred IRQ含idle fault、CPU data-abort/stalled-MMIO、persistent static buffers及startup/main/linker未完成。現有DMA/cache與本批RX payload sink仍為model。
3. 新island尚無mapped synthesis；physical clocks/reset pulse-width/IO/bus-skew/整板PNR、舊29CDC warnings/KEEP critical與兩P3 MAC aliases仍待處理。ISQ1 bus reset須有效control edge；舊entry-only WNS+4.981不能授予新assembly資格。
4. Production現有12TB容量之外的長時運作與Host end-to-end25ms未qualified。Model bus/handshake/file IPC及constructed RX bytes都不是實體A53/transport效能或完整power-loss資格。
5. Current BOOT/session UNKNOWN；continuous RF video/真實camera-phone/相干fan RD未驗收。實板最終需要驗證；新板卡/部署/RF/接線操作須當次明確授權。

## 下一個安全動作

完成PS HPM1 USER/REGION adapter與明確map/reset契約，把新production三target island掛回128bit入口及HWE/MAC完整鏈，保留原FFT/原MAC並核對同次control/data/ownership；再建立正式SoC candidate與realBSP singleactor/static buffers/DMA/cache/MMIO/GIC deferred IRQ/abort/startup/main/linker、mapped clock/reset/IO/PNR檢查。就緒後提出有界實板驗證以量測25ms/長時，後續驗continuous RF/video/sensing。原P3開檔額度0；新板卡/部署/RF/接線須當次明確授權。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261114T115858_56e6a5e7/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
