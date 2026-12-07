# P3PD 兩次冷開機的訊號品質與 RDGUI 極性分析

2026-12-03 · **CONDUCTED_STATIC | REPLAY** · 本報告使用已擷取的實板封包與 raw，離線重建。所有窗與 symbol 均從 0 起算。

**Burst 3 的 +248.19 Hz 峰值可由四個 pilot 窗的極性解釋。** 對 w3、5、6、7 的 CFR 各乘 −1，保留原振幅、時戳及所有其他窗，整張圖的最大值回到同一 range bin 的 0 Hz。另有五個窗在 symbol 9 內切換極性，一個整窗符號無法修復其通訊資料。相同現象在 BOOT02 的 A1 和較晚的 RDGUI Burst 1、3 都出現，首次 session 的限定已被實驗反例推翻。[逐窗複數值](RDGUI_WINDOWS.tsv) · [對照圖](COMPARISON.png)

**BOOT01 的低 SNR 則有獨立的量測結果。** 兩個相同舊 Host、Vref 800 的 S4 都收滿 16 窗。排除並另列 w0 後，BOOT02 的有效 pilot SNR 高 15.71 dB，平滑 CFR 功率高 15.39 dB，pilot 殘差功率僅低 0.38 dB。最值得先定位的是從 DAC 經迴路至 post-AGC、post-FFT grid 的有效訊號增益。現有紀錄能量出差異，無法把它分攤給 DAC、ADC 或 AGC。[逐窗功率與 EVM](WINDOWS.tsv)

## 1. 範圍與證據身分

- 兩張收據均為同一 SD UUID、同一 P3PD BOOT SHA-256 `43c559a71a3a42265d541d643cf0f09a5d3095b56a827966e3e292b7fbc2dea4`，O_DIRECT 12/12。17 個 burst 的實際 UDP upload 全部重組成 frame101，SHA-256 `1ad8311218a3e8c30b6138b7d371e2b2e12d48ff130a6a088a7b087e08afa5a2`。[BOOT01 K1](../p3_lab_20261203_P3PD_001/put_K1.json) · [BOOT02 K1](../p3pd_agc_ab_tM7BP9k0/put_K1.json)
- 全部 255 份 97,440 B raw 逐 byte 對到對應 burst 的 12 個 UDP 資料片段。BOOT01 有 95 份，BOOT02 的六輪 A/B 加舊 Host S4 有 112 份，另計 RDGUI 48 份。248 份另有 Grid SHA 與 stamp。BOOT01 LIVE_RD/Burst_3 的七份有 pcap 與 raw，缺該 run 的逐窗 Grid 收據，僅用於訊號統計。兩份 PCAP 的 byte 數、SHA、來源及所有 raw 身分已保存。[機器收據](REVIEW.json) · [逐 run 與輸入身分](EVIDENCE.json)
- RX 複數 grid 除以 1024，已知 TX 除以 16384。零起算 symbol 2 有 580 個真實 DMRS，位置與封存的 MATLAB 參考核對一致。pilot SNR 用相鄰 pilot 留一估計並校正插值噪聲增益。全 grid EVM 用該窗 DMRS 的去延遲斜率、平滑通道還原 1740×14 個 RE，未用 data 擬合主 EVM。這些都是有效訊號品質估計。ADC 接頭功率、前端 dBFS 及熱噪聲底無法用這些量直接換算。[既有估計器](../p3pd_snr_pss_model_001/pilot_ab.py) · [本次重算](analyze.py)

## 2. RDGUI 的 48 個複數距離響應

重現原 `product()` 的算式。在 580 個 k 放入 `Hann1740[k] × Y[k,2]/X[k,2]`，其餘位置填 0，做 1740 點 IFFT 得到複數距離響應，再對 16 個實測等間隔窗套 Hamming 做 FFT。各 burst 取**原始整張圖的峰值距離 bin，固定用於全部 16 窗**。顯示欄 870 是移位後的相對零點，三張圖原始 bin 依序為 6、4、3。三組各 16 窗的單窗最大 tap 也都留在其固定 bin。三份重算圖與保存的 float32 陣列逐格相差小於 0.00001 dB。[原圖演算法](../../src/helix_isac/capture/p3/rd_loop.py) · [原 Burst 3 收據](../p3pd_agc_ab_tM7BP9k0/RDGUI_20261203_224908/p3_run/Burst_3/RD.json)

