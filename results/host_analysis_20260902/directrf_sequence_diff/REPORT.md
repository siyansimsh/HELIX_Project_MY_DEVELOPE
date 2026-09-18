# HELIX DirectRF source flow vs. B-series generic runner

Date: 2026-09-02  
Scope: offline source/result audit only. No RFSoC socket was opened, no board
command was sent, no production code or RTL was changed, and no live RF
transmission was performed.

## Executive conclusion

The B1/B2/B3 difference is **not explained by a deterministic profile or
artifact difference**. A leaf-level comparison of the three manifests found
the same PHY/RF/streaming controls, the same BOOT receipt/hash, the same runner
binary, the same SSB/TX/reference hashes, and byte-identical RFDC and 28-register
PL readbacks. The differences are run labels, timestamps/result paths, the
runner-generated process identity, and cumulative NIC counters.

The result evidence instead contains two different failure populations:

1. B1 is a run-wide invalid state: 0/20 CRC, BER about 0.499, with all three
   decoder-defined active sections wrong in every packet.
2. B2 and B3 are mostly canonical: 18/20 and 19/20 CRC, with only B2 packets
   7/8 and B3 packet 1 failing in the strict third-section pattern documented
   by the separate RX6 C=3 audit.

That distinction matters. A single deterministic `n_re`, code-rate, waveform,
LDPC packing, or fixed register-value error cannot naturally produce B1, B2,
and B3 under the byte-identical inputs and readbacks. B1 is most compatible
with a **run-level acquisition/start-state failure** whose state persists while
RX remains continuously enabled. The B2/B3 isolated third-section failures
are a different, later boundary and must not be used as proof of the same
mechanism.

The source comparison does find real host/firmware contract weaknesses:

- Original examples call `set_scheduler_options()` while B1/B2/B3 set
  `realtime=false`. This is only an **attempted** scheduler difference: the
  present binary has no file capability, `ulimit -r` is 0, and preserved runs
  report `SCHED_FIFO` failing with `Operation not permitted`. CPU affinity may
  still have taken effect, but the source path was not proven real-time.
- The generic runner programs RFDC before loading SSB and gives zero explicit
  post-SSB delay; both original source flows load SSB first and leave a later
  frequency-programming/settling interval before priming.
- B1 packet 0's NIC accounting window contains about two waveform sends' worth
  of TX traffic, unlike B2/B3. This is consistent with delayed warm-up egress
  crossing the zero-settle first-packet boundary, but it does not prove that
  the runner invoked a duplicate transmit.
- Firmware acknowledges `triggerTX` before it clears/programs/triggers the PL
  stream manager. Host waveform datagrams may therefore start before the
  hardware arm has actually completed.
- Firmware acknowledges `triggerRX` immediately before its final trigger
  write. The host sees an ACK, not an end-to-end proof that the PL accepted the
  trigger.
- Most configuration and `enableRX` commands are fire-and-forget; later reply
  commands serialize firmware execution, but do not prove analog settling or
  internal acquisition/decoder state.

One apparent issue is **not** supported as the B1 cause: `loadSSB` sends an
early ACK, but the firmware control loop is single-threaded. It cannot process
the following `triggerTX` command until the SSB UDP receive and LBM DMA handler
has returned. The warm-up `triggerTX` reply therefore acts as an indirect
completion fence for `loadSSB`. There is little post-load margin in B, but this
is not evidence that the first trigger overtook an unfinished SSB DMA.

The audit therefore supports a host/control-sequence discriminator using the
known-good BOOT before any further RTL change. It does **not** justify another
speculative RTL edit or BOOT build.

## 1. Evidence set

The B-series result root is:

`results/operator_campaigns/20260901/B01_2p4_rx6_sdboot_known_good_3x20/`

