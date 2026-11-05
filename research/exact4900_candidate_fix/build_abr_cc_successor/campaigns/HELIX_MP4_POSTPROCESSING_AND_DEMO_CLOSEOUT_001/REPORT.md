# HELIX_MP4_POSTPROCESSING_AND_DEMO_CLOSEOUT_001

**Result: HOST_POSTPROCESS_OFFLINE_PASS / PLAYBACK_NOT_RUN.** This is a Host-only closeout of saved fresh decoded TBs from `HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001`; new RF TX, board commands, and MATLAB decodes are all **0**. The original live batch remains `STOP_FAILED_NO_RETRY`, exit 1. Its two RF captures and fresh decodes remain independently successful, with historical usage **2 processes / 4 TX reservations / 4 triggerTX / 2 triggerRX**. The original batch result, partial failure, recovered file, and checksums were not edited; all 26 entries in its `LIVE_CHECKSUMS.sha256` still verify (see `ORIGINAL_LIVE_CHECKSUM_VERIFICATION.txt`).

## Original failure and repair boundary

The original `operator.stderr` ends at `mp4_bridge.execute_live:228` with `BATCH_STOP: [Errno 9] Bad file descriptor`. `mp4_bridge.execute_live` catches the underlying exception at lines 215–216 and saves only `str(e)`, discarding the original traceback. Its partial assembly directory contains both validated chunk TBs and an exact 4,193-byte `recovered.mp4`, but no `output_media.json` or `FILE_RECEIPT.json`. Thus the failure is bounded to the application assembly/verification sequence **after the recovered file was written and before media receipt publication**. The sealed logs cannot identify the exact failing syscall or subprocess. The prior Chrome failure is a candidate, not proven as this live error's cause. A separate native replay of the old code, including one run under process-substitution logging, passed; a sandboxed replay failed with a *different* `MEDIA_BROWSER: pipe closed`. These do not reproduce the original EBADF.

The repair is the reusable `scripts/helix_host/mp4_postprocess.py` CLI. It runs the existing validated-analysis, `mp4_bridge.assemble_received`, HLXAPPV1 assembler, SHA gate, and media validator in a **separate Host process** against an explicitly named sealed batch. It validates the batch claim/context, each live transport and decoded-TB identity, CB/TB CRC, both original wire chunk indices, and source SHA before creating an output. It sorts by wire index through the existing assembler, never by acquisition order. Every invocation requires new output/receipt paths outside the source batch. Failure writes `ERROR_TRACEBACK.txt` and layered `POSTPROCESS_RESULT.json`, retaining RF/decode accounting and never invoking acquisition or MATLAB. The original pinned Bridge modules, launcher, waveform, decoder, and assembler were not modified. This supplies a standard, repeatable postprocess handoff; it does **not** claim the original inline live runner has been retroactively repaired or that EBADF's exact cause is known.

## Formal offline run

The final source passed syntax and original Bridge runtime-pin checks (`SOURCE_CHECK.json`, `RUNTIME_PIN_CHECK.txt`). With the two saved *live* decoded TBs in source order `[1,0]`, the new CLI published `FORMAL_VERIFIED_OUTPUT/.../recovered.mp4`; the received-chunk summary is ordered `[0,1]`. `FORMAL_VERIFIED_RECEIPTS/POSTPROCESS_RESULT.json` records acquisition/decode as historical PASS and this invocation's assembly, SHA verify, and media validation as PASS. The recovered file is **4,193 bytes**, SHA-256 **`e49d34e7953c3408549fc6c6ce914048c2a6d558da47513d32ba78d2e09d33e4`**, matching the sealed input. The *new* `FILE_RECEIPT.json` and `output_media.json` record Chrome headless video decode-to-end PASS (12 frames, 160×96); ffprobe/ffmpeg were unavailable and audio decode was not tested. The sealed source MP4 is video-only (`MEDIA_TRACK_RECEIPT.json` in the preceding task), so this test cannot establish audio playback. Current manual playback remains `NOT_RUN`.

`OFFLINE_TESTS_FINAL.json` records missing chunk, CRC failure, chunk identity, receipt run ID, and receipt raw SHA mismatch rejected before publishing an output. The source-path guard also prevents writing inside the sealed batch (`OFFLINE_TESTS.json`). Injected media-stage EBADF preserves SHA-verified data only in an **unpublished partial** directory, reports media failure with traceback, and preserves the historical RF/decode/usage layers. This injection is not evidence of the original EBADF mechanism.

## Operator commands

From the repository root, use a **new** output and receipt path for each saved batch:

```bash
PYTHONPATH=scripts python3 -m helix_host.mp4_postprocess \
  --source-batch /home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001 \
  --output /home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/MP4_POSTPROCESS_NEW_OUTPUT \
  --receipt-dir /home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/MP4_POSTPROCESS_NEW_RECEIPTS
```

`FORMAL_VERIFIED_COMMAND.json` preserves the exact command and paths used for this test. To inspect the **verified final output** in the installed native player, from the operator's desktop Terminal:

```bash
totem --play '/home/lab609/HELIX_Project_My_Develope/research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_POSTPROCESSING_AND_DEMO_CLOSEOUT_001/FORMAL_VERIFIED_OUTPUT/application/assembly_20261015T124453_855660/recovered.mp4'
```

The player command was provided but not executed in this task. The formal `POSTPROCESS_RESULT.json`, `FILE_RECEIPT.json`, `SOURCE_VALIDATION.json`, logs, `OFFLINE_TESTS.json`, `SOURCE_DIFF.patch`, and `CHECKSUMS.sha256` are independent new evidence. This result qualifies the Host postprocessing path offline only; it does not turn the previous live batch into an end-to-end automatic success or authorize another RF run.

## Normal-operation handoff addendum

The pinned `mp4_bridge.execute_live` has no defer option and still calls inline `assemble_received` after both fresh decodes. It was **not** modified because the sealed child runner checks its exact source SHA through `RUNTIME_PINS.json`. For future newly authorized batches, the reusable `scripts/helix_host/mp4_capture_decode.py` adapter is now the documented first-stage entry. It invokes the original Bridge for authorization, acquisition, fresh decode, accounting and cleanup, but scopes a replacement only over the final assembly call and successful `BATCH_RESULT` publication. Success is recorded as `LIVE_TWO_CHUNK_DECODE_PASS_POSTPROCESS_PENDING`, never as a file-SHA PASS. The new batch authorization template pins this adapter SHA; an old authorization cannot be used through this entry. A failed first or second chunk still exits with the original fail-stop result and does not enter postprocessing. `mp4_postprocess.py` then receives the **explicit batch path** and validates its saved contexts and decoded receipts in a separate Host process.

The exact three-stage operator commands and receipt-derived Totem path are in [DEMO_OPERATION.md](DEMO_OPERATION.md); the minimal source addition is [DISPATCH_SOURCE_DIFF.patch](DISPATCH_SOURCE_DIFF.patch). [DISPATCH_OFFLINE_CHECK.json](DISPATCH_OFFLINE_CHECK.json) records only a Host-only simulated dispatch check, inactive-template identity, fail-stop preservation, and a read-only pending-context handoff to the already-qualified postprocessor. No additional MP4 reassembly, media run, RF, or MATLAB decode was performed for this addendum. The old `rf-bridge execute-live` and reverse-order launcher retain their inline behavior and **must not be used as the normal entry for a new Demo batch**. New end-to-end live use of the three-stage procedure remains unverified and requires its own board/session/fixture review and authorization. The original EBADF syscall remains UNKNOWN.
