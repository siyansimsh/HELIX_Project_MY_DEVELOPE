# Native Ethernet RX control and Context platform candidate

This is the next integration stage after the source975 standalone RX admission
model. Its full-platform, physical clock, DMA, timing, video, and coherent-RD
qualification remains incomplete. Read `CURRENT_STATUS.md` for the current run
and outcome; a prepared fixture or a successful elaboration is not acceptance.

## Candidate and control path

The isolated `ps_context_data_mac_island.sv` retains one original
`eth_mac_10g_fifo` and three completion owners: HRT control replies, constructed
legacy Ethernet, and RXM1 data. The original `ps_data_mac_island.sv` and its
outer legacy/TX wrappers remain separate. The source988 candidate adds
`ps_context_legacy_bulk_raw_island` and `ps_context_bulk_platform_island`,
which preserve the original stream engines, ARP/state machine, bulk paths and
PFS1 fence around this Context core. Their accepted native fault model is
`results/rx_context_outer_mac_fault_004/TERMINAL_ACCEPTANCE_001.json`.
The complete SDK normal flow and simultaneous RX/TX remain separate gates.

The new candidate uses `rx72_guarded_core_wrp` and
`rx_window_context_admission` with the source975 admission receiver. Context is
captured at a source-window event, retained, and consumed by the corresponding
output SOF. There is no direct dependency on the current input metadata at
output retirement. A source token ordinal identifies the association.

The native fixture exercises this path for **every RX register operation**:

```
fresh HRC -> Ethernet/XGMII RX -> actual MAC -> HRE
    -> retained C dispatcher -> AXM callbacks -> PS AXI model -> RXS1
    -> actual C HRT -> reply serializer -> same MAC TX -> HWE wire completion
    -> C retirement -> explicit fake DMA IOC
```

Configuration and observer requests use the same ingress. The symbolic windows
are unchanged, so the existing native C binary can be retained after checking
its compiled C/header inputs:

| AXM window | Target |
| --- | --- |
| 1 | FCG1 configuration bridge |
| 2 | RXS1 admission receiver |
| 3 | ISQ TX-event observer |

Files remain simulator IPC at the native callback/PS bus and stimulus boundary.
The C dispatcher and protocol decisions are actual retained native code, but
the PS bus master, DMA completion, cache behavior, and interrupt handling are
models. No physical MMIO operation occurs. Native boot/bind calls initialize
the modeled backend directly; RX PREPARE/START/STOP, bank reads, and releases
must all use fresh Ethernet transactions.

The fixture's external `data_release_request` remains an explicit upstream
reset seam after a completed native SEAL reply. It does not prove integration
of the production outer reset/state machine. Idle IPC can pause model clocks;
the RF source clock stays enabled throughout active source processing until
the input is complete and all twelve RXM1 MAC TERM events have occurred. This
does not qualify a physical clock or a production 25 ms deadline.

## MAC clocks and RX status

The original MAC's TX and logic clock are the same modeled `udp_clk` (6.4 ns).
RX has an independent 8.2 ns clock. Existing MAC RX data FIFO and status
synchronizers are retained. The five exported status ports already belong to
the logic clock domain; the new status guard does not add another CDC.

`mac_rx_status_guard.sv` records separate saturating 64-bit event counts for
bad frame, bad FCS, overflow, FIFO bad frame, and FIFO good frame. Concurrent
bad-frame and bad-FCS pulses may describe the same frame, so these counts must
not be added and labeled unique failed Ethernet frames.

| Guard fault bit | Meaning |
| --- | --- |
| 1 | Bad-frame event |
| 2 | Bad-FCS event |
| 4 | RX FIFO overflow event |
| 8 | RX FIFO bad-frame event |
| 16 | Counter exhausted; no wrap |
| 32 | Runtime UDP reset observed after arming |
| 64 | Valid reset lifetime lost after arming |

Cold invalid-lifetime transitions are ignored before initial arming. A runtime
reset is retained even if the logic clock is stopped during the pulse. Reset
or lifetime loss preserves the valid count prefix and prevents later status
transitions from being adopted as a new valid lifetime. Restoring an external
valid signal cannot clear the sticky fault.

The candidate connects the fault into control ingress cancellation, HWE
attachment admission, HWE source diagnostics, and the existing registered UDP
fault-to-RF synchronizer. Actual-MAC FCS, reset, overflow and saved active-capture
fault evidence for source983 is described below. Previously committed output
may drain in the core-only candidate. The new outer wrapper also includes the
sticky guard directly in existing PFS1 UDP cause bit6; RF cause bit10 includes
Context/input admission faults. PFS1 bank layout and the native HPF/HFS ABI
are unchanged. The outer platform fault fence closes its digital reset gates;
this does not establish a physical RF_STOP.

