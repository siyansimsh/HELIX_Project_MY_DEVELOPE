# HELIX 目前狀態

更新：2026-11-14T23:26:47.213015+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `d33cf64013969fd0adc44dffbce6e62e22ddac60`。
Checkpoint：`20261114T232647_67aff802`；source pins：818。

Exact4.900GHz/30kHz continuous SISO ISAC：IRQ-first guard離線已通；接續quiescence/handler/SoC/firmware，Live Video/RF/RD待驗。

## 已完成的驗收門檻

- Exact4.900GHz/30kHz continuous SISO ISAC仍ACTIVE；SD-FEC/P3唯讀query已通，原P3開檔額度0。本批板卡/RF/部署0，current BOOT/session UNKNOWN。
- 新PFS1獨立PS-domain CSR/nonce/14word held bank接原fence；新top只新增PS埠與category15，原HMS/HPR/HDTX/HMW/HWE/HLE/RTL不改，retained actor binary未重編。
- Fresh UDP-stop case04證實IRQ1/bank0時C第一筆status後先HMS stop；PS clock持續讀CSR，UDP恢復後同guard收bank。Bank reads全在TX_FAULT/HMS_FAULT之後，不用bank補application完成數。
- 9fresh fault profiles通：pending HRT/ASCII、queued reply、UDP/RF/PS停鐘、reset、TERM可見與payload error。完成prefixHMS1/HPR1/MAC[1,0,0]保持，pending不退列；PS AXI reset非CPU復原資格。
- 正常PFS頂層同actor9回覆/HWE8/LWE1；同次81原VHDL FFT15360inputs/12180selected/97440B同tap、24FCS/owner8,4,12且C重疊。C model time採PS edge換算，非RF/wall time。
- 12RTL units/12C測試/1A53 object通；guard動態使用已封存HMS library。正常actor存活時兩library path/inode/SHA已核對。DMA/cache/device仍Host fakes、SM仍模型，無base/GIC/firmware link。
- Native001 strict-Werror compile FAIL及payload08_001固定16PS-edge FAIL保持；08_002 bounded1024內實測20edges通，未改RTL/C或重跑已通case。11full invocations=10PASS+1FAIL，只有normal0完整grid，餘輸入0。
- Host130完整892/892 PASS/current818；unit813/native815/full817與codegen兩版本分別sealed，1576registry terminal/owned0。Shared80/歷史6/protected3/6既有binaries/license/P3/BSP/23posthash不改。

## 前五個 blockers

1. 硬體DMA halt/quiescence與不確定buffer lifetime、受控原handler reply adapter仍缺；guard僅軟體stop/poison，不等於RF_STOP，現在DMA/cache/device仍Host fakes。
2. SoC control/fault/PFS/DMA/HWE/LWE CSR實體base allocation、正常IRQ CDC/PS GIC/deferred handler與CPU abort/stalled-MMIO未完成；保留HPM1既有25targets/SM M03及reference ETH DMA clock/reset，B0020000未配置。
3. 完整firmware/startup/main/linker/保留DDR/MMU/cache/IRQ尚缺；本階段只有新guard A53 object。新完整top OOC/RAM/INIT/CDC/reset/I-O/PNR未完成，原局部mapping不能升級。
4. 長時多grid/容量外/physical25ms/power-loss/實體CPU reset恢復、同top fresh MATLAB CRC/JPEG/真實camera與相干fan RD未驗；PS modelclock不是RF slow-time，partial frame無rollback保證。
5. Current BOOT/session UNKNOWN；continuous RF video/真實camera-phone與真實RF相干RD未驗收，P3兩MAC aliases仍UNKNOWN，原P3開檔額度0。新板卡/部署/RF/接線須當次明確授權。

## 下一個安全動作

接續受控原handler reply adapter與實際DMA halt/quiescence：先audit現有XAxiDma backend/status與原sendUDPcmd路徑，設計同actor受控回覆、失敗buffer隔離及quiescent證據，再做離線測試與A53/BSP整合。其後SoC/PFS base/GIC/CPU abort/保留DDR/cache/完整firmware與新top OOC/RAM/INIT/CDC/PNR。保留既有25targets/M03/clock，原P3不再開檔；板卡/RF須當次授權。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261114T232647_67aff802/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
