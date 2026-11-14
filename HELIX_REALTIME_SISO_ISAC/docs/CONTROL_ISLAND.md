# 共用 AXM 的 FCG1／RXR1／ISQ1 target island

`axi_control_island.sv`把一個 production AXM／AXT1 actor 與三個實際 targets 組成可掛接的 RTL：window1 是既有 FCG1 clock converter／guard，window2 是完整 RXR1／RXS1 session／producer／frame CDC，window3 是完整 ISQ1 binding／sequence core／snapshot。未選中的 target 不接收 VALID 或 response READY；每筆 window／offset 在 AXT1 保存至完成。這批沒有修改原 target、PS entry、HWE、原 FFT 或共用 MAC。

FCG1 輸出原始 RF AXI ports，供既有 full FFT configuration slave 掛接；本次 fixture 接原 `OFDM_DEMOD_AXI_LITE.vhd`，沒有執行 FFT datapath。RXR1 的 payload、egress completion／idle 與 fault ports保留為外部接點，這批接 counted payload sink model，沒有 serializer／MAC／FCS。它尚未接回上一批128-bit RX/HDS/MAC完整鏈，也尚未掛入正式 BD。

## 同次四個 cases

`control_island_003`四個 cases PASS，共 **179個 AXT1 completion banks**；正常case176個，三個負例各1個。所有 banks 都由 AXM staging／submit／latch／24-word readback 取得，獨立分析依同一 AXT1 tag核 target window、address、data、strobe與response，未按時間近鄰配對。

| Case | 實際觀察 |
|---|---|
| 0 正常三目標 | FCG1 profile CP／bins／seal、原VHDL2writes／2reads；RXR1實際PREPARE／START／STOP；ISQ1實際binding與snapshot。Engine/frontend/session faults皆0。 |
| 1 RXR1未latch read | Actual RRESP2、engine fault64，只有RXR1一筆AR/R。RX session最終fault24，不能當健康控制。 |
| 2 FCG1 pending時短bus reset | RX clock停止後，AXI reset只脈衝1ns，再恢復clock；原VHDL CPwrite完成一次、一次B，AXM frontend fault16保持、engine fault0；RX session最終fault24。沒有重送或宣稱RF_STOP。 |
| 3 不存在的window4 | AXT1 BAD_REQUEST／argument fault16；三target全無AW/W/AR/B/R。 |

正常case的target握手：FCG1 3writes／1read、RXR1 30writes／100reads、ISQ1 9writes／33reads；FCG1的SEAL包含兩次原VHDL read，因此外部target read分母不同於原VHDL read分母。

## RX與TX身份、資料及clock範圍

正常 RXR1 session 實際通過 RF／UDP／control handshakes，採用獨立nonce `5566778800000202`、epoch1、command cookies1/2/3。Constructed grid在tap event入口注入12,180個64-bit words；完整 producer／frame CDC輸出12個RXM1 datagrams，重組97,440 bytes逐位元符合輸入，SHA-256 `56d013b3c8737fc0012d1be04ec4260b698db238ec73bcf4f99c9d16e6137ad7`。STOP bank觀察1grid／12committed／12delivered／12sink-completed；sink完成不是Host或MAC完成。

ISQ1 採用另一nonce `99aabbcc00000404`，在自己的 TX reset asserted期間以AXM bind。獨立seq clock收到commit／release／start／complete各一次，再取得cookie77、epoch1的32-word frozen bank；這不是RX grid與TX waveform的同筆RF配對。AXM另用nonce `1122334400000101`；三者沒有混為BOOT identity。

Model clocks為control10ns、RX RF4.2ns、UDP6.4ns、TX sequence7.4ns，RX／TX ports分離。Metadata time／phase flags為0；沒有建立RF sample ticks、phase coherence或fan RD資格。`cfg_ctrl_resetn`與`cfg_rf_resetn`是configuration lifetime resets；`axi_resetn`只清frontend channels並保留poison，不能用來重新綁定或撤銷已送出的target交易。Physical pulse-width／reset-tree／PNR尚未qualified。

1ns短bus reset案例只核對AXM pending write與RXR1 fault觀察，沒有授予所有frontend相同的短脈衝捕捉資格。正式掛接的`axi_resetn`須由上游PS fabric的control-domain reset-release提供並滿足各frontend取樣條件；ISQ1的bus reset目前仍依有效control edge取樣。

## 本機 PS schema與正式掛接缺口

新 `PS_REFERENCE_CONTRACT.json`唯讀封存本機 BD／PS XCI：HPM1有39個logical signals，data128／address40／ID16／AWUSER16／ARUSER16；HPM1 clock接reference PL0、PL resetn0接reset_block，原interconnect仍為25MI／25segments。沒有新增或分配physical AXM／HWE base，也沒有修改BD。

現有`ps_axi128_entry`缺少PS的AWUSER／ARUSER兩個ports，並有PS未提供的AWREGION／ARREGION ports。這些差異已明列，尚未實作正式adapter。AMD文件說明PS interconnect在AxUSER傳遞master identity；因此不能把未處理的USER metadata視為已驗的存取控制或BOOT身份。[UG1085](https://docs.amd.com/r/en-US/ug1085-zynq-ultrascale-trm/High-Performance-PS-to-PL-AXI-Interfaces?contentId=yQRcmFEQ60eLIyTbPly5hQ)、[PG201 ports](https://docs.amd.com/r/en-US/pg201-zynq-ultrascale-plus-processing-system/Port-Descriptions)。本機2022.2 XCI決定實際port寬度，文件沒有替代該source證據。

## 失敗保留與下一步

001漏列既有`axis_async_fifo`相依檔，002漏列precompiled XPM library，均在elaboration回傳1、尚未開始simulation。003複製已雜湊的FIFO source與FCG converter wrapper、使用單一precompiled XPM library後PASS。沒有修改共用FIFO／vendor IP或覆寫前兩份失敗。原vendor models與其library檔案維持原SHA，沒有IP generation、C／A53 build或synthesis。

接續將這個production island掛回128-bit控制入口與HWE/MAC完整模型，完成PS USER／REGION adapter及明確map/reset契約，再建立正式SoC candidate、real BSP DMA/cache/MMIO/GIC與startup/main/linker。新island尚未有mapped synthesis／整板physical timing資格；舊entry-only WNS+4.981不延伸套用。完整continuous SISO ISAC目標ACTIVE，所有新板卡／部署／RF／接線仍須當次授權。

後續[PS39與128bit完整控制鏈整合](PS_CONTROL_ISLAND.md)已將本production island掛回HWE／原MAC，並完成ISQ1完整bank的32個fresh HRC/HRA返程；RXR1 payload／原FFT datapath與正式SoC仍待同組合整合。
