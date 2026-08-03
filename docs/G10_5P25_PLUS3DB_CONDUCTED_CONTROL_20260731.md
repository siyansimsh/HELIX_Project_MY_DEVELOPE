# G10 5.25 GHz +3 dB conducted control

## Current status

The isolated `+3 dB` SSB and TX7.2x artifacts, catalog, campaign, analyzers,
build, host tests, and two-cell dry-run are complete. The later zero-TX
preflight passed, but the live nominal 0 dB cell produced no PSS-gated RX8
export. The campaign therefore stopped before the +3 dB cell. OTA remains
outside this campaign and is not authorized by this result.

## Hardware result on 2026-07-31

- Boot session: `G10-20260731-225052-fresh-boot`
- Zero-TX preflight: PASS; RFDC raw readback and 28 PL register readbacks passed.
- Nominal 0 dB: 1 priming + 5 measured waveforms transmitted; RX8 `0/5`.
- Every measured attempt timed out before its first datagram: 0/16 datagrams,
  0/123,792 bytes, no socket overflow and no transport desynchronization.
- +3 dB cell: **not transmitted** because the nominal 5/5 gate failed.
- Paired linearity/headroom result: not measurable.

## What changes

- Nominal cell: original `matlab/TX_data` artifacts.
- Boosted cell: isolated `matlab/TX_data_DIAGNOSTIC_PLUS3DB` artifacts.
- Both the SSB acquisition waveform and TX7.2x grid are scaled by exactly
  `10^(3/20)` before int16 rounding.
- Generated peak is 23,143 instead of 16,384, leaving about 3.02 dB int16
  peak headroom and zero generated saturation.
- RF/PHY/order remain 5.25 GHz, BW_MODE_HIGH, QPSK, `n_re=145`,
  `code_rate=490/1024`, TX7.2x/RX8, direct-loopback order.

RX8 is PSS-gated and the current PL AGC is enabled. The saved RX8 power may
therefore be normalized; a non-3 dB RX8 delta without clipping is an AGC-
confounded result, not immediate proof of RF nonlinearity. Absolute RF output
power still requires a spectrum analyzer or power meter.

## Host-only commands

```bash
cd /home/lab609/HELIX_Project_My_Develope

python3 scripts/build_plus3db_waveform_diagnostic.py --check

experiments/campaigns/20260731/G10_5p25_plus3db_conducted_rx8_linearity_headroom_control.sh \
  --print-dry-run

experiments/campaigns/20260731/G10_5p25_plus3db_conducted_rx8_linearity_headroom_control.sh \
  --dry-run
```

## Required physical path before hardware access

Power down before rewiring. Disconnect both VERT2450 antennas from the active
HFB endpoints, then use:

```text
5-6G HFB_DAC_02
  -> SMA cable
  -> 20 dB inline attenuator
  -> SMA cable
  -> 5-6G SHFB_ADC_01
```

After power-up, observe `SD Driver initialized successfully`. Do not run the
live command unless the interface is MTU 9000, RFSoC routing uses `enp2s0`, and
the four 128 MiB socket-buffer settings are present.

## Operator environment template

Replace `G10-BOOT-ID` and the run note with the real observations.

```bash
export HELIX_CONDUCTED_PATH_CONFIRMED=YES
export HELIX_HFB_5TO6_PATH_CONFIRMED=YES
export HELIX_ANTENNAS_DISCONNECTED=YES
export HELIX_ATTENUATOR_DB=20
export HELIX_ATTENUATOR_ID=operator-confirmed-20dB-unlabeled
export HELIX_SD_INITIALIZATION=successful
export HELIX_BOOT_SESSION_ID=G10-BOOT-ID
export HELIX_NO_HARDWARE_CHANGE_BETWEEN_CELLS=YES
export HELIX_RUN_NOTE='HFB_DAC_02 -> SMA -> 20 dB -> SMA -> SHFB_ADC_01; antennas disconnected; cable and attenuator locked; power-cycle state recorded'
```

Review the zero-TX preflight command:

```bash
experiments/campaigns/20260731/G10_5p25_plus3db_conducted_rx8_linearity_headroom_control.sh \
  --print-preflight
```

After physical confirmation, execute zero-TX preflight:

```bash
experiments/campaigns/20260731/G10_5p25_plus3db_conducted_rx8_linearity_headroom_control.sh \
  --execute-preflight G10_5p25_plus3db_conducted_rx8_linearity_headroom_control
```

Review the two live commands:

```bash
experiments/campaigns/20260731/G10_5p25_plus3db_conducted_rx8_linearity_headroom_control.sh \
  --print-pair
```

Execute the bounded pair only after preflight passes:

```bash
experiments/campaigns/20260731/G10_5p25_plus3db_conducted_rx8_linearity_headroom_control.sh \
  --execute-pair G10_5p25_plus3db_conducted_rx8_linearity_headroom_control
```

The campaign stops if the nominal cell is not strict RX8 5/5. Otherwise it
runs the +3 dB cell, creates per-cell RX8 reports and a paired JSON/CSV/Markdown
comparison, then stops. It contains no OTA execution path.
