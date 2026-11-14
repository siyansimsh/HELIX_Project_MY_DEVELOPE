# HSC／SDK DMA0＋DMA1／LBM raw stream 聯跑

本階段完成同一 HSC、原 SDK DMA0／DMA1 backend、fresh MAC／CSR 與候選
LBM 載入／循環資料路徑。結果屬離線模型與 RTL 證據，尚未整合至實際
TX sample generator／modulator，沒有實板／RF／相干時間資格。

| 案例 | 結果目錄 | 同次觀察 |
| --- | --- | --- |
| canonical4032 | `results/lbm_rtl_003` | 載入4032，兩次循環輸出8064 bytes相同，下一命令待loader就緒。 |
| multipart16400 | `results/lbm_rtl_004` | 8192＋8192＋16，兩次循環32800 bytes相同，partial KEEP與分段TLAST保持。 |
| full262144 | `results/lbm_rtl_005` | 32段SDK submit、8192 beats載入，16384 beats／524288 bytes循環輸出相同。 |
| 途中取消 | `results/lbm_rtl_006` | 第一段IOC完成8192；第二段又有1024被RTL接受但未IOC，故RTL累積9216、軟體completed8192，沒有完整成功或循環輸出。 |

三個正常案例皆 HWE1／LWE2、TX3，接收封包分母為4／6／35；取消案例
HWE1／LWE1、TX2／RX5，不虛構另一個 ACK。新加入的 LOAD0／reset已解除
測試持續送VALID，確認READY保持0。資料、KEEP、TLAST均由同次RTL trace
核對；MAC HRT／ACK16／下一回覆與Ethernet FCS另做被動核對，非CB/TB CRC。

原 `IP_REPO/SSB_LBM` 的 FIFO1 設定為256 words ×32 bytes，即8192 bytes；
這是參考來源觀察，**未證明目前板卡或原P3 DCP的實際容量**。先前Native
262144-byte PASS只涵蓋裝置模型。完整原來源14檔保持並另存副本，沒有
修改舊IP、原DCP、shared bitstream或23份既有generated輸出。

候選 `helix_lbm_load_path.vhd` 採同一同步 LOAD／reset 條件遮罩輸入
READY與VALID，並以同步START控制raw輸出握手。原 DATA_MEM／stream mux／
bit synchronizer複製至唯一名稱，邏輯body保持；循環FIFO使用獨立產生的
8192-word IP，CDC FIFO維持16 words、broadcaster維持兩輸出。這是可獨立
整合的新load path，未改寫原 `TX_BLOCK_TOP_WRP`，也未驗證其sample解包。

`lbm_ip_003`成功產生三個simulation IP，輸出均在新result root。001因未
建立IP子目錄FAILED；002因get_files物件選取錯誤FAILED。`lbm_rtl_001`
缺少simulation相依模組而elaboration FAILED；002已載入4032，執行1ms
settle時超出原30秒工具觀察上限，維持FAILED。003起長操作觀察上限180秒，
沒有縮短1ms settle或降低資料分母；四個正式案例全部通過。失敗收據保留。

兩個既有C libraries來源／binary保持：SDK0單一HDB image，SDK1使用
`lbm_loader_native_003`。HSC的loader callbacks直接呼叫HLL；C實際GPIO
callback事件送入同次RTL，SDK實際source/address/BTT產生256-bit stimulus。
只有RTL接受完整該段後，測試裝置模型才注入IOC。這仍是DMA IP／cache／
GPIO transport的替身，不是實體DMA、GPIO bus或硬體cache一致性的證據。

取消先關HSC的RX5／TX6／HMS4，再要求DMA1停止；兩個獨立register images
分屬不同DMA engine，未設第二份同DMA shadow。DMA0／DMA1分別輪詢HALTED，
LOAD／LOOP／START同步關閉，upload原bytes保留；沒有reset／reclaim／warm
adoption，也沒有宣告實體RF已停止。

完整原MAC／PS top有實例化，但FFT input／selected均0；LBM raw256-bit
輸出接測試consumer，尚未接完整modulator／原payload控制寄存器。下一步
是該介面整合、physical OOC／CDC／clock/reset／timing，以及bounded實體
GPIO backend、完整coordinator stop／PS AXI／GIC／MMU／startup／main。
Live Video／camera／相干RD與長時實體連續性仍待驗；原P3額度0，板卡／RF
須當次明確授權。

結果入口：`results/lbm_rtl_validation_001/RUN_INDEX.json`、
`COPY_SOURCE_REVIEW.json`、`WIRE_FCS_AUDIT.json`、
`results/LBM_RTL_FINAL_AUDIT_001.json`。

## 後續 I/Q element formatter

[LBM_SAMPLE_PATH.md](LBM_SAMPLE_PATH.md) 記錄 raw256 到 SSR2 I/Q elements 的候選契約與同 SDK/HSC 聯跑。raw transport 的 partial KEEP 資格與有效 I/Q profile 分開；完整 grid/OFDM/upsample、實體與 RF 資格仍待。以新階段 RUN_INDEX／final audit 判讀實際通過情境。
