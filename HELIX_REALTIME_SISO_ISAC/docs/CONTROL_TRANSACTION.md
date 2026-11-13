# 同筆 HRE／C／AXM／HRT／MAC 控制交易

本文件記錄decoded UDP boundary階段；後續[原MAC RX/IP/UDP與完整校驗](CONTROL_RX_INGRESS.md)已在離線fixture補上原接收parsers。下文RX parser未整合指本階段，physical routing／DMA／firmware/MMIO與production25ms仍未完成。

`control_transaction_001` 已將新localhost request送到RTL HRE capture、C dispatcher/HRC/native AXM backend、實際RTL mailbox與register target，再將同筆C回覆經HRT、共用MAC boundary與原MAC輸出，最後把wire中實收的HRA payload送回原Host socket。13個requests中12份HRE、11筆backend交易、12份packed HRT、11份control wire/Host replies；另2筆明確無回覆。這是**decoded UDP boundary起點的Host／XSim fixture**，未含upstream RX MAC／UDP parser、actual DMA／physical MMIO／firmware或RF。

```mermaid
flowchart LR
  A[Fresh localhost HRC] --> B[Explicit fixture header mapping]
  B --> C[RTL HRE capture]
  C --> D[C HCT / HRD / HRC / AXM]
  D --> E[PS AXI mailbox / AXT1]
  E --> F[FCG1 + original VHDL / RXR1]
  F --> E
  E --> D
  D --> G[HRT / RTL serializers]
  G --> H[Shared legacy-RXM1 boundary / original MAC]
  H --> I[Actual XGMII / FCS / HRA bytes]
  I --> J[Literal localhost reply]
```

兩個localhost socket均使用實際bind的ephemeral ports，收到的peer必須與該client相同。RTL/C則使用明確固定的fixture tuple：peer192.0.2.1:42000、local198.51.100.2:10000；每筆保存兩者mapping。這不證明actual fronthaul tuple，也不保留實體PHY或wire spacing。回送給Host的是實際XGMII frame解出的payload，並非直接將C output送回。

## 可重用的 C service

`control_transaction.c/h`將既有、未修改的HRD/HRC/AXM/HRT實作接成單一actor。Caller提供獨立、足夠大小、生命週期完整的state/service/dispatch/backend buffers，以及instance/session/first sequence/peer。AXM須先完成fresh explicit binding；HCT初始化以既有AXM診斷拒絕已用tag、view、fault、attempt或bank，避免在已執行交易的backend上重設HRC sequence。這不是BOOT或實板lifetime證明。

| API | 行為 |
|---|---|
| `hct_size` / `hct_init` | 初始化C glue，綁`axm_clock`與`axm_exchange`至原HRC，再初始化HRD；不配置physical base、不執行DMA/network |
| `hct_handle` | 輸入actual received length；HRD核完整HRE後執行一次HRC/AXM，再純序列化96-byte HRT。成功才寫output及capture sequence |
| `hct_tx_complete` | 外層對明確capture sequence回報fault-free TX completion。matching完成才清pending；不是peer ACK，也不能只用payload LAST／DMA提交當成wire完成 |
| `hct_diagnostics` | 不做I/O，保存sticky fault、pending與最後capture sequence |

一次只容許一份pending reply。Pending期間的新handle、reentry、wrong/failed completion、格式錯誤或不可信response會poison，沒有retry／rebind／fault clear。已產生的錯誤HRA仍可完成其唯一pending TX，fault保持。輸出失敗時保留caller原output/sequence；`hct_handle`不會發布半份HRT。實際buffer ownership、DMA IRQ/cache/actual length與hardware TX attestation仍需platform owner實作。

Fixture在MAC TERM、owner idle、frame FCS及HRA bytes全部核對後，才呼叫matching `hct_tx_complete`；其中negative case另故意送錯sequence。Capture sequence是本地context，MAC不會替它回顯身份；同筆關係由literal bytes、C context、PS request sequence與實際MAC input/wire共同證明。

## 當次分母與錯誤

| 情境 | Requests / backend / control wire | 結果 |
|---|---|---|
| Normal FCG1配置及RXR1讀取 | 7 / 7 / 7 | ID、CP/bins write、seal、CP readback及RXR1 ID/version；原VHDL2writes/3reads |
| Actual RXR1 SLVERR | 1 / 1 / 1 | 未held INFO讀取得actual response2，HRA status0/effects3；後續poison，不能當OKAY |
| Write timeout＋late SLVERR | 1 / 1 / 1 | constructed target；原TIMEOUT bank不被late response2改成成功，HRA status6/effects1 |
| Completed write後送出失敗 | 1 / 1 / 0 | 原VHDL寫入1次、C completion_seen1；HRT已產生但未送MAC，Host預期timeout，沒有重送 |
| Injected wrong RTL header peer | 1 / 0 / 0 | ingress rejected1，無HRE／C dispatch或target bus，Host預期timeout |
| Wrong HRC session | 1 / 0 / 1 | valid HRE，HRA status3/effects0；未提交AXM |
| Pending handle及wrong TX completion | 1 / 1 / 1 | first reply實際送出；額外pending handle零新I/O，wrong completion後fault1/pending1保留，不自動恢復 |

