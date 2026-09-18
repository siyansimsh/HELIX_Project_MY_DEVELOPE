# B1 Host-gate pre-change snapshot

Created before the versioned B1 Host-gate implementation. These are preserved copies; no source, binary, or active environment was moved or deleted.

| Artifact | SHA-256 |
| --- | --- |
| `experiment_runner_A2_d34d02b2` | `d34d02b26268e2280127e03453cd56615109f8075e9253d48bf248b715ba143a` |
| `experiment_runner_pre_B1_host_gate.cpp` | `46808a32a9e46e099bc8cb71077404f4088a83afcfb58028befce93b55a53ee0` |
| `CMakeLists_pre_B1_host_gate.txt` | `467801442363c0ffeae05be7e751af99556d1b18ea041169cbbd7cd099fb7b0b` |

The A2 runner copy retains its executable mode. Its hash is identical to the runner pinned by the A2 TX-off receipt. Future B1 builds must use a distinct target/output path and must not replace the existing `build/experiment_runner` artifact.
