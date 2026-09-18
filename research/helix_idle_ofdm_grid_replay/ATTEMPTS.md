# Attempt accounting

The two simulation setup attempts are preserved in [simulation/ATTEMPTS.md](simulation/ATTEMPTS.md).
`grid_001` produced no XSim kernel because archival XCI copies were placed next to active IPs.
`grid_002` changed only that layout and script snapshot filename; both actual DUT runs passed.

The first root `final_verify.py` invocation used relative CLI paths and failed before
its data checks or output-file creation at `args.analysis.relative_to(ROOT)`:

```text
ValueError: 'research/helix_idle_ofdm_grid_replay/reference/analysis_001/analysis.json'
is not in the subpath of '/home/lab609/HELIX_Project_My_Develope'
OR one path is relative and the other is absolute.
```

Correction: normalize both CLI paths using `Path.resolve()` immediately after parsing.
No simulation rerun, source/trace mutation, numeric expectation change or overwritten
verification output was involved. This is a root-checker path-handling error, not a DUT failure.

Final read-only `git diff --check` exited2 for the pre-existing tracked change
at `docs/HELIX_SCOPE_PIVOT_DECISION_20260903.md:6` (two trailing spaces).
The file is pinned in INITIAL_CONTEXT and was not edited or whitespace-cleaned
by this task. Source/content preservation is verified independently; this
unrelated existing working-tree warning is not reported as a new code defect.

Final report review corrected `First quarter of short CP` to `First half`:
36 SSR2 words are72 scalar samples, half of CP144. The pre-simulation PLAN's
quarter wording is preserved as originally recorded; its exact source indices,
machine prediction and all numerical results were correct and unchanged.
