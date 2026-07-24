# P02 Same-session Exact Repeat Control

日期：2026-07-24

## Scope

本次依operator授權，在同一boot/session、未更動的20 dB conducted SMA
路徑下，重複P02 16QAM、`code_rate=490/1024`、TX7.2x／RX7.2x、
`n_re=145`、BW_MODE_HIGH、warmup 1、initial RX settle 10 ms、
20 measured packets。沒有per-packet RX rearm，也沒有先執行額外
preflight。Capture完成後停止硬體操作，後續comparison全為host-only。

- Result directory：
  `/home/lab609/HELIX_Project_My_Develope/results/phase1_2_conducted_joint_sweep_20260718/20260724_141113_phase1_2_joint-sweep_p02_16QAM-n145-r490-TX7_2x_full_rep2_rx7grid_diag_initialrx10000us_control_same_session_exact_repeat_after_initial_transient_rf2400_rxSPLIT7_2x_txSPLIT7_2x`
- Manifest SHA-256：
  `1947b36ec4d10ab6b42e40010d3ce59acb068463e677c9edc16943966dd5f97a`
- Canonical summary SHA-256：
  `3b002f861d31a437c913ba6af129f9c2df9afd170fb571ffb06f7cde5aae4a09`

## Canonical result

- Transport：20/20，每包97,440 bytes。
- CRC：19/20。
- Aggregate BER：1776/860640 = 0.206358%。
- Mean SNR*：19.513 dB。
- Strict run pass：false。

Packet 0與packet 1均CRC PASS、BER 0：

| Metric | Packet 0 | Packet 1 | CRC-pass packet 2–18 population |
|---|---:|---:|---:|
| SNR* | 19.617 dB | 19.553 dB | 19.497 ± 0.215 dB |
| Mean absolute CPE | 0.0131 rad | 0.0176 rad | 0.0136 ± 0.0038 rad |
| EVM RMS | 20.59% | 21.26% | 21.30 ± 0.58% |
| Pre-LDPC BER | 1.141% | 1.370% | 1.266 ± 0.115% |
| LDPC code-block BER | 0 | 0 | 0 |
| CRC | PASS | PASS | 17/17 PASS |

所以full replicate 1的「packet 0／1固定失敗」沒有在same-session repeat
重現，支持初始run可能受到一次性startup transient影響。

## Packet 19 late-run transient

Repeat control唯一失敗是zero-based packet index 19：

- Raw SHA-256：
  `d2acbc44f607876c52e01e3dfabfd9c651cd9158d53206431bddfe5623dd218c`
- Packet size：97,440 bytes。
- Symbols 1–12的raw power與EVM接近正常。
- Symbol 13 EVM升至34.0%；symbol 14 raw power降至0.1998、
  EVM升至126.8%、CPE降至-1.287 rad。
- SNR*仍為19.631 dB，因DM-RS位於正常前段。
- Raw extrema為I `[-13666,1488]`、Q `[-12618,1323]`；有2個
  components大於絕對值8192，但沒有int16 saturation或clipping。
- Pre-LDPC BER與rate-recovery BER完全相同，皆為4.974%。
- LDPC code-block BER為4.164%；5/6 code blocks parity pass，
  iteration vector為`[4,4,2,5,3,10]`。
- Transport-block BER為4.127%，CRC FAIL。

Packet 19與full replicate 1 packet 1屬同一大類late-symbol signature：

- channel estimation使用較早的DM-RS，所以reported SNR*與CFR正常；
- slot尾端raw samples、CPE與EVM才突然惡化；
- rate recovery沒有新增hard errors；
- 失敗不是單純LDPC iteration不足。

差別是replicate 1 packet 1從symbols 12–14 collapse，而repeat control
主要集中於symbol 14。這表示問題不只存在於「今天第一個run的前兩包」，
而可能在任意packet的slot尾端間歇出現。

## Decision

本次結果同時支持兩件事：

1. 初次run的packet 0 catastrophic CE failure與packet 1 transient沒有在
   repeat開頭重現，因此warm-state確實改善了開頭兩包。
2. Packet 19再次出現late-symbol collapse，因此不能把全部問題歸因於
   first-run warm-up，也不能把P02宣告為strict repeatable PASS。

兩組full runs合計transport 40/40、CRC 37/40。下一步不應直接進P03 full
run或為取得偶然20/20而繼續盲目重跑P02。應先host-side audit RX7.2x
packet/slot boundary、receive buffer lifecycle、partial fill/cache與
streamer framing，並與P07固定tail-collapse現象比較。
