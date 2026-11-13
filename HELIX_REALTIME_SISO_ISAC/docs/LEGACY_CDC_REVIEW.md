# Stream-manager CDC 與雙向資料整合

原 `stream_manager_candidate` OOC 的41個setup failing endpoints已逐一核對實際clock、FDRE、INIT、ASYNC_REG與Q/D net segments：36個Gray bits、4個XPM reset first stages、1個RX enable crossing。原網表與DCP不改；新candidate與限定約束review另存新root。所有結果仍屬Host／XSim／unplaced OOC，沒有板卡、ADC或RF資格。

## 組合來源需要修RTL

原 `packet_fragmentation_RX` 的state decode直接進入 `vt_single_sync_rx_init/dff_reg[0]`，report_cdc為一個Critical CDC-10。36 Gray bits與4 reset crossings皆有直接Q/D連接及接收鏈；該RX enable另有一層組合邏輯，不能把41條全部當成缺少false-path。

```mermaid
flowchart LR
  A[原RX FSM / UDP clock] --> B[Decode LUT]
  B --> C[原RF sync / CDC-10]
  D[新RX FSM / UDP clock] --> E[Decode LUT]
  E --> F[INIT0 source register]
  F --> G[RF INIT0 sync stage 0]
  G --> H[RF INIT0 sync stage 1]
```

新 `stream_manager_cdc_candidate` 保留舊candidate，額外註冊 `rx_init_launch`，以兩個INIT0／ASYNC_REG receiving FF傳遞level；RF input READY/VALID另受local RF resetn限制。原RX fragmenter也改用已驗證的accepted-credit candidate，兩個方向都依actual output handshake計數並freeze每次transfer設定。這不是pulse mailbox／跨域ACK，也沒有取得warm-reset或RF_STOP資格。

新OOC中，RX enable為 `rx_init_launch_reg/Q` 直接連至 `rx_init_pipe_reg[0]/D`，兩級INIT0／ASYNC_REG保持。**套約束前Critical CDC-10已消失**；其餘8組Gray warning保留，沒有用CDC waiver替代RTL修正。

## 同次雙向fixture

新fixture從原MAC/shared router/full ARP-IP-UDP接收RF upload，同時從RF側提供**建構的AXIS return words**，不是ADC／OFDM decoder／RF實收資料。兩個model profiles為RF4.069ns及9.4ns；後者是較慢clock的壓力情境，不是physical clock binding。UDP/logic6.4ns、RX MAC6.4ns/phase1.1ns保持。

| 每個profile | Normal／queue-fault結果 |
|---|---|
| RF upload | 1553 input/output words exact，113 LAST，3 transfers；MAC22／28 frames |
| Constructed RF return | 113 input/output words exact，29 LAST，96／16／1-word transfers |
| Legacy | 20 raw frames全AXI bits等於同次MAC、3 PS payloads、1 ARP reply完整bytes/FCS |
| Queue fault | enqueued4/completed2/dropped4/queued2；HRE completed0，兩個資料方向仍完整 |

兩個方向各有initial／periodic stalls、held output檢查、active期間改寫MSS/IFG/TS、rearm邊界停64個logic cycles；輸出仍遵守trigger時latch的geometry，沒有hidden captures。RF-return input LAST故意與設定的fragment邊界不同；輸出依configured word geometry，符合此legacy介面。Return只到SM的UDP AXIS output，未連成返程Ethernet／Host receive，也未執行ASCII命令或C actor。

本次side-info等待模式關閉，對應repository的`arm_baremetal_app/rx_driver.c::triggerRX`實際source只寫bit31；bit29的舊寫法已註解，metadata packetizer另行設定。該函式還在trigger write之前先送ACK，不能用ACK當成實際arm或資料完成屏障。這些是唯讀source觀察，沒有執行firmware，也不代表目前BOOT使用相同binary；side-info等待模式尚未新增動態驗證。

