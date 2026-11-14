# HELIX 目前狀態

更新：2026-11-14T15:19:17.510503+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `61afb56b36cf64cb1fa57666a1003125383fdac2`。
Checkpoint：`20261114T151917_b77cd1dd`；source pins：763。

Exact4.900GHz/30kHz continuous SISO ISAC持續開發：實際parser error/header recovery與PS-control reset已接原C/fullFFT/單MAC；接續whole-frame admission、正式SoC/BSP/firmware與physical整合

## 已完成的驗收門檻

- Exact4.900GHz/30kHz continuous SISO ISAC目標ACTIVE；SD-FEC/P3唯讀query已通，原P3開檔額度0。本批板卡/RF/部署0，current BOOT/session UNKNOWN。
- 原legacy parser10個error ports已接出，用精確port-observation derivations重用原IP/單MAC/owner。UDP-domain diagnostics sticky；header mask03b不halt，payload/TX mask3c4送legacy fault category3。舊core與共用IP不改。
- 7個新fulltop cases各經3header errors＋1badFCS後，實收readReg0x6交原C parser並由同MAC回覆cafe0006；合計21header drops/7badFCS/7freshPS recovery。Header階段fault IRQ0，PS裝置讀值仍Host stub。
- 4個PS/control reset/停PS/control案例觀測實際bridge fault與同步category11；另3個實際IP/UDP payload error cases進入fence，無force fault net。7pending HRT失敗一次、C停止無新PS MMIO，HWE fault/pending保留不可重用。
- Case13新top同次完整81VHDL FFT/15360inputs/12180selected/97440B同tap，正常24FCS/owner8,4,12；header recovery額外PS完成後25FCS/owner8,5,12，第9筆HRT不加成功。normal_review同次prefix，整批僅新FFT1。
- 實際payload error前PS接受7words=good3＋malformed4，最後一拍USER error。不能宣稱無partial effects或rollback；fixture只將goodPS交C，realBSP/PS-DMA USER/length/full-frame admission與SM partial-effect契約仍待。Protocol細節為UDP-domain，未入physical CSR。
- Reference BD唯讀核對：SM已有M03/B000A000/UDP clock；HPM1供應既有25targets不能直接替換。B0020000/64KiB在此BD無overlap，但未allocation、非current BOOT。正式SoC CSR/IRQ/CDC/BSP與newtop physical仍未完成。
- Host124812/812 PASS/current763source，執行762分開sealed；1304registry terminal/owned0。80shared/歷史6/protected3/license/P3/三binary/BSP/23posthash保持。001compile、002正常-only assertion/secondary timeout保留；C/A53/IP/synth/CRC/RF0。

## 前五個 blockers

1. 已量測malformed payload可在fence前到PS stream；real PS/SM whole-frame admission、USER/length/error檢查、dispatch前ownership與partial effects契約未完成。Fixture沒把bad payload交C，不代表realBSP/DMA已安全處理。
2. 正式SoC fault/protocol CSR/base allocation、SM AXI CDC/IRQ binding未完成；必須保留reference HPM1既有25targets與M03/SM。新top尚無OOC/mapped INIT/CDC/reset/I-O/PNR，P3兩MAC aliases待離線追查。
3. RealBSP DMA halt/quiescence/cache/MMIO、PS GIC/deferred handler、CPU abort/stalled-MMIO、persistent buffers與startup/main/linker未完成。HWE source fault/pending不可重用，Host停止不是physical RF_STOP。
4. 完整native fault matrix仍有未注入的Ethernet/IP header early/TX/ARP error producers與active-grid/timeout組合；長時多grid/12TB容量外/25ms/power-loss recovery及同top fresh MATLAB CRC/JPEG/真實camera未驗收。
5. Current BOOT/session UNKNOWN；continuous RF video/真實camera-phone/相干fan RD未驗收。新板卡/部署/RF/接線須當次明確授權；原P3開檔額度0。

## 下一個安全動作

先audit並完成legacy PS/SM整個frame的USER/length/admission與C dispatch ownership契約，避免partial/error payload被當成命令或完整upload；再以reference BD保留HPM1既有25targets/M03，完成正式control/fault/protocol CSR、CDC/IRQ/BSP與newtop OOC/mapped INIT/CDC/PNR。原P3開檔額度0；新板卡/RF須當次授權。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261114T151917_b77cd1dd/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
