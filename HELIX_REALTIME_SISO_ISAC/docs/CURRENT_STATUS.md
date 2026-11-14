# HELIX 目前狀態

更新：2026-11-14T08:11:32.957711+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `ac85ae227a2950014ef0020ac3047695d4e4badb`。
Checkpoint：`20261114T081132_f3114e7f`；source pins：661。

Exact4.900GHz/30kHz continuous SISO ISAC持續開發：HRT v2 exact-packet CSR／原MAC／C事件已驗；接續真實TXprepare順序、完整lifetime assembly與MMIO／IRQ／韌體整合

## 已完成的驗收門檻

- SD-FEC/P3 boundary與既有lifetime model timing保持WNS+2.633／0FAIL；原P3開檔額度0，兩MACaliases待離線追查，29warnings／KEEPcritical保留。
- 新HWE CSR ABI v2先commit／readback全部96-byte HRT，逐raw beat完全相符才進原core；BIND／BEGIN前既有offer拒絕，不能只靠相同sequence認定同一回覆。
- 14 RTL units＋3原MAC component案例：1正常事件／2expected faults；背景TERM不credit HRT，同TERM fault不credit，payload一bit錯誤在第12beat前擋下、0wire／無假DMA IOC。
- 32word immutable bank綁nonce／expected／observed／generation與五階段counters；真實C snapshot consumer再交HDS退休。RX/MM2S/cache/clock仍fake，AXM target仍保存回應重播。
- 真實BSP event source／MMIO新增2個A53 objects；新partial104relocations／raw及liveundefined0，73既有globals＋11 APIs＝84保留，仍ET_REL非firmware／未CPU MMIO。
- 兩bounded cold profiles與先前RX/HCT/TX owner15案例保持；本階段無新FFT／NRCRC／synthesis／DCP query，不把新CSR當已PNR或physical資格。
- Host108697/697／661source前後一致；1016registry終止（1014完整identity＋2pinned parent waits）。001為歷史v1，002才是目前v2資格。
- 完整exact4.900GHz/30kHz continuous RF影片與相干感測目標ACTIVE；新板卡／部署／RF／接線0，BOOT/session UNKNOWN。

## 前五個 blockers

1. 目前新CSR接在component wrapper；還須把BEGIN/readback接入TXprepare且早於真實MM2S kick，owner loop接poll／HDS retire／ACK，並掛入完整lifetime assembly。
2. Actual AXM MMIO／newCSR memory map／peer／deferred IRQ、CPU data-abort／stalled-MMIO處理及完整startup/main/linker未完成；CPU access返回不等於觀察AXI RRESP/BRESP。
3. Physical clock/reset／IO／PNR、新CSR gate timing、29CDCwarnings／KEEPcritical與兩P3 MACaliases待處理；舊modelWNS不授予新wrapper或整板資格。
4. Production12TB長時容量／Host end-to-end25ms未qualified；舊Host141～689ms超目標，file-IPC clock與fake DMA／保存AXI不能代替實體deadline或quiescence。
5. 目前BOOT/session UNKNOWN，continuous RF video／真實camera-phone／相干fan RD未驗收；最終有界上板／部署／RF／接線需當次明確授權。

## 下一個安全動作

將v2 BEGIN/96byte readback放進TXprepare且早於真實MM2S kick，owner loop接CSR poll→HDS exact event/retire→ACK；把observed MAC掛入完整lifetime assembly，再接AXM/newCSR memory map／deferred IRQ與startup/main/linker。接續new-gate timing／整板PNR／持續容量及Host25ms；原P3不重開，無板卡／部署／RF／接線。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261114T081132_f3114e7f/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
