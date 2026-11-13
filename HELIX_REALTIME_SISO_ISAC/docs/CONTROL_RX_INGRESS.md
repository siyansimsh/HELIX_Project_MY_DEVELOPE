# 原 MAC／IP／UDP 接收與完整控制校驗

`control_rx_ingress_002` 已取代前一階段的固定header注入：fresh Host payload建構為Ethernet/XGMII frame，經原RX MAC、原Ethernet/IPv4/UDP parsers、新完整UDP guard及HRE，再接未改C HCT/AXM/register target與原TX MAC回Host。21個Host requests中8個有效request完成回覆，13個異常／不符契約樣本在HRE與C之前被拒絕。另2個constructed frames單獨驗證回壓，不計入Host或C交易。

這是離線XSim／literal localhost整合。Ethernet headers、FCS與XGMII由fixture明確建構，並非Host NIC或physical fronthaul的實收封包；BSP／firmware／DMA／physical MMIO與RF仍未整合。

```mermaid
flowchart LR
  A[Fresh localhost HRC] --> B[Constructed Ethernet / XGMII]
  B --> C[Original MAC RX frame FIFO]
  C --> D[Original Ethernet / IPv4 / UDP parsers]
  D --> E[Complete UDP guard]
  E --> F[HRE / C HCT-AXM / actual RTL registers]
  F --> G[HRT / shared TX boundary / original MAC TX]
  G --> H[Actual simulated wire bytes / localhost reply]
```

## Source audit 與接收契約

新增三份未改reference pins：`eth_axis_rx.v`、`ip_eth_rx_64.v`、`udp_ip_rx_64.v`，同時納入checkpoint identity。Source audit確認原IP receiver有header checksum驗證；UDP receiver只取出checksum欄位，沒有驗證它。新guard因此在完整payload到齊並校驗前，不向HRE提出任何header或payload。原MAC使用RX frame FIFO／drop-bad-frame，當次bad FCS frame沒有任何MAC AXI output。

Reference `udp_stack_64b_top.v` 的header-ready含`no_match_rf || no_match_ps`；對已知port值，10000與10001互斥，該OR永遠為真。此為pinned **reference source**的Boolean觀察，不證明actual P3 wiring或任何RF故障根因；本輪未修改shared top或legacy routing。新endpoint直接使用各stage真正的ready/valid與完整封包buffer。

`control_rx_ingress.sv`包含可重用的`control_udp_guard`與原parser→guard→HRE組合。只屬dedicated HRC candidate，不可直接替換整個RF／ARP／legacy接收路由。

| 契約 | 新guard要求 |
|---|---|
| Ethernet | IPv4 EtherType、明確LOCAL_MAC |
| IPv4 | version4、IHL5、total length92、protocol17；reserved/MF flags及fragment offset皆0，DF可0或1 |
| Peer／destination | 明確source/destination IP及source/destination UDP ports |
| UDP | length72、完整64-byte payload、8個full-keep beats、正確LAST及無USER error |
| Integrity | UDP checksum非零，pseudo-header＋UDP header＋全部payload的one's-complement sum為`0xffff` |
| Admission | 完整capture→CHECK→header handshake→payload，再由HRE核HRC framing並產生capture sequence |

