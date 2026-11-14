# HELIX 目前狀態

更新：2026-11-15T07:01:21.677484+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `192ebc53ee17d66e1311a9d7ec54fbcdff029457`。
Checkpoint：`20261115T070121_3afdd218`；source pins：908。

Exact4.900GHz/30kHz continuous SISO ISAC：兩slot TX grid→原IFFT/CP→P3 FIR的完整離線數值鏈已通；接續同次SDK/HSC/MAC TX合流與SoC/firmware/physical，RF影片/RD待驗。

## 已完成的驗收門檻

- Exact4.900GHz/30kHz continuous SISO ISAC仍ACTIVE；本階段是獨立DMA/config TX device models，未接同次SDK/HSC/MAC，不是physical/RF資格。
- SD-FEC checkout與P3 query003成功；兩MAC aliases仍UNKNOWN、P3重開額度0。原lic/DCP/shared/history/BSP與protected dirty保持，BOOT UNKNOWN。
- 固定profile frontend009兩不同canonical grids、018不同synthetic tails/unused X均2frames exact；7項格式/取消測試通。016只證明PDSCH admission前Tcl正常stop，不作data-active/RF stop證據。
- 完整020正式PASS：同saved run兩不同grids24360words、原IFFT/CP輸出30944words、actual-final P3 FIR/DAC247552words，P3 status2222、fault0；無inter-slot reset。
- Saved數值分析：57344個IFFT樣本相對RMS 4.7237052e-05（門檻0.001）；bin placement、shift7、CP、FIFO、FIR193tap interpolation8整數卷積、DAC low16/cast全exact，無gain/phase/alignment fit。
- DAC model框間有效word cycle delta=22410；各框cycle histogram與獨立LAST/trigger事件保存在TX_MODEL_CADENCE_001。模型4069ps週期不授予實板時鐘/RF continuous資格。
- 本階段Host1451047/1047與來源908全審核通，8FAILED/2STOPPED roots與prefix analyzer geometry失敗保持；無新IP生成/synthesis/native/A53/板卡/RF/部署。

## 前五個 blockers

1. 完整TX數位鏈仍是standalone testbench DMA/config。下一步優先既定SPLIT7.2x完整grid→P3 buffer，與同次SDK/HSC/MAC合流；HLS/PDSCH候選支線不取代既定主線。
2. 固定145RB/QPSK frontend依profile_bound模型attestation；正式AXIL讀回/CDC/GPIO/coordinator、SoC/base/reset/IRQ與BSP/完整firmware未閉合。
3. Physical clock/reset/CDC/I-O/PNR/timing、DMA/cache/MMU/GIC未驗；HLS→buffer新靜態組合不證明實際switch/currentBOOT路徑。
4. 無間隙continuous RTL owner與其epoch/credit/CDC/fault尚未實作；目前兩credit僅Python可行性證據。長時burst/physical25ms、真camera/phone、RF影片與相干Range-Doppler未驗收。
5. P3兩MAC aliases仍UNKNOWN、DCP額度0；新板卡/部署/RF/接線保留當次明確授權。原HLS內部唯一根因UNKNOWN，本階段不作歷史RF根因結論。

## 下一個安全動作

保存白名單本機commit與恢復收據，接續同次SDK/HSC/MAC TX模型整合。優先既定SPLIT7.2x完整grid→P3 buffer→原IFFT/CP/FIR，先核對mount與實際routing/ownership；HLS/PDSCH為獨立候選支線。以新root驗證同次資料身份；不重跑既有PASS或P3 DCP，無板卡/RF。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261115T070121_3afdd218/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
