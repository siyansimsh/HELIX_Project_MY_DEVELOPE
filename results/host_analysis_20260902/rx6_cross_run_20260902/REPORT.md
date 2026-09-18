# RX6 C=3 offline origin audit

No socket, RFSoC command, or live transmission was used.

## Capture fingerprint

- Complete packets audited: 140
- Canonical packets: 100
- First-two-exact / third-failed packets: 10
- First-two-exact / third-failed packets retaining all three exact 68-byte filler tails: 10
- Multiple-section failures: 30
- Multiple-section failures retaining all three exact 68-byte filler tails: 12
- Strict third-only failures whose best 32-bit lane match requires a non-zero 64-bit-beat shift: 0

## Minimal-model result

- A one-beat loss beginning at code block 3 reproduces the coarse [correct, correct, wrong] pattern, but shifts/destroys the exact third filler boundary.
- A source that obeys ready/valid remains byte-exact under the same stall.
- A code-block-3 decoder/input failure reproduces both the two exact leading blocks and the exact 68-byte filler-zero suffix.
- All observed strict third-only failures preserve all filler tails, and no 32-bit lane is better explained by a non-zero whole-beat shift.
- Removing TLAST alone changes no payload in a fixed-count receiver; it cannot by itself explain BER/CRC corruption.
- For this C=3 profile all three blocks have the same E, but only block 3 takes the jump_first_1 rate-adaptation branch. That is a real third-block-specific boundary to audit before the output fork.

## Decision

The original output handshake is a real protocol risk, but the simplest post-decoder beat-loss model does not match the preserved filler boundary. Two boundaries remain open: a block-3 LLR/rate-recovery/decoder-input failure, and a more complex asymmetric two-lane output-fork failure whose alignment can recover before the all-zero filler. Run-wide B1 failures also require a separate acquisition/state explanation. Do not modify RTL from this evidence alone.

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
