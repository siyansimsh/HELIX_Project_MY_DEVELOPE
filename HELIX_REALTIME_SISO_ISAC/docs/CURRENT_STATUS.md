# HELIX 目前狀態

更新：2026-11-15T09:54:39.592888+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `bf31efc4cd592be3e1bc0b62458fe3663afdae77`。
Checkpoint：`20261115T095439_0133c600`；source pins：924。

TCC1小容量ledger版通35units/七saved variants、31-port新舊lockstep、Host1501068；同4.069ns OOC WNS+0.307ns。接續coherent command/status CDC與同SDK完整continuous，physical/影片/RD仍待。

## 已完成的驗收門檻

- Exact4.900GHz/30kHz SISO ISAC仍ACTIVE。TCC1小容量stage ledger保留完整64-bit身份與原契約，已通新功能/lockstep及4.069ns OOC synthesis timing；未接coherent CDC或同SDK完整continuous。
- 同part/tool/license/4.069ns，OOC002 WNS由−3.478改善為+0.307ns，setup failing endpoints739→0、path7.430→3.645ns/45→13levels、LUT3094→1139；無慢clock或false path。
- units00435cases與saved005七variants通；短尺寸單burst20frames，完整長度保存DSP模型含24360grid/30944CP/247552DAC words。原P3 monitor與019 FAILED保持。
- 新舊31ports lockstep：units002644edges、saved001724899edges一致，含first fault/aborted context/credit與事件pulses；MAX64/epoch forces雙DUT同步、不跳情境。不是universal formal proof。
- Host1501068/1068、source924前後一致，6791pins final audit與165份preHost封存通，追蹤程序全terminal/owned0；新OOC1074FF實際INIT全0，warnings保留。
- 先前TCC1與同SDK/HSC/MAC→原P3/IFFT/CP/FIR005有限兩框/同批numeric保持；三份舊current publication有逐byte相同preimages，原receipts/history/shared80/protected3/六歷史descriptors不變。
- Lockstep fixture001因instance早於reg declarations compile FAILED、0simulation保持；僅修生成插入位置，已通units004 DUT未改。新案例無MATLAB/encoder/decoder/CRC、板卡或RF。
- SD-FEC checkout與P3 query003成功；兩MAC aliases與舊context唯一根因UNKNOWN，P3開檔額度0、BOOT UNKNOWN。OOC未做PNR/I-O/full platform timing或physical CDC。

## 前五個 blockers

1. TCC1的coherent command/status CDC、frozen status與stale snapshot/epoch處理尚未接上。現有arm/end/cancel控制埠屬RF domain，不能直接接非同步AXI bits；先核對可重用snapshot/command實作及完整fault/aborted欄位。
2. 新owner未與同SDK/HSC/MAC→原IFFT/CP/FIR合流；需固定profile新版ARM/backend、Host依actual credit送整grid、多框同批資料/數值。Ingress fence/cancel不是RF_STOP，25ms/長時throughput未驗。
3. SoC/base/reset/IRQ、BSP/完整firmware與DMA/cache/MMU/GIC尚未閉合；模型register map不等於實板MMIO，當前BOOT身份UNKNOWN。
4. 本RF core僅4.069ns OOC synthesis timing通，PNR/實際clock/reset/CDC/I-O及整板timing未驗。兩MAC aliases UNKNOWN，只能沿保存query/.gen追查，原DCP開檔額度0。
5. 完整TX/RX同批live閉環、真camera/phone、長時RF影片與相干Range-Doppler未驗；新板卡/部署/RF/接線須當次明確授權。

## 下一個安全動作

核對已qualified TCC1控制/狀態埠與既有snapshot/command CDC來源，實作coherent request/ACK及frozen bank，完整保留nonce/epoch/各stage64-bit counters/fault與aborted context；驗停鐘、reset、stale cookie/epoch、cancel，不把ACK當RF_STOP。再補固定profile ARM/backend與同SDK完整continuous，新root、保留原收據。無P3重開/板卡/部署/RF。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261115T095439_0133c600/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
