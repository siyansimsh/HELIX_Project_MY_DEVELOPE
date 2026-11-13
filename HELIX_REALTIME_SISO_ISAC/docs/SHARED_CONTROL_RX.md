# Shared MAC RX router 與完整控制鏈

後續[原legacy RX整合](LEGACY_RX_INTEGRATION.md)已在新fixture接回ARP/IP/UDP與RF upload consumer，並保存原fragmenter hidden-capture負向結果及隔離修正版；ASCII命令處理、C fault實際送達與firmware仍未接。下文描述本階段原收據，scope不追補升級。

新 `control_frame_router.sv` 接在原 MAC RX whole-frame FIFO 後，分出 raw legacy 與 HRC1 control。`shared_control_rx.sv` 將 control 接既有 Ethernet/IP/UDP parsers、完整 UDP guard 與 HRE；MAC、legacy consumers 與 PS/C 仍是外層介面。

本次完整離線鏈已執行：建構 Ethernet/XGMII → 原 RX MAC → shared router → 原 parsers/guard/HRE → 未改 HCT/C/AXM/實際 register target → 原 TX MAC → localhost reply。**legacy 分支已逐拍核對，但沒有執行原 RF/ARP/ASCII consumers**。不能宣告整個 UDP stack 或實板已整合完成。

## Routing 與 bounded queues

- 原始 64-bit DATA／KEEP／LAST／USER 介面；先保存至多六拍 prefix。固定本次 HRC port10000、IPv4/IHL5、UDP、`HRC1` prefix 才走 control；guard 仍核完整 tuple、length、checksum 與 envelope。
- RF10001 即使 payload 開頭是 `HRC1`，也走 legacy。ARP、ASCII10000、VLAN／其他未支援格式留 legacy；這不授予任何 legacy consumer 安全或格式驗收資格。
- Legacy replay prefix 後以真正 ready/valid 串流，保留全部 74 個 AXI bits，包含 KEEP 無效 lanes 的原始值。
- Control 使用兩個 32-word slots，收到 LAST 才提交。完整 frame 尚未收到以前，不會向 endpoint 發出部分 control。Prefix 六拍另有 bounded storage。
- Queue full／control oversize 會整包 drain/drop 並留下 sticky control fault，後續 legacy 仍可前進。未曾送出 VALID 的 control head 會隔離；已送出 VALID 的 frame 保持所有 sidebands，直到最後 handshake，不能撤回或接上下一 frame。
- External session cancel／endpoint fault 接 router poison；這只提供 RTL fault 介面，尚未把通知接入實際 firmware/HCT caller。已送往 endpoint 的資料可能仍在途中，不能因此重送有副作用的寫入。
- Missing LAST 的 input idle watchdog 只在 input 可以前進卻沒有 VALID 時累計；output backpressure 不會累計。64-cycle unit／256-cycle default 規格分開。超過 1,536 accepted words 而無 LAST 亦 HALT，不自動 resync。Legacy 已送出的部分 prefix 保留為 partial，不能稱 whole-frame drop。
- 四個 64-bit counters 是各自邊界的診斷計數，飽和並留 `counter_exhausted`；不是 BOOT／RF tick／peer ACK。Control completed 表示 raw LAST 被 endpoint 接受，並非 C dispatch 或 Host 成功。

每 frame 的 prefix 判斷及 replay 會增加回壓，尚未完成連續 mixed-burst／10GbE sustained throughput 容量測試；原 MAC FIFO9000 的存在不等於整鏈可持續不掉包。

## 實際執行與不同分母

`shared_control_rx_003`：21 個 fresh localhost payload 建構成 Ethernet，8 個 Host replies、13 個未進入 C 後端。13 分為 MAC FCS1、IP checksum1、guard8、routed legacy3；最後三種是錯誤目的 port／non-UDP／EtherType。不能把它們合併成 CRC fail。

另有 5 個 constructed legacy frames（case0 ARP／ASCII／8,234-byte RF10001 body／VLAN，case1 ARP），加上述 3 個 routed frames，總計 **8 個 legacy frames**。Legacy 每一拍完整 AXI bits 等於同次 MAC raw output，有效 bytes 等於相應 input body。RF10001 的 HRC1 payload 不會被搶走。

另兩個 constructed control frames只測 endpoint backpressure，沒有 Host 或 C dispatch。全部 MAC RX inputs28＝21Host＋5legacy＋2stall，27 good／1bad-FCS。Control router enqueued/completed 各19＝7＋10＋2；其中1由 IP checksum拒絕、8由guard拒絕、8入C、2只供stall unit。全 normal lifetimes queue 最後為0、route fault0。

