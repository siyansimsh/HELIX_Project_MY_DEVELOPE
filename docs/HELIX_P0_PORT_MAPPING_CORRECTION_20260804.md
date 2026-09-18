# HELIX P0 XM655 port-mapping correction — 2026-08-04

## Authoritative physical mapping

The operator-confirmed XM655 frequency-port partition is:

| XM655 path | Frequency range |
| --- | ---: |
| LFB | 10 MHz–1 GHz |
| MFB | 1–4 GHz |
| HFB-4TO5 | 4–5 GHz |
| HFB-5TO6 | 5–6 GHz |

The frozen P0 conducted path is now pinned as:

```text
MFB_DAC_01
  -> SMA cable
  -> 20 dB inline attenuator
  -> SMA cable
  -> MFB_ADC_01
```

The prior `MFB 1.6–3.1 GHz` label was metadata inherited from an earlier
working assumption. It did not change the 2.4 GHz NCO or waveform, but it was
not an accurate description of the physical port partition.

## Correction scope

- The runner MFB path bounds are `1000–4000 MHz`.
- The runner reports `MFB, 1-4 GHz`.
- The immutable P0 profile pins `MFB_DAC_01`, `MFB_ADC_01`, the 20 dB chain,
  and the MFB band.
- Sequence validation fails closed if any exact physical-contract field
  differs.
- The run manifest records the exact physical contract.
- Existing dated results and captures were not changed or overwritten.

## Refreshed host-only evidence

```text
build                                      PASS
CTest                                      33/33 PASS
protocol/fixture                           PASS
canonical TX7.2x one-batch gate            PASS
historical RX6 one-batch gate              PASS
corrected integrated dry-run               PASS
RFSoC connection during these refreshes    none
transmitted_waveforms                      0
```

Evidence directories:

```text
results/p0_host_validation_20260804/20260804_portmap_protocol_fixture/
results/p0_host_validation_20260804/20260804_portmap_sequence_prepare_r2/
results/p0_host_validation_20260804/20260804_portmap_historical_rx6_gate/
results/p0_host_validation_20260804/
  20260804_003003_p0_portmap_corrected_integrated_dry_run_rf2400_rxSPLIT6_txSPLIT7_2x/
```

The first restricted-environment MATLAB prepare attempt is preserved as a
`.partial/FAILED.json` result. The successful `r2` run used one normal host
MATLAB batch process and did not access hardware.

## New immutable pins

| Item | SHA-256 |
| --- | --- |
| P0 profile | `1b7d1941031f3fc8c1a03d95cf4c5c05ac1dd58ac9a96f0300cc6a6f436abff2` |
| Sequence manifest | `d6d61be2a97b9b263e615bafb44afdbda4fc1f92ea615e19a3879eeaaf3f0315` |
| Runner executable | `46906533e26dd9d20b1cc45eafccf934ce394e8d62b232bfd277f355a8fb0ce5` |
| Canonical TX gate report | `50704752b4ec572bbfa8e6442a8a0cf2bbdd7232bbbc8ca85bbbe38c1208d76b` |
| Historical RX6 gate report | `758aa28da5963bb01d3ec10fa8082d7ad7b7bae128605895af52e723a4e4e265` |

The 2026-08-03 profile, sequence, runner, dry-run, preflight, and live-command
pins are superseded. Their directories remain intact as historical evidence
and must not be used for a new live run.

## Current stop point

The corrected zero-TX preflight passed and is recorded at:

```text
results/p0_host_validation_20260804/
  20260804_003222_p0_portmap_corrected_zero_tx_preflight_rf2400_rxSPLIT6_txSPLIT7_2x/
```

It verified the host network gate, RFDC raw readback, 28 PL register readbacks,
the RX6 2,904-byte contract, and the exact physical profile metadata. No SSB
or TX waveform was loaded, no streamer was started, no capture was created,
and both `SUCCESS.json` and `manifest.json` record
`transmitted_waveforms=0`.

The next command is deliver-only and requires a separate RF-transmission
authorization. Replace both operator-visible identifiers with truthful values
before execution:

```bash
build/experiment_runner \
  --mode loopback \
  --name p0_conducted_live_r1_portmap_corrected \
  --result-root results/p0_live_conducted_20260804 \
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
  --run-note 'MFB_DAC_01 -> SMA cable -> 20 dB inline attenuator -> SMA cable -> MFB_ADC_01; frozen P0 1 priming + 5 measured' \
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
  --runner-sha256 46906533e26dd9d20b1cc45eafccf934ce394e8d62b232bfd277f355a8fb0ce5 \
  --boot-image-sha256 0da7ec420dbfca589da2d805291a90c3e810484370ade65ecd96015a1112793c \
  --tx-sequence-manifest results/p0_host_validation_20260804/20260804_portmap_sequence_prepare_r2/sequence_manifest.json \
  --tx-sequence-manifest-sha256 d6d61be2a97b9b263e615bafb44afdbda4fc1f92ea615e19a3879eeaaf3f0315
```

This historical command was subsequently executed as P0 R1, followed by one
exact R2 replicate. Both runs completed transport for one priming plus five
measured captures, but measured Packet 0 failed NR CRC while Packets 1–4 were
bit-exact. The command and runner SHA above are therefore retained only as
historical evidence and must not be reused.

## Initial RX settle diagnostic update — 2026-08-04

The P0 sequence path previously enabled RX and immediately armed the priming
receive. Unlike the legacy loopback path, it did not apply the existing
`--initial-rx-settle-us` setting. The sequence path now:

1. records the initial RX-enable command and return timestamps;
2. applies the existing initial settle before priming;
3. stores the RX-enable timing in the Priming transport timeline; and
4. leaves the frozen `1 priming + 5 measured` protocol and artifacts unchanged.

Host-only validation:

```text
build                                      PASS
P0 sequence regression                    PASS
full CTest                                33/33 PASS
10 ms sequence dry-run                    PASS
RFSoC connection                          none
transmitted_waveforms                     0
```

Current runner SHA-256:

```text
2746f03075bbb97715b0c12596e6fd2f32112bdbe449109808b208ffcfe8b924
```

Dry-run evidence:

```text
results/p0_host_validation_20260804/
  20260804_012908_p0_initial_rx_settle_10ms_dry_run_rf2400_rxSPLIT6_txSPLIT7_2x/
```

The next live timing diagnostic remains separately authorized and unexecuted.
