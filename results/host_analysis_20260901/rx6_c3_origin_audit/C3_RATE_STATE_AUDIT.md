# RX6 C=3 rate/state audit (offline only)

Date: 2026-09-02  
Scope: known-good `HEAD` `0e869000bbe794ccd3f1654e63429919a3776761`  
Audited blob: `LDPCdecoder_top_v2.vhd` = `dfef77a6698c119c5ab939ad09f22208bb461267`  
Safety: no socket, RFSoC command, live TX, synthesis, BOOT generation, or production RTL edit.

## Bottom line

The audited C=3 rate-state path does **not** deterministically reproduce the
observed strict fingerprint “CB0 exact, CB1 exact, CB2 active data wrong, all
three 68-byte filler tails exact.”

- The third code block is genuinely unique: its phase is
  `(first1,last1,first2,last2,jump1,jump2)=(14,2,14,11,1,0)`, while the first
  two have `jump1=0`.  However, the exact-profile model and VHDL handshake
  simulation both complete all three blocks with the expected accepted-byte
  count and one TLAST per block.  No deterministic counter/TLAST off-by-one was
  found in this branch.
- `b3_countF` is not assigned in reset or idle.  That is a proven retained-state
  defect, but an uninterrupted filler completion explicitly returns it to zero.
  Consequently it can explain state leakage after an abort/reset during filler,
  not a clean third-only failure inside an otherwise uninterrupted transaction.
- The two 16-bit-input FIFOs are each 16,384 entries deep.  The whole C=3 QPSK
  payload needs 10,934 writes per FIFO, leaving 5,450 entries before any drain.
  `full` is ignored, so an indefinitely running forced-zero writer can eventually
  hit full; nevertheless the actual packet fits, and writes after `lastIn` are
  zeros.  Source evidence alone therefore cannot turn this into a deterministic
  CB2-data-only corruption with an exact filler tail.

This audit rejects these items as a sufficient root cause; it does not prove the
AMD SD-FEC implementation or its independent `DIN_WORDS` channel correct.

## Exact rate phase and block length

The host phase recurrence is in `lib/ldpc_configuration.cpp:377-423`.  For the
frozen QPSK/n145/490-of-1024 profile, the model derives:

| CB | first1 | last1 | first2 | last2 | jump1 | jump2 |
|---:|-------:|------:|-------:|------:|------:|------:|
| 0 | 16 | 16 | 16 | 9 | 0 | 0 |
| 1 | 7 | 9 | 7 | 2 | 0 | 0 |
| 2 | 14 | 2 | 14 | 11 | 1 | 0 |

The RTL selects CB2's registers at known-good HEAD lines 631-640.  It applies
the initial jump at lines 591-600 and the third-only post-filler jump at lines
791-807.  Accepted state advances are gated by `b3_ready` in `send_bit1`
(691-729), `send_bit2` (740-779), `send_fillers` (791-815), and `send_zeros`
(823-850).

Per code block the accepted SD-FEC input is:

| Region | LLR bytes |
|---|---:|
| punctured (`2*Zc`) | 704 |
| transmitted (`E`) | 14,578 |
| filler (`F`) | 544 |
| zeros (`N-E-F`) | 8,110 |
| total | 23,936 |

Known-good HEAD creates TLAST in `send_zeros` at lines 823-831 and forwards it
through the register slice at lines 998-1012.

## `b3_countF`: proven defect, wrong fingerprint

`b3_countF` is declared at HEAD line 148.  Reset assigns `b3_count`,
`b3_countC`, and `b3_countC_config` at lines 471-474, but does not assign
`b3_countF`.  Idle likewise resets the other transaction state at lines 479-498
without assigning it.  Its only writes are in `send_fillers` at lines 792-813.

Starting clean at zero, `Fm1=33` accepts 34 16-byte beats = 544 bytes and then
executes `b3_countF <= 0` (line 793).  Thus CB0 and CB1 normal completion forces
CB2 to start at zero.  A stale value `q` would shorten the next filler by
`16*q` bytes, which conflicts with the observed exact filler tail unless a
separate mechanism masks it.  The retained counter should ultimately be reset,
but it is not evidence for the strict third-only pattern.

## FIFO/full audit

The FIFO configuration is
`src/FIFO_deinterleaving/FIFO_deinterleaving.xci:18-21`:

- input width/depth: 16 bits / 16,384 entries;
- output width/depth: 128 bits / 2,048 entries;
- independent Re and Im FIFOs.

The writer is `b1_valid` at HEAD lines 404-432.  `b2_fullRe` and `b2_fullIm`
are connected (lines 412 and 427) but never consumed; they do not inhibit
`b1_valid` or either `wr_en`.  The quantizer also changes to a continuous zero
source while `b3_extraRe=1` (lines 318-334); `b3_extraRe` can be asserted after
`lastIn` in the rate states (for example 586-587) and is cleared on entering
`send_zeros` (line 821).

Capacity calculation for three equal `E=14,578` QPSK blocks:

```text
total LLR bytes                     = 43,734
two LLR bytes/write/FIFO, split Re/Im
writes required per FIFO            = ceil(43,734 / 4) = 10,934
no-drain headroom per FIFO           = 16,384 - 10,934 = 5,450
first extra write beyond capacity   = 5,451
```

Therefore ignored `full` is a real robustness defect and a sufficiently long
SD-FEC-ready stall can make the continuous zero writer hit full.  But the raw
packet itself cannot fill the FIFO even with zero drain.  Since the additional
writes begin after `lastIn` and are zeros, this audit cannot prove that such a
full condition corrupts already stored CB2 LLRs.  It is a conditional risk, not
a deterministic match for strict third-only + exact filler.

## Tests and their limits

1. `python3 tests/rx6_c3_rate_state_model_tests.py`

   PASS: exact three phases, 23,936-byte block partition, clean filler counter
   entering CB2, and FIFO capacity receipt.  Test SHA-256:
   `f336385f4cc7de6d0a12c346984d82833954b557052c34a2588b0e2175e2762a`.

2. `bash tests/run_ldpc_3cb_handshake_sim.sh` with Vivado 2022.2 xsim

   PASS under deterministic periodic SD-FEC input stalls: three controls,
   CB0/CB1/CB2 each accepting exactly 23,936 bytes at TLAST, three status events,
   and `3 x 121 = 363` decoded output beats.  The simulator uses a behavioral
   SD-FEC model; it validates the surrounding state/TLAST contract, not AMD's
   decoder algorithm or actual IP timing.  The compiled worktree contains an
   output-handshake patch, but `git diff` confirms the audited b0-b4/rate-state
   region is unchanged from HEAD.

## Evidence-grade decision

| Candidate | What is proven | Fits strict CB2-only + exact filler? |
|---|---|---|
| third-only `JumpFirst1=1` arithmetic/TLAST off-by-one | Exact model and bounded-stall VHDL sim complete the expected 23,936 bytes/TLAST for all three CBs | **No deterministic reproduction** |
| retained `b3_countF` | Missing reset/idle assignment is real | **No**, unless an unobserved abort/reset occurs; stale state would shorten filler |
| ignored FIFO `full` | Backpressure omission and 5,450-entry no-drain headroom are real | **Not proven**; raw packet fits and overflow candidates are post-`lastIn` zeros |
| AMD SD-FEC / `DIN_WORDS` behavior | Not modeled by the behavioral decoder | **Open**, not exonerated or convicted |

No production RTL change is justified from this rate-state audit alone.
