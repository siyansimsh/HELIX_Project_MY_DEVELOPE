# HELIX exact-4900 B1 preapproval packet — 2026-09-03

## 1. Stop state

| Gate | Status |
| --- | --- |
| A2 digital TX-off readback | `TECHNICAL_TX_OFF_PASS` |
| 20 dB conducted link-budget screen | `CONDITIONAL_SAFETY_SCREEN_PASS` |
| Attenuator/path basis | `PROJECT_OWNER_ATTESTED / ACCEPTED_FOR_B1_PREPARATION` |
| B1-shaped Host dry-run | `PASS_HOST_ONLY` |
| B1 live TX | `NOT_AUTHORIZED / NOT_RUN` |

This packet does not authorize RF transmission, a board connection, FPGA/RTL/Vivado/BOOT changes, or deployment. No historical artifact was deleted, moved, or overwritten.

HELIX firmware does not answer ICMP. ICMP timeout must not be used as a reachability failure. The dry-run in this packet did not perform ICMP, ARP, a control-channel connection, RFDC access, or any other board access.

## 2. Conditional 4.9 GHz safety screen

The ZCU208 uses a ZU48DR device. The following are official component-level limits and capabilities, not measurements of this installed loop:

- [AMD DS926 RF-DAC electrical characteristics](https://docs.amd.com/r/en-US/ds926-zynq-ultrascale-plus-rfsoc/RF-DAC-Electrical-Characteristics) lists the ZU4xDR output-power range as `-18.5 to +6.5 dBm` under a `signal frequency < 200 MHz` condition. At 4.9 GHz it specifies an 18 dB variable-output-power range, not an absolute +6.5 dBm ceiling. Therefore +6.5 dBm is used below only as a screening proxy; it is not represented as a guaranteed 4.9 GHz bound.
- [AMD DS926 RF-ADC electrical characteristics](https://docs.amd.com/r/en-US/ds926-zynq-ultrascale-plus-rfsoc/RF-ADC-Electrical-Characteristics) lists `+1 dBm / 1 Vpp differential` full scale at ADC DSA=0 dB. The `+14.6 dBm` maximum-allowed value applies only when DSA is at least 15 dB. Current HELIX Host code has no DSA readback, so this packet uses +1 dBm as the no-clipping reference and does not rely on +14.6 dBm or automatic attenuation.
- [AMD UG1410 ZCU208/XM655 guide](https://docs.amd.com/v/u/en-US/ug1410-zcu208-eval-bd) identifies the XM655 HFB 4-to-5 GHz path and design-level DC-block elements. Its HFB device is the BD3150N50100AHF. The [TTM manufacturer table](https://www.ttm.com/en/solutions/rfs-components/xinger-components/balun-transformers) and [part datasheet](https://cdn.ttm.com/repository/products/wireless-xinger/balun-transformers/BD3150N50100AHF/BD3150N50100AHF.pdf) specify 3.10–5.00 GHz, 1 W and 0.7 dB typical/0.9 dB maximum insertion loss. The profile's occupied 4.8739–4.9261 GHz band is inside this component band.

For the worst forward-input screen, all other passive losses are deliberately set to 0 dB rather than being credited as protection:

```text
P_ADC,proxy = P_DAC,proxy - A_external
            = +6.5 dBm - 20 dB
            = -13.5 dBm

margin to ADC full scale at DSA=0
            = +1.0 - (-13.5)
            = 14.5 dB
```

As a sensitivity check, even a 3 dB shortfall from nominal attenuation would leave an 11.5 dB proxy margin. At +6.5 dBm the balun exposure is about 4.47 mW, roughly 23.5 dB below its 1 W rating.

The project owner subsequently confirmed that this is the same repeatedly used laboratory attenuator and that its specification is `20 dB, DC-8 GHz, 50 ohm`. That direct owner attestation closes the attenuator specification gate for B1 preparation. No photo, serial, model lookup, or repeated confirmation is required unless the physical component or path changes. DAC VOP/current, ADC DSA, full-chain S21 and live RF power remain unmeasured, so the arithmetic remains an engineering safety screen rather than a power measurement.

## 3. Physical provenance boundary

A2 establishes software configuration and register readback for DAC tile 0/block 0 and ADC tile 2/logical block 0. UG1410 establishes that the relevant XM655 high-frequency path exists. The project owner's statements establish the installed `DAC01 -> fixed 20 dB -> ADC01` path, XM655 DC blocking, attenuator specification and repeated-use history.

This is deliberately recorded as owner-attested rather than independently electrically measured. It is accepted as the B1-preparation basis:

```text
PROJECT_OWNER_ATTESTED_PATH_AND_ATTENUATOR_ACCEPTED
```

The A2 ID `fixed_20dB_50ohm_operator_attested` remains part of the immutable A2 receipt. For subsequent Host planning, the durable descriptor is `lab609_fixed_20dB_dc8GHz_50ohm_reused_owner_attested`; it is not presented as a manufacturer serial. No photograph or serial is required. The accepted logical crosswalk is:

```text
DAC(0,0) -> DAC228_T0_CH0/JHC1 -> installed lead -> HFB DAC01
         -> owner-designated 20 dB DC-8 GHz 50-ohm attenuator -> HFB ADC01
         -> installed lead -> ADC226_T2_CH0/JHC7 -> ADC(2,logical0)
```

## 4. Frozen Host proposal

- B1 timing candidate: `1 RFDC program pass x 100 ms settle per stage`. This matches the only exact-4900 RX7.2x A2 hardware readback. The runner's unrelated global 10 ms default remains unchanged.
- Acquisition: exactly `1 priming + 5 measured`, 97,440 bytes per measured grid, 12 UDP fragments (`11 x 8192 + 7328`), no diagnostic rearm/reinit/reconfigure changes.
- Attenuation: the owner-attested 20 dB DC-8 GHz 50-ohm device is fixed for the entire run; no result-driven adjustment.
- Proposed binding thresholds: equalized DM-RS correlation per symbol at least 0.95; packet QPSK RMS EVM at most 30%; per-symbol EVM at most 40%; symbols 10–13 mean power ratio at least 0.85 and each at least 0.75; exact int16 saturation count 0.

The current versioned policy is [`b1_threshold_policy_PROPOSED_v2.json`](b1_threshold_policy_PROPOSED_v2.json), SHA-256:

```text
ca7e82726d587afbb7a29b83ae43e6ce1e38b951b3ae373a2fd3c973713eda70
```

Its status is intentionally `PROPOSED_AWAITING_PROJECT_OWNER_THRESHOLD_APPROVAL`, so the current analyzer must reject it as a B1 acceptance policy. Proposal v1 remains unchanged because the Host dry-run below hash-pinned it before the owner's specification clarification; v2 supersedes it for planning without rewriting history. The immutable earlier draft inside the completed Host-validation receipt was not edited.

## 5. Host-only command-contract dry-run

Exactly one dry-run was executed with the current fail-closed runner and A1 Host-only profile:

- Result: [`20260903_205823.../manifest.json`](20260903_205823_B1_exact4900_bw_low_rx7_2x_preapproval_host_contract_rf4900_rxSPLIT7_2x_txSPLIT7_2x/manifest.json)
- Exit code: `0`
- Manifest status: `dry_run=true`, `capture.status=dry_run`
- Hardware log: `Dry run requested; hardware connection skipped.`
- RF/TX/RX: `transmitted_waveforms=0`, `received_packets=0`, `receive_failures=0`, `transport_desynchronizations=0`
- Contract: attenuation 20 dB descriptor pinned; 1 pass; 100 ms; warmup 1; measured 5; require-all enabled; 97,440 bytes; expected 12 fragments.
- Output shape: only `executed_command.txt`, `run.log`, and `manifest.json`; no packet/grid/metadata payload.

Evidence hashes:

| Artifact | SHA-256 |
| --- | --- |
| dry-run manifest | `55c3cb31d593fb057605a362c1aaa989b99c9057e8b6d7a6261e781ee64434cc` |
| dry-run log | `42b210c5feccbc24d73b06e2bdd892e32dbabcf0f7385127d1cd8e3c659a66cc` |
| executed command | `71d297d7088af91177d952fd6e27995d79b31b41caa3c1df5d7f0766d30a9259` |
| dry-run-pinned proposal v1 | `6c42dd70953a2a91e5c28c6d353454fed55fb4d6354d46772eb7e61bd3aafabf` |
| current owner-attestation proposal v2 | `ca7e82726d587afbb7a29b83ae43e6ce1e38b951b3ae373a2fd3c973713eda70` |

`rf_path_confirmed=true` in this dry-run is a recorded CLI/operator assertion; it is not an electrical measurement. `control.provenance.verified_before_hardware=true` means the supplied local artifacts were hash-checked before a hardware phase; because this was a dry-run, there was no hardware phase.

Additional Host-only verification:

- Structured manifest assertions: `PASS` for dry-run/status, zero TX/RX/failures/desync, 1+5, require-all, 1 pass x 100 ms, 20 dB, 12 fragments and proposed-policy hash.
- Existing fail-closed tests: `3/3 PASS` (`experiment_runner_4p9_rx7_2x_profile_tests`, `experiment_runner_host_evidence_tests`, `operator_campaign_b01_tests`).
- JSON parse and `git diff --check`: `PASS`.

## 6. Provenance issue discovered

The A1 final dry-run command and manifest contain decoder-self-test SHA-256 `06530caf...57c`, but the referenced canonical file currently hashes to:

```text
results/host_validation_20260722/
  20260722_214542_807_split7_2x_analyzer_selftest/self_test_summary.json
SHA-256 1760499412afdd2875771da519798c4322968802eef9ab53e15505852475d31f
```

Repository search finds `06530caf...57c` only in that A1 command and manifest, while historical RX7.2x receipts consistently use `176049...31f`. This dry-run pins the actual current file hash. The mismatch is preserved as an A1 provenance defect; no historical receipt was rewritten.

## 7. Remaining fail-closed gates

Current code correctly prevents B1:

1. The A1 profile remains `hardware_validation_status=NOT_RUN`, port mapping `UNRESOLVED`, and `live_rf_authorized=false`; its hash-pinned history must not be edited in place.
2. The current runner independently rejects exact-4900 live TX and has `live_tx_allowed=false` for this profile.
3. The current runner records only the threshold-policy hash string; it does not parse and enforce policy approval/content before TX.
4. The metrics analyzer requires live authorization and resolved mapping, and current runner output does not yet derive `rf.exact_4900_rf_evidence`.
5. A final B1 profile, protocol-specific runner, analyzer/validator identities and a `PREDECLARED_APPROVED` policy do not exist.

Accordingly, no executable B1 live command is produced here. The commented runbook remains non-executable. The attenuator specification is no longer an open request. After the owner threshold decision, the next separately authorized Host-only task is to create versioned fail-closed B1 runner/profile/analyzer artifacts and tests without changing FPGA or the historical A1/A2 identities.
