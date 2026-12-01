# P1 整板來源

P3 的 e81 整合流程以 linked DCP 為輸入。TxUpsampleIFS、TX buffer 和 RX SSB 三個 leaf 做 OOC 後，link 回相同階層。其餘 IP 沿用 P3。Host 一次上傳完整 12,180-word grid；播放總數 0/1 都是一次，N>1 由原 FIFO 旋轉同一框。最後一次排空。DSP 計數仍在原 DAC clock，RX 以獨立 ADC epoch 記錄已註冊 triggerOut 對應的開窗。

| 原 aperture | 新增位移及用途 |
|---|---|
| TX UPS，0xB000C000 | 0x10 requested N，0x14 DONE32，0x18 applied N。等 echo 符合再上傳，N 在 commit 鎖定。 |
| RX SSB，0xB0009000 | 0x10 非空，0x14 seq，0x18/1C tick 低／高，0x20 寫 1 POP，0x24 遺失數。 |

原 master 的低四位接線保留，外層 wrapper 各加八位 AW/AR 輸入，組成完整 12-bit 位址，內層 RTL 以 word address [11:2] 解碼。TX 和 RX 分別由 tier2_xbar_0／1 的 SASD 地址仲裁暫存器取值。vendor RTL 的 mi_aaddr 為 aa_amesg[C_AXI_ID_WIDTH +: C_AXI_ADDR_WIDTH]，本板 bit0 對應暫存器 bit1；link 同時驗證兩個通道原 bit0–3 與新增 bit4–11 的實際 driver。epoch_resetn 與 RFDC m2_axis_aresetn 同網。原 P3 位址和 UDP 格式沿用。歷史 IP catalog/XSA 描述原 4-bit 介面，實際 P1 配線以這裡的 wrapper 與 link.tcl 為準。

在新的結果目錄執行 prepare_rx.py，再依序用 tx_ooc.tcl、rx_ooc.tcl、link.tcl、implement.tcl。TX OOC 的 Tcl 參數為歷史 P3 任務目錄及本次結果目錄，RX OOC 只需本次結果目錄。link 參數為 P3 build/linked_p3_final.dcp 及本次目錄。implement 參數與 TX 相同。每次 Vivado 均用 nice 10、maxThreads 4。prepare_rx 依保存的 staging manifest 讀取缺少的 generated files，建立隔離副本；packet_sync.vhd 須與原 P3/e81 綜合來源 SHA 完全一致。兩套獨立 [XSim 入口](../../../tests/rtl/p3plus) 各接受一個全新結果目錄。

本輪建置目錄是 [p3p_build_001](../../../results/p3p_build_001)。[LINK_RECEIPT](../../../results/p3p_build_001/LINK_RECEIPT.json) 只記錄已成功的 OOC、link 及 RX metadata CSR 模擬。[連續 TX 提案](../../../results/p3plus_rtl_plan_001/PLAN.md) 補充既有行為模型、時戳意義與框配對限制。

## 第 2 項施工交付

P1 對應原始規格第六節 RD 的慢時間取樣，以及第七節同一 grid 的連續播放。以 P3 原 linked DCP 為底，重綜合 TX buffer、UPS、RX SSB 三個子件後完成整板 place／route。214,000 條需繞線的 nets 全數完成；WNS **+0.004 ns**、WHS **+0.009 ns**，setup／hold failing endpoints 皆為 0。原 P3 兩個 RX ILA 的 LTX SHA 保持一致。[route status](../../../results/p3p_build_001/route_status.rpt)、[整板 timing](../../../results/p3p_build_001/route_timing.rpt)。

- TX 施工版 XSim 從 AXI 設定到 DAC-bound AXIS。N=0 時單框完成數為 1。N=3 時一次上傳 12,180 個 grid words、一次 commit、三次 release，連續 371,328 個有效拍，包含兩個接縫在內共 0 空拍。第二、三次播放逐拍比較 123,776 個 64-bit IQ 值，全部相符；DONE32 回讀 3。[TX 收據](../../../results/p3p_build_001/xsim_tx_002/RECEIPT.json)。
- RX 施工版用真實深度 256 的 XPM FIFO 與兩域時鐘，在 AXI 讀取 seq 及 64-bit tick 並逐筆核對。300 個事件中 257 筆進入 FIFO 或輸出級，43 筆計入 lost，排空後讀到 seq 301。既有 detector 與時間戳 RTL 的 SHA 同於提案驗證，其等距兩窗分別相差 123,776 ticks，漏窗為 247,552，valid 延後的案例為 123,784。[RX 收據](../../../results/p3p_build_001/xsim_rx_001/RECEIPT.json)、[detector XSim](../../../results/p3plus_rtl_plan_001/evidence/xsim_registered.log)。
- [BOOT_P3P.bin](../../../results/p3p_build_001/BOOT_P3P.bin) SHA-256 為 `2d278e68ba8a82dd01f54ae84b0ceb178e89efa79e43052d7a128e61ddae0294`。逐 byte 核對 P31 的 FSBL＋PMUFW 與 app 分區相同，PL 分區符合此次 bitstream 的完整 configuration payload。[版本與分區 manifest](BOOT_MANIFEST.json)。

此次收據涵蓋 OOC、整板實繞、功能模擬與離線打包。現場先做 N=0 單框相容性回歸。多框 RF 接縫、RX 時戳和接收 grid 的對應、跨窗相位仍待實體記錄。[上板流程](../../../runbooks/p3_p0/CANDIDATE_CARDS.md)。
