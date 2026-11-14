# HELIX 目前狀態

更新：2026-11-14T13:31:28.099036+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `598b22d5c39bd1080d2969a3f040e275be41b8c3`。
Checkpoint：`20261114T133128_95eadeed`；source pins：738。

Exact4.900GHz/30kHz continuous SISO ISAC持續開發：PS39/fullFFT/RXR/三路owner/單MAC同top模型已通；接續原C/HRC-HRE-HRT同次閉環、legacy engines與正式SoC/BSP/physical整合

## 已完成的驗收門檻

- Exact4.900GHz/30kHz continuous SISO ISAC目標ACTIVE；SD-FEC checkout/P3 query已通，原P3開檔額度0。新板卡/RF/部署0，current BOOT/session UNKNOWN。
- 新ps_data_mac_island在同一top含PS39/vendor128bit/FCG1/RXR1/ISQ1/原完整FFT/HWE/原MAC；2849PS callbacks/139AXM targets/15360input beats/12180FFT與selected words/一grid已驗，model clocks獨立。
- 單一三路frame owner核實際AXIS及XGMII：HRT1/legacy4/RXR12，共17wire/FCS。RXR STOP bank只計12，HWE completed只計1且退休一次；wire→RXM1實收97440B與同次FFT tap逐byte一致，FCS/IP/UDP皆核。
- 同MAC RX的fresh constructed HRC經guard輸出96B HRE，payload64B正確。HRT是fixture新建，控制driver為SV PS BFM；原C dispatcher/完整legacy ARP-SM尚未接入這次top，不合併舊C結果作同次因果鏈。
- 三owner10種RTL情境涵蓋RR競爭/滿額回壓/stall-hole/同edge push-TERM/停鐘reset/非法封包/計數溢位/雙deadline。Fault保留完成prefix並停止三路；overflow+wire-state132兩bit均保留。
- Host120787/787 PASS，738source prepost/current seal、1172registry terminal/owned0。所有原失敗收據保留：preimport syntax0tool、unit oracle、full001 JSON compile、full002 Event欄位；保存分析修正不重跑已完成模型。
- HWE新增ctrl→UDP async AXI-Lite bridge；本輪新top僅mixed-language model，尚無其OOC/mapped INIT/CDC/PNR。先前PS-only mount的16x6.4ns/13warnings與copied-IP containment仍有效於原scope，不授予新top timing資格。
- 81份原FFT VHDL、80shared/6歷史/3protected/license/P3/native/BSP/23posthash與PROGRESS舊prefix保持；新FFT model1，IP generation/synthesis/C/A53/CB-TB CRC/P3開檔/板卡/RF均0。

## 前五個 blockers

1. 同top仍由PS BFM驅動：需接回原C/HDS/HWE backend，使actual MAC HRC→HRE→原C→HRT在本top與完整FFT/RXR payload同次運作；完整legacy ARP/PS reply/SM engines也尚待接入保留的Ethernet seam。
2. 新top尚無OOC資源/mapped INIT/CDC/reset/I-O/PNR證據；正式SoC BD/base/USER政策/aggregate faults-IRQ與physical clocks/reset未綁定，原P3兩MAC aliases仍待追查。舊PS-only mount timing數字不能套用新top。
3. RealBSP DMA/cache/MMIO、PS IRQ/GIC/deferred handler、CPU abort/stalled-MMIO、persistent static buffers及startup/main/linker未完成；本輪無actual C dispatcher/target firmware執行。
4. 目前一個synthetic arithmetic FFT grid、constructed HRT/legacy traffic，未驗長期多grid/production12TB之外/Host25ms/power-loss recovery。此輪無fresh MATLAB CB-TB CRC/JPEG/實際camera；不能併入舊canonical OFDM JPEG結果。
5. Current BOOT/session UNKNOWN；continuous RF video/真實camera-phone/相干fan RD未驗收。新板卡/部署/RF/接線須當次明確授權；原P3開檔額度0。

## 下一個安全動作

在新ps_data_mac_island上接回已保存且SHA未變的原C/HDS/HWE backend，從actual MAC HRC/HRE產生本次HRT，不使用預建reply或saved request；同時送入完整FFT/RXR payload並核三路owner、STOP/HWE banks與相同wire bytes。接續完整legacy engines與aggregate fault/IRQ、正式SoC/BSP/完整firmware及新top OOC/CDC/PNR。新IP副本沿用雙欄containment helper；原P3開檔額度0，實板/RF須當次授權。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261114T133128_95eadeed/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
