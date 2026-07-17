# HELIX Experiment Runner

This directory contains host-side experiment orchestration with strict
transport, waveform, RF-path, and result-integrity checks. It does not require
an FPGA or RFSoC firmware rebuild.

Build:

```bash
cmake --build build --target experiment_runner
```

Dry-run manifest check without RFSoC hardware:

```bash
./build/experiment_runner --dry-run --mode loopback --name loopback_manifest_check
```

Hardware/control-plane preflight without loading SSB data or transmitting a
waveform:

```bash
./build/experiment_runner --mode loopback --preflight-only \
  --name directrf_2p4_no_tx_preflight --rf-profile 2p4-mfb \
  --rx-split 6 --tx-split 7.3 --mod QPSK --n-re 73 --rate 490/1024
```

This still programs the requested radio/RFDC profile and reads it back, but it
leaves RX disabled and records zero transmitted waveforms. It therefore does
not require the RF-path confirmation flags used for an actual loopback.

For an update/settling diagnostic, the same idempotent Nyquist-then-NCO
sequence can be repeated while RX is disabled:

```bash
./build/experiment_runner --mode loopback --preflight-only \
  --name directrf_2p4_double_program_no_tx --rf-profile 2p4-mfb \
  --rfdc-program-passes 2 --rfdc-settle-ms 100 \
  --rx-split 6 --tx-split 7.3 --mod QPSK --n-re 73 --rate 490/1024
```

The pass count and delay are recorded in the manifest. Repeating a pass is a
diagnostic, not proof that the firmware's unchecked RFdc API calls succeeded.

## Controlled 2.4 GHz attenuation/programming A/B/C

Use `run_directrf_2p4_ab.sh` for the controlled comparison; do not copy the
generic `n_re=145` example below. The protocol is locked to RX6/TX7.3, QPSK,
`n_re=73`, rate `490/1024`, five requested waveforms, no warm-up, no RX re-arm,
unfragmented radio TX, fail-closed RFDC readback, and 100 ms after every
Nyquist/NCO programming stage.

Build the runner once before the series, then inspect the three plans without
touching the network or board. Once the first cell has run, do **not** rebuild
the runner or regenerate/edit the waveform/reference files: the wrapper pins
their SHA-256 values to the first A trial and fails before hardware access if
they drift.

```bash
cmake --build build --target experiment_runner
experiments/run_directrf_2p4_ab.sh --cell A --replicate 1 --sequence-position 1
experiments/run_directrf_2p4_ab.sh --cell B --replicate 1 --sequence-position 2
experiments/run_directrf_2p4_ab.sh --cell C --replicate 1 --sequence-position 3
experiments/run_directrf_2p4_ab.sh --cell A --replicate 1 \
  --sequence-position 1 --host-check-only
```

The fixed cell mapping is:

| Cell | Physical attenuator | RFDC passes | Wait after each Nyquist/NCO stage |
|---|---:|---:|---:|
| A | 20 dB | 1 | 100 ms |
| B | 20 dB | 2 | 100 ms |
| C | 30 dB | 2 | 100 ms |

For a live Cell A, first install/inspect the 20 dB attenuator with power off,
power-cycle the board, wait for the UART FSBL/RFDC/GPIO/SD-ready messages, and
do not run a separate RFDC preflight. Then provide every explicit attestation:

```bash
experiments/run_directrf_2p4_ab.sh \
  --cell A --replicate 1 --sequence-position 1 \
  --execute \
  --boot-session-id 20260717_A_rep1_boot1 \
  --attenuator-id lab_20dB_unit \
  --confirm-attenuation-db 20 \
  --confirm-fresh-boot \
  --confirm-no-test-since-boot \
  --confirm-mfb-conducted-path \
  --confirm-directrf-boot \
  --operator-note "UART ready; first command after power cycle"
```

Before RF transmission the wrapper performs host-only checks: the selected
interface must have a non-board `192.168.5.x/24` address, MTU 9000, carrier,
10 Gb/s full duplex, the correct route/source IP, and at least 32 MiB for all
four core socket-buffer settings. It does not ping or issue a control command
to the RFSoC. It serializes clients with `flock`, hashes the runner, SSB, TX
waveform, and MATLAB reference, and records these fingerprints with the boot,
attenuator, replicate, and execution-order assertions. The post-run
`metadata/ab_validation.json` embeds the validated host-network snapshot.

