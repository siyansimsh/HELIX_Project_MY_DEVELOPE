# HELIX Experiment Runner

> **CARRIER POLICY — 2026-08-31:** All new HELIX live-RF experiments must use exact **4.900 GHz (4900 MHz)**. The live examples below for 2.4, 4.95, and 5.25 GHz are `HISTORICAL_ONLY` and must not be used for a new transmission. The exact-4900 profile is host-validated; after the full profile/artifact contract is checked, it permits only an explicitly authorized zero-waveform `--preflight-only` readback, while every live attempt is rejected. See [`../docs/HELIX_CARRIER_FREQUENCY_POLICY_20260831.md`](../docs/HELIX_CARRIER_FREQUENCY_POLICY_20260831.md). Do not substitute the existing 4950 MHz profile.

> **AUTHORIZATION MODEL — 2026-09-03:** Future live execution uses one approval per
> versioned bounded campaign, not one approval per command, packet, run or analysis
> step. See [`../docs/HELIX_SCOPE_PIVOT_DECISION_20260903.md` §4.4](../docs/HELIX_SCOPE_PIVOT_DECISION_20260903.md).
> Existing per-pilot/per-repeat wording and dated launchers below are preserved as
> historical evidence and do not define authorization for a new campaign. No live
> campaign is approved or executable by this notice.

This directory contains host-side experiment orchestration with strict
transport, waveform, RF-path, and result-integrity checks. It does not require
an FPGA or RFSoC firmware rebuild.

## 2026-07-18 conducted parameter campaigns

The canonical LDPC code-rate interface is now an exact fraction:

```bash
./build/experiment_runner --dry-run --code-rate 490/1024
```

`--rate` remains a deprecated compatibility alias. New experiment code and
manifests use `code_rate` / `code_rate_x1024`; `n_re=145` means 1,740 active
subcarriers (`n_re*12`).

Re-audit or check the complete n_re145 artifact inventory without hardware:

```bash
python3 experiments/build_waveform_catalog.py \
  --check experiments/waveform_catalog.json
python3 experiments/conducted_campaign.py --campaign joint-sweep
python3 experiments/conducted_campaign.py --campaign joint-sweep \
  --rx7-analyzer-self-test-report \
  results/host_validation_20260722/20260722_214542_807_split7_2x_analyzer_selftest/self_test_summary.json
python3 experiments/conducted_campaign.py --campaign code-rate
python3 experiments/conducted_campaign.py --campaign modulation
```

The seven-cell `joint-sweep` remains the requested analysis order, but the
current RX6 FPGA demapper is QPSK-only. P01 therefore remains the RX6 QPSK
reference. P02 has been redefined as a five-packet RX7.2x full-grid capture
followed by a manifest-pinned software decoder; each n_re145 grid packet is
97,440 bytes. P02 is released for one explicitly authorized pilot only when
the exact RX7.2x analyzer self-test report is supplied. Every later pilot is
released separately from the preceding audited result and explicit operator
authorization. P06 additionally requires a host-only P05 LDPC
iteration/LLR-sensitivity report that reproduces the canonical P05 result;
P07 requires an integrity-verified P06 strict-pass summary plus explicit
`--authorize-p07`; neither condition causes an automatic transmission. See
`docs/OTA_AND_SENSING_NEXT_PLAN_20260718.md` for the phase order, compatibility
matrix, decoder gate, output roots, and strict pass/fail rules.

The P02 gate accepts either the original five-packet strict pilot or a longer
strict run. A longer run must contain at least five packets, receive and
decode every requested packet, pass every CRC with BER zero, and have exactly
matching raw-grid and channel-product counts. This permits a 20/20 strict
full-run result to supersede the earlier pilot without weakening integrity
checks.

The P05 sensitivity gate accepts either all five packets or an explicitly
indexed four-packet normal-grid subset. It verifies the subset's canonical
CRC, wrong-bit and decoded-bit totals, requires an unweighted
10-iteration/scale-1 baseline, requires low/high LLR scales and both
unweighted/CSI-weighted modes, and rejects any report that found a strict
pass.

