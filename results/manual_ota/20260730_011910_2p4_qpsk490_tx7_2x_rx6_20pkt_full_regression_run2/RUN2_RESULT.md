# 2.4 GHz OTA communication regression Run 2

## Profile

- Controlled-indoor LOS OTA, no inline attenuator
- TX/RX: `SPLIT7_2x` / `SPLIT6`
- QPSK, `n_re=145` (`1740` active subcarriers)
- `code_rate=490/1024`, `BW_MODE_HIGH`
- Continuous RX, one priming transmission, 20 measured packets
- Same boot/session and unchanged parameters relative to the preceding Run 1
  exact repeat

## Result

| Metric | Run 2 |
|---|---:|
| Transport | 20/20 |
| Expected RX6 bytes | 2904 per packet |
| Observed RX6 bytes | 20 × 2904 |
| CRC-24A | 20/20 PASS |
| Aggregate BER | 0/430080 = 0 |
| Per-packet BER | 0 for all 20 packets |
| Strict PHY PASS | **PASS** |

All 20 raw packet files have the same SHA-256:

`f30f82d7a24a36e621abeaeb652c8d6c22afe9eb95247969d60cb4920ef11877`

## Campaign interpretation

The sustained Packet-10-onward degradation seen in Run 1 did not reproduce in
either subsequent same-session acquisition:

- Run 1 exact repeat: 19/20 CRC, with one isolated failure at Packet 13 and
  immediate recovery for packets 14–19.
- Run 2: strict 20/20 CRC PASS and BER 0.

Run 2 demonstrates that the unchanged 20-packet profile can complete strictly in
the current session. The collected evidence supports treating the original
Run 1 error cluster as non-persistent rather than as a deterministic long-run
RX-state failure. The exact repeat retains its own isolated Packet 13 transient
in the record.

No Run 3 or other hardware transmission was executed automatically.

## Host logging note

The hardware process completed normally and saved 20/20 packets. The surrounding
`tee` process initially returned an error because it attempted to open `run.log`
before the executable created the unique result directory. The terminal output
was preserved and reconstructed in `run.log`; no hardware rerun was performed.
