# RXR1 的 MAC frame ownership 與 drain 候選

後續已完成[frame／wire deadline與OOC／scoped review](MAC_DEADLINES_OOC.md)：新RTL main3＋unit25＋timeout-bank2、2272條bus paths與452項Host tests通過。下文保留初版owner／drain的實驗範圍，初版未有deadline／OOC的限制不追溯改寫。

新增獨立 `rxm1_mac_boundary` 與 `rxr1_mac_path_candidate`，接既有symbolic RXR1 registers／RXS1、原Ethernet serializer與原始MAC。以保存synthetic FFT output words完成同次三clock整合模擬。沒有重跑FFT、取得新RF資料、修改P3 TX／shared RTL、部署、板卡命令或NIC設定。舊full RX／FCG1 top及其收據保持原樣；新候選尚未接入整板或完成完整FFT＋MAC共同實驗。

## 接線與完成語義

```mermaid
flowchart LR
  R[RXR1 / RXS1] --> S[原 RXM1 Ethernet serializer]
  S --> A[整框 round-robin arbiter]
  L[原 stack 的完整 Ethernet frames] --> A
  A --> M[原 MAC frame FIFO]
  A --> Q[有界 owner FIFO]
  M --> X[原 XGMII / Ethernet FCS]
  X -->|實際 TERM| Q
  Q -->|RX owner 完成數與 idle| R
```

Arbiter第一次呈現有效beat時即鎖定owner，包含尚未handshake的stall；跨valid holes維持grant，到accepted LAST才輪替。每個accepted LAST將owner入列，實際XGMII TERM才按順序出列並增加該owner的64-bit完成數。MAC good-frame pulse僅是入MAC FIFO，沒有當作線路完成。

Owner FIFO預設64格，本次整合刻意只用4格、峰值3格；unit另用2格測full admission backpressure與wrap。新frame開始前須有空格，已鎖定frame可以完成。Enqueued／completed／pending各自記錄。STOP等待選定RX serializer與RX owners排空；排在RX之前的legacy frames須先完成，RX排空後legacy可以繼續。構造legacy Ethernet frames測仲裁，沒有執行實際ARP／control protocol。

Bad TUSER／keep、MAC bad／overflow／underflow、orphan／非法XGMII、owner overflow、counter exhaustion與啟動後reset形成sticky fatal。同edge fault優先TERM，僅保留先前已知completed prefix。Fatal時兩個來源皆fence，包含legacy；沒有auto reset／rearm／跳過丟失owner。Startup reset可接受，之後短reset pulse在clock停住時亦保留；恢復需新instance／lifetime。AXI控制仍可讀fatal bank。

模型內MAC logic／TX／RX／owner共用156.25MHz clock，不能直接接入另一domain的XGMII或status。Fault回RF用兩級registered level同步。新候選尚無OOC／CDC／routed timing資格。Owner記憶體有界；合法valid hole或MAC stall不強行截斷frame，本輪未加入frame-age watchdog，未授予缺LAST／全UDP停鐘的實體進度保證。

## 同次整合與核對

`results/mac_owner_002/rxr1_mac_tb` 的三情境PASS，獨立saved analysis在 `results/mac_owner_analysis_001`：

- 第一window經實際symbolic AXI PREPARE／START／STOP，選12180保存words、12 RXM1 frames，同時另送24個構造legacy frames。
- Cycle77250 serializer已完成12包，MAC僅完成10個RX frames、STOP bank未發布；第12個RX TERM之後，STOP bank才在cycle78350發布，completed=12。
- 同instance新ticket接續sequence2，第二window再12180 words／12 frames；STOP completed=24。最後RX ingress LAST在191608、TERM在192675，差1067 model cycles＝6.8288µs；不是RF delay／NIC根因。
- 正常prefix為24 RX＋24 legacy共48 wire frames，逐byte／owner order及獨立CRC32 FCS全部一致。實際觀察START lane0及lane4，未授予完整DIC／極限吞吐量資格。
- 第25個legacy frame在LAST設bad TUSER：原MAC實際bad_frame=1、未上wire。兩個completed各維持24，MAC faults=0x12；RXR1最後bank有FATAL、沒有QUIET且completed=24。

