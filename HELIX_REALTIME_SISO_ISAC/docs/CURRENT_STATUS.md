# HELIX 目前狀態

更新：2026-11-14T09:13:07.755135+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `4d40d04a110fb64caae6b45971af5832e8f25811`。
Checkpoint：`20261114T091307_71f4d8a0`；source pins：677。

Exact4.900GHz/30kHz continuous SISO ISAC持續開發：HWE已接full legacy lifetime assembly且新scoped model timing通過；接續同次actual HRE/HDS/AXM與MMIO/IRQ/韌體

## 已完成的驗收門檻

- SD-FEC/P3 boundary保持；原P3開檔額度0、兩MAC aliases仍待離線追查。完整exact4.900GHz/30kHz continuous RF目標ACTIVE，現況不是部署／BOOT身份證明。
- 新legacy_lifetime_observed_assembly外層接HWE，原lifetime/core bytes保持；核raw offer、actual core handshake與local reset/valid，三raw reset會保留nonce/fault且不重新收養交易。
- 六full-wrapper案例：PS實收64bytes、3wire/FCS、兩個MAC event先於fakeIOC；停鐘UDP/RX/RF reset各在3words後fence；preoffer阻止DMA；postACK reset保留retired1/healthy歷史，後續fault。
- HDS/HWE共用model-time hook，24readbacks先於DMA，retire後ACK。C／A53 compiled inputs保持，無重編／舊15或舊CSR units重跑；RX DMA/cache fake、control request／AXM responses saved，actual HRE尚未接HDS。
- 新OOC14650LUT／16227FF／26BRAM／DSP0／黑盒0；scoped model44→0FAIL、WNS+1.292，Gray36／receiving105／CLR4／UDP2保持。HWE input/output/permit共300paths不cut，logic/cell properties不變。
- 29CDCwarnings／KEEP屬性critical保留、physical IO/clock/reset/PNR未qualified。兩outer FAILED為報表目錄／Tcl提早exit，Vivado皆0；保存原FAIL，另讀新reviewed DCP補HWE，不重做synth/policy或開原P3。
- Host110715/715／677source前後相同；1045registry終止、owned0。完整歷史prefix及80shared／6歷史／3protected／license／P3／native與14generated posthashes保持。
- Continuous RF video／真實camera-phone／相干fan RD未驗收；新板卡／部署／RF／接線0，BOOT/session UNKNOWN。正slack僅scoped model，Host715不是實板資格。

## 前五個 blockers

1. Full legacy lifetime/HWE已整合；HDS RX仍fake，control request／AXM responses仍saved。需接同次actual HRE→RX owner/HDS→actual AXM→HRT/MAC，不能以保存交易代替完整閉環。
2. Actual AXM/HWE MMIO map／peer／deferred IRQ含idle fault交付、CPU data-abort／stalled-MMIO及startup/main/linker未完成。event_attach_ready只表示lane/release readiness，完整CSR attestation仍必須。
3. Physical clocks/reset／IO／整板PNR、29CDCwarnings／KEEPcritical及兩P3 MACaliases待處理；新WNS+1.292只屬模型，未給實體同步或phase資格。
4. Production12TB長時容量／Host end-to-end25ms未qualified；舊Host141～689ms，file-IPC暫停model clocks與fake DMA／保存AXM不能代替實體期限、quiescence或持續RF。
5. Current BOOT/session UNKNOWN，continuous RF video／真實camera-phone／相干fan RD未驗收；上板／部署／RF／接線須當次明確授權。

## 下一個安全動作

接入本次full assembly的actual HRE output→RX owner/HDS，並以同次實際RTL AXM backend取代保存request／AXM responses，核同一交易到HRT/MAC/retire/ACK。再整合AXM/HWE MMIO decode／peer／deferred IRQ含idle fault、data-abort與startup/main/linker，接續整板PNR／長時容量／Host25ms。原P3開檔額度0；新板卡／部署／RF／接線仍須當次明確授權。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261114T091307_71f4d8a0/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
