# DMA1／LBM 非阻塞 loader

`native/lbm_loader.c` 提供 HSC 相容的 begin／poll／abort，以及獨立
poll_stop。它保留明確 CPU-to-DMA mapping、exclusive upload arena 與
buffer ownership；不初始化 DMA、不設定 IRQ，也沒有實體 GPIO backend。

參考來源完整副本：`results/lbm_loader_validation_001/reference_archive`。
原 `tx_dma_driver.c:SendPacketsDMA` 同步 Busy 等待，逾時 break 後仍回傳
成功；這是來源觀察，沒有證明任何歷史 RF 故障由它造成。原 loadLBM 會
sleep 與切換 START／LOOPBACK，不能直接充當非阻塞 HSC callback。

| 契約 | 新元件行為 |
| --- | --- |
| DMA1 | pinned base B0010000、TX-only/simple、32-bit address、256-bit data、DRE1、MaxTransferLen16383。拒絕 DMA0／其他幾何。 |
| 記憶體 | CPU／DMA base64對齊、capacity64倍數、total16倍數且最多262144；低 DDR 範圍由 pinned BSP 檢查。CPU mapping 由 caller 明確提供。 |
| 初始化 | 純 init 不做 I/O；bind 只讀 CR／SR，拒絕 stale IOC／error／不明 running engine，不 reset／ack／adopt。 |
| 載入 | START80=0、LOOPBACK82=0、RESET83=1，非阻塞等待至少10us；RESET=0、LOAD81=1，flush整個exclusive arena一次，逐段 SDK submit <=8192。 |
| 完成 | 每段須 IOC＋IDLE，錯誤優先且不 ACK；最後一段完成後等待至少1000us，才 LOAD=0／LOOPBACK=1／START=1。時間只是 reference minimum，未證明 FIFO occupancy 或實體 CDC settling。 |
| 取消 | 關閉三個 GPIO gates，只清 DMA1 TX RS一次；不 reset、不清 error、不回收 buffer。需獨立 poll_stop，連續兩次 HALTED 才可 isolated。GPIO cleanup失敗保留 isolated0。 |
| 異常控制值 | 發現 CR RESET／其他禁止模式時不寫回 CR，避免重新觸發 reset；GPIO關閉後仍維持未隔離與 buffer保留。 |
| 有界執行 | 無 sleep／Busy loop，每 poll最多一次SDK submit；absolute deadline不延長，正常與停止各有poll budget；callback reentry不能重新開gate。 |

Native目前18項測試，另含18個 invalid-init 子案例。4032／16400／262144
均以實際 SDK `SimpleTransfer` 產生地址／BTT，模型裝置接收內容相同；
16400為8192＋8192＋16，262144為32段。測試包含 idle無IOC、錯誤／不完整
IOC、SDK拒絕、deadline／倒退／固定時鐘、GPIO失敗／reentry、未HALTED
不釋放、禁止CR writeback，以及diagnostics不能覆寫driver。

HSC Native整合使用先前已驗的同DMA0 HDB／SDK library，把 loader callbacks
直接接本C元件；4032與16400完成，loader pending不rearm RX，取消時DMA0
先關RX／TX／HMS，再要求DMA1 stop。DMA1已完成8192 prefix後取消不宣告
整筆成功，原upload bytes保持；DMA0／DMA1 stop須分別輪詢。wire／PBM1／
PFS／GPIO／clock／cache／device memory為模型，HCT初始化用saved tape。

`lbm_loader_native_001`、`002`、`003` 均保留 PASS，但source不同：002補
禁止CR writeback與測試；003再補diagnostic輸出不能alias driver。當前
qualification為003，前兩次不當作current binary。003另完成一個A53
object與既有HDB／SDK partial link閉合；不是完整firmware或部署資格。

後續已完成 [fresh RTL load／loop 聯跑](LBM_RTL_LOAD_PATH.md) 四例；發現參考循環FIFO僅8192 bytes，獨立候選改為262144 bytes，不能把原Native結果當實體容量資格。接續整合raw輸出與完整modulator／payload控制介面，驗證KEEP／TLAST／GPIO
sync／FIFO容量／load-to-loop與取消；再補bounded實體GPIO backend、完整
coordinator stop、PS AXI／GIC／MMU／startup／main與physical整合。當前沒有
新XSim／FFT／CRC／synthesis／板卡／RF，原P3 DCP額度0。

結果入口：`results/lbm_loader_validation_001/RUN_INDEX.json`、
`results/LBM_LOADER_FINAL_AUDIT_001.json`。
