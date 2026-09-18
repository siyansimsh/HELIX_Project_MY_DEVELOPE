# Operator-facing campaigns

> **LATEST — OWNER-REQUESTED CORRECTED-WIRING RETEST_01 TERMINAL (2026-09-08 20:36).** After the original result, the owner reported miswiring and explicitly authorized one same-spec Campaign A rerun, then confirmed corrected original conducted wiring/20 dB and a fresh golden-BOOT cold boot. The [independent retest](../../results/operator_campaigns/exact4900_campaign_a_retest_01/REPORT.md) passed preflight but again received **0/97,440 bytes, 0/12 datagrams, timeout_no_data** on measured 0; only 1 priming + 1 measured TX occurred, exit 2, four remaining measured packets unsent. Offline CRC/BER unavailable. Both process leases are terminal; no automatic further retry. The original result is now owner-reported setup-confounded, not a correctly-wired failure replicate; its raw records/report/approval remain unchanged. The isolated retest changed evidence paths only, not PHY/SDK/acquisition logic/RTL/BOOT. Earlier notices below are historical.

> **CURRENT RESULT — 2026-09-08: CAMPAIGN A TERMINAL, NO LIVE RETRY.** Owner confirmed the fresh golden-BOOT cold boot; actual enp2s0 route/IP/MTU and runtime RFDC/PL/LDPC/stale-queue checks passed. The one approved process performed 1 RX-disabled priming and only the first measured TX: **0/97,440 bytes, 0/12 datagrams, timeout_no_data**, then stopped with exit 2. Four remaining measured packets were not sent. Offline analysis is `NOT_RUN_INPUT_INCOMPLETE`; CRC/BER unavailable, B1 not accepted. [Result and evidence](../../results/operator_campaigns/exact4900_campaign_a_v1/REPORT.md). The issued receipt is immutable historical authority, not permission to reuse the consumed process lease. Earlier preparation/approval notices below are point-in-time history. PSS/packet_sync live events and source-to-golden equivalence remain unavailable/unproven; no root-cause or baseline claim, carrier/BW fallback, or RTL/BOOT change.

> **SUPERSEDED FOR FUTURE LIVE RF — 2026-08-31:** Existing dated launchers are retained only as historical/reconstruction evidence. None currently implements or authorizes the new exact **4.900 GHz (4900 MHz)** carrier policy. Do not execute an existing 2.4, 4.95, or 5.25 GHz launcher for a new live experiment; see [`../../docs/HELIX_CARRIER_FREQUENCY_POLICY_20260831.md`](../../docs/HELIX_CARRIER_FREQUENCY_POLICY_20260831.md).

> **BOUNDED-CAMPAIGN AUTHORIZATION — 2026-09-03:** For future exact-4900 work,
> one versioned campaign approval covers every predeclared preflight, TX/RX run,
> fixed independent repetition, capture, decode, analysis, evidence step and final
> report. It must not be implemented as a new approval token for each repeat. See
> [`../../docs/HELIX_SCOPE_PIVOT_DECISION_20260903.md` §4.4](../../docs/HELIX_SCOPE_PIVOT_DECISION_20260903.md).
> This policy update approves no campaign; all dated launchers remain historical.

> **2026-09-08 PREPARATION COMPLETE, STOP BEFORE POWER-ON VERIFICATION:** The [isolated Campaign A implementation](../../research/exact4900_campaign_a_preparation/REPORT.md) now provides one fixed acquisition entrypoint, compiled-in immutable spec, V2-only canonical Host receipt checks, one campaign approval contract, and an exclusive append-only process/TX ledger. Host/mock tests passed with no network syscalls; the fixed simulation grid decoded CRC 1/1 and BER 0/21504. These are not board or BW_LOW live results. Only an **UNISSUED** approval template exists; no live campaign is approved. Do not use historical launchers or the generic runner loop as the new first-failure-stop implementation. The existing runbook remains the governing bounded-campaign contract; no separate campaign/gate hierarchy is introduced.

