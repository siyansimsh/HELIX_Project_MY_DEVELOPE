# HELIX Direct-RF 每週實驗結果報告

報告期間：2026-07-20 至 2026-07-24
硬體實驗執行日：2026-07-22 至 2026-07-24
下一階段起始日：2026-07-27 以後
平台：ZCU208、XM655 MFB、Direct-RF single-TX/single-RX

## 1. 本週結論

本週完成了host-side campaign infrastructure、RX6/RX7.2x decoder與
transport instrumentation，並完成P01–P07 conducted pilot/full/control
實驗。本週最後停止在P06 final paired diagnostic，沒有啟動P06/P07 full
run，也沒有執行OTA。

主要結論如下：

1. P01 TX7.2x/RX6、QPSK、`code_rate=490/1024`已取得兩組20/20及
   一組19/20，合計59/60；operator接受其為conducted communication
   reference，但不將它描述成literal 3/3 strict PASS。
2. RX7.2x host decoder已證明可解碼16QAM、64QAM與256QAM的完整frequency
   grid；P02曾完成20/20、CRC 20/20、BER 0，但其他full/control runs仍有
   transient，因此可行性不等於無條件穩定。
3. P03、P05與P07的`code_rate=900/1024`均未取得strict PASS。結果符合高
   code rate冗餘較少、需要更佳LLR品質的robustness預期，但正式結論仍只
   限於本週量測的operating points。
4. P06 256QAM/490曾有一次5/5 strict PASS，證明exact waveform與decoder
   chain可行；final paired diagnostic則為CRC 0/5、BER 11.5146%，因此定案
   為`FEASIBLE_HISTORICALLY / NOT_REPRODUCIBLY_STRICT`。
5. 新transport instrumentation證明已分析的完整RX7.2x packets均符合
   97,440 bytes與12個UDP datagrams的boundary contract，沒有
   truncation、socket overflow或跨packet stale-fragment拼接證據。
6. All-packet RX rearm 10 ms可抑制先前的packet-zero／sporadic
   catastrophic transient，但不能把目前64QAM/490或256QAM/490 operating
   point變成strict stable。
7. Conducted modulation ladder至此關閉。2026-07-27後的下一hardware
   phase是controlled-indoor-LOS OTA TX7.2x/RX6 QPSK/490 baseline。

## 2. 固定術語與量測條件

- `n_re=145`是HELIX grid unit，形成`145×12=1740` active subcarriers，
  不是145個literal resource elements。
- `490/1024`、`900/1024`與`921/1024`是LDPC `code_rate`，不是sample
  rate。
- RFDC sample rate由bitstream固定為3.93216 GSPS。
- 本週正式conducted結果使用2.4 GHz、XM655 MFB、20 dB inline attenuator、
  TX7.2x及`BW_MODE_HIGH`。
- RX6用於transport-block CRC/BER reference；RX7.2x輸出97,440-byte完整
  frequency-domain grid並由host MATLAB chain解碼。
- `warmup_packets=1`發生在RX enable之前，因此是TX-side warmup，不應稱為
  RX priming。
- 本週沒有修改production RTL、Vivado project、bitstream、bare-metal firmware或
  `BOOT.BIN`。

## 3. 本週時序

### 2026-07-22：P01與RX7.2x decoder建立

- 完成P01 RX6 QPSK/490 pilots、20-packet repeats與RX timing controls。
- 固定initial RX settle 10 ms後，三組主要20-packet結果為20/20、20/20與
  19/20，aggregate 59/60。
- 直接把16QAM送往目前QPSK-only RX6 demapper得到約50% BER，確認高階
  modulation不能用RX6 decoded-bit path判讀。
- 建立並host-only驗證RX7.2x frequency-grid analyzer。
- 第一組P02 RX7.2x 16QAM/490 pilot取得5/5、CRC 5/5、BER 0。

### 2026-07-23：P03–P07 pilot與paired controls