每格依序為 **固定距離 tap 的振幅 ∠ 原相位 / pilot SNR（dB）/ 全 grid EVM（%）**。振幅採相同 IFFT 縮放，未逐窗或逐 burst 歸一化。不同 bin 的原相位包含 FFT 座標的相位因子，極性比較取各 burst 內的 w1 為參考。三組 seq 依序為 113–128、129–144、145–160，每組相鄰 tick 都差 123,776。完整實部、虛部、tick 及未四捨五入的值另存於表。[48 窗明細](RDGUI_WINDOWS.tsv)

<!-- RD table -->
| w | Burst 1 · bin 6 | Burst 2 · bin 4 | Burst 3 · bin 3 |
|---:|---|---|---|
| 0 | 0.1219 ∠ +52.0° / 5.3 / 48.8 | 0.1122 ∠ +51.2° / 5.9 / 46.6 | 0.1158 ∠ -127.6° / 5.1 / 54.2 |
| 1 | 0.1404 ∠ +51.2° / 26.7 / 4.8 | 0.1277 ∠ +51.3° / 26.3 / 4.8 | 0.1334 ∠ -129.1° / 26.4 / 4.8 |
| 2 | 0.1407 ∠ +51.1° / 26.9 / 4.8 | 0.1261 ∠ +51.3° / 26.5 / 4.8 | 0.1344 ∠ -128.9° / 26.8 / 114.6 |
| 3 | 0.1414 ∠ +51.3° / 26.5 / 4.8 | 0.1267 ∠ +51.4° / 27.2 / 4.9 | 0.1338 ∠ +51.1° / 26.5 / 115.5 |
| 4 | 0.1403 ∠ +51.2° / 26.3 / 4.8 | 0.1251 ∠ +51.2° / 26.6 / 5.1 | 0.1346 ∠ -129.0° / 26.8 / 114.5 |
| 5 | 0.1385 ∠ +51.3° / 26.4 / 4.9 | 0.1286 ∠ +51.4° / 26.5 / 5.2 | 0.1337 ∠ +51.2° / 26.6 / 4.8 |
| 6 | 0.1403 ∠ +51.2° / 26.4 / 4.9 | 0.1231 ∠ +51.5° / 26.2 / 5.3 | 0.1320 ∠ +51.2° / 26.8 / 4.9 |
| 7 | 0.1419 ∠ +51.4° / 26.7 / 4.8 | 0.1276 ∠ +51.3° / 26.6 / 4.8 | 0.1333 ∠ +51.3° / 26.1 / 115.2 |
| 8 | 0.1407 ∠ +51.2° / 26.4 / 4.9 | 0.1279 ∠ +51.4° / 26.2 / 4.9 | 0.1333 ∠ -129.0° / 26.9 / 4.8 |
| 9 | 0.1416 ∠ +51.2° / 26.8 / 114.6 | 0.1260 ∠ +51.1° / 26.9 / 4.9 | 0.1334 ∠ -128.9° / 26.8 / 4.8 |
| 10 | 0.1404 ∠ -128.7° / 26.4 / 4.8 | 0.1274 ∠ +51.3° / 26.4 / 4.8 | 0.1347 ∠ -128.9° / 26.9 / 4.8 |
| 11 | 0.1406 ∠ -128.8° / 26.8 / 114.5 | 0.1291 ∠ +51.2° / 26.8 / 4.8 | 0.1345 ∠ -128.9° / 26.7 / 4.9 |
| 12 | 0.1391 ∠ +51.1° / 26.9 / 4.8 | 0.1274 ∠ +51.4° / 26.4 / 4.8 | 0.1321 ∠ -128.9° / 27.0 / 4.9 |
| 13 | 0.1392 ∠ +51.3° / 26.7 / 4.8 | 0.1264 ∠ +51.1° / 26.6 / 4.8 | 0.1335 ∠ -129.1° / 26.5 / 4.8 |
| 14 | 0.1393 ∠ +51.3° / 27.3 / 4.9 | 0.1278 ∠ +51.3° / 26.3 / 4.8 | 0.1331 ∠ -128.9° / 26.8 / 4.8 |
| 15 | 0.1417 ∠ +51.2° / 27.1 / 4.7 | 0.1265 ∠ +51.4° / 26.6 / 4.7 | 0.1343 ∠ -129.0° / 27.1 / 114.1 |
<!-- end RD table -->

