# F01 5.25 GHz zero-TX RFDC preflight

## Operator-confirmed setup

- Fresh power-off rewire and reboot
- UART: `SD initialization successful`
- XM655 path: HFB DAC/ADC 5–6 GHz blocks
- Antennas: VERT2450 ×2
- Environment: controlled-indoor OTA, no inline attenuator
- Geometry: divergent outward-V antenna axes intended to reduce direct coupling
- Boot session ID: `20260730_0148_5p25_hfb_boot_sd_init_ok`

The exact HFB channel suffixes are obscured by connectors/antennas in the
supplied close-up, so the manifest records the operator-confirmed HFB 5–6 GHz
blocks without inventing channel suffixes.

## Preflight result

| Check | Requested/expected | Actual | Result |
|---|---|---|---|
| RF profile | `5p25-hfb-5to6` | `5p25-hfb-5to6` | PASS |
| Center frequency | 5250 MHz | programmed 5250 MHz request | PASS |
| Nyquist API/parity | 1 / odd | 1 / odd | PASS |
| XM655 path | HFB 5–6 GHz | HFB 5–6 GHz | PASS |
| DAC NCO word | `0x55CC00000000` | `0x55CBFFFFFFFF` | PASS, −1 LSB |
| ADC NCO word | `0xAA3400000000` | `0xAA3400000001` | PASS, +1 LSB |
| Paired ADC NCO word | `0xAA3400000000` | `0xAA3400000001` | PASS, +1 LSB |
| ADC calibration | Mode2 | Mode2 | PASS |
| NCO update events | tile / paired tile | tile / paired tile | PASS |
| Transmitted waveforms | 0 | 0 | PASS |
| Received packets | 0 | 0 | expected preflight behavior |
| RX final state | disabled fail-safe | disabled fail-safe | PASS |

The runner intentionally accepts an NCO readback distance of at most one 48-bit
LSB, matching the RFDC floating-point conversion boundary. All three observed
words are exactly one LSB from the analytic values.

## Antenna-geometry interpretation

The outward-V arrangement is a reasonable first isolation measure because it
reduces polarization alignment and avoids pointing the antenna axes directly at
each other. It may also reduce the wanted communication direct-link gain and
does not prove adequate ADC headroom or sensing isolation. Board/cable coupling
and room reflections remain.

The zero-TX preflight cannot measure direct leakage. The first F01 pilot must be
treated as a bounded communication check; future sensing work should quantify
received power, clipping/headroom, CFR and empty-scene leakage before target
experiments.

## Stop point

Zero-TX preflight: **PASS**.

No SSB or TX waveform was loaded, and no pilot was executed automatically.
The next hardware action is the separately authorized F01 five-packet
QPSK/490 TX7.2x/RX6 pilot.
