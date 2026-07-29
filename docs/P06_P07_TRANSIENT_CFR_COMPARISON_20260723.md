# P06/P07 Frozen Transient and CFR Packet Comparison

日期：2026-07-23
狀態：host-only analysis complete；未控制 RFSoC、未發射 waveform

## 1. 範圍與不可變來源

本報告只讀取下列三個既有 captures。來源 `manifest.json`、raw packets、
canonical decoder summaries 與既有 channel products 均未修改或覆寫。

- `PRE`：
  `/home/lab609/HELIX_Project_My_Develope/results/phase1_2_conducted_joint_sweep_20260718/20260723_165710_phase1_2_joint-sweep_p06_256QAM-n145-r490-TX7_2x_pilot_rx7grid_diag_initialrx10000us_rf2400_rxSPLIT7_2x_txSPLIT7_2x`
- `P07`：
  `/home/lab609/HELIX_Project_My_Develope/results/phase1_2_conducted_joint_sweep_20260718/20260723_170655_phase1_2_joint-sweep_p07_256QAM-n145-r900-TX7_2x_pilot_rx7grid_diag_initialrx10000us_control_paired_P07_first_pilot_rf2400_rxSPLIT7_2x_txSPLIT7_2x`
- `POST`：
  `/home/lab609/HELIX_Project_My_Develope/results/phase1_2_conducted_joint_sweep_20260718/20260723_170740_phase1_2_joint-sweep_p06_256QAM-n145-r490-TX7_2x_pilot_rx7grid_diag_initialrx10000us_control_post_P07_same_session_rate490_anchor_rf2400_rxSPLIT7_2x_txSPLIT7_2x`

分析器：
`matlab/compare_split7_2x_transient_packets.m`

- analyzer SHA-256：
  `b3e438e492d2757d31884de6eeda5b53ed95d71a8d16d696c38aba41034a724e`
- `hardware_accessed=false`
- output：
  `results/host_analysis_20260723/20260723_095240_422_p06_p07_transient_cfr_comparison`
- 完整 JSON SHA-256：
  `8a91639f25d390cf798832995857bc70bb8dd89f04734574ed8051746fe4cce7`

前兩次 host-only 執行分別因 complex-int16 型別與 CSV row shape 在完成前
停止。兩個唯一目錄 `20260723_095041_456_*` 與
`20260723_095112_153_*` 依不可刪除原則保留，不能當作完成報告；
本文件只引用 `20260723_095240_422_*`。

## 2. Packet identity

下表中的 run role 必須與第 1 節的完整 run path 一起解讀。Index 為
zero-based，Position 為 one-based。所有 packets 都是 256QAM、
TX7.2x/RX7.2x、`n_re=145`、97,440 bytes。

| Run | Index | Position | code_rate | Raw SHA-256 |
|---|---:|---:|---:|---|
| PRE | 0 | 1 | 490/1024 | `a2914422036fb6524abd2fd9b3401d90f4335c582f1c1ec16bdcc707a7acb822` |
| PRE | 1 | 2 | 490/1024 | `4f8e17489509e3419b97ae1c2c6207126e099071600055d7a90e6f166c4f64f2` |
| PRE | 2 | 3 | 490/1024 | `cee74bb639aecf4c90ce98fc33aa5e9f0593a9177032fb7e54e8bc4edd6dc218` |
| PRE | 3 | 4 | 490/1024 | `0b50dbcf17d40506f4f44774860883b74d106936b872105a56b9a35899522778` |
| PRE | 4 | 5 | 490/1024 | `b3b510d6da10f2a051699baa0153e76382768ecdafef3fe84b2b09fe1d01b9fc` |
| P07 | 0 | 1 | 900/1024 | `e2557e02597484afdbf2c8a4ab4d69aba6f034417434d73eabf9da3f4cb534b4` |
| P07 | 1 | 2 | 900/1024 | `6de7dea5b5e000e494a6b8e605992c2f4987804651a25b9e6421708c61d9ab3e` |
| P07 | 2 | 3 | 900/1024 | `a4254d5ccf700787126dcf921d7a04f7a038635a342f50a0254409a85039b314` |
| P07 | 3 | 4 | 900/1024 | `7dbfc8ffbc50aca506833735d7098aac92905e4f9ecb1aee73eb54fb66dc36ce` |
| P07 | 4 | 5 | 900/1024 | `8a5aac2be4783830cae103ca06b225c9a36fa203c21605de5796229c4da901cb` |
| POST | 0 | 1 | 490/1024 | `4d995da6ee8c1888de07c98b13f00a6a05e6cf8295ece87640a5d740cd4477bf` |
| POST | 1 | 2 | 490/1024 | `d142c32642b69d0bed870a20f960eaf3b3575b6d9852424e8c5f893ebcc71ff5` |
| POST | 2 | 3 | 490/1024 | `8df24ba0453ba1d853268ce3c4620612752c735cb7ba2df38a9cb26a5314f2ad` |
| POST | 3 | 4 | 490/1024 | `193a63055f19556cd0ba6ef9f902d6dd005a902199195b3b852a500c2a650566` |
| POST | 4 | 5 | 490/1024 | `71612d3a2ad5cc11ee1900f8d4091e06e1cfced62970749a02b73fb55775b81b` |

