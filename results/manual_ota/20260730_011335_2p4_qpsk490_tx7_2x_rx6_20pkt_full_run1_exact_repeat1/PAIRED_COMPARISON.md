# Run 1 vs same-session exact repeat

## Control identity

The repeat used the same boot/session, controlled-indoor 2.4 GHz OTA geometry,
waveform artifacts, executable, continuous-RX control flow, and PHY parameters as
Run 1. The only intended change was the unique output directory.

- TX/RX: `SPLIT7_2x` / `SPLIT6`
- PHY: QPSK, `n_re=145` (`1740` active subcarriers),
  `code_rate=490/1024`, `BW_MODE_HIGH`
- Capture: one pre-RX priming transmission and 20 measured packets
- Expected RX6 packet size: 2904 bytes
- Executable SHA-256:
  `5b4e1bc6140c38bc91271e4c0192d0f77f6465898118ef0ba686ad491b6b46ec`

## Results

| Metric | Run 1 | Exact repeat 1 |
|---|---:|---:|
| Transport | 20/20 | 20/20 |
| Observed bytes | 20 × 2904 | 20 × 2904 |
| CRC pass | 12/20 | 19/20 |
| Aggregate wrong bits | 40401/430080 | 10630/430080 |
| Aggregate BER | 9.3938337% | 2.4716332% |
| Strict PHY PASS | No | No |
| CRC-failing packet indices | 10, 11, 12, 14, 15, 16, 18, 19 | 13 |

Repeat Packet 13 had `10630/21504` wrong bits
(`BER=49.4326637%`) and CRC-24A remainder `0x34324B`. Packets 0–12 and
14–19 all had CRC PASS and BER 0. Packet 13 was the only repeat packet whose raw
SHA-256 differed from the common good-packet hash:

- Packet 13:
  `fec06e443c6805f821ad5847abf76e479ab1722bc0d90b81d0e5d33f950bdf96`
- Other 19 packets:
  `f30f82d7a24a36e621abeaeb652c8d6c22afe9eb95247969d60cb4920ef11877`

## Decision

The Run 1 pattern of sustained degradation beginning near Packet 10 did **not**
reproduce: the repeat had one isolated catastrophic packet at index 13 and
immediately returned to CRC PASS / BER 0 for packets 14–19.

This result does not satisfy either pre-declared terminal branch exactly:

1. It does not support immediate escalation to a persistent long-run RX
   state/timing/channel-stability fault, because the Packet-10-onward degradation
   pattern did not repeat.
2. It cannot label Run 1 as a proven `mid-run transient` under the strict rule,
   because the exact repeat was 19/20 rather than strict 20/20.

The evidence-supported label is:

`RUN1_PACKET10_ONWARD_PATTERN_NOT_REPRODUCED__REPEAT_HAS_ISOLATED_PACKET13_TRANSIENT`

No additional hardware transmission was executed after this comparison.
