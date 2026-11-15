# HELIX 目前狀態

更新：2026-11-15T09:11:51.464940+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `0aa8a98fdc7b79213bea7e6f9e9e5172f9e4b3c0`。
Checkpoint：`20261115T091151_6d6598fa`；source pins：918。

同SDK/HSC/MAC→原P3/IFFT/CP/FIR005有限兩框與同批數值、Host1481060/1060已通，918來源在工作樹。接續階段封存/本機commit與無間隙continuous owner，SoC/firmware/實板仍待。

## 已完成的驗收門檻

- Exact4.900GHz/30kHz SISO ISAC仍ACTIVE；工作樹918來源的同SDK/HSC/MAC→原P3/IFFT/CP/FIR005有限兩框模型、同批數值與Host148已通。尚非continuous或實板資格。
- 完整005：24UDP→兩不同grids24360words→OFDM30944words→FIR/DAC247552words；兩LAST正確、drop0、原P3 qualified completion兩次，實際handler讀回1111/2222。
- 同次原handler20commands/12reads/10writes/1delay/36journal；SDK library的PID/start/inode/mappings核對一致。模型MMIO/cache/IOC不是已部署firmware。
- 同批57344 IFFT樣本相對RMS4.7237052e-05<0.001；其餘7個數值stage exact，無gain/phase/alignment fit。分析未重跑XSim/MATLAB/CRC。
- Host1481060/1060、source918前後一致、程序全部terminal/owned0；194份預先封存檔、80shared sources、3protected dirty與6歷史descriptors核對保持。
- 005每框內123776DAC words逐cycle連續；框間last→next-first相隔77700模型cycles，中間77699cycles無valid，因此不宣告gapless continuous。
- SD-FEC checkout與P3 query003成功，TX inventory前後相同；兩MAC aliases仍UNKNOWN，原始失敗唯一根因UNKNOWN，P3開檔額度0。BOOT UNKNOWN。
- 四個DSP FAILED roots保持；wrapper/RTL字元/模擬等待額度/prefix設定順序已修正。分析入口兩guard與0755修正另有review，完整DUT/actor/數值方法未變。

## 前五個 blockers

1. 無間隙continuous RTL owner尚未實作；目前admission等DAC idle、原monitor只允許一個未完成grid並要求框後idle。須補真實credit/nonce/epoch/序號/CDC與fault/cancel/reset，長時burst/25ms未驗。
2. 本階段source918與收據已核對，最終全面封存、白名單本機commit及commit後恢復收據尚待；Git HEAD0aa8a98fd僅前一階段，005完整DSP目前在工作樹。
3. 正式profile AXIL/CDC/GPIO/coordinator、SoC/base/reset/IRQ、BSP與完整firmware未閉合；模型callbacks及靜態primary路徑不能證明實板MMIO或switch/BOOT身份。
4. Physical clock/reset/CDC/I-O/PNR/timing與DMA/cache/MMU/GIC未驗；兩MAC aliases仍UNKNOWN，只能使用已保存query/.gen追查，原DCP開檔額度0。
5. 完整TX/RX同批live閉環、真camera/phone、長時RF影片及相干Range-Doppler尚未驗；新板卡/部署/RF/接線需當次明確授權，目前沒有新硬體操作。

## 下一個安全動作

先依CURRENT_STATUS_AUDIT_001完成同SDK完整DSP階段最終封存、白名單本機commit與恢復收據，再實作獨立continuous RTL owner，保留原P3 monitor與所有失敗結果。補真實credit/epoch/逐框CP與DAC完成/CDC/fault負向測試後，才以新root驗連續模型。無P3重開、板卡、部署或RF。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261115T091151_6d6598fa/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