每個 SHA-256 已重新計算並與 canonical summary 相符。所有 packet size
均為 expected/observed `97,440/97,440` bytes。

## 3. Packet-level side-by-side

`coded BER` 是 nrPDSCHDecode LLR hard decision 對 exact
`codedTrBlocks`；`CB BER` 是 nrLDPCDecode output 對 exact
CRC-attached/segmented code blocks。Iteration 欄是
`mean/max actual iterations`，不是只列設定上限。

| Run/index | Raw power | SNR* dB | Eq. DM-RS corr. | EVM % | coded BER | CB BER | TB BER / CRC | Iter. |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| PRE/0 | 0.38337 | 20.734 | 0.98974 | 16.83 | 13.143% | 0 | 0 / PASS | 7.73/10 |
| PRE/1 | 0.38401 | 20.819 | 0.99014 | 16.79 | 13.168% | 0 | 0 / PASS | 7.36/9 |
| PRE/2 | 0.38325 | 20.682 | 0.98972 | 16.69 | 12.944% | 0 | 0 / PASS | 7.36/10 |
| PRE/3 | 0.38370 | 20.686 | 0.98974 | 16.94 | 13.347% | 0 | 0 / PASS | 7.27/9 |
| PRE/4 | 0.38371 | 20.822 | 0.98992 | 16.99 | 13.363% | 0 | 0 / PASS | 8.09/10 |
| P07/0 | 0.38480 | 20.455 | 0.98984 | 18.32 | 13.428% | 14.153% | 14.109% / FAIL | 10/10 |
| P07/1 | 0.33283 | 0.887 | 0.09852 | 101.21 | 50.296% | 50.314% | 50.320% / FAIL | 10/10 |
| P07/2 | 0.27159 | 20.951 | 0.99033 | 63.13 | 25.953% | 26.443% | 26.418% / FAIL | 10/10 |
| P07/3 | 0.27235 | 20.297 | 0.98778 | 63.28 | 25.934% | 26.479% | 26.461% / FAIL | 10/10 |
| P07/4 | 0.27230 | 20.467 | 0.98913 | 62.95 | 26.052% | 26.447% | 26.420% / FAIL | 10/10 |
| POST/0 | 0.38457 | 20.411 | 0.98901 | 16.73 | 13.133% | 0 | 0 / PASS | 7.00/9 |
| POST/1 | 0.38513 | 20.748 | 0.98994 | 16.83 | 13.217% | 0 | 0 / PASS | 7.64/10 |
| POST/2 | 0.46718 | 10.232 | 0.93526 | 34.55 | 23.259% | 14.117% | 14.102% / FAIL | 10/10 |
| POST/3 | 0.38436 | 20.277 | 0.98889 | 16.80 | 13.082% | 0 | 0 / PASS | 6.91/9 |
| POST/4 | 0.38504 | 20.378 | 0.98878 | 17.44 | 13.569% | 0.00232% | 0.00232% / FAIL | 8.82/10 |

Rate recovery hard BER 與 coded BER 在15包中逐包完全相同；現有 exact
rate-recovery mapping 沒有新增 hard-decision sign errors。

## 4. Layer-by-layer findings

### 4.1 Raw frequency grid

- PRE raw average power 為 `0.38325–0.38401`，POST正常包為
  `0.38436–0.38513`。
- 15包都沒有 int16 saturation/clipping。
- Zero ratio通常為0；P07/1與P07/3各只有一個complex-zero sample
  (`4.1051e-5`)，不是大規模zero-fill。
- P07/1 raw I/Q extrema為I `[-16554,1220]`、Q
  `[-15293,1234]`，遠離正常P06約±1,600範圍，raw grid已異常。
- POST/2 extrema約±5,600，且整slot power升至0.467；也在raw grid
  異常，但signature不同於P07/1。
- P07/2、P07/3、P07/4的symbols 1–9 power約0.35–0.40，
  symbols 10–14突然降至約0.072–0.075。同一位置的per-symbol
  EVM由約16–18%升至約100–108%。異常最早在raw grid的slot內
  symbol boundary即可看見。

Exact TX artifact audit：

- 490與900 TX7.2x text均為48,720 int16 components。
- 解包後的900 text grid對MAT `pdschGrid` normalized correlation為
  `0.999999999153`、best-fit EVM為`4.12e-5`。
