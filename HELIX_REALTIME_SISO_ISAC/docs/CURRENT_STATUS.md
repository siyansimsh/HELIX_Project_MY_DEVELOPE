# HELIX 目前狀態

更新：2026-11-14T11:05:38.418566+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `d33305fdce1de2765b6966a43cfbe3f2d1b6d922`。
Checkpoint：`20261114T110538_7fc90309`；source pins：704。

Exact4.900GHz/30kHz continuous SISO ISAC持續開發：vendor AXI128→32/Lite與40bit guard已驗；接續128bit完整RX HDS MAC鏈、正式SoC與realBSP/IRQ/韌體

## 已完成的驗收門檻

- 完整exact4.900GHz/30kHz continuous SISO ISAC目標ACTIVE；SD-FEC/P3 query已通，原P3開檔額度0，BOOT/session仍UNKNOWN。
- PS XCI確認AXI4/data128/address40/ID16及AWUSER/ARUSER16，reference99,999,001Hz。新results生成vendor128→32與完整AXI4→Lite mode2；實際models版本2.1.27，wrapper未接完整PS sideband/安全資格。
- 新ps_axi128_entry/40-bit aperture guard接actual AXM/HWE CSR六cases PASS：33source requests=32完成+1explicit PS-reset abort；12B與24R beats含burst，ID16/各DWORD lane/response/RLAST逐筆一致。
- Saved trace獨立核對P128→Lite40→target12；14target writes含2zero-strobe no-op及1partial SLVERR、24reads。12nonzero attempts不是12成功effects；高bit alias/越界不碰target。BASE_VALID預設false，B0020000僅test map。
- 新entry OOC1550LUT/2088FF/0BRAM/0DSP/0blackbox、CDC8Info0Critical0Warning、rawmodel WNS+4.981/0FAIL，無自訂cut。只複製新IP至新root，原IP檔與key params保持；未含AXM/HWE synthesis或physical資格。
- 舊32-bit入口2348callbacks/9FCS同次RX/HDS/MAC閉環原收據保持；新128-bit入口尚未接此完整鏈或正式SoC。無C/A53/FFT/NRCRC重跑；IPgen001缺目錄FAIL保留、002另存PASS，非license故障。
- Host114745/745、704source prepost相同、1108registry終止/owned0。80shared/6歷史/3protected/license/P3/native/BSP/14generatedposthash及完整PROGRESS prefix保持；舊artifact改綁原seal，不追補新版資格。
- 正式map/reset/SoC三target island、realBSP DMA/cache/MMIO/GIC/deferred IRQ/abort/完整firmware、physical IO/PNR/25ms/長時容量及continuous RF video/真實camera-phone/相干fan RD未完成；新板卡/RF/部署0。

## 前五個 blockers

1. 128-bit vendor入口六CSR cases與局部OOC已驗，尚未接回同次RX/HRE/HDS/AXM/HWE/MAC完整鏈；正式PS sideband/address/reset schema、FCG1/RXR1/ISQ1三target island與SoC mount未完成。Test map不是實體配置。
2. RealBSP DMA/cache/MMIO、GIC/deferred IRQ含idle fault、CPU data-abort/stalled-MMIO、persistent static buffers與startup/main/linker未完成。Guard無額外watchdog，startup/interconnect可達性與CPU abort未qualified。
3. 新entry局部model WNS+4.981/0FAIL；physical clocks/reset pulse-width/IO/bus-skew/整板PNR、舊29CDCwarnings/KEEPcritical與兩P3 MACaliases仍待處理。不能以局部CDC0Critical授予整板資格。
4. Production12TB長時容量與Host end-to-end25ms未qualified。CSR bus model／saved trace／局部STA不是實體A53/MMIO/transport latency，既有fileIPC/paused-clock walltime仍不可作production資格。
5. Current BOOT/session UNKNOWN；continuous RF video/真實camera-phone/相干fan RD未驗收。新板卡/部署/RF/接線須當次明確授權。

## 下一個安全動作

把vendor AXI128 entry接回同次actual RX/HRE/HDS/AXM/HWE/MAC鏈，C callbacks經DWORD narrow AXI與明確test map，核對sourceID/beat/target與HRA/FCS同筆身份；再完成正式PS sideband/address/reset schema、FCG1/RXR1/ISQ1三target island與SoC mount，補realBSP singleactor/static buffers/cacheDMA/GIC/deferred IRQ/abort/startup/main/linker。Test map不得當實體或BOOT身分。原P3開檔額度0；新板卡/部署/RF/接線須當次明確授權。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261114T110538_7fc90309/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
