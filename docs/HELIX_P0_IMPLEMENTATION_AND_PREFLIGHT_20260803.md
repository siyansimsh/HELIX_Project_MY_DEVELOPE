# HELIX P0 implementation and zero-TX preflight report — 2026-08-03

> **Superseded for future execution on 2026-08-04.** The operator corrected
> the XM655 MFB port range to 1–4 GHz and identified the P0 endpoints as
> `MFB_DAC_01` and `MFB_ADC_01`. The hashes and live command in this dated
> report are historical and must not be executed. See
> `docs/HELIX_P0_PORT_MAPPING_CORRECTION_20260804.md`.

## Stop-point status

The frozen P0 implementation has reached its authorized stop point:

```text
protocol/fixture                         PASS
canonical TX7.2x bit-exact gate          PASS
historical RX6 decode gate               PASS
existing runner sequence mode            PASS
build/minimal tests                       PASS
dry-run                                   PASS
zero-TX preflight                         PASS
RF transmissions performed in this work  0
```

No P0 live transmission has been executed. P0 communication strict PASS therefore
remains pending a separate live authorization.

## Immutable pins

| Item | SHA-256 |
| --- | --- |
| P0 profile | `45f6d78ed1b4fa306bba4638477a24c2dd6732a8dd03748aa757f4d5b72c5224` |
| Sequence manifest | `506c655bf41378b045ba800ba024b3fec880181dde9c00f6f10b58d71d029a3d` |
| Runner executable | `de4d6d2af6f63479439f707acb902048f0a0af17814637f50d25e439d1c59c2f` |
| Local pinned BOOT artifact | `0da7ec420dbfca589da2d805291a90c3e810484370ade65ecd96015a1112793c` |
| Deterministic fixture | `777e94044835cc9148f782c06ff64ba9cdaa95f0d3b6252b70db02e45b04aa7c` |
| Canonical TX gate report | `7471eb124970eba1bf387a8f64eac36050c99e170e51ad01605e214ed0b04186` |
| Historical RX6 gate report | `fd3f01e152c56d730b0322306ea886e2f145fd741eeb2305c9a838ea8ee078fc` |

The local BOOT hash verifies the pinned repository artifact. It does not
electrically prove the active SD-card image; active-boot identity remains an
operator assertion recorded by the live campaign.

## Gate evidence

### Protocol and fixture

- Protocol: `HLXAPPV1`; priming: `HLXPRMV1`.
- Header/TB/payload sizes: 64/2688/2624 bytes.
- CRC-32/ISO-HDLC check vector passed.
- Fixture size 11,875 bytes, five chunks `[2624, 2624, 2624, 2624, 1379]`.
- Priming fields, CRCs and classification-before-data-invariants passed.
- LAST, cross-chunk, exact-duplicate and duplicate-conflict checks passed.
- Quantization rounding/saturation checks passed.
- Sanitized isolated anti-copy assembly recovered the fixture exact SHA.
- Live decoded-output gate classifies priming before data invariants, excludes
  priming from `decoded_valid_TBs`, and hard-fails attempt/chunk mismatch.
- Priming NR-CRC failure remains diagnostic-only after complete transport;
  all five measured packets remain strict.
- Atomic success and failure behavior passed.
- Evidence: `results/p0_host_validation_20260803/20260803_2308_protocol_fixture/`.

### Canonical TX7.2x bit-exact gate

All checks are true:

- LDPC coded bits: 43,734 exact.
- PDSCH symbols: 21,867 exact.
- SSB, DM-RS, PTRS and fixed RE exact.
- Grid: `1740 x 14` exact.
- TX7.2x output: 48,720 int16 values, 97,440 bytes.
- Frozen quantization, packing and edge behavior exact.
- MATLAB prepare batch processes: exactly one.
- Six TB hashes and six waveform hashes are all unique.
- Evidence: `results/p0_host_validation_20260803/20260803_2320_sequence_prepare/`.

### Historical RX6 decode gate

All checks are true:

- Capture size: 2,904 bytes.
- LDPC dimensions: `K=7744`, three code blocks.
- Code-block CRC errors: `[0, 0, 0]`.
- NR transport-block CRC remainder: 0.
- Recovered 21,504 bits / 2,688 bytes.
- Canonical TB SHA and byte-for-byte comparison passed.
- MATLAB decode batch processes: exactly one.
- Evidence: `results/p0_host_validation_20260803/20260803_2330_historical_rx6_gate/`.

## Build and minimal tests

```text
cmake -S . -B build -DBUILD_TESTING=ON                     PASS
cmake --build build --target experiment_runner udp_transport_tests -j2  PASS
udp_transport_tests                                        PASS
helix_p0_protocol_tests                                    PASS
experiment_runner_p0_sequence_tests                        PASS (11/11)
git diff --check                                           PASS
```

The runner test covers the valid atomic 1+5 dry-run, pair-required CLI,
sequence/legacy mutual exclusion, hash/size/path rejection, unique waveform
hashes, capture naming, transport fail-stop, no-clobber and legacy runner
regression. It also injects an actual dry-run partial transport and a failure
after the partial-to-final rename; both recover as `.partial/FAILED.json` with
no success manifest and zero transmissions.

## Final dry-run

Evidence directory:

```text
results/p0_host_validation_20260803/
20260803_233353_p0_final_integrated_dry_run_v2_rf2400_rxSPLIT6_txSPLIT7_2x/
```

- Atomic final directory and `SUCCESS.json`: present.
- Planned priming/measured: 1/5.
- Planned names: `Priming.bin`, `Packet_0.bin` through `Packet_4.bin`.
- Receive manifest separates priming from measured indices.
- Capture files created: none.
- `transmitted_waveforms=0`.

