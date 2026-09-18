# RX8 raw-RX / energy visibility diagnostic

- Result: `RX8_SLOT_VISIBLE_PSS_GATED_EXPORT`
- RX8 complete packets: 5/5
- Exact RX8 payload contract: 123792 bytes = 15,474 64-bit beats = 30,948 complex int16 samples.

## Interpretation boundary

RX8 in this image is a **PSS/SSB-gated, slot-aligned time-domain export**, not a free-running ADC sample stream.
A saved RX8 packet proves that the live RF/ADC/PSS path reached the RX8 export point. No saved RX8 packet
localizes the failure before that export point, but does **not** prove that analogue ADC input energy was exactly zero.
No host-only option can bypass this PL gate; an unconditional ADC capture requires a separately authorized PL/firmware capture-path change.

## Packet energy

| Packet | RMS (FS) | Mean power (dBFS) | Peak (FS) | Saturated int16 words | Raw SHA-256 |
|---:|---:|---:|---:|---:|---|
| 0 | 0.003776 | -48.45856539544343 | 0.012737 | 0 | 0d622e371da142fcec44c580183ca188405d62390d4af90852b6231f7188d966 |
| 1 | 0.003773 | -48.46655170727055 | 0.012775 | 0 | 01f8a6103f205f9ed098c70b117bdc7c3dbc1bcccb6614d5c8d422e0d690eb43 |
| 2 | 0.003784 | -48.44134540742427 | 0.011721 | 0 | 0ca4d87bdc2fb244d193e60c8ddcbcb8d90f5ad82abf397aa273857626a0f661 |
| 3 | 0.003794 | -48.4175029083978 | 0.013327 | 0 | be359de10110092899584a94bceeaf497297f5c7b047931c9846ab0435889a01 |
| 4 | 0.003778 | -48.455901178553084 | 0.012163 | 0 | 8699511d30d93adaf0f75b3cd1e75f0cfcd77a8db93163903fa27a8f5aac8139 |

`mean_power_dbfs` is derived from the saved int16 RX8 samples. It is a digital full-scale statistic, not calibrated ADC dBm or RF received power.
