# Platform 來源接線、MAC 尾端與整合契約

後續已完成[獨立RXR1／MAC owner-drain候選](MAC_OWNER_DRAIN.md)：同次main3情境、48 frames／FCS與14個unit cases通過。[新SD-FEC診斷](SDFEC_P3_DIAGNOSTIC.md)已使原pinned P3 DCP唯讀open成功，接點query因Tcl object型別錯誤中止，額外一次唯讀query待授權；實際linked boundary仍未確認。另有[FCG1 Host設定前置](FCG1_HOST_CONTROL.md)完成四個actual AXI情境，未接實板SDK。下文保留原source-audit／saved-MAC-replay範圍與收據語義。

本輪完成20份 pinned platform／SDK／MAC sources 的唯讀盤點，以及原始64-bit MAC 的獨立 XSim。沒有 source reference Tcl、開 Vivado project、改 platform top／共用 RTL、部署、板卡命令、RF 或 NIC 設定。實際使用中的 BOOT／clock/reset／fronthaul 身份仍 UNKNOWN。

## 必須保留的基底

`fpga/HELIX.tcl` 是可追溯的 reference architecture，不能單靠它重新建整板並聲稱保留已完成的 P3 TX 修補。已另外核對 `research/HELIX_P3_INTEGRATED_BUILD_20261110_001` 的11份 actual-final-synthesis inputs與8份 historical inputs，SHA／bytes均符合原紀錄；其 `build/candidate_routed.dcp` SHA為 `550d367c58a1dfa2130bb78158cd79014a2c7a4ed597c1c102dc88c69c3e1ed4`，符合 artifact receipt。

上述 manifest 的 `ISOLATED_OFFLINE_BUILD_NOT_DEPLOYED` 是歷史紀錄欄位，不是目前板卡狀態。這次沒有打開該 DCP，尚未從它查出實際 RX／clock／reset／AXI／MAC boundary。下一個 platform 步驟須從這份 pinned P3 lineage查起，保留 TX buffer／upsample／控制與既有 RX 修補，再插入新 RX path；不能把 reference Tcl、同名 cell 或 Git HEAD 當成 deployed identity。

## Reference 接線與位址

`PLATFORM_SOURCE_AUDIT.json` 保存每個觀察的完整 archive descriptor、line與原文。下列均指該 pinned source graph。

| 邊界 | Source observation |
| --- | --- |
| ADC input | RFDC `m20_axis/m21_axis` → `rx_blocks/s00_axis/s01_axis` |
| 前處理 | AGC → CFO → filter x8 → SSB → AXIS switch S00/S01 |
| FFT input | Switch M00/M01 → 原 FFT s00/s01 |
| FFT output | 原 FFT m00/m01 → Switch S02/S03；RX7.2x選 M08/M09←S02/S03 → combiner |
| Legacy export | combiner → controlled buffer → stream manager RF FIFO／`rx_init` gate → UDP payload |
| FFT clock | MTS ADC clock，實際source是 clock wizard `clk_out2`，requested245.76MHz |
| Legacy buffer clock | MTS DAC clock `clk_out1`，與上游 FFT 使用不同輸出；不能由同頻推定同 domain 或 async |
| Config AXI | PS `pl_clk0` requested100MHz；原 FFT設定與data clocks分開 |
| UDP/MAC logic | `clk=phy_tx_clk`、`rst=phy_tx_rst`，source註記156.25MHz |
| Auxiliary | PS `pl_clk1` requested125MHz |

Data reset與設定 AXI reset各有獨立接線；新 FCG1需要區分 immutable configuration lifetime和quiet data reset。Source中的 reset polarity、同步 release、上游 valid／marker與 GPIO enable行為，仍需在 pinned P3 DCP boundary上確認，不能直接套 OOC model。

原 FFT wrapper 的 `m00_axis_tready`、`m01_axis_tready` 各只出現於port declaration，沒有被其 datapath使用。Legacy controlled buffer則固定回 ready=1，但實際寫入由 `wr_en & tvalid` 控制；stream manager另有 `rx_init_s` gate。這些事實不提供無條件連續資料保存資格。

Reference Tcl共31條 address declarations，按同一address space檢查無重疊；其中 FFT window為 `0xB0007000`／4096 bytes。這是source map，沒有當作實板read/write授權。RXR1／ISQ1的新 physical windows仍未分配，不猜可用位址、不從歷史 LDPC頁補造 BOOT身份。

`radio_control::set_rx_ofdm_param` 只寫原 R1／R2，沒有 FCG1 SEAL；`changeRXsplit` 的 RX7.2x路由保留MI0←SI0、MI1←SI1、MI8←SI2、MI9←SI3。Legacy streaming API同時配置stream manager與UDP MSS，不能只改一個MSS便當成支援新 RXM1。完整函式span見 `SDK_SOURCE_MAP_001.json`，未執行任何SDK或板卡命令。

## 正確的 Ethernet 插入點

