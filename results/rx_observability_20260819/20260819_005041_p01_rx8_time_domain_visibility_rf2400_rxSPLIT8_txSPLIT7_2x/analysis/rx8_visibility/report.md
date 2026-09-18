# RX8 raw-RX / energy visibility diagnostic

- Result: `RX8_SLOT_VISIBLE_PSS_GATED_EXPORT`
- RX8 complete packets: 1/1
- Exact RX8 payload contract: 123792 bytes = 15,474 64-bit beats = 30,948 complex int16 samples.

## Interpretation boundary

RX8 in this image is a **PSS/SSB-gated, slot-aligned time-domain export**, not a free-running ADC sample stream.
A saved RX8 packet proves that the live RF/ADC/PSS path reached the RX8 export point. No saved RX8 packet
localizes the failure before that export point, but does **not** prove that analogue ADC input energy was exactly zero.
No host-only option can bypass this PL gate; an unconditional ADC capture requires a separately authorized PL/firmware capture-path change.

## Packet energy

| Packet | RMS (FS) | Mean power (dBFS) | Peak (FS) | Saturated int16 words | Raw SHA-256 |
|---:|---:|---:|---:|---:|---|
| 0 | 0.016356 | -35.72660020427743 | 0.055006 | 0 | 81bdfb2cb600f14998091d514a7484c46138e977ee192e4cfc8f9dd990663316 |

`mean_power_dbfs` is derived from the saved int16 RX8 samples. It is a digital full-scale statistic, not calibrated ADC dBm or RF received power.
