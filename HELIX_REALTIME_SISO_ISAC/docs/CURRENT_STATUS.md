# HELIX 目前狀態

更新：2026-11-14T13:57:50.901926+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `db9d851e630de7a2fe55411f5565c2ac1531bd75`。
Checkpoint：`20261114T135750_31112841`；source pins：744。

Exact4.900GHz/30kHz continuous SISO ISAC持續開發：原C/HRC-HRE-HRT與完整FFT/RXR/三路owner/單MAC同次模型已通；接續完整legacy streams、SoC/BSP/firmware與physical整合

## 已完成的驗收門檻

- Exact4.900GHz/30kHz continuous SISO ISAC目標ACTIVE；SD-FEC/P3 query已通，原P3開檔額度0。本批板卡/RF/部署0，current BOOT/session UNKNOWN。
- 同一新top實際8fresh HRC→actual MAC/HRE→原C/HDS/AXM/HWE→C產生HRT→同MAC TERM；11437PS callbacks/11457IPC/137targets。129筆RXR操作直呼同一C AXM backend，8筆由HRC dispatcher送達，無prebuilt HRT或saved response。
- 原完整FFT81VHDL、15360新arithmetic inputs/12180selected words/一grid97440B與同次tap逐byte相同。24個wire/FCS，owner HRT8/legacy4/RXR12；STOP只計12，HWE完成/退休8。
- 每筆C HRT24word immutable readback前owner API為TX_FILL/completed=job−1/pending1；ACK時TX_IDLE/completed=job−1/pending0，trace容量仍256。Wire event先於fake DMA IOC；DMA/cache/MMIO仍models。
- C job6於input9460/selected6960時完成完整HRT退休，source未結束；job7從input9639開始並與RXR packet drain重疊。Model clocks/IPC gate不是physical25ms或RF timing；flags0不授予phase lineage。
- Native stop probe在0clock edges/request2 pending時observed stop且ready serial保持1。Probe001跨語言wildcard elab FAILED保留，002顯式ports/分析順序後通過；非user pause/global stop。
- Host121795/795 PASS/current744source；native執行742/probe743分別sealed。1188registry terminal/owned0。80shared/6歷史/3protected/license/P3/兩種native binary/BSP/23posthash與歷史prefix保持，無新C/A53/IP/synth/CRC/RF。
- 原control C.so955738b5與capture executable84176d9f角色分開核；首次audit比較錯誤已另存更正。新top仍未OOC/mapped INIT/CDC/PNR，完整legacy engines、SoC/BSP/firmware/長時/25ms/continuous目標尚未完成。

## 前五個 blockers

1. 完整legacy ARP/PS四byte reply/SM engines尚未接回新top Ethernet seam；須把原legacy streams接入單一三路owner，避免疊加舊MAC/owner或把同TERM重複計數，並保留原三domain lifetime/reset契約。
2. 新top尚無OOC資源/mapped INIT/CDC/reset/I-O/PNR；正式SoC BD/base/USER政策/aggregate faults-IRQ與physical clocks/reset未綁定，P3兩MAC aliases仍待離線追查。舊PS-only mount timing不可套新top。
3. RealBSP DMA/cache/MMIO、PS IRQ/GIC/deferred handler、CPU abort/stalled-MMIO、persistent static buffers及startup/main/linker未完成；本次是Host C library與fake DMA/cache，不是target firmware。
4. 新top僅一個正常arithmetic FFT grid/8正常C controls；完整native fault matrix/長時多grid/12TB容量外/Host25ms/power-loss recovery及同top fresh MATLAB CRC/JPEG/真實camera未驗收。
5. Current BOOT/session UNKNOWN；continuous RF video/真實camera-phone/相干fan RD未驗收。新板卡/部署/RF/接線須當次明確授權；原P3開檔額度0。

## 下一個安全動作

先audit原legacy return/ARP/PS reply/SM的raw streams、CDC/lifetime與內部MAC owner依賴，建立保留原協定與三domain reset的stream-only組合，接入新top唯一三路owner/單MAC；在同次原C/fullFFT/RXR模型驗證legacy輸入/回覆與各完成prefix。接續aggregate faults/IRQ、正式SoC/BSP/完整firmware與新top OOC/CDC/PNR，再準備有界實板驗證。原P3開檔額度0；新板卡/RF須當次授權。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261114T135750_31112841/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