- P03 16QAM/900 pilots取得3/5與2/5 CRC。
- P04 64QAM/490最佳pilot取得4/5、10 wrong bits。
- P05 64QAM/900兩次皆CRC 0/5，BER分別約13.28%與8.19%。
- P06 256QAM/490先取得1/5，之後取得一次5/5、BER 0 strict PASS。
- P07 256QAM/900 paired pilot為CRC 0/5；緊接的P06 post-anchor為3/5。
- 凍結P06/P07/P06 captures並完成raw grid、CFR、CPE、equalization、
  LLR、rate recovery與LDPC host-only comparison。

### 2026-07-24：full runs、transport audit與final timing controls

- P02 20-packet full results依序為18/20、19/20與20/20 strict PASS。
- 對P02 transient進行per-symbol audit，定位到raw-grid／equalization
  上游，而不是UDP byte loss或單純LDPC failure。
- Streamer改用`recvmsg(MSG_TRUNC)`並記錄exact fragment shape、
  `SO_RXQ_OVFL`、NIC counters、timestamps與offsets。
- Partial timeout後runner會停止，不再把下一個packet fragment接到舊packet。
- 完成localhost boundary、truncation、source mismatch、timeout與
  stale-fragment regression tests。
- 完成P03/P04/P05/P06 instrumented pilots、P05 LLR/iteration sensitivity、
  P04/P06 ADC/headroom與exact-chain comparisons。
- Fresh-session rate-490 ladder顯示P02 strict PASS，但P04與P06仍依
  operating point顯著變動。
- 最後以all-packet rearm 10 ms完成P04→P06 paired diagnostic後停止硬體。

## 4. Campaign結果矩陣

所有cells固定2.4 GHz、TX7.2x、`n_re=145`、`BW_MODE_HIGH`及20 dB
conducted path。表內「best」與「final」均只描述指定capture，不外推為永久
support／non-support。

| Cell | Profile / RX | 本週主要證據 | 本週判定 |
|---|---|---|---|
| P01 | QPSK、490、RX6 | 20/20、20/20、19/20；aggregate 59/60 | Conducted communication reference accepted |
| P02 | 16QAM、490、RX7.2x | pilot 5/5；full 18/20、19/20、20/20 | Feasible and once full strict；仍有intermittent transient |
| P03 | 16QAM、900、RX7.2x | 3/5、2/5、0/5 | Strict FAIL at measured points |
| P04 | 64QAM、490、RX7.2x | best 4/5；final rearm control 1/5、55 wrong bits | Near-decodable但不reproducibly strict |
| P05 | 64QAM、900、RX7.2x | 0/5、0/5；sensitivity sweep無strict recovery | `TRANSPORT_STABLE / STRICT_PHY_REPRODUCIBLE_FAIL` |
| P06 | 256QAM、490、RX7.2x | historical 5/5 strict；final 0/5、BER 11.5146% | Feasible historically；not reproducibly strict |
| P07 | 256QAM、900、RX7.2x | paired pilot 0/5 | Strict FAIL；不執行repeat/full |

## 5. P01 communication reference

選定的P01 profile：

```text
RF              2.4 GHz
Path            conducted SMA, 20 dB inline attenuation
TX/RX           TX7.2x / RX6
n_re            145 (1740 active subcarriers)
modulation      QPSK
code_rate       490/1024
bandwidth       BW_MODE_HIGH
warmup          1 TX-side waveform
initial settle  10 ms
measured        20 packets/run
```

三組主要run為：

- `20260722_195440...full_rep1_diag_initialrx10000us...`：CRC 20/20、
  BER 0；
- `20260722_200431...full_rep2_diag_initialrx10000us...`：CRC 20/20、
  BER 0；
- `20260722_200509...full_rep3_diag_initialrx10000us...`：CRC 19/20。

P01證明Direct-RF BOOT image、TX7.2x waveform、RX6 transport block與
conducted RF path可形成穩定reference。單一packet failure仍表示不能把
59/60寫成60/60，也不能把20 dB attenuator或環境影響宣稱成唯一原因。

## 6. P02 transient與transport邊界

P02完整instrumented run曾取得20/20 strict PASS：

