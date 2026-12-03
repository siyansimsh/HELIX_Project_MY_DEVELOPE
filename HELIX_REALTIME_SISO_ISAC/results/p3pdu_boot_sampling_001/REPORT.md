# P3 冷開機品質關卡與 CLK104 假設

12/03–04 同一組 conducted 測試，七次 P3PDU 冷開機中，S4 穩態品質三次通過、四次失敗；操作者指定的第 02 次是 P3PD 跨映像對照，其舊 Host S4 通過。八輪 UART 開機訊息相同，有兩組好壞相反的開機連 19 個冷 CSR 原始值也逐項相同。**現有證據沒有可在發 RF 前可靠區分好壞的讀值。** [八輪收據、UART 與冷快照身分](REVIEW.json)

## 用原始 IQ 回算

| BOOT | 映像 | S4 收回／成功配對 | w1 起 pilot SNR 中位數 dB | 最大 EVM % | 最大相位差 ° | 結果 |
|---|---|---:|---:|---:|---:|---|
| 01 | P3PDU | 0／0 | — | — | — | FAIL，TX 完成、RX 零窗 |
| 02 | P3PD | 16／16 | 26.75 | 5.35 | 0.25 | PASS，跨映像，較晚的舊 Host S4 |
| 03 | P3PDU | 16／16 | 12.31 | 36.48 | 1.19 | FAIL，transport COMPLETE，w1–15 全數超過 EVM 門檻 |
| 04 | P3PDU | 16／16 | 27.47 | 5.29 | 0.28 | PASS，w0 僅 3.04 dB、EVM 159.93% |
| 05 | P3PDU | 16／16 | 24.13 | 8.08 | 0.21 | PASS，最接近穩態門檻 |
| 06 | P3PDU | 0／0 | — | — | — | FAIL，同 boot 第二次亦 0 |
| 07 | P3PDU | 15／0 | 12.66¹ | 30.71¹ | 1.20¹ | FAIL，剩餘 stamp 為 seq 16、lost=0 |
| 08 | P3PDU | 16／16 | 25.85 | 5.89 | 0.27 | PASS，w0 20.25 dB |

¹ BOOT07 的數值取已落盤的第 2–15 份 raw，僅表示該批 IQ 的品質。Host 發出了 15 個 POP，事後還有第 16 筆 stamp，表示至少 16 次開窗，只送回 15 份；失敗路徑未發布 Grid 配對收據，不能指認遺失的 RF slot。BOOT01、06 有 DONE32=16、sent=0，實驗後 FIFO 空。每個 BOOTxx.json 保存所有 raw SHA、已配對 stamp、逐窗 SNR/EVM/相位及超標窗索引。[BOOT07 原始終態](../p3_lab_20261203_P3PDU_boot7/S4/p3_run/P3_SESSION_RECEIPT.json) · [殘留 stamp](../p3_lab_20261203_P3PDU_boot7/S4_ts_fifo_pop.tsv) · [BOOT06 再測](BOOT06_repeat.json)

BOOT02 冷開後第一個 session 是 A1，Vref 800。以同一程式回算，w4、7、11、13、14、15 的 EVM 超標，w5、6、7、12、13、15 的相位超標。後來的舊 Host S4 乾淨。這增加了「只用第一輪 S4 做關卡」的必要性，也說明一次 PASS 的有效範圍。七次 P3PDU 的分類與操作者觀察相符；八次資料尚不足以估計誤判率。[BOOT02 首輪 A1](BOOT02_first_A1.json) · [BOOT02 指定 S4](BOOT02.json)

沿用 16/16、穩態 pilot SNR 中位數 ≥23 dB、每窗全 grid EVM ≤10%、同一靜態 tap 對 w1 的相位差 ≤20°。最低通過的 SNR 尚有 1.13 dB 餘裕；已有 16/16 但 SNR 只有 12.31 dB 的真實反例。10% 可接受 BOOT05，並攔下高 SNR 的 BOOT02 A1 局部反號。20° 是辨識跨窗相位失真的工程容限；通過輪的最大偏移只有 0.29° 以下，沒有貼著這批樣本重訂容限。w0 品質單列，仍須收到並配對。SNR 用 symbol 2 的 580 個 DMRS 留一鄰點內插估計；EVM 用同一個 DMRS 通道估計等化全 1740×14，保留窗內失真；相位不做符號折返或逐窗重選 bin。[判分程式](../../runbooks/p3_p0/boot_gate.py) · [八次回算](replay.py)

## 發 RF 前的讀值

