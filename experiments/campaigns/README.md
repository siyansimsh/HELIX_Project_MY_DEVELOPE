# Operator-facing campaigns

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
