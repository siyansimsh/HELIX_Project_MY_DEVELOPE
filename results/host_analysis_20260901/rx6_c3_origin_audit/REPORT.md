# RX6 C=3 offline origin audit

No socket, RFSoC command, or live transmission was used.

## Capture fingerprint

- Complete packets audited: 60
- Canonical packets: 37
- First-two-exact / third-failed packets: 3
- First-two-exact / third-failed packets retaining all three exact 68-byte filler tails: 3
- Multiple-section failures: 20
- Multiple-section failures retaining all three exact 68-byte filler tails: 4
- Strict third-only failures whose best 32-bit lane match requires a non-zero 64-bit-beat shift: 0

## Minimal-model result

- A one-beat loss beginning at code block 3 reproduces the coarse [correct, correct, wrong] pattern, but shifts/destroys the exact third filler boundary.
- A source that obeys ready/valid remains byte-exact under the same stall.
- A code-block-3 decoder/input failure reproduces both the two exact leading blocks and the exact 68-byte filler-zero suffix.
- All observed strict third-only failures preserve all filler tails, and no 32-bit lane is better explained by a non-zero whole-beat shift.
- Removing TLAST alone changes no payload in a fixed-count receiver; it cannot by itself explain BER/CRC corruption.
- For this C=3 profile all three blocks have the same E, but only block 3 takes the jump_first_1 rate-adaptation branch. That is a real third-block-specific boundary to audit before the output fork.
- The exact C=3 rate-state model and bounded-stall xsim complete all three blocks at 23,936 input bytes/TLAST and 121 output beats. They find no deterministic third-block counter/TLAST error.
- An exhaustive original-fork model searched 12,995 symmetric/asymmetric one-drop lane cases and reproduced the strict fingerprint zero times: fixed-size capture after any drop destroys at least half of the final filler.

## Decision

The original output handshake is a real protocol risk, but ordinary symmetric/asymmetric lane loss is contradicted by the preserved filler and executable model. The closest remaining strict-third boundary is a full-length in-place error in block-3 LLR/rate-recovery/SD-FEC input or decoder state; an earlier RF/timing/OFDM/CE impairment mapped into block 3 remains open. Run-wide B1 failures require a separate acquisition/setup/reset-state explanation. Do not modify RTL or generate another BOOT from this evidence.

## Model fingerprints

```json
{
  "c3_rate_adaptation_phase": {
    "E_bits_per_code_block": [
      14578,
      14578,
      14578
    ],
    "jump_first_1": [
      0,
      0,
      1
    ],
    "observation": "Only code block 3 takes the jump_first_1 branch for the QPSK/n145/490-of-1024 profile."
  },
  "contract": {
    "axis_beat_bytes": 8,
    "bytes_per_code_block": 968,
    "code_blocks": 3,
    "data_bytes_per_code_block": 900,
    "filler_bytes_per_code_block": 68,
    "fixed_capture_beats": 363
  },
  "held_source_under_same_stall": {
    "section_diff_bytes": [
      0,
      0,
      0
    ],
    "section_equal": [
      true,
      true,
      true
    ],
    "third_filler_exact_zero": true,
    "zero_suffix_bytes": [
      68,
      68,
      68
    ]
  },
  "third_cb_decoder_input_failure": {
    "section_diff_bytes": [
      0,
      0,
      900
    ],
    "section_equal": [
      true,
      true,
      false
    ],
    "third_filler_exact_zero": true,
    "zero_suffix_bytes": [
      68,
      68,
      68
    ]
  },
  "tlast_only_observation": "The fixed-count payload model is byte-identical whether TLAST is present or absent; TLAST loss alone cannot flip RX6 bytes.",
  "unbackpressured_one_beat_loss_at_third_cb": {
    "section_diff_bytes": [
      0,
      0,
      908
    ],
    "section_equal": [
      true,
      true,
      false
    ],
    "third_filler_exact_zero": false,
    "zero_suffix_bytes": [
      68,
      68,
      0
    ]
  }
}
```
