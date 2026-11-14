# 單一 ETH DMA 接收／回覆路徑

本階段將 HRE 與 legacy ASCII 接到同一個模擬 S2MM，把同一個模擬 MM2S 的96-byte HRT與4-byte回覆分流到原 serializer。新頂層 `ps_dma_fault_island` 保留原 parser、整包 admission、FCG1／FFT／RXR1、三路 owner與單一 MAC。單 RX C owner使用前階段保存的 HPR binary，HWE使用另一個保存的 C binary；兩個 library沒有共用 private actor state，只有明確的 HRT bytes介面。

這是完整頂層的離線模型整合，沒有修改 reference BD、原 SDK、原 DCP、license或共享 bitstream，尚未部署到真實 DMA／板卡。

## 先核對真正的 stream clock

Reference `design_1.bd` 的 `udp_stack_0_phy_tx_clk` 同時接 UDP、SM與 `eth_dma_internal/aclk`；後者接 DMA的 `m_axi_mm2s_aclk`／`m_axi_s2mm_aclk` 及其 stream FIFO／register slice。`pl_clk0` 則接 `eth_dma_internal/s_axi_lite_aclk`，不能拿控制時脈當 DMA資料串流時脈。

因此新頂層預設 **DMA_ASYNC=0**，DMA資料與UDP同 clock，使用原 `axis_fifo` 的同步 frame FIFO。PS AXI-Lite仍為另一個 model clock，沿用原控制 mount。沒有為 reference 的同域資料新增 CDC。另有明確選擇的 ASYNC模型，以原 `axis_async_fifo` 驗證獨立 DMA stream clock；它不是目前 BOOT或 reference 接線資格。

來源、完整 net ports與DMA參數保存於 [REFERENCE_DMA_CLOCK_AUDIT](../results/ps_dma_bridge_validation_001/REFERENCE_DMA_CLOCK_AUDIT.json)。這份 BD與保存的 routed P3同樣只是來源／歷史接線證據，非實板時脈量測或 current BOOT身分。

## 整包、背壓與故障

- RX以原 whole-frame arbiter合流 HRE／已 admission的 ASCII，鎖定來源直到 LAST。Frame FIFO在完整 input LAST後才向單一 S2MM供資料，保留64-bit DATA、8-bit KEEP與LAST；上限127 bytes。
- TX保留 MM2S KEEP／LAST。完整4-byte frame可為任意u32，包括值剛好等於 `HRT1`；完整96-byte frame才可能是 HRT，並核對第一個64-bit header、每拍 KEEP及 LAST位置。HRT的peer／sequence等完整格式仍由原 `control_reply_stream` 驗證。
- Router先收完整包才向原HRT或4-byte serializer輸出。Early LAST、非連續 KEEP、超長、錯header與缺 LAST均停止 lifetime，沒有壞資料先送到 HRT consumer的資格漏洞。
- FIFO滿造成的來源背壓不計為 source idle。24個情境涵蓋雙來源、跨封包仲裁、同步／非同步 stream clocks、停鐘、滿 FIFO、reset與格式錯誤。
- Runtime reset及local fault永久保留，關閉 VALID／READY；ASYNC模式由本地exported level通知peer。共同時脈候選將 DMA faults送UDP category12；PS-side category13只在明確ASYNC選項啟用，避免把UDP-domain vector誤接成PS-domain cause。尚非physical CSR／IRQ介面。

Unit15保留已驗證正常RX frame送出1 word後reset：committed1／delivered0；unit19保留完整MM2S HRT送出4 words後reset：tx_committed1／hrt_routed0。不能宣稱 rollback；軟體仍須在 lifetime fault後丟棄半包，且不得重用不確定的DMA buffer。

`rx_committed`／`tx_committed`代表完整frame進FIFO，`rx_delivered`代表模擬S2MM接受LAST，`tx_delivered`代表router接受LAST；`hrt_routed`／`reply_routed`代表原 serializer接受完整payload。這些都不等於MAC TERM。數位wire完成另外由原owner／HWE核對。

## 同次 C／FFT／MAC 驗證

Reference共同 stream clock的成功執行為 `results/ps_dma_full_004`。同一個 HPR RX owner依序消費9筆實收資料：5筆HRE96、1筆ASCII19、再3筆HRE96；RX transfer1～9連續，HRE sequence1～8獨立。回覆同樣經單一MM2S路徑，HRT8包、ASCII1包。

