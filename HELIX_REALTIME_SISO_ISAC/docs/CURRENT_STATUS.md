# HELIX 目前狀態

更新：2026-11-15T04:59:08.420917+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `c12b81b8ec4e6415cad548704047e165108d1151`。
Checkpoint：`20261115T045908_a037865a`；source pins：895。

Exact4.900GHz/30kHz continuous SISO ISAC：同HSC/SDK0/1與fresh LBM raw stream四例通；接續sample generator/modulator、SoC/firmware/physical，Live Video/RF/RD待驗。

## 已完成的驗收門檻

- Exact4.900GHz/30kHz continuous SISO ISAC仍ACTIVE；原P3額度0、BOOT UNKNOWN，無板卡/MMIO/RF/部署；既有fullFFT/Native/HSC/SDK資格保持。
- 參考IP_REPO循環FIFO僅256words/8192bytes，不等於實際P3容量證據。獨立候選store8192words/262144bytes、CDC16words/bcast2，原14sources與23generated保持。
- 新load path READY/VALID使用相同同步LOAD/reset gate、raw輸出採同步START；reference DATA_MEM/mux/sync僅唯一名稱副本，沒有改原wrapper。LOAD0背壓檢查通。
- 同HSC/原SDK0與SDK1 C/真實fresh MAC/CSR/LBM：4032/16400/262144三例載入一致，兩次loop分別8064/32800/524288bytes一致，partial KEEP與分段TLAST保持。
- 三正常例RX4/6/35、TX3、HWE1/LWE2，next命令待loader；同次HRT/ACK16/next回覆與Ethernet FCS通，非CB/TB CRC。
- 取消例RTL接受9216、軟體IOC completed8192，第二段未冒稱完成；LOAD/LOOP/START0、無loop輸出，先關RX5/TX6/HMS4再DMA1 stop、獨立輪詢，upload bytes保持。
- 原C binaries保持/currentHLL003，DMA IOC/cache/device/GPIO transport仍模型；fulltop FFT input/selected0，raw256輸出未接完整sample generator/modulator，無實體/RF/時間資格。
- Host1431038/1038、895source/2075registry terminal/owned0；IP001/002與RTL001/002 FAILED保持，IP003與RTL003至006通。shared80/history6/protected3/license/P3/BSP/舊QA保持。

## 前五個 blockers

1. 候選raw256 LBM已驗四例；尚未接完整TX sample generator/modulator與PAYLOAD_L/rem/樣本排列契約，尤其partial KEEP不可直接宣告PHY格式正確；原P3容量未確認。
2. bounded實體GPIO backend/clock attestation、完整coordinator須獨立poll DMA1 stop；ordinary handler仍stub，PS AXI/base/GIC/IRQ CDC/CPU stalled-MMIO abort/startup/main/完整firmware未建立。
3. 實體DMA0/1 IOC/cache/DDR/MMU allocation與clock/reset未驗；candidate/fulltop physical OOC/I-O/CDC/INIT/PNR/timing未閉合，B0020000未配置、HPM1 25targets/SM M03保持。
4. 長時burst/更多fault phases、多grid/physical25ms/fresh MATLAB CB/TB CRC/JPEG、真camera與相干RD未驗；本輪新增FFT/CBTB CRC/A53/synth各0。
5. Current BOOT/session UNKNOWN；continuous RF video/camera-phone/fan RD未驗收，P3兩MAC aliases UNKNOWN、DCP額度0；板卡/部署/RF/接線須當次明確授權。

## 下一個安全動作

讀pinned TX_BLOCK_TOP_v2/TX_BLOCK_AXI_LITE，建立raw256到複數樣本、PAYLOAD_L/rem與KEEP/樣本排列契約，將candidate LBM接完整sample generator/modulator做同SDK/HSC離線聯跑；先canonical及partial profile，再做OOC/CDC/clock-reset/timing、bounded GPIO/coordinator stop、PS AXI/GIC/MMU/startup/main/firmware。保留原TX/P3，不上板/RF。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261115T045908_a037865a/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
