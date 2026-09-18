# Final verification receipt

Date: 2026-09-04  
Repository: `/home/lab609/HELIX_Project_My_Develope`  
Commit: `4439a768135ac33a480bd41ff81d130d798d99b2`  
Branch: `checkpoint/2026-09-04-helix-state`

## Frozen-tree boundary

- `git diff --quiet`: exit 0.
- `git diff --cached --quiet`: exit 0.
- The new workspace remains untracked under
  `research/helix_rx6_reset_matrix_20260904/`.
- No synthesis, implementation, bitstream generation, board programming, live
  RF, or network experiment was run.
- No Vivado/XSim process remained active at handoff.

## Static checks

- `bash -n` passed for `run_matrix.sh`, `run_matrix_v2.sh`,
  `run_packet_matrix.sh`, and `vendor_ip_crosscheck/scripts/run_vendor_crosscheck.sh`.
- `python3 -m py_compile` passed for all five analysis scripts used by the
  accepted composite, packet, and vendor results.

## Hash-manifest verification

Each of the following completed with exit 0 when run from the manifest's run
root:

- composite `production_full_v2_003`: `sources.sha256`, `stimulus.sha256`, and
  `output_files.sha256`;
- composite post-analysis `production_full_v2_003_v2`: `output.sha256`;
- packet `packet_unit_full_v2_001`: `input_sources.sha256` and
  `output_artifacts.sha256`;
- vendor-FIR `vendor_fir_r0_r1_005`: `crosscheck_sources.sha256`,
  `stimulus.sha256`, `output_files.sha256`, and post-analysis
  `inputs_outputs.sha256`.

The vendor run's `source_xci_diff.txt`, `source_ip_inputs_diff.txt`, and
`historical_ip_trees_diff.txt` are all zero bytes. Both recorded Vivado case
statuses are zero.

## Raw-trace trigger check

The effective frozen-top trigger condition is `cell_valid AND
threshold_valid`. A direct CSV recomputation used columns 23 and 16:

```bash
for mode in r0 r1; do
  awk -F, 'NR>1 && $16=="1" && $23=="1" {n++; if(first=="") first=$1; last=$1}
    END {printf "%s effective_trigger_rows=%d first=%s last=%s\n", FILENAME, n, first, last}' \
    vendor_ip_crosscheck/runs/vendor_fir_r0_r1_005/cases/${mode}/trace/${mode}.csv
done
```

Result:

```text
r0 effective_trigger_rows=1 first=44747 last=44747
r1 effective_trigger_rows=154 first=331 last=59851
```

These are trigger opportunities in this exact XSim lifecycle, not decoded-cell
counts or a hardware failure rate.

## Historical-run provenance caveat

After `production_full_v2_003` completed, `run_matrix_v2.sh` received only
fail-closed status/provenance hardening for future runs. The accepted run
hashes the exact testbench, compiled VHDL, MIF inputs, stimulus, traces,
receipts, and analysis outputs, but not the historical runner/analyzer bytes.
The current runner is a reproduction recipe; it is not a cryptographic receipt
for those two historical script files.