失敗保留：duplex001為新增signals在instance後宣告的compile failure、沒有XSim；duplex002在有界模型結束時return零資料，原upload第一個1536-word transfer已完成。003將測試來源改為只在READY明確為1時前進，補充timeout snapshot後，同一RTL通過。原fixture的`while(!READY)`遇未知值可以提前推進；這是測試來源修正，不是實板無資料根因結論。

## 限定約束與完整接收鏈

同一個新OOC DCP副本先保存無例外的41 endpoints，再對exact hierarchy、FDRE/INIT0、source/destination model clock、逐bit direct net與接收鏈做guard。Gray policy依安裝的Vivado2022.2 XPM Tcl及[UG903非同步訊號約束](https://docs.amd.com/r/2022.2-English/ug903-vivado-using-constraints/Constraining-Asynchronous-Signals)、[bus-skew說明](https://docs.amd.com/r/2022.2-English/ug903-vivado-using-constraints/About-Bus-Skew-Constraints)。沒有直接source vendor Tcl中的CDC waiver。

- 8組Gray bus共36 bits：max-delay=source period（6.4或4.069ns），skew=min(source,destination periods)=4.069ns。36條actual paths仍timed，需求值、source/destination coverage與direct Q/D逐bit核對。
- 4個XPM reset與1個registered RX enable：只切來源FF到first receiving FF；scope不延伸到後續級。
- 兩個extended write-pointer Gray instances因FWFT模式有5級，其餘Gray為3級；reset為3級、RX enable為2級。**全部101條receiving-stage edges仍timed**，不是只查前3級。
- 最終finite interclock paths恰為36個Gray endpoints，5個scalar targets不在其中；explicit cell-to-cell query仍回傳path objects，但其SLACK/REQUIREMENT為空，不能用「非空集合」判定exception失效。

新full SM mapping為884 CLB LUT／1298 FF／2 BRAM tiles／0 DSP／0 blackbox。限定review的unplaced model **WNS +2.962ns、setup fails0、Critical CDC0**；8個Gray warnings不waive，沒有clock groups或ignored exceptions。Exported XDC含8個max-delay、8個bus-skew及5個single-bit false-path。Before/after cell/type/INIT/ASYNC_REG/clock inventory逐byte相同；原input DCP SHA保持，新constrained DCP獨立保存。

另外直接讀取兩份DCP內完整3,270,222-byte EDIF，比對結果僅一行serialization timeStamp不同；只正規化這一個metadata欄位後，其餘全部bytes一致。原始hash、正規化規則及唯一差異保存於`NETLIST_IDENTITY.json`，沒有正規化任何logical property，也沒有回寫DCP。

這只補上新SM OOC的內部CDC結構與模型約束；IO delay、physical clock/reset binding、clock停頓與metastability、routed skew/timing、整板assembly仍未合格。不能用上述WNS當成實板Fmax或production25ms資格，也不能把5個單bit例外外推成整組clock exception。

其他保留的失敗：inventory001未定義輸出root，開新candidate副本後Tcl失敗；review001以current_design NAME當module identity的guard失敗，後改由pinned DCP XML Top驗身；review002錯把explicit endpoint query非空當作未切路徑，另補齊5級鏈檢查後review003通過。舊root與狀態未升級，原P3從未重新開啟。

## 恢復與後續

先讀[CURRENT_STATUS.md](CURRENT_STATUS.md)。本階段binding在 `results/legacy_cdc_validation_001/ACCEPTED_EXECUTIONS.json`；獨立saved accounting為`results/LEGACY_CDC_ANALYSIS_001.json`。入口使用fresh root與既有owned/cooperative runner；完成結果不重跑。

接續同次router fault送達C actor、ASCII command consumer與DMA/firmware ownership，再完成MAC容量、返程網路與整板clock/reset/PNR。P3兩個MAC aliases及actual MMIO/peer仍未綁定；未上板、未發RF、未部署、未產生新IP，也沒有新增FFT／decoder／CB-TB CRC evaluation。
