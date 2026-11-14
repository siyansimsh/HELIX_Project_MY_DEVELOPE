# HELIX 目前狀態

更新：2026-11-14T15:55:17.912294+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `5ead7f71eb276aa86023034d72a398033390a922`。
Checkpoint：`20261114T155517_24038943`；source pins：771。

Exact4.900GHz/30kHz continuous SISO ISAC持續開發：PS/RF whole-frame admission已接原parser/C/fullFFT/單MAC並通有界矩陣；接續正式SoC/BSP receive ownership、firmware與physical整合

## 已完成的驗收門檻

- Exact4.900GHz/30kHz continuous SISO ISAC目標ACTIVE；SD-FEC/P3唯讀query已通，原P3開檔額度0。本批板卡/RF/部署0，current BOOT/session UNKNOWN。
- 晚到payload USER error曾使bad PS4words先到consumer；新axis_frame_admission用兩packet slots，在LAST與USER/KEEP/length/capacity驗證後才放行。原MAC/SM/FFT/C與舊compositions保持。
- 16個gate units PASS：USER/KEEP/長度/容量、雙buffer背壓、缺LAST/重複header/暖reset與停鐘reset。缺LAST不假計terminated rejected；已驗證正常frame在reset前仍可能partial delivery。
- 6個新fulltop cases PASS。每例header drop/badFCS後goodPS交原C回cafe0006；PS128整包拒絕後PS127實收交C。Bad PS/SM/RF handshakes均0，包含RF短長度/9byte對齊/8200超長。
- 每例正常RF8192bytes經gate→SM→RF逐byte一致/1024words，SM與fragment LAST核對；錯誤前SM READY1。6pending HRT各失敗一次，C停止無新PS callbacks，HWE fault/pending1保留不可重用。
- Case19同次完整81VHDL FFT/15360inputs/12180selected/97440B同tap；normal24FCS/8,4,12，額外goodPS後25FCS/8,5,12，pending9不加成功。整批新FFT1，非fresh MATLAB CRC。
- Reference BD既有HPM1/25targets、SM M03/B000A000保持；新length/diagnostics僅UDP-domain sideband，不是physical CSR/DMA API。B0020000無overlap仍未allocation，newtop無physical資格。
- Host125818/818 PASS/current771；fulltop770/units765分開sealed。1351registry terminal/owned0；shared80/歷史6/protected3/license/P3/三binary/BSP/23posthash保持。初次fixture flush FAIL保留；C/A53/IP/synth/CRC/RF0。

## 前五個 blockers

1. RealBSP的DMA actual_length/USER/lifetime、cache/buffer ownership與HRE/ASCII共用receive dispatch仍未整合。Fixture分別呼叫C不等於實體DMA分類已正確；正常admitted frame遇reset仍須receiver abort半包。
2. 正式SoC control/fault/protocol CSR/base allocation、SM AXI CDC/IRQ binding未完成；保留HPM1既有25targets/M03。新top尚無OOC/RAM mapping/INIT/CDC/reset/I-O/PNR；P3兩MAC aliases仍UNKNOWN。
3. RealBSP DMA halt/quiescence、PS GIC/deferred handler、CPU abort/stalled-MMIO、persistent buffers與startup/main/linker未完成。HWE fault/pending不可重用，Host停止不是physical RF_STOP。
4. 完整native fault matrix其他Ethernet/IP header early/TX/ARP producers與active-grid/timeout尚未覆蓋；長時多grid/容量外/25ms/power-loss與同top fresh MATLAB CRC/JPEG/真實camera未驗收。
5. Current BOOT/session UNKNOWN；continuous RF video/真實camera-phone/相干fan RD未驗收。新板卡/部署/RF/接線須當次明確授權；原P3開檔額度0。

## 下一個安全動作

先完成正式SoC/BSP的PS receive contract：實際DMA長度、HRE/ASCII分類與buffer/cache/lifetime ownership、半包取消；保留HPM1既有25targets與SM M03，再完成control/fault/protocol CSR、CDC/IRQ/GIC與新top OOC/RAM mapping/INIT/PNR。原P3不再開檔；新板卡/RF須當次授權。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261114T155517_24038943/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
