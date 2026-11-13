# 完整 FCG1／FFT／RXR1／原 MAC 的 OOC mapping

`configured_mac_synth_001` 已完成新的完整 digital composition mapping；`configured_mac_cdc_review_002` 在同一份 DCP 完成接線與 scoped model-clock review。473/473 Host／localhost tests 通過。只有一次 synthesis，沒有重跑完成的完整 FFT/MAC XSim 或 RF。這是上板前的離線證據，整體 continuous ISAC 目標仍 ACTIVE。

## 完整候選與實際 mapping

新增 `rx72_configured_mac_xgmii_candidate.sv`，包含上一輪已模擬的 FCG1／原完整 VHDL FFT／tap／RXR1-RXS1／serializer／owner-deadline 路徑，以及原 `eth_mac_10g_fifo`。保留 legacy whole-Ethernet TX input，並把 MAC 的 XGMII RX、RX Ethernet output及ready向外提供，供後續既有控制／ARP parser整合。沒有把 RX Ethernet 丟棄或接回UDP payload port；尚未執行 actual ARP protocol或新的MAC RX functional simulation。

新頂層使用固定 TEST-NET model endpoints（192.0.2.10→198.51.100.20、UDP10011；MAC02:aa:bb:cc:dd:01→02:aa:bb:cc:dd:02），預設owner64格，保留1048576-cycle deadlines。原MAC參數同既有reference：64bit／PTP off／padding與DIC on／IFG12／TX和RX FIFO_DEPTH9000／frameFIFO。這些是模型設定，尚未選定實際fronthaul、改NIC或配置physical SDK。

完整mapping無blackbox：15,799 LUT、30,753 FF、67 RAMB36＋14 RAMB18（74 tiles）、36 DSP。實際原81份VHDL、vendor FIFO與AXI Clock Converter的guarded新synthesis targets、原MAC RTL均列入compile pins。沒有改共享RTL／P3修補；原XCI保留，新IP產物限fresh results root。

## 原失敗收據與同 DCP review

Synthesis outer收據保留FAILED：DCP與resource reports完成後，附加診斷把原MAC一位元向量`tx_axis_tuser[0]`當成scalar而失敗。原mapped DCP、黑盒0、inventory及tool rc1均保留；不改寫為原tool PASS。

Review001修正scalar/vector解析後，保留372條partial connection witnesses；直接核對hierarchy的`mac/tx_clk`→`udp_clk`時失敗。實際最佳化後，重複的MAC TX/RX hierarchy clock inputs為`<const0>`，實際FF並未由這些未使用alias取clock。Review002改查全部891個MAC＋363個owner FD primitive的實際C pin，1,254個均屬`udp_model`；完整net與C-pin clock proof另列TSV。沒有改DUT、重新synth或產生新IP。

最終371條逐bit net-segment witnesses涵蓋TX Ethernet、實際MAC XGMII→owner TERM input、XGMII外部port、RX XGMII→MAC、RX Ethernet／ready及fault回饋；TUSER的實際vector-zero pin保留在收據。53,437筆cell／type／INIT在review前後sorted/tokenized完全相同。

保留14項Synth8-11014 declaration warnings。實際mapping另核對11個INIT0 FDPE事件、guard45與owner267共312個被警告output register bits皆INIT0；不以警告文字推論INIT遺失，也不隱藏警告。

## CDC 與 timing 範圍

同DCP重設timing，建立RF4.069010416ns／UDP6.4ns／control10ns三個model clocks，未加blanket clock groups。26條single-bit first-stage exceptions、10組仍timed buses、71個scoped receiving FF有具名核對。Actual RF bundle622 source／1024 destinations、UDP bundle1009 source／1024 destinations；不是前一版1002的假設。

10組bus共有1,949個actual unique source FF、1,963條destination timing paths（含14個以source-Q/destination-D net identity證明的aliases）、411個GND/VCC driver destinations，完整覆蓋2,374個destination bits。每個bound都有有效requirement與逐bit witness，未將整條bus設為false path。

CDC Critical0；保留CDC-6 Warning1、CDC-15 Warning12與CDC-3 Info26。WNS+0.041ns／WHS+0.033ns為unplaced model估計；415input／666output沒有I/O delay。沒有placement/routing，不能宣告physical clocks/reset、full CDC、routed timing、PHY或RF資格。

## 實際 MAC clocks 與下一步

Reference `udp_stack_64b_top.v` 的MAC ports分別使用`phy_rx_clk`、`phy_tx_clk`、logic `clk`，但後續source稽核查到直接宣告`wire clk=phy_tx_clk;`；不能按port名字推導TX／logic跨域。新wrapper刻意要求三者同`udp_clk`，RX recovered domain仍待physical整合。P3實際routed clock net是否相同／相關仍UNKNOWN。整合前須由同一pinned P3 DCP證明identity，再決定是否需要native-TX-domain observer／CDC；目前observer僅WIP、未編譯或整合。模型watchdog不能觀察整個clock停止，原native12TB／25ms gates不變。

`MAC_CLOCK_BOUNDARY_CONTRACT_001.json` 保留先前按port名稱的audit時間點；新增alias與[SD-FEC/P3診斷](SDFEC_P3_DIAGNOSTIC.md)分開記錄。接續工作為actual boundary、physical SDK／immutable endpoint契約；只有證實不同domain才整合額外CDC。實板base map、clock/reset、整板TX修補保留、PNR、continuous RF video與phase-qualified fan RD仍待完成；板卡／部署／RF／NIC變更需要當次明確授權。

## 依使用者提示檢查 .gen

已唯讀檢查repository根目錄`.gen`及`HELIX/HELIX.gen`：前者9份`sd_fec_probe.xml`皆宣告`sd_fec@2018.04`，沒有DCP；後者186個files內無DCP／HWH。35份XCI與9份probe XML均保存SHA pins。未找到可解除先前P3 open_checkpoint阻擋，或可替代同一pinned P3 routed boundary的證據。

`P3_GEN_INSPECTION_001.json` 原分類`INSPECTED_LICENSE_BLOCK_NOT_RESOLVED`保持為歷史觀察。後續使用者授權的獨立診斷已確認本機license可checkout，且明確指定license的子程序成功開啟原pinned P3 DCP；接點query隨後因Tcl object型別錯誤中止。原一次重試已用完，修正diff及離線contract測試已備妥，額外一次唯讀query待授權。詳見[最新診斷](SDFEC_P3_DIAGNOSTIC.md)；較舊HWH仍只作metadata，未改license或vendor。

完整pins見 [EXPERIMENT_INDEX.md](EXPERIMENT_INDEX.md)，恢復讀 [HANDOFF_CURRENT.md](HANDOFF_CURRENT.md)。
