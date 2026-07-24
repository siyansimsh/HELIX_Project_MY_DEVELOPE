# P02 Boundary Diagnostic：Packet 2 vs Packet 1/3

日期：2026-07-24
範圍：host-only；沒有 RFSoC control 或 TX
Profile：2.4 GHz conducted、20 dB、TX7.2x/RX7.2x、16QAM、
`n_re=145`、`code_rate=490/1024`

## 1. Frozen inputs與輸出

Source capture：

```text
results/phase1_2_conducted_joint_sweep_20260718/
  20260724_152445_phase1_2_joint-sweep_p02_16QAM-n145-r490-
  TX7_2x_pilot_rx7grid_diag_initialrx10000us_control_
  boundary_transport_diag_rf2400_rxSPLIT7_2x_txSPLIT7_2x/
```

Host-only output：

```text
results/host_analysis_20260724/
  20260724_073640_195_p02_boundary_diag_
  packet2_vs_packet1_3_comparison/
```

Analyzer驗證五個raw packet SHA-256與canonical decoder summary完全一致，
並驗證既有channel products。`comparison_summary.json`記錄
`hardware_accessed=false`與`sources_are_read_only=true`。

## 2. 結論摘要

Packet 2最早可見的異常位於 **raw frequency grid 的 OFDM symbol 10**：

- symbols 1–9 raw power與Packet 1/3 controls相差不超過約1.8%。
- symbol 10 raw power突然降至control mean的18.1%，並持續到symbol 14。
- Equalized EVM在同一symbol 10從control約21.5%跳到101.8%。
- CPE在symbol 10仍接近正常；從symbol 11開始明顯偏離，symbol 14達
  `-2.168 rad`。
- 既有`estChannelGrid`的CFR magnitude沒有反映symbol 10–14 collapse；
  每個symbol的mean magnitude維持固定。這是目前CE product沿symbol延展的
  observability限制，不能解讀成後五個symbols的實際channel正常。

因此異常先出現在raw grid／equalization，不是先出現在decoder、LDPC或
host UDP assembly。CPE是稍後出現的secondary symptom。

## 3. Per-symbol comparison

Packet 1與Packet 3是CRC PASS、BER 0 controls。以下control是兩者平均：

| Symbol | P2 raw/control | P2 CFR/control | P2 CPE | P2 EVM | Control EVM mean |
|---:|---:|---:|---:|---:|---:|
| 8 | 1.009 | 1.003 | `0.0079` rad | 20.52% | 20.98% |
| 9 | 0.995 | 1.003 | `0.0103` rad | 19.85% | 20.60% |
| 10 | **0.181** | 1.003 | `0.0124` rad | **101.76%** | 21.52% |
| 11 | **0.184** | 1.003 | `-0.1435` rad | **101.48%** | 21.39% |
| 12 | **0.181** | 1.003 | `-0.2145` rad | **101.47%** | 20.61% |
| 13 | **0.184** | 1.003 | `-0.3636` rad | **107.55%** | 21.05% |
| 14 | **0.179** | 1.003 | `-2.1681` rad | **108.34%** | 20.47% |

Threshold onset：

```text
raw power deviation >15%: symbol 10
equalized EVM >2x controls: symbol 10
CPE magnitude >3x control maximum: symbol 11
CFR mean-magnitude deviation >15%: not observed
```

## 4. Packet-level layer comparison

| Metric | Packet 1 | Packet 2 | Packet 3 | P2/control mean |
|---|---:|---:|---:|---:|
| Raw average power | 0.2820 | 0.2006 | 0.2826 | 0.710× |
| CFR magnitude median | 0.5192 | 0.5221 | 0.5263 | 0.999× |
| Mean abs CPE | 0.0126 | 0.2116 | 0.0213 | 12.48× |
| Equalized power | 0.9644 | 0.6617 | 0.9522 | 0.690× |
| EVM RMS | 20.95% | 63.61% | 20.55% | 3.07× |
| Pre-LDPC hard BER | 1.232% | 18.135% | 1.210% | 14.85× |
| Rate-recovery hard BER | 1.232% | 18.135% | 1.210% | 14.85× |
| LDPC code-block BER | 0 | 16.819% | 0 | — |
| Transport-block BER | 0 | 16.799% | 0 | — |
| Mean LDPC iterations | 2.83 | 5.17 | 2.33 | 2.00× |
| CRC | PASS | FAIL | PASS | — |

Reported SNR*不但沒有下降，Packet 2反而是20.10 dB；這是DM-RS estimator
的unit-signal-assumption描述值。由於主要collapse發生於較晚symbols，
它在此capture不能代表完整slot品質。

## 5. Transport negative control

Packet 2 transport telemetry：

```text
expected/observed bytes: 97,440 / 97,440
datagrams: 12/12
shape: 11×8192 + 7328
truncation: none
SO_RXQ_OVFL delta: 0
NIC rx_dropped delta: 0
max inter-fragment gap: 2.985 us
```

Packet 4的max inter-fragment gap為24.124 us，但BER 0／CRC PASS。因此
fragment timing gap也不符合Packet 2 PHY collapse的signature。

## 6. Root-cause boundary

目前可大幅降權：

- host vector concatenation／packet boundary
- UDP short/truncated datagram
- socket queue overflow
- NIC drop
- decoder-only或rate-recovery-only mismatch

目前較高優先度：

- RX7.2x upstream grid在slot tail的partial fill／valid-data collapse
- controlled-buffer或AXIS symbol/slot boundary
- upstream `TLAST`／lane alignment／tail data validity

這份host-only資料不能區分上述PL候選；若要證實需後續ILA/RTL
observability，而那仍需獨立授權，且不代表現在要修改RTL。

## 7. OTA readiness

### Primary QPSK/RX6 communication OTA

技術上已接近可進場，因為primary OTA profile是
TX7.2x/RX6、QPSK、490/1024，不依賴RX7.2x 16QAM grid能否strict PASS。
P01 conducted evidence已有59/60 strict packets，且operator已接受該結果。

但原核准計畫文字要求Phase 1／2完成後才開始Phase 3；目前P02應定案為
`TRANSPORT_PASS_PHY_INTERMITTENT_SLOT_TAIL_FAIL`，所以若完全照原gate，
Phase 3尚未自動解鎖。要現在進OTA，需要operator明確批准：

1. 將conducted高階QAM/RX7.2x問題凍結為獨立investigation，不阻擋
   primary QPSK/RX6 OTA baseline。
2. 先做1×5 OTA path smoke，再做正式3×20；smoke不計入三個formal runs。
3. 使用VERT2450×2、垂直極化、controlled indoor LOS、固定geometry、
   no inline attenuator，並保存distance／height／orientation／environment。

### RX7.2x或高階QAM OTA

目前不建議。應先解決或明確接受conducted slot-tail transient，且至少取得
對應profile的可重現strict conducted結果，否則OTA channel變因會與現有
RX7.2x internal transient混在一起。
