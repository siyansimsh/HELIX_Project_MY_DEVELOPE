# HELIX 目前狀態

更新：2026-11-15T00:30:30.567293+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `3babd0d2af9c8d247eec00c36973ac04069b6ba1`。
Checkpoint：`20261115T003030_9fada641`；source pins：841。

Exact4.900GHz/30kHz continuous SISO ISAC：SSB分階段候選/原Hostloopback/Host957通；接續PS bulk mode與容量、同actor/firmware/SoC，Live Video/RF/RD待驗。

## 已完成的驗收門檻

- Exact4.900GHz/30kHz continuous SISO ISAC仍ACTIVE；SD-FEC/P3唯讀query已通、開檔額度0。本批板卡/RF/部署0，current BOOT UNKNOWN。
- 新增HSU分階段SSB候選：mode證明就緒才備ACK16，等精確life/RXticket/TXseq/ASCII4 DMA+MAC完成屏障後才收raw；8192分包/逐byte canonical核對後copy，全收齊才nonblocking loader。
- 18C覆蓋ACK前資料、內容/長度/身分/順序/缺包、deadline/clock/重入/cancel/backend失敗與READY。Loader完成並退出mode才放下一指令；無第二成功ACK，失敗buffer不清除/重用。
- 原Host streamer/cmd_manager/UDP函式body不改，只有獨立header加測試ports constructor；literal127.0.0.1收4032 canonical及16400 synthetic=[8192,8192,16]，SHA相同，下一readReg在loader READY後回覆。
- 已確認初始化缺口：4.900GHz/30kHz profile的SSB4032B超過PS127；原axis_fifo DEPTH512/KEEP8實際64beats/512B，改MAX_BYTES不足。容量結論為source推導，無RAM mapping測量。
- Mode/loader/ACK wire completion仍Host fakes；HSU與parser新增2A53 objects，未firmware/RTL/hfs整合。本輪新RTL/FFT/CRC/synth0；既有normal97440B/24FCS與UDP-stop scheduler收據不改。
- Native840/current841 sealed；native與一般回歸各2個原Hostclient，共4程序有input/binary/process/terminal/stdout。專屬ORIGINAL_HOST_QA在一般回歸前後SHA不變，原source/binary不覆寫。
- Host134957/957；1691registry terminal/owned0，含保留2舊weaker witness；shared80/歷史6/protected3/9既有binaries/license/P3/BSP/23posthash保持，無P3/板卡/RF/部署。

## 前五個 blockers

1. 原SSB初始化尚未整合：canonical4032B/Host每包8192，現PS admission/DMA上限127且RX FIFO DEPTH512/KEEP8僅64beats=512B。須排空/一次commit/readback的bulk mode、足夠frame FIFO與reserved RX allocation；只改MAX_BYTES不足。
2. HSU mode/loader回呼與ACK wire completion仍fixture，未接同actor hfs/HPR/HMS raw路由/retirement及DMA1/LBM完成與隔離；原SendPacketsDMA可timeout後仍success，不能直接用。其他handler/trigger ACK前後順序仍待。
3. 正常DMA/cache/device hooks仍Host fakes、stop backend Xil_IO仍指明示CSR模型。正式SoC/base/GIC/IRQ CDC、CPU abort/stalled-MMIO、DDR/MMU/cache/startup/main/linker/firmware仍缺；HPM1既有25targets/SM M03/ETH DMA clock保留。
4. 新完整top OOC/RAM/INIT/CDC/reset/PNR、長時多grid/physical25ms、同top fresh MATLAB CRC/JPEG/真實camera與相干RD未驗；SSB配置budget最多1s與25ms ACK gate分開，無timer freeze/物理時間資格。
5. Current BOOT/session UNKNOWN；continuous RF video/camera-phone/真實RF fan RD未驗收；P3兩MAC aliases UNKNOWN、原P3開檔額度0，B0020000未配置。板卡/部署/RF/接線須當次授權。

## 下一個安全動作

先補PS bulk mode：排空後一次commit/readback、按4032 canonical/8192 MSS擴充frame FIFO與reserved RX allocation，非bulk保持ASCII127；建立fresh RTL容量/模式切換/錯誤驗證。再接同actor hfs+HSU的ACK retirement/raw路由、DMA1/LBM非阻塞完成與隔離及受控handler/trigger順序，完成SoC/GIC/DDR/cache/firmware與newtop physical。原P3不再開檔；板卡/RF須當次授權。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261115T003030_9fada641/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
