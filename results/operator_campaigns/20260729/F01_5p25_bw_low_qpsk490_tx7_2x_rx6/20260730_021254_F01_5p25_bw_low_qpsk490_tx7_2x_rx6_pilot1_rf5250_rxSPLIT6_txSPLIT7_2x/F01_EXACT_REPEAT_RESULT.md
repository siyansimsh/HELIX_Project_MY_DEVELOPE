# F01 5.25 GHz exact-repeat result

Date: 2026-07-30  
Boot/session: `20260730_0148_5p25_hfb_boot_sd_init_ok`

## Exact profile

- Controlled-indoor OTA, no inline attenuator
- VERT2450 TX/RX antennas on the operator-confirmed XM655 HFB 5–6 GHz path
- RF center: 5250 MHz
- RFDC Nyquist parity: odd (physical zone 3)
- DAC NCO request: +5250 MHz
- ADC NCO request: -5250 MHz
- `BW_MODE_LOW`, SCS 30 kHz
- TX `SPLIT7_2x`, RX `SPLIT6`
- QPSK, `n_re=145` (1740 active subcarriers)
- `code_rate=490/1024`
- One priming waveform followed by five measured packets
- Continuous RX with 10 ms initial RX settle
- Expected RX6 bytes: 2904 per packet

## Result

Classification:

`RFDC_AND_TX_EXECUTION_PASS__RX6_TRANSPORT_NO_DATA_0_OF_5_REPRODUCED`

- Programmed TX waveforms: 6
- Transport: 0/5
- All five receive attempts: `timeout_no_data`
- Observed bytes/datagrams: 0/0 for every measured packet
- Partial packets: 0
- Transport desynchronizations: 0
- Socket overflow: 0
- NIC RX dropped/errors/missed: 0/0/0
- CRC/BER: not available because RX6 exported no packet

RFDC raw readback passed:

- DAC expected/actual NCO word:
  `0x55CC00000000` / `0x55CBFFFFFFFF`
- ADC expected/actual NCO word:
  `0xAA3400000000` / `0xAA3400000001`
- ADC paired-block actual NCO word:
  `0xAA3400000001`
- DAC/ADC Nyquist parity: odd
- ADC calibration: Mode2
- NCO update source: tile

The one-LSB NCO-word differences are within the runner's fail-closed
rounding tolerance. This readback proves the programming-register values;
it does not prove analog radiated power or analog RX power.

## Same-session comparison

| Capture | Programmed waveforms | Transport | Receive signature | RFDC readback | NIC/socket loss |
|---|---:|---:|---|---|---|
| F01 pilot `20260730_020733` | 6 | 0/5 | five `timeout_no_data` events before first datagram | PASS | none |
| F01 exact repeat `20260730_021254` | 6 | 0/5 | five `timeout_no_data` events before first datagram | PASS | none |

The exact repeat reproduces the first pilot's signature. This is not a
packet-boundary, partial-fill, UDP-truncation, CRC, BER, code-rate, or LDPC
failure: the RX6 transport plane never produced the first datagram.

## Code-path audit

F01 does not call the fixed 2.4 GHz `create_conv_conf()` in
`examples/directrf_OTA_loopback_test.cpp`. The operator campaign invokes
`build/experiment_runner`, whose equivalent path:

1. calls `configure_radio(SPLIT6, SPLIT7_2x, BW_MODE_LOW, 145, QPSK,
   490/1024, 0)`;
2. creates DAC `(0,0)` +5250 MHz and ADC `(2,0)` -5250 MHz converter
   configurations;
3. programs odd Nyquist parity and the NCOs;
4. verifies the DAC, ADC, and ADC paired-block registers before TX.

The NCO signs follow the RFDC odd-Nyquist-band convention: positive for DAC
up-conversion and negative for ADC down-conversion. The two live captures
therefore do not support the hypothesis that the NCO command was absent or
that its programmed word was wrong.

## Remaining uncertainty and stop point

The 5.25 GHz waveform/profile, catalog, runner allow-list, build, tests and
host-only validation exist. Hardware success of the BW-low acquisition path
has not been established. Together with the historical 4.95 GHz BW-low RX6
and RX8 no-data captures, the repeated F01 result keeps the likely fault
boundary at:

`analog TX/RX path -> BW-low filter/PSS detector -> pssenergyValidOut/event gate -> packet_sync/TLAST/export`

The existing evidence cannot distinguish those layers. The next hardware
action should not be another identical F01 repeat. A bounded diagnostic
should first verify actual RF presence/power, then test the earliest
observable BW-low acquisition event or an RX8 time-domain export. Any such
hardware action requires a new operator authorization.

No additional TX, full run, parameter sweep, RTL/bitstream rebuild,
firmware change, or BOOT.BIN repackaging was performed.
