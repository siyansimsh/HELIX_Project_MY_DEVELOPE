# RX6 same-session exact-repeat comparison

Classification:

```text
STARTUP_TRANSIENT_SUPPORTED_BY_SAME_SESSION_REPEAT
```

| Capture | Transport | CRC | Aggregate BER | Packet 0 |
|---|---:|---:|---:|---|
| Initial pilot `20260730_001332...` | 5/5 | 4/5 | 4.3108% | BER 21.5541%, CRC FAIL |
| Exact repeat `20260730_002028...` | 5/5 | 5/5 | 0 | BER 0, CRC PASS |

The repeat changed no declared RF, PHY, waveform, split, or continuous-RX
parameter. All five repeat packets have SHA-256
`f30f82d7a24a36e621abeaeb652c8d6c22afe9eb95247969d60cb4920ef11877`,
which is also the known-good hash of packets 1–4 in the initial pilot.

This supports marking Packet 0 of the initial pilot as a startup/acquisition
transient. It does not claim that the profile is unconditionally stable or
that a similar transient cannot recur.
