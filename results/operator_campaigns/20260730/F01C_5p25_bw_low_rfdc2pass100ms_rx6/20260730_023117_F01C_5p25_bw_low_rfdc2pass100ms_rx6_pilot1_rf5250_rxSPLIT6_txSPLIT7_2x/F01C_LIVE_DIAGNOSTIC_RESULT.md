# F01C 5.25 GHz BW-low live diagnostic result

## Scope

This was the single operator-authorized F01C diagnostic. It retained the F01
5.25 GHz HFB OTA waveform, split, PHY parameters, acquisition flow and physical
boot/session, and changed only RFDC programming from one pass with 10 ms
settling to two passes with 100 ms settling after each programming stage.

- RF: 5.25 GHz, XM655 HFB 5--6 GHz path
- Environment: controlled indoor OTA, VERT2450 antennas
- PHY: QPSK, `n_re=145`, `code_rate=490/1024`, `BW_MODE_LOW`
- Split: TX7.2x / RX6
- Acquisition: one priming waveform plus five measured waveforms
- Initial RX settle: 10 ms
- RFDC programming: two passes, 100 ms after each Nyquist/NCO stage
- Boot session: `20260730_0148_5p25_hfb_boot_sd_init_ok`

No follow-on hardware cell was run.

## Result

| Item | Observed |
|---|---:|
| RFDC programming passes | 2/2 completed |
| RFDC programmed-stage wait | 400 ms total |
| RFDC raw register readback | PASS |
| BW-low PL register readback | PASS, 28/28 exact |
| SSB LBM length readback before TX | PASS, `0x0006007E` |
| Transmitted waveforms | 6 |
| Requested measured packets | 5 |
| Received packets | 0/5 |
| Observed bytes / datagrams | 0 / 0 for every packet |
| Failure class | `timeout_no_data` for every packet |
| Transport desynchronizations | 0 |
| Socket overflow / NIC RX drops/errors | 0 / 0 |

RFDC NCO readback was within the runner's one-LSB tolerance:

- DAC: expected `0x55CC00000000`, actual `0x55CBFFFFFFFF`
- ADC block 0: expected `0xAA3400000000`, actual `0xAA3400000001`
- ADC paired block: `0xAA3400000001`

## Decision

`RFDC_TWO_PASS_100MS_NOT_SUFFICIENT`

This run rejects the narrow hypothesis that F01 failed only because the same
RFDC settings needed a second write or longer host-side settling. It also
provides direct evidence that the configured BW-low acquisition registers and
SSB LBM length were retained before TX.

The result does **not** prove analog RF output, analog RX input, or successful
activation of the RFDC mixer update event. It also does not prove that the
BW-low PSS detector generated an event. Because RX6 produced no first datagram,
CRC, BER and decoder-iteration analysis are not applicable.

The next work is host-only and must distinguish:

1. analog RF / RFDC active-update failure; from
2. BW-low filter, PSS correlation, SSB event or packet-sync failure.

No additional live TX is authorized by this result.
