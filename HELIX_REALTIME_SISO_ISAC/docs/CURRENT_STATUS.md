# HELIX 目前狀態

更新：2026-11-15T03:31:29.081184+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `957ffb0ca7e27c4070da1901a28babcefe77b74d`。
Checkpoint：`20261115T033129_d6c6c494`；source pins：874。

Exact4.900GHz/30kHz continuous SISO ISAC：同HSC七bounded bulk faults與partial archive stop通；接續真DMA0/DDR/cache/loader/firmware/SoC，Live Video/RF/RD待驗。

## 已完成的驗收門檻

- Exact4.900GHz/30kHz continuous SISO ISAC仍ACTIVE；P3 query已通，原DCP額度0，current BOOT UNKNOWN，本輪無板卡/RF/部署。
- 既有Native32/A53 objects2、paced與原Host unpaced4032/16400完整FFT模型保持；本輪C/RTL/Host binaries及舊QA/runtime不改。
- 新增同HSC/fulltop七個bounded bulk faults：partial MAC RX reset、UDP停鐘早PS IRQ、RF停鐘reset、PS邏輯reset、post-MAC late USER、錯誤長度24、8192 prefix後modeled DMA ERROR。
- 先完成真正HRC與ACK16 RX2/TX2再arm bulk RX3；abort觀察RX5/TX6/HMS4，雙gates先閉、雙DMA stop一次/兩次穩定Halted(HDQ3)，loader從未begin、abort一次。
- 案例0–5 reserved保持0xa5；DMA error案例只留8192已驗證prefix，其餘8208維持0xa5。ENTER一次、無LEAVE/rearm/reclaim，completion prefix與PFS bank/warm nonce保持。
- UDP停鐘初次stop僅PS PFS/DMA CSR，恢復clock才讀bank。case6只有軟體gates/model DMA stop，PL IRQ/bank0且run1；late USER是force、PS reset不是CPU復原。
- 封存途中stop實際重現並修正：SOURCE可null/另pin PARTIAL、worker rc0/STOPPED_BY_REQUEST/no compiler。missed-window compile與selector exact pre/post轉移封存；enum/早poll兩FAILED保持。
- Host1391008/1008；874source/1890registry terminal/owned0；9XSim/7fault PASS/0新FFT data。舊shared80/history6/protected3/license/P3/BSP/qualified artifacts保持。

## 前五個 blockers

1. 真實DMA0 S2MM/MM2S IOC/cache/共享engine、reserved DDR/MMU/實際allocation與SDK transport尚未接同HSC；現有hdrx/hdtx_xaxidma backends待joint bind，模型不能證明實體DMA完成。
2. 七bounded fault cases已通，非所有phase/故障覆蓋；DMA1/LBM非阻塞loader、handler/trigger實體副作用及bounded abort待接。262144-byte/長時間burst仍未驗。
3. PBM1仍UDP-domain logical CSR；PS AXI converter/base/GIC/IRQ CDC、CPU stalled-MMIO abort、startup/main/linker/完整firmware未建立；HPM1既有25targets/SM M03保持，B0020000未配置。
4. 新fulltop未完成physical OOC/clock-reset-I/O/CDC/INIT/PNR/timing；長時multi-grid、physical25ms、fresh MATLAB CB/TB CRC/JPEG、真camera與相干RD未驗。
5. Current BOOT/session UNKNOWN，continuous RF video/camera-phone/fan RD未驗收；P3兩MAC aliases UNKNOWN、原DCP額度0。板卡/部署/RF/接線須當次明確授權。

## 下一個安全動作

接續audit既有hdrx_xaxidma_bind/hdtx_xaxidma_bind，將同一XAxiDma物件、RX8192/TX512、reserved DDR/cacheline與stop backend接入同一HSC。先用pinned BSP/API/register/cache模型及A53 objects/linker契約驗證，再接DMA1/LBM非阻塞loader與handler/trigger副作用；後續PS AXI/CDC/base/GIC/CPU abort/MMU/startup/main/linker/physical。原P3額度0，板卡/RF須當次授權。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261115T033129_d6c6c494/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