輸入是同一份保存synthetic grid重用兩次，沒有新FFT／RF量測。以完整bytes／frame ordinal與owner queue綁定，沒有靠附近timestamp配對。Ethernet FCS共48次，CB／TB CRC evaluation與新RF acquisition各0。Saved analysis沒有重跑XSim。

原campaign外層仍FAILED：另一個unit fixture在切換XGMII值的同一delta便讀組合idle，兩項assertion過早。修正fixture取樣點後，只在 `results/mac_owner_units_001` 重跑unit kernel，14/14 PASS，沒有重跑已完成main。

| Unit | Constructed case |
| --- | --- |
| 0 | Stalled grant、valid hole不交錯、round robin、2格full backpressure、wrap／drain |
| 1／2／3 | Bad／overflow／underflow與TERM同edge不加完成數 |
| 4／11 | Invalid keep／bad TUSER |
| 5 | 停clock短reset pulse，復鐘仍fatal |
| 6／10／13 | Orphan TERM／nested START／非法control |
| 7／8 | 構造completed MAX／enqueued MAX，拒絕wrap |
| 9 | 構造lane4 parser邊界；main亦實際觀察原MAC lane4 |
| 12 | 同edge enqueue／pop與owner順序 |

`mac_owner_001` 的XSim在kernel啟動前工具例外，當時沙箱IPv4 socket probe為EPERM。`_002`在允許localhost IPC的Host context成功跑main。不把工具啟動失敗算RTL／CRC失敗；各版本與matching terminal保留。

## P3 DCP 查詢限制

`scripts/synth-rxr1-control --inspect-platform-receipt .../BASE_PLATFORM_LINEAGE_001.json --root results/NEW_ROOT` 已新增managed唯讀查詢。原routed DCP與fresh copy SHA皆 `550d367c58a1dfa2130bb78158cd79014a2c7a4ed597c1c102dc88c69c3e1ed4`，lineage pins均核對，沒有link／synthesis／write_checkpoint／硬體操作。

實際 `results/p3_boundary_query_001` 在open_checkpoint被LDPC cell的 `sd_fec@2018.04` 授權擋住，Vivado rc1、FlexNet -5,357。分類 `BLOCKED_IP_LICENSE_BEFORE_QUERY`，不是RTL／timing FAIL；尚未執行boundary query，沒有TX前後cell inventory，不能聲稱確認實際P3 clock/reset或MAC接點。

DCP zip內embedded HWH timestamp為2026-10-20，早於P3 build；只作metadata observations，不替代linked/routed netlist或P3 TX修補身份。原DCP、11份actual-final-synthesis／8份historical inputs未變。此錯誤與過往restricted host-ID synthesis license案例不同，沒有猜測同一根因或盲目重試。

## 後續門檻

先補owner邊界frame／wire進度deadline、OOC／scoped CDC review；再以可用SD-FEC授權context唯讀query同一pinned P3 DCP，確認實際接點、clock/reset及TX保留條件。接續完整FCG1／FFT＋MAC同次驗證、endpoint immutable binding、physical constraints／PNR與SDK。隔離模擬不是整板overlay。

長RXM1包仍需IPv4 MTU8348，實際fronthaul未選定。Native binary及12TB／25ms gates維持；continuous RF video、物理camera／phone與相干fan RD未完成。新RF、部署、板卡、NIC變更維持當次授權門檻。Pins見[EXPERIMENT_INDEX.md](EXPERIMENT_INDEX.md)，恢復讀[HANDOFF_CURRENT.md](HANDOFF_CURRENT.md)。
