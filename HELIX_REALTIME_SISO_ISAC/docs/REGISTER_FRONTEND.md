# ISQ1 symbolic register frontend／adapter

本單元提供隔離的32-bit AXI4-Lite slave、instance nonce CDC與C++ register adapter。`isac_register_candidate.sv`只接受RF-domain event inputs，沒有I/Q datapath，也未接既有FPGA top、SDK或板卡。下列全為4KiB視窗內的**symbolic byte offsets**；尚未指派實板base address。原P3 RTL、native binary、12 TB／25ms閘及BOOT未變。

## AXI4-Lite與命令

AW與W可分別先到；各自握手保存後才執行一次write並回B。B／R遇backpressure保持payload與VALID，最多各一個pending response。32-bit aligned access；full WSTRB執行，zero WSTRB為無副作用no-op，其他非零partial strobes回SLVERR。AXI4-Lite沒有burst；C++ batch只是transport一次提交多個獨立讀取。這些選擇依據[Arm AXI規範](https://developer.arm.com/-/media/Arm%20Developer%20Community/PDF/IHI0022H_amba_axi_protocol_spec.pdf)的獨立channels／握手與[AMD AXI4-Lite說明](https://docs.amd.com/r/en-US/pg138-axi-ethernet/AXI4-Lite-Interface)。目前BFM不是完整protocol compliance suite。

| Offset | Access | 內容 |
|---|---|---|
| `0x000` | R | map ID `0x49535152` |
| `0x004` | R | version `0x00010000` |
| `0x008` | R | STATUS，定義如下 |
| `0x00c` | R | sticky frontend／port／bind faults |
| `0x010/014` | W | cookie LO／HI staging |
| `0x018/01c` | W | nonce LO／HI staging |
| `0x020` | W | COMMAND |
| `0x024` | R | staging masks：bits1:0 cookie、3:2 nonce |
| `0x040..07c` | R | 16-word frozen INFO，必須已latch |
| `0x100..17c` | R | 32-word frozen ISQ1 bank，必須bank_valid |

STATUS bits0..6依序為host_ready、bank_valid、any_fault、bound_axi、bind_busy、info_held、metadata_idle。metadata_idle表示snapshot port ready、無bank且無bind；host_ready再要求bound、無INFO且無fault。未列位元為0。正常讀取不清狀態；未知offset、unaligned或未持有bank／INFO的讀取回SLVERR及0，並留sticky fault。

COMMAND：1=INFO_LATCH、2=INFO_RELEASE、3=BIND、4=SNAPSHOT、5=RELEASE。cookie／nonce各需完整LO+HI staging；成功命令消耗相應mask。SNAPSHOT要求非零、嚴格大於last_cookie的cookie，於同一write commit edge送snapshot port並記住cookie；B返回只代表AXI命令被接收，仍須等bank_valid。RELEASE必須matching last_cookie與held bank，之後等bank_valid清除。INFO_RELEASE使用cookie staging傳INFO generation。沒有RF arm、reset或clear-fault命令；錯誤後不重試。

## Frozen context與instance

INFO_LATCH要求沒有既有INFO、dirty cookie／nonce staging或generation耗盡；freeze同一AXI edge的完整context，generation嚴格遞增64-bit。允許在fault時捕捉診斷，C++資格判定仍拒絕fault。INFO_RELEASE不需要healthy，但須matching generation。

| Word | Frozen INFO內容 |
|---|---|
| 0 / 1 | magic `0x49535149`／layout `0x00010010` |
| 2 / 3 | latch前STATUS／faults；bit5尚為0 |
| 4..5 | INFO generation64 |
| 6..7 | 最後accepted SNAPSHOT cookie64，TX soft reset後保留 |
| 8..9 | RF core已確認綁定的instance nonce64 |
| 10..11 | AXI bus epoch64 |
| 12 / 13 | capabilities7／bank words32 |
| 14..15 | reserved0 |

Nonce以64-bit XPM full handshake送RF；只允許RF reset low、未bound的core接受非零nonce。RF下一edge檢查core實際bound及相同nonce，才回65-bit成功／nonce ACK；AXI收到matching ACK後才發布bound／nonce。active RF或重綁拒絕，不改core。這是每configuration的候選instance tag，**不構成BOOT／deployment identity**。

TX soft reset不重置CDC handshakes、last_cookie、nonce或held bank；舊bank仍是舊epoch，不能當新baseline。`axi_resetn`清AXI channels與stage masks，保留metadata；bus_epoch每個low interval加一。初始reset後一旦曾運作，再次AXI reset留下不可清的qualification fault；溢位亦fault。此reset policy尚未與實體reset tree核對，不代表可直接接現有系統。

## C++邊界與失敗證據

`isq1_registers.hpp`的`Bus`是read／write／optional batch callbacks。`Reply.offset`是software transport的logical association；AXI R／B本身不回傳address，不能將此欄位宣稱為device回顯或ownership證明。沒有MMIO地址、sockets或板卡library。

Adapter open先驗map、quiescent STATUS及零staging，再latch／完整讀INFO／matching release。拒絕orphan INFO、bank、bind、dirty staging及replayed generation，失敗不收養或清掉前owner狀態。傳入明確expected nonce；將frozen last_cookie交給既有Reader／Session作起點，仍須新的disarmed／armed zero baseline，不恢復TX prefix。BIND是明確API，等待core ACK後重新讀context，沒有代替使用者操作RF reset。

同一25,000us absolute deadline涵蓋單次bootstrap或Reader operation，不延長poll計時。每個poll loop最多512 status reads，clock不前進亦有界。callback必須自行遵守deadline；adapter不能搶先中斷blocking transport。單一actor、禁止copy／reentry；first fatal poison之後不再發新I/O，沒有retry。

Trace分開保存16-word context mask、backend實際收到的32-word mask與batch replies。Reader attempt mask只代表word callback成功返回；batch完整收到後若fault／late而丟exception，backend mask可為FULL、Reader mask仍為0；scalar最後word同理可為FULL／0x7fffffff。partial batch保留已收到且association／response可信的值，未收位置不補讀。完整可信bank先驗schema及TX fault，再判late；有fault不release。新request在staging前即清除前一筆backend bank／batch trace，避免新命令失敗時混入舊generation。整合caller須將adapter trace連同Reader receipt保存；本候選尚未提供合併的durable transport receipt。mask與raw不能只保存其中一層。

## 實際收據與限制

```bash
HELIX_REALTIME_SISO_ISAC/scripts/test-sequence-registers \
  --root HELIX_REALTIME_SISO_ISAC/results/my_register_rtl_001
HELIX_REALTIME_SISO_ISAC/scripts/test-sequence-register-native \
  --root HELIX_REALTIME_SISO_ISAC/results/my_register_cpp_001
```

上述是Host測試入口，root須全新；C++ runner預設用已保存的`isq_register_rtl_002`。現版RTL有14個情境：AW／W先後、B／R stall、core bind ACK、cookie跨32-bit、TX reset與old bank、RF停鐘續同cookie、dirty／partial staging、active RF bind拒絕、AXI reset、SLVERR及同edge讀寫fault OR。6個hex exports原位保留；baseline／armed／一個frame都是RTL event stimulus，沒有CRC／RF。

`isq_register_cpp_004`以strict warnings及UBSan通過51案例。scalar及transport-batch兩條callback register model使用相同RTL context與3個原始banks，沒有改寫cookie／nonce／counter；C++讀到的16+3×32 words逐字比對，再以Python codec核對。其model completion為1，不能算新RF frame或continuous throughput。16個context逐word失敗、stage／release三段失敗、missing ACK／frozen clock、fault+late、partial batch、reply association與重入均有拒絕案例。這一層沒有新增真實fsync qualification；既有Reader的實檔barrier證據另見[SEQUENCE_NATIVE](SEQUENCE_NATIVE.md)。

版本保留：RTL001為13情境／5 exports，002為14／6；CPP001因`-Werror=misleading-indentation`編譯失敗，returncode1、無binary／執行測試；CPP002為40 cases，003為48，004為51；004新增下一筆request staging失敗時清掉前一筆trace的三個案例。沒有把舊結果追補成新版。來源archive、compile inputs、tool launcher／binary、XSim kernel、GCC driver／test binary與PID terminal身份均保存；dynamic libraries、compiler相關子工具未完整封存。本單元未新增實際CLI stop測量；既有standby stop與model中途stop的範圍見SEQUENCE_NATIVE。

尚缺實際SDK transport／base map、現有top與reset tree整合、CDC constraints／analysis及routed timing、RX grid／datagram completeness／phase與sample ticks。XPM非同步clock模擬無法證明metastability或physical timing。逐word與batch transport能否滿足25ms仍UNKNOWN，不能據此放寬finite gate或宣稱continuous RF。

現版`HOST_NETWORK_TESTS_041.json`為239/239 PASS；`ISQ_REGISTER_FINAL_AUDIT_002.json`核對291 registry rows均terminal、13 matching witnesses、6 source archives與201個目前source hashes。80 shared hashes、6歷史descriptors及原native binary核對未變；首版sandbox socket errors與兩個PASS版本均保留。收據SHA與分母見[EXPERIMENT_INDEX](EXPERIMENT_INDEX.md)。

後續[HRC1 控制候選](REGISTER_RPC.md)補上portable C service與Python localhost具名交易、absolute deadline及write uncertainty；尚未接本C++ adapter或實板firmware/base map。原SDK write無device ACK，不能偽造AXI response；舊register證據身份不追補升級。