The wrapper passes `--expected-rx-bytes 97440`. A live run aborts before its
warm-up TX if the configured RX packet size differs. A dry-run records the
contract separately as `capture.expected_rx_bytes_per_packet=97440`, while
`capture.rx_bytes_per_packet=0` accurately states that no board was queried.
Audited one-off controls may use `--control-tag TAG`; the validated tag is
included in the unique result name and stored as `replicate_id`, without
changing the RF/PHY parameters.

RX7.2x data reception now validates the full UDP fragment shape with
`recvmsg(MSG_TRUNC)`. At the campaign MSS of 8,192 bytes, a 97,440-byte grid
must arrive as exactly 12 datagrams (`11*8192 + 7328`). Each measured packet
writes an atomic `transport/Packet_<index>_transport.json` with fragment
lengths, monotonic timestamps, cumulative offsets, source endpoint,
`SO_RCVBUF`, `SO_RXQ_OVFL`, and the explicitly pinned `enp2s0` counters
before/after/delta. A partial timeout or any shape/source/truncation/overflow
violation marks the socket desynchronized and aborts the run instead of
assembling a later fragment into the next packet.

`--warmup-packets` transmits before RX is enabled, so it is TX-side warmup
and must not be described as RX priming.
`--rx-visible-startup-packets N` is different: after RX is enabled, it
transmits and completely receives each declared startup packet, retains an
atomic `transport/Startup_discard_<index>_transport.json`, and deliberately
does not save its payload under `raw/`. A startup timeout or malformed
transport aborts before measured packet zero. The optional
`--rearm-before-startup-acquisition` flag applies one RX
disable/wait/enable/wait pulse before the first such packet and is invalid
when the startup count is zero.

For an opt-in measured-packet timing diagnostic,
`--rearm-rx-per-packet --rearm-before-first-packet` applies the same RX
disable/wait/enable/wait sequence before every measured packet, including
packet zero. The new first-packet flag is rejected unless per-packet rearm is
also enabled; existing runs retain their original behavior. Transport report
schema 3 identifies the packet role and payload persistence, and records
host-monotonic RX disable/enable command boundaries, TX and receive call
boundaries, the first datagram timestamp, and derived delays. These are host
command timestamps, not proof of the corresponding PL event.

Build and run the localhost transport regression without RFSoC hardware:

```bash
cmake -S . -B build -DBUILD_TESTING=ON
cmake --build build --target udp_transport_tests experiment_runner
ctest --test-dir build --output-on-failure
```

Run the analyzer regression without contacting hardware:

```bash
matlab -batch "addpath('matlab'); validate_split7_2x_analyzer"
```

The validator always creates a unique directory, copies rather than modifies
the preserved five-packet QPSK fixture, requires CRC 5/5 and BER 0, writes five
complex channel-estimation products, tests overwrite refusal, and constructs
the P02 16QAM/490 decoder configuration. A construction PASS is not P02 packet
decode evidence.

Run the P05 decoder sensitivity diagnostic without contacting hardware:

```bash
matlab -batch "addpath('matlab'); \
  analyze_split7_2x_ldpc_sensitivity('P05_RESULT_DIR')"
```

The diagnostic writes to a new timestamped analysis directory, verifies that
its unweighted 10-iteration/scale-1 baseline exactly reproduces the canonical
summary, then sweeps 5/10/25/50 LDPC iterations, five uniform LLR scales, and
unweighted versus CSI-weighted inputs. It never overwrites the capture or the
canonical decoder summary.

Inspect the redefined P02 low-level command without contacting the board:

```bash
python3 experiments/conducted_campaign.py --campaign joint-sweep \
  --cell 16QAM-n145-r490-TX7_2x --stage pilot --replicate 1 \
  --sequence-position 2 --initial-rx-settle-us 10000 \
  --rx7-analyzer-self-test-report \
  results/host_validation_20260722/20260722_214542_807_split7_2x_analyzer_selftest/self_test_summary.json
```

Omitting the self-test report withholds the runner command. Even with that
report, the wrapper is plan-only unless `--execute` and all physical/path
attestations are explicitly provided. The post-run command for P02 is:

```bash
matlab -batch "addpath('matlab'); analyze_runner_split7_2x('RESULT_DIR')"
```

For an already-analyzed RX7.2x capture, generate non-overwriting raw-grid,
CFR magnitude/phase, CPE, equalized-constellation and complex-CFR panels:

