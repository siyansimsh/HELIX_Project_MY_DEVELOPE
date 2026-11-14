# DMA0 SDK 與 fresh RTL 聯跑

本階段完成同一個 HDB／XAxiDma 物件、原 RX／TX／stop backend、SDK
`Busy`／`SimpleTransfer`、HSC 與 fresh MAC／PBM1／PFS／HWE／LWE 的聯跑。
DMA 暫存器、裝置記憶體、cache 與 loader 仍是 Host 模型；未操作板卡。

| 案例 | 收據 | 同次觀察 |
| --- | --- | --- |
| canonical4032 | `results/dma0_sdk_rtl_002` | RX4／TX3；bulk4032與來源相同，下一筆 readReg6 等待 loader ready 後才接收。 |
| multipart16400 | `results/dma0_sdk_rtl_003` | RX6／TX3；8192＋8192＋16 bytes 重組相同，下一筆命令正確。 |
| UDP clock stop | `results/dma0_sdk_rtl_004` | early PS IRQ、尚無 bank 時關閉 RX／TX／HMS，使用同 SDK register image 雙 stop；恢復時鐘後取得 immutable fault bank。 |

兩個正常案例皆 HWE retired1／LWE retired2、RX dropped0；停止案例保留
HWE1／LWE1 的完成 prefix，upload 全區仍為 canary，loader 未開始。
loader abort callback 觀察到的 owners 為 RX5／TX6／HMS4，DMA stop_calls1，
最終 HDQ_HALTED3／isolated1。舊 RTL stop-only CSR 的操作50／51在此模式
直接 fatal，actor 亦拒絕這兩種操作，避免第二份 DMA 狀態影響結論。

接收使用同次 `PS_DMA_RX_*.hex` 中 KEEP 選定的 bytes，送入唯一的
HJD 裝置模型；原 RX backend 讀取 actual BUFFLEN、清除 IOC W1C，再
invalidate8192。SDK 每次寫入 RX BTT8192；正常 TX BTT 為96／4／4，
傳送使用 SDK-owned buffer 的實際資料。HMW／HWE／HLE 透過 fresh CSR
取得同 frame 完成，MAC 完成單獨成立時仍不退休，須等 DMA IOC。

`results/dma0_wire_native_001` 為本階段單一 library：原12項 Native 測試
通過，加入實際 HMW／HWE／HLE sources，沒有載入舊 fixture libraries。
只有 MMIO／cache headers 與未使用的 A53 clock 有明示 Host overlay，
vendor driver struct 與兩段 SDK submission 函式保持。新增 wire C 的
A53 closure 未在此重做；上一階段 HDB A53／data-only layout 證據保留。

首輪 `dma0_sdk_rtl_001` 因測試讀取命令沿用產生器預設 value42／strobe15，
實際回覆 BAD_REQUEST，actor 預期 FCG1 而失敗；原收據及協作停止證據
保持 FAILED。修正明確 value0／strobe0 後以新 root 執行，不重寫舊結果。
Native binary 不需重編；每個 RTL input 保存與該 binary source generation
的差異，僅允許 actor／fixture factory 兩檔，production C 保持一致。

完整 top 有被實例化，但這三例 FFT input／selected 均0，沒有新的 FFT
或 CB／TB CRC 資格。實體 DMA IOC、cache／DDR／MMU、IRQ／GIC、PS
AXI／base map、clock/reset、完整 firmware、physical OOC／PNR／timing、
連續 RF／Video／Camera／相干 RD 仍待驗證。

後續已新增 [DMA1／LBM 非阻塞 loader](LBM_NONBLOCKING_LOADER.md) 的Native與HSC整合，並完成 [fresh RTL LBM raw path四例](LBM_RTL_LOAD_PATH.md)，完整modulator／實體整合仍待驗。歷史 `tx_driver.c:loadLBM` 會同步
呼叫 `SendPacketsDMA`、sleep 並啟用 START／LOOPBACK，不能直接拿來作
HSC 的非阻塞 callback；須先保存來源／DMA1 geometry／GPIO 契約，再
實作有界 begin／poll／abort，保留 fault 時的 buffer ownership。

結果入口：`results/dma0_rtl_validation_001/RUN_INDEX.json`、
`results/DMA0_RTL_FINAL_AUDIT_001.json`。所有板卡、部署與 RF 操作仍須
當次明確授權；原 P3 DCP 額度0。
