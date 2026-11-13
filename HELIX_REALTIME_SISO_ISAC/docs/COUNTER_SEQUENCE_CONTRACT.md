# P3 counter與continuous sequence邊界

本文件依歷史reference source與目前pinned Host guard推導介面限制；沒有讀取板卡status，不代表當前BOOT／RTL部署身份，也不是simulation／CDC／timing或RF驗收。

## Repository觀察

`research/HELIX_P3_INTEGRATED_BUILD_20261110_001/src/p3_event_bridge.sv`宣告四個4-bit counters：commits、releases、starts、completions。status以32-bit coherent snapshot跨域，包含D3 signature、fault／busy／permit及四個nibbles；沒有reset epoch、完整transaction sequence或RF sample ticks。rf_resetn清除四個counters與相關狀態。

目前Host guard來源是`research/HELIX_P3_LIVE_ENTRY_TIMING_20261111_001/host/p3_contract.hpp`，SHA由native_build.GUARD_SHA固定。原guard只允許兩個TX；子專案的finite transformation允許2..15個總reservation，含priming，static最多14 measured，runtime另限12。每個nibble只接受done到done+1，reset／skip／錯transaction會停止。25ms completion gate與first error規則維持原狀。

## 推導，尚非runtime觀察

在reference component的inputs允許cfg保持armed、permit恢復的條件下，四個4-bit counters完成一整個wrap的零值狀態，與reset後零值狀態可能在此word上相同：

| 以source欄位構成的例子 | word |
|---|---|
| 四個counter為15、permit=1、busy／fault=0 | 0xD301FFFF |
| 16之後取四bit，四個counter回0 | 0xD3010000 |
| reset後四個counter為0、permit恢復 | 0xD3010000 |

這說明「只把Host比較改成modulo」不能獨自識別這兩個history。實際部署的reset wiring、持續時間及被讀到的snapshot序列仍UNKNOWN；沒有宣稱已觀察到wrap、reset或該RF故障。D3只作interface signature，不能當BOOT identity。

因此不放寬原guard、不reset／rearm續跑、不以Host時間或ACK序號補造RF epoch。新的logical decoder ordinal也不能代替RF transaction或sample sequence。

## 新ABI必須具備的證據

- 完整單調transaction／grid sequence及獨立reset／relock epoch，並說明每個counter增量的實際事件與clock domain。
- coherent multiword snapshot或明確latch／sequence-lock協定，避免分次read拼出不同epoch。
- RX grid／datagram completeness與drop／overflow／slot識別；不能從相近Host timestamps或固定datagram長度補推同一transaction。
- RF sample ticks及sync／CFO／CPE／NCO epoch來源，供後續slow-time與phase coherence qualification；目前缺欄位仍UNQUALIFIED。
- 隔離Host／RTL tests分開覆蓋合法延伸、reset、skip、reorder、drop、stale snapshot與故障優先，之後才進CDC／routed timing；部署與實板測量仍需新的明確授權及BOOT/session gates。

`results/CONTINUOUS_COUNTER_AUDIT_001.json`保存source SHA與上述constructed words，明列runtime_status_observed=false。此結論不會阻止Saved RF rolling decoder處理72個jobs，但不能讓native／RF超出原finite gate。

## 隔離候選進度

[ISQ1 sequence ABI](SEQUENCE_ABI.md)已新增32-word frozen TX snapshot、64-bit sequences與獨立soft-reset epoch。以SHA-pinned reference生成只增event taps的隔離wrapper，未改原sequential邏輯／working tree；XSim實際跑完20個P3 monitor握手frames，包含第16筆原nibbles回0但wide sequence仍為16。另有reset在途舊bank、新epoch、fault優先、wrong-cookie／busy／停鐘與constructed carry／飽和情境。

這些是Host／component RTL evidence。沒有I/Q datapath、RX序號、RF sample ticks、phase epoch、integration CDC、routed timing或實板資格；目前原native執行檔仍讀D3 word與原finite gate。隔離[C++ snapshot reader／guard](SEQUENCE_NATIVE.md)已驗證shared25ms deadline／read failure／release／persist與first-error行為，尚無實際register transport。新增[symbolic register frontend／adapter](REGISTER_FRONTEND.md)已以14個RTL情境／51個compiled cases驗證staging、instance ACK與retained-cookie context；實板map／transport、RX wire metadata與整合資格仍缺，不能以此候選PASS直接放寬現有binary。

另完成[RX metadata稽核／RXM1 Host契約](RX_METADATA.md)：目前length-only receive不能觀察equal-size swap／duplicate，wire identity仍需新producer。Host候選有64-bit RX epoch／sequence與packet index，有界缺失分類與unknown tick／phase；這不改寫當前wire或native counter gate。

[RXM1隔離producer](RXM1_RTL.md)已驗證兩bank完整capture、retained RX epoch／sequence、24個SV情境／13個grids與43 BRAM resource mapping；後續[reference RX72邊界](RX72_BOUNDARY.md)已由未修改的full FFT／wrapper實際產生SOF／whole-grid LAST，接tap及producer；輸入仍synthetic，實板clock-reset／transport與CDC／timing未整合，不解除既有native gate。