`results/phase1_2_conducted_joint_sweep_20260718/`
`20260724_160049_phase1_2_joint-sweep_p02_16QAM-n145-r490-`
`TX7_2x_full_rep3_rx7grid_instrumented_after_clean_pair_...`

其他P02 full runs為18/20及19/20。Boundary diagnostic的異常packet仍有：

```text
received bytes       97,440/97,440
datagrams             12/12
fragment lengths      11×8192 + 7328
SO_RXQ_OVFL delta     0
NIC rx_dropped delta  0
```

Per-symbol比較顯示異常從OFDM symbol 10附近開始：

- raw-grid power降至controls約18%；
- equalized EVM由約21%升至約102%；
- CPE自symbol 11開始偏移；
- 異常在demapping、rate recovery與LDPC之前已存在。

因此P02 transient不能再歸因於host把12個UDP datagrams拼錯。詳細證據：

- [P02 full transient comparison](P02_FULL_REP1_TRANSIENT_COMPARISON_20260724.md)
- [P02 same-session repeat](P02_SAME_SESSION_REPEAT_CONTROL_20260724.md)
- [P02 packet-2 boundary comparison](P02_BOUNDARY_PACKET2_VS_CONTROLS_20260724.md)
- [RX7.2x streamer audit](RX7_2X_HOST_STREAMER_BOUNDARY_AUDIT_20260724.md)

## 7. Code-rate與modulation-order觀察

### Code-rate

在16QAM、64QAM與256QAM量測中，`900/1024`均比相對應
`490/1024`更難取得CRC PASS。這與較少LDPC冗餘及waterfall threshold一致，
但SNR*不是完整的LLR品質指標，不能只用mean SNR*解釋所有packet。

P05 normal-packet LLR/iteration audit顯示：

- waveform、MAT reference、TBS與rate recovery均由manifest/hash固定；
- uniform LLR scaling、5/10/25/50 iteration及CSI weighting沒有產生
  strict PASS；
- 這支持P05是當前LLR品質不足或rate-specific operating-threshold問題，
  沒有發現簡單的iteration-limit修正。

詳細報告：
[P05 LLR/rate-recovery audit](P05_NORMAL_PACKETS_LLR_RATE_RECOVERY_AUDIT_20260724.md)。

### Modulation order

Final paired diagnostic在相同boot/session、20 dB path與all-packet rearm
10 ms下得到：

| Mean metric | P04 64QAM/490 | P06 256QAM/490 |
|---|---:|---:|
| SNR* | 19.7515 dB | 19.5754 dB |
| Equalized EVM | 24.8074% | 24.7416% |
| Pre-LDPC hard BER | 10.4991% | 19.7260% |
| Post-LDPC TB BER | 0.0170405% | 11.5146% |
| CRC | 1/5 | 0/5 |

相近EVM下，256QAM較密的constellation造成更高demapper BER；所有P06
packets皆到達10次LDPC iteration上限。歷史strict P06則有mean EVM
16.8460%與SNR* 20.7486 dB。這證明P06可行但目前operating point不足以
reproducibly decode。

詳細報告：

- [P06 final paired diagnostic](P06_FINAL_PAIRED_DIAGNOSTIC_20260724.md)
- [P04/P06 paired diagnostic](P04_P06_RATE490_PAIRED_DIAGNOSTIC_20260724.md)
- [P06 current vs historical](P06_CURRENT_0OF5_VS_HISTORICAL_5OF5_HOST_COMPARISON_20260724.md)
- [P04/P06 headroom audit](P04_P06_GRID_ADC_HEADROOM_AUDIT_20260724.md)

## 8. 本週程式與分析基礎設施

### Campaign與provenance

- 建立n_re145 waveform catalog與hash-pinned compatibility validation。
- Joint campaign固定P01–P07順序與exact `modulation × n_re × code_rate ×
  split × BW` artifact gate。
- CLI與manifest使用`code_rate`／`code_rate_x1024`，避免誤稱sample rate。
- 每個result directory唯一且拒絕overwrite。
- Manifest保存git state、BOOT hash、runner/waveform/MAT/analyzer hashes、
  boot session、attenuator ID及operator note。

### Transport

