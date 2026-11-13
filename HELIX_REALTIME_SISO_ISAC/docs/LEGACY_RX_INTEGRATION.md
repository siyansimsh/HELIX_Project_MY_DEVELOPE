# 原 legacy ARP/IP/UDP 與 RF upload consumer

後續[同次MAC/C事件](LEGACY_CONTROL_EVENTS.md)已接新PS/HRE與router fault，使用真實RTL mailbox callbacks；本文件舊legacy execution的C scope不升級。

後續[ASCII consumer候選](LEGACY_ASCII_CONSUMER.md)完成原parser負例、完整14命令grammar與6筆保存PS重播；沒有追補為本文件舊RTL execution已執行命令或送達C fault。

後續[新SM CDC／雙向整合](LEGACY_CDC_REVIEW.md)已修正一個真正的Critical CDC-10來源，完成constructed RF-return及限定timing review；下文保存本階段原41fails與RX idle的收據scope，不追補成新版或physical資格。

新隔離 candidate 已把原 MAC RX、shared router、原 `eth_axis_rx`／完整 `udp_complete_64`／`eth_axis_tx`、原 stream-manager AXI registers、cached vendor register slice 與既有 S3 generated XPM FIFO 接成完整離線路徑。RF upload 的 TX fragmenter 使用修正版；stream-manager RX fragmenter 保持原檔且本次 idle。原 production RTL、P3 DCP 與 firmware 沒有修改。

`legacy_udp_candidate.sv` 保留原 top 三個 core instance bodies 的完整 bytes；MAC／PHY／原 top 的 AXI 設定外接，fixture 以明確的 MAC/IP 參數替代設定。UDP TX input idle，原 ARP responder 的實際回覆經原 MAC TX 輸出。此圖的 HRE 僅保存或停住，沒有執行 C actor、DMA 或原 ASCII command parser。

## 兩個 source 問題與證據邊界

原 top 的 header ready 與 payload ready 均含 `no_match_rf || no_match_ps`。兩個 dest ports 10000／10001 互斥，match latch 後即使 selected sink ready=0，這個分支仍為 1。`REFERENCE_READY_LOGIC.json` 是原 source 表達式的 Boolean table，不是原 top 的執行證據，也不是實際 P3 故障定位。

新 `legacy_udp_demux` 在 header handshake 固定 RF10001／PS10000／其他 drain 路由，直到該 payload LAST handshake 才釋放；VALID holes 與未選 sink 的 READY 不改路由。

原 `packet_fragmentation` 的 vendor slice input VALID 未受外部 read enable 約束，output count 另依賴 slice input READY。完整原 stream-manager fixture `legacy_rx_original_003` 觀察到 UDP input 1536 words、RF output 1622 words、hidden captures 86；output 第二個 word 起即偏離 golden bytes。多出的 86 words 與 hidden captures 數一致；原檔 bytes、該次 input/output traces 與負向 oracle 保留。

新 `packet_fragmentation_candidate` 讓內部 slice 與外部 input 共用 accepted-word credit，只以實際 output VALID/READY 更新輸出計數；header config 在 trigger 時 latch，LAST 依所屬 output word 的計數產生。這保留 vendor slice，避免先取走下一次 transfer 的資料。新 full `stream_manager_candidate` 只替換 TX fragmenter，並明確把 TX unused side-info inputs 接 0；RX 不變。Reset 初始化新增 ownership/config/trigger registers；本次只驗 cold-reset model，未取得 warm-reset/physical qualification。

## 當次 bounded mixed burst

| 情境 | 原 MAC 接收 frames | RF input/output | 其他結果 |
|---|---:|---:|---|
| Normal candidate | 22 | 1553 / 1553 words | 2 HRE 完成、20 raw legacy frames、3 PS payloads、1 ARP wire reply |
| HRE sink blocked／control queue fault | 28 | 1553 / 1553 words | control enqueued4/completed2/dropped4/queued2、HRE completed0；20 legacy frames、3 PS payloads、1 ARP reply 維持 |
| Original stream-manager negative | 20 | 1536 / 1622 words | hidden captures86、RF不符；其他18 legacy frames、3 PS payloads與ARP reply可核 |

Candidate 每情境連續送入 14 RF UDP packets、3 ASCII payloads、1 ARP request、1 unknown UDP、1 unknown EtherType，以及2或8個 constructed HRC frames；RF payload 包含 HRC1 字樣，依10001 port留在RF。RX input 不等待各包處理完才送下一包，START 固定lane0，每包 TERM 後兩個完整 idle words，至少16 idle octets再加未使用lanes；這是有界近線速 burst，沒有證明飽和10GbE、無限持續或production速率。

三次 transfer 分別為1536／16／1 words，MSS16／1／1，共113個 output LAST。後兩次資料在前一次完成前已經進入接收路徑；兩次 rearm 之間分別停64 logic cycles，確認沒有越過 credit boundary。第一個 transfer 執行中改寫 MSS/IFG/TS registers，當次輸出仍遵守先前 latch 的設定。RF sink 有初始長停頓與週期停頓，PS/HRE亦有停頓；held data/VALID檢查保留。

