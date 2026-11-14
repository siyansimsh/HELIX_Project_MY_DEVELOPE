# 同次 RX／HRE／HDS／AXM／HWE／MAC 閉環

[transaction_observed_001](../results/transaction_observed_001/RECEIPT.json) 已把上一階段保存的 control request 與 AXM responses，換成同次新建輸入和即時 RTL 交易。完整 exact4.900GHz/30kHz continuous RF video／camera-phone／相干感測目標仍為 ACTIVE。

本次路徑為新建64-byte HRC → Ethernet/IP/UDP/FCS fixture → 原 RX MAC／完整 lifetime assembly／shared control router → 實際96-byte HRE handshake → RX owner/HDS/HCT → portable AXM backend → 實際 mailbox/AXT1 engine／FCG1+原VHDL或RXR1 frontend → C HRT → HWE commit/readback → 原 TX MAC → HDS retire／ACK。

RX/TX DMA completion 與 cache callbacks仍為明確 Host fakes；C 只複製同次實收 HRE bytes，並提供明確 actual length。PS-facing 交易透過 file/BFM；HDS/HWE/AXM共用 gated model-time。沒有執行實體 MMIO、ARM firmware 或 RF。

## 同一筆交易的身分

各 case/job 有獨立 request、Ethernet input、實際 HRE、C HRT、attempted/accepted HRT 與 target completion 檔案。檢查包括：HRE payload逐byte等於本次HRC、capture sequence、HRC instance/session/transaction/window/offset、AXM tag/view，以及 HRA echo／actual response。配對依明確欄位與檔案索引，沒有時間鄰近配對。

AXM target 在實際 B/R handshake 記錄 tag/window/offset/data/response。C 取得 mailbox 的 PS response，再以同筆 frozen AXT1 bank 解碼 target completion；PS write成功不直接當作target接受。`NATIVE_INPUT.json` 的 `control_replay` 明確設為 null，意外呼叫舊 replay helper 會失敗。

HRC windows保持既有定義：1=FCG1、2=RXR1、3=ISQ1。本次實際 target 只涵蓋1／2；沒有將window3解釋為 stream-manager或任意實體位址。

## 五個有界案例

| Case | 新鮮輸入／作用 | 驗收 |
|---|---|---|
| 0 | 同一個 lifetime 連續8筆：FCG ID、CP、bins、seal、CP/status readback、RXR ID/version | 8 HRE／8 AXM／8完整HRT/FCS，HWE retired8、HDS completed8，無pending/fault。原VHDL2writes/3reads；CP/bins與sealed核對。 |
| 1 | 正確FCS，但source IP改為另一個TEST-NET peer | RX guard rejected1，0 HRE／0 target／0回覆；沒有把reject當CRC failure。 |
| 2 | RXR1未latch的0x40 read | 實際target RRESP2；HRA response2/status0/effects3。錯誤回覆完整送出並退休一次，之後C service保持fault；不列為健康control success。 |
| 3 | 實際HRE完整96bytes，fake DMA回報95bytes | C owner於backend前拒絕，0 AXM／0 HRT；這是長度注入，不是FPGA/RF遺失的證據。 |
| 4 | 原VHDL CP write完成後，HRT最後word一bit錯誤 | target B response0且只write一次；HWE先接受88bytes、攔下錯LAST，0wire/FCS。沒有fake IOC，pending failed一次且不重送已完成write。 |

總計12個fresh HRC、11筆actual HRE、10筆actual AXM、8筆正常完成control＋1筆送達的SLVERR錯誤回覆＝9完整wire/FCS。Case4的target effect確已完成，但回覆未送達，不能稱write未執行，也不允許重送。

每筆輸出的24次immutable readback均早於該筆TX cache prepare/start；多交易以累計transfer次數核對，不把上一筆的start誤當本筆。MAC event先於fakeIOC，C仍等memory completion，HCT/TX退休後才ACK。ACK時HCT pending0／TX idle，而HDS completed尚未增加。

## 驗證與限制

[Host111](../results/HOST_NETWORK_TESTS_111.json)：722/722 PASS、682 source pins前後相同。RTL執行 archive為681 sources，之後只新增Host artifact驗證檔。沿用目前C binary與既有A53 ET_REL；compiled C/header inputs逐一相符，沒有重編C/A53、重跑舊15案例、舊CSR units、synthesis、FFT datapath或NR CB/TB CRC。

原non-joint分析僅搬入helper；獨立AST核對原有checks相同。原core/lifetime/HWE/AXM/FCG/RXR RTL bytes保持。先前gate的scoped model WNS+1.292仍屬該份已保存模型；新增AXM target island只是本次聯合fixture，不代表正式SoC時序或clock bridge已驗收。

本次12個Host model attempts（包含reject與短長度）的wall time為25.186～1862.187ms；量測從fixture request建立開始，含file IPC／fsync／停model clock，不能當production network latency或Host end-to-end25ms資格。C budget仍為25000 model微秒，未放寬。

Production PS-facing AXM/HWE decode／clock bridge、ISQ1 window3 target、實體DMA/cache/MMIO／deferred IRQ、CPU data-abort／stalled-MMIO與完整startup/main/linker尚未完成。29 CDC warnings、KEEP屬性critical、physical IO/clock/reset／PNR、長時容量、current BOOT/session與continuous RF/video/sensing仍待驗收。

下一步核對本機generated BD/XSA的address/clock schema（參考架構，不是BOOT身份），建立AXM/HWE decode與clock bridge，接正式ISQ1 target及real BSP single-actor入口／static buffers／IRQ deferred處理。實體mapped bases須明確供應，禁止自動猜測或以CSR type ID判定BOOT。原P3 DCP開檔額度0；新板卡／部署／RF／接線須當次明確授權。恢復先讀[CURRENT_STATUS](CURRENT_STATUS.md)。
