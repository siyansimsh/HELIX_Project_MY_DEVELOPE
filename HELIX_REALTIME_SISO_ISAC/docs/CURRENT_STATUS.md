# HELIX 目前狀態

更新：2026-11-14T06:16:00.348479+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `afef13c112dc828ef2581c716d7ed7fe24a51cb6`。
Checkpoint：`20261114T061600_21e1ac06`；source pins：627。

Exact4.900GHz/30kHz continuous SISO ISAC：lifetime外層model timing已收斂，歷史BSP與A53物件已綁；接續cold clock-stop與actual DMA/firmware整合

## 已完成的驗收門檻

- SD-FEC/P3 checkout及boundary盤點保持；原P3開檔額度0，兩MAC aliases仍待保存TSV/source/.gen離線追查。
- Registered lifetime/domain fence原五同次MAC/C案例110wire/505callbacks/5VHDLwrites保持；本階段不重跑XSim/FFT/NR CRC，原core/guard/nativeC bytes不改。
- 新candidate ownDCP scoped model44failing endpoints→0/WNS+2.633ns/Critical0；29CDCwarnings及KEEP屬性critical仍保留，無blanketclockgroups/CDCwaiver。
- 36Graybits與105receiving-stage arcs保持finite且非負；6scalar第一級與4個RX/RF CLR限定例外，兩同clock UDP reset路徑仍timed。EDIF除timestamp外及全cell/INIT/ASYNC inventory逐bytes相同。
- 實測reset_launch_reg_inv為FDCE/INIT0；六domain-release FDCE皆INIT0，SM reset兩級FDRE INIT1符合原reference。RF停鐘cold contract未覆蓋，不以timingPASS取代。
- 歷史A53 BSP產出1109files/0library archives，DMA IDs0/1、ETH GIC121/122已綁；私有CMake overlay解bundled ABI，SDK/系統套件不改，仍非currentBOOT或newCSR map。
- 實際BSP headers下11AArch64 relocatable objects＝6SHA保留＋5新，無Hoststub、未link firmware/未target執行；actual DMA length/cache/IRQ/ownership尚未整合。
- Host103657/657/current627source前後一致；914global terminal/owned0，source/shared/歷史/protected/license/P3保持。原FAIL/partial prefixes保留，原P3open/板卡/RF/部署0。

## 前五個 blockers

1. SM active-low reset同步鏈INIT1符合reference，但UDP先啟動而RF clock停止的cold-start/FIFO reset/admission契約尚未驗證；需新有界clock-stop fixture，不能只憑model timingPASS。
2. Physical clock/reset/IO/PNR未qualified；29CDCwarnings/KEEPcritical與兩P3 MACaliases仍待處理。限定OOC約束不授予整板或任意reset順序資格。
3. 歷史BSP/device/GIC已知，actual DMA實收長度/cache/IRQ/buffer ownership/newCSR/peer仍未綁；只有11objects、無handlers/main/firmware link，C清pending不是DMAquiescence或RF_STOP。
4. 長時段持續容量與production12TB/25ms未qualified；既有Host141～689ms超25ms，fixtureIPC暫停clock，不能當實體deadline或graceful drain。
5. 現在BOOT/session UNKNOWN；continuous RF video、實際camera/phone與相干fan RD完整目標未驗收，最終有界實板/RF仍須當次明確授權。

## 下一個安全動作

新增RF cold clock停住、UDP先啟動的有界fixture，核SM INIT1 reset chain/FIFO reset與local admission；沿用已完成timing/物件不重跑。再以已綁歷史BSP/GIC定義建立actual DMA實收長度、cache/IRQ/buffer ownership/newCSR/peer契約及可link firmware候選。Model以外physical/IO/PNR/BOOT仍待證；原P3不重開，無板卡/部署/RF。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261114T061600_21e1ac06/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