## Evidence and acceptance

The source983 status guard has nine independent-lifetime unit cases and
74 assertions, with four actual origin `WAIT_RETURNED` zero witnesses including
the worker. See `results/mac_rx_status_units_001/QA.json` and `RECEIPT.json`.
These units do not qualify the integrated MAC or platform.

The first native model attempt, `results/rx_context_native_001`, failed before
simulation because the copied recipe omitted a retained vendor include header.
Its receipt is preserved. Preparation002 copies the already pinned `.vh`
headers, without changing source983 or the original preparation.

The subsequent run, `results/rx_context_native_002`, failed. Its START bank
contained `0x283` (PREPARED still set, RUNNING absent), and a shorter independent
PS AXI model reproduced an unknown bit in the sticky session fault register.
The zero simulator exit code did not mean PASS: the batch loop had continued
model time after `$fatal`, and the native actor later timed out. The recorded
FFT and Context traces from that failed execution do not qualify a healthy
data path.

An A/B test retained the identical AXI fixture and changed one executed design
input: the existing three-stage `final_cdc` now explicitly sets
`INIT_SYNC_FF=1`. The passing probe has session faults zero, START flags
`0x285`, RUNNING one, and five actual origin `WAIT_RETURNED` zero witnesses.
See `results/rx_context_native_correction_001/CDC_INIT_AB_ACCEPTANCE_001.json`.
This identifies this candidate's four-state HDL startup issue; it is not a
physical FPGA metastability result or an RF root-cause conclusion. The CDC
stage count and source-register setting are unchanged.

The native fixture now latches failure, reports unknown fault state, and
requires the exact PREPARE/START/STOP bank flags. Its new batch driver stops on
the failure latch and requires a clean final marker. The corrected full run
is `results/rx_context_native_003`; `TERMINAL_ACCEPTANCE_001.json` records PASS:
137 fresh controls, three RXS1 banks, 12 RXM1 packets and the exact 97,440-byte
tap-to-Host grid, with seven actual origin waits returning zero. Its 29,517
callbacks contain no unknown fault state or nonzero healthy fault. All six
UInt64 Context fields exceed 2^53. The source file count remains 983, but the corrected wrapper and two
test files have new hashes; the earlier whole source bundle is different.
The two actually executed MAC status guard unit dependencies remain identical.

The old five-case preparation under
`results/rx_context_native_fault_preparation_001` remains bound to the earlier
bundle. The current-bundle replacement is staged under
`results/rx_context_native_fault_preparation_002`, including actual RX XGMII
playback observation and an independent analyzer. It retains the corrected
failure latch and rejects unknown fault state even after intentional error
injection. Its preparation method requires the complete `_003` healthy
receipt and actual parent waits before any fault-model execution. All five
cases have completed; `FIVE_CASE_ACCEPTANCE_001.json` seals their 35 actual
origin waits returning zero and no remaining owned processes. Case5 uses the
later drain fixture from `rx_context_native_fault_drain_preparation_001`.

| Completed actual-MAC case | Guard mask | Lifetime mask |
| --- | --- | --- |
| One bad-FCS XGMII frame | 11 | 0 |
| RX reset pulse while UDP clock is stopped | 64 | 2 |
| UDP reset pulse while UDP clock is stopped | 96 | 1 |
| RF reset pulse while UDP clock is stopped | 64 | 4 |
| 256 valid frames with legacy RX backpressure | 4 | 0 |

Each case has one actual native control reply before injection, checks
that its completion prefix remains intact, and sends another valid frame after
the fault. A poisoned lifetime must retain its earlier valid event count;
ordinary MAC error faults can continue to count known valid MAC status events.
No extra HRE may be emitted. Congestion checks conserve valid-frame commits
plus overflow drops: 148 good commits + 110 overflow events = 258 frames,
including the prefix and post-fault frame. All 146 admitted legacy frames
drained, the later HRC was positively observed as dropped, and raw RX became
idle. These cases have no FFT source inputs and do not exercise
native supervisor fault handling or physical RF_STOP.

The complementary active-capture fixture is staged under
`results/rx_context_active_mac_fault_preparation_001`. It retains all fresh
native PREPARE/START controls, waits for 1,000 actual capture words, and injects
one bad-FCS frame through the original MAC. The RF source clock continues
through the complete arithmetic FFT input. The oracle requires zero
RAM writes after the observed RF-domain MAC fault, one retained aborted
epoch/sequence, and no partial grid output. It binds the source-window token,
SOF, and actual stored producer header by identity. The model completed in
`results/rx_context_active_mac_fault_001`: 90 native transactions, 15,360 input
words, 12,180 tap words, capture-word1000 injection and 1,045 RAM writes before
fencing. Faults were guard11/session8/Context16/producer128, aborted epoch/seq
were1/1, and post-fault RAM writes, selection and partial RX packets were0.

