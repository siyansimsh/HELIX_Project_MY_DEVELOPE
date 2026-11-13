# RXM1 datagram CDC 與 UDP/IP reference pipeline

本單元將已保存的三個 RX72 vendor-model reference grids 所產生的36份實際 RTL datagrams，通過新的隔離 frame CDC 與原 repository UDP checksum／UDP／IPv4／Ethernet serializers。四組clock／stall測試共144個Ethernet frames、12份重組grid輸出；它們重用同三個synthetic-input reference grids，**沒有12次新RF acquisition**。沒有接既有top、ADC、ARP、MAC/FCS、PHY或實體socket路徑。前一層來源見[RX72_BOUNDARY](RX72_BOUNDARY.md)。

## 來源、MTU 與現有路徑

`transport/udp_reference.py::REFERENCE_INPUTS` pin 20份原檔，`UDP_REFERENCE_BINDING.json`保存副本。Checkpoint新增這些依賴。`results/rxm1_transport_source_001/TRANSPORT_SOURCE_AUDIT.json`保存source anchors及唯讀Host link快照。

| 邊界 | 實際source／結果 | 意義 |
|---|---|---|
| `stream_manager_1_0/hdl/packet_fragmentation.v` | input TLAST未用，output LAST依MSS／transfer counters重新生成 | 不能直接穿過RXM1 datagram邊界；現有有限trigger／transfer gate亦未解除 |
| `axis_register_slice_0` | XCI REG_CONFIG=0；現有sim wrapper引用v1_1_27、REG_CONFIG=1 | 快取與XCI不符，負向比較明示使用cached1；不能推定部署內容 |
| `udp_stack_64b_top.v` | header valid綁payload valid；dest IP由先前RX source取得 | 候選只重用其中serializer，沒有驗證整個top的endpoint／header ownership |
| `udp_checksum_gen_64.v` | 依accepted payload keep／LAST計算UDP長度與checksum，payload FIFO配置9000 | 原source能處理本次8320-byte payload；實際checksum另以Host算法核對 |
| MAC frame FIFO source | depth9000，KEEP_WIDTH=8後round up為2048 cycles／16384 data bytes | 是source容量觀察，本單元沒有模擬MAC／FCS／PHY或證明無實體drops |
| SDK `udp_socket`／`streamer` | 固定geometry的logical receive，沒有RXM1 header parser | 新socket owner需要按datagram及producer身份處理，不能只放寬MSS |

最大RXM1 UDP payload為128+8192=8320 bytes，UDP length8328，無options IPv4 total8348，Ethernet frame8362 bytes（不含FCS）。無IP fragmentation的路徑至少需要IPv4 MTU8348。保存的 `HOST_LINKS.json` 快照中 `enp131s0`／`enp2s0` MTU皆1500；**實際fronthaul介面尚未選定／核對**，未改NIC設定。Loopback MTU65536不構成實體fronthaul資格。

## 隔離 frame CDC

`transport/rtl/rxm1_datagram_cdc.sv`重用原 `axis_async_fifo.v`：64-bit data、8-bit keep、LAST與bad-frame user一起跨域，FRAME_FIFO=1，深度16384 data bytes（2048 cycles），完整packet前不向下游輸出。FIFO full使用backpressure；oversize／bad-frame丟棄皆留fault，partial keep另標bad-frame。這是新候選的ready，沒有拿它改動原RX wrapper的ready。

RF soft reset不接到此FIFO interface reset；已完成的舊epoch packets可按原header排出。原RXM1 producer仍保有兩個97440-byte banks，本FIFO的16384-byte容量不能當成整個系統memory peak。現版測試只有epoch1三個保存grids，未新增跨epoch實體資格。

Source／destination各自保有64-bit `s_committed`／`m_delivered`，不wrap。前者計完整packet被frame FIFO commit；後者計CDC輸出最後beat被下游接受，**不是UDP wire已發出、Host已收到或RF已完成**。兩份多bit counters沒有直接跨clock讀取，仍須未來coherent status snapshot owner。既有跨域toggle good-frame pulses不拿來當權威packet counter。

| Lifetime fault value | 原因 |
|---|---|
| 1／2 | FIFO oversize overflow／bad frame |
| 4 | interface離開初始reset後再次reset，即使當時沒有data亦為fatal |
| 8／16 | local64-bit counter耗盡／partial keep |
| 32 | peer domain retained fault經兩級單bit同步被觀察；可能回饋到原fault端 |

Fault不隨interface reset清除、不autoheal／rearm。Source fatal停止新admission，已commit的完整prefix仍可排出；prefix COMPLETE不能取代兩domain健康狀態。Reset可取消尚未送完的packet；沒有重送、partial readback或實板取消ledger。

短reset在該domain停鐘期間亦以兩個lifetime async-preset event flops保留，讓另一domain仍能觀察取消；初始reset由`started`排除。XSim包含兩方向停鐘、完全位於停鐘期間的短pulse、恢復後fault仍保留及無invalid export。這不證明實際reset pin、pulse width、clock／reset constraints或metastability資格。

## 實際模擬與合成

```mermaid
flowchart LR
  A[保存的vendor reference RTL datagrams] --> B[rxm1_datagram_cdc]
  B --> C[原udp_checksum_gen_64]
  C --> D[原udp_ip_tx_64]
  D --> E[原ip_eth_tx_64]
  E --> F[原eth_axis_tx]
  F --> G[Host Ethernet/IP/UDP checksum與原bytes核對]
  G --> H[RXM1 bounded assembler]
```

