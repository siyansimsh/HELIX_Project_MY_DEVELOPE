# RX8 raw-RX / energy visibility diagnostic

- Result: `NO_RX8_SLOT_EXPORT_PSS_GATED`
- RX8 complete packets: 0/5
- Exact RX8 payload contract: 123792 bytes = 15,474 64-bit beats = 30,948 complex int16 samples.

## Interpretation boundary

RX8 in this image is a **PSS/SSB-gated, slot-aligned time-domain export**, not a free-running ADC sample stream.
A saved RX8 packet proves that the live RF/ADC/PSS path reached the RX8 export point. No saved RX8 packet
localizes the failure before that export point, but does **not** prove that analogue ADC input energy was exactly zero.
No host-only option can bypass this PL gate; an unconditional ADC capture requires a separately authorized PL/firmware capture-path change.

## Packet energy

| Packet | RMS (FS) | Mean power (dBFS) | Peak (FS) | Saturated int16 words | Raw SHA-256 |
|---:|---:|---:|---:|---:|---|
| — | — | — | — | — | — |

`mean_power_dbfs` is derived from the saved int16 RX8 samples. It is a digital full-scale statistic, not calibrated ADC dBm or RF received power.
