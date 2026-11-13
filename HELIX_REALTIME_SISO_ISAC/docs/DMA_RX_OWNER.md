# DMA RX owner 與 cold-clock 驗證

新增 `native/dma_rx_owner.{h,c}`、`dma_rx_control.{h,c}` 與真實 XAxiDma 9.15／Standalone 8.0 的 A53 backend。Host 執行使用明確 fake DMA/cache hooks；A53 僅編譯與部分連結，沒有執行 MMIO、板卡、RF 或部署。

## 接收與 buffer 使用權

單 CPU actor 狀態為 `IDLE → DMA → READY → LEASED → IDLE`。`hdrx_start` 先對完整 allocation 做 cache prepare 再提交；`hdrx_poll` 要求 IOC、IDLE、無 error／halted、合法實收長度與 cache complete。`hdrx_take` 交付 const view，包含 lifetime、transfer、實收長度；`hdrx_release` 精確匹配才能重用。重複提交、錯誤 lease、callback 失敗或取消都保留 sticky fault；沒有自動 reset、rebind 或釋放不確定 buffer 的 API。

Buffer 必須獨占、64-byte 對齊、容量為完整 cache lines，metadata 不得共用 cache lines。DMA 期間 CPU 不得寫入 buffer 或 dirty alias。實際 BSP 的 FlushRange 是 InvalidateRange 別名，A53 實作使用 CIVAC、64-byte stride 與 DSB。CPU virtual address、DMA address 與低 DDR 保留範圍由呼叫端明確提供；linker／MMU／current BOOT 尚未綁定。

`max_packet` 必須涵蓋所有上游來源可能送來的最大 packet，容量也必須足夠。S2MM_LENGTH 在完成後更新為實際 bytes；容量小於來包的行為未定義，事後檢查不能補救。因此 backend 在 IOC 前不把該 register 當實收長度。[AMD S2MM_LENGTH](https://docs.amd.com/r/en-US/pg021_axi_dma/S2MM_LENGTH-S2MM-DMA-Buffer-Length-Register-Offset-58h)。線上 PG021 7.1 發布於 2025-06-24；實際編譯使用保存的 2022.2 BSP inputs。

`hdrx_control` 將實收長度傳入原 `hct_handle`，同步消費後交還 RX lease。回覆 buffer 必須獨立並存活至 TX 完成。96-byte HRE 在 512-byte allocation 可以解析；95-byte completion 即使尾端仍有完整舊 HRE 也拒絕，輸出及 sequence 不變、零新增 AXM I/O。RX release 不代表 TX、peer ACK、RF_STOP 或 DMA quiescence。

## 真實 BSP backend

`hdrx_xaxidma_bind` 核對歷史 ETH DMA：simple／非 Micro、單 S2MM、32-bit address、64-bit stream、無 DRE、26-bit length，以及明確低 DDR allocation。輪詢模式拒絕 RX IRQ enables、reset／keyhole／cyclic 或殘留 completion/error。完成時先保存 SR 與實收 LENGTH，再 W1C ack IOC，之後對完整 allocation 做 cache complete。尚未安裝 GIC handler；其他程式不得同時使用 S2MM 或 reset 共用引擎。

任一通道 software reset 都會 reset 整顆 DMA，停止也可能截斷 stream，所以 RX error 不自動 reset。[AMD S2MM_DMACR](https://docs.amd.com/r/en-US/pg021_axi_dma/S2MM_DMACR-S2MM-DMA-Control-Register-Offset-30h)。實際 TX owner、timeout／fault supervisor、IRQ、新 CSR／peer 與 memory mapping 仍待整合。

## 保存的執行

| Results root | 結果與範圍 |
|---|---|
| legacy_cold_start_001 | 兩個新 clock profiles，完整 MAC/C 68 wire/FCS、202 callbacks／2 原 VHDL writes；兩批各1553 upload／113 return words。 |
| dma_rx_owner_001 | Native6 PASS／3 ERROR：封存程式的歷史結果路徑錯誤。兩個快速 metadata 程序有實際 wait/0，但未觀察 start identity，原 FAILED／UNKNOWN 收據保留。 |
| dma_rx_owner_002 | 修正資料 SHA binding 後 native9/9 PASS；三個 candidate 與 vendor DMA 共四個 A53 objects 完成。Vendor cache 使用 GNU asm，strict C11 編譯失敗，原 FAIL 保留。 |
| dma_rx_owner_003 | SHA 沿用前四個 objects 與 native9/9 結果；只新編譯 GNU11 cache object，再連結六個歷史 C core objects。合計十一個 objects 的 AArch64 partial ELF，仍非完整 firmware。 |

Partial link 已定義 hdrx_control、hdrx_xaxidma_bind、hct_handle、XAxiDma_SimpleTransfer、Xil_DCacheInvalidateRange；尚未解析 XAxiDma_BdRingStart 與 memcmp/memcpy/memset。缺 startup、main、linker script、完整 BSP libraries、supervisor／IRQ 與 target execution。

003 worker實際exit0、檢查收據PASS，但詳細scope字串交給只接受PASS的supervisor造成外層exit1。原收據不改，後續入口已修正canonical outcome，不重跑完成前綴。002／003 使用先登記PID identity再exec的gate，避免快速退出競態。001兩筆另以原parent／child command、wait、terminal與source archive做pinned audit，明示沒有還原start ticks；原失敗狀態不升級。

Host104執行671項，669通過、兩個歷史artifact測試仍要求processes.py等於舊SHA。修正為核對原封存bytes，現在的namespace／parent-wait行為由ProcessTests另外驗證；原Host104 FAIL保留，後續Host105見獨立收據。

## Cold-clock 的實際觀察

Late profile在UDPcycle1644啟RF clock；此前接受2 upload words但TX FIFO queued=0，不能稱為已進FIFO。RF edges中SM reset-low=0，FIFO busy45 edges；local release2／SM arm4／first admission47。Early profile在UDPcycle20啟RF clock，SM reset-low11 edges；local release12／SM arm911／first admission912。兩者lifetime flags=0，資料完整。

只驗證這兩個依賴INIT／busy gating的有界模型，沒有late reset pulse、vendor reset最短週期、任意clock/reset、warm recovery或實體PNR／25ms／RF_STOP資格。File IPC會暫停actor clocks，edge totals不能換算實體吞吐。原P3 DCP開檔額度維持0；沒有新FFT／NR CRC／synthesis。

## 下一步

補vendor依賴及有明確memory map的韌體候選；接TX owner、supervisor取消／fault lifetime與actual AXM MMIO。整板clock/reset／IO／PNR、兩個P3 MAC aliases、持續容量、25ms與RF影片／感測仍待完成。上板、部署、RF、接線保留當次明確授權。
