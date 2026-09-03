# Operator-facing campaigns

> **SUPERSEDED FOR FUTURE LIVE RF — 2026-08-31:** Existing dated launchers are retained only as historical/reconstruction evidence. None currently implements or authorizes the new exact **4.900 GHz (4900 MHz)** carrier policy. Do not execute an existing 2.4, 4.95, or 5.25 GHz launcher for a new live experiment; see [`../../docs/HELIX_CARRIER_FREQUENCY_POLICY_20260831.md`](../../docs/HELIX_CARRIER_FREQUENCY_POLICY_20260831.md).

> **BOUNDED-CAMPAIGN AUTHORIZATION — 2026-09-03:** For future exact-4900 work,
> one versioned campaign approval covers every predeclared preflight, TX/RX run,
> fixed independent repetition, capture, decode, analysis, evidence step and final
> report. It must not be implemented as a new approval token for each repeat. See
> [`../../docs/HELIX_SCOPE_PIVOT_DECISION_20260903.md` §4.4](../../docs/HELIX_SCOPE_PIVOT_DECISION_20260903.md).
> This policy update approves no campaign; all dated launchers remain historical.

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
