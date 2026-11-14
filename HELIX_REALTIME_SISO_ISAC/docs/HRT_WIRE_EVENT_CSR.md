# HRT committed-packet wire-event CSR

後續 [Observed DMA control](OBSERVED_DMA_CONTROL.md)已把下文的TXprepare順序缺口接入HDS：全部readback早於DMA prepare/start，poll→retire→ACK亦由HDS執行。本文件保留CSR階段原始範圍；完整lifetime assembly與實體MMIO／IRQ仍待完成。

新增 `hrt_wire_event_csr.sv` 與 `legacy_return_mac_observed.sv`；原MAC／return core／HCT／AXM／RX/TX owners保持原bytes。CSR與MAC owner同UDP clock，沒有新增未宣告的CDC。C `wire_event_source`以bounded callbacks取得bank；`wire_event_mmio`用真實A53 BSP編譯但未執行CPU MMIO，沒有選擇PS base或宣稱current BOOT身份。

## 完成證據與精確封包綁定

初版001只核nonce、capture sequence與五個HRT counters，保留為歷史prototype。審查後改為ABI v2（0x20000）：C把本次96-byte HRT逐word寫入CSR staging，BEGIN提交後逐word讀回immutable packet；RTL比較每個raw offer，只有完全相符的beat才放行到原parser。錯誤beat在原core接受前被擋下並保留fault，不會把相同sequence／不同內容當本次回覆。

CSR對實際handshake保存observed sequence與12words／LAST，並核accepted→submitted→serialized→enqueued→completed的單調關係。只有完整packet比對、精確expected sequence、五階段均為retired+1、HRT lane idle且無fault時才發布DONE。`completed`來自原owner於數位XGMII TERM後增加的HRT專用counter；其他PS/RF frame另有owner lane，不能代替HRT完成。原owner在同TERM邊緣有fault時不增加完成prefix。

原wire stage1 PASS不升級為v2資格。兩份新執行都有獨立source archives／工具／matching wait receipts；002是目前v2驗收。

## AXI-Lite契約

| Offset | 意義 |
|---|---|
| 0x000／004 | HWE1 ID／ABI0x20000；是CSR型別，不是BOOT identity。 |
| 0x008 | bound1／active2／done4／fatal8／view-held16／idle32。 |
| 0x00c／010／014 | retained fault／live source faults／argument mask。 |
| 0x018／01c | retired prefix；不由warm reset清除。 |
| 0x020 | CMD：BIND1、BEGIN2、SNAP3、UNLATCH4、ACK5、CANCEL6。 |
| 0x024 | model-edge budget；不是Host或RF deadline。 |
| 0x028～03c | bound nonce、snapshot generation、next sequence。 |
| 0x040／044 | staged lifetime nonce，僅fresh BIND使用。 |
| 0x048／04c | ACK sequence，僅DONE且view已釋放時使用。 |
| 0x050～064（讀） | expected／observed sequence、accepted tap words、packet staging mask。 |
| 0x080～0dc（寫） | 本次96-byte HRT的24個u32；每word只能stage一次。 |
| 0x100～17c（讀） | 32-word immutable snapshot，需SNAP後讀取。 |
| 0x200～25c（讀） | 已提交96-byte packet；僅ACTIVE／DONE可讀。 |

AW與W各自保存；B/R反壓時payload保持，command不重複執行。Snapshot含nonce／expected／observed／generation、retired prefix、五個counters、tap words/LAST與fault。View釋放不代表event已ACK。C只交付一次事件，DMA與HCT退休完成後才以exact sequence ACK；ACK不確定時禁止重送／rebind。

Fresh BIND要求所有HRT counters為0、lane idle且無raw HRT offer；BEGIN也拒絕先前已存在的raw offer，不靠gated VALID把舊資料藏起來。只有INIT建立fresh instance；warm reset包括停鐘期間pulse都保留fatal與nonce，不重新收養交易。Frame budget從BEGIN算model clock edges；停止clock不代表RF已停止。

## 同次離線證據

002包含14個RTL units：正常commit／snapshot／ACK、錯或重複binding、錯sequence、未latch讀bank、counter jump、同完成edge fault、停鐘reset、timeout、bank在late fault後仍保持、錯ACK、BIND／BEGIN前既有offer，以及payload mismatch。

三個實際原MAC component案例：

- 正常：一個PS背景frame＋一個HRT，兩個FCS通過；背景TERM存在時沒有HRT credit。C先收到fake MM2S completion仍維持HCT pending，再由實際CSR frozen bank取得事件、交HDS退休，最後ACK。
- 同TERM注入bad-frame：實際HRT仍有完整wire/FCS，但owner與CSR不credit，C pending只退休failed一次。這是model fault injection，不是RF或資料CRC失敗。
- 最後payload word一個bit錯誤：前11words／88bytes相符，錯的LAST beat未被接受；HRT parser accepted/submitted／MAC enqueue／wire frame均0。未提供fake DMA IOC，buffer保持fault，沒有CRC evaluation。

C後端另用保存CSR回應做adversarial injection：錯magic／nonce／sequence／generation／counter／fault／geometry／reserved、committed packet讀回錯誤、BEGIN回應遺失、錯ACK及deadline，均禁止新event或重試。這些是新的Host C執行，不是重跑RTL。

RX/MM2S/cache／supervisor clock仍為Host hooks；AXM target回應是明確保存重播。實際HRT bytes、CSR AXI交易與原MAC wire來自同次002。沒有新FFT、NR CB/TB CRC、RF、板卡或部署。

## A53與實體限制

兩個新C source/MMIO objects以真實BSP編譯，連上既有RX/HCT/TX partial。輸出仍為ET_REL：104 relocation、raw/live undefined均0；67指定roots及6個依賴globals保留，再加11個event APIs，共84 globals。獨立nm query的初版parent assertion把指定roots誤當所有globals；保存query後按實際前版73 globals核對，沒有重query／重編或刪除依賴。

MMIO callback只能證明CPU access返回並通過readback／deadline，不能讀出AXI RRESP/BRESP；data-abort處理與卡住的MMIO preemption仍未供應。DMA quiescence、physical clock/reset／IO／PNR、Host end-to-end25ms、PHY／remote peer／RF_STOP皆未驗收。

## 下一個安全動作

目前component driver在fake TX提交後、實際HRT feeder啟動前完成CSR commit。正式整合必須把BEGIN/readback放進TX prepare、早於真實MM2S kick，並由owner loop執行poll／HDS event／retire／ACK。再把observed MAC掛入完整lifetime assembly、AXM/new CSR memory map與deferred IRQ，建立完整startup/main/linker候選。原P3 DCP開檔額度0；上板、部署、RF、接線仍需當次明確授權。