目前 candidate輸出是完整 Ethernet frame（含 Ethernet/IP/UDP headers，未含FCS）。原 `udp_stack_0/s00_axis` 接的是 UDP payload，且2-bit TUSER選10000／10001／10002 port。兩者不能直接相接，否則會再次封裝headers。

可審查的插入位置是在原 stack內：

```mermaid
flowchart LR
  L[原 ARP/control/IP eth_axis_tx frame] --> A[待實作 whole-frame arbiter]
  N[新 RXM1 Ethernet frame] --> A
  A --> M[原 MAC frame FIFO]
  M --> X[原 axis_xgmii_tx_64 / FCS]
  X --> P[XGMII / PHY尚未驗證]
  A --> Q[待實作 bounded frame-owner ledger]
  X -->|實際 TERM / owner| Q
  Q --> F[待整合 RXR1 STOP final fence]
```

這是 `PROPOSED_NOT_ELABORATED` contract，並未宣稱 arbiter／owner queue或platform overlay已實作。需保持frame grant在stall時穩定、不交錯beats、保留ARP／control活性；owner須跨MAC FIFO按明確frame順序綁定實際XGMII completion。Bad／overflow／reset／counter exhaustion須留下sticky fault，不能在遺失owner後自動恢復健康計數。原 RXR1 STOP還沒有納入這個 MAC尾端。

## 本輪真正執行的 MAC／FCS 證據

`scripts/test-platform-mac --root results/NEW_ROOT` 使用 owned preflight／archive／matching wait。Actual root為 `results/platform_mac_001`，4個 XSim cases PASS。明示編譯7份原始MAC dependencies，無修改／下載／替換vendor RTL。

Input是前一輪保存的24份 synthetic FFT Ethernet frames，來自兩個grid／epoch windows，24888個64-bit beats。不是新acquisition、ADC或完整FFT重跑。原 `eth_mac_10g_fifo` 配置同reference：64-bit、padding/DIC啟用、min64 bytes、TX/RX FIFO_DEPTH9000、frame FIFO啟用；logic／TX／RX clock共用6.4ns，RX input持續idle、PTP關閉。不同width、32-bit XGMII、PTP分支未合格；此repository沒有提供被停用width-adapter分支所需的 `axis_adapter.v`，本輪沒有補造它。

24份正常frames在實際MAC input accepted trace與XGMII output之間逐byte一致，包含同一nonce／epoch／sequence／packet index。Python另獨立以CRC32核對24個Ethernet FCS，輸出均為原frame＋正確4-byte FCS。這是Ethernet FCS驗證，CB／TB CRC evaluation仍為0。

同次source ingress LAST第24筆在cycle52800，當時XGMII完成23 frames、沒有active frame；第24份真正TERM在cycle53745。兩端以完整bytes與explicit frame ordinal綁定，非靠附近時間配對。差945個model cycles，即6.048µs。這只量到保存frame的MAC replay尾端，沒有同次RXR1 STOP命令，實際STOP回應時差為 `NOT_MEASURED`；不能把這個差值稱為RF delay或NIC根因。

正常prefix後另送1份明示bad-TUSER replay、1份構造17000-byte oversize frame。Input LAST共26，MAC good24／bad1／overflow1，XGMII只見24份正常frames，兩個負向frames未上wire。FIFO的elaborated address span為16384 bytes，並非實測最大合法frame上限。所有24個觀察到的 START都在lane0；lane4行為未由本次trace覆蓋，沒有宣稱完整DIC或極限吞吐量驗證。

原full RX收據的 `mac_fcs_verified=false` 保持原樣；本輪MAC結果另存，不能追補成原full RX的同次端到端資格。PHY／PCS/PMA／transceiver、RX MAC、ARP/control混合仲裁、物理CDC與routing均未驗證。

## Endpoint 與 MTU

Candidate現有immutable Ethernet參數仍是 TEST-NET model tuple，configured wrapper尚未接入實際選定endpoint。Legacy UDP目的IP則取最後收到的sender；該隱含關係不能代替新session的明確MAC/IP/port binding。

長 RXM1 UDP payload8320 bytes，需要IPv4 MTU8348；短payload7456，需要MTU7484。以Host namespace唯讀取得的快照：`enp131s0`、`enp2s0`、`wlp132s0` MTU皆1500，`tailscale0`1280，loopback65536。實際fronthaul未選定，沒有送封包、改MTU／route或測可達性。MAC能在model傳送這些jumbo frames不代表實體endpoint能接收。

下一步先唯讀query pinned P3 DCP的實際整合邊界，再實作frame arbitration／owner／MAC drain與同次RXR1 STOP測試。Endpoint／MTU須形成獨立可審查設定；所有新RF、部署、板卡操作及NIC修改仍維持當次授權門檻。Native binary與12TB／25ms限制未變，continuous RF video及相干fan RD仍未完成。

收據、SHA、bytes與427項Host regression／final audit見 [EXPERIMENT_INDEX.md](EXPERIMENT_INDEX.md)。完整機器契約在 `results/platform_mac_validation_001/PLATFORM_INTEGRATION_CONTRACT_001.json`。