每筆控制交易都是同次新建 HRC→原MAC／parser→HRE→frame合流／S2MM→retained HPR/HCT/AXM→HRT→MM2S／router→原MAC。HWE在MM2S開始前完成24word immutable readback；原MAC的同交易完成bank確認後，才完成HPR並ACK HWE。ASCII readReg的裝置讀值仍為Host stub，4-byte回覆由同次wire payload與legacy owner順序核對；尚無可供真實BSP使用的獨立ASCII完成CSR。

同次完整81份原VHDL FFT處理15360 inputs／12180 selected words，97440 bytes與同次tap逐byte一致。24個FCS frame與三路完成數 **8／4／12** 正確，RX STOP只計12個RXR完成；C交易與FFT產生資料有重疊。沒有 saved HRC／AXI response／預建HRT驅動這次執行。SM return與DMA/cache/device hooks仍是明確模型，並非conducted／OTA／RF資料。

Host127完整835/835 PASS，新增5項artifact核對。本批unit／fulltop執行784 source pins，加入artifact test後current785；執行archive、目前source seal與C binary身分分開保存。沒有新C或A53 build。

## 原失敗與中間證據

| Root | 實際結果與處理 |
|---|---|
| ps_dma_units_001 | fixture使用尚未宣告的counter，compile FAILED；無simulation。 |
| ps_dma_units_002 | 並行SV task共享靜態參數，刺激破壞預期來源，simulation FAILED。 |
| ps_dma_units_003 | 真正的候選RTL缺口：UDP router fault後MM2S READY仍開。已將local fault納入FIFO lifetime reset／peer export；原FAIL保留。 |
| ps_dma_units_004 | 20個RTL情境完成PASS，但runner期待另一種PASS marker，外層FAILED。另作保存結果分析，沒有改舊收據或為marker重跑RTL。 |
| ps_dma_units_005 | 增加reference同步路徑後24情境PASS。後續指出fixture counter／READY上升沿競態，不能以此替代修正刺激後的現版結果。 |
| ps_dma_units_006 | counter採NBA，修正背壓刺激後24情境PASS；為目前unit binding。 |
| ps_dma_full_001 | 第一筆HRT已到MAC完成，舊HDS專用ACK觀察器誤用fixture，actor FAILED，FFT輸入0。 |
| ps_dma_full_002 | 獨立100MHz DMA構造模型完成8筆HRT／ASCII／完整FFT；fixture仍等待後續fault operation而未結束，actor exit後外層FAILED。保存資料另作分析，原FAIL不改，非reference clock驗收。 |
| ps_dma_full_003 | 首次reference共同clock，fixture在同一上升沿改counter／READY使接收紀錄漏第一拍；第二筆HRE實收88而被C拒絕，FFT輸入0。 |
| ps_dma_full_004 | counter採NBA、READY於下降沿設定、修正normal完成條件；reference共同clock完整PASS。 |

共有4次fulltop simulation invocation，舊receipt的 `new_fft_runs` 旗標合計4，不能當成4個完成grid。實際完整 arithmetic grids為2：`_002` 的構造async資料與 `_004` 的reference共同clock資料；兩次早期失敗的FFT輸入均0。只有 `_004` 是目前完整成功的reference-clock候選。

## 尚未完成

正式 HDS／deadline／TX owner、獨立legacy reply完成身分、DMA halt/quiescence、cache/MMU與保留DDR、IRQ／GIC／CPU abort、完整BSP/startup/main/linker仍未整合。Reference HPM1既有25targets與SM M03/B000A000保持；B0020000尚未allocation。新完整頂層fault matrix、OOC／RAM mapping／INIT／CDC／reset／I/O／PNR、physical25ms與RF_STOP、長時多grid／fresh CRC/JPEG／真實camera／continuous RF video／相干fan RD仍未驗收。

原P3開檔額度0，本階段未再開啟。新板卡、部署、RF或接線操作須當次授權。整體目標保持 **ACTIVE**。

收據：[24 units](../results/ps_dma_bridge_validation_001/ACCEPTED_UNITS.json)、[reference fulltop](../results/ps_dma_bridge_validation_001/ACCEPTED_DMA.json)、[scope audit](../results/PS_DMA_BRIDGE_FINAL_AUDIT_001.json)、[本機恢復核對](../results/PS_DMA_BRIDGE_RECOVERY_001.json)。

後續[Legacy逐筆MAC完成來源](LEGACY_COMPLETION.md)已在新`ps_dma_completion_island`加入LWE1與被動origin queue，完成16units、8C測試與同次完整FFT／單MAC驗證。獨立legacy完成CSR的離線producer／consumer已通；本文件記錄的原DMA階段與失敗歷史保持。正式mixed supervisor、實體base／GIC／BSP／firmware與physical資格仍待完成。
