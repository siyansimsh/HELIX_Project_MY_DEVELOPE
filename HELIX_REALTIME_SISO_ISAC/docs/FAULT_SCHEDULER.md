# IRQ guard 與共用 DMA 停止排程

目標仍為 exact 4.900 GHz / 30 kHz SCS continuous SISO ISAC。新增 `ps_fault_scheduler` 統一安排既有 PFS guard、HMS 交易與 DMA quarantine；保留三個既有函式庫及原 RTL，沒有改原 handler、共用引擎或部署。

## 同 actor 的執行順序

`hfs_init` 在尚未第一次 arm 的 HMS 上安裝兩側 DMA gate，並配置 guard／quarantine 的獨立 metadata，使用同一個 HMS 時鐘。`hfs_bind` 核對 PFS1 與新 lifetime。整合後，正常 arm／step／poll／cancel 都由這個排程器呼叫；不能另有 raw HMS、HPR、HPF、HDQ 呼叫者，也不能從 ISR 重入。

PFS 的 status callback 一旦讀到 IRQ，或 local-fault callback 讀到非零，排程器立即關閉兩側 gate、poison HMS，並向 TX／RX 控制寄存器提出停止要求，再把讀值交回原 guard。因此 nonce 與 bank 讀取都晚於停止要求。只清 CR 的 RS／IRQ enable；不 reset、不寫 SR W1C 或 LENGTH，不操作 cache、回收 buffer 或補算完成。

第一次故障 poll 最多有一次四次 I/O 的停止要求，再加一次四寄存器 sweep；後續停止觀察每次最多四讀。PFS 本身保留呼叫次數與 deadline 上限。所有回呼仍須有界返回；這無法從 CPU stalled-MMIO／AXI abort 中自動恢復。

bank 與雙側 Halted 是獨立條件：只有兩者都驗證才回傳2；缺任一項回傳1。若 monitor 失敗，停止再讀 PFS，但後續 poll 仍可觀察 DMA；若 DMA 失敗，仍可收集遲到的有效 bank。任何失敗皆不允許重新 arm，且 HALTED 之後仍隔離 buffer。guard／DMA／HMS 的各自診斷保留；scheduler reason 是排程停止類別，不能單獨當作 PL 根因或 bank cause。

## 實際 backend 與測試替代邊界

Host 編譯的是實際 `dma_quarantine_xaxidma.c`，使用四個逐 byte 相同的歷史 BSP XAxiDma headers。只有 `tests/dma_mmio_host/xil_io.h` 把 Xil_In32／Out32 導向測試回呼；沒有解參照裝置位址。真實 target backend 的 bind、register offset／禁止寫入值檢查與地址計算均有執行。

Host fixture 另明確橋接 HMS 的舊 fake DMA context 與測試 backend descriptor。正常資料搬運／cache／device hook／IOC 仍為既有 Host fakes；這個橋接不是實體共用引擎身分證明。Xil_In32／Out32 的 ABI 沒有可回傳 AXI 例外的欄位，這裡不能把 CPU abort 當作一般可恢復的 callback error。

fresh RTL 模型沿用原 PFS 頂層、完整 FFT 與單 MAC；新增的 CR／SR task **不是 vendor AXI DMA IP**。真實 backend C 經 RPC 對該模型操作，模型使用獨立 PS clock，在清 RS 後分別經3／5個 PS edge設定 Halted。它只驗證排程、地址／資料、停止觀察與 completion 不誤算；不能證明實際 AXI outstanding transactions、FIFO 排空或記憶體可回收。

## 本階段證據

入口為 `results/fault_scheduler_validation_001/ACCEPTED_NATIVE.json` 與 `ACCEPTED_CASE_*.json`。新增16個 C 情境涵蓋正常 mixed／無回覆、IRQ→雙側停止→bank 順序、遲到 bank／Halted、prefix、PFS／DMA 失敗獨立診斷、deadline、重入、bad nonce／重綁與真實 backend 的錯誤 geometry／非法寄存器存取。另新增一個 A53 scheduler object；仍未連結完整 firmware。完整Host133回歸935/935通過；native832/full834/current835來源分開封存，所有專屬QA在一般回歸前後SHA不變。

Native 與 fresh RTL actor 都在程序存活時核對四個 library 的絕對路徑、inode、SHA 與 `/proc/self/maps`。只有專屬 native 驗證會寫回自己的 QA，避免一般 Host 回歸改寫已封存結果。

UDP 停鐘 fresh case04 已驗證：第一筆 PFS IRQ 後立即是 TX CR read/write、RX CR read/write，之後才讀 nonce；PS clock 下完成兩次雙側 Halted sweep、再收遲到 bank，完成 prefix 保持1、pending不退列。正常fresh case00同actor完成9回覆、HWE8／LWE1；同次81個原VHDL FFT完成15360inputs／12180selected，97440B與同tap相同、24FCS／owner8,4,12。只有這個正常case執行完整grid，故障case輸入0；兩個PASS都保留原收據。

## 尚待完成

接續原 handler 受控回覆與分階段 loadSSB／ACK／trigger 順序、實際 DMA normal backend 與統一 actor 的 firmware 整合。另需 SoC base／GIC／IRQ CDC、DDR／MMU／cache／startup／linker／CPU abort，及新完整 top 的 OOC／INIT／CDC／reset／PNR。長時 continuous、多 grid、實體25ms、同 top fresh MATLAB CRC／JPEG／真實 camera 與相干 RD 仍未驗。

本階段不重開原 P3 DCP、不改 `.lic`、歷史收據、共用 binary 或受保護的外部修改。新板卡／部署／接線／RF 操作仍需當次明確授權。

後續[SSB_UPLOAD](SSB_UPLOAD.md)已完成分階段C候選與原Hostloopback驗證，並確認當前PS127/512-byte RX FIFO無法承載canonical4032-byte SSB。此文件正常完整grid驗證未包含原SSB初始化；須先整合bulk mode、容量、ACK與raw路由，再驗收整份firmware。