| Repeat | Start | Transport | CRC | Aggregate BER | Failure phenotype |
| --- | --- | ---: | ---: | ---: | --- |
| B1 | 23:03:48 | 20/20 complete | 0/20 | 0.4989328 | all three active sections wrong for all 20 |
| B2 | 23:14:54 | 20/20 complete | 18/20 | 0.0138509 | packets 7/8: strict section 3 |
| B3 | 23:22:09 | 20/20 complete | 19/20 | 0.00706845 | packet 1: strict section 3 |

All 60 measured receives are exactly one 2,904-byte UDP datagram. They contain
no truncation, receive desynchronization, socket-overflow delta, NIC drop,
receive failure, or missing packet. This excludes a host short-receive as the
reason B1 decodes near random.

The detailed byte-level phenotype is established in
`docs/RX6_C3_OFFLINE_ROOT_CAUSE_REVIEW_20260901.md`; this report does not infer
an FPGA internal code-block name from the host-side section boundary.

## 2. B1/B2/B3 fixed controls are equal

The campaign freezes the following values in
`experiments/campaigns/20260901/B01_2p4_rx6_sdboot_known_good_3x20.sh:119-160`
and the profile in
`experiments/campaigns/20260901/B01_2p4_rx6_sdboot_known_good_3x20_profile.json`:

- 2.4 GHz MFB conducted path, fixed 20 dB/50-ohm attenuation;
- BW_HIGH, QPSK, `n_re=145`, `490/1024`;
- TX7.2x to RX6, 1 RX-disabled warm-up plus 20 measured packets;
- one RFDC pass, 10 ms after the zone stage and 10 ms after the NCO stage;
- generic order, zero post-SSB delay, zero initial-RX delay;
- no RX-visible startup capture, no pre-arm, no per-packet reset/rearm, no
  metadata;
- 100 us inter-packet sleep;
- the same known-good BOOT receipt and the same runner/SSB/TX/MAT/catalog/
  post-decoder hashes.

A recursive leaf comparison of the three live manifests found functional
values equal. Differences were limited to:

- `experiment_name`, timestamps, output paths and saved file paths;
- `control.boot_session_id`, explicitly labeled as a host-generated process/run
  identity rather than a physical boot identity;
- monotonically increasing cumulative NIC byte/packet counters.

The RFDC raw-register objects and all 28 PL readback entries are equal and pass
in all three manifests. This establishes register-image equivalence for the
registers actually read. It does **not** prove analog RF output, a mixer update
event, PSS/timing lock, the SSB RAM contents, or SD-FEC internal state. The B
readback set also did not include the RX LDPC configuration bank; that is the
subject of the separate LDPC delivery audit.

## 3. Exact sequence comparison

There are two useful source references, and they must not be conflated:

- `examples/loopback_test.cpp` is the compact original 2.4-GHz-style HELIX
  loopback sequence.
- `examples/directrf_OTA_loopback_test.cpp` is the later DirectRF 5.25 GHz
  sequence with explicit Nyquist programming, two RFDC passes, and long waits.

The B-series uses `run_loopback()` in
`experiments/experiment_runner.cpp:4937-5311` with the generic branch at
`4973-4976`.

| Stage | Original `loopback_test.cpp` | DirectRF source example | B generic runner |
| --- | --- | --- | --- |
| Host scheduling | calls `set_scheduler_options()` | calls it | skipped because `realtime=false`; source `SCHED_FIFO` was not actually permitted in preserved runs, while CPU affinity may differ |
| Socket creation | HELIX constructor binds data/control/metadata sockets | same | same |
| Initial platform reset | constructor calls `initPlatform` | same | same |
| First RX disable/reset | `configure_radio()` disables RX once | same | `configure_digital_platform()` disables once, then `configure_radio()` disables a second time |
| Stream/PHY config | stream parameters, then radio config | same | same effective config, with extra leading disable/reset |
| SSB order | SSB before frequency command | SSB before RFDC programming | RFDC programming/readback before SSB |
| RFDC/settle | one `set_freq_band`; 10 ms explicit wait before prime | 2 passes; each has 100 ms after zone and 100 ms after NCO; then 10 ms | 1 pass; 10 ms after zone and 10 ms after NCO; then readbacks; zero explicit delay after later SSB load |
| Prime | one TX while RX disabled | one TX while RX disabled | one configured warm-up TX while RX disabled |
| Initial RX | enable once | enable once | enable once; zero explicit settle |
| Measured ordering | TX, then `receive()` | TX, then `receive()` | TX, then `receive()` |
| Per-packet reset/rearm | none | none | none in B |
| Inter-packet delay | 100 us | 100 us | 100 us |
| Final state | disable RX | disable RX | disable RX, including exception fail-safe |