The runner also enforces the versioned
`directrf-2p4-attenuation-programming-v1` contract. A cell/attenuation mismatch,
wrong PHY or packet count, warm-up, RX re-arm, preflight, fragmented TX, or
`--allow-unverified-rfdc` is rejected before hardware access. New manifests use
schema 4 and place the structured attestations under `control`.

Runner exit code 2 is a valid `partial`/`no_packets` RF observation after a
manifest is written; it is not converted to a configuration failure. The
post-run validator checks the manifest and packet-file accounting, then MATLAB
must still establish CRC/BER:

```matlab
addpath('matlab');
analyze_runner_split6('results/<cell-result-dir>');
summarize_directrf_ab({ ...
    'results/<A-result-dir>', ...
    'results/<B-result-dir>', ...
    'results/<C-result-dir>'}, ...
    'results/<abc-summary-dir>');
```

At any point, inspect the manifests and obtain the next pre-declared hardware
position without contacting the board:

```bash
experiments/directrf_2p4_ab_status.pl
```

The status tool reads only controlled-series manifests, validation sidecars,
and CRC/BER summaries. It rejects duplicate or out-of-schedule positions and
reports whether the conditional 12-trial repeat branch has been triggered.

The consolidated report is descriptive. In particular, A has 200 ms of total
programmed stage waits while B/C have 400 ms, so A/B compares the complete
single-pass versus repeated-programming sequence; it does not isolate a pure
pass-count causal effect. B/C holds that sequence fixed and compares the
operator-asserted 20/30 dB attenuation. Packets within one boot are technical
repetitions, not independent boot replicates.

The pre-declared initial order is A/B/C. If any initial cell is unstable, run
three additional fresh-boot blocks for every cell in B/C/A, C/A/B, then A/B/C
order. Do not selectively repeat only the weakest-looking cell. The wrapper
and post-run validator reject any cell/replicate/global-position combination
outside this table:

| Replicate | Required order | Global positions |
|---:|---|---|
| 1 | A, B, C | 1, 2, 3 |
| 2 | B, C, A | 4, 5, 6 |
| 3 | C, A, B | 7, 8, 9 |
| 4 | A, B, C | 10, 11, 12 |

The first controlled A trial established the series baseline as
`enp2s0=192.168.5.1/24`, four 128-MiB core socket buffers, CPU governor
`powersave`, and attenuator identifier
`20dB_inline_attenuator_unserialized`. C1 subsequently established the 30-dB
identifier as `30dB_inline_attenuator_unserialized`. Those observed host
conditions and per-attenuation identifiers are held fixed rather than silently
"improved" mid-series. Before every live run, the status tool also rejects a
duplicate position, out-of-order cell, or reused boot-session ID. A new
hardware position is also blocked until every earlier result has a completed
`analysis/split6/summary.json`, so CRC/BER evidence cannot silently lag behind
the physical sequence. A new performance-governor series would require
restarting from A.

## Direct-RF carrier profiles

The runner keeps the RFDC converter channel fixed at DAC tile/block `(0,0)`
and ADC tile/block `(2,0)`, but can select the carrier, Nyquist parity, and
matching XM655 balun path as one validated profile:

| `--rf-profile` | DAC NCO | ADC NCO | Nyquist API value | XM655 path |
|---|---:|---:|---:|---|
| `400-lfb` | +400 MHz | -400 MHz | 1 (odd) | LFB, 10 MHz-1 GHz |
| `1p8-mfb-diag` | +1800 MHz | -1800 MHz | 1 (odd) | MFB, 1.6-3.1 GHz |
| `2p4-mfb` | -2400 MHz | +2400 MHz | 2 (even) | MFB, 1.6-3.1 GHz |
| `5p5-hfb` | +5500 MHz | -5500 MHz | 1 (odd) | HFB, 5-6 GHz |

`1p8-mfb-diag` is a narrow, Zone-1 diagnostic profile for separating an MFB
physical-path problem from Zone-2 behavior. Use it with an `n_re` whose full
grid remains above the 1.6 GHz MFB lower edge and below `Fs/2`; `n_re=73` is the
validated probe setting.

Validate the 2.4 GHz configuration and waveform files without touching the
board:

```bash
./build/experiment_runner \
  --dry-run \
  --mode loopback \
  --name directrf_2p4_preflight \
  --rf-profile 2p4-mfb \
  --rx-split 6 \
  --tx-split 7.3 \
  --mod QPSK \
  --n-re 145 \
  --rate 490/1024 \
  --packets 1
```

