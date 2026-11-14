# HELIX 目前狀態

更新：2026-11-14T22:34:11.472194+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `2c1a924a592a3c5df755fa8f5dbaf40e0d2618e6`。
Checkpoint：`20261114T223411_e922239f`；source pins：808。

Exact4.900GHz/30kHz連續SISO ISAC持續開發：fresh單DMA/HPR/HMS/HDTX/HMW/FFT/MAC已通；接續mixed fault與quiescence、SoC/BSP/firmware/physical，Live Video/RF視覺化/相干RD仍待驗收

## 已完成的驗收門檻

- Exact4.900GHz/30kHz continuous SISO ISAC仍ACTIVE；SD-FEC/P3唯讀query已通，原P3開檔額度0。本批板卡/RF/部署0，current BOOT/session UNKNOWN。
- 新HMS/HMW共用actor接原HPR/HDTX/HWE/HLE：fresh頂層9回覆/同RX owner，HMS9/retired9/HPR9/HWE8/LWE1；原HDS、HPR、DMA owners、consumers與RTL不改。
- RX ticket/control sequence/global TX明確分開。Fresh control6/7/8對globalTX7/8/9；native五筆RX含無回覆命令，reply globalTX1/2/3/4，RX1/2/3/5。完成映射不依賴時間戳。
- RX READY後、HPR handler前建立最多25000us軟體期限；immutable HWE24word/LWE5word readback時TX仍FILL，再cache/start；DMA+同筆MAC完成後retire HPR/HDTX，再ACK。硬體quiescence未完成。
- 22native測試：19Host fake owner/fault/deadline/stop與3保存實際CSR元件重播；後者獨立tape clocks不冒充fresh timing。2A53 relocatable objects，未firmware link；ACK不確定保留retired且禁重試。
- Fresh同次81原VHDL FFT15360inputs/12180selected/97440B同tap、24FCS/owner8,4,12，C與FFT重疊；無保存request/AXI response/預建HRT驅動，DMA/cache/device/SM仍明示模型。
- 本階段1native build/1fresh fulltop/1完整model grid；新增mode的preflight縮排已於啟動前修正。保持reference DMA stream=UDP phy_tx_clk、AXI-Lite分開；無新IP/synth/CB-TB CRC/P3開檔。
- Host129完整875/875 PASS/current808；native805/full807分開sealed，1483registry terminal/owned0。Shared80/歷史6/protected3/5既有binaries/license/P3/BSP/23posthash不改。

## 前五個 blockers

1. 新mixed完整top仍待platform fault bank/IRQ/停鐘通知接同HMS stop與完整fault矩陣；受控原handler reply adapter、實際DMA halt/quiescence/buffer lifetime尚缺。目前DMA/cache/device仍Host fakes。
2. SoC control/fault/DMA/LWE CSR實體base allocation、正常IRQ CDC/PS GIC/deferred handler與CPU abort/stalled-MMIO未完成；保留HPM1既有25targets/SM M03與reference ETH DMA clock/reset/SmartConnect，B0020000未配置。
3. 完整firmware/startup/main/linker/保留DDR/MMU/cache/IRQ尚缺；新HMS/HMW只有2A53 objects。新完整top OOC/RAM/INIT/CDC/reset/I-O/PNR未完成，原局部mapping結果不能升級。
4. 長時多grid/容量外/physical25ms/power-loss、同top fresh MATLAB CRC/JPEG/真實camera與相干fan RD未驗；期限從observed RX READY計，modelclock在IPC間停，不代表wall-time/RF deadline，partial frame無rollback保證。
5. Current BOOT/session UNKNOWN；continuous RF video/真實camera-phone與真實RF相干RD未驗收，P3兩MAC aliases仍UNKNOWN，原P3開檔額度0。新板卡/部署/RF/接線須當次明確授權。

## 下一個安全動作

接續mixed完整頂層fault整合：唯讀核對platform_fault_fence的PS bank/IRQ契約，實作bounded fault-source adapter交同HMS actor停機，驗證pending HRT/legacy、停鐘、reset/protocol/timeout與完成prefix。並完成受控原handler reply adapter、實際DMA halt/quiescence，再SoC base/GIC/BSP/完整firmware及OOC/RAM/INIT/CDC/PNR。原P3不再開檔；板卡/RF須當次授權。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261114T223411_e922239f/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