Source anchors:

- scheduler, configuration, SSB, frequency, prime and measured loop in
  `examples/loopback_test.cpp:22-80`;
- DirectRF ordering and waits in
  `examples/directrf_OTA_loopback_test.cpp:86-170`;
- double-disable generic configuration in
  `experiments/experiment_runner.cpp:4850-4863` and
  `lib/radio_control.cpp:419-425`;
- generic/direct ordering split in
  `experiments/experiment_runner.cpp:4962-4994`;
- warm-up, continuous RX and measured loop in
  `experiments/experiment_runner.cpp:5029-5301`.

`set_scheduler_options()` (`examples/helpers.cpp:221-234`) does not fail the
run when affinity or `SCHED_FIFO` setup fails; it only prints an error. Offline
checks on 2026-09-02 show no capability reported by
`getcap build/experiment_runner` and `ulimit -r` equal to 0. Preserved logs such
as `results/manual_ota/20260730_001332_2p4_qpsk490_tx7_2x_rx6_continuous_pilot1/run.log`
contain `Failed to set process priority: Operation not permitted`. Therefore
`realtime=true` proves that the helper was called, not that FIFO scheduling was
effective. Any future comparison must record the effective policy after the
call. This audit does not rank effective real-time scheduling as a high-weight
B1 cause.

### Meaning of the extra generic RX disable

`enableRX(false)` pulses `HARD_RESET_RX` for 10 us in
`arm_baremetal_app/rx_driver.c:12-20`. The generic path sends it once before
stream configuration and a second time inside `configure_radio()`. The original
examples only get the inner disable.

This is a real deterministic flow difference, but it is identical in B1, B2,
and B3 and occurs before all RX configuration writes. It is therefore not by
itself an explanation for their different outcomes. It does show that the B
path is not instruction-for-instruction identical to the original source.

## 4. Command-completion semantics

The firmware control task runs a single blocking loop:

`recv command -> cmdParse -> complete handler -> receive next command`

as shown in `arm_baremetal_app/udp_driver.c:97-112`. This serial execution is
essential when interpreting the apparently early ACKs.

| Operation | Host-visible completion | Actual firmware order | Evidence meaning |
| --- | --- | --- | --- |
| `initPlatform` | waits for four-byte version | resets TX/RX for 10 us, deasserts, then replies | reply is a real handler-completion fence for those GPIO writes |
| register/config writes | no reply | command handler performs write and returns | delivery not proven at call return; any later reply command fences prior control handlers |
| RFDC zone/NCO | no reply | handler programs RFDC and returns | B waits and later reads raw registers; values pass, but analog/mixer-event state remains unproved |
| `loadSSB` | ACK arrives before payload; host returns after sending payload | ACK, 1 ms, receive payload, 1 ms, LBM reset/DMA, 1 ms, enable LBM, return | direct return is not a final receipt, but the next `triggerTX` cannot be parsed until this handler returns |
| `triggerTX` | host waits for ACK | **ACK first**, then clear stream manager, 1 us, program size, write TX trigger | ACK does not mean PL TX arm is complete; host can begin UDP waveform send too early relative to the final trigger write |
| `enableRX(true/false)` | no reply | GPIO write; disable additionally pulses reset | the next reply command serializes firmware handlers, but there is no explicit hardware-settle receipt |
| `triggerRX` | host waits for ACK | packetizer config, clear stream manager, 1 us, program size, **ACK**, then final RX trigger write | host begins socket collection after ACK, just before/around actual trigger; data socket was already bound so early data can queue |

