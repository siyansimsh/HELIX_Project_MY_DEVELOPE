# HELIX 目前狀態

更新：2026-11-14T04:44:17.635091+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `27527d51dad35ac86470010dde208da3adf9adb4`。
Checkpoint：`20261114T044417_29a14d7c`；source pins：606。

Exact4.900GHz/30kHz continuous SISO ISAC：canonical assembly兩cold profiles及MAC/C閉環已驗收，接續RX/RF reset lifetime fence與實際firmware整合

## 已完成的驗收門檻

- P3及舊FFT/FCG1/RXR1/MAC/SM證據保持；canonical top逐bytes同原OOC11148LUT/13368FF/26BRAM/0黑盒，DSP/CPU/PHY外部；P3開檔額度0。
- 新canonical top兩cold profiles/正常與RXqueuefault同次68wire/FCS，202新callbacks/2原VHDL writes；2matching digitalTERM後C清pending至fault0/pending0/seq2。
- 兩批各1553upload/113constructed return、0hidden captures；6PS/58SM/2HRT/2ARP source/checksum/owner核，queuefault後兩PS及wire replies可續。
- Cold release RF16→RX24→UDP64及UDP16→RX24→RF32通過；HRE/PS READY改negedge鎖定解fixture排程race，canonical top/coreC/RTL不改。
- FAILED001只有2HREwords/一PS事件/26bootstraprequests，無HRT/完整nativeQA，原VHDL finalcounter不可用；002七commands0/PASS，原失敗不改。
- FAILED001內三completed reset probes/9FCSframes沿用不重跑，與新002 C run分開。RX/RFreset後ownerfault0，UDPreset則fault1/fence；lifetime gap未關閉。
- 新top naturalMACstall皆0，不宣稱背壓/持續容量；原OOC setup41/WNS-.327、29CDCwarnings及KEEP屬性critical仍未修正。
- Host099636/636、606source前後一致；867global terminal/owned0，shared/歷史/protected/P3/license保持。2新XSim(1主路徑FAIL)、0新synthesis/FFT/CRC/板卡/RF。

## 前五個 blockers

1. RX/RF domain reset缺retained lifetime fault/通知：模型RXreset中斷一HRC而無HRE或fault；RFreset後自動恢復。需新增session失效/fence並交C owner，不能當RF_STOP。
2. Model setup41/WNS-.327、29CDCwarnings與KEEP屬性critical待處理；SMscoped rules未移植到新hierarchy，MAC RX同步器/CE crossing及actualclock/reset/IO/PNR未qualified。
3. Actual DMA/firmware length、BSP/MMIO/cache/IRQ/buffer ownership/peer/fault delivery仍未綁，原recv只回status；Vitiscompiler/AXIDMA多版本/歷史XSA僅可用輸入，peer仍TEST-NET。
4. 長時段持續容量、Production12TB/25ms及RF_STOP未qualified；新兩case無MACstall，既有Host141～689ms超25ms，C-only cancel不等於TX撤回/全域legacy取消。
5. 目前BOOT/session UNKNOWN；P3兩MAC aliases未unique；continuous RF video/visualization/相干fan RD未驗收，實板/RF須當次授權。

## 下一個安全動作

為RX/RF domain reset新增retained lifetime fault/fence並接C owner通知，避免原session在reset後自動恢復；新有界fixture核已提交TX/late completion記帳及各clock/reset情境。再逐endpoint處理CDC/時序/KEEP警告及XSA/Vitis/BSP的實收長度/IRQ/cache/ownership/peer。保留已完成68wire與3resetprobes，不重跑舊XSim/FFT/CRC、不重開P3；無板卡/部署/RF操作。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261114T044417_29a14d7c/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
