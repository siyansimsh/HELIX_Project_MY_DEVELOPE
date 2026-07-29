# P02 Full Replicate 1：Packet 0/1 對 Packet 2–19 Transient Comparison

日期：2026-07-24

## 1. 範圍與凍結證據

本報告只分析既有 P02 conducted capture，沒有連線或控制 RFSoC，沒有
重新發射 waveform，也沒有覆寫 capture、canonical decoder summary 或既有
channel products。

- Profile：TX7.2x／RX7.2x、2.4 GHz、16QAM、`n_re=145`
  （1740 active subcarriers）、`code_rate=490/1024`、BW_MODE_HIGH。
- Source run：
  `/home/lab609/HELIX_Project_My_Develope/results/phase1_2_conducted_joint_sweep_20260718/20260724_135022_phase1_2_joint-sweep_p02_16QAM-n145-r490-TX7_2x_full_rep1_rx7grid_diag_initialrx10000us_rf2400_rxSPLIT7_2x_txSPLIT7_2x`
- Manifest SHA-256：
  `880b347277dcb768358ad8779b186a5bd5caaf07b786fbbb2282a2033045e769`
- Canonical summary SHA-256：
  `7e88bff1f91f4fe99dff82000344f4914a01d4e6385a80682f0dbcbb541ade58`
- 20 個 raw packets 均為 97,440 bytes；分析器逐包核對 raw SHA-256
  與 canonical summary。
- Packet 0 raw SHA-256：
  `aaac22c8d0f4b50497ef0869382a326f925c93a2d12bd15a55b0152a90da23a0`
- Packet 1 raw SHA-256：
  `6ff292d801a25b1646e894f8087983c4d93ac25a7e7896d8de5c029af78e4307`
- Packet 2–19 的完整 identity、SHA-256 與 metrics 位於
  `packet_summary.csv`。

分析器把 16QAM 正確處理為 Qm=4；沒有沿用 256QAM 的 8 個 bit planes。
分析輸出宣告 `hardware_accessed=false` 與 `sources_are_read_only=true`。

## 2. Side-by-side 結果

| Metric | Packet 0 | Packet 1 | Packet 2–19 steady state |
|---|---:|---:|---:|
| Raw average power | 0.177483 | 0.234664 | 0.256738 ± 0.000757 |
| Equalized DM-RS correlation | 0.150572 | 0.977850 | 0.981770 ± 0.002543 |
| SNR* | 5.724 dB | 20.156 dB | 19.860 ± 0.162 dB |
| Noise variance | 0.267671 | 0.009646 | 0.010335 ± 0.000382 |
| CFR magnitude median | 0.025424 | 0.491910 | 0.495555 ± 0.005266 |
| Deep-fade subcarriers | 11 | 0 | 0 |
| Mean absolute CPE | 0.828713 rad | 0.100299 rad | 0.013829 ± 0.002257 rad |
| Equalized power | 0.031999 | 0.883559 | 0.965902 ± 0.018375 |
| EVM RMS | 100.964% | 60.516% | 21.353% ± 0.567% |
| Absolute LLR median | 1.554 | 47.713 | 44.571 ± 1.834 |
| Pre-LDPC coded-bit BER | 48.853% | 11.976% | 1.314% ± 0.089% |
| Rate-recovery hard BER | 48.853% | 11.976% | 1.314% ± 0.089% |
| LDPC code-block BER | 47.789% | 11.301% | 0 |
| Transport-block BER | 47.778% | 11.257% | 0 |
| CRC | FAIL | FAIL | 18/18 PASS |

Raw un-equalized DM-RS correlation會受到 conducted channel 的複數增益與
頻率選擇性影響，在 steady packets 中也有很大變化，因此判讀以
equalized DM-RS correlation、noise variance、CFR、CPE 與 EVM 為主。

## 3. Packet 0：DM-RS／CE 已被上游 transient 破壞

Packet 0 的異常最早出現在 raw frequency grid：

- Symbols 1–7 power只有 `0.0977–0.1267`；symbols 8–14才回到
  `0.2358–0.2619`。
- Raw I/Q extrema為 I `[-2254, 12780]`、Q `[-1131, 1719]`；
  steady packets的全域 extrema只有 I `[-1810, 1886]`、
  Q `[-1811, 1841]`。
- 有7個int16 components大於絕對值8192；packet 2–19完全沒有
  絕對值大於2000的component。
- 沒有int16 saturation或clipping，因此不是ADC/int16 hard clipping。
- DM-RS位於前段異常區，equalized correlation降至0.151、SNR*降至
  5.72 dB，CFR magnitude median降至0.0254，並出現11個deep fades。