UDP checksum含IP pseudo-header及UDP payload，驗證方式依[RFC768](https://www.rfc-editor.org/rfc/rfc768)與[RFC1071](https://www.rfc-editor.org/rfc/rfc1071)。IPv4容許checksum0表示未提供checksum；本HRC契約刻意不支援該模式，不能將它描述為普遍無效的IPv4 UDP。此checksum不是認證或加密。

Guard保留8×64-bit payload，header欄位於handshake固定；output stalls期間資料與欄位保持不變。Frame budget預設256個model cycles，包含valid holes；無LAST timeout會poison並HALT，不猜測下一frame邊界。一般完整的格式／tuple／checksum拒絕則drain後返回IDLE，不消耗HRE／C序號。64-bit counters有exhaustion guard，不能用它們推論BOOT或RF tick。

拒絕bits：FORMAT1、TUPLE2、CHECKSUM4、NO_CHECKSUM8、KEEP16、USER32、LENGTH64、TIMEOUT128、EXHAUST256。原parser errors與MAC bad FCS另行觀察，不混成同一checksum失敗。

## 當次證據

| 層級 | 分母與結果 |
|---|---|
| Host requests | 21份fresh localhost payload，明確建構為21個Ethernet/XGMII輸入；8reply／13expected no-reply |
| MAC/IP/UDP | 20個Host frames通過MAC FCS，1個bad FCS被丟；再1個IP checksum錯誤被原IP parser丟棄，19份actual UDP headers被保存核對 |
| 新guard | 8個Host packets通過、11個不符契約packets拒絕；拒絕時沒有HRE／C／backend交易 |
| C／reply | 8HRE／8actual register transactions／8HRT／8control wire／8Host replies；case1前13個拒絕後，valid request仍為HRE/C/engine tag1 |
| Backpressure unit | 額外2個constructed frames，HRE output先stall再排出；兩個payload與sequence1/2保持，0Host／C／target交易 |
| Shared TX | 10個actual TX wire/FCS＝8control＋1saved constructed ARP＋1saved synthetic RXM1 packet，wire bytes等於selected MAC input加FCS |

13個拒絕樣本：bad FCS、bad IP checksum、bad UDP checksum、zero UDP checksum、fragmented、wrong destination/source IP、wrong destination UDP port、truncated payload、UDP length71、wrong destination MAC、non-UDP IP protocol、wrong EtherType。除了bad FCS，其餘都重新產生正確Ethernet FCS，避免由MAC提早丟棄而假冒UDP校驗成功。Checksum錯誤、合法但不符合此endpoint tuple／policy的frame分開分類。

獨立saved analysis核683個fixture commands，逐筆驗證input Ethernet bytes、actual MAC AXI body、parsed header、HRE、PS stage/bank、HRT與Host reply；不以timestamp近似配對。所有13個拒絕區間都只有一個RX fixture command，沒有C/MMIO callback；最後valid frame的capture sequence與engine tag仍為1。分析沒有新simulation/native/network/target交易。

`001`因新fixture的incoming array與saved RX background array同名，停在compile FAILED／0XSim，原收據保留；`002`只修fixture命名後PASS。既有C、MAC、IP/UDP references與其他RTL不改。新standalone synthesis entry在normal執行後才加入，normal編譯的DUT/C/fixture inputs仍與current相同；entry／manager版本與source archives分開保留。

## Mapping、時間與資格

新endpoint（原RX parsers＋guard＋HRE）OOC utilization為1510 CLB LUT＝1470logic＋40memory、2529registers、0BRAM/DSP/blackbox；MAC及PS/AXI/C都在外部。保留15warnings：reference formal parameters3、原HRE output initializers6、unused temporaries2、parallel criterion1、DF input無load1、HD.CLK_SRC未設1、空blackbox集合1。DF不參與拒絕條件是明確政策，並非漏接fragment offset。

Model10ns unplaced WNS+7.637ns／WHS+0.069ns只是estimate，77input／437output bits無I/O delay。沒有placement／routing／physical reset／CDC或整板timing資格，沒有開P3 DCP。

8份Host回覆wall time105.888～939.049ms，全部超過production25ms。File IPC idle期間model clock gate，C的microseconds不包含Host等待；absolute10s只屬fixture。Native12TB／原Client25ms gates未改。

Host082完整562/562 PASS，513source pins pre/post相同：原500中498保持、checkpoint新增3refs與runner entry兩檔改動；新增10個child source files及3個existing reference pins。714global registry皆STOPPED_WITNESSED／owned0。Shared80／歷史6／protected3／native binary／P3與guard／14 inherited generated post hashes保持，preimages UNKNOWN；新CB/TB CRC、PHY encoder/decoder、板卡、RF、部署及NIC操作皆0。

```bash
HELIX_REALTIME_SISO_ISAC/scripts/test-control-rx-ingress \
  --root HELIX_REALTIME_SISO_ISAC/results/NEW_CONTROL_RX_ROOT
HELIX_REALTIME_SISO_ISAC/scripts/synth-control-rx-ingress \
  --root HELIX_REALTIME_SISO_ISAC/results/NEW_CONTROL_RX_SYNTH_ROOT
```

入口fresh root、owned runner／persistent pause／matching wait保持，已完成結果不重跑。收據、pinned references、source audit、identity analysis與warning/timing review見[實驗索引](EXPERIMENT_INDEX.md)。後續需保留RF／ARP／legacy receive routing並處理control回壓／滿queue，補DMA actual length/cache/IRQ/buffer ownership及firmware/MMIO binding。[P3 actual接點](P3_BOUNDARY_CURRENT.md)已盤點clock/net與TX invariants，兩個MAC aliases仍待離線追查；physical base、candidate reset/CDC與整板PNR未完成，額外query額度已用完。完整continuous RF video／visualization／相干fan RD尚未完成，goal ACTIVE。

## Shared raw MAC routing接續

[Shared control RX](SHARED_CONTROL_RX.md)已在同一個原MAC RX後新增router，再進本endpoint；原本專用endpoint的code保持。新case共21Host/8reply/13未受理，其中1MAC/1IP/8guard/3legacy分類，另5legacy及2stall frames；原本001/002的1/1/11拒絕分母維持。8raw legacy frames逐拍保留，原legacy consumers仍外接，完整整板／continuous stream不列PASS。