Source anchors:

- generic command send/reply behavior:
  `lib/cmd_manager.cpp:21-62`;
- SSB host and firmware paths: `lib/streamer.cpp:135-151` and
  `arm_baremetal_app/tx_driver.c:99-175`;
- TX trigger: `lib/streamer.cpp:100-109`, `155-159` and
  `arm_baremetal_app/tx_driver.c:179-193`;
- RX trigger and collection: `lib/streamer.cpp:112-133`, `175-263` and
  `arm_baremetal_app/rx_driver.c:138-168`.

### Why this is not simply an unfinished-SSB-DMA diagnosis

`loadSSB`'s direct ACK is semantically premature. Nevertheless, the host sends
the SSB payload and then issues a warm-up `triggerTX`, which waits for a reply.
Because the firmware control loop cannot parse that trigger until `loadSSB`
finishes its receive and DMA, the trigger reply indirectly fences SSB handler
completion. If the SSB receive/DMA failed after the early ACK, the failure
reply would also disturb the following trigger and the run would not look like
three clean 21-transmission/20-receive completions.

The meaningful remaining difference is **margin and state establishment**:
the B generic path gives no deliberate post-LBM wait, whereas the original
flows place frequency/RFDC work and settling between SSB load and the prime.
This may affect a cold/startup acquisition boundary, but incomplete SSB DMA is
not established.

## 5. Socket arm, association, stale data and receive behavior

All three UDP sockets are created and bound by the HELIX constructor before
`initPlatform` (`lib/helix.cpp:10-24` and
`lib/udp_transport.cpp:33-102`). The B measured sequence does not pre-arm the RX
stream. It sends the full TX waveform first, then `receive()` issues
`triggerRX`, waits for its ACK, and finally reads the already-bound data socket.

This TX-then-triggerRX order is also present in both original source examples,
so it is a narrow/common timing contract rather than a new generic-runner
regression. The strict B transport receiver is more defensive: it verifies the
single expected 2,904-byte datagram, source, truncation, queue-overflow
ancillary data, and exact byte count.

There is, however, an audit gap relative to the operator's stated rule about
old packets. `validate_sequence_network_preflight()` implements a fail-closed
`/proc/net/udp{,6}` queued-byte check at
`experiments/experiment_runner.cpp:985-1094`, but the main dispatch invokes it
only for the special P0 `sequence_plan` path at `5792-5800`. B is a generic
loopback, so neither its zero-TX preflight nor live path recorded this check.
The B launcher also contains no separate queue check.

That gap should be corrected for future experiment integrity, but it is not a
good explanation for these B results:

- each repeat creates a fresh bound socket/process;
- the first preflight attempt failed at host UDP socket creation before it
  could touch the board, and the one successful preflight did not trigger or
  transmit a waveform;
- B1 contains twenty exact-sized new datagrams and a run-wide near-0.5 BER
  phenotype, rather than one plausible old leading datagram;
- B2/B3 failures preserve exact packet/section framing and no queue/NIC loss is
  reported.

No result directory was overwritten; the three outputs are timestamped and
separate.

## 6. Observed dynamic differences

### 6.1 Run history

The physical board remained in the same power-on state, but each repeat is a
new host process and new HELIX object. Each constructor sends `initPlatform`,
and each repeat reconfigures RFDC/PL and reloads SSB.

The observed history differs:

- 23:01:18: attempted B1 zero-TX preflight failed at UDP socket creation with
  `Operation not permitted`; it did not reach board control;
- 23:01:38: successful B1 zero-TX preflight;
- 23:03:48: B1, first live run, 21 TX waveforms, 0/20 CRC;
- 23:14:54: B2, after B1's 21 live waveforms, 18/20 CRC;
- 23:22:09: B3, after another 21 live waveforms, 19/20 CRC.

