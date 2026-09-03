# HELIX exact-4900 B1 Host gate implementation V2

Date: 2026-09-03 (Asia/Taipei)

## Outcome

`b1_exact4900_host_runner_v2` passed the focused Host-only gate. It is a
standalone contract validator: it does not link HELIX, contains no hardware or
RF dispatch path, and was executed only with `--dry-run`. The resulting receipt
has `status=PASS_HOST_ONLY_B1_READY` while keeping `live_authorization=false`,
`hardware_access=false`, `network_access=false`, and
`rf_transmission=false`. A separate live approval receipt remains mandatory.

V2 closes the V1 trust-root gap by requiring the computed artifact hashes to
equal immutable hashes compiled into the binary. Supplying a replacement file
together with its newly computed CLI hash is therefore rejected.

## Compatibility decision

The receipt intentionally retains
`receipt_kind=HELIX_B1_EXACT4900_HOST_GATE_V1` and `schema_version=1` so the
existing acceptance analyzer can parse it. The new
`implementation_version=2` and `trust_anchor` object unambiguously record the
stronger validator and its canonical roots.

## Canonical trust roots

- Approved threshold policy SHA-256:
  `ff9ec9f550141e6feeca3eae48e3c68ddd26c438de399845c0b5d3c805dc6ddf`
- Exact B1 profile SHA-256:
  `bd07043a3e1a75d01dbc0451f7169ff31c4f2dbf5b1393720a6d9f347c903f5d`
- Canonical decoder self-test SHA-256:
  `1760499412afdd2875771da519798c4322968802eef9ab53e15505852475d31f`
- Waveform catalog SHA-256:
  `152f4b5b0643313b6ca7d6e25b387687b25a2472ad2cb2a4eb3a4a5195f323a2`
- Canonical Split 7.2x decoder SHA-256:
  `69e6a067c6d988cd1de6b4b1a27f8d08ddf1210160ccec742fdc7801fba1eb1d`
- Golden BOOT SHA-256:
  `0da7ec420dbfca589da2d805291a90c3e810484370ade65ecd96015a1112793c`

The decoder self-test semantics were parsed and checked: schema 1, PASS,
canonical analyzer binding, five QPSK packets, five CRC passes, zero wrong
bits, strict-run PASS, five channel products, and overwrite-guard PASS. The
five archived raw Packet_0..4 fixtures were independently hashed against the
self-test entries. The P02 construction record is retained as
`packet_decode_evidence=false` and is not promoted to B1 evidence.

The catalog was parsed as a lineage anchor. It uniquely binds the exact A1
4900/BW_LOW/QPSK/n145/r490/TX7.2x/RX7.2x/97440 profile plus the canonical
SSB/TX/source-cell artifacts. It does not contain the B1 profile directly and
does not directly bind the exact B1 MAT. The exact B1 MAT
`1c8d4efc12c51062ea94f7ceb9ba7ceee32eb0914c479ad931f41d43a1d65336`
is bound by the B1 profile only; the catalog's legacy MAT is treated only as
source lineage.

## Focused validation

CTest result: `1/1` PASS, zero failures (0.73 s). The test harness covers the
valid canonical contract, immutable receipt behavior, frozen V1 preservation,
source-level no-network constraints, and these trust-root attacks:

- policy replacement with a matching caller-supplied SHA;
- profile replacement with a matching caller-supplied SHA;
- synchronized policy + profile mutation with synchronized CLI hashes;
- alternate decoder self-test with its self-signed SHA;
- alternate waveform catalog with its self-signed SHA.

All dynamic invocations were `--dry-run` and used only the V2 Host validator.
No live-capable runner was invoked by this test.

The successful `strace -f -e trace=network` evidence contains only normal
process exit and no network syscall. `ldd` and `readelf -d` show only standard
runtime libraries and no HELIX dependency. HELIX ICMP was not attempted (the
firmware is known not to answer ICMP).

