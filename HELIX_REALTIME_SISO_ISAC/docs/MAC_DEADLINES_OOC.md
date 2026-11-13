# MAC owner 進度 deadline、FATAL bank 與 OOC review

本輪接續[MAC owner／drain](MAC_OWNER_DRAIN.md)，新增frame／queue-head期限、registered fault launch，完成新RTL的3個main＋25個unit＋2個timeout-bank情境、OOC與同DCP scoped review。452/452 Host／localhost tests通過。沒有新RF／FFT量測、部署、板卡命令或NIC變更；P3／shared RTL、原native binary與12TB／25ms gates保持。

## 進度契約

`rxm1_mac_boundary` 新增兩個immutable elaboration parameters，經 `rxr1_mac_path_candidate` 傳入：

| 參數／fault | 計數範圍 | 允許結束／更新期限 |
| --- | --- | --- |
| `FRAME_DEADLINE_CYCLES`／bit8 `0x100` | 第一次呈現frame beat起，包含尚未handshake的stall、valid holes及連續non-LAST beats | 自首次offer起N個clock edges內accepted LAST；最後edge仍可成功 |
| `WIRE_DEADLINE_CYCLES`／bit9 `0x200` | 有queued owner時，等待queue head的XGMII TERM | 只在TERM後更新；START、data與新enqueue不更新期限 |

兩者預設1048576個UDP clock edges，最小2。Frame clock持續運作時，未完成frame不能以持續送beats延長期限；queue head不能以其他流量掩蓋失去TERM。到期後不接受late LAST／TERM來恢復健康，不wrap age counters、不auto reset／rearm；保留先前已知completed prefix，fence RX與legacy兩來源。

期限以clock edges定義。156.25MHz模型的1048576 edges為6.7108864ms，不是實測RF／wall time，也不是64格queue的25ms全排空保證。整個UDP clock停住時watchdog不前進，仍需獨立Host deadline；既有25ms gate未放寬，physical SDK callback／停鐘偵測資格未建立。

`boundary/fatal_level` 現為UDP domain retained register。Wrapper再由 `final_fault_level` 在UDP domain合併serializer／MAC faults，才送RF兩級 `final_fault_sync`，first-stage D不直接接跨域組合OR。原symbolic RXR1 word27仍以upper16表示MAC faults：frame timeout在bit24、wire timeout在bit25。這是候選格式，沒有分配新的實板MMIO base。

## 同次模擬證據

`results/mac_deadline_001` 是新RTL版本，原MAC／two-window main3情境與25個unit cases皆PASS；不是重跑舊RF claims。

- Main仍有24 RXM1＋24構造legacy wire frames、48份完整bytes／owner order／獨立FCS核對。First serializer12時MAC10、STOP尚未發布；兩個STOP bank分別等到RX completed12／24。另1個bad legacy frame由原MAC實際丟棄，兩個完成prefix各24不變。
- 14個舊unit情境由新RTL重新驗證；新增11個deadline cases。Stalled first offer／valid hole／continuous beats各在frame budget16到期；missing START、START後持續data、以及新enqueue都不延長wire budget16。
- 最後允許edge的LAST／TERM可成功；晚到LAST不入列、晚到TERM不增加completed。Constructed `wire_age=0xffffffff`不wrap。每case另匯出faults、age、accepted beats／frames、pending及completion，Python核對25份observations，沒有只計PASS字串。

`results/mac_deadline_banks_002` 另有2個fresh symbolic AXI／RXS1／serializer／owner timeout-to-STOP情境：frame期限16與wire期限16分開觸發，完整讀回PREPARE／START／STOP共6個banks。兩份STOP均有FATAL、沒有QUIET、completed0；word27分別含bit24／25，UDP registered fault及RF receiving level皆已觀察。

上述兩個bank情境刻意將XGMII保持idle，沒有instantiate原MAC／FFT、沒有RX input／selected grids、FCS與CB／TB CRC evaluation各0。它們驗證控制端的fault可見性，不當作真正MAC丟TERM／物理停鐘的實驗。第一版 `mac_deadline_banks_001` 因fixture混用constant／未初始化wire declaration而compile FAILED；只修fixture，原失敗保留。

## 實際 OOC mapping

`results/mac_owner_synth_001` 的top為 `rxr1_mac_path_candidate`，不含FFT或原MAC internals；XGMII／MAC status是external inputs。沒有新IP generation或black boxes。

| Mapped resource | 實際數量 |
| --- | ---: |
| LUT／FF | 5152／12273 |
| RAMB36／RAMB18 | 51／2＝52 tiles |
| DSP | 0 |

六項 `Synth 8-11014` non-net output初始化警告保留。另由mapped cell inventory逐顆核對四組64-bit counters、10個fault bits、fatal level與兩組32-bit age registers的INIT0；新增reset event為INIT0 FDPE，final fault launch／兩級receiving FF為INIT0 FDRE。9個retained INIT0 FDPE與vendor FIFO兩個INIT1 FDPE分開，沒有把所有async FF一概要求INIT0。

## 同DCP scoped review

`mac_owner_cdc_review_002` 讀同一mapped DCP，未重新synthesis。19028個normalized cell／type／INIT全部相同，限定15條async launch→first-stage cuts，33 FIFO＋2新receiving FF的ASYNC_REG已核對。Stage-to-stage仍timed，沒有blanket clock groups。

五組bus以actual source-Q／destination-D net identity及每個bit的有效timing path核對，共2272 source與2272 destination：Gray return12、frame pointer12、command200、RF bank1024、UDP bank1024。此top的兩組status source沒有舊full-FFT top的裁剪，不能繼承621／1002等舊width假設。前四組budget4.069010416ns、UDP bundle6.4ns。

Review001誤把UDP bundle也用RF budget驗證，工具rc1，保留1248個partial witnesses、沒有reviewed DCP。修正review Tcl後，002才完整2272；原DCP未改，也未重跑synthesis。這是review方法錯誤，不當作RTL／RF失敗。

最終CDC：Critical0、CDC-3 Info15、CDC-6 Warning1、CDC-15 Warning2260。Warnings並未消失，不聲稱full CDC qualification。Model WNS+0.694ns、WHS+0.047ns，但328 inputs／397 outputs缺I/O delay，沒有physical clock/reset binding、placement／routing、RFDC或實際MAC／PHY介面資格。

可用入口：`scripts/test-platform-mac --owner-boundary --root results/NEW_ROOT`；只跑deadline bank用 `--owner-deadline-banks-only`。OOC用 `scripts/synth-rxr1-control --mac-path --root results/NEW_ROOT`，同DCP review用 `--review-mac-receipt <MAC_OWNER_SYNTH_RECEIPT.json>`。均須fresh roots，沿用owned admission／archive／cooperative stop／matching wait，不能把觀察timeout當成退出。

## 尚未完成

下一步整合完整FCG1／reference FFT＋新MAC fence並做同次Host驗證；本輪尚未修改舊full RX／configured top。P3 DCP query仍受 `sd_fec@2018.04` 授權阻擋，不能以2026-10-20 embedded HWH或reference Tcl替代linked／routed boundary。Physical SDK／new base map、immutable endpoint與MTU8348、整板TX修補保留／constraints／PNR、continuous RF video及相干fan RD均待完成。新RF／部署／板卡／NIC操作維持當次授權門檻。

Source／receipts／SHA／bytes見[EXPERIMENT_INDEX.md](EXPERIMENT_INDEX.md)，恢復讀[HANDOFF_CURRENT.md](HANDOFF_CURRENT.md)。
