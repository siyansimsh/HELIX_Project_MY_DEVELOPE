# DMA0 joint binding 與 HSC／SDK model

新增 production `dma0_binding.{c,h}`（HDB），把既有 `hdrx_xaxidma`、`hdtx_xaxidma` 與 `hdq_xaxidma` 綁到 **同一個 XAxiDma 物件**。HDB 提供 owner／stop-IO view，供 HPR／HMS／HFS 初始化，之後由 HSC 單一 actor 控制。HDB_BOUND 只表示建構完成，runtime 健康狀態仍看 HSC／owners。

## 記憶體與生命週期

`hdb_init` 只做記憶體檢查，不讀 device：RX 恰為8192、TX恰為512，upload capacity aligned64／total aligned16，CPU與DMA intervals各自不能重疊。也拒絕 metadata、config、driver 與 buffer 的 CPU overlap。DMA intervals 限 pinned low DDR；CPU→DMA mapping 由 caller明示，不從 CPU pointer 推導。

`hdb_bind` 只允許一次，重新核對 DMA0 base、方向、ChanBase、simple-mode／DRE／width／length geometry，再依序 bind 原RX／TX backend、owners與stop backend。這些 bind **會讀 MMIO**，本階段只在 register model 執行。stale IOC／busy／partial-bind失敗會sticky fail，不會ack、reset、start、開IRQ或重新採用現存狀態。driver初始化、exclusive lifetime、GIC／其他ISR隔離、MMU、clock/reset與stalled-MMIO處理仍是外部契約。

## Native實際執行範圍

`results/dma0_binding_native_003` 的12項測試通過，包含18種無I/O的init拒絕子案例。新Host fixture不再直接回傳構造的`hdrx_completion`；實際執行原RX／TX／stop backend，以及 pinned SDK9.15 的 `XAxiDma_Busy`／`XAxiDma_SimpleTransfer` 函式內容。

| 路徑 | 本階段證據 |
|---|---|
| driver identity | RX／TX／stop 同一XAxiDma物件，實際vendor struct header不變。 |
| SDK submission | 真實SDK程式寫入RX destination／BTT8192、TX source／BTT4；一般HRT最大96契約保留。 |
| RX completion | 讀IOC／IDLE及實際BUFFLEN，先讀length、再W1C IOC、再invalidate整個8192-capacity，才交HPR／HSU。 |
| TX completion | flush512後submit；IOC與wire各自不足以退休ACK16或啟動bulk。 |
| SSB session | canonical4032與multipart16400經同HSC／同RX owner，loader pending不arm；下一readReg6回覆正確。 |
| device error | 第一包8192已copy後注入SR ERROR，尾端保持0xa5；同register image雙stop／兩次穩定Halted，error bits保留，不rearm／reclaim。 |

Native以獨立library編譯完整C core，沒有依賴舊HSC／scheduler／mixed fixture libraries，避免不同vendor struct layout或同名symbol互相遮蔽。MMIO、cache、device memory、clock、wire、PBM1／PFS、loader與ordinary handler仍是明示模型；HCT初始化沿用saved mailbox tape，沒有新的RTL control transaction。

Host overlay只替換I/O／cache headers與未使用的A53 clock function；RX／TX其他程式、stop backend及兩個SDK submit函式內容保持。原header與overlay各自封存。這驗證API／ordering，不能證明實體cache指令、DDR coherence或實際DMA／GIC。

## A53與linker契約

兩個新A53 objects（HDB與原stop backend）已與保留的RX／TX／SDK partial閉合，保留舊public symbols，沒有live undefined references。這是ET_REL dependency closure，沒有startup／main／完整firmware。

新增 `constraints/dma0_regions.ld` 要求caller提供exclusive low-DDR origin／length，保留aligned64的RX8192、TX512、upload262144三區。linker script已納入`source_identity`，Resume會檢查其hash。data-only fixture用測試origin0x01000000／length0x50000成功配置；length0x2000被linker拒絕。ELF entry=0，只有三個NOBITS allocation，沒有執行碼或startup。

這不是目前板卡的實際allocation／MMU證據，也不是可部署firmware。完整firmware仍須把reservation納入實際memory map，明示CPU與DMA映射及cache attributes，並核對各section與所有其他使用者。

## 來源與保留的失敗

- `_001`：工具前檢查誤要求不存在的`gcc.real` companion，無compiler啟動；改為pin實際工具與存在的companion。
- `_002`：12個新案例均過，但unittest把匯入的舊TestCase一併載入，舊fixture lookup失敗。原FAILED保持；其header metadata的原副本指到overlay postimage，exact preimages另從pinned原檔恢復封存，沒有改舊root。
- `_003`：限定新class後Native12與A53 closure通過；data-only layout因預設GNU build-id NOTE佔了arena起點，被檢查器擋下。原FAILED保持。
- `_004`：只重做layout，關閉fixture build-id，retains `_003` 的實際Native／A53執行，沒有重跑或改寫其結果。`RETAINED_EXECUTION.json` 保留binary／test／partial／source差異；差異僅validator與CLI。所有Native backend／test／production C內容維持相同。

正式入口：`results/dma0_binding_validation_001/ACCEPTED_NATIVE.json`。總核對：`results/DMA0_BINDING_FINAL_AUDIT_001.json`；Host140回歸1020／1020，舊69份qualified receipts保持SHA相同。

## 下一步

把這組SDK backend接入fresh RTL actor，讓同次S2MM words、寄存器completion與HWE／LWE退休共同驅動HSC，補normal／bulk／stop案例。既有完整RTL與七個fault案例用的是hbc completion模型，不能與本輪Native結果合併成SDK＋RTL已聯跑。之後接DMA1／LBM非阻塞loader與handler/trigger副作用、PS AXI／CDC／base／GIC／CPU abort／MMU／startup／main／linker，再做physical OOC／I/O／clock/reset／PNR／timing與RF／camera／RD驗證。原P3額度0，本階段無板卡／RF／部署。

Resume優先讀 [CURRENT_STATUS.md](CURRENT_STATUS.md)。