Only the successful preflight constructed/reset/configured the platform,
briefly enabled RX, then disabled/reset it; it did not load SSB or transmit.
Thus B1 is the first live SSB/TX/RX acquisition in this recorded board
session. B2/B3 have prior live history. This is a genuine dynamic difference,
but the order is confounded: one sequence cannot distinguish thermal time,
random acquisition, RFDC/PL state not fully covered by reset, or a first-live
priming effect.

`initPlatform` only drives LBM start low and pulses TX/RX hard-reset GPIOs for
10 us (`arm_baremetal_app/cmd_parser.c:46-57`). The saved evidence does not
prove the reset coverage or completion state of RFDC, synchronization/timing,
SSB acquisition, or the SD-FEC internals.

### 6.2 Host timing

The host-monotonic transport records show:

| Repeat | `transmit()` duration min/median/max | TX complete to first RX datagram min/median/max |
| --- | ---: | ---: |
| B1 | 58.0 / 76.2 / 1117.6 us | 88.7 / 134.0 / 587.2 us |
| B2 | 57.5 / 73.1 / 304.6 us | 108.0 / 122.3 / 239.6 us |
| B3 | 69.4 / 77.3 / 895.9 us | 75.9 / 121.4 / 266.5 us |

B1's first measured packets have unusually long host TX/control durations
(packet 0: 613 us, packet 1: 380 us, packet 2: 399 us), consistent with a
cold/page-fault/scheduler effect. But later B1 packets reach ordinary 58--98 us
durations and still remain globally invalid. Conversely, B3 has successful
packets with 255, 259, 335 and 896 us TX durations. Host duration alone is
therefore neither necessary nor sufficient for corruption.

B2's two bad packets do coincide with local TX-duration outliers (305 and
156 us), while B3's bad packet is 222 us. That is a reason to retain timing as
a candidate interaction with the ACK-before-arm contract, but the successful
outliers prohibit a causal claim from these timestamps.

### 6.3 B1 first-packet NIC accounting boundary

There is one concrete B1-only startup observation. The NIC counter window for
B1 measured packet 0 contains `tx_bytes=196070` and `tx_packets=27`, whereas
the corresponding B2 and B3 windows contain `tx_bytes=98071` and
`tx_packets=14`. The B1 window is therefore approximately two waveform sends'
worth of host-interface traffic instead of one.

This does **not** prove that the runner called `transmit()` twice for measured
packet 0. The runner's application counter reports the configured one warm-up
plus twenty measured transmissions, and Linux interface counters need not be
attributed synchronously to the application call that queued the packets. In
the current sequence, the warm-up send returns, RX is enabled, and the packet
0 `nic_before` snapshot is taken with zero initial settle
(`experiments/experiment_runner.cpp:5029-5042,5167-5197`). The defensible
interpretation is that the B1 packet-0 accounting window also captured delayed
warm-up egress/accounting. It is evidence that the warm-up-to-RX-enable-to-first
measured-packet boundary was not quiescent; it is not evidence of a duplicate
application-level send.

This observation raises the value of an explicit state-establishment/egress
margin at that boundary. It still does not explain why later, normally timed
B1 packets all decode incorrectly unless the first boundary established a bad
run-level RX state that then persisted.

## 7. Deterministic arguments vs. dynamic state

