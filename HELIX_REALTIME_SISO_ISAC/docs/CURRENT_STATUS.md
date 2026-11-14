# HELIX 目前狀態

更新：2026-11-14T14:23:06.039047+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `52484566f7d60394aca375c60830654b09b0c2dc`。
Checkpoint：`20261114T142306_9e214a37`；source pins：749。

Exact4.900GHz/30kHz continuous SISO ISAC持續開發：完整legacy ARP/PS/SM與原C/fullFFT/RXR/單MAC正常同次模型已通；接續aggregate faults/reset matrix、SoC/BSP/firmware與physical整合

## 已完成的驗收門檻

- Exact4.900GHz/30kHz continuous SISO ISAC目標ACTIVE；SD-FEC/P3唯讀query已通，原P3開檔額度0。本批板卡/RF/部署0，current BOOT/session UNKNOWN。
- 新增stream-only legacy組合沿用原ARP/IP/UDP、PS四byte serializer與完整SM；接入原fullFFT/PS/RXR core，原core RTL未改，沒有第二個MAC或TERM owner。
- 同次8fresh HRC→actual MAC/HRE→原C/HDS/AXM/HWE→C產生HRT→同MAC TERM；11437PS callbacks/11463IPC/137targets=129direct同C backend＋8HRC。C source24word readback/ACK owner先後順序保持。
- Fresh PS UDP實收readReg0x5 bytes送原C parser，Host stub讀值cafe0005四bytes由同MAC回覆；另ARP1、RF10001 HRC1 prefix upload32words與SM return32words/2packets均逐byte核對。SM AXI是UDP-domain BFM，非formal map。
- 完整FFT81VHDL，15360新arithmetic inputs/12180selected words/97440B同tap；24wire/FCS=HRT8/legacy4(ARP1/PS1/SM2)/RXR12。STOP只計12、HWE退休8。Legacy完成時inputs457/selected0，C job6/7與後續FFT/RXR重疊。
- 三raw reset沿用原lifetime guard，新legacy使用registered launch＋UDP/RF two-edge release；cold normal已跑。新wrapper warm/stopped-clock/fault matrix、aggregate legacy fault/IRQ與OOC/CDC/PNR未qualified。
- Host122800/800 PASS/current749source，native執行748分開sealed。1202registry terminal/owned0。80shared/6歷史/3protected/license/P3/三種binary/BSP/23posthash保持；無新C/A53/IP/synth/CRC/RF。
- Legacy001準備順序、002/003宣告compile失敗均未進XSim/C/FFT且原收據保留。Audit001基準綁可變pointer，已用相同SHA的immutable generation核對，無model重跑；原C/fakeDMA與physical firmware仍分開。

## 前五個 blockers

1. 新legacy wrapper的warm-reset/stopped-clock/fault matrix及aggregate legacy faults/IRQ尚未整合驗收；需要保留HRT/RXR owner完成prefix，避免reset把partial當完成或把同TERM重複計數。
2. 新full legacy/FFT top尚無OOC資源/mapped INIT/CDC/reset/I-O/PNR；正式SoC BD/base/USER政策/SM AXI CDC與physical clocks/reset未綁定，P3兩MAC aliases待離線追查。舊PS-only timing不可套用。
3. RealBSP DMA/cache/MMIO、PS IRQ/GIC/deferred handler、CPU abort/stalled-MMIO、persistent static buffers與startup/main/linker未完成；目前C library/fake DMA及PS device stub、SM BFM不是target firmware。
4. 新top僅正常一grid/8HRC/一PS/32word SM雙向；完整native fault matrix/長時多grid/12TB容量外/Host25ms/power-loss recovery及同top fresh MATLAB CRC/JPEG/真實camera未驗收。
5. Current BOOT/session UNKNOWN；continuous RF video/真實camera-phone/相干fan RD未驗收。新板卡/部署/RF/接線須當次明確授權；原P3開檔額度0。

## 下一個安全動作

先整合新legacy wrapper的aggregate fault/IRQ與cold/warm/stopped-clock reset矩陣，保留三路owner已完成prefix及未完成交易身份；接續正式SoC BD/SM AXI CDC、BSP/完整firmware與新top OOC/mapped INIT/CDC/PNR，再準備有界實板驗證。原P3開檔額度0；新板卡/RF須當次授權。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261114T142306_9e214a37/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
