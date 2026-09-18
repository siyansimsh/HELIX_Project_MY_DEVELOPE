# F01 5.25 GHz BW-low QPSK/490 pilot 1

## Profile

- RF: 5250 MHz, `5p25-hfb-5to6`, odd Nyquist
- Bandwidth: `BW_MODE_LOW`, SCS 30 kHz, nominal grid bandwidth 52.2 MHz
- TX/RX: `SPLIT7_2x` / `SPLIT6`
- PHY: QPSK, `n_re=145`, `code_rate=490/1024`
- Capture: one priming waveform plus five measured waveforms
- Expected RX6 payload: 2904 bytes per measured packet
- Environment: controlled-indoor OTA, no inline attenuator
- Antennas: VERT2450 ×2 in the operator-provided outward-V geometry
- Boot session: `20260730_0148_5p25_hfb_boot_sd_init_ok`

## Control and RFDC result

- The preceding zero-TX preflight passed in the same boot/session.
- F01 waveform/profile/catalog/analyzer hashes passed before TX.
- RFDC raw readback passed again during the pilot.
- DAC/ADC NCO words remained within one 48-bit LSB of the analytic values.
- Six waveform transmit commands completed: one priming plus five measured.
  This is digital/control-path evidence, not an independent measurement of
  analog radiated power.

## Transport result

| Metric | Result |
|---|---:|
| Requested measured packets | 5 |
| Received RX6 packets | 0 |
| Receive failures | 5 |
| Expected RX6 bytes | 2904 per packet |
| Per-attempt status | `timeout_no_data` |
| Observed payload datagrams | 0 for every attempt |
| Socket overflow delta | 0 |
| NIC RX dropped/errors | 0 / 0 |
| CRC/BER | unavailable; no RX6 payload |

The host NIC received only small non-payload/control traffic during each
attempt. No partial, short, truncated, stale or desynchronized RX6 payload was
observed.

## Classification

`RFDC_AND_TX_EXECUTION_PASS__RX6_TRANSPORT_NO_DATA_0_OF_5`

The first observable failure is before a 2904-byte RX6 payload reaches the
host. This capture cannot distinguish among:

- exact HFB channel/connector mismatch;
- insufficient wanted direct-link level caused by the isolation-oriented
  outward-V geometry;
- excessive leakage/saturation preventing synchronization;
- BW_MODE_LOW SSB/synchronization/slot-timing incompatibility;
- another HFB analog-path or odd-zone acquisition issue.

It is not a CRC/LDPC failure because no decoded RX6 packet exists.

## Stop point

No automatic repeat or follow-on cell was executed. Before another live TX,
the highest-value checks are:

1. Read the exact TX and RX HFB connector suffixes directly from the board,
   because the supplied photo does not expose them reliably.
2. Decide whether the next run is a communication-link control or an
   isolation/sensing geometry test. For communication, use parallel
   same-polarization antennas with broadside coupling; preserve the outward-V
   arrangement as a later isolation profile.
3. If wiring and communication geometry are confirmed, authorize one exact
   F01 repeat. A second 0/5 would motivate RX7.2x or RX8 BW-low acquisition
   diagnostics rather than additional blind RX6 repeats.
