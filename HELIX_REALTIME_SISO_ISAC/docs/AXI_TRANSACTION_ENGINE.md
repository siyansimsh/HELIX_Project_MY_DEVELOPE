# AXI transaction engine 與 frozen completion 候選

本文件記錄AXT1 engine階段；後續[AXM1 mailbox/native backend](AXI_MAILBOX_BACKEND.md)已補上symbolic PS-facing frontend與fresh C→RTL→C路徑。下文「未整合」限制指本階段，physical MMIO／firmware與完整網路往返仍未完成。

`axi_transaction_001` 完成22個RTL情境與32份24-word AXT1 bank；native decoder接受19份、拒絕13份。10筆交易直接連到既有FCG1 guard／原VHDL暫存器與RXR1 frontend，包含一筆SLVERR。六份timeout bank在遲到completion後仍保留失敗；另有protocol／reset隔離情境。這補上[HRC1](REGISTER_RPC.md)原先缺少的R/B觀察元件，但尚未提供PS端MMIO mailbox或fresh RPC backend，沒有實板／RF資格。

```mermaid
flowchart LR
  A[Captured logical request] --> B[AXI transaction engine]
  B -->|Single-clock fixture| C[FCG1 guard + original VHDL / RXR1 frontend]
  C -->|Actual R/B handshake| B
  B --> D[Frozen 24-word AXT1 bank]
  D -->|Saved exported bank| E[Native C decoder]
  E --> F[Existing HRC1 C handler]
```

圖中C消費已保存的RTL bank，沒有再次發出bus交易。每份bank明確映射engine tag與新建HRC transaction1；這是schema／回覆語義驗證，不是同一筆fresh Host request往返。沒有PS mailbox、MMIO base、DMA IRQ/cache/length、firmware dispatch或physical endpoint實作。

## 通道與失敗語義

一次只接一筆logical window1..3的完整aligned request，offset小於4096；read需value/strobe0，write需全strobe15。外層必須維持HRC各ABI的offset政策及可信routing。非零nonce明確bind一次，64-bit engine tag嚴格增加，MAX64完成後exhaust，不wrap。nonce與tag是本元件context，不是BOOT／RF tick／下游slave回顯身份。

