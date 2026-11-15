# TCC1 CTRL reset-event preset 修正

2026-11-15：移除 `reset_event` 非同步 preset 前的多輸入邏輯。[cdc005](../results/tx_continuous_cdc_005/QA.json)通過26個獨立實例／35個frozen banks／16筆reset觀察；[新DCP review003](../results/tx_continuous_cdc_review_003/QA.json)確認單輸入preset cone且LUTAR-1消失，scoped模型整體WNS仍+.014ns。這一項解除先前的結構警告，沒有授予實體reset timing／CDC／PNR資格。

## 改變與保留的語義

舊版以 `ever_up && !ctrl_resetn` 觸發非同步preset；工具把多輸入LUT接到 `reset_event_reg/PRE`，產生LUTAR-1。新版[command port](../src/helix_isac/transport/rtl/tx_continuous_command_port.sv)的非同步事件只用 `negedge ctrl_resetn`，`ever_up`只參與同步冷啟動清除與失效判斷。

| 情境 | raw reset_event | lifetime處理 |
| --- | --- | --- |
| 初始reset、尚無已釋放CTRL edge | 1 | ever_up0，維持未啟用，不誤判暖reset |
| 第一個resetn已釋放的CTRL edge | 清0 | 同edge將ever_up設1，可開始正常命令 |
| ever_up1後的reset pulse | 非同步保留1 | command_ready立即關閉；下一個CTRL edge保留command_fault/fault_level |
| 暖reset後matching release或再送ARM | 保持1 | release可釋放原bank，不能清掉lifetime poison或自動rearm |

RF soft reset仍不清mailbox／cookie／held bank。在途請求與雙lane回覆不被CTRL reset清空；Host必須核對transport fault，不能以舊的完整快照宣稱目前健康。未新增clear-fault／RF_STOP命令，實際core／RF wrapper／44-word ABI未改。

CTRL停鐘時，只先保留raw事件，command_fault/fault_level仍需CTRL edge才更新。queued ARM負向案例明確先讓CTRL恢復並留下poison，再恢復RF；本輪不宣稱CTRL停鐘時能立即停止RF。100ps短pulse是RTL constructed stimulus，不是實體最小pulse width／recovery/removal規格。

## 實際新證據

`cdc005`使用原廠XPM assertions、RF4069ps／CTRL10000ps offset830ps與實際TCC1 owner。六個新實例涵蓋：短暖reset、停CTRL且held bank、CTRL/RF都停時的queued ARM、已接收一半回覆時reset、cold reset跨CTRL停鐘後正常bootstrap/ARM，以及第一個cold-start edge之後立即發生的暖pulse。

16筆[reset observations](../results/tx_continuous_cdc_005/work/TCC1_RESET_PROBES.jsonl)直接匯出ever_up／raw event／fault／ready／bank-valid／last-cookie／busy／lanes；Python逐欄核對。35份bank經同一嚴格consumer辨識；暖reset-held／queued ARM／partial lane回覆均因transport poison拒絕。冷啟動bootstrap與ARM可正常通過，matching release不會清掉poison。

[舊29份bank比較](../results/tx_continuous_reset_validation_001/LEGACY_BANK_COMPARISON_001.json)全部逐byte相同，另六份是新reset情境。這是上述情境的相容證據，沒有宣稱任意刺激下的formal equivalence，也未重跑舊PASS來替代新測量。

`tx_continuous_cdc_ooc_003`依新的26／35／16功能收據合成，原part／tool／RF4.069ns／CTRL10ns不變，blackbox0，RF內部WNS+.014ns、CTRL+8.439ns。raw all-clock−.281ns仍保留為未加scoped約束的原始結果。

`tx_continuous_cdc_review_003`只開上述新DCP副本：1768資料bit保留4.069ns max-delay／bus-skew，僅8個first-stage例外，14條接收級間仍受檢；全部1776跨域接收端點覆蓋。約束前後primitive／type／INIT／ASYNC_REG inventory逐byte不變，scoped整體WNS+.014ns。

[實際preset inventory](../results/tx_continuous_cdc_review_003/RESET_PRESET.tsv)：`mailbox/reset_event_reg`為FDPE、clock為ctrl_model、PRE由 `mailbox/reset_event_i_2` 的LUT1／INIT `2'h1` 驅動，唯一來源是top port `ctrl_resetn`。方法學報告中LUTAR-1消失；[前後比較](../results/tx_continuous_reset_validation_001/RESET_PRESET_COMPARISON_001.json)保留舊警告、最新報告與完整來源。

CDC的1768個握手data warnings原樣保留，沒有waiver或blanket clock groups。missing I/O delays與實際clock/reset／pulse width／placement／routing／metastability仍待正式平台驗證；+.014ns餘裕很小。

## 來源與接續門檻

新功能／OOC／review的current publications改放 `results/tx_continuous_reset_validation_001`，舊CDC驗證目錄的兩份publication及原receipts不變。review入口只新增允許本輪自產OOC003路徑，仍拒絕原P3；compiled RTL需與目前來源一致。跨域分析的內部slack與pinned輸入OOC比對，不能以舊WNS替代新設計。

下一步核對既有FCG1/profile freeze與symbolic AXI frontend／Host backend，將TCC1命令與profile身份接到實際候選控制路徑，再接同SDK/HSC/MAC→原IFFT/CP/FIR continuous多框與同批numeric。SoC／BSP／firmware／DMA、PNR／整板timing、真camera/phone、長時RF影片與相干Range-Doppler未完成；本輪無板卡／RF／部署／原P3開檔。

Host153 **1097／1097**，935份來源執行前後一致；[final audit](../results/TX_CONTINUOUS_RESET_FINAL_AUDIT_001.json)核對4572pins、2492個registry全terminal／owned0，2329份preHost pins封存。既有共享來源、歷史、license、BSP與原DCP保持。

後續[TGP1 TX profile綁定](TX_PROFILE_BINDING.md)已核對實際TX recipe與原OFDM／upsample slaves，新增可重用profiled owner，16cases／14banks通；RX FCG1值未用作TX證據。新composition尚無OOC／timing資格，先前+.014ns只屬本文件已驗證的版本；TCC1 register frontend／Host backend與fullSDK continuous仍待。
