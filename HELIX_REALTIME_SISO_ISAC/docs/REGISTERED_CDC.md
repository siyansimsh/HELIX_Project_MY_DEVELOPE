# Registered fault levels 與 RXR1 instance CDC constraints

本單元處理 [RXR1_CONTROL](RXR1_CONTROL.md) 第一份 OOC 報告的三個 `CDC-10` Critical。修改限子專案兩份候選 RTL；外部 `axis_async_fifo.v`、producer、SDK／native、P3 與 BOOT 均未改。**結果是 model-clock component 的結構及模擬證據，不是完整 physical CDC／routed timing 或 RF 資格。**

## Fault 傳遞與 reset

舊程式在 receiving-domain synchronizer 的 D 前直接做 `faults!=0` 或與 reset-event OR。新程式在 producing domain 形成單一 sticky FF，再送原本兩級同步器。

| Registered level | 來源 | 接收與結果 |
|---|---|---|
| `s_fault_level` | RF／source clock，source faults＋當前 error | UDP 的 `s_fault_sync[1]` → destination F_PEER |
| `m_fault_level` | UDP／destination clock，destination faults＋當前 error | RF 的 `m_fault_sync[1]` → source F_PEER |
| `udp_fault_level` | UDP status clock，UDP protocol/count errors | RF 的 `udp_fault_sync[1]` → fence peer fault |

```mermaid
flowchart LR
  V[Local fault vector + current error] --> F[Source-domain sticky FF]
  R[Runtime interface reset] -->|async preset| F
  R --> E[Retained reset-cause event]
  F --> S[Two receiving-clock sync stages]
  S --> P[Peer fault retained locally]
```

Source／destination fault vectors 的 next-error 先以 combinational logic計算，vector 與 export level 在同一個有效 local edge 更新。沒有為普通 fault 增加一個 source cycle。`s_fault_level`／`m_fault_level` 亦受原 runtime-reset condition async preset，才能在自己停鐘時將短 reset 通知另一域；原 reset-cause latch 保留，普通 bad frame 不會被誤記成 reset。UDP status level只需 local同步更新。Control cancel 的直接 `command_fault`／兩級 RF synchronizer 與三階 XPM START request順序未變。

`fault_level_cdc_005` 的6個情境：bad-frame 同edge vector／level、constructed destination counter exhaustion、source停鐘短reset、destination停鐘短reset、receiving clock停住再恢復、UDP count error在source停鐘後仍保留。五個CDC cases觀察 peer fault均在3個目的域 clock edges留下；UDP case從source停止後觀察≤2個RF edges。初始 reset不算runtime fault，counter邊界是constructed fixture。0.3ns pulse只屬理想RTL模型，沒有證明實體pulse width、metastability或clock distribution。

Dedicated版本原位保留：001／002為multi-bit mask傳入1-bit assertion而截斷，並非RTL fault-vector錯誤；002加1ps取樣仍未修正該mask問題。003修正mask後只有5個partial PASS labels、counter watcher未完成；004的deadline診斷顯示source/destination faults已32／40、counter保持MAX64，fixture仍停在watcher。004的idle LAST為X，原診斷以raw保存，不將X當0或當有效packet。005改用明確local-clock observer、拒絕X，才完成6個情境。未喚起內部edge wait的確切原因仍未定，不宣稱是RF或硬體根因，也不追補舊收據成PASS。

## 三階段 OOC 對照

| 報告 | CDC-10 Critical | 缺 ASYNC_REG | 其他 |
|---|---:|---|---|
| `rxr1_synth_001` 舊 RTL | 3 | CDC-2×4、CDC-5×1 | CDC-3×7、CDC-15×2260 |
| `rxr1_synth_002` registered RTL，未套新instance rules | 0 | CDC-2×4、CDC-5×1 | CDC-3×10、CDC-15×2260 |
| `rxr1_synth_003` registered RTL＋限定instance rules | 0 | CDC-2／5為0 | CDC-3×14、CDC-6×1、CDC-15×2260 |

因此三個Critical已在套instance exception**以前**由RTL結構移除。新OOC為47 RAMB36E2＋1 RAMB18E2（47.5tiles）、4200 LUT／11669 registers，較前版增加48 LUT／3 FF；6個 retained async-preset FF均為INIT0 FDPE，其中新增兩個fault export level。Source pins／DCP／工具／報告詳見 `results/cdc_registered_validation_001/CDC_REVIEW_002.json`。

## 限定 instance 的約束

`src/helix_isac/transport/constraints/rxr1_cdc_ooc.tcl` 只用於明確 `rxs1_register_candidate` OOC instance。每個cell與bus都檢查匹配數量，不匹配即error；不能直接套用另一個top。外部reference FIFO source不加pragma、不改寫。