TX10個 FCS frames＝8 fresh control replies＋2 saved TX background（ARP／synthetic RXM1）。沒有新 FFT、PHY encoder/decoder、grid acquisition 或 CB/TB CRC evaluation。

## 11 個直接 AXI unit cases

| Mode | 證據範圍 |
|---:|---|
| 0 | mixed traffic、input holes、兩種 output stalls、long RF10001/HRC1、partial KEEP/USER |
| 1 | C queue full、已 offered head 持續保持、其餘 queued head 隔離；legacy 繼續 |
| 2 | oversize C 無部分發布；後續 legacy 保留 |
| 3 | C 缺 LAST → HALT，0 control output |
| 4 | legacy 缺 LAST → 保存已送 partial，不 rearm |
| 5 | 第一拍未 handshake 即 cancel，VALID/DATA 保持至 frame 完成 |
| 6 | 已送部分 C 後 queue fault，完整結束既有 frame，隔離下一 head |
| 7 | legacy stall160cycles 大於 idle64，沒有誤觸 timeout |
| 8 | 無 LAST 的 accepted-word limit，保存 partial 與 sticky HALT |
| 9 | queue enqueue 與 head LAST pop 同 edge |
| 10 | queue full 當下 pop，正確預留被釋放的 bank，三 frame 順序不變 |

這11個 fresh instances在 `_002` 已完成並有獨立 input／control／legacy traces、持續 hold assertions與各自 counters。`_002` 整體仍 FAILED，因為下一段 legacy oracle 失敗；沒有改寫原收據。獨立 saved-data analysis驗證完整11-unit prefix；`_003` 在確認 router/TB bytes 相同後沿用這份資格，**新 unit instances為0**，只執行未完成的完整控制鏈。

`_001` 是 unit testbench 宣告錯誤，compile FAILED、0 XSim；`_002` 的 oracle 曾將 KEEP 無效 lanes當作0，與原 MAC 行為不符。同次 legacy與MAC AXI原本已全部相同。修正為全拍 raw比較＋有效 payload核對，router RTL沒有因這兩次修正而改動。

## OOC、latency 與實體限制

`shared_control_rx_synth_001`：2,206 CLB LUT＝1,990 logic＋216 memory、3,328 registers、0 BRAM/DSP/blackbox。Distributed-memory mapping另有 primitive inventory，不能用 LUT primitive總數取代 utilization數字。

16 warnings保留：formal parameter3、HRE output initializer6、unused signal3、parallel-case1、unused DF port1、HD.CLK_SRC1、empty blackbox query1。Model10ns、unplaced WNS+7.637ns／WHS+.069ns；79 input／773 output bits沒有IOdelay。這不是 physical timing／reset／CDC／PNR PASS。

8筆 Host fixture回覆141.824～688.655ms，全部超過25ms；file IPC idle時model clock gated，10s僅fixture deadline。Native12TB／25ms與shared production source不改，不能把這份測試當作 production deadline。

原 P3 的保存表格已找到4筆 promoted control nets，但 TX READY／RX LAST原aliases仍未唯一 binding。沒有新 DCP open。新 router 運作於 logical MAC logic domain；目前模擬單clock，實際 P3 RX FIFO跨 RX／TX logic clocks的接線與新overlay CDC/constraints仍待完成。

## 導航與下一步

- [接受的執行 bindings](../results/shared_rx_routing_validation_001/ACCEPTED_EXECUTIONS.json)
- [完整 shared control graph receipt](../results/shared_control_rx_003/SHARED_RX_RECEIPT.json)
- [保存的11-unit prefix qualification](../results/shared_rx_routing_validation_001/UNIT_PREFIX_QA_002.json)
- [逐拍與 Host identity分析](../results/shared_control_rx_003/SHARED_RX_QA.json)
- [OOC receipt](../results/shared_control_rx_synth_001/SHARED_RX_SYNTH_RECEIPT.json)
- [warning／wall latency review](../results/shared_rx_routing_validation_001/MAPPING_AND_LATENCY.json)
- [兩個 aliases的保存資料追查](../results/shared_rx_routing_validation_001/MAC_ALIAS_TRACE.json)

下一步接原 legacy consumers並做 MAC mixed-burst／fault通知驗證，再綁 firmware/DMA actual length/cache/IRQ/MMIO/base/endpoint、實際 clocks/reset與整板PNR。新 board／部署／RF操作需要當次授權；目前 BOOT/session、continuous RF video與相干 fan RD仍未驗收。Resume優先讀 [CURRENT_STATUS](CURRENT_STATUS.md)。