AXI各VALID提出後，須維持到對應handshake。因此engine的AW/W/AR不會因本地timeout、release或warm-reset notice而撤回；BREADY在AW/W均接受後、RREADY在AR接受後才提出。這依據[Arm AXI規範IHI0022H](https://developer.arm.com/-/media/Arm%20Developer%20Community/PDF/IHI0022H_amba_axi_protocol_spec.pdf)。[AMD PG267 protocol checks](https://docs.amd.com/r/en-US/pg267-axi-vip/AXI-Protocol-Checks-and-Descriptions)亦列出VALID穩定及BVALID前置handshake要求。本次使用自訂fixture/checkers，沒有執行AXI VIP，也不宣稱完整protocol compliance。

接受request後有固定一拍PREPARE；RUN以control clock計算budget，預設上限4096 cycles。最後允許的cycle完成可接受，其後才是late。timeout凍結TIMEOUT結果並poison lifetime，維持原routing、payload與outstanding channels等待遲到R/B；live diagnostics另外更新，原bank不改成成功。已launch的write即使AW/W尚未handshake仍標為可能執行，不能由timeout宣稱無副作用。SLVERR／DECERR是實際completed response，保存原response並poison，不偽造OKAY。EXOKAY及提前／錯誤通道回覆視為protocol fault。

`cfg_resetn`只代表初始configuration／retained warm-reset notice，**不是下游AXI reset或復原命令**。短低脈波在control clock停止時也可鎖存notice；復鐘後凍結RESET_NOTICE，同時繼續保留已提出的VALID。沒有清fault／rearm API，也沒有驗證實體powerup、reset tree、CDC或整板reset期間的通道行為。control clock停止時cycle budget不前進，不保證wall-time或production25ms。

bank需以正確tag release；wrong release會poison但不改原bank。timeout後即使release仍不能接新交易。C decoder同時核對當前live faults，因此原bank已COMPLETE後若發生reset或wrong release，也不允許沿用舊成功。外層仍需提供coherent bank/live-fault讀取，這個PS frontend目前未實作。

## AXT1 bank

24個LE uint32 words，固定96 bytes；不是C native struct serialization。engine輸出為packed words，fixture `.hex`另以文字保存。

| Word | 內容 |
|---|---|
| 0 / 1 | magic `0x31545841`／layout `0x00010018` |
| 2 | outcome：0 COMPLETE、1 TIMEOUT、2 BAD_REQUEST、3 RESET_NOTICE、4 PROTOCOL |
| 3 | flags：bit0 launched；bits1..5 AW/W/AR/B/R mask；bit6 write may execute；bit7 response complete；bit8 valid OKAY read data；bit9 timeout；bit10 reset；bit11 protocol |
| 4..5 / 6..7 | nonce64／engine tag64，低word先 |
| 8 / 9 / 10 | logical window／operation1R2W／byte offset |
| 11 / 12 / 13 | literal value／strobe／budget cycles |
| 14 / 15 / 16 | elapsed RUN cycles／actual AXI response／actual read data |
| 17 | frozen handshake mask：AW1、W2、AR4、B8、R16 |
| 18..23 | reserved0 |

live faults：RESET1、RELEASE2、TAG4、PROTOCOL8、ARGUMENT16、TIMEOUT32、AXI64、BIND128。late response/data與live mask在獨立輸出，不能填回原bank。沒有observed completion時，response word0只是placeholder，必須連同outcome／flags核對，不能單看0當成OKAY。

`axi_completion.c`是pure decoder，不做MMIO、release、retry或取消。它核對literal request/nonce/tag、layout/reserved、COMPLETE、elapsed範圍、完整handshake mask及精確flags；只容許OKAY時live faults0，或actual SLVERR/DECERR時恰為AXI64。失敗不修改data/response outputs。schema不能偵測任意合法範圍內的data變更，也不是cryptographic integrity或實板identity證明。

## 已執行證據

| 結果 | 範圍 |
|---|---|
| 21 unit instances | AW/W先後、R讀取、最後budget edge、6類late timeout、早B、停鐘reset pulse、wrong release、tag replay/carry/MAX64、invalid offset/budget/nonce、EXOKAY |
| 1 actual-target agent | 單一10ns clock；FCG1 ID／CP／bins／seal/readback，原VHDL2 writes/4 reads；RXR1 ID/version、未held INFO的SLVERR |
| 32 frozen banks | COMPLETE20、TIMEOUT6、BAD_REQUEST3、RESET_NOTICE1、PROTOCOL2；8個late completions；native接受19／拒絕13，包含wrong release後原COMPLETE被拒絕 |
| Native與HRC | 沿用未改HRC service，消費保存bank；18個schema/metadata mutations與completion後reset拒絕；沒有新device/MMIO call |
| Saved independent analysis | 逐bank核request與HRA status/effects；六個timeout未被late成功或error贖回；零simulation/native/backend/network重跑 |
| Engine-only OOC | utilization表335 CLB LUT（全logic）、879 registers、0 BRAM/DSP/blackbox；targets、PS frontend未綜合 |

OOC有5條warnings（synthesis摘要先列3條，後續timing／blackbox-empty query再各1條）：unused temporary sequential element、parallel synthesis criterion、flat floorplanning、HD.CLK_SRC未設、空blackbox集合。model10ns clock的WNS+7.935ns／WHS+0.072ns只是unplaced estimate；429input／571output bits無I/O delay，沒有place/route或physical reset/timing資格。沒有開P3 DCP。

Host079完整544/544 PASS，pre/post484source pins相同。runner六個commands與OOC一個command均有matching parent terminal；source archives、工具、kernel、C library、原VHDL與保存輸出皆另存SHA。原shared80／歷史6／protected3／native binary／P3與guard／14 inherited generated post hashes保留，preimages UNKNOWN。

獨立分析第一版誤抄72-byte HRC layout，在初始size assertion即停止；保存原方法與failure closure，改回既有64-byte wire後完成saved analysis。沒有因此重跑RTL／C／DSP。執行收據與方法修正分開保存，見[實驗索引](EXPERIMENT_INDEX.md)。

```bash
HELIX_REALTIME_SISO_ISAC/scripts/test-axi-transaction \
  --root HELIX_REALTIME_SISO_ISAC/results/NEW_AXI_TRANSACTION_ROOT
HELIX_REALTIME_SISO_ISAC/scripts/test-axi-transaction --synth-only \
  --root HELIX_REALTIME_SISO_ISAC/results/NEW_AXI_SYNTH_ROOT
```

僅使用fresh root及既有owned runner／persistent pause／matching wait。上述已完成結果不需重跑。後續需建立coherent PS-facing register frontend、明確fresh tag/nonce/bootstrap與有界C backend，再接firmware/DMA/explicit reply與同筆fresh RPC；physical base、actual P3 clock/reset/AXI window仍UNKNOWN。額外P3唯讀query仍待明確授權。native12TB/25ms未放寬；沒有新板卡／部署／RF／NIC操作，完整continuous RF video及相干fan RD目標仍ACTIVE。
