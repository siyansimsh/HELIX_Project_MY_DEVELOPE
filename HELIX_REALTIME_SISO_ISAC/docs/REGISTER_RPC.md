# SDK 控制來源與 HRC1 候選

目前工作樹的 SDK `cmd_manager::writeReg` 以 `sendCmd(..., false)` 送出 ASCII 命令，沒有裝置 ACK；`readReg` 只接四個 LE 資料 bytes，沒有 request ID、address echo 或 AXI response。`udp_socket` 的預設 receive timeout 是200,000us，API沒有每筆absolute deadline。bare-metal reference的`writeReg`呼叫`Xil_Out32`後返回，`readReg`才呼叫`sendUDPcmd(value)`；`process_request`仍走64-byte receive buffer與ASCII parser。來源8份及15個line anchors見[SDK source audit](../results/register_rpc_validation_001/SDK_CONTROL_SOURCE_AUDIT.json)。這是reference source觀察，deployed firmware身份仍UNKNOWN。

因此不能將SDK send成功或四個資料bytes包裝為`Reply(..., response=0)`，宣稱FCG1/RXR1接受了AXI交易。HRC1是新增的獨立控制協定候選；沒有legacy fallback、physical address或RF API，也沒有接入原bare-metal parser、原native executable或現有bitstream。

## 64-byte LE 契約

request與reply都是固定64 bytes，沒有padding、host native struct layout或可變長JSON。magic分別為`HRC1`、`HRA1`。Python與portable C以相同wire格式互通。

| Offset | Bytes | Request | Reply |
|---|---:|---|---|
| 0 | 4 | `HRC1` | `HRA1` |
| 4 / 6 | 2 / 2 | version1／operation1=read,2=write | exact echo |
| 8 / 16 / 24 | 8 each | instance／session／transaction | exact echo |
| 32 / 36 | 4 each | logical window／aligned byte offset | exact echo |
| 40 | 4 | write value，read為0 | read data，write為0 |
| 44 | 4 | write full WSTRB15，read為0 | backend AXI response0..3 |
| 48 | 4 | remaining relative budget1..25000us | service status |
| 52 | 4 | reserved0 | bit0 backend attempted，bit1 response completed |
| 56 / 60 | 4 each | reserved0 | reserved0 |

logical windows：1=FCG1、2=RXR1、3=ISQ1；C handler僅接受各ABI已定義的read/write offsets，禁止跨window、unaligned、未知offset、partial strobes及physical absolute address。它不配置實板base，也不驗證實板上確有對應register map。

service status：0=正常完成、1=request schema、2=instance、3=session、4=sequence、5=access policy、6=backend未提供可信response、7=deadline、8=service faulted/reentry、9=clock錯誤。正常完成必須effects=3；非零AXI response會回傳實際response並poison lifetime，不能改成OKAY。echo來自service，而非AXI R/B channel自己回顯位址。

`hrc_init`須由外部明確傳入非零instance/session；沒有自動綁定、Host時間猜nonce、讀舊檔收養或BOOT identity推論。每個lifetime transaction從1開始、跨所有windows嚴格逐一遞增。接受後先消耗序號再呼叫backend；duplicate、跳號、錯誤或不確定write不會重送。沒有retry cache或自動rebind/reset；重新初始化需要外部另行建立、核對新的lifetime。

## Deadline、失敗與保存

Python `Client`目前只接受`HOST_LOOPBACK_MODEL`與literal `127.0.0.1`，physical scope在建立socket前拒絕。它使用connected nonblocking UDP、一個absolute Host deadline，最多5ms一段等待以檢查stop，不延長deadline。逾期、錯echo、legacy四bytes、oversize/truncation、schema錯誤或stale queue會poison owner，後續零新I/O。Client與service都是單一actor，不支援copy/reentry或多thread共享。

service以自己的clock與request剩餘relative budget建立backend deadline；不把Host monotonic clock當成device clock。backend必須自行執行deadline並提供可信R/B response；C handler不能中斷blocking callback。僅用`Xil_Out32`或send成功不足以實作這個callback。Host timeout不等於device取消，late completed write仍保留attempted/completed資訊。此候選沒有實體out-of-band cancel；RXR1 best-effort cancel若transport已poison將被拒絕，RF stop保持UNKNOWN。

Client只保留一筆bounded attempt，包括原request/reply bytes、sequence、observed timing、sent與write uncertainty；owners另將其既有barriers落盤。進入`send()`前即將write標為可能已執行，因此send exception也不會被誤寫成確定無副作用。raw transport trace需要外層保存，不取代完整power-loss或跨process resume qualification。