| 結果 | Burst 1 | Burst 2 | Burst 3 |
|---|---|---|---|
| DMRS 極性與 w1 相反 | w10、11 | 無 | w3、5、6、7 |
| 相鄰 pilot 窗切換，列新極性的窗 | w10、12 | 無 | w3、4、5、8（seq 148、149、150、153） |
| 窗內 symbol 9 切換 | w9、11 | 無 | w2、3、4、7、15 |
| 原圖 → 僅校正 CFR 符號後的全圖峰值 | 0 → 0 Hz | 0 → 0 Hz | +248.19 → 0 Hz |
| 同一 tap 的 DC 相干幅度增加 | 3.51 dB | 0.00 dB | 12.01 dB |

Burst 3 的 w5、6 在 pilot 時刻相差約 π，14 個 symbol 相對於各自 DMRS 均保持極性，EVM 4.80%、4.85%。w3、7 的 DMRS 也反相，之後在 symbol 9 轉回；w2、4、15 則是 DMRS 正常、後半窗反相。w15 的後段落在最後一個 pilot 之後，單看相鄰 pilot 跳變會漏報。Burst 1 即使 RD 主峰留在零速，仍有兩次 pilot 跳變。[每個 symbol 的複數投影](SYMBOLS.tsv)

排除單一 tap 誤判做了三項核對。峰值 tap 振幅在 Burst 3 的 w1–15 維持 0.132–0.135；兩組互斥的 290 個 pilot 各自給出完全相同的符號；以全頻 pilot 對 w1 估相對線性延遲後，w1–15 的歸一化相干度均大於 0.997（四個負窗約 180°，其他窗約 0°）。B3 原圖在 0、±124.10、±248.19 Hz 分別約 −5.1、−0.5 至 −0.6、0 dB。四個符號改正後，±248.19 Hz 降至 −34.7 與 −34.3 dB，各值相對各自圖的峰；未調相或調振幅。靜態路徑乘實數符號序列自然產生成對旁瓣，殘餘複數雜訊使兩側略不等高。[原始與符號校正後全部 16 個 Doppler bin](EVIDENCE.json)

## 3. A1、w0 與 AGC 機制

在各 symbol 上算複數投影 `g = Σ conj(X)·(Y/H) / Σ |X|²`；同時計算歸一化相關係數，避免把低相關係數的相位當作整個 symbol 的旋轉。A1 的 w4、7、11、13、14、15 都有以下結果，對應 pilot SNR 25.92–26.76 dB、全 grid EVM 114.1–116.4%。[A1 的實板收據](../p3pd_agc_ab_tM7BP9k0/A1/SNR_AB_SUMMARY.json)

| Symbol（0 起算） | 投影振幅 abs(g) | 相位與相關性 |
|---|---|---|
| 0–8 | 0.995–1.004 | 距 0° 小於 0.22°，相關係數 ≥0.998 |
| 9 | 0.233–0.259 | 投影接近 −實軸；相關係數僅 0.235–0.254，單一相位無法描述 |
| 10–13 | 0.981–1.023 | 距 ±180° 小於 0.19°，相關係數 ≥0.998 |

