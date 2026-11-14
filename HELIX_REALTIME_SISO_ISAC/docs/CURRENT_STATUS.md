# HELIX 目前狀態

更新：2026-11-14T14:51:05.096847+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `0d3168acc5908d973edf60918713c8d13a0e00ba`。
Checkpoint：`20261114T145105_1d2c89c0`；source pins：756。

Exact4.900GHz/30kHz continuous SISO ISAC持續開發：完整legacy/原C/fullFFT/單MAC加入platform fault IRQ/bank與有界停止矩陣；接續完整fault matrix、正式SoC/BSP/firmware與physical整合

## 已完成的驗收門檻

- Exact4.900GHz/30kHz continuous SISO ISAC目標ACTIVE；SD-FEC/P3唯讀query已通，原P3開檔額度0。本批板卡/RF/部署0，current BOOT/session UNKNOWN。
- 新增ps_fault_data_mac_island包住原完整legacy/FFT/PS/RXR/單MAC，舊core RTL不改。UDP/RF/PS sticky fault categories與三raw reset接入registered fence；PS IRQ與一次性448bit post-fence bank分開就緒。
- 10guard units通過UDP/RF/PS類別、三raw resets、停UDP/RF/PS、晚啟RF two-edge release、bank不可重寫與reset不可rearm。Unit001缺glbl的elab失敗、初次未登記entry拒絕均保留，未進FFT。
- 7獨立full-top lifetimes涵蓋partial HRT、queued HRT、可見TERM、停UDP/RF/PS；共14筆正常C completed＋7筆pending HRT失敗一次。IRQ/bank經fileIPC交原C actor hds_stop，無新PS callbacks，late success與rearm拒絕。
- C/HCT fault1/pending0、failed_pending1；HWE source仍fault1/pending1/retired保留，不能宣稱清空。HDS_CANCEL是原API停止原因，hardware first categories另存且非root-cause排序。Bank是PS-domain sideband，非physical CSR/GIC。
- 新top case0同次正常prefix仍8fresh HRC/C/HRT、完整81VHDL FFT/15360inputs/12180selected/97440B同tap、24FCS owner8,4,12；legacy ARP1/PS1/SM2雙向32words。第9筆1beat後reset不加成功。normal_review是同次prefix，非另一次FFT。
- Case2/3 enqueued2/completed1，TERM可見也不授予pending成功；停UDP時IRQ先到、bank等UDP恢復。7pending backend tags與實際TARGET逐筆核對，非用job號或時間戳猜配對。PS/control reset及protocol faults全矩陣尚未qualified。
- Host123806/806 PASS/current756source，fulltop執行755/unit753分開sealed；1252registry terminal/owned0。80shared/歷史6/protected3/license/P3/三binary/BSP/23posthash保持，C/A53/IP/synth/CRC/RF0；physical/firmware/continuous未完成。

## 前五個 blockers

1. 完整native fault matrix未完成：PS/control reset、legacy protocol-error producer實際注入與其他fault/timeout組合待驗。已通7個有界raw-reset/停鐘案例，不能推廣為任意clock/reset或blocking SDK preemption。
2. PS fault bank仍sideband，正式SoC CSR/base allocation/SM AXI CDC/IRQ binding未完成；新full fault/legacy/FFT top尚無OOC/mapped INIT/CDC/reset/I-O/PNR，P3兩MAC aliases待離線追查。舊timing不可套用。
3. RealBSP DMA halt/quiescence/cache/MMIO、PS GIC/deferred handler、CPU abort/stalled-MMIO、persistent static buffers與startup/main/linker未完成；HWE fault/pending保留不可重用，Host停止不是physical RF_STOP。
4. 新top僅一個正常arithmetic FFT grid與有界C/SM/故障prefix；長時多grid/12TB容量外/Host25ms/power-loss recovery及同top fresh MATLAB CRC/JPEG/真實camera未驗收。
5. Current BOOT/session UNKNOWN；continuous RF video/真實camera-phone/相干fan RD未驗收。新板卡/部署/RF/接線須當次明確授權；原P3開檔額度0。

## 下一個安全動作

接續PS/control reset與實際legacy protocol-error producer的full-top矩陣，保留pending HRT/C/HWE身份與三路已完成prefix；再完成正式SoC fault CSR/base/SM AXI CDC/IRQ契約、BSP/完整firmware與新top OOC/mapped INIT/CDC/PNR。原P3開檔額度0；新板卡/RF須當次授權。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261114T145105_1d2c89c0/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