For the first 2.4 GHz hardware test, route the same DAC/ADC differential
converter pairs through matching MFB baluns, connect the MFB single-ended
ports through the 20-30 dB attenuated conducted path, and then run:

```bash
./build/experiment_runner \
  --mode loopback \
  --name directrf_2p4_conducted \
  --rf-profile 2p4-mfb \
  --rf-path-confirmed \
  --rf-environment conducted \
  --attenuation-db 20 \
  --rx-split 6 \
  --tx-split 7.3 \
  --mod QPSK \
  --n-re 145 \
  --rate 490/1024 \
  --packets 1 \
  --require-all-packets
```

`--rf-path-confirmed` and `--rf-environment` are required for every hardware
loopback run, including the 400 MHz baseline. A conducted run also requires a recorded attenuation of at
least 20 dB. These options are explicit assertions that the baluns and RF path
are ready; they are not electrical checks performed by software. The current firmware
sends RFDC Nyquist/NCO commands without a semantic API ACK. The runner therefore
reads the RFDC programming registers twice and fails before TX unless the
tile sentinel, DAC datapath/mixer mode, ADC mixer mode and paired-block state,
Nyquist bits, calibration mode, NCO update-event sources, and 48-bit NCO words
for the DAC plus both physical halves of the high-speed ADC are stable and
match the selected profile. `--allow-unverified-rfdc` is a diagnostic-only
override. Raw register verification still cannot prove analog RF output or the
mixer update event, so verify the first run using UART and preferably a spectrum
analyzer.

For `2p4-mfb`, the runner follows AMD PG269 NCO frequency conversion guidance:
an even-zone up-conversion uses a negative absolute NCO request and an even-zone
down-conversion uses a positive request. This preserves spectrum orientation.
The first live test using the odd-zone-style DAC `+Fc` / ADC `-Fc` requests
produced no packet even though raw register readback passed; that failed run is
preserved as an experiment artifact rather than treated as a configuration
success.

`--packets 1` now transmits exactly one waveform by default. The legacy
`loopback_test.cpp` sent one hidden warm-up waveform before enabling RX. If a
specific experiment needs that behavior, request and record it explicitly with
`--warmup-packets 1`; the manifest records both warm-up count and actual
transmitted waveform count.

If a multi-packet run receives only the first packet, test the PL receive-chain
one-shot hypothesis with `--rearm-rx-per-packet --rx-rearm-us 100`. This pulses
the existing firmware RX reset/enable path only between requested packets; it
does not reset RFDC tiles. The setting is recorded in the manifest and remains
off by default so the legacy continuous-RX timing is preserved.

Changing carrier profile does not require changing the functional split,
modulation, `n_re`, or code rate. Once the 2.4 GHz baseline succeeds, those PHY
parameters can be changed independently, provided the matching waveform file
exists under `matlab/TX_data`.

Loopback capture with hardware:

```bash
./build/experiment_runner --mode loopback --name directrf_400_conducted \
  --rf-profile 400-lfb --rf-path-confirmed --rf-environment conducted \
  --attenuation-db 20 --packets 5 --rx-split 6 --tx-split 7.3 \
  --mod QPSK --n-re 145 --rate 490/1024 --require-all-packets
```

Sensing channel-estimation capture:

```bash
./build/experiment_runner --mode sensing-ce --packets 40000 --rx-split 6 --tx-split 7.2 --n-re 100 --rate 490/1024
```

Each run creates `results/<timestamp>_<name>/` with raw packet files,
`run.log`, and a `manifest.json` describing the exact parameters and git state.
The result directory name also includes center frequency and TX/RX splits, and
the runner adds a numeric suffix instead of reusing an existing directory.

Normal Direct-RF TX accepts only split 7.3, 7.2, 7.2x, or 8. TX split 6 and
standalone accelerator paths are rejected before hardware access. All loopback
waveform paths are also checked for a real, non-empty file before connecting to
the RFSoC.

By default, `no_packets` and `partial` are recorded RF outcomes and return exit
code 0. Add `--require-all-packets` for automated sweeps; after writing the
manifest, an incomplete capture then returns exit code 2. Configuration,
transport, or file errors return exit code 1 and also produce a failure
manifest whenever a result directory has already been created.