- 900 MAT與text的symbols 10–14均維持正常reference power，
  沒有合法的late-symbol power collapse。

所以P07/2–4的tail collapse不是MAT/reference或TX text內建結構。

### 4.2 DM-RS、CE、CFR與CPE

本profile的DM-RS位於one-based OFDM symbol 3。CE以該早期DM-RS建立，
現有`estChannelGrid`再延伸到整slot，因此adjacent-symbol CFR variation
為0；它不能自行偵測symbols 10–14才發生的raw corruption。

- 正常P06的equalized DM-RS correlation約`0.989–0.990`。
- P07/0也是`0.98984`，CFR magnitude與SNR*接近P06。
- P07/1降至`0.09852`，CFR median magnitude僅`0.0222`
  （正常約0.63）、有15個deep-fade subcarriers、CPE範圍
  `-2.04…+2.96 rad`。catastrophic異常已進入DM-RS/CE/CFR。
- P07/2–4的early DM-RS correlation仍為`0.988–0.990`、reported
  SNR*仍約20 dB，但CPE在slot尾端升至0.46、0.81與0.62 rad；
  「SNR*/CFR正常」只代表symbol 3附近正常，不能代表slot尾端。
- POST/2 CFR median magnitude仍約0.64、deep-fade count為0，
  但noise variance使SNR*降至10.23 dB，equalized DM-RS correlation
  為0.935。它不是P07/1的near-zero-CFR signature。

### 4.3 Equalization與constellation

- 正常P06 EVM為`16.69–17.44%`。
- P07/0為18.32%，仍接近P06，constellation沒有catastrophic collapse。
- P07/1為101.21%；P07/2–4為約63%，主要由symbols 10–14的
  tail corruption貢獻。
- POST/2為34.55%，是whole-slot noisy/distorted constellation，
  而不是P07/2–4的固定late-symbol truncation。

### 4.4 Demapping、LLR與rate recovery

正常P06與P07/0的256QAM bit-level hard BER非常接近：

| QAM bit position | PRE/0 | P07/0 |
|---:|---:|---:|
| 1 | 3.32% | 3.25% |
| 2 | 3.13% | 3.47% |
| 3 | 7.33% | 7.34% |
| 4 | 7.16% | 7.41% |
| 5 | 14.59% | 14.49% |
| 6 | 14.38% | 14.67% |
| 7 | 27.51% | 28.42% |
| 8 | 27.73% | 28.38% |

兩者LLR正負比例都接近50/50；P07/0 absolute-LLR median為6.68，
正常P06為約6.5–7.4。沒有明顯sign inversion、固定bit-plane swap或
uniform LLR scale collapse。

P07/1 absolute-LLR median只有0.0686；POST/2為0.516，這些是上游
corruption造成的低reliability。P07/2–4的aggregate median仍約6–7，
因為前9個symbols正常，但tail symbols已損壞。

Rate recovery的矩陣尺寸與DL-SCH reference一致：

- 490/1024：11 code blocks
- 900/1024：19 code blocks

15包的rate-recovery hard BER都與輸入coded BER相同，沒有在
rate recovery階段新產生bit-sign mismatch。

### 4.5 LDPC

乾淨P06即使pre-LDPC coded BER約13%，11個code blocks仍可在平均
約7–8 iterations後恢復到CB BER 0與TB CRC PASS。

P07/0是最乾淨的rate對照：

- raw power、CFR、CPE、EVM、LLR與bit-plane BER接近P06；
- pre-LDPC BER為13.43%，與P06相近；
- 19/19 code blocks全跑滿10 iterations；
- 0/19通過final parity；
- CB BER 14.15%、TB BER 14.11%、CRC FAIL。

這是高code-rate operating point超過現有decoder correction能力的
直接證據。其餘P07 packets另受到上游raw corruption，不能單獨用來
判斷LDPC robustness。

## 5. 對指定問題的回答

### 1. P07 catastrophic packet是否在raw grid/CE/CFR已異常？

是。P07/1在raw grid已有極端I/Q、slot內power discontinuity；DM-RS
equalized correlation降到0.0985、CFR magnitude接近零、SNR*只有
0.887 dB、CPE接近±π、EVM 101%。異常不始於LDPC。

### 2. P07其餘四包為何仍有14–26% BER？

「其餘四包CFR、CPE與equalization都正常」並不成立：

- P07/0確實近乎正常。它的demapper coded BER也與P06近似，但
  900/1024的19個code blocks全部跑滿iteration仍無parity pass；
  主要差異出現在LDPC redundancy/operating point。
- P07/2–4在symbols 10–14已有raw power collapse與約100% per-symbol
  EVM。早期DM-RS使reported CFR/SNR*看似正常，但不能代表尾端。