`rxm1_transport_004`完整16情境：10個fault／reset／counter與partial-frame cases，2個原fragmenter負向比較，4個clock／stall cases。正常cases有source快／destination慢、反向速率、不同相位／非整數period，以及destination停鐘50us後恢復。每case37116個實際accepted input beats、36個完整packets，source與wire端皆有stall；checker確認完整packet前無輸出、VALID／data／keep／LAST／user在stall時穩定。

每份CDC output逐byte對原RTL datagram；序列化frame獨立驗Ethernet header、IPv4 total length／DF／checksum、UDP ports／length／非零checksum及完整RXM1 bytes。三個grid的36包再以單一Host owner全部反序重組，按sequence1..3輸出且window≤4。endpoint僅是fixture的documentation addresses，不是實際ARP／route。無CRC evaluation、FFT重新計算或新acquisition。

`rxm1_transport_synth_001`為unconstrained-clock OOC resource synthesis：4 RAMB36E2＋1 RAMB18E2（4.5 BRAM tiles）、176 LUT、286 registers、0 latch。兩個reset-event均為INIT0 FDPE，PRE接各自runtime reset，沒有被優化成普通同步reset。Warnings保留，包括library parameter轉localparam、unused temporary registers及關閉ID／DEST的unused ports。沒有place／route、Gray-bus max-delay／skew檢查、完整synchronizer placement／CDC report或timing PASS；不能直接部署。

保留版本：001／002為fixture wires宣告順序compile FAILED，0功能情境；003的初版CDC8情境通過，但legacy negative fixture錯用「輸出字數應等於輸入」等待條件而deadline FAILED，主serializer測試未開始。004修正為等原fragmenter實際transfer結束，新增兩方向停鐘短reset觀察，才取得完整PASS。各版本sources／kernels／tool binaries／PID terminal皆分開保存，沒有追溯升級。

## Legacy 負向比較與 SDK loopback

原fragmenter＋cached REG_CONFIG1 slice，以兩grid共24744 input words的fixture刺激：MSS1024 words時觀察24768 output words／25包，前兩包8192／8200 bytes，0份可解析成RXM1 packet；MSS1040時24767 words／24包，前兩包8320／8328，只有第一份可解析。兩份concatenated output bytes均與輸入不同。這是該pinned reference／cache的觀察，沒有證明當前部署使用它，也不作歷史RF根因結論；**負向比較PASS表示成功觀察不相容，不表示legacy transport健康**。

`rxm1_sdk_compat_001`另以UBSan編譯原 `lib/udp_transport.cpp`與隔離C++ helper，只建構 `udp_socket`，沒有`helix`／control owner或platform init。所有traffic與peer使用127.0.0.1；SDK local bind仍依原碼為INADDR_ANY，未修改SDK。

| 實際compiled SDK case | 結果 |
|---|---|
| `send()`傳一份8320-byte datagram | 實收8192＋128兩包，合併bytes相同但datagram邊界已改變 |
| default receive MSS8192收8320 | `truncated`，desynchronized；receipt `copied_bytes=0`指SDK validated logical prefix，不代表kernel未寫入temporary recv buffer |
| explicit MSS8320收單一grid | 12包／98976 bytes完整且同原封包合併bytes；SDK本身未解析RXM1身份 |
| explicit MSS8320一次收兩grid | 第12包wire7456但geometry預期8320，`unexpected_datagram_size`；validated prefix91520 bytes；下一次呼叫立即`desynchronized`且0新consumed datagrams |

這4個cases是新的Host loopback比較，沒有新RF。原native binary、12 TB／25ms gate未改；helper自己的100ms socket timeout不是native timing資格。後續應建立datagram-aware bounded receiver與coherent RX status bootstrap，再接native／Dashboard，不能用Host ordinal猜first sequence或自動收養新epoch。

## 執行與後續

```bash
HELIX_REALTIME_SISO_ISAC/scripts/test-rxm1-transport \
  --root HELIX_REALTIME_SISO_ISAC/results/my_transport_001
HELIX_REALTIME_SISO_ISAC/scripts/synth-rxm1-transport \
  --root HELIX_REALTIME_SISO_ISAC/results/my_transport_synth_001
HELIX_REALTIME_SISO_ISAC/scripts/test-rxm1-sdk-compat \
  --root HELIX_REALTIME_SISO_ISAC/results/my_sdk_compat_001
```

每個root只用一次；測試入口目前明確依賴本機 `rx72_boundary_004`保存的實際RTL datagrams，缺檔或SHA不同即拒絕，沒有synthetic fallback補造結果。停止請走既有CLI cooperative stop；XSim每10us simulation chunk檢查，synthesis／SDK helper在bounded step前後檢查，沒有新RF或實板stop資格。

下一步補能綁nonce／epoch／first sequence與retained fault的RX status bootstrap，以及按RXM1 datagram接收的socket owner；其後做實際top／endpoint／MTU、CDC constraints／routed timing整合。現有producer、CDC與serializers尚未成為同一份完整部署候選；RF sample time／sync／CFO／CPE／NCO lineage及phase coherence仍獨立未完成。

後續RXS1進度：見[RXS1_SESSION_RECEIVER](RXS1_SESSION_RECEIVER.md)。原producer／CDC已接fenced PREPARE／START／STOP、三clock frozen bank與out-of-band lifetime cancel；Host從實際banks建立first-sequence binding再接有界datagram owner。仍無實體register address／SDK control transport、完整FFT／serializer top、RF ticks／phase或integration CDC／routed timing資格；原native finite gates維持。

[Registered CDC](REGISTERED_CDC.md)已將source/destination fault聚合改為source-domain sticky FF，保留停鐘短reset的async preset。當前`rxm1_transport_005`重驗原16情境／144frames通過，歷史004與兩event資源保留；現版combined OOC有6個async-event FF，三個pre-sync Critical已於code-only OOC移除，physical CDC／routed timing仍未合格。
