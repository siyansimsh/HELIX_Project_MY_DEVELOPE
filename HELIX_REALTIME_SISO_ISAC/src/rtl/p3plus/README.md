# P1 整板來源

P3 的 e81 整合流程以 linked DCP 為輸入。TxUpsampleIFS、TX buffer 和 RX SSB 三個 leaf 做 OOC 後，link 回相同階層。其餘 IP 沿用 P3。Host 一次上傳完整 12,180-word grid；播放總數 0/1 都是一次，N>1 由原 FIFO 旋轉同一框。最後一次排空。DSP 計數仍在原 DAC clock，RX 以獨立 ADC epoch 記錄已註冊 triggerOut 對應的開窗。

| 原 aperture | 新增位移及用途 |
|---|---|
| TX UPS，0xB000C000 | 0x10 requested N，0x14 DONE32，0x18 applied N。等 echo 符合再上傳，N 在 commit 鎖定。 |
| RX SSB，0xB0009000 | 0x10 非空，0x14 seq，0x18/1C tick 低／高，0x20 寫 1 POP，0x24 遺失數。 |

原 master 的低四位接線保留，外層 wrapper 各加八位 AW/AR 輸入，組成完整 12-bit 位址，內層 RTL 以 word address [11:2] 解碼。TX 和 RX 分別由 tier2_xbar_0／1 的 SASD 地址仲裁暫存器取值。vendor RTL 的 mi_aaddr 為 aa_amesg[C_AXI_ID_WIDTH +: C_AXI_ADDR_WIDTH]，本板 bit0 對應暫存器 bit1；link 同時驗證兩個通道原 bit0–3 與新增 bit4–11 的實際 driver。epoch_resetn 與 RFDC m2_axis_aresetn 同網。原 P3 位址和 UDP 格式沿用。歷史 IP catalog/XSA 描述原 4-bit 介面，實際 P1 配線以這裡的 wrapper 與 link.tcl 為準。

在新的結果目錄執行 prepare_rx.py，再依序用 tx_ooc.tcl、rx_ooc.tcl、link.tcl、implement.tcl。TX OOC 的 Tcl 參數為歷史 P3 任務目錄及本次結果目錄，RX OOC 只需本次結果目錄。link 參數為 P3 build/linked_p3_final.dcp 及本次目錄。implement 參數與 TX 相同。每次 Vivado 均用 nice 10、maxThreads 4。prepare_rx 依保存的 staging manifest 讀取缺少的 generated files，建立隔離副本；packet_sync.vhd 須與原 P3/e81 綜合來源 SHA 完全一致。兩套獨立 [XSim 入口](../../../tests/rtl/p3plus) 各接受一個全新結果目錄。

本輪建置目錄是 [p3p_build_001](../../../results/p3p_build_001)。[LINK_RECEIPT](../../../results/p3p_build_001/LINK_RECEIPT.json) 只記錄已成功的 OOC、link 及 RX metadata CSR 模擬。[連續 TX 提案](../../../results/p3plus_rtl_plan_001/PLAN.md) 補充既有行為模型、時戳意義與框配對限制。
