# HELIX 目前狀態

更新：2026-11-15T05:27:18.308319+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `0dba18b9ed34f54e9091e8f0359115407970ad63`。
Checkpoint：`20261115T052718_ba8b12ee`；source pins：902。

Exact4.900GHz/30kHz continuous SISO ISAC：同SDK/HSC/MAC/LBM的I/Q formatter三例已驗；接續完整grid/OFDM/upsample、SoC/firmware/physical，Live Video/RF/RD待驗。

## 已完成的驗收門檻

- Exact4.900GHz/30kHz continuous SISO ISAC仍ACTIVE；原P3額度0、BOOT UNKNOWN，未做板卡/MMIO/RF/部署。
- 固定來源契約：raw32byte為I7..I0,Q7..Q0的signed int16，SSR2輸出I0,I1,Q0,Q1；儲存容量與有效複數元素數分開，16byte raw tail不能冒充完整I/Q向量。
- Formatter十種長度/兩frame與九項設定/KEEP/cancel/reset負向通，未使用lanes置X、bubble/背壓穩定；單元001 marker錯誤與整合001 HRT封套比對錯誤保留FAILED。
- 同HSC/原SDK0/SDK1 C/fresh MAC/CSR/LBM/formatter三例PASS：4032bytes/1008elements、4032/1004、16416/4100；各兩frame共2016/2008/8200複數元素逐byte一致。
- 原HLL003逐段IOC僅在fresh RTL接受後注入，next命令待loader；每例3個same-run Ethernet FCS/ACK16/next reply通。raw prefetched prefix最多額外64bytes，不冒稱多個已完成frame。
- profile為loop-domain symbolic port，尚未接正式AXIL/firmware；原send-packet/timer、txBuildGrid/OFDM/upsample尚未整合，輸出不是已驗RF waveform。DMA/cache/IOC/GPIO/clock仍模型。
- Host1441047/1047、902source/2110registry terminal/owned0；舊共享80/歷史6/dirty3/license/P3/BSP/原IP/generated/舊QA保持。本輪新FFT/CBTB CRC/native compile/A53/IPgen/synth各0。

## 前五個 blockers

1. 候選I/Q formatter已接SDK/HSC/FIFO三例；下游txBuildGrid/OFDM_MOD/TxUpsample、send-packet/timer與完整grid/30k契約仍待。partial logical profile是否被下游支持UNKNOWN，實際switch runtime routing未確認。
2. profile目前僅loop-domain symbolic port，正式AXIL/CDC/ordinary handler、bounded實體GPIO backend/clock attestation、完整coordinator獨立poll DMA1 stop與PS AXI/GIC/IRQ/MMU/startup/main/firmware仍待。
3. 實體DMA0/1 IOC/cache/DDR allocation與clock/reset未驗；candidate/fulltop physical OOC/I-O/CDC/INIT/PNR/timing未閉合，B0020000未配置，HPM1 25targets/SM M03保持。
4. 長時burst/更多運行中fault phases、多grid/physical25ms/fresh MATLAB CB/TB CRC/JPEG、真camera與相干RD未驗；I/Q元素PASS不能推論DAC時間或相位。
5. Current BOOT/session UNKNOWN；continuous RF video/phone/fan RD未驗收。P3兩MACaliases UNKNOWN、原DCP重開額度0；新板卡/部署/RF/接線保留當次明確授權。

## 下一個安全動作

依NEXT_TX_SOURCE_INDEX展開pinned txBuildGrid子IP與OFDM_MOD/TxUpsample來源，核配置/TKEEP/TSTRB/TLAST/trigger/timer/normalization及30k/full-grid分母，再把canonical1008元素接下游作同SDK/HSC離線聯跑；partial profile不得直接當PHY有效。其後補GPIO/coordinator/SoC/firmware與physical CDC/clock-reset/PNR；原P3額度0，不上板/RF。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261115T052718_ba8b12ee/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
