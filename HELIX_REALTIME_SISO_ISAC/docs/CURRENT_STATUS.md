# HELIX 目前狀態

更新：2026-11-15T07:53:29.664533+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `2a286e511a5eecc609845d2b4e995a715952a48f`。
Checkpoint：`20261115T075329_6cf31bcf`；source pins：915。

TX72同SDK原handler/SM AXI/MAC兩完整grid ingress005與六個新版legacy contexts已通；Host1471060與source915已封存。接續同SDK完整P3/IFFT/CP/FIR，再補continuous owner/SoC/firmware/physical與RF影片/RD。

## 已完成的驗收門檻

- Exact4.900GHz/30kHz continuous SISO ISAC仍ACTIVE。完整TX DSP device model與同SDK/MAC ingress分別已驗，尚未合成同次完整DSP或取得physical/RF資格。
- SD-FEC checkout與P3 query003成功，TX inventory前後相同；兩MAC aliases仍UNKNOWN、P3開檔額度0。原lic/DCP/shared/history/BSP及protected dirty保持，BOOT UNKNOWN。
- tx_chain020兩不同grids24360words→OFDM30944words→P3 FIR/DAC247552words，fault0、status2222；57344 IFFT樣本RMS4.7237052e-05，其餘數值stage exact。
- tx72_native004的12 SDK/HSC＋9真實handler checks通過。原readReg/writeReg/triggerTX完整bodies未改，當次library/PID/inode/mappings已核對，非實板firmware。
- tx72_ingress005正式PASS：同SDK/HSC原handler操作SM AXI，24UDP分包形成兩不同完整grids共24360words逐byte相同，兩LAST正確、drop0；RX FFT輸入0、未接完整TX DSP。
- 實際SM讀回0000zzzZ已定位；isolated CDC candidate僅將reserved[15:2]定0，005真實讀回通。writeReg沿用原no-reply返回2，不製造回覆，原IP與所有失敗收據保持。
- 六個fresh current-source contexts全通：duplex/control/return/faults/assembly behavior＋OOC mapping。68wire/2matching completion、五fault/cancel、9fresh reset probes及blackbox0；CDC warnings保持、非physical。
- Host1471060/1060、source915前後一致、最終audit與registry owned0通。Host146六失敗、七個native/ingress失敗及兩個preflight stale pins保持，兩份preimages SHA/size exact。

## 前五個 blockers

1. 同SDK/HSC/MAC完整grid ingress與P3/IFFT/CP/FIR仍分別PASS，需接成同次完整TX DSP。主線為既定TX7.2x完整grid，不以HLS/PDSCH支線取代。
2. 無間隙continuous RTL owner與epoch/credit/CDC/fault尚未實作；兩credit僅Python可行性，tx_chain020框間cycle delta22410。長時burst/25ms/steady throughput未驗。
3. 正式profile AXIL/CDC/GPIO/coordinator、SoC/base/reset/IRQ、BSP/完整firmware與部署身份尚未閉合；model callbacks不是實體MMIO/cache/IOC。
4. Physical clock/reset/CDC/I-O/PNR/timing及DMA/cache/MMU/GIC未驗；新OOC僅模型mapping，警告保留。靜態組合不證明實際switch/currentBOOT路徑。
5. 真camera/phone、長時RF影片與相干Range-Doppler待驗。P3兩MAC aliases UNKNOWN、開檔額度0；新板卡/部署/RF/接線須當次明確授權。

## 下一個安全動作

完成白名單本機commit與恢復收據後，直接接同SDK/HSC/MAC→P3 admission/buffer→原IFFT/CP/FIR完整模型。核對原start/complete/status事件與4069ps時鐘，DAC運行時不可因RPC空檔停鐘；用新root、保留原P3 fault門檻。無P3重開、板卡/部署/RF。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261115T075329_6cf31bcf/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