The original execution receipt remains **FAILED** because its analyzer read
`tick_domain` and `faults` at bytes96/100. Those bytes hold grid size/payload
offset; actual RXM1 fields are at112/116, consistent with the producer and Host
schema. No RTL, protocol, trace, original receipt or model execution was
changed. The full corrected analyzer ran once on the same saved data in
`results/rx_context_active_mac_fault_reanalysis_001` and passed; see
`TRACE_ACCEPTANCE_001.json`. Preserve the actual wait codes: original worker1,
compile/compile/elaborate/simulator/C actor0, original analyzer1, corrected
saved-data analyzer0. This is corrected trace acceptance, not seven original
successful waits. Native supervisor fault handling, physical RF_STOP, applied
epochs, and phase coherence were not exercised by that active-capture case.

The native oracle requires at least 137 fresh control transactions, all RX
operations through Ethernet, three complete RXS1 banks, no direct RX-register
bypass, and a retained native binary with no prebuilt request/reply replay. The
same-transaction HWE bank reads and ACK ordering remain mandatory.

At the data boundary it requires 15,360 SSR2 input words, 12,180 selected output
words, twelve RXM1 packets, and a 97,440-byte reconstructed grid identical to
the actual tap. A grid contains 14 symbols, each with 870 packed SSR2 words
(1,740 complex active bins). The modeled Context uses all six 64-bit fields
above 2^53. Its source-window and SOF records must have the same token ordinal
and all 512 Context bits must match. All twelve received packet Contexts must
equal that retained Context exactly. These are TB assertions, not measured
ADC ticks, applied synchronization/CFO/CPE/NCO epochs, or RF phase coherence.

Healthy ingress additionally requires exactly one observed MAC good-frame
event per fresh HRC transaction and no RX error-status faults. Ethernet FCS,
IP/UDP checksums, lane ownership, MAC TERM prefixes, native responses, and grid
identity are checked separately. CB/TB CRC evaluations remain zero here.

The accepted source988 outer model injects an actual MAC error after one fresh
native reply, with a second SDK RX armed and no receive IOC. Its 429 callbacks
contain no unknown fault state. PFS1 IRQ/snapshot triggers actual C HSC/HFS
stopping: the fault status is read in callback390 and both SDK channel stop
writes occur at device event ordinals50/52, before nonce callback391 begins.
The model observes two stable dual-Halted sweeps, no rearm, one retained HRE
(12 actual handshake beats) and one retained successful native completion.
The immutable PFS1 bank retains enqueued/completed owner prefixes `[1,0,0]`.
There are nine actual origin waits returning zero and no remaining processes.

The guard ends at107: the original FCS-related11 plus reset/lifetime96 caused
by the outer fence. PFS1 first causes are192 (event-source bit6 and ingress
bit7); raw external reset faults are0. These category bits and coincident MAC
error ports do not represent additional failed frames.

Failed attempts remain separate: outer001 lacked the FIR `.mif` in its workdir
and never started the C actor; outer002 stopped before worker admission because
a local command-plan copy was absent; outer003 passed compilation/elaboration
but had a wrong test oracle requiring resettable ingress counters to stay1
after fencing. The correction changed only the testbench and analyzer, adding
monotonic actual HRE handshakes and separate pre/post-reset counters. Actual
production RTL and C were unchanged. Outer004 verifies pre-reset counters1,
post-reset counters0, exactly one observed HRE and one RX DMA packet.

The complete TX DSP hierarchy is instantiated but has no source input in this
fault case. Acceptance does not qualify the full SDK upload/TX path or
simultaneous active FFT fault handling on the new top.

The retained native build manifest contains a historical replay descriptor.
The new runtime manifest explicitly leaves it as provenance and sets
`control_replay=None`; the actual integration constructs HCT/AXM with fresh
callbacks and records requests, replies and actual MAC bytes. The binary is
unchanged. Preparation001 stopped before any compiler/model because it had
incorrectly required the historical manifest field itself to be null; the
separate preparation002 records this distinction.

Full outer ARP and state-machine/TX SDK normal flow, combined RX/TX, and new
mapped CDC/timing evidence remain required. All existing source983 hashes
are unchanged by the five added outer RTL/test files. Qualification of that
prior bundle does not qualify source988. The source975 standalone route result
cannot qualify this new top.
Original P3 DCP reopen budget remains zero. No board, deployment, RF, or wiring
operation is authorized by these offline results.
