# HELIX 目前狀態

更新：2026-11-14T16:10:17.396453+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `237306d471d1657049de8fac1f2aa7bf94f14d33`。
Checkpoint：`20261114T161017_51e9d753`；source pins：776。

Exact4.900GHz/30kHz continuous SISO ISAC持續開發：整包admission與單RX HRE/ASCII C分派已通；接續PL單DMA合流/回覆路由/CDC、正式SoC/BSP supervisor、firmware與physical整合

## 已完成的驗收門檻

- Exact4.900GHz/30kHz continuous SISO ISAC目標ACTIVE；SD-FEC/P3唯讀query已通，原P3開檔額度0。本批板卡/RF/部署0，current BOOT/session UNKNOWN。
- 前階段整包admission16units/6fulltop與新FFT97440B/25FCS/prefix8,5,12證據保持，不重跑；bad PS/SM/RF handshakes0。這不是realBSP或continuous RF資格。
- 新ps_rx_dispatch在同一hdrx_owner/lifetime消費HRE與ASCII實收bytes；正向5transfers19/96/127/15/96→reply4/96/4/0/4，HRE序號1不被ASCII消耗，96byte ASCII不冒作HRE。
- 目前12個C情境通過：截短ASCII7/HRE95即使tail仍完整也拒絕，錯HRE不fallback；ASCII callback在HDRX_LEASED，獨立reply lease綁transfer/kind/sequence，未完成不能arm/init。
- Wrong/failed reply或stop使pending HCT失敗一次、無成功額度；callback取消/重入/非法回覆不發布bytes。原readReg/writeReg bodies配Host device/DMA/cache fakes；MAC完成是constructed，非新wire/RF證據。
- A53新增dispatcher/parser2objects＋保留11個真實XAxiDma/cache/HCT objects，partial ELF共13；仍有9個undefined symbols，無startup/main/linker/DDR綁定，非firmware。Native10與目前Host12 tests identities分開。
- Actual RTL仍分開HRE/ASCII輸出及HRT/4byte回覆入口；PL單S2MM合流、MM2S回覆路由與CDC/lifetime仍待完成。Reference HPM1/25targets與SM M03/B000A000保持，B0020000未allocation。
- Host126完整830/830 PASS/current776；1383registry terminal/owned0。Shared80/歷史6/protected3/license/P3/三binary/BSP/23posthash保持；001preflight/002link FAIL保留，新XSim/FFT/synth/CRC/RF0。

## 前五個 blockers

1. 正式SoC仍須把UDP-domain HRE/ASCII兩輸出合到同一S2MM，將MM2S HRT/4byte回覆正確分流並接CDC/lifetime；原sendUDPcmd→send繞過owner，需改為受控capture adapter，不能保留雙重DMA使用者。
2. 新C owner尚未接HDS deadline/wire completion/fault supervisor與PS GIC。Real DMA quiescence/cache/MMU、半包abort/CPU stalled-MMIO與正式control/fault/protocol CSR/base allocation未完成；保留HPM1既有25targets/M03。
3. A53只有13object partial ELF，尚缺XAxiDma_BdRingStart與8個libc symbols、完整BSP libraries/startup/main/linker/保留DDR與handlers整合；新top OOC/RAM mapping/INIT/CDC/reset/I-O/PNR未完成。
4. 完整protocol fault producers/active-grid/timeout、長時多grid/容量外/25ms/power-loss及同top fresh MATLAB CRC/JPEG/真實camera未驗；新dispatcher MAC完成只用constructed通知，沒有physical RF_STOP資格。
5. Current BOOT/session UNKNOWN；continuous RF video/真實camera-phone/相干fan RD未驗收；P3兩MAC aliases仍UNKNOWN、原P3開檔額度0。新板卡/部署/RF/接線須當次明確授權。

## 下一個安全動作

完成正式PS DMA路徑：UDP-domain HRE/ASCII整包合流到單S2MM，MM2S的HRT/4byte回覆分流與PS↔UDP CDC/lifetime；將單RX C owner接bounded HDS/wire/fault supervisor與原handler受控reply adapter。再補SoC CSR/GIC/保留DDR/完整firmware與newtop OOC/CDC/PNR，保留HPM1既有25targets/M03；原P3不再開檔，板卡/RF須當次授權。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261114T161017_51e9d753/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
