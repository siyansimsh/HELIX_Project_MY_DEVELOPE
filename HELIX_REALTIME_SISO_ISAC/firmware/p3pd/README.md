# P3PD 有限 replay 的 RX drain

P3PD 沿用 P3P 的 PL、FSBL、PMUFW 與 P31 的 DMA、cache、共用 GIC。一次 `triggerTX` 設定一次上傳，Host 接著送一次 `drain N`。韌體先設定 RX transfer，回覆 READY 後 Host 才上傳 97,440 B。RX 等待資料與 TX upload 可以並行。驗證範圍為交叉編譯、BOOT 分區、模擬 MMIO 與 localhost 收包。12/02 舊版 S4 實收 14/16，新版 16/16 待實板驗收。[缺窗與重觸發分析](S4_ANALYSIS.md) · [BOOT manifest](BOOT_MANIFEST.json) · [上板 S4](../../runbooks/p3_p0/P3PD_S4.md)

## 12/02 P3P 舊 S4 的調查

- P3 HWH 的 RX7.2x 接線從 OFDM demod 的兩路 AXIS，經 RX xbar S02/S03 → M08/M09、combiner、controlled buffer、stream manager S01_RF、RF→UDP CDC FIFO、RX fragmenter、輸出 xbar、UDP stack 到 Host。UDP 命令使用另一條路，udp_stack M01 → eth_dma_internal S2MM → P31 的 64 B `recv_buf` → `cmdParse`。MM2S 用 64 B `tx_buf` 送 4 B 命令回覆。[HWH 接線與生成來源](../../results/p3pd_evidence_001/RX_CONNECTIVITY.json) · [P3P link 身分](../../results/p3p_build_001/LINK_RECEIPT.json) · [P31 UDP task](../../results/p31_build_001/build/src/udp_driver.c)
- 兩級各 32,768 × 64 bit FIFO，合計 524,288 B。每份 12,180 words，空 FIFO 靜態可放 5 份加 37,088 B。S4 的 `0xB0014000` 寫入 53,356 words（65,536 − 12,180）。控制器用兩級 occupancy 總和判定門檻，於 TLAST 決定下一段是否繼續寫；入口始終 ready。RF→UDP CDC FIFO 在 RX transfer 期間接收資料。S4 收到六份包含同步 drain 的效果，無法從封包數反推瞬間 occupancy 或每份丟失位置。[FIFO XCI](../../../fpga/IP_REPO/rx_controlled_buffer_1_0/src/fifo_0/fifo_0.xci) · [實板 PCAP 計算](../../results/p3pd_evidence_001/S4_PCAP.json)
- 舊 burst 先 `enableRX 0`（含 RX hard reset 脈衝），再開一次 `enableRX 1`。逐份 `triggerRX` 關閉額外 metadata、將 SM control 拉低 1 µs、設定 +0x0C 字數、回 ACK 16，最後拉高 bit 31。S4 第一次收到 12 個 datagram 的首末時間差為 423 µs，後五份為 91、76、76、80、87 µs。六次成功之後，第七次 trigger 逾時。每兩次 trigger 間的 24 B 命令是上一窗的 `writeReg 0xB0009020 1` POP。[舊 RX driver](../../results/p31_build_001/build/src/rx_driver.c) · [S4 原始收據](../../results/p3_lab_20261202_P3P_001/S4/p3_run/P3_SESSION_RECEIPT.json)
- P31 ELF 的 `readReg` 依序呼叫 `Xil_In32`、`xil_printf`、`sendUDPcmd`。115200 baud、8N1 平均每個字元約 86.8 µs。從 S4 init 到停 RX 前配對 218 次 read/reply，按回傳值十進位長度分組，中位數由 1 位數的 2.039 ms 增至 10 位數的 2.882 ms。命令 task 直接輪詢 DMA，使用 IRQ 的完成旗標。BSP 的等待函式每次 sleep 1 µs，P31 傳入單次 timeout 10，這段流程沒有 lwIP polling 或固定 2 ms 的 tick delay。P3PD 只移除讀取列印，寫入列印保留。新的 RTT 須用當場 pcap 量測。[命令 patch](command.patch) · [P31 DMA 等待](../../results/p31_build_001/build/src/udp_dma_driver.c) · [PCAP 分組](../../results/p3pd_evidence_001/S4_PCAP.json)

## 線上協定與錯誤處理

| 事件 | 線上資料及意義 |
|---|---|
| 一次命令 | 命令埠送 `drain N`，沿用 ASCII parser。N 為 2 至 256，S4 使用 16。 |
| RX ready | 回傳 little-endian u32 `0xD4A00000 \| N`。此時首筆 RX 已觸發並觀察到 RX done 低電位，Host 開始送既有 TX grid。 |
| 逐份送出 | 保留 TX bit 30，脈衝 RX bit 31；先確認 RX bit 1 為 0，再等它變成 1。fragmenter 在流握手時累計字數，傳完 12,180 words 才置完成。bit 0 是 TX。時戳在開窗時入列，其 nonempty 可跨多份持續為高。每份允許 25 ms，逾時即停止新增 RX transfer。 |
| 終態 | little-endian u32 `0xD4D00000 \| (timeout << 16) \| sent`。`sent` 計算 fragmenter 完成數。Host 獨立檢查實收份數、封包形狀、溢出與 NIC 計數。首筆觸發未被接受時，可直接收到 timeout 終態。 |
| 時戳 | 每份完整 raw 立即落盤。讀到有效終態後，依實收份數讀取及 POP，並核對序號、tick、lost 與 FIFO 是否清空。可配對的短收列為 PARTIAL。IQ 缺少同窗序號，實板配對等級是 `ORDERED_CANDIDATE`。 |

## 建置與驗證

韌體建置從已釘選的原版 app sources 依序套用 P31 與 P3PD patch，使用 P31 的 BSP 與編譯選項。封裝時只替換既有 P3P BIF 的 application。Bootgen 解析兩份 BOOT 分區後，逐 byte 比較前兩個分區，並比對新 APP 與 ELF 的 load image。完整 ELF、map、兩個抽出的 PL payload 與 Bootgen log 都保存在本機。[韌體建置目錄](../../results/p3pd_build_003) · [Host build 收據](../../results/p3pd_host_005/BUILD_RECEIPT.json)

| 離線驗證 | 結果 |
|---|---|
| 實際 drain.c + 模擬 MMIO | 8/8，涵蓋兩種 TX bit 0、舊 RX done、新交易、N=256、首筆或中途無資料、done 卡高與 14/16 延遲紀錄。 |
| 正式 Host + loopback shim | 11/11。同一個 frame101 波形分別得到 16/16 COMPLETE 與缺兩窗的 14/16 PARTIAL。另九案覆蓋傳輸、終態與時戳故障。 |
| 舊 P3P Host 模式 | 4/4，N=3、N=100 與兩個既有失敗案例均符合預期。 |

[MMIO 結果](../../results/p3pd_partial_evidence_001/FW_MMIO.json) · [P3PD 模擬](../../results/p3pd_test_006/RECEIPT.json) · [舊模式回歸](../../results/p3pd_legacy_003/RECEIPT.json)
