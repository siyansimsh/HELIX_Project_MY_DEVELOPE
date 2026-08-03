# 2026-07-30 operator campaign card

## F02: 5.25 GHz BW_MODE_HIGH QPSK/490 TX7.2x/RX6

Status: **HOST_VALIDATED_NOT_AUTHORIZED**

F02 is the current five-packet 5.25 GHz communication candidate. It uses the
normal high-mode QPSK/490 artifact from `matlab/TX_data`, rather than any
BW-low artifact. The operator directed that this deployment use the VERT2450
range assumption `4.9-5.9 GHz`; this is recorded as an operational assumption,
not an independent antenna-performance, EIRP, ADC-headroom, or regulatory
claim.

```text
carrier/grid        5250 MHz; 5041.2-5458.8 MHz nominal
physical RF path    XM655 HFB DAC 5-6 GHz / ADC 5-6 GHz
bandwidth/SCS       BW_MODE_HIGH / 240 kHz
TX/RX               SPLIT7_2x / SPLIT6
modulation/rate     QPSK / LDPC code_rate=490/1024
n_re                145 = 1740 active subcarriers
expected RX6        2904 bytes per packet
timing              one priming, 10 ms initial RX settle, five measured packets
```

## Review commands

Print the command only:

```bash
./experiments/campaigns/20260730/F02_5p25_bw_high_qpsk490_tx7_2x_rx6.sh \
  --print-dry-run
```

Create a host-only result manifest (no RFSoC connection, no TX):

```bash
./experiments/campaigns/20260730/F02_5p25_bw_high_qpsk490_tx7_2x_rx6.sh \
  --dry-run
```

The first future hardware gate is an explicitly authorized `--execute-preflight`
with the exact campaign ID. It requires physical HFB 5-6 GHz path confirmation,
SD initialization, a boot-session ID, and a complete run note. It sends zero
waveforms. A five-packet pilot is separately gated and never begins
automatically.

Full contract: `docs/5P25_BW_HIGH_OTA_PROFILE.md`.
