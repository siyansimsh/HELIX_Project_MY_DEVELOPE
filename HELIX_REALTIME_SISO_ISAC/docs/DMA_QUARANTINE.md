# 共用 DMA 故障隔離與停止觀察

此候選延續 exact 4.900 GHz / 30 kHz SCS continuous SISO ISAC。它補上 HMS 軟體 poison 與未完成 DMA buffer 之間的隔離契約；目前驗證範圍是 Host C、建構的寄存器回覆與 A53 可重定位物件，未執行裝置 MMIO。

原始 `arm_baremetal_app/udp_driver.c:sendUDPcmd` 直接寫共用 `tx_buf` 並呼叫 `send`，即使 send 失敗仍回傳成功。`udp_dma_driver.c` 的 TX 錯誤 ISR 呼叫 XAxiDma_Reset，RX 錯誤 ISR Pause 後 Reset，均影響共用引擎。原檔保留，不把這些路徑連入新的單 actor 執行契約。

原 `loadSSB` 先同步送 ACK，再 recvUDP／loadLBM，失敗時還可能再送回覆；`triggerTX`／`triggerRX` 在同步 ACK 前後寫 stream manager。單純攔截 sendUDPcmd、延後一次傳送，不能證明這些指令的交易順序與 bulk 接收契約相容。受控 handler adapter 與分階段 SSB 上傳仍是下一項整合工作。

## 安裝與生命週期

1. 先建立排他 RX／TX backend、owner、HPR、HMS 與 wire adapter；HMS 必須尚未第一次 arm。
2. `hdq_xaxidma_bind` 核對兩個 backend 指向同一個已初始化的歷史 simple DMA，取得 CR／SR 回呼。這個 bind 不讀寫裝置。
3. `hdq_bind` 在兩個 owner 安裝操作 gate。初始化與健康狀態 poll 不讀寫裝置；正常 HRE、ASCII 與無回覆交易繼續使用原 HMS／HPR／HDTX。
4. 同 actor 遇到停止／故障時呼叫 `hdq_stop`；或在 HMS_FAULT 後呼叫 `hdq_poll`。先關閉兩個 gate、poison HMS，再讀 CR 並清除 RS 與 IRQ enable。只寫 CR，不寫 reset、SR W1C、地址、LENGTH，不作 cache 維護或 buffer 清理。
5. 後續 poll 每次最多四次寄存器讀取；兩個完整 sweep 都看到 BOTH RS=0、BOTH Halted=1 才報 HALTED。Idle、IOC、vendor ring 的軟體 RunState 都不足。
6. 任何結果均持續隔離兩個 buffer；沒有 resume、reset、rebind、reclaim API。HALTED 不退列 pending reply、不增加完成數、不保證 PL/FIFO/MAC 已排空，更不代表 RF_STOP。

若某次控制讀寫回呼失敗或逾時，停止當次觀察並保留已寫 channel mask，不重試不確定的寫入；因此不能宣稱另一個 channel 已收到停止要求。兩個 buffer 無論如何都隔離。poll 次數上限另可處理軟體時間停滯；這無法處理 CPU 卡在 AXI MMIO 或硬體 counter 不能讀取。

AMD PG021 說明清除 RS 後 Halted 可能延遲，並指出停止中的 S2MM 資料完整性無保證；reset 任一側會重置整個引擎。[S2MM control](https://docs.amd.com/r/en-US/pg021_axi_dma/S2MM_DMACR-S2MM-DMA-Control-Register-Offset-30h)、[S2MM status](https://docs.amd.com/r/en-US/pg021_axi_dma/S2MM_DMASR-S2MM-DMA-Status-Register-Offset-34h)。本機封存 vendor `XAxiDma_Pause` 只清 RS 並更新軟體 RunState，並未等待硬體 Halted；本候選直接觀察 CR／SR，不以該軟體欄位當停止證明。

## 驗證與剩餘門檻

`scripts/test-dma-rx-owner --quarantine --root results/<fresh-root>` 使用現有 managed runner。正式結果入口是 `results/dma_quarantine_validation_001/ACCEPTED_NATIVE.json`；編譯／測試來源、工具、依賴、程序與 terminal identity 均在新 root 封存。

19 個 C 情境透過既有 sealed HMS library 執行真實 HMS／HPR／RX／TX owner；DMA/cache、handler device hook、MAC event 與 CR／SR 回覆均為 Host fakes。正常 mixed／無回覆路徑、故障 gate、完成 prefix、兩側 halt、IOC/Idle 誤判、讀寫錯誤、模式錯誤、時鐘倒退／溢位／凍結、逾時與 callback 重入皆涵蓋。

真實歷史 BSP headers 下編譯 core 與 XAxiDma backend，並形成 A53 relocatable partial；仍有 hct_size、hms_stop、memset 待正式 firmware link。此處沒有 startup／main／linker、DDR/MMU/cache mapping、GIC 或 SoC 實體配置。

原生第一次測試因 archived PROJECT 路徑解析錯誤，0 tests／0 A53 objects，保留 FAILED。002 的17案例通過後，加入重入與初始時鐘保護；003的19案例通過。一般 Host131 回歸915/915後，發現該新測試會將 HALT_QA 的 test path 寫回003 root；原始003 HALT_QA bytes無法取得，不重建或冒充原檔。偏差保存在 QA_SCOPE_CORRECTION.json。修正為只有專屬測試環境才寫 QA，使用新004 root重驗19案例／2 A53 objects，之後Host132再通915/915，並核對004的兩個QA SHA完全不變。Native004與Host132為本階段正式入口；所有早期PASS／FAIL與偏差保留。

尚需把 IRQ-first guard 與這個停止器接成單一正常／錯誤排程、測試 real backend 的受控寄存器模型與新 RTL full top 故障、完成正式 firmware／SoC／OOC／CDC／PNR。未新增 P3 開檔、綜合、RF acquisition、板卡或部署；original P3 開檔額度仍為0。

後續[FAULT_SCHEDULER](FAULT_SCHEDULER.md)已補同actor IRQ guard排程及實際backend C的受控寄存器存取。16C／1A53、fresh正常與UDP停鐘兩案例及Host935通；雙側停止要求早於nonce/bank，Halted與bank獨立。不將明示DMA CSR測試模型升級為vendor IP或實體quiescence。