用同一個 DMRS 通道和已知 symbol 9 重建 2048 點時域序列，直接以符號模型預測觀測頻譜。六個 A1 窗都落在同一負極性區間 **[686,1976)**；RDGUI 七個切換窗則全是 **[685,1976)**。A1 的 symbol 9 未建模時誤差 156–160%，套兩段邊界後只剩 5.83–6.22%。1976 正是 2048−72。RX OFDM RTL 先暫存後半段 CP，再於 FFT 輸入末端把它讀回；此處一般 symbol 的 CP=144。因而 FFT 尾端可重見切換前的 72 個樣本。這項符合度支持窗內一次物理極性切換；重建索引沒有量到 AGC latch 的 RF 時脈邊緣。[OFDM 接收端行 221 起](../p3p_build_001/HELIX_exact4900_bwlow_rx6_atomic_candidate_016/HELIX_exact4900_bwlow_rx6_atomic_candidate_016.gen/sources_1/bd/design_1/ipshared/981b/src/OFDM_demod_TOP_v3.vhd#L221) · [各窗模型殘差](EVIDENCE.json)

**w0 呈現另一種型態。** BOOT02 七輪 w0 的 pilot SNR 0.58–7.79 dB、全 EVM 38.8–111.1%，14 個 symbol 的平均投影相位均在 ±1.54° 內。為排除 w0 的壞 DMRS 污染等化，用同窗已知 symbol 12、13 另估通道，拿未參與估計的資料驗證。symbol 0–8 的誤差為 37.7–61.9%，symbol 10、11 已降至 5.66–6.98%。以 32 點段估計時域增益，可見早段實數振幅起伏。這符合首次鎖定前的增益暫態；資料不支持把整個 w0 標為負號，也不足以排除短時符號翻轉或接收啟始暫態。RDGUI 每個 burst 的 w0 也重現此現象，BOOT01 的 S4 w0 則約 11 dB，與其後的低品質窗接近。[逐符號結果](SYMBOLS.tsv) · [獨立的尾段通道驗證](EVIDENCE.json)

**實作與歸因。** `gain_b0/b1` 是 12-bit signed Q8，`0x7FF=+7.9961`、`0x800=−8`。現行 RTL 在整數部分大於 8 時寫入 `8<<8`；整數部分恰為 8 時則直接取低 12 位，8.x 同樣可變成負值。未鎖定時每拍更新，鎖定後於 SSB `triggerOut` 取新 b0，於 SSB `m00_axis_tlast` 將 b0 套給 b1，乘法對 I、Q 同時生效。韌體 `enableRX 0` 會送 RX reset。這條路徑同時解釋 w0 暫態、固定資料位置的反號，以及符號延續到下一窗 pilot。正負幅度近似與增益跨過 +8 邊界相符。CSR 只讀回 enable/Vref，未量到 `agc_out/gain_b0/gain_b1`，仍無法指定某窗實際鎖存的 hex 值或絕對正負。A1 與較晚 RDGUI 都發生，因此不能歸因於「只在開機後第一個 session」；六個其餘單輪與 RDGUI Burst 2 剛好沒有跨界。Vref 512 三輪觀測乾淨，樣本數不足以保證長期消除。[AGC 行 126–165](../p3p_build_001/HELIX_exact4900_bwlow_rx6_atomic_candidate_016/HELIX_exact4900_bwlow_rx6_atomic_candidate_016.gen/sources_1/bd/design_1/ipshared/7a09/src/automatic_gain_control_v1_0.v#L126) · [RX reset](../p3pd_build_003/src/rx_driver.c#L12) · [已對照 RTL 的舊離線模型](../p3pd_snr_pss_model_001/AGC_RTL_CHECK.json)

**對通訊的意義。** 若同窗 data 與 pilot 全部乘 −1，DMRS 等化會抵消該符號，跨窗 RD 卻會失去相干性。若在 symbol 9 中途翻轉，該 symbol 有子載波間干擾，之後四個 symbol 用早期 pilot 等化會解到相反的 QPSK 象限。整窗乘 −1 不能修復這個 EVM。這次沒有跑 TB 解碼，因此沒有把 EVM 換算成 CRC 成敗。

## 4. 兩次開機的硬體紀錄

- 開機 UART 從 FSBL banner 至 SD 初始化完成，兩次的訊息與順序逐行相同。2022.2 同版 FSBL、LMK Pass、ADC tile 2 再 DAC tile 0 active、兩端 `DataPathClockStatus=1 / FIFOFlagsEnabled=3 / Asserted=0`。FSBL 首行到 LMK/ADC 訊息末字約 3.94/2.61 秒，到 SD 完成 4.08/2.75 秒（01/02）。包含輸出與 logger 時間，不能單獨推為 PLL 鎖定延遲。應用先 reset ADC2 再 reset DAC0；顯式 MTS 同步呼叫在此 app 已註解，RFDC 的 ADC2/DAC0 MTS 配置均為 false。[BOOT01 UART](../p3_lab_20261203_P3PD_001/uart.tsv) · [BOOT02 UART](../p3pd_agc_ab_tM7BP9k0/uart.tsv) · [實際 app](../p3pd_build_003/src/rfdc_driver.c#L181)
- 11 個 session 的 Host observer 按 send ID 配回實際 4-byte 回覆，初始 RFDC 21 與 PL 28 各自雙讀一致；49 個位址和數值跨全部 run 相同。21 個 RFDC 值在每輪前後 TSV 仍相同，DAC/ADC/配對 ADC NCO 為 `3F02AAAAAAAA/C0FD55555556/C0FD55555556`、tile event、ADC Mode2。PL 28 包含頻寬、OFDM、SSB、AGC 等。B1/B2/B3 的 512 是在共同初始影像之後的覆寫，收據確認 `0x80000200`，結束還原 `0x80000320`；A1/A2/A3 驗證 800。兩 boot 的舊 S4 Host 執行路徑相同，本機程式 SHA `d3444f72…`。實際波形 upload 亦相同。[所有地址、原值、前後狀態](EVIDENCE.json) · [A/B 特定覆寫](../p3pd_agc_ab_tM7BP9k0/B1/p3_run/P3_SESSION_RECEIPT.json)
- 共 22 份 run 前後 snapshot，20 個已解碼 runtime 欄位全相同。兩端 IPSM=15、所用 block 的 datapath clock 已啟用，FIFO enabled，無 fabric FIFO 告警。中間未取樣的事件仍未知。ADC2 DSA0/1 的已存讀值全是 `0x1B`，本 production Gen3 編碼為 **0 dB**，外部衰減為 10 dB。PCAP 沒有寫 DSA0/1，也沒有送 DAC 電流調整或校準 freeze 命令。IP 的 DAC0 VOP 設定 20 mA，沒有實測接頭輸出功率。[DSA 來源與編碼](../p3pd_snr_pss_model_001/DSA_PROVENANCE.json) · [PCAP 控制命令統計](REVIEW.json)
- **tile status 的兩個差異 bit 都是 PG269 的保留位。** 在 `+0x228`，bit 0/1/2/3 分別為 ref clock present、supplies up、power-up、PLL locked；所有樣本低半位元組都是 F。DAC 的 XOR `0x00800000` 為 bit 23，ADC 的 XOR `0x00002000` 為 bit 13。bit 23 在兩次開機內都會變；ADC bit 13 在 BOOT01 的樣本為 1、BOOT02 為 0，僅有兩次獨立開機，無公開校準語義。此 IP wrapper 將 24-bit common status 傳出，另一個有文件定義的 `+0x084[0]` 對接 common_stat[22]。本機 driver `XRFdc_GetIPStatus` 從 +0x228 取 bit 2、3。不能用 bit 13 或 23 當校準／PLL 關卡。[AMD PG269 Common Status](https://docs.amd.com/r/en-US/pg269-rf-data-converter/RF-DAC/RF-ADC-Tile-n-Common-Status-Register-0x0228) · [AMD PG269 Clock Detector](https://docs.amd.com/r/en-US/pg269-rf-data-converter/Clock-Detector-Register-0x0084-Gen-3/DFE) · [driver 行 1086](</home/lab609/HELIX_fw/directrf_ws_orig/HELIX_vitis_directrf_ws_noboot/HELIX_directrf_platform/psu_cortexa53_0/freertos_domain/bsp/psu_cortexa53_0/libsrc/rfdc_v11_1/src/xrfdc.c:1086>)
- 來源時點有差異。BOOT01 的 `csr_cold.tsv` 只存 replay/FIFO 六項，題述的 `0040DC4F/0040FC6F` 出自 20:36 的 idle。BOOT02 的 `00C0DC4F/0040DC6F` 是 22:17 的冷開機快照。同條件 S4 的 **run 前** 真正讀到的 DAC/ADC 依序是 BOOT01 `00C0DC4F/00C0FC6F`、BOOT02 `0040DC4F/00C0DC6F`，仍得到相同的公開狀態。各 after-CSR 亦已納入來源清單。[BOOT01 cold](../p3_lab_20261203_P3PD_001/csr_cold.tsv) · [BOOT01 idle](../p3_lab_20261203_P3PD_001/idle_csr_A5SrUadr.tsv) · [BOOT02 cold](../p3pd_agc_ab_tM7BP9k0/cold_csr.tsv)

### 同縮放基準的 S4 對 S4

每欄為 w1–15 的逐窗中位數。原始 CFR 功率取 mean |Y/X|²；平滑 CFR 另排除熱區和 DC 附近 pilot 再插值，故濾除了部分殘差。hot17、帶外 1723 個 bin 的殘差均以全 1740 bin 數歸一，可作跨 boot 絕對比較。dB 基準是同一數位 grid 單位。

| 指標 | BOOT01 S4 | BOOT02 S4 | 02−01 |
|---|---:|---:|---:|
| Pilot 有效 SNR | 11.04 dB | 26.75 dB | +15.71 dB |
| 全 grid EVM | 37.59% | 4.90% | −32.69 個百分點 |
| 原始 DMRS CFR 功率 | −17.34 dB | −2.36 dB | +14.98 dB |
| 平滑 CFR 功率 | −17.76 dB | −2.38 dB | +15.39 dB |
| Pilot 留一殘差功率 | −28.75 dB | −29.13 dB | −0.38 dB |
| k=1377 ±8 的絕對殘差功率 | −29.34 dB | −39.10 dB | −9.76 dB |
| 同 17 bin 以外的殘差功率 | −29.57 dB | −29.00 dB | +0.58 dB |

同子載波的平滑通道幅度差，跨頻帶第 5/50/95 百分位為 +14.63/+15.33/+16.70 dB。熱區佔 S4 全頻殘差能量的比例從約 51% 降為 9%；陰影之外也看得到通道變強。BOOT01 單獨遮掉熱區後 pilot SNR 仍只有 12.14 dB。BOOT02/A1 的熱區絕對殘差仍約 −29.64 dB，pilot 卻已有 26.53 dB。這兩個對照使「只靠消掉一根 spur 就得到 15 dB」的解釋站不住腳。[全頻帶圖](COMPARISON.png) · [各 run 的數值](EVIDENCE.json)

以下補列每組 w1 起算的中位數，方便回查跨 session 是否持續。開窗品質、窗內訊號品質及 session 終態分開判讀。

| 開機／session | 實收窗 | pilot SNR (dB) | 平滑 CFR 功率 (dB) | 全 grid EVM (%) |
|---|---|---|---|---|
| 01／S4 | 16 | 11.04 | −17.76 | 37.59 |
| 01／LIVE_RD 三個 burst | 16 / 16 / 7 | 11.06 / 11.04 / 10.88 | −17.81 / −17.81 / −17.76 | 37.57 / 38.43 / 40.45 |
| 01／LIVE_RD2 三個 burst | 14 / 10 / 16 | 11.51 / 11.14 / 11.38 | −17.91 / −18.05 / −17.88 | 36.62 / 37.10 / 35.41 |
| 02／A1、B1、舊 S4 | 各 16 | 26.53 / 26.30 / 26.75 | −1.58 / −5.71 / −2.38 | 5.93 / 4.89 / 4.90 |
| 02／A2、B2、A3、B3 | 各 16 | 26.58 / 26.30 / 26.64 / 26.28 | −2.24 / −4.82 / −2.45 / −5.51 | 4.93 / 5.07 / 4.88 / 5.02 |
| 02／RDGUI 三個 burst | 各 16 | 26.70 / 26.52 / 26.80 | −1.91 / −1.94 / −1.92 | 4.83 / 4.83 / 4.85 |

BOOT01 LIVE_RD 的原 session 狀態為 FAULT、completed=32；最後七份 raw 確實抵達，沒有把它們當作該 run 已配對完成的窗。LIVE_RD2 的原狀態為 PARTIAL、completed=40。BOOT02 A1 的六個高 EVM 窗及 RDGUI 的高 EVM 窗均保留在表的分母中。

### 根因優先級與可辨識界線

1. **通道的有效訊號電平／增益隨 boot 改變。** 跨大部分子載波約 5.9 倍的相干幅度、近似穩定的絕對 pilot 殘差、相同舊 Host 和設定，直接支持這一層。DAC 的有效類比輸出、RF 接頭／路徑、ADC 有效輸入或轉換增益、以及 AGC 實際鎖住的增益都是候選。VOP 設定相同，沒有輸出功率量測；Vref 相同也沒有鎖存增益讀回。僅在乘法之後觀測，無法可靠排序 DAC 與 ADC 兩端。單純把已經含噪的 IQ 同比放大，理論上也會放大其中的噪聲，因此若增益差完全發生在數位端，仍須另有後級殘差／量化或非線性解釋 SNR 改變。
2. **RFDC 校準／時脈餽入造成窄頻殘差，很可能是附加因素。** BOOT01 的固定尖峰在 k≈1376.71，偏移約 +15.2013 MHz。RF 4.900 GHz 加偏移接近 4.9152 GHz，即 5Fs/4，Fs=3.93216 GHz；也等於 20×245.76 MHz。與 dual ADC 的交錯 offset spur 頻率族以及參考時脈洩漏均相容；也可能來自 TX 或類比耦合。Mode2 設定一致只說明選了相同模式；兩次均未存校正係數、freeze 狀態、前 AGC IQ。PG269 區分啟動時的 OCB2 及背景 OCB1/GCB/TSCB；無法認定是特定一塊未收斂。若要定位，最高辨識力來自不同 boot 同一設定的 pre-AGC ADC 電平、同一接線的 DAC 端功率，以及有訊號／靜默的 spur 對照，需另行安排。[既有尖峰頻率擬合](../p3pd_snr_pss_model_001/SPUR.json) · [AMD PG269 OCB](https://docs.amd.com/r/en-US/pg269-rf-data-converter/Time-Interleaved-Offset-Calibration-Block-OCB) · [AMD PG269 背景校準](https://docs.amd.com/r/en-US/pg269-rf-data-converter/Background-Calibration-Process)
3. **時脈品質、PLL 啟動或類比穩定時間。** UART 啟動耗時相差約 1.33 秒，可能反映啟動環境；兩端可見的 clock present、PLL lock 及資料路徑時脈皆正常，無已觀察的失鎖。鎖定位不量相位雜訊或參考時脈洩漏。BOOT01 在後續多個 burst 持續約 11 dB，單純再等一小段時間的說法較弱。
4. **MTS 或 Host 初始化順序差異。** 單 TX tile、單 RX tile，兩次相同 app、tile 啟動順序及 NCO event；沒有執行顯式多 tile MTS。可變的整數延遲或常數相位能改 range bin 或相位，經對齊後仍要另外解釋寬頻 15 dB 的幅度差。以現有證據優先級最低。上述 boot 根因與窗內 AGC 反號分別保留，後者在高 SNR 開機也會發生。

## 5. 每次冷開機的品質檢查提案

**第一層只讀，結果記為 REGISTER_READY 或 HOLD。** 待 UART 完成 SD 初始化，無 session 佔控時，用單一 register owner 按已驗證的 `readReg` 格式各讀兩次、保存時間和原始 word。沿用 `csr_snap.py` 的位址清單；避免直接沿用上一輪寫死 BOOTSESSION 的工具。若無這次 RF 授權，記錄至此，射頻品質為 UNKNOWN。[19 項快照原始碼](../p3pd_agc_ab_tM7BP9k0/csr_snap.py)

| 位址或項目 | 冷開機判讀 |
|---|---|
| DAC0/ADC2 IPSM `B00C400C/B00DC00C`，common status `B00C4228/B00DC228` | 低 4 位 state 均 15、兩端 status 低 4 位均 F；兩次有效讀取都須符合。保留高位供日後相關分析。 |
| Clock detector `B00C4084/B00DC084` | 可追加的唯讀診斷，預期本機使用的 local clock bit 0 為 1；若未符先核對時脈來源。兩次舊 pcap 未直接讀這兩址。 |
| FIFO disable `B00C4230/B00DC230`、fabric ISR `B00C6014/B00DE010` | disable[0]=0、使用中的 FIFO 告警 [1:0]=0。 |
| Converter ISR `B00DC208/B00DC210`、DSA `B00DC244/B00DC248` | over-voltage/over-range 原始 bit 2/3 均 0；本設定兩路 DSA 低五位 0x1B。若有告警保留原值，HOLD。 |
| `B000C014/B000C00C`、`B0009010/B0009024` | 全新 boot 預期 DONE32=0、P3_STATUS=D3000000、nonempty/lost=0；只讀 status，不 POP。cold 的 SSB 與 `B0016000` 可以是 0，800 是 session 配置後的期望。 |
| 可選背景校準快照 `B00DC234` | 本版 wrapper 與 `XRFdc_GetCalFreeze(ADC2,0)` 對應。bit 0=freeze request、1=frozen、2=disable freeze pin。記錄原值及時點；沒有校準收斂量，亦未用它來訂 PASS 門檻。 |

**第二層是另行授權的一次 N=16 S4。** 沿用原 P3PD、frame101、Vref 800、外部 10 dB。保留 w0 的 SNR/EVM，獨立指出對首框通訊的風險；穩態品質以 w1–15 計。若要求每框從 w0 即可解碼，另需該框本身的 CRC/TB 證據。下列門檻源自兩次冷開機，僅適用本 conducted 參考配置。

| 判讀 | 暫定門檻 |
|---|---|
| 傳輸完整 | COMPLETE、DONE32 差 16、drain 0xD4D00010、16 份 raw 與有序 stamp、lost=0、15 個 123,776 tick 間隔，收尾 RX 關閉、無 fault。 |
| 通訊穩態品質 | w1–15 pilot SNR 中位數 ≥23 dB，且 **每一窗**全 grid EVM ≤10%，逐符號無 π 反轉。使用最大 EVM 可抓到中位數掩蓋的 A1。 |
| 靜態 RD 相干性 | 以 w1–15 中位功率最大的固定 tap 對 w1 比較；各窗幅度比 0.5–2、相位差絕對值 ≤20°。幅度過低視為無法判定。保留原始結果，品質關卡使用未校正資料。 |
| 結果解讀 | 只有 CSR 正常時維持 RF UNKNOWN。傳輸通過而 SNR 或相位失敗，標出失敗原因並停在本次品質判讀，不自動重送。 |

歷史回放中，BOOT01 S4 即使收滿，仍因 SNR/EVM 被攔下。BOOT02 的七輪單 burst 中有六輪穩態通過，A1 被 EVM/相位攔下。RDGUI Burst 2 通過，Burst 1、3 均被攔下。一次 S4 通過只代表這個抽樣；若下一個正式實驗需要相干性，每個 burst 應一併報告同一品質指標。[逐 burst 回測](REVIEW.json)

## 6. Host 暫時緩解與 PL 最小候選

**Host 僅對有獨立靜態參考的 RD 做符號校正。** 本次離線以各 burst 固定強 tap 的 w1 為模板。未來可先由已知靜態路徑選定錨點，在兩組獨立 pilot 各估一次相對符號，確認寬頻相關、幅度、時戳和序列。建議只有相位落在 0° 或 180° ±20°、兩組符號相同、參考幅度足夠，且相干度 ≥0.95 的穩態窗才自動判定；低品質 w0 或不確定窗標 UNKNOWN。對判定為負的窗，將整個複數 CFR 乘 −1 再作 Doppler FFT。必須保留未校正圖、符號遮罩、錨點、信心及更正後的圖。上文的離線對照保留全部 16 窗，w0 維持原號。不要靠「最大化 DC」選遮罩；移動場景若僅有目標本身，真實每窗 π 相位進動（本例 Nyquist 約 992.76 Hz）與交替反號不可識別，應回報相干性不確定。此法也不修復 symbol 9 內的混合，不作為通訊通過的依據。

**PL 最小候選為修正 AGC 增益量化。** 在現有 b0 更新點，用 divider 的完整有效無號 Q8 商與 `0x7FF` 比較，上限取 `min(商, 0x7FF)` 再寫 signed 暫存器。需涵蓋恰好 8.0 和 8.x；只換超過 8 的常數會漏掉原比較式的等號區間。維持既有 b0/b1 取樣事件、乘法、CSR 與 bypass。另查 divider 零除時的既定輸出；乘積至 16-bit 的飽和屬另一項候選，須先有 over-range／wrap 證據，避免混淆兩種效果。建議若日後核准，先測 0x7FE/7FF/800/801/8FF/900、零輸入、Vref 512/800、slot_detected 與 slot_finished 同拍及錯拍；再用 frame101 的 DMRS 極性、symbol 9 時域、全 grid EVM、靜態 RD 零速和通信 CRC 回歸。實機採樣未證明每個負窗實際用了 −8。此次只建立離線分析資料，沒有修改 Host 執行路徑、PL、韌體或建立 commit。

分析可從本目錄以專案 Python 離線重算，依次執行 `analyze.py`、`summarize.py`；前者讀原始 pcap、收據、raw，後者產生收據與圖。舊實驗目錄均保留原樣。[分析程式](analyze.py) · [彙整與檢查](summarize.py) · [REVIEW.json](REVIEW.json)