## Versioned artifacts and evidence

- Source `experiments/b1_exact4900_host_runner_v2.cpp`:
  `736399331cb30c92ab32acf94c44191f058c7c5088fc18593a58896fff14a5fe`
- Focused tests `tests/b1_exact4900_host_runner_v2_tests.py`:
  `28e1294bba8692674dda0871fb258bad931a8abe5f755d40321e77211844dbef`
- Standalone binary `build/b1_exact4900_host_runner_v2`:
  `8c38be47b711cf29ba38080e4b261fd2757c43904ac2f2f7e5a8c87125bebe4d`
- Host gate receipt `evidence/B1_HOST_GATE_RECEIPT_v2.json`:
  `96e23081909af8fee5a6ffb759ee2e4a7d9b2cd0bba5000e79d4fbbb83fe2685`
- Complete historical invocation `evidence/executed_command.txt`:
  `5f5d5f970a41fd7f64892681db1a5114290423de19e0fb676c7120af207f1460`
- CMake configure log `evidence/cmake_configure.log`:
  `578cf4a429ec67f1cfb0e7ebffe0d20c5db3e8c29d3be8e8ea9e64cfd7abcf90`
- CMake build log `evidence/cmake_build.log`:
  `d9009a76f857b3b67fce8ed594d3701ea3fb39c06e40c13c05078290e0d48d4c`
- Final CTest log `evidence/ctest_host_gate_v2_final.log`:
  `1fce6cea9fa15c27a2b11bc6b721a71500db67dc9e1b3a30e83abaeeda31e4c8`
- Successful terminal output `evidence/host_gate_terminal_success.log`:
  `28b73f4d236fc1c0f29578c16eb550493a3e2c18bb977af012ece1c18d6e3337`
- Network syscall trace `evidence/network_syscalls_success.trace`:
  `f7cabb78bb5dae4825763ecf12486ad459413b542f3f7be12c418049097dbb8d`
- LDD audit `evidence/ldd_link_audit.log`:
  `4fbc448f33083dbb0d1774b4bd0412847a960e94dcc4674f2823643bae6d3cd2`
- Readelf audit `evidence/readelf_dynamic_audit.log`:
  `45004ad4d1bc42ea437febfe19f4062b0a37df2b697a5d7ef5009a5a3db9ce3f`

All paths above are relative to
`results/host_validation_20260903/b1_host_gate_implementation_v2/` except the
source and test paths.

## Preservation checks

- Existing `build/experiment_runner` stayed at
  `d34d02b26268e2280127e03453cd56615109f8075e9253d48bf248b715ba143a`.
- Frozen V1 source stayed at
  `81291b2ad2f8d37b474cadbb6d5b4ae485b80df160059b7f7828fabb86916c5e`.
- Frozen V1 binary stayed at
  `594ca8e64fb6a9e668b2c2af5e6791a1c46cdf36a15b1dae9292f907a8fca1ba`.
- Frozen V1 receipt stayed at
  `7ed0c5d893ff444ebc6fba54a9e14d05ae56debf06e3179cf282a074f04f2db1`.
- Existing A1 exact-4900 Host profile stayed at
  `711b4650e13a81dbb3f49f9f10bd9630e8a4b8d27a520cc577d6f48ef96bbba9`.
- Frozen threshold proposals V1/V2 stayed at
  `6c42dd70953a2a91e5c28c6d353454fed55fb4d6354d46772eb7e61bd3aafabf`
  and
  `ca7e82726d587afbb7a29b83ae43e6ce1e38b951b3ae373a2fd3c973713eda70`.
- The policy, B1 profile, canonical self-test, catalog, BOOT, A2 receipt, and
  A2 manifest were read and hashed; none was rewritten by the V2 gate work.

This is Host-only readiness evidence, not B1 live evidence and not authority to
connect to `192.168.5.128` or transmit RF.
