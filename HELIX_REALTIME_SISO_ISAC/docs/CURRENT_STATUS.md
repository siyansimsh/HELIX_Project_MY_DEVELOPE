# HELIX 目前狀態

更新：2026-11-15T09:36:18.326296+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `f0a67da6d357ed4c0a62eb04d5a08a362b4b5a9c`。
Checkpoint：`20261115T093618_9e35210d`；source pins：924。

TCC1 RF-domain continuous owner已通35units/20frames、七保存模型variants與Host1491067/1067，source924；OOC mapping成功但4.069ns WNS−3.478ns，先優化timing，再接CDC/同SDK完整鏈。

## 已完成的驗收門檻

- Exact4.900GHz/30kHz SISO ISAC仍ACTIVE。新TCC1 RF-domain owner source924功能驗證已通，尚未接回同SDK完整DSP；4.069ns synthesis timing未通，不具實板資格。
- TCC1 units003通35cases，含單burst20個短尺寸frames跨16、partial占credit、同cycle完成/接收、fatal優先、cancel/reset與MAX64/epoch飽和；原P3 monitor與舊finite gate未放寬。
- Saved004七variants通：原DSP模型的24360grid/30944CP/247552連續DAC words及六種錯誤變異；只執行新owner，非新IFFT/CP/FIR/SDK或Saved RF。原019 FAILED保持。
- Fault sequence僅取第一個出錯stage；缺commit/CP LAST不增加qualified counters，額外DAC不啟動未admission框；同cycle fatal不釋出第三credit。早期PASS依原範圍保留。
- OOC001 blackboxes0、3094LUT/1063FF，實際INIT全0含epoch64bits；23initializer warnings保留。4.069ns WNS−3.478ns/739setup endpoints，尚未timing closure，無PNR/physical CDC資格。
- Host1491067/1067、source924前後一致；221份preHost封存、8015pins final audit通，所有追蹤程序terminal/owned0。新案例不含MATLAB/encoder/decoder/CRC或RF。
- 先前同SDK/HSC/MAC→原P3/IFFT/CP/FIR005有限兩框、同批numeric與Host148保持；80shared sources、3protected dirty、6歷史descriptors及原lic/DCP/BSP保持。
- SD-FEC checkout與P3 query003成功，兩MAC aliases及原舊context唯一根因UNKNOWN；P3開檔額度0、BOOT UNKNOWN。新board/RF/deployment各0。

## 前五個 blockers

1. TCC1 4.069ns OOC synthesis WNS−3.478ns、739個setup failing endpoints；最差completed_reg[4]/C→fault_sequence_reg[0]/R，data path7.430ns。先優化RF控制熱路徑，不能放寬clock或用false path隱藏。
2. TCC1僅RF-domain控制與輸出；coherent command/status CDC、stale snapshot、固定profile新版ARM與可審核register backend尚未接上，不能直接接非同步AXI bits。
3. 新owner未與同SDK/HSC/MAC→原IFFT/CP/FIR合流；需多框同批資料/數值與Host依actual credit送整grid。Ingress fence/cancel不是RF_STOP，25ms/長時throughput未驗。
4. SoC/base/reset/IRQ、BSP/完整firmware、DMA/cache/MMU/GIC、physical I/O/PNR/timing及BOOT身份未閉合。兩MAC aliases UNKNOWN、原DCP開檔額度0。
5. 完整TX/RX同批live閉環、真camera/phone、長時RF影片及相干Range-Doppler仍未驗；新板卡/部署/RF/接線須當次明確授權。

## 下一個安全動作

依tx_continuous_ooc_001/TIMING.rpt與924來源定位completed→fault_sequence熱路徑，優先將兩credit容量/合法stage判定移出64-bit全鏈運算或預計算，保留first-fault/qualified counters與35cases/七saved variants。用新root驗新版RTL及4.069ns OOC，不以false path/慢clock放寬；再補CDC與同SDK完整continuous。無P3重開、板卡、部署或RF。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261115T093618_9e35210d/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
