# HELIX 目前狀態

更新：2026-11-14T08:35:20.084233+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `2836e63afdebe0e4d2827400214f51ac1ff6db25`。
Checkpoint：`20261114T083520_c796973b`；source pins：667。

Exact4.900GHz/30kHz continuous SISO ISAC持續開發：HDS已整合HRT commit/readback先於DMA與MAC event/retire/ACK；接續完整lifetime assembly、實體MMIO/IRQ及韌體

## 已完成的驗收門檻

- SD-FEC/P3 boundary與既有lifetime model WNS+2.633／0FAIL保持；原P3開檔額度0。兩MAC aliases、29warnings／KEEPcritical尚未結案。
- 新hds_attach_hwe先核idle nonce；HDS在96-byte commit／24次readback完成且期限有效後才執行TX cache prepare／MM2S start。Attached source禁止外部手動代填事件。
- HDS負責CSR poll→exact MAC event→HCT/TX退休→ACK→healthy count；同次三原MAC案例1成功／2expected faults，所有readback早於DMA，ACK時pending已清且healthy尚0。
- 新C的15既有fake-hook案例與Host故障注入通過：壞readback／BEGINlost／逾時／重入stop不啟動DMA；ACKlost已退休但healthy0、sticky fault／不重送；event先於IOC仍等待。
- 重編HDS／HWE source／MMIO／adapter四A53objects，84既有＋3 APIs＝87globals保留；126 live relocations closed，raw UND _sbrk/xil_printf無live引用，仍ET_REL非firmware。
- 本次原MAC／CSR／C同run；RX/MM2S/cache/supervisor clock fake、CSR model clock、AXM saved replay明示。完整lifetime assembly／共同實體clock／MMIO/IRQ／physical25ms未取得資格。
- Host109708/708、667source前後相同；1033registry終止、owned0。初次focused欄位位置KeyError保存，僅修Host evidence讀取處，未重跑C/RTL；舊14 CSR units未重跑。
- 完整exact4.900GHz/30kHz continuous RF video／真實camera-phone與相干感測目標ACTIVE；新板卡／部署／RF／接線0，BOOT/session UNKNOWN。

## 前五個 blockers

1. HDS前置順序已整合；observed CSR/MAC仍在component。下一步掛入完整lifetime／clock-reset assembly，核raw offer與實際handshake、各reset retained fault及新gate時序。
2. Actual AXM/HWE MMIO map／peer／deferred IRQ、CPU data-abort／stalled-MMIO與完整startup/main/linker未完成。CPU access返回不等於AXI RRESP/BRESP，軟體deadline不能中斷卡住的MMIO。
3. Physical clocks/reset／IO／整板PNR、29CDCwarnings／KEEPcritical與兩P3 MACaliases待處理；舊modelWNS不覆蓋新CSR／整板。
4. Production12TB長時容量／Host end-to-end25ms未qualified；舊Host141～689ms，fakeDMA／不同model clock hooks／保存AXI不能代替實體期限或quiescence。
5. 目前BOOT/session UNKNOWN；continuous RF video／真實camera-phone／相干fan RD未驗收；上板／部署／RF／接線需當次明確授權。

## 下一個安全動作

將observed CSR掛入完整lifetime／clock-reset assembly，核raw HRT offer／實際handshake、任一reset retained fault及新gate timing；再整合AXM/HWE MMIO map／peer／deferred IRQ、data-abort與startup/main/linker，接續整板PNR／長時容量與Host25ms。原P3不重開；無板卡／部署／RF／接線。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261114T083520_c796973b/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
