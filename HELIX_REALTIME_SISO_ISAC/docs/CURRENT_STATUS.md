# HELIX 目前狀態

更新：2026-11-14T07:26:01.224892+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `2df611a68bcc0caa46ffe6a8060b6727144b8a59`。
Checkpoint：`20261114T072601_00b06bd8`；source pins：649。

Exact4.900GHz/30kHz continuous SISO ISAC持續開發：RX/HCT/TX supervisor與A53 partial依賴已驗；接續真實MAC事件CSR、actual MMIO／IRQ與完整韌體／整板整合

## 已完成的驗收門檻

- P3唯讀boundary／SD-FEC與既有lifetime scoped timing保持：WNS+2.633／0FAIL；29warnings與KEEPcritical保留。原P3開檔額度0，兩MAC aliases待離線追查。
- 兩bounded cold profiles68wire／202callbacks／2writes保持；late reset-low0／FIFO busy45／admission47。無任意reset／physical資格。
- 新RX→原HCT/AXM→TX supervisor完成15個fake-hook C案例：完整96-byte回覆、IOC與MAC任意先後、error／cancel／deadline／late拒絕及failed pending一次退休。
- MM2S IOC不單獨credit HCT或釋放TX buffer；MAC事件須精確lifetime／sequence。CPU buffer／DMA bus ranges／HCT state重疊拒絕，錯誤後不reset／重送／reuse。
- 真實BSP MM2S與A53只讀counter backend已編；observed-RX起budget≤25000us，未聲稱Host／physical25ms。IRQ與真實MAC事件來源尚未接。
- A53沿用RXpartial11inputs，再加5objects／toolchain libs；最後4SHA保留＋1新supervisor，67public roots／98relocations／0liveundefined。raw unused UND2明示保留，仍ET_REL非firmware。
- Host107688/688／649source前後一致；992registry已終止（990完整identity＋2pinned parent waits）。Host106為補guard前版本，原FAIL／分析收據保留。
- 完整continuous RF影片與相干感測目標ACTIVE；本階段XSim／FFT／NRCRC／synthesis／DCP query／板卡／部署／RF各0。

## 前五個 blockers

1. 真實MAC完成／fault事件CSR尚未接；目前event由測試hook提供，需把HRT lifetime／sequence與實際MAC TERM／fault相連，不能只靠DMA IOC或附近timestamp。
2. Actual AXM MMIO／新CSR memory map／peer／deferred IRQ、完整startup/main/linker firmware與shared-DMA reset/quiescence待完成；sticky fault不證明硬體已停止。
3. Physical clock/reset／IO／PNR、29CDCwarnings／KEEPcritical與兩P3 MACaliases仍待處理；兩cold profiles不授予vendor reset最短週期或任意warm reset資格。
4. Production12TB長時容量／Host end-to-end25ms未qualified；現有Host141～689ms超目標，本supervisor僅observed-RX本地budget，file IPC clock暫停不是實體deadline證據。
5. 現在BOOT/session UNKNOWN；continuous RF video、真實camera／phone與相干fan RD未驗收，最終有界上板／RF／部署／接線需當次明確授權。

## 下一個安全動作

建立HRT lifetime／sequence與原MAC完成／fault相連的保存CSR及讀取backend，接actual AXM MMIO、新CSR/memory map/peer與deferred IRQ；再完成startup/main/linker firmware與整板clock/reset/IO/PNR、持續容量及Host25ms。沿用完成C/A53/RTL證據，不重開原P3；無板卡／部署／RF／接線。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261114T072601_00b06bd8/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