```bash
matlab -batch "addpath('matlab'); \
  plot_runner_split7_2x_diagnostics('RESULT_DIR')"
```

The plotter reads the canonical `summary.json`, frozen raw packets and
`Packet_<index>_channel.mat` products. It does not decode again or contact
hardware, and refuses to overwrite existing plot output by default.

### Automatic live-run provenance

The current `conducted_campaign.py` workflow no longer asks the operator to
invent a BOOT/session ID or a serial number for an unlabelled attenuator.  For
live conducted runs, omit `--boot-session-id`, `--attenuator-id`, and
`--operator-note`.  After `--fresh-boot-confirmed` and the fixed-path gate are
set, `experiment_runner` records a host-generated run identity and a canonical
descriptor such as `fixed_20dB_50ohm_operator_attested`.  The manifest also
records the source of each value, so the generated identity is not mistaken
for electrical proof of the power cycle or for a unique hardware serial.

The physical path remains a campaign contract and an operator safety check;
it is not a free-text field that must be retyped for every run.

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
  --rx-split 6 --tx-split 7.3 --mod QPSK --n-re 73 --code-rate 490/1024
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
  --rx-split 6 --tx-split 7.3 --mod QPSK --n-re 73 --code-rate 490/1024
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
| `1p8-mfb-diag` | +1800 MHz | -1800 MHz | 1 (odd) | MFB, 1-4 GHz |
| `2p4-mfb` | -2400 MHz | +2400 MHz | 2 (even) | MFB, 1-4 GHz |
| `4p9-hfb-4to5` | +4900 MHz | -4900 MHz | 1 (odd) | HFB, 4-5 GHz |
| `4p95-hfb-4to5` | +4950 MHz | -4950 MHz | 1 (odd) | HFB, 4-5 GHz |
| `5p25-hfb-5to6` | +5250 MHz | -5250 MHz | 1 (odd) | HFB, 5-6 GHz |
| `5p5-hfb` | +5500 MHz | -5500 MHz | 1 (odd) | HFB, 5-6 GHz |

The only current exact-4900 entry is QPSK, `n_re=145`, 490/1024,
TX7.2x/RX6 and BW_MODE_LOW. Its nominal 52.2 MHz grid is
4873.9–4926.1 MHz. This command validates the profile, MATLAB report,
artifact hashes, RFDC request/folding model, expected 48-bit NCO words and
manifest without opening an RFSoC connection:

```bash
./build/experiment_runner --dry-run --mode loopback \
  --name exact_4900_bw_low_rx6_host_check \
  --rf-profile 4p9-hfb-4to5 \
  --rf-environment conducted \
  --bandwidth low \
  --rx-split 6 --tx-split 7.2x \
  --mod QPSK --n-re 145 --code-rate 490/1024 \
  --packets 1 --expected-rx-bytes 2904 \
  --waveform-profile \
    experiments/waveform_profiles/4p9_qpsk_n145_r490_bw_low_tx7_2x_rx6.json \
  --waveform-profile-sha256 \
    ccb5784d4ee7580ca3e6b2cb63e31f5805ef83bdcf7429709d1af38d2b8feb59
```

This PASS is `PASS_HOST_ONLY`, not a conducted baseline or hardware
validation. The runner fail-closes every exact-4900 live-TX invocation;
only an explicitly authorized `--preflight-only` path can perform
zero-waveform register readback. Physical HFB-4TO5 port mapping,
active BOOT/RFDC readback, analog carrier and live-TX authorization remain
unresolved. BW_MODE_HIGH at `n_re=145` is rejected because its
4691.2–5108.8 MHz grid crosses the 5 GHz path boundary.

`4p95-hfb-4to5` is a preserved historical BW_MODE_LOW feasibility profile. With
`n_re=145`, SCS 30 kHz occupies a nominal 52.2 MHz
(4.9239-4.9761 GHz), while BW_MODE_HIGH is rejected because its
4.7412-5.1588 GHz grid crosses the HFB 4-5 GHz path boundary. Generic
BW_MODE_LOW selection remains fail-closed: loopback requires a
runner-allow-listed profile ID, its exact split/byte contract, and pinned
artifacts. The communication-endpoint profile is RX6:

```bash
./build/experiment_runner --dry-run --mode loopback \
  --name 4p95_bw_low_host_check \
  --rf-profile 4p95-hfb-4to5 \
  --rf-environment controlled-indoor-ota \
  --bandwidth low \
  --rx-split 6 --tx-split 7.2x \
  --mod QPSK --n-re 145 --code-rate 490/1024 \
  --packets 5 --expected-rx-bytes 2904 \
  --waveform-profile \
    experiments/waveform_profiles/4p95_qpsk_n145_r490_bw_low_tx7_2x_rx6.json
```

The first diagnostic profile is RX8. It is PSS/SSB-gated slot-aligned
time-domain output, not a free-running raw ADC capture. Its first diagnostic
contract deliberately rejects `--ce`, `--energy`, and `--cfo`:

```bash
./build/experiment_runner --dry-run --mode loopback \
  --name 4p95_bw_low_rx8_exact_profile_dry_run \
  --rf-profile 4p95-hfb-4to5 \
  --rf-environment controlled-indoor-ota \
  --bandwidth low \
  --rx-split 8 --tx-split 7.2x \
  --mod QPSK --n-re 145 --code-rate 490/1024 \
  --packets 1 --expected-rx-bytes 123792 \
  --waveform-profile \
    experiments/waveform_profiles/4p95_qpsk_n145_r490_bw_low_tx7_2x_rx8_diag.json \
  --waveform-profile-sha256 \
    6986ae1ddd66a67d180bd73a4634050f8d9bad9847787b25548235e0c598f419
```

Both commands are host-only. Before any later hardware action, power down and
route logical DAC0/ADC0 through the XM655 **HFB 4-5 GHz** DAC01/ADC01 baluns,
not the adjacent 5-6 GHz baluns. The next authorization gate is a separate
zero-waveform `--preflight-only`; a successful preflight does not authorize
any RX8 TX. See `docs/4P95_BW_LOW_OTA_FEASIBILITY_20260728.md` and
`docs/BW_MODE_LOW_SSB_CP_SLOT_FILTER_AUDIT_20260729.md`.

`5p25-hfb-5to6` has two independently recorded 5.25 GHz branches. The
historical BW-low branch remains preserved. The current F02 high-mode branch
uses the operator-directed VERT2450 deployment assumption of 4.9-5.9 GHz and
the normal high-mode catalog selector. With `n_re=145` it spans
5.0412-5.4588 GHz, inside the XM655 HFB 5-6 GHz path. This is not an
independent antenna-performance or regulatory claim. Hardware access for
either branch requires both `--rf-path-confirmed` and
`--hfb-5to6-path-confirmed`; the latter confirms the exact physical HFB 5-6
GHz DAC/ADC ports, not merely the requested NCO.

The preserved BW-low branch remains QPSK/490, `n_re=145`, TX7.2x/RX6, with
2,904 expected RX6 bytes. Review it without hardware:

```bash
./experiments/campaigns/20260729/F01_5p25_bw_low_qpsk490_tx7_2x_rx6.sh \
  --print-dry-run

./experiments/campaigns/20260729/F01_5p25_bw_low_qpsk490_tx7_2x_rx6.sh \
  --dry-run
```

Do not execute its preflight or pilot before completing the 2.4 GHz
prerequisites and obtaining separate authorization at each hardware gate. See
`docs/5P25_BW_LOW_OTA_PROFILE.md` and
`docs/OTA_CAMPAIGN_SEQUENCE_2P4_TO_5P25.md`.

The current 5.25 GHz/BW-high F02 operator launcher is:

```bash
./experiments/campaigns/20260730/F02_5p25_bw_high_qpsk490_tx7_2x_rx6.sh \
  --dry-run
```

It is host-only by default. See `docs/5P25_BW_HIGH_OTA_PROFILE.md`.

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
  --code-rate 490/1024 \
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
  --code-rate 490/1024 \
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
mixer update event. UART and any available RF instrumentation remain useful
observations, but the current indoor-lab campaign does not require a spectrum
analyzer as a software execution gate.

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
  --mod QPSK --n-re 145 --code-rate 490/1024 --require-all-packets
```

Sensing channel-estimation capture:

```bash
./build/experiment_runner --mode sensing-ce --packets 40000 --rx-split 6 --tx-split 7.2 --n-re 100 --code-rate 490/1024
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