An intentional bad runner-pin test remains in a `.partial` directory with only
`FAILED.json`, no success manifest and zero transmissions. This is evidence of
the fail-closed atomic contract.

## Zero-TX preflight

Successful evidence directory:

```text
results/p0_host_validation_20260803/
20260803_233408_p0_zero_tx_preflight_final_v2_rf2400_rxSPLIT6_txSPLIT7_2x/
```

Passed checks:

- `enp2s0` MTU 9000; route is `192.168.5.1 -> 192.168.5.128`.
- rmem/wmem defaults and maxima: 134,217,728 bytes.
- Probe socket receive buffer: 134,217,728 bytes.
- Stale HELIX UDP receive queue: 0 bytes; no socket was bound or drained.
- Connected to RFSoC platform version 1.0.
- RFDC DAC/ADC/paired-ADC NCO and calibration/event raw readbacks passed.
- All 28 pinned PL acquisition/streaming registers passed.
- TX7.2x/RX6, 2.4 GHz MFB, QPSK, n_re=145, rate 490/1024 and BW high were
  represented by the pinned profile and readback contract.
- RX6 output-size readback: 2,904 bytes.
- RX enable control asserted once and returned to disabled fail-safe state.
- No streamer started, no SSB loaded, no waveform loaded, no packet attempted.
- Capture files created: none.
- `transmitted_waveforms=0` in `SUCCESS.json` and `manifest.json`.

The earlier link-down attempt is preserved in
`20260803_231442_p0_zero_tx_preflight_...partial/FAILED.json`; it stopped at
the MTU/network gate before hardware access, wrote no success manifest and
recorded `transmitted_waveforms=0`.

## Implementation files

- `experiments/p0/p0_profile.json`
- `scripts/helix_p0_protocol.py`
- `scripts/helix_p0_host_gates.py`
- `matlab/p0_prepare_sequence.m`
- `matlab/p0_decode_rx6_batch.m`
- `matlab/p0_historical_rx6_gate.m`
- `matlab/p0_sha256_file.m`
- `experiments/experiment_runner.cpp`
- `tests/helix_p0_protocol_tests.py`
- `tests/experiment_runner_p0_sequence_tests.py`
- `CMakeLists.txt`

Existing historical results and unrelated dirty-worktree files were preserved.
No RTL, Vivado design, firmware, bitstream or BOOT.BIN was modified.

## Planned live output

```text
results/p0_live_conducted_20260803/
<timestamp>_p0_conducted_live_r1_rf2400_rxSPLIT6_txSPLIT7_2x/
```

On success the raw captures will be exactly:

```text
raw/Priming.bin
raw/Packet_0.bin
raw/Packet_1.bin
raw/Packet_2.bin
raw/Packet_3.bin
raw/Packet_4.bin
```

## Live command — deliver only, do not run yet

Replace `REPLACE_BOOT_SESSION_ID` and `REPLACE_ATTENUATOR_ID` with truthful
operator-visible values after a fresh boot and physical 20 dB conducted-path
inspection. A separate RF-transmission authorization is still required.

```bash
build/experiment_runner \
  --mode loopback \
  --name p0_conducted_live_r1 \
  --result-root results/p0_live_conducted_20260803 \
  --ip 192.168.5.128 \
  --network-interface enp2s0 \
  --rf-profile 2p4-mfb \
  --rf-path-confirmed \
  --rf-environment conducted \
  --attenuation-db 20 \
  --fresh-boot-confirmed \
  --boot-session-id REPLACE_BOOT_SESSION_ID \
  --attenuator-id REPLACE_ATTENUATOR_ID \
  --replicate-id P0_R1 \
  --sequence-position 1 \
  --run-note p0_frozen_protocol_1priming_5measured_conducted20db \
  --rx-split 6 \
  --tx-split 7.2x \
  --mod QPSK \
  --n-re 145 \
  --code-rate 490/1024 \
  --bandwidth high \
  --packets 5 \
  --warmup-packets 0 \
  --expected-rx-bytes 2904 \
  --require-all-packets \
  --ssb-post-load-settle-ms 10 \
  --initial-rx-settle-us 0 \
  --rx-prearm-settle-us 0 \
  --inter-packet-us 100 \
  --rfdc-program-passes 1 \
  --rfdc-settle-ms 10 \
  --runner-sha256 de4d6d2af6f63479439f707acb902048f0a0af17814637f50d25e439d1c59c2f \
  --boot-image-sha256 0da7ec420dbfca589da2d805291a90c3e810484370ade65ecd96015a1112793c \
  --tx-sequence-manifest results/p0_host_validation_20260803/20260803_2320_sequence_prepare/sequence_manifest.json \
  --tx-sequence-manifest-sha256 506c655bf41378b045ba800ba024b3fec880181dde9c00f6f10b58d71d029a3d
```

This command has not been executed.

After a separately authorized live capture succeeds, the frozen host-only
decode/protocol/anti-copy closure is one command. It launches exactly one
MATLAB batch process, classifies priming first, copies only validated measured
TBs into the isolated assembler input, and requires the recovered fixture SHA
to match exactly:

```bash
python3 scripts/helix_p0_host_gates.py live-rx6 \
  --profile experiments/p0/p0_profile.json \
  --profile-sha256 45f6d78ed1b4fa306bba4638477a24c2dd6732a8dd03748aa757f4d5b72c5224 \
  --capture-directory REPLACE_LIVE_RESULT_DIRECTORY/raw \
  --transport-receive-manifest REPLACE_LIVE_RESULT_DIRECTORY/receive_manifest.json \
  --output-directory REPLACE_NEW_LIVE_DECODE_RESULT_DIRECTORY
```

This post-capture command has also not been executed on live data.