每情境的1553 output DATA/LAST逐項等於該次 input frame payload golden，hidden captures為0。20 legacy frames的全部raw AXI bits等於同次MAC輸出中選出的frames，PS payload逐byte核對，ARP reply完整bytes及FCS正確。原MAC、UDP header、RF與PS的關係依frame ordinal與literal bytes，沒有使用附近時間戳推定。

RX／logic-TX的model clocks各6.4ns、相差1.1ns；RF為4.069ns。這些是明確設定的simulation clocks，沒有量測實板clock，也沒有涵蓋非同步頻率漂移、physical reset或CDC收斂。

## 來源、失敗與限制

原 stream-manager cached `fifo_CCD` wrapper 缺少 top使用的`axis_wr_data_count`。本次使用既有 S3 generated wrapper／vendor FIFO RTL，不執行 IP generation。原XCI與S3輸入XCI的component parameters相同；project/runtime parameters不同，不能宣稱兩份完整XCI相同。FIFO depth16／async／3同步stages／DATA64／LAST保留；其 infrastructure 與既有 register slice版本 bytes相同，只編譯一份定義。Cached register slice仍為REG_CONFIG1，與原XCI REG_CONFIG0的既有差異不變。

所有失敗獨立保留：original001在elaboration缺`glbl`、未執行XSim；original002在正緣衍生READY的fixture遇到RF held-word assertion；original003改為負緣驅動READY後完成，保存原fragmenter資料重複的負向結果。新candidate001兩情境通過。另synth001在Vivado啟動前因output/log目錄同名停止，不能算成設計或timing失敗。

後續OOC分別mapping完整legacy UDP/ARP core與完整stream-manager candidate，MAC外接，不能將兩份資源相加當成assembled design，也沒有PNR或physical clock/reset/CDC/25ms資格。Stream-manager原RX支線只有mapping，沒有本次動態驗證。RF/ASCII支線保留原legacy UDP語意；本次未增加其UDP checksum驗證，ASCII內容只交付到PS stream，未執行命令。

兩份OOC皆零blackbox／零DSP：legacy UDP core為1621 CLB LUT／2738 FF／1.5 BRAM tiles；stream manager為920 LUT／1169 FF／2 BRAM tiles。每份153個warnings、Critical0，包含共用vendor source的unused ports、既有undriven USER與部分未接ports，沒有waive。UDP的79 input／258 output bits無IOdelay；stream manager為184／176。UDP unplaced model WNS +4.570ns；stream manager WNS -0.418ns、TNS -11.416ns、41個setup failing endpoints皆在兩個model clocks之間（21與20），各domain內的setup皆為0 fails。保存report顯示VHDL同步器、XPM Gray pointer與reset同步等crossing；尚未逐一核對全部41 endpoints或新增任何clock-group／false-path，不能用mapping PASS宣稱timing已收斂。詳見`MAPPING_REVIEW.json`與原timing reports。

實際router fault尚未送達C actor，FW/DMA actual length/cache/IRQ/ownership、MMIO base與peer endpoint也未綁定。此次queue fault沒有中止legacy RF，不能視為RF_STOP。原P3/實板的CRC或無資料根因仍UNKNOWN；沒有新RF、板卡、部署、NIC操作或P3開檔。

收尾時另外修正新OOC worker的停止流程：monolithic synthesis收到pause/deadline只送停止請求、等待自然wait，不呼叫terminate/kill；Tcl gate同時接受operation root、runner root與component root的停止檔。受控程序模型涵蓋超過原grace的等待，另以8個真實Tcl interpreter processes只執行生成的gate prefix（正常／三種stop各兩個components），沒有啟動Vivado或重跑RTL/OOC。Host089新增test因temporary runtime lock目錄缺漏FAIL，補齊fixture後Host090 584/584 PASS、556pins pre/post一致。此控制流程補正保留原tool execution與舊source archive；目前DUT/TB bytes仍與成功執行相同，不追補成實際測過新版worker的synthesis pause。

入口只接受fresh results root；完成結果不重跑：

```bash
HELIX_REALTIME_SISO_ISAC/scripts/test-legacy-rx --root HELIX_REALTIME_SISO_ISAC/results/NEW_LEGACY_ROOT
HELIX_REALTIME_SISO_ISAC/scripts/synth-legacy-rx --root HELIX_REALTIME_SISO_ISAC/results/NEW_LEGACY_SYNTH_ROOT
```

Resume先讀[CURRENT_STATUS.md](CURRENT_STATUS.md)。本項binding、原負向證據、candidate輸出與OOC見[實驗索引](EXPERIMENT_INDEX.md)及 `results/legacy_rx_integration_validation_001/`。
