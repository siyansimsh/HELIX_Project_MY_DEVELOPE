# HELIX 目前狀態

更新：2026-11-15T11:27:33.565983+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `94927a632672eb2baa53b6435253536cd395d0a0`。
Checkpoint：`20261115T112733_64931b3b`；source pins：941。

TGP1實際TX readback/seal已綁可重用TCC1組成：16cases/14banks、原28writes/53reads、Host1541105/source941通。接續TCC1 AXI frontend/Host backend/fullSDK continuous；新composition timing/physical/影片/RD待。

## 已完成的驗收門檻

- TGP1 TX digital profile綁定已接進可重用tx_profiled_owner，16情境/14banks通。Guard經原OFDM與UPS slaves四個successful write B、四次實際SEAL readback及settling後才供TCC1 profile_valid/version。
- 來源audit確認RX FCG1不是TX profile；沿同SDK005 recipe核對TX OFDM003890c8/00026b66、UPS TIMER0/BW1。Token00026b66003890c8是固定數位register內容，非BOOT/carrier/phase/generation身份。
- Vendor AXI converter與兩原VHDL slaves未改；當次28writes/53reads，全部UPS ARM字維持0，舊P3 key50330001被拒。錯值/partial strobe/early seal/讀回污染/SLVERR/暖reset/停RF/locked write等通，配置失效傳入同次已armed TCC1。
- 正常完成兩個短尺寸控制frame，保留completed prefix；fixture4/3/6 dimensions不是完整DSP。Component001與新product002的16cases/14bank bytes一致，後者實際執行可重用產品組成，沒有重標舊PASS。
- Host1541105/1105、product/Host source941一致；component939與初版focused940版本分開。Final audit3932pins/preHost1674pins、2506registry全terminal/owned0；shared80/protected3/六歷史descriptors/lic/BSP/原DCP與舊publication不變。
- 本輪RTL runs2、FFT/synthesis/板卡/RF/部署/原P3開檔各0。新profile composition尚無OOC/mappedCDC/timing，先前TCC1的+.014ns僅屬舊已驗版本，不能沿用；實體reset/clock/I-O/PNR資格仍待。
- 既有同SDK完整TX DSP有限兩框/數值、TCC1 reset26/35/16及LUTAR-1修正保持。SD-FEC checkout/P3 query003已成功，原P3額度0，兩MAC aliases/目前BOOT仍UNKNOWN。完整continuous/影片/RD仍ACTIVE。

## 前五個 blockers

1. TCC1仍是抽象CTRL command埠；需AXI frontend與Host backend的coherent staging/submit/frozen44word read/release、fresh context/cookie與durable barriers。TGP1只完成配置窗口與RF profile綁定。
2. 新profiled owner未與同SDK/HSC/MAC→原IFFT/CP/FIR完整continuous合流；需替換legacy ARM/owner、接實際credit/事件/交易ownership，多框同批numeric/cadence。25ms/長時throughput與RF_STOP未驗。
3. 新composition無OOC/mappedCDC/timing；舊+.014ns不能沿用。需正式clock/reset/I-O/PNR與實體reset pulse/recovery/removal/CDC資格，保留警告與原始timing。
4. SoC/base/reset/IRQ、BSP/完整firmware、DMA/cache/MMU/GIC未閉合；BOOT與兩MAC aliases UNKNOWN，沿保存query/.gen追查，原P3開檔額度0。
5. 完整TX/RX同批live閉環、真camera/phone、長時RF影片與相干Range-Doppler未驗；整合/physical gates後仍須當次明確授權的板卡/部署/RF/接線驗證。

## 下一個安全動作

以已驗TGP1/profiled owner為基礎，實作TCC1 AXI frontend與Host backend：完整request staging/submit、frozen44word read與matching release、fresh epoch/cookie/fault及durable barriers。接同次原slaves配置/TCC1控制，再fullSDK continuous與新composition OOC/CDC/timing；原P3額度0，無板卡/部署/RF。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261115T112733_64931b3b/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
