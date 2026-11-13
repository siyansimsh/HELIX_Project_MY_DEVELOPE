# HELIX 目前狀態

更新：2026-11-14T06:56:52.784978+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `47fee9560c991a7224a64d58f29e122f013eaa49`。
Checkpoint：`20261114T065652_42c7ceee`；source pins：639。

Exact4.900GHz/30kHz continuous SISO ISAC持續開發：cold profiles與DMA RX owner已驗，接續完整韌體／actual MMIO與TX/IRQ/lifetime整合；physical/RF待當次授權

## 已完成的驗收門檻

- P3唯讀boundary／SD-FEC checkout保持；原P3開檔額度0，兩MAC aliases待保存TSV／source／.gen離線追查。
- 既有lifetime CDC限定model維持44FAIL→0／WNS+2.633ns；29warnings與KEEPcritical保留，無physical／PNR資格。
- 兩個新cold-clock profiles完成68wire/FCS／202callbacks／2原VHDLwrites；各1553upload／113return words exact，core／guard bytes不改。
- Late RF啟鐘：SM reset-low0、FIFO busy45、first admission47；啟鐘前2upload accepted但FIFO queued0。只支持兩有界INIT／busy模型，不稱已觀察reset pulse。
- 新DMA RX owner／HCT入口9/9 fake-hook C checks；512容量實收96可解析，95加舊尾端拒絕且零AXM I/O，fault禁止重用。
- 真實BSP A53 partial link11objects＝本階段前綴4SHA保留＋1新GNU11 cache＋6歷史C core；vendor DMA/cache已定義，尚缺BdRingStart／libc／startup／main／linker與supervisor。
- Host105完整671/671／639source前後一致；960registry已終止，其中2筆由pinned parent wait證明、無捏造start identity；原FAIL／UNKNOWN收據保留。
- 無新FFT／NRCRC／synthesis／原P3open／板卡／部署／RF；完整continuous影片與相干感測目標維持ACTIVE。

## 前五個 blockers

1. 尚非完整firmware：補BdRingStart／libc及startup／main／linker、actual AXM MMIO／newCSR／peer／memory map；目前只有A53 relocatable partial ELF。
2. 實際TX owner／IRQ／timeout-fault supervisor／shared-DMA reset與硬體quiescence未接；RX sticky fault保留buffer，軟體lifetime不能辨別無tag的舊hardware IOC。
3. Physical clock/reset／IO／PNR、29CDCwarnings／KEEPcritical、兩P3 MACaliases仍待處理；兩cold profiles不涵蓋vendor reset最短週期／任意停鐘與warm recovery。
4. 長時段持續容量／production12TB與25ms未qualified；既有Host141～689ms超目標，file IPC暫停clock的fixture不能證明實體deadline。
5. 目前BOOT/session UNKNOWN；continuous RF video、真實camera／phone與相干fan RD未驗收，最終有界實板／RF需當次明確授權。

## 下一個安全動作

沿用已完成cold／native／A53前綴，補vendor BdRingStart與libc、startup/main/linker的完整韌體候選，接actual AXM MMIO、新CSR/memory map/peer與TX buffer owner／timeout-fault supervisor／IRQ；接續整板clock/reset/IO/PNR與持續25ms容量。原P3不重開，無部署／板卡／RF／接線。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261114T065652_42c7ceee/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