## 已執行範圍

`register_rpc_003`用GCC C11、strict warnings與UBSan編譯portable C service，由Python經ctypes呼叫同一handler；11個C service checks及13個實際localhost checks，共24/24 PASS。register backend是明示callback models，沒有RTL／實板bus。這些checks含重複write只執行一次、wrong lifetime/offset/sequence、partial strobes、AXI error、backend error/reentry/late、舊四byte reply、oversize、stale/duplicate reply、stop及lost-write-ACK。lost ACK實際觀察backend一次、Host timeout、零重送；等待時間只是Host scheduling觀察，不是hard real-time保證。

同次FCG1 owner configure/verify完成28筆實際UDP交易，RXR1 open/PREPARE與完整frozen bank完成83筆，barriers使用真實file/directory fsync。此處bank值仍為callback model，不是新FPGA observation、CRC或RF。各phase保存實際sink耗時；一輪成功不能授予production25ms資格。

版本原位保留：001的23checks有兩個ERROR，FCG1已完成19筆I/O、最終ready-observation fsync超過25ms而拒絕PASS；RXR1已完成83筆但測試誤把bytes當`Status`。002改用`Status.decode`並分開記錄owner完成／deadline拒絕，24checks PASS。003再加入send exception仍保留write uncertainty的修正，24checks PASS。失敗沒有追補成新版PASS，也沒有放寬native12TB／25ms gates。

完整Host回歸及source/process seals見[EXPERIMENT_INDEX](EXPERIMENT_INDEX.md)。新增的C/H inputs已納入checkpoint identity；當前恢復仍以本機Handoff與實際收據為準。

```bash
HELIX_REALTIME_SISO_ISAC/scripts/test-register-rpc \
  --root HELIX_REALTIME_SISO_ISAC/results/NEW_REGISTER_RPC_ROOT
```

只允許fresh root；入口使用既有owned runner、persistent pause、source archive與matching parent wait。沒有新增live CLI stop測量；上述等待中stop是實際localhost callback觸發，不能稱為板卡停止驗證。

下一步需要將候選接入可辨識build的firmware dispatch，核對DMA長度／peer／endpoint及deadline-capable bus primitive，再與actual P3 clock/reset、address allocation、BoardLease與deployment/session gates整合。ISQ1 C++ adapter尚未接此Python client；FCG1沒有device nonce/frozen bank的限制仍在。額外P3 query待明確授權，所有新板卡／RF／部署／NIC操作均未執行，continuous RF video與相干fan RD仍未完成。

後續[Control metadata envelope](CONTROL_ENVELOPE.md)已將新RTL完整96-byte輸出接入portable C dispatcher，保留exact length／peer與明確reply tuple；尚未接原DMA/ASCII或實際TX，原SDK/實板/25ms限制保持。

新增[AXI transaction engine／AXT1 decoder](AXI_TRANSACTION_ENGINE.md)可保存實際R/B handshake及未完成write的不確定狀態；22個RTL情境／32 banks、既有FCG1/原VHDL/RXR1的10筆單clock交易與engine-only OOC已完成。該輪C只消費保存的RTL bank；後續fresh路徑見下段，既有SDK仍未取得新的device ACK能力。

後續[AXM1 mailbox/native backend](AXI_MAILBOX_BACKEND.md)已補上fresh C HRC→symbolic PS AXI mailbox→AXT1/實際register target→C回覆，10筆取得target response（含SLVERR）、5筆backend拒絕，15RTL units及550 Host tests完成。Physical MMIO hooks／firmware仍未接；故障後診斷可能已保存target completion，即使HRC status6/effects1也不能推論write未執行。

新增[HCT同筆控制 service](CONTROL_TRANSACTION.md)已將HRE→HRD/HRC/AXM→HRT/原MAC串成13requests的localhost fixture：11wire/Host replies與2expected no-reply，used AXM不允許重設HRC sequence，pending/wrong TX completion與send failure均阻擋重送。Host081556/556；該輪RX MAC/UDP parser尚未接，後續見下段，physical SDK仍未完成。40～825ms fixture wall time超過原25ms，沒有放寬Client或native gates。

後續[原RX MAC/parsers與UDP guard](CONTROL_RX_INGRESS.md)已把header來源接到完整Ethernet/XGMII：21Host requests中8reply、13拒絕在HRE/C前，壞封包不消耗交易序號。原UDP parser只取出checksum，新guard收齊64bytes後校驗再放行；Host082562/562。Physical SDK／DMA／MMIO與RF/ARP/legacy共用路由仍未接，25ms資格保持未驗證。
