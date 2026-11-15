# HELIX 目前狀態

更新：2026-11-15T12:07:11.130012+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `85a20d60a876b2a91f7a947a52a3aa1c1f305a49`。
Checkpoint：`20261115T120711_77f5fd47`；source pins：948。

TCR1 AXI/Host backend已接原TX設定與TCC1：27instances、profile14/Host5banks、410實際Host交易，Host1551123/source948通。接續同SDK完整continuous與新composition timing，physical/影片/RD仍待。

## 已完成的驗收門檻

- TCR1 AXI frontend與Host callback backend接入原TGP1/TCC1：27instances=原16配置情境+10前端故障+1實際Host，profile14banks/Host5banks通。符號窗口未指定physical base。
- 實際Python Host經410 file/AXI交易完成configure/open/ARM/snapshot/END/final；原TX兩VHDL slaves總36writes/77reads=原矩陣28/53+Host4/12+cancel案例4/12，UPS舊ARM維持0。
- 每筆12word fresh staging、submit、frozen44word read及matching cookie release已驗；durable INFO/raw bank先保存再驗身份。錯誤保留prefix/first_error、最多一次ingress cancel，無重送/auto rearm/RF_STOP推論。
- 10前端故障案例含partial stage、保留opcode、64bit錯release/replay、零strobe、停CTRL暖reset、pending改寫、同edge壞read、停RF cancel及RFreset後歷史bank。Bus epoch2與仍凍結RFepoch1分開。
- Host1551123/1123、current product/Host source948一致，vh模板亦入source identity。初版focused14有1錯誤預期，修正版14通；兩編譯失敗保持FAILED，003/006/008 PASS與19banks byte一致；004因編譯成本中斷，STOPPED保留；005以5秒budget失敗/prefix24保留，007以10秒失敗/prefix44保留。
- 正常元件兩短框grid/CP/DAC=4/3/6；Host IPC每operation允許10秒，非production25ms。新TCR1 composition沒有OOC/mappedCDC/timing，舊TCC1+.014ns不沿用，未宣稱完整DSP/physical資格。
- 完整同SDK TX DSP有限兩框及TCC1 reset/LUTAR-1修正證據保持；新TCR1尚未與同SDK/HSC/MAC/IFFT/CP/FIR完整continuous合流，實體DMA/完整firmware/影片/RD待。
- SD-FEC checkout與原P3 query003已成功，原P3開檔額度0；目前BOOT/兩MAC aliases仍UNKNOWN。八次模型attempt中FFT/synthesis/板卡/RF/部署各0，目標仍ACTIVE。

## 前五個 blockers

1. 新TCR1/profiled TCC1需與同SDK/HSC/MAC→原IFFT/CP/FIR完整continuous合流；替換legacy ARM/owner，接實際credit/事件/交易ownership，多框同批numeric/cadence與長時throughput待。
2. Host backend目前經file IPC/AXI BFM驗元件；需接正式control transport/SoC window與既有supervisor，明確fresh context/nonce/stop/timeout ownership；10秒模擬budget不能授予25ms或RF_STOP。
3. 新composition無OOC/mappedCDC/timing；舊+.014ns不能沿用。需clock/reset/I-O/PNR及physical reset pulse/recovery/removal/CDC資格，保留警告與原始timing。
4. SoC/base/reset/IRQ、BSP/完整firmware、DMA/cache/MMU/GIC未閉合；BOOT與兩MAC aliases UNKNOWN，沿保存query/.gen追查，原P3開檔額度0。
5. 完整TX/RX同批live閉環、真camera/phone、長時RF影片及相干Range-Doppler未驗；整合/physical gates後仍須當次明確授權的板卡/部署/RF/接線驗證。

## 下一個安全動作

沿已保存同SDK005有限DSP來源，將TCR1/TGP1/TCC1接進同SDK/HSC/MAC→原IFFT/CP/FIR的完整continuous候選；先核對legacy ARM/owner替換、actual credit/事件及同批多框numeric/cadence，另接正式control transport/supervisor，再新composition OOC/CDC/timing。無板卡/RF/部署；原P3額度0。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261115T120711_77f5fd47/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