合計13個fresh network requests、12次C dispatch、11筆backend交易、12份HRT packings、11份DMA/control wire與Host replies、2個expected no-reply。11筆backend中10筆連到reference FCG1/原VHDL/RXR1，1筆是明示constructed late-response target。

正常case另同時送1個saved constructed ARP與1個saved synthetic RXM1 packet，共13份actual wire/FCS。兩者只屬background，沒有新grid、FFT、PHY encoder/decoder或CB/TB CRC。每frame source tag保持不變，actual wire逐byte等於所選MAC input加FCS；payload LAST均早於control TERM。MAC的RX輸入保持idle，未驗證incoming Ethernet/FCS/IP/UDP parser。

獨立saved analysis核對1018份fixture commands：Host HRC→HRE literal request/tuple/sequence→10-word PS stage→AXT1 bank→C HRA/HRT→actual DMA→MAC frame→Host bytes，依明確sequence區間配對，不用附近timestamp推定。Saved analysis沒有新simulation/native/network/target交易。

7個新API負向檢查包含5次fault後handle零新I/O、1次pending handle拒絕與1次拒絕在used AXM上重設HRC；另在完整Host回歸以保存的26筆bootstrap PS transcript執行新的C-only short-envelope failure injection，確認output/sequence不變、fault1與零backend I/O。這個unit不是新RTL或fresh network transaction。

## 時間、工具與限制

Fixture clock10ns，在file IPC等待時gate，因此C的model microseconds不涵蓋Host等待。Host用另一個absolute10s fixture budget；11筆有回覆的當次wall time為40.268～825.229ms，**全部超過production25ms**。既有Python Client/native12TB/25ms未改，也未接此fixture；本次通過不能授予production25ms、continuous RF或穩態效能資格。

GCC C11 strict warnings＋UBSan編譯6份native C sources，C compile零警告。XSim保留10個既有output initializer warnings及6個reference unsized-zero `tid/tdest`寬度warnings；沒有修改原RTL或waive。Runtime檢查unknown、fault、counter、whole-frame ownership與FCS；這不證明physical powerup/reset。輪詢不存在IPC檔案的warnings另記錄，不能視為RTL或RF錯誤。

本輪沒有新增production RTL或做synthesis；既有blocks各自的OOC保持，不能將其總和當成這條新fixture的整板mapping／CDC／routed timing。Original MAC僅同width64、PTP off、單model clock；actual P3 clock/reset/base/endpoint、physical MMIO hooks、BSP/firmware build、DMA/IRQ/cache及RX parser仍未合格。

Host081完整556/556 PASS，500source pins pre/post一致；新執行499pins/303child copies，之後新增1個artifact/native test source。702global registry全STOPPED_WITNESSED／owned0。Shared80／歷史6／protected3／native binary／P3與guard／14 inherited generated post hashes不變，preimages UNKNOWN；無新板卡／RF／部署／NIC操作或額外P3開檔。完整continuous RF video／visualization／相干fan RD仍未完成，goal ACTIVE。

```bash
HELIX_REALTIME_SISO_ISAC/scripts/test-control-transaction \
  --root HELIX_REALTIME_SISO_ISAC/results/NEW_CONTROL_TRANSACTION_ROOT
```

入口只接受fresh root並使用既有owned runner／persistent pause／source archive／matching wait。已完成結果不重跑。收據、身份分析、warning/timing review及source/process audit見[實驗索引](EXPERIMENT_INDEX.md)。下一步優先追actual RX MAC/IP/UDP header與payload來源至HRE的整合，再補有界DMA/IRQ/buffer ownership與firmware/MMIO binding；額外P3唯讀query仍待明確授權，板卡／部署／RF／接線維持當次授權門檻。

[Shared RX路由接續](SHARED_CONTROL_RX.md)以未改HCT/C/AXM/backend/target完成21Host/8reply及8legacy frames逐拍保留。Router fault目前僅RTL輸出與endpoint cancel連結，尚未送達實際firmware/C caller；已forward的request不能因無Hostreply而重送。

[C 外部 fault candidate](CONTROL_EXTERNAL_FAULT.md)另外提供 `hct_external_fault`：79 個 C actors／75 個 callback 注入位置，以保存 mailbox 回應重播驗證 sticky poison、pending identity 與唯一 matching completion。原 HCT bytes 與既有 MAC executions 不變；實際 router fault 送達、firmware 與 DMA 仍未綁定。
