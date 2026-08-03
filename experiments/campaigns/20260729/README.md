# 2026-07-29 operator review card

## E01: 2.4 GHz QPSK/490 RX6 OTA rearm diagnostic

Status: **PROPOSED_NOT_AUTHORIZED**

This is the proposed next single hardware diagnostic. It keeps the preceding
2.4 GHz OTA recovery-anchor RF/PHY profile fixed and adds per-packet RX rearm.
It is intended to test the observed pattern in which packet 0 retained partial
correlation but packets 1-4 were near 50% BER.

The machine-readable declaration is
`E01_2p4_qpsk490_rx6_ota_rearm_profile.json`. The executable campaign is
`E01_2p4_qpsk490_rx6_ota_rearm.sh`.

### What stays fixed

- Controlled indoor LOS OTA; no inline attenuator.
- VERT2450 TX/RX, vertical polarization, facing each other.
- 2.4 GHz MFB, `BW_MODE_HIGH`.
- TX7.2x / RX6.
- `n_re=145`, meaning 1,740 active subcarriers.
- QPSK, LDPC `code_rate=490/1024`.
- One priming waveform, 10 ms initial RX settle, five measured packets.
- Expected RX6 payload: 2,904 bytes per packet.

### The only diagnostic change

- Enable `--rearm-rx-per-packet`.
- Apply `--rearm-before-first-packet`.
- Use `--rx-rearm-us 10000`.

### Review commands

Print the dry-run command without executing:

```bash
./experiments/campaigns/20260729/E01_2p4_qpsk490_rx6_ota_rearm.sh \
  --print-dry-run
```

Run host-only validation and create a dry-run manifest:

```bash
./experiments/campaigns/20260729/E01_2p4_qpsk490_rx6_ota_rearm.sh \
  --dry-run
```

Print the prospective live command with placeholders; this does not execute
the runner:

```bash
./experiments/campaigns/20260729/E01_2p4_qpsk490_rx6_ota_rearm.sh \
  --print-live
```

### Live form — documented, not authorized

Only after a separate review and authorization:

```bash
HELIX_RF_PATH_CONFIRMED=YES \
HELIX_SD_INITIALIZATION=successful \
HELIX_BOOT_SESSION_ID='operator_assigned_session_id' \
HELIX_RUN_NOTE='actual distance, height, polarization, orientation, environment, and power-cycle state' \
./experiments/campaigns/20260729/E01_2p4_qpsk490_rx6_ota_rearm.sh \
  --execute E01_2p4_qpsk490_rx6_ota_rearm
```

Set `HELIX_FRESH_BOOT_CONFIRMED=YES` only if a real board power cycle occurred.
The launcher refuses live execution when the campaign token or required
operator attestations are absent.

### Pass/fail and stop

- Transport PASS: 5/5, 2,904 bytes each, clean UDP/NIC diagnostics.
- Strict PHY PASS: CRC 5/5 and aggregate/per-packet BER 0.
- Always stop after this cell. The launcher does not start a repeat, full run,
  sweep, or 4.95 GHz experiment.

## E02: 2.4 GHz QPSK/490 RX6 OTA startup-discard diagnostic

Status: **HOST_VALIDATED_NOT_AUTHORIZED**

E02 keeps the E01 RF/PHY profile and per-packet rearm behavior, but moves the
first rearm to a new RX-visible startup acquisition. The runner must receive
one complete 2,904-byte RX6 packet and then deliberately discard its payload
before measured `Packet_0` begins. It saves the startup packet's transport and
timing evidence as `transport/Startup_discard_0_transport.json`; it does not
write a startup payload under `raw/`.

The exact sequence is:

1. Transmit one pre-RX priming waveform.
2. Enable RX and wait 10 ms.
3. Disable/re-enable RX with 10 ms on each side.
4. Transmit, completely receive, and discard one RX-visible startup packet.
5. Start measured `Packet_0` without another rearm.
6. Rearm before measured packets 1-4, as in E01.

If the startup acquisition is incomplete, the runner stops before measured
packet 0. The maximum live-TX count is therefore seven waveforms: one pre-RX
priming, one received/discarded startup packet, and five measured packets.

Machine-readable declaration:
`E02_2p4_qpsk490_rx6_ota_startup_discard_profile.json`.
Operator-facing launcher:
`E02_2p4_qpsk490_rx6_ota_startup_discard.sh`.

### Review commands

Print the dry-run command without executing:

```bash
./experiments/campaigns/20260729/E02_2p4_qpsk490_rx6_ota_startup_discard.sh \
  --print-dry-run
```

Run host-only validation and create a dry-run manifest:

```bash
./experiments/campaigns/20260729/E02_2p4_qpsk490_rx6_ota_startup_discard.sh \
  --dry-run
```

Print the prospective live command only:

```bash
./experiments/campaigns/20260729/E02_2p4_qpsk490_rx6_ota_startup_discard.sh \
  --print-live
```

### Live form — documented, not authorized