### 3. POST transient與P07 catastrophic是否同signature？

不是。

- P07/1：near-zero CFR、SNR* 0.887 dB、CPE約±π、EVM 101%、
  LLR median 0.0686，raw有約-16k尖峰。
- POST/2：CFR magnitude仍正常、SNR* 10.23 dB、CPE小於0.064 rad、
  EVM 34.55%、LLR median 0.516，raw power整slot偏高且約±5.6k。

兩者都在decoder之前已異常，但較像兩種不同的capture/RX-grid
transient。

### 4. 正常P06與非catastrophic P07差異主要在哪一層？

- 對P07/0：主要差異在LDPC operating point/redundancy，不在CFR、
  EVM、bit mapping或rate-recovery sign mapping。
- 對P07/2–4：最早差異在raw frequency grid的symbols 10–14，
  之後才傳到CPE、equalization、LLR與LDPC。

### 5. 是否支持256QAM/900 rate-specific processing mismatch？

目前沒有足夠證據支持「錯誤artifact、bit-plane swap、sign inversion或
rate-recovery參數不匹配」：

- exact TX text與MAT grid逐sample高度一致；
- waveform/catalog/reference hashes均由manifest固定；
- P07/0的bit-level LLR/BER pattern與P06近似；
- rate recovery未增加hard-bit mismatch。

資料支持兩個並存因素：

1. 900/1024在約13% pre-LDPC coded BER下缺乏足夠冗餘，P07/0呈現
   LDPC waterfall/decoder threshold failure。
2. P07/1與P07/2–4另有上游raw-grid/capture transients。

P07/2–4的固定symbol-10 boundary只出現在P07，仍值得後續檢查
RX7.2x slot framing、packet boundary與late-symbol grid生成；但它不能
被現有證據直接定案為LDPC/rate-recovery mismatch。

## 6. Iteration/LLR sensitivity建議

本階段不建議對所有P07 packets做混合sweep：

- 不對P07/1、P07/2–4或POST/2期待iteration/scale救援；它們已有
  上游raw corruption，LLR tuning無法重建遺失或錯位的symbols。
- 若下一階段仍維持host-only，優先只對P07/0做targeted
  iterations `10/25/50`。它是唯一能隔離code-rate robustness的P07包。
- Uniform positive LLR scale優先級低：它不改變hard-decision signs，
  且先前P05 sensitivity已顯示同iteration/mode下scale不改結果。
- 較有價值的是P07/0的per-bit-plane LLR normalization或校準，但必須
  保留scale-1 baseline並驗證沒有bit-plane reorder。
- POST/4只有2個TB errors，可另做host-only 10/25/50 iteration診斷；
  不應與P07/0混為同一failure class。
- 在任何新hardware實驗前，應先檢查RX7.2x grid packet的slot/symbol
  framing，尤其是P07/2–4從symbol 10開始的固定tail collapse。

## 7. Machine-readable outputs與plots

- `comparison_summary.json`
- `packet_summary.csv`：15 packet rows
- `symbol_metrics.csv`：15×14 = 210 symbol rows
- `bit_llr_statistics.csv`：15×8 = 120 bit-plane rows
- `plots/all_packets_comparison.png`
- `plots/<run>_packet_<index>_diagnostics.png`：15張逐包九面板圖

重點plots：

- [All packets comparison](../results/host_analysis_20260723/20260723_095240_422_p06_p07_transient_cfr_comparison/plots/all_packets_comparison.png)
- [Clean P07/0](../results/host_analysis_20260723/20260723_095240_422_p06_p07_transient_cfr_comparison/plots/p07_packet_0_diagnostics.png)
- [P07 catastrophic/1](../results/host_analysis_20260723/20260723_095240_422_p06_p07_transient_cfr_comparison/plots/p07_packet_1_diagnostics.png)
- [P07 late-collapse/2](../results/host_analysis_20260723/20260723_095240_422_p06_p07_transient_cfr_comparison/plots/p07_packet_2_diagnostics.png)
- [POST transient/2](../results/host_analysis_20260723/20260723_095240_422_p06_p07_transient_cfr_comparison/plots/p06_post_anchor_packet_2_diagnostics.png)

## 8. Git/worktree scope

本階段新增：

- `matlab/compare_split7_2x_transient_packets.m`
- `docs/P06_P07_TRANSIENT_CFR_COMPARISON_20260723.md`
- `results/host_analysis_20260723/...`中的新host-only outputs

普通`git diff`不會顯示尚未tracked的新檔；應使用：

```bash
git status --short
git diff --no-index /dev/null \
  matlab/compare_split7_2x_transient_packets.m
git diff --no-index /dev/null \
  docs/P06_P07_TRANSIENT_CFR_COMPARISON_20260723.md
```

工作樹中原先存在的其他修改與results均保持不動。