- 八組從 FSBL 到 SD 初始化的 UART 文字及順序相同。app 呼叫 LMK 預設檔寫入，UART 的 LMK Pass 來自設定函式返回；之後兩端皆 clock status=1、FIFO enabled=3／asserted=0。命令表只有一般 MMIO readReg，沒有可直接查外部 LMK/LMX 的 SPI 狀態、鎖定歷史或校準碼的命令。此次 app 的開機函式明確選 LMK，不能由這一行推定兩顆 LMX 均有重校。[main.c](../p3pd_build_003/src/main.c#L27) · [xrfclk.c](../p3pd_build_003/src/xrfclk.c#L1548) · [命令表](../p3pd_build_003/src/cmd_parser.c#L24)
- BOOT01 只有六項 cold 讀值，另七次各有 19 項。04/06 的 DAC0／ADC2 tile status 原字皆為 00C0FC4F／00C0DC6F，07/08 則皆為 0040DC4F／0040DC6F。兩組其餘 17 項也各自相同，包含 IPSM=15、DSA、ISR 和 replay 狀態。這些暫存器可攔失鎖、over-range 等明顯異常；共同低 4 bits=F 的冷快照只有當下狀態，保留位不分級。[AMD PG269](https://docs.amd.com/r/en-US/pg269-rf-data-converter/RF-DAC/RF-ADC-Tile-n-Common-Status-Register-0x0228) · [快照原值](REVIEW.json)
- PS SYSMON 的唯讀 TEMP_LPD 為 0xFFA50800，量的是 RFSoC PS 晶片。八次未留此值、CLK104 板溫、LMK/LMX VCO 選檔、控制電壓或相位雜訊量測。關卡採已實際用過的 19 項位址；PS 溫度無判定門檻。[AMD UG1087 TEMP_LPD](https://docs.amd.com/r/en-US/ug1087-zynq-ultrascale-registers/TEMP_LPD-PSSYSMON-Register)

## CLK104 溫度假設

板上 U2 LMK04828B 提供雙環 jitter cleaner／clock distribution，U5、U7 LMX2594 分別供 ADC、DAC RF PLL，實際使用哪個輸出取決於時脈設定。LMK 的 PLL2 VCO 頻帶校準以最近一次有效寫入 0x168 時的工作點為基準，溫度改變會改變後續調諧餘裕。TI 的連續鎖定規格涵蓋很寬的溫漂，這八次沒有失鎖量測。LMX 的頻帶與振幅校準會影響 VCO 工作點；TI 明載振幅校準時間不足可能劣化相位雜訊，即使仍能鎖頻。用一個鎖定位無法估計這項雜訊。[AMD CLK104 UG1437](https://docs.amd.com/r/en-US/ug1437-clk104/PLL-Mode-Configuration) · [TI LMK04828，Internal VCO Specifications](https://www.ti.com/lit/ds/symlink/lmk04828.pdf) · [TI LMX2594，R4 ACAL_CMP_DELAY](https://www.ti.com/lit/ds/symlink/lmx2594.pdf)

舊 P3PD 壞開機的殘差有窄帶峰，中心約 +15.2013 MHz；4.900 GHz + 15.2 MHz = 20 × 245.76 MHz。在 3.93216 GHz 取樣時同樣落在 5Fs/4。時脈諧波耦入、ADC 交錯失配或 TX 端雜散均可給出相符頻率。溫度、供電或啟動校準可能改變線譜強度；PLL 隨機相位雜訊通常增加譜裙，單一固定窄線無法識別來源。沒有這八次各自的 CLK104 射頻頻譜。06/07 快速重開後均壞、08 同時延長等待及吹風後好，支持保留假設；實際斷電秒數與晶片溫度未知。[歷史線譜估計](../p3pd_snr_pss_model_001/SPUR.json) · [此前硬體判讀](../p3pd_boot_variation_001/REPORT.md)

現場採用斷電至少 5 分鐘、至多再試兩次的操作約定；卡、接線、waveform、Vref、風扇狀態與環境一併記錄。當次操作仍需原授權提問，本輪只做離線回算。[正式 runbook](../../runbooks/p3_p0/BOOT_GATE.md)

離線驗證涵蓋八輪指定 S4、BOOT02 首輪 A1、BOOT06 同 boot 重試，另以六個測試核對授權拒絕、非互動入口、快照讀取格式、告警、單次執行及目錄防覆寫。當班硬體入口尚待首次現場使用。[測試輸出](OFFLINE_TEST.log)
