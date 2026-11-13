# Control DMA metadata envelope 候選

reference bare-metal `recv()`只回傳狀態，沒有實收長度或peer tuple；IRQ以`RxDone`發布完成。呼叫端固定提交64-byte capacity後交給ASCII parser。prototype的`u32*`與definition的`u8*`亦不一致。UDP reference直接把payload交給PS AXIS，沒有在前方加入peer metadata；reply IP取自`rx_udp_ip_source_ip`，destination port等於本地TX source port。6份來源、19個line anchors見[DMA control audit](../results/control_envelope_validation_001/DMA_CONTROL_REFERENCE_AUDIT.json)。這些是reference source觀察，沒有認定實際deployed firmware、DMA/cache故障或RF根因；`POLL_TIMEOUT_COUNTER=10`的BSP時間單位尚未核對。

因此本輪新增**獨立control envelope RTL與portable C dispatcher**，把接入HRC1所需的完整封包／長度／peer邊界變成可測契約。沒有修改原DMA driver、ASCII parser、UDP stack或top，沒有直接接入部署。此候選目前只處理專用HRC1輸入，尚未實作與legacy ASCII共用port的分類／仲裁。

## RTL 接入契約

`control_udp_envelope`接收與reference UDP core同類的decoded header及64-bit payload：source IPv4、source/destination ports、UDP length與header VALID/READY，payload DATA/KEEP/VALID/READY/LAST/USER。它在header handshake凍結tuple，之後live header變動不改既有frame。peer/local port以明確parameters綁定，預設0會拒絕；本輪使用TEST-NET `192.0.2.1:42000`及model local port10000，不代表實體endpoint。

只有exact UDP length72、8個full-KEEP payload beats、正確末筆LAST、無USER error及`HRC1` magic才產生envelope。其餘packet先drain到LAST並記rejection；沒有先輸出partial payload、補零或重用舊buffer。frame age包含valid holes與drain，達`FRAME_CYCLES`即停用admission並保留fault；沒有自動reset/rearm。output stall只保留同一筆96-byte bank，DATA/KEEP/LAST穩定，不接受下一header。

單clock候選使用model UDP period6.4ns；reference有`clk=phy_tx_clk`與DMA stream clock接線，但actual P3 net/reset仍未確認。這不是跨domain、實體pulse width或整板timing資格。configuration reset須由外層與service lifetime協調；普通RF quiet reset不能任意用來重啟capture sequence。

## 96-byte HRE1 格式

| Offset | Bytes | 內容 |
|---|---:|---|
| 0 | 4 | ASCII `HRE1` |
| 4 / 6 | 2 / 2 | LE version1／flags1 |
| 8 | 8 | LE capture sequence，從明確FIRST_SEQUENCE開始 |
| 16 | 4 | LE numeric IPv4值，例`0xc0000201` |
| 20 / 22 | 2 / 2 | LE source port／local destination port |
| 24 / 28 | 4 / 4 | payload bytes64／reserved0 |
| 32 | 64 | 實際完整HRC1 request bytes |

flags1只表示本component已核對長度、configured peer與payload geometry/error欄位；不授予RF、BOOT、CRC或phase資格。capture sequence與HRC1 transaction是不同欄位：前者辨識envelope，後者由service lifetime檢查。只有完整accepted envelope消耗capture sequence；rejected packets不消耗。MAX64的最後合法envelope可完整drain，但不wrap或接受下一header。counter carry/MAX測試使用明示constructed seeds，非真實長時間stream。

## C dispatcher 與回覆

`control_envelope.c`接收**實收長度96**與整份envelope，依序核對layout、peer及下一capture sequence，再將原64-byte payload交給既有`hrc_handle`。不能傳DMA capacity代替實收長度，不能由原64-byte裸buffer假造header。短包、錯tuple、重複、跳號或service failure會poison lifetime，沒有重送或自動收養。API須由單一actor呼叫，外層負責DMA/ISR與buffer ownership，不支援同時操作同一state。

reply包含64-byte HRA1、capture sequence及**明確peer IP／peer port／local port**，由外層傳送。不能直接改呼叫舊`sendUDPcmd`：它沒有這個目的tuple契約。若傳送失敗，caller必須呼叫`hrd_send_failed`，之後不再執行新命令。backend失敗仍可產生帶實際error/effect flags的HRA1，再poison；沒有把write uncertainty改成成功。這裡沒有BSP、DMA、MMIO、RF、reset或platform初始化API。

底層register backend目前仍是callback model；`Xil_Out32`／`Xil_In32`本身沒有回傳所需的AXI B/R response與per-operation absolute deadline，尚未提供可上板的backend。Host timeout不證明device取消或RF stop。instance/session沿用HRC1明確lifetime，並非BOOT identity。

## 執行結果

- `control_envelope_001`：14個XSim情境通過，包括captured header＋output stall、short/long/KEEP/USER、四種header拒絕、magic、sparse-valid、missing-LAST deadline、constructed32-bit carry與MAX64。只模擬新control component，沒有重跑FFT/MAC或PHY。
- 同次3個fixture instances輸出6份actual RTL envelopes，共576bytes；Python獨立oracle逐byte核對peer、capture sequence與HRC1 payload，再交給實際編譯的C dispatcher/HRC1 service。22個C checks通過，包括duplicate不重複執行、傳送失敗poison、backend error及exhaustion；register值仍為callback models。
- `control_envelope_synth_001`：單次fresh OOC mapping，427 LUT、1020 registers、黑盒0，無BRAM/DSP。TEST-NET parameters及6.4ns model clock；未place/route、未開原P3 DCP，沒有physical timing／CDC／DMA／25ms資格。原14-scenario simulation與22 C checks沒有重跑。 保留6個output declaration初始化warnings、其他mapping warnings與158input／269output bits無I/O delay；power-up／physical reset binding未合格，不能以source initializer或OOC timing估計當成實板證據。

工具、compile inputs、執行source archive、simulation kernel／C binary與matching terminal分別保存；新增synth-only入口與最終artifact tests的版本差異明列。完整Host回歸及最終source/process seal見[EXPERIMENT_INDEX](EXPERIMENT_INDEX.md)，不把current source SHA追補成歷史execution。

```bash
HELIX_REALTIME_SISO_ISAC/scripts/test-control-envelope \
  --root HELIX_REALTIME_SISO_ISAC/results/NEW_ENVELOPE_ROOT

HELIX_REALTIME_SISO_ISAC/scripts/test-control-envelope --synth-only \
  --root HELIX_REALTIME_SISO_ISAC/results/NEW_ENVELOPE_SYNTH_ROOT
```

入口使用owned runner、persistent pause、source archive與parent matching wait。synthesis在自然phase邊界檢查stop；此單元沒有新增live CLI stop資格。新RF／部署／板卡命令／NIC變更／CRC evaluation均0。

下一步仍需接實際header routing與legacy仲裁、DMA actual length/cache ownership、帶明確目的tuple的TX path，以及deadline-capable truthful bus backend；再與P3 actual clock/reset／地址配置、firmware build identity及當次板卡授權整合。額外P3 query仍待明確授權。完整continuous RF video、single-RX visualization及相干fan RD均未完成。

後續[explicit peer控制回覆與共用MAC boundary](CONTROL_REPLY.md)已將pinned C回覆包成HRT1，接新TX parser/shared serializers/legacy仲裁與既有RXM1 owner，actual XGMII/localhost bytes已核對；實際DMA/firmware、同筆fresh RPC與實體P3整合尚未完成。