- 33個FIFO receiving synchronizer registers套 `ASYNC_REG`：24個read-pointer Gray sync FF、4個reset receiving FF、5個request／ack receiving FF。Frame-pointer data與XPM bundled-data banks不冒充synchronizer FF。
- 14條single-bit crossing只切 asynchronous launch→第一級receiving FF，後續同步級間仍timed。
- 5組bus使用 `set_max_delay -datapath_only`＋`set_bus_skew`。不套全域 `set_clock_groups`，避免高優先例外遮住bus上限。

| Bus | Source／destination FFs | Effective bound |
|---|---:|---:|
| Return read-pointer Gray | 12／12 | 4.069ns |
| Frame commit pointer | 12／12 | 4.069ns |
| XPM command bundle | 200／200 | 4.069ns |
| XPM RF bank | 1024／1024 | 4.069ns |
| XPM UDP bank | 1024／1024 | 6.400ns |

Return pointer由每個delivered word遞增，才按Gray crossing處理。Frame commit pointer可能一次跳過整包，屬於直到request/ack完成前保持的bundled data，**不是每步一bit的Gray序列**。XPM三條bundles同樣依賴stable full-handshake；時序約束不能取代protocol。

Runner逐組取得實際 `get_timing_paths`，並檢查requirement仍為正且不超過budget；五份 `*_BOUND.rpt` 與 `INSTANCE_EXCEPTIONS.rpt` 確認規則未被全域cut覆蓋。`BUS_SKEW.rpt` 也保留估計skew。4.069010416ns在Vivado資料庫取整為4.069ns，warning原位保存。

仍有CDC-6 Gray及2260個CDC-15 bundled／clock-enable warnings，沒有waive。Hypothetical RF4.069010416ns／UDP6.4ns／control10.6ns只是fixture clocks；獨立clock的no-common-period warnings保留，不能據此推定實板時脈關係。Synthesis WNS+0.687ns、WHS+0.048ns及bus-skew MET均使用**unplaced估計**；819 input bits／122 output bits沒有I/O delay。沒有place／route、physical clock/reset binding或analog CDC資格。

## 當前行為回歸與下一步

`rxm1_transport_005`以當前CDC通過原16情境、144個Ethernet frames的原RXM1 bytes／IPv4與UDP checksum、三grid reorder與legacy negative比較。`rxs1_session_004`以當前RTL通過22情境、4 selected grids／48 packets／48720 accepted words，包含epoch1 first1→first3及新epoch2 first1、out-of-band cancel與停鐘reset。`rxr1_control_006`重新用actual Host→AXI→RXS1→producer/CDC→localhost三份reference grids／36包，包含durable barriers與queued START timeout/cancel。所有資料仍來自保存的synthetic reference bytes，新FFT／RF acquisition與CRC evaluation各0。

操作入口使用全新子專案results root：

```bash
HELIX_REALTIME_SISO_ISAC/scripts/test-cdc-fault-levels --root HELIX_REALTIME_SISO_ISAC/results/my_levels_001
HELIX_REALTIME_SISO_ISAC/scripts/synth-rxr1-control --root HELIX_REALTIME_SISO_ISAC/results/my_cdc_001
HELIX_REALTIME_SISO_ISAC/scripts/synth-rxr1-control --root HELIX_REALTIME_SISO_ISAC/results/my_scoped_cdc_001 --apply-instance-constraints
```

接續應將同一份完整reference FFT／vendor FIFO／tap → RXS1 admission／producer／frame CDC → UDP/IP/Ethernet serializers整合驗證，保留actual RX bank／datagram／raw identity及完整egress drain。之後才核對實際top／reset／clock／SDK／base map、BoardLease、MTU與routed timing／RF time／phase資格。這些候選測試不放寬原native12TB／25ms gates，不授權RF、BOOT部署、板卡或NIC變更。

現版完整回歸為 `HOST_NETWORK_TESTS_051.json` 的359／359 PASS（0 skips）。050同為359項，但一項歷史OOC檢查將舊source pin與目前同名候選比較而ERROR；原FAIL與log保留，該歷史測試改核對sealed execution archive，現版6-FDPE與current source由新證據獨立核對。

`REGISTERED_CDC_FINAL_AUDIT_001.json`核對362目前sources、352 prior hashes保持／6個明確修改（兩RTL、synth runner與三個evidence tests）、8 full source archives、35 matching tool witnesses、425 terminal registry rows／0 owned。Current比對限於實際compile inputs及執行的runner／codec，不將同份full archive內未執行的其他fixture誤作此次compile input。80 shared／6歷史descriptors／P3／guard／native及先前14份generated post hashes保持，原preimages UNKNOWN仍保留；本輪沒有RF／部署／板卡／NIC操作。
