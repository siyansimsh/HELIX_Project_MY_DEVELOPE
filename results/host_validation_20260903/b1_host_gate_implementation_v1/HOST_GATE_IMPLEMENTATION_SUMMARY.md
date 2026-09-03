# HELIX exact-4900 B1 Host-only gate v1 — implementation summary

## Outcome

`PASS_HOST_ONLY_B1_READY`

This result approves and freezes the B1 metric thresholds and proves the Host
contract gate. It is not B1 live authorization, exact-4900 received-grid
evidence, hardware access, or RF transmission.

The versioned executable is a standalone C++ validator. It does not link the
HELIX library and has no socket, IP-address, board-constructor, waveform-load,
or TX dispatch path. `--dry-run` is mandatory. Unsupported options including
`--ip`, `--live`, `--execute-live`, and `--preflight-only` fail closed.

## Frozen contract

- Protocol: `helix-exact4900-b1-1plus5-v1`
- Profile: `4p9_qpsk_n145_r490_bw_low_tx7_2x_rx7_2x_b1_v1`
- RF/PHY: exact 4900 MHz, `BW_MODE_LOW`, QPSK, n145, rate 490/1024,
  TX7.2x to RX7.2x, conducted
- Fixed path loss: 20 dB, descriptor
  `lab609_fixed_20dB_dc8GHz_50ohm_reused_owner_attested`
- Sequence: one warmup plus five measured; at most one future live process
  attempt; require-all
- Grid/transport: 97,440 bytes, 12 datagrams, UDP MSS 8192
- RFDC: one program pass, 100 ms settle, future readback mandatory
- RX-visible startup, rearm, per-packet reinit/reconfigure, alternate ordering,
  pre-arm, and CE/energy/CFO/pre-CE metadata diagnostics: all disabled
- Approved policy: `PREDECLARED_APPROVED`, scope
  `THRESHOLDS_AND_HOST_GATE_ONLY_NO_LIVE_RF_AUTHORITY`, and
  `live_tx_authorization=false`

## Verification

- Focused CTest: 1/1 PASS. The test includes a Host-only positive receipt,
  immutable-receipt behavior, all CLI contract discriminators, old A1 profile
  rejection, policy path/SHA/status checks, and a content-mutation matrix for
  profile/BOOT/analyzers/PTRS/A2/threshold/attenuator/1+5/grid/RFDC/approval
  bindings. Every dynamic invocation retains `--dry-run`; the historical
  live-capable runner is never invoked.
- Network syscall trace: the successful trace contains only process exit status
  and no `socket`, `connect`, `sendto`, `recvfrom`, ICMP, or other network call.
- Link audit: the binary links only libc/libm/libstdc++/libgcc and the dynamic
  loader; it does not link HELIX.
- Receipt: `network_access=false`, `hardware_access=false`,
  `rf_transmission=false`, `live_authorization=false`,
  `live_execution_possible=false`, and `hardware_dispatch_capability=false`.
- The first sandboxed trace attempt was rejected by the environment's ptrace
  policy before gate execution. Its 395-byte terminal log and zero-byte trace
  are preserved as failed diagnostic evidence. A separately reviewed trace
  invocation then completed successfully; nothing was overwritten.
- HELIX firmware's lack of ICMP response is recorded; ICMP was not attempted or
  used as a reachability criterion.

## New implementation/evidence hashes

| Artifact | SHA-256 |
| --- | --- |
| Host gate source | `81291b2ad2f8d37b474cadbb6d5b4ae485b80df160059b7f7828fabb86916c5e` |
| Focused test source | `8b4d28700850aadb0a7f568825876239c560fd57b760e7e52ac45f8765db7dc3` |
| Host gate binary | `594ca8e64fb6a9e668b2c2af5e6791a1c46cdf36a15b1dae9292f907a8fca1ba` |
| Approved policy | `ff9ec9f550141e6feeca3eae48e3c68ddd26c438de399845c0b5d3c805dc6ddf` |
| B1 profile | `bd07043a3e1a75d01dbc0451f7169ff31c4f2dbf5b1393720a6d9f347c903f5d` |
| Combined metrics/acceptance analyzer v2 | `3c8d1188539d5299d4ef12f012b9f23879f5b18a8eb3f612ed19fef40beb001d` |
| Host gate receipt | `7ed0c5d893ff444ebc6fba54a9e14d05ae56debf06e3179cf282a074f04f2db1` |
| Executed command | `f7e32b752828d4585b67cf1fcd055c84b1c33532d29f06253905cd61f68857c2` |
| Successful network trace | `f3fef2329edefa8dd6b3a24720fb6f63923119c421730b4df9abec67da73947a` |
| Successful terminal log | `944b31100f8739bbd5dd7e3b9d71b4b5d351e73d44b6a0298ae6a028f4ab4b42` |
| Focused CTest log | `52edd0e3b79665a1dffe72865878227e3f67ead7e1dd5d6a1cc7ea58749a6b6c` |
| CMake configure log | `873307e56fed40ce263f61cfec2a08d44e96f56c1456708de7cd3c7b7c6415da` |
| CMake build log | `7d068ded541a0b8478053d21905846bd94ea256e2bfc7e314804591f9e22a2d5` |
| `ldd` link audit | `a95842d4173914a260120e1068ea0d386fb547263984cf7608b627b24588d9fe` |
| `readelf -d` link audit | `82d15c2995df518155dba7b867c7c81d577a3f2226ac138b176359a5a426a2f2` |

## Preservation check

| Historical artifact | Preserved SHA-256 |
| --- | --- |
| `build/experiment_runner` | `d34d02b26268e2280127e03453cd56615109f8075e9253d48bf248b715ba143a` |
| A1 exact-4900 Host profile | `711b4650e13a81dbb3f49f9f10bd9630e8a4b8d27a520cc577d6f48ef96bbba9` |
| Threshold proposal v1 | `6c42dd70953a2a91e5c28c6d353454fed55fb4d6354d46772eb7e61bd3aafabf` |
| Threshold proposal v2 | `ca7e82726d587afbb7a29b83ae43e6ce1e38b951b3ae373a2fd3c973713eda70` |
| A2 TX-off receipt | `277361d8b3ded70c21a11171a6ff12ab46d8ea2d967e409f92b956b7df6a7939` |
| A2 TX-off manifest | `441ec857f30d1df5c1c4b8ae52288f7d5327c07d1d798a212fc70a8026a84f0c` |

The build was isolated under this versioned result directory. No existing
runner/profile/policy/receipt was overwritten; no FPGA, RTL, Vivado, XSA,
Vitis, bitstream, or BOOT artifact was changed or deployed.

## Stop state

`SEPARATE_LIVE_APPROVAL_RECEIPT_REQUIRED`

No live-capable runner or approval receipt was created. A future live path must
separately validate a one-shot `HELIX_B1_LIVE_APPROVAL_V1` receipt and consume
its unique authorization ID before any hardware constructor. That work remains
outside this Host-only authorization.