| Candidate | Deterministic or dynamic? | Fit to B1 vs B2/B3 | Current judgment |
| --- | --- | --- | --- |
| PHY/RF CLI arguments | deterministic and equal | cannot explain different repeats | rejected as sole cause |
| runner, waveform, MAT, decoder hashes | deterministic and equal | cannot explain different repeats | rejected as sole cause |
| RFDC/28 PL readback values | deterministic and equal | cannot distinguish B1 | values verified; hidden state still open |
| current C=3 host packing | deterministic and same binary | would affect every repeat similarly | unlikely as B1/B2/B3 discriminator; delivery audit remains separate |
| generic order / zero SSB guard / skipped scheduler helper | deterministic weakness common to B1/B2/B3 | can create sensitivity, not select a repeat by itself | ordering/margin is real; effective `SCHED_FIFO` difference is unproved |
| B1 packet-0 NIC window includes about two waveform sends' traffic | dynamic accounting/completion boundary | unique to B1 startup; later B1 remains bad | supports missing warm-up/first-packet quiescence, but does not prove a duplicate runner call |
| acquisition/synchronization state at initial RX enable | dynamic, not exported | naturally supports one entire bad run then good later runs | strongest fit for B1 phenotype; block not localized |
| trigger ACK-before-PL-arm timing | dynamic host/firmware/PL race | can vary by process scheduling and packet timing | real contract defect, medium evidence, shared with original flow |
| state not fully covered by 10-us reset | dynamic, unobserved | can persist for one run/session | plausible; exact state not identified |
| analog/RFDC settling beyond register values | dynamic, unobserved | possible first-live/cold behavior | open but weakened by one prior successful RFDC preflight and equal readbacks |
| stale UDP packet | dynamic transport | wrong shape for 20/20 run-wide corruption | low likelihood; future queue check still required |
| ordinary host receive/truncation/NIC drop | dynamic transport | contradicted by all 60 exact receives | rejected for saved B captures |

## 8. Ranked explanation of B1 0/20

### Rank 1: bad run-level RX acquisition/start state

B1 changes from no prior live acquisition to twenty consecutive near-random
decodes, while B2/B3 under identical values return mostly the exact canonical
raw image. RX remains enabled continuously within a repeat and is not rearmed
per packet. A wrong synchronization/timing/configuration state established at
the start of B1 can therefore persist for all 20 packets. The available RX6
payload cannot decide whether that state is PSS/timing, OFDM/CE, an unverified
LDPC register/internal state, or another reset-domain state.

This is a localization to **run initialization/acquisition**, not a claim that
the RF environment or a particular FPGA block is proven.

### Rank 2: incomplete host/firmware/PL completion contract

`triggerTX` ACK-before-arm is concrete source evidence. Combined with no
explicit post-load/acquisition margin, it can make a nominally fixed sequence
depend on command and packet timing. It is also present in original code. The
source calls the scheduler helper while B does not, but preserved evidence says
the source's `SCHED_FIFO` request failed; only affinity/effective scheduling
remains a possible distinction. The trigger order is therefore a common
contract weakness, not a runner-only invention.

### Rank 3: SSB/RFDC order and reduced state-establishment margin

The B generic path moves SSB after RFDC/readback and starts its warm-up without
an explicit guard; the original sources load SSB before later frequency work
and wait. This can influence run startup. Single-thread firmware serialization
means it should not be described as the trigger overtaking SSB DMA.

### Rank 4: RFDC/mixer/thermal history not represented by readback

The register values are equal and B1 followed one successful RFDC preflight,
so a simple wrong programmed NCO/zone is contradicted. Actual mixer-event,
calibration, clock and analog state are not cryptographically or functionally
proved by the raw-register image, so a dynamic RFDC boundary cannot yet be
fully excluded.

### Rank 5: stale socket data or generic UDP receive error

The generic B path lacks the requested explicit stale-queue receipt, which is
a process defect to fix. The exact 20-packet B1 phenotype and clean transport
evidence make it a poor root-cause candidate for these results.

## 9. What this audit can and cannot say

It can say:

- B1/B2/B3 require dynamic state or timing in addition to their common fixed
  controls.
- B1 is a run-wide phenotype and B2/B3 failures are section-local; treating all
  23 failures as one bug would broaden rather than shrink the uncertainty.
- The control protocol has real completion-semantic weaknesses, especially
  `triggerTX` ACK-before-arm.
- The current B runner is not instruction-for-instruction equivalent to the
  original source, chiefly in scheduling, extra RX disable/reset, and SSB/RFDC
  ordering/margins.
- There is no evidence from this audit that another RTL/BOOT modification is
  the next justified action.

It cannot say:

- that `triggerTX` timing is already proven to be the B1 root cause;
- that SSB DMA was incomplete;
- that RF interference, PSS/timing, CE, LDPC register delivery, SD-FEC state or
  another reset domain is individually cleared;