- RX改用`recvmsg(MSG_TRUNC)`並驗證wire length與copied length。
- 驗證97,440-byte grid的12-datagram exact boundary。
- 保存fragment lengths、timestamps、offsets、source endpoint、
  `SO_RCVBUF`、`SO_RXQ_OVFL`與NIC counters。
- Partial timeout後標記desynchronized並中止run。
- 新增localhost exact-boundary、invalid-boundary、truncation、
  oversized-tail、unexpected-source、no-data timeout與stale-fragment tests。

### Decoder與diagnostics

- 新增RX7.2x MATLAB decoder，支援本campaign的16/64/256QAM、
  code-rate與CFR products。
- 新增P02 transient、P05 LLR/iteration、P04/P06 headroom及P06/P07
  exact-chain分析。
- 新增opt-in initial RX settle、per-packet rearm與
  `rearm-before-first-packet`。
- Transport timeline schema 2保存RX disable/enable、TX、receive及first
  datagram host-monotonic boundaries。

## 9. Validation狀態

本週停止前已完成：

- CMake build：PASS；
- `udp_transport_tests`：1/1 CTest target PASS，內含7/7 cases；
- waveform catalog check：PASS；
- RX7.2x analyzer self-test：PASS；
- P05 LLR/iteration sensitivity integrity gate：PASS；
- P04/P06 all-packet-rearm dry-run manifests：PASS；
- P06 live manifest、5/5 transport timelines與5/5 CFR products：PASS；
- `git diff --check`：PASS。

上述PASS只代表對應host/tool/transport contract；不會把PHY CRC FAIL改寫成
PASS。

## 10. 資料保存與發布範圍

本週workspace中的正式實驗資料約345 MB，無單檔超過GitHub 100 MB限制。
正式發布內容包含：

- 51個hardware run manifests及其raw packets、transport reports、
  canonical decoder summaries、CFR products與plots；
- completed host validation與host analysis outputs；
- 本週C++、Python、MATLAB source與tests；
- 本計畫、專題分析報告與本週報告。

以下三個analysis directories只是在integrity gate拒絕前產生的中間暫存，
沒有machine-readable final summary，因此保留在local workspace但不列為
正式發布成果：

```text
results/host_analysis_20260723/
  20260723_095041_456_p06_p07_transient_cfr_comparison/
  20260723_095112_153_p06_p07_transient_cfr_comparison/
results/host_analysis_20260724/
  20260724_101218_692_p06_current_0of5_vs_historical_5of5_exact_chain/
```

任何FAIL capture仍保留並發布；排除的只有沒有完成summary的analysis
scratch directories。

## 11. 2026-07-27後下一階段

下一hardware authorization point是Phase 3 controlled-indoor-LOS OTA
communication regression：

```text
TX/RX           TX7.2x / RX6
RF              2.4 GHz
antennas        two VERT2450
polarization    vertical
geometry        antennas face each other, fixed height/distance/position
inline atten.   none
n_re            145
modulation      QPSK
code_rate       490/1024
bandwidth       BW_MODE_HIGH
warmup          1 TX-side waveform
measured        20 packets/run × 3 independent runs
```

OTA開始前必須重新記錄天線距離、位置、方向、極化、環境、boot session與
是否power-cycle。第一階段不sweep距離、code rate或modulation。RX7.2x
symmetric control及sensing acquisition均在primary RX6 baseline完成後另行
授權。

Sensing仍採single-board 1-TX/1-RX separate-antenna quasi-monostatic／
colocated bistatic topology；不將RX6 decoded bits視為micro-Doppler資料。

## 12. 本週正式停止點

- 不再重跑P04、P05、P06或P07；
- 不執行P06/P07 full run；
- 不為取得偶然PASS繼續調整conducted timing；
- 不修改production RTL、Vivado、firmware、bitstream或`BOOT.BIN`；
- 所有既有results、raw packets、decoder summaries與CFR products保持
  不可覆寫；
- 2026-07-27以前不再執行hardware TX。

完整下一階段計畫見
[OTA and sensing next plan](OTA_AND_SENSING_NEXT_PLAN_20260718.md)。