- CPE由約-2.49 rad逐步回復至-0.14 rad，但錯誤的DM-RS channel
  estimate已使整個slot的equalization失效；EVM約101%。
- 16QAM bit planes的hard BER均約47–51%。6/6 LDPC code blocks全部
  跑滿10 iterations且parity fail。

所以 Packet 0 不是 demapper、rate recovery 或 LDPC 才開始失敗；
它在 raw grid與DM-RS/CE層已是catastrophic transient。

## 4. Packet 1：前11 symbols正常，最後3 symbols collapse

Packet 1 的DM-RS位於正常前段，因此單看SNR*與CFR會誤判為正常：

- Symbols 1–11 power約`0.2389–0.2661`，接近steady state。
- Symbols 12–14 power突然降至`0.1573–0.1602`。
- Raw extrema為 I `[-1342, 13204]`、Q `[-1165, 10065]`；
  有6個components大於絕對值8192，steady packets沒有此類outlier。
- DM-RS equalized correlation 0.978、SNR* 20.16 dB、CFR median
  0.492均接近steady packets，因為channel estimation使用前段DM-RS。
- Symbols 1–11的per-symbol EVM約21–24%；symbols 12–14升至
  102%、129%、131%。
- CPE在symbols 1–11約為±0.01 rad，symbol 12後上升，symbol 14達
  1.230 rad。
- 四個16QAM bit planes都出現約11.4–12.5% hard BER，沒有單一
  bit-plane sign inversion或bit swap signature。
- Rate recovery前後hard BER完全相同，都是11.976%，沒有證據顯示
  rate recovery新增錯誤。
- 6個LDPC code blocks中4個parity pass、2個fail；actual iteration
  vector為`[5,4,2,5,10,10]`。兩個code blocks到達10 iterations，
  與slot尾端資料損壞的時間位置一致，但本報告不把它當成獨立的
  LDPC root cause。

所以 Packet 1 是raw-grid late-symbol transient。它不是
`code_rate=490/1024` 的純LDPC waterfall，也不是LLR uniform scale問題。

## 5. Packet 2–19 steady-state population

Packet 2–19形成連續18包的穩定population：

- 18/18 CRC PASS、transport-block BER 0。
- Raw power標準差只有0.000757。
- SNR*為19.604–20.175 dB。
- Equalized DM-RS correlation為0.9752–0.9846。
- EVM為20.77–22.63%。
- Pre-LDPC coded BER為1.092–1.427%，但LDPC可全部修正。
- 6/6 code blocks均parity pass；平均實際iterations為2.17–3.5。
- 沒有deep fades、int16 saturation、clipping或大於絕對值2000的
  component。

這證明P02在transient結束後可長時間維持strict PHY correctness，但
整個20-packet replicate仍因前兩包只能判為strict FAIL。

## 6. 判讀與下一步

目前證據支持「初始RX7.2x capture／slot boundary／pipeline transient」
為主要方向：

1. Packet 0是前半slot異常，且DM-RS/CE一起失效。
2. Packet 1是後3 symbols異常，前段DM-RS使CFR與SNR*仍看似正常。
3. Packet 2開始立即進入18包連續穩定狀態。
4. 每包byte count正確且沒有hard clipping，較不像UDP transport
   truncation或ADC飽和。

但這些資料尚不能區分DMA/streamer packet assembly、RX7.2x slot framing、
buffer lifecycle/cache一致性、RX enable後pipeline priming或RF/transceiver
settling。尤其Packet 1的late-symbol collapse不符合單純「整包RF SNR較低」。

下一步先做host-side code audit：

- 追蹤RX7.2x receive buffer如何定義97,440-byte packet boundary。
- 核對RX enable、first packet dequeue、priming TX與measured packet
  indexing。
- 檢查buffer重用、partial fill、cache invalidation與slot尾端資料來源。
- 比對過去P07 symbols 10–14 collapse，判斷是否屬同一類boundary
  signature。

不建議對Packet 0/1做LDPC iteration或uniform LLR scaling sensitivity：
兩包的錯誤已在raw grid發生，且rate recovery沒有新增hard errors。
本報告不授權或觸發P02 replicate 2。

## 7. 輸出

- `comparison_summary.json`：完整packet-level JSON。
- `packet_summary.csv`：20包identity與主要metrics。
- `symbol_metrics.csv`：280列per-symbol raw power、CPE與EVM。
- `bit_llr_statistics.csv`：80列16QAM bit-plane LLR statistics。
- `transient_vs_steady_summary.csv`：Packet 0／1對steady distribution。
- `plots/all_packets_comparison.png`與20張packet diagnostics。