- that a host monotonic duration measures firmware or PL trigger completion;
- that B2/B3's strict third-section failures share B1's mechanism.

## 10. Recommended next gate (not executed here)

Before any new RTL or BOOT, define one source-faithful, host-only reviewed
control path using the known-good image and existing APIs:

1. retain exactly the B PHY/RF/waveform/packet controls;
2. use the original SSB-before-RFDC ordering;
3. call the same scheduler helper as the source, but record `sched_getaffinity`
   and `sched_getscheduler` after the calls; do not label the run real-time when
   `SCHED_FIFO` was rejected;
4. retain one RX-disabled prime, continuous RX, TX-then-receive, no pre-arm and
   no per-packet rearm;
5. retain at least the source's 10-ms state-establishment margin;
6. apply the stale-UDP-queue fail-closed check to every generic live run, not
   only the P0 sequence path;
7. record the same RFDC/PL/LDPC-delivery evidence and packet transport, but do
   not add a sidecar or alter RTL.

This is a sequence discriminator, not another blind 3x20 baseline. If a later
authorized source-faithful run eliminates the run-wide B1 phenotype while the
generic path can reproduce it under the same BOOT/session, the boundary moves
to host/firmware sequence and margins. If both paths show the same run-wide
switch, the next boundary is the unobserved acquisition/reset/RFDC state, not
runner arguments. The strict-third packets must continue through the separate
LDPC/input-state audit.

No live test is authorized or performed by this report.

## 11. Reconciliation with the `lastIn` timing sweep

The later `lastIn` sweep must not be read as a direct measurement of host
runner time.  In the sweep testbench, `NORMAL_INPUT_CYCLES` is an artificial
testbench generic driven by a 10-ns clock; it has no calibrated mapping to a
host-monotonic timestamp, a DAC send duration, or a board capture timestamp.
The observed C=3-only window is therefore a structural RTL result, not a
measured microsecond window on the ZCU208.

The checked-in hardware boundary is also unambiguous:

```text
demapper AXI output
  -> axis interconnect/register slice
  -> LDPCdecoder_v2_0/s00_axis_tlast
  -> LDPCdecoder_top_v2.lastIn
```

`LDPCdecoder_top_v2_wrp.vhd` maps `s00_axis_tlast` to `lastIn`, and
`LDPCdecoder_top_v2.vhd` latches that value as `demapperDone`.  The host
runner does not generate this AXI TLAST and has no host-visible, per-cycle
control of its position inside an already acquired RX grid.

Consequently the source audit reaches a narrower conclusion than the original
hypothesis:

- The runner can **indirectly** affect whether the receiver starts in a valid
  synchronization/acquisition state; the SSB/RFDC order, zero post-SSB margin,
  and ACK-before-PL-arm completion contract remain credible candidates for the
  B1 all-section/run-wide phenotype.
- The runner cannot be shown, from its `transmit()`/`receive()` timestamps, to
  directly place a correctly acquired grid's AXI `lastIn` in the C=3 timing
  sweep window.  Host duration outliers and the synthetic cycle count are in
  different clock/control domains.
- B2/B3's strict third-section events therefore remain an open **PL input or
  decoder-state** boundary.  The common generic configuration is not a
  sufficient explanation, because it is the same in B1/B2/B3 while their
  outcomes differ.

This closes the host-only comparison as far as source and saved timestamps can
take it.  It rejects a claim that the generic runner has already been proven to
directly cause the `lastIn` window, but it does not clear an indirect startup
interaction.  If the next controlled, source-faithful sequence test separates
the B1 start-state phenotype yet strict third-section events remain, the
minimal next evidence is read-only FPGA instrumentation: (1) `lastIn` timing
relative to rate-recovery state, (2) real-versus-forced-zero LLR words per code
block, and (3) accepted SD-FEC bytes plus TLAST per code block.  No functional
RTL fix, synthesis, or BOOT change follows from this report.
