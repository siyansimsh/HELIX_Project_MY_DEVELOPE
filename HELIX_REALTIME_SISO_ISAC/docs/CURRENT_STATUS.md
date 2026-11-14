# HELIX 目前狀態

更新：2026-11-15T04:28:33.561028+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `a14e54bda69b3bdb4c227b61cb51be28fbb7503d`。
Checkpoint：`20261115T042833_3adeb5fa`；source pins：888。

Exact4.900GHz/30kHz continuous SISO ISAC：DMA1/LBM非阻塞SDK loader與HSC Native18/A53通；接續fresh RTL LBM、SoC/firmware/physical，Live Video/RF/RD待驗。

## 已完成的驗收門檻

- Exact4.900GHz/30kHz continuous SISO ISAC仍ACTIVE；原P3額度0、BOOT UNKNOWN，無板卡/MMIO/RF/部署；既有fullFFT/SDK DMA0 freshRTL三例與七fault保持原資格。
- 新增production hll非阻塞DMA1/LBM loader，pinned B0010000/TX-only/256-bit/DRE1/14-bit BTT；pure init/read-only bind、exclusive CPU/DMA upload mapping，HSC直接呼叫C begin/poll/abort。
- Native18含18 invalid-init子案例；4032/16400/262144模型裝置接收bytes相同，SDK每段最多8192、262144共32段；flush全exclusive arena一次，每段IOC+IDLE才前進。
- 無sleep/Busy loop；RESET至少10us、最後IOC後至少1000us才開LOOP/START，absolute deadline不延長與雙poll budgets。GPIO callback/reentry/timeout/error不宣告成功。
- Abort先關GPIO再僅清DMA1 RS一次，不reset/清error/釋放buffer；兩次HALTED才isolated，unsafe CR不writeback。HSC已完成8192 prefix後取消，DMA0/1各stop，upload保持。
- 當前003 Native18與一A53 object/ET_REL partial閉合，001/002舊source PASS保留；003新增diagnostics不得alias driver。全Host1421038/1038，888source/2032registry terminal/owned0。
- GPIO/cache/device memory/clock/wire/PBM1/PFS仍模型；HCT init用saved tape，無freshRTL LBM/FIFO或完整firmware/physical資格；reference timeout後回成功是來源觀察，不是歷史RF根因。
- shared80/history6/protected3/license/P3/BSP及所有舊qualified SHA保持；本輪無新XSim/FFT/CRC/synth，下一fresh RTL DMA1/LBM。

## 前五個 blockers

1. HLL Native/HSC已通；fresh RTL DMA1/LBM KEEP/TLAST/GPIO sync/FIFO容量/load-to-loop/取消與bounded實體GPIO backend、clock attestation未驗。
2. 完整coordinator須在HSC DMA0停止後獨立poll DMA1 stop；ordinary handler仍stub。PS AXI converter/base/GIC/IRQ CDC/CPU stalled-MMIO abort/startup/main/完整firmware未建立，B0020000未配置。
3. 實體DMA0/1 IOC/cache/DDR/MMU allocation與clock/reset未驗；新fulltop physical OOC/I-O/CDC/INIT/PNR/timing未閉合，HPM1 25targets/SM M03保持。
4. 長時burst/更多fault phases、長時multi-grid/physical25ms/fresh MATLAB CB/TB CRC/JPEG、真camera與相干RD未驗。
5. Current BOOT/session UNKNOWN；continuous RF video/camera-phone/fan RD未驗收，P3兩MAC aliases UNKNOWN、DCP額度0；板卡/部署/RF/接線須當次明確授權。

## 下一個安全動作

以current003 loader/SDK binary與pinned reference LBM建fresh RTL聯跑，將SDK實際DMA1 source/BTT串成256-bit KEEP/TLAST，核對GPIO同步/FIFO接收/loaded-to-loop與8192 prefix後取消；與同HSC/DMA0及獨立DMA1 stop輪詢整合。再接bounded實體GPIO、PS AXI/CDC/base/GIC/CPU abort/MMU/startup/main/完整firmware及physical；不開P3、不操作板卡/RF。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261115T042833_3adeb5fa/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