> **SUBSEQUENT OWNER APPROVAL — 2026-09-08:** The fixed `A_EXACT4900_CONDUCTED_SMOKE_V1` has now passed review and received [one campaign-level owner approval](../../research/exact4900_campaign_a_preparation/OWNER_APPROVAL.json). This supersedes the preparation-only authorization status, not its historical evidence. The physical cold-boot checkpoint is still pending; no live process, board command or TX has occurred. Runtime NIC/session facts must be genuine before issuing the executable receipt. Continue under this same approval once that checkpoint is satisfied, with 1+5/6-attempt bounds and immediate stop on the first incomplete 97,440-byte/12-datagram grid; no per-packet reapproval or retry.

> **BW_LOW SHARED FRAMING RISK — 2026-09-07:** `BW_LOW_PACKET_SYNC_SPARSE_VALID_OPEN` applies to the planned exact 4.900 GHz TX7.2x→RX7.2x campaign as well as RX8/RX6 at source level. The [2026-07-30 BW_LOW suspension](../../docs/BW_MODE_LOW_CAMPAIGN_DECISION_20260730.md) followed live no-data/incomplete-slot failures. [Shadow simulation](../../research/helix_rx6_shadow_chain_20260904/REPORT.md) now reproduces PSS detection followed by packet_sync relocking on legal valid gaps; it is a candidate mechanism, not proof of the historical live cause. Twelve repeatable runs do not establish framing functionality. The existing [Campaign A runbook §5.1 and §8.1](../../docs/HELIX_A1_DELIVERY_AND_B1_RUNBOOK_20260903.md#81-campaign-a-的-bw_low-成框風險判別) defines source/image limits, separate PSS/framing/export/transport/decode evidence, `unavailable` internal observations, the 97,440-byte `11×8192+7328` grid contract, and stopping at the first incomplete measured acquisition. Bind this interpretation into the predeclared campaign specification before live use; retain the existing one-campaign authorization and TX budget. RX8 switching, extra retries, metadata, alternate carrier/BW, or BOOT changes are not implicit fallbacks. Historical launchers/profiles and their SHA pins remain unchanged.

This directory contains reviewable launchers for bounded HELIX experiments.
The campaign files are the operator-facing layer; `experiment_runner` remains
the instrumented execution engine.

Each campaign directory contains:

- `README.md`: human-readable experiment card, physical setup, pass/fail
  criteria, and stop point.
- `*_profile.json`: machine-readable declaration of the intended cell.
- `*.sh`: the exact launcher. It defaults to host-only dry-run and refuses
  live transmission unless its campaign ID and operator attestations are
  supplied explicitly.

## Standard review flow

```bash
# Print the host-only dry-run command without executing it.
./experiments/campaigns/YYYYMMDD/CAMPAIGN.sh --print-dry-run

# Create a host-only dry-run result. This never connects to the RFSoC.
./experiments/campaigns/YYYYMMDD/CAMPAIGN.sh --dry-run

# Print the prospective live command with review placeholders. No execution.
./experiments/campaigns/YYYYMMDD/CAMPAIGN.sh --print-live
```

The live form is campaign-specific and is documented in the experiment card.
An `--execute` argument alone is insufficient: the launcher also requires
the declared RF-path, SD-initialization, boot-session, and run-note
attestations.

A future exact-4900 launcher must bind one immutable campaign specification and
one campaign-scoped authorization receipt. A repetition index is evidence and a
budget counter, not a separate authorization token. It may continue only through
the sequence and fixed repetitions declared by that receipt; scope changes,
unlisted retries, hazard conditions and stop-condition overruns fail closed and
return control to the project owner. A requested manual power/cabling/port action
is a physical checkpoint, not campaign reauthorization when the approved bounds
remain unchanged.

Every runner-created result directory contains:

```text
executed_command.txt
manifest.json
run.log
raw/
metadata/
transport/
```

`executed_command.txt` is written before any hardware operation. Manifest
schema 7 or later also records the original `argv`, shell-safe command string,
working directory, and command-file path.

Campaigns that declare RX-visible startup acquisition use
`--rx-visible-startup-packets`. Each startup packet is fully received to
establish an unambiguous packet boundary, but its payload is deliberately not
written under `raw/`. Its transport/timing record is retained as
`transport/Startup_discard_<index>_transport.json`. An incomplete startup
packet aborts the run before any measured packet is attempted.
