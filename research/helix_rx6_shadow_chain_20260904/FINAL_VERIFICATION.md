# Final verification receipt

Verified at: `2026-09-04T17:07:50+08:00`  
Repository HEAD: `4439a768135ac33a480bd41ff81d130d798d99b2`

## Outcome gates

| Gate | Result |
|---|---|
| Accepted matrix case receipts | PASS, 12/12 |
| Independent XSim processes | 12 distinct PIDs, each observed once |
| Within-lifecycle event/control/metric equality | PASS, 6/6 lifecycle pairs |
| Primary `output_files.sha256` verification | PASS, all listed artifacts |
| Source inputs before/after | identical SHA manifest; empty diff |
| Frozen tracked diff before/after | both 0 bytes |
| Current tracked worktree changes | none |
| Bitstream/XSA/BOOT/DCP artifacts under research root | none |
| `synth_1` / `impl_1` run directories | none |
| Shell/Python static checks | `bash -n` PASS; both analyzers `py_compile` PASS |

XSim PIDs:

```text
254050 254051 254052 256713 257282 258001
260243 260244 260246 266525 267244 268989
```

## Core SHA-256 receipts

| Artifact | SHA-256 |
|---|---|
| `REPORT.md` | `131540c9c66675c0e980d67ffd2fa1cfcf1a3644c348eda359ac75c23b025fe5` |
| accepted pre-HBF stimulus | `d734945c298e948bb69a30e03031790405ff7aba6904a47000a64220bf5a0820` |
| fixture receipt | `e6d3a82d927235ebe7f39e00c327e4fa3029b3b7d66f9c971f0d7dfc33cf67c4` |
| primary summary JSON | `ba7534b34560753a7ff8ee6658b0e81cc3e84ba1c3c272066567540d4b8e6e15` |
| primary summary Markdown | `8b7bce9d22b9bf69facbe370ca64aa949d9ad36ae6fe739bfc4e8ac0812b6ae5` |
| corrected known/X JSON | `01eafaf9b15e33eeeb0a23af577607e9b94c9a4cbc48cb14d59789c8828911da` |
| corrected known/X Markdown | `02bca0a0636b72c11055735add7bba5285df375da36a087bca7544df013a8129` |
| matrix output hash manifest | `a282cc8323e64d4fd0865d30766169a541256002023f65fb0d9d7271a3624cb4` |
| source-input manifest before | `18d88c084212a95a2cf14745a72b2e7d4abb6e0d22fa31310b8658e6c0915600` |
| source-input manifest after | `18d88c084212a95a2cf14745a72b2e7d4abb6e0d22fa31310b8658e6c0915600` |
| recorded XSim commands | `1558b2bca8169bab4d27253c79707a2e942db2c99e942c40d44f32f11548ced8` |
| shadow-chain RTL | `4820177d6c52021cf0851b4b594deb607acf9045498399ddde303fa3dad65b2f` |
| matrix testbench | `fa69907d394fa8259080c89f121189d61dabeb1b9f158c339bc41c1b6ff80fb8` |
| matrix runner | `9314b320189e0afc190c9f9ac0e8d81931eafe31827e679a00d7faa9ec3421c4` |
| primary analyzer | `b2554dd61a7054c9f0846a08481c1a3f1ff327733be6a98ad7c33dae29f67b69` |
| corrected known/X analyzer | `7ed669a8134d785180e8b03135956b5081deb08df3a6dd183371821277544531` |

Stimulus size: `100608` beats, `1264617` bytes. The corrected
`post_analysis/known_value_002` output supersedes `known_value_001` only for
label precision and classifier robustness; the first output remains preserved.