```bash
HELIX_RF_PATH_CONFIRMED=YES \
HELIX_SD_INITIALIZATION=successful \
HELIX_BOOT_SESSION_ID='operator_assigned_session_id' \
HELIX_RUN_NOTE='actual distance, height, polarization, orientation, environment, and power-cycle state' \
./experiments/campaigns/20260729/E02_2p4_qpsk490_rx6_ota_startup_discard.sh \
  --execute E02_2p4_qpsk490_rx6_ota_startup_discard
```

Set `HELIX_FRESH_BOOT_CONFIRMED=YES` only after a real power cycle. This
command remains review-only until the operator separately authorizes live TX.
E02 always stops after its startup gate and five measured packets.

## E03: 2.4 GHz QPSK/490 symmetric RX7.2x grid control

Status: **HOST_VALIDATED_NOT_AUTHORIZED**

E03 is paired with E02 and changes the receive split from RX6 to RX7.2x. The
RF, waveform and timing controls remain fixed. Each RX7.2x grid is 97,440
bytes: 1,740 active subcarriers × 14 OFDM symbols × complex int16. With the
8,192-byte receive MSS, each complete grid must contain exactly 12 datagrams
(`11×8192 + 7328`).

The E02 sequence is retained:

1. One pre-RX priming waveform.
2. RX enable and 10 ms settle.
3. One 10 ms/10 ms RX rearm.
4. Receive and discard one complete 97,440-byte startup grid.
5. Start measured grid 0 without another rearm.
6. Rearm before measured grids 1-4.

The startup transport JSON is retained, but its grid payload is not written
under `raw/`. An incomplete startup grid aborts before measured grid 0.

Machine-readable declaration:
`E03_2p4_qpsk490_rx7_2x_ota_grid_control_profile.json`.
Operator-facing launcher:
`E03_2p4_qpsk490_rx7_2x_ota_grid_control.sh`.

### Review commands

```bash
./experiments/campaigns/20260729/E03_2p4_qpsk490_rx7_2x_ota_grid_control.sh \
  --print-dry-run

./experiments/campaigns/20260729/E03_2p4_qpsk490_rx7_2x_ota_grid_control.sh \
  --dry-run

./experiments/campaigns/20260729/E03_2p4_qpsk490_rx7_2x_ota_grid_control.sh \
  --print-live
```

### Post-run host-only analysis

The canonical analyzer writes BER/CRC, SNR*, CPE, equalized symbols and one
complex CFR/channel product per received grid:

```bash
matlab -batch "addpath('matlab'); analyze_runner_split7_2x('RESULT_DIR')"
```

The separate plotter reads those frozen products and produces raw-grid,
CFR-magnitude/phase, CPE, constellation and complex-CFR panels without
modifying the canonical analyzer or its outputs:

```bash
matlab -batch "addpath('matlab'); plot_runner_split7_2x_diagnostics('RESULT_DIR')"
```

SNR* is a DM-RS noise-derived value under the unit-signal assumption, not
calibrated RF SNR. A single frequency-domain grid does not provide an
independent CFO estimate.

### Live form — documented, not authorized

```bash
HELIX_RF_PATH_CONFIRMED=YES \
HELIX_SD_INITIALIZATION=successful \
HELIX_BOOT_SESSION_ID='operator_assigned_session_id' \
HELIX_RUN_NOTE='actual distance, height, polarization, orientation, environment, and power-cycle state' \
./experiments/campaigns/20260729/E03_2p4_qpsk490_rx7_2x_ota_grid_control.sh \
  --execute E03_2p4_qpsk490_rx7_2x_ota_grid_control
```

The launcher always stops after the startup gate and five measured grids.

## E03R1: one exact E03 grid repeat

Status: **HOST_VALIDATED_NOT_AUTHORIZED**

E03R1 is a single recurrence check motivated by the frozen E03 Packet 1
transition audit. Packet 1 was already abnormal at zero-based symbol 0 and
DM-RS symbol 2; its strongest joint raw-power/CPE transition entered
zero-based symbol 6. E03R1 intentionally changes no RF, PHY, waveform,
startup-discard, settle, or per-packet rearm parameter.

Machine-readable declaration:
`E03R1_2p4_qpsk490_rx7_2x_ota_grid_exact_repeat_profile.json`.
Operator-facing launcher:
`E03R1_2p4_qpsk490_rx7_2x_ota_grid_exact_repeat.sh`.

### Review commands

```bash
./experiments/campaigns/20260729/E03R1_2p4_qpsk490_rx7_2x_ota_grid_exact_repeat.sh \
  --print-dry-run

./experiments/campaigns/20260729/E03R1_2p4_qpsk490_rx7_2x_ota_grid_exact_repeat.sh \
  --dry-run

./experiments/campaigns/20260729/E03R1_2p4_qpsk490_rx7_2x_ota_grid_exact_repeat.sh \
  --print-live
```

### Live form — documented, not authorized

```bash
HELIX_RF_PATH_CONFIRMED=YES \
HELIX_SD_INITIALIZATION=successful \
HELIX_BOOT_SESSION_ID='operator_assigned_session_id' \
HELIX_RUN_NOTE='actual geometry, environment, E03 comparison, nearby personnel state, and power-cycle state' \
./experiments/campaigns/20260729/E03R1_2p4_qpsk490_rx7_2x_ota_grid_exact_repeat.sh \
  --execute E03R1_2p4_qpsk490_rx7_2x_ota_grid_exact_repeat
```

The operator must explicitly record whether E03R1 uses the same boot session
and physical geometry as E03. The launcher always stops after one startup
gate and five measured grids. It never starts a second repeat or another
campaign cell.

## E04: two sacrificial acquisitions plus measured-Packet-0 rearm

Status: **HOST_VALIDATED_NOT_AUTHORIZED**

E04 is a controlled timing delta derived from the frozen E03R1 retry. In that
capture, measured Packet 0 was transport-complete but its first UDP datagram
arrived 62.139954 ms after TX and its BER was 49.9209449%. Packet 1 returned
to normal transport timing but retained 9.7702753% BER. Packets 2-4 were
CRC PASS with BER 0.

E04 keeps RF, PHY, waveform, geometry requirements, 10 ms timing and the five
measured grids fixed. It changes only:

1. RX-visible startup receive-and-discard acquisitions from one to two.
2. An explicit 10 ms/10 ms RX rearm before measured Packet 0.

The exact sequence is:

1. One pre-RX priming waveform.
2. RX enable and 10 ms settle.
3. One RX rearm before startup acquisition 0.
4. Receive and discard complete startup grids 0 and 1.
5. Explicitly rearm RX before measured grid 0.
6. Rearm RX before measured grids 1-4.

Each startup grid must be exactly 97,440 bytes in 12 datagrams. Either startup
failure aborts before measured grid 0. The maximum live count is therefore
eight waveforms: one priming, two sacrificial and five measured.

Machine-readable declaration:
`E04_2p4_qpsk490_rx7_2x_ota_two_startup_rearm0_profile.json`.
Operator-facing launcher:
`E04_2p4_qpsk490_rx7_2x_ota_two_startup_rearm0.sh`.

### Review commands

```bash
./experiments/campaigns/20260729/E04_2p4_qpsk490_rx7_2x_ota_two_startup_rearm0.sh \
  --print-dry-run

./experiments/campaigns/20260729/E04_2p4_qpsk490_rx7_2x_ota_two_startup_rearm0.sh \
  --dry-run

./experiments/campaigns/20260729/E04_2p4_qpsk490_rx7_2x_ota_two_startup_rearm0.sh \
  --print-live
```

### Live form — documented, not authorized

```bash
HELIX_RF_PATH_CONFIRMED=YES \
HELIX_SD_INITIALIZATION=successful \
HELIX_BOOT_SESSION_ID='operator_assigned_session_id' \
HELIX_RUN_NOTE='actual geometry, environment, E03R1 comparison, nearby personnel state, and power-cycle state' \
./experiments/campaigns/20260729/E04_2p4_qpsk490_rx7_2x_ota_two_startup_rearm0.sh \
  --execute E04_2p4_qpsk490_rx7_2x_ota_two_startup_rearm0
```

This live form remains review-only until the operator gives a separate,
explicit E04 TX authorization. E04 always stops after its two startup gates
and five measured grids; it never retries or starts another cell.

## F01: 5.25 GHz BW-low QPSK/490 RX6 OTA baseline

Status: **HOST_VALIDATED_NOT_AUTHORIZED**

F01 is a future campaign after the 2.4 GHz baseline and allowed 2.4 GHz
comparisons. It uses the VERT2450 5.15-5.35 GHz operating band and the XM655
HFB 5-6 GHz physical path:

```text
carrier            5250 MHz
bandwidth/SCS      BW_MODE_LOW / 30 kHz
grid               1740 active subcarriers, 52.2 MHz
nominal edges      5223.9-5276.1 MHz
TX/RX              TX7.2x / RX6
modulation/rate    QPSK / 490/1024
expected RX6       2904 bytes
timing              1 priming, continuous RX, 5 measured
```

Machine-readable declaration:
`F01_5p25_bw_low_qpsk490_tx7_2x_rx6_profile.json`.
Operator-facing launcher:
`F01_5p25_bw_low_qpsk490_tx7_2x_rx6.sh`.

Host-only review:

```bash
./experiments/campaigns/20260729/F01_5p25_bw_low_qpsk490_tx7_2x_rx6.sh \
  --print-dry-run

./experiments/campaigns/20260729/F01_5p25_bw_low_qpsk490_tx7_2x_rx6.sh \
  --dry-run

./experiments/campaigns/20260729/F01_5p25_bw_low_qpsk490_tx7_2x_rx6.sh \
  --print-preflight

./experiments/campaigns/20260729/F01_5p25_bw_low_qpsk490_tx7_2x_rx6.sh \
  --print-pilot
```

The print modes do not connect to RFSoC. A future zero-TX preflight requires
the exact HFB 5-6 GHz physical ports plus a separate operator authorization.
After RFDC readback it briefly asserts RX enable without a streamer or loaded
waveform, then returns RX to disabled fail-safe state. The five-packet pilot
requires another authorization after preflight PASS. Neither action is
authorized by this document, and the launcher never chains preflight, pilot,
repeat, parameter sweep, MP4, or sensing.
