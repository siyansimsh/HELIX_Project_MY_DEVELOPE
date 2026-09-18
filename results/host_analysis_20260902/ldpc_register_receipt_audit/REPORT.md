# HELIX RX6 LDPC register receipt audit

Date: 2026-09-02  
Scope: offline, read-only audit only. No RF, no board access, no BOOT/RTL/production-code change.  
Question: did the host merely request the C=3 LDPC configuration, or is there durable evidence that the hardware accepted and used the exact eleven-word image?

## Executive conclusion

The present evidence does **not** prove that the RX6 LDPC register bank received the exact C=3 image in B1/B2/B3.

The end-to-end control path is:

    experiment_runner
      -> radio_control::configure_radio()
      -> get_LDPC_config() + pack_LDPC_register_words()
      -> eleven cmd_manager::writeReg() calls
      -> eleven independent UDP datagrams
      -> FreeRTOS command parser
      -> Xil_Out32()
      -> AXI-Lite slave registers R0..R10
      -> independent per-bit two-stage CDC
      -> decoder configuration ports

The decisive findings are:

1. The current host generates the correct, deterministic C=3 eleven-word image. The dedicated unit test passes, and B1/B2/B3 record the SHA-256 of the runner binary that contains this fix.
2. Every host write is **fire-and-forget**. writeReg() returns after local sendto() succeeds. There is no firmware ACK, no write transaction ID, no retry, no per-word readback, and no end-to-end completion receipt.
3. The firmware processes received commands serially, but its write handler only executes Xil_Out32() and returns. It neither reads the address back nor sends a response. Its dispatcher also discards the callback return value.
4. The known-good LDPC AXI-Lite register bank already supports readback at offsets 0x00 through 0x2C. Therefore the exact eleven configuration words at 0xB000D000 through 0xB000D028 can be verified with the existing readReg command and current known-good BOOT. New RTL and a new BOOT are **not required** for the first discriminator.
5. Register-bank readback would prove the AXI-Lite storage image, but it would **not by itself prove** that the decoder/SD-FEC data domain consumed one coherent image at the correct frame boundary. The eleven words cross from the AXI clock domain through independent bit synchronizers, without an atomic commit/version handshake.

This audit therefore closes one uncertainty and isolates the next one:

    already proven:
      host intended image and host packing

    not yet proven:
      exact image resident in the hardware AXI-Lite bank

    still not proven even after bank readback:
    coherent image observed/consumed by the decoder/SD-FEC data domain
    at the correct frame boundary

The highest-value next discriminator is a host-only, fail-closed readback of all eleven existing LDPC configuration registers before any TX. It should be done before considering another RTL or BOOT change.

## 1. Provenance and applicability to B1/B2/B3

### 1.1 Active BOOT

The SD-card receipt at:

    results/host_validation_20260901/
      20260901_224518_sd_boot_known_good_receipt/
      boot_hash_receipt.json

records:

    active BOOT SHA-256:
      0da7ec420dbfca589da2d805291a90c3e810484370ade65ecd96015a1112793c

That value is byte-identical to both the SD known-good backup and:

    sdimage/BOOT_directrf_with_pmufw.bin

B1, B2, and B3 manifests record the same BOOT hash. This establishes the intended known-good BOOT-controlled series.

The archived BOOT build description:

    /home/lab609/下載/
      HELIX_directrf_build_backup-20260819T214920Z-1-001.zip
      member HELIX_directrf_build_backup/BOOT_directrf_with_pmufw.bif

shows that the image contains:

    FSBL on A53-0
    PMU firmware
    HELIX_directrf.bit in PL
    HELIX_freertos_directrf.elf on A53-0

The archived FreeRTOS command source in:

    /home/lab609/下載/
      HELIX_vitis_directrf_ws_noboot-20260819T214942Z-1-001.zip

matches the workspace source used in this audit:

| File | SHA-256 / comparison |
|---|---|
| arm_baremetal_app/cmd_parser.c | 186cbc94925f65b2a5b281a85fe3506373a722d63b381a2d6e4b34cc18d62187 |
| archived FreeRTOS cmd_parser.c | same SHA-256 |
| arm_baremetal_app/udp_driver.c | f2b89dd5e6f73157b297d3a2aed153b1820396fe67c849a58e9873e49607df1e |
| archived FreeRTOS udp_driver.c | same after CRLF normalization |

This makes the firmware-path conclusions applicable to the known-good image with high confidence.

### 1.2 Runner binary

The current runner binary hash is:

    5f29509217075646a897c57f072f8c7d331b3b04d0f9dfc029e01a10a0af5e5b

B1, B2, and B3 manifests record exactly that value. The live series therefore used the runner binary containing the deterministic C=3 packing correction.

### 1.3 Live outcomes

The preserved decoder reports show:

| Run | Complete RX6 packets | CRC pass | Total BER |
|---|---:|---:|---:|
| B1 | 20/20 | 0/20 | 214581 / 430080 = 0.49893 |
| B2 | 20/20 | 18/20 | 5957 / 430080 = 0.01385 |
| B3 | 20/20 | 19/20 | 3040 / 430080 = 0.00707 |

All three used the same BOOT hash, runner hash, profile, and requested packet count.

## 2. Host calculation and C=3 packing

### 2.1 Configuration call path

The runner invokes the digital configuration before RFDC programming:

- experiments/experiment_runner.cpp:4850-4863 constructs the stream settings and calls configure_radio().
- experiments/experiment_runner.cpp:4895-4900 calls configure_digital_platform() before configure_rfdc_platform().
- lib/radio_control.cpp:419-425 disables RX, updates the requested parameters, configures RX and TX blocks, then writes the dynamic-buffer setting.
- lib/radio_control.cpp:353-388 computes the RX LDPC configuration and calls set_rx_ldcp_param().

The LDPC base address is:

    RX_LDCP_DECODER_ADDR = 0xB000D000

from include/defines.h:49.

lib/radio_control.cpp:217-223 packs the configuration once and sends the eleven words in strictly ascending host program order:

    word 0 -> 0xB000D000
    word 1 -> 0xB000D004
    ...
    word 10 -> 0xB000D028

Each requested value is a uint32_t.

### 2.2 Fixed six-slot representation

include/ldpc_configuration.h:49-84 now defines Em1 and nZeros as zero-initialized arrays of six elements. This is important because the FPGA layout always contains six code-block slots even when C=3.

The historical implementation used variable-length storage and then indexed all six positions. That was undefined behavior for C=3. The present implementation removes that risk and explicitly leaves unused C3-C5 fields at zero.

lib/ldpc_configuration.cpp:527-573 packs the fields consecutively into eleven 32-bit words:

| Field group | Width |
|---|---:|
| Kdm1 | 11 |
| six Em1 fields | 6 x 11 |
| E_F1, E_L1, E_F2, E_L2 | 4 x 24 |
| E_jump1, E_jump2 | 6 + 6 |
| nPunctured | 7 |
| lastPunctured | 4 |
| Fm1 | 11 |
| lastFillers | 4 |
| six nZeros fields | 6 x 11 |
| lastZeros | 24 |
| CM1 | 3 |
| LDPC control | 40 |
| F_R | 1 |

The total is 345 meaningful bits in eleven 32-bit words; the unused top seven bits remain zero.

### 2.3 Exact expected image

tests/ldpc_configuration_tests.cpp:8-33 covers the exact B-series profile:

    QPSK
    BW_HIGH
    n_re = 145
    code rate = 490/1024
    TBS = 21504
    C = 3
    K = 7744
    F = 544

The expected register image is:

| Index | Address | Expected value |
|---:|---:|---:|
| 0 | 0xB000D000 | 0x71CE3994 |
| 1 | 0xB000D004 | 0x0000038E |
| 2 | 0xB000D008 | 0x01ADE000 |
| 3 | 0xB000D00C | 0xE00031E0 |
| 4 | 0xB000D010 | 0x430001AD |
| 5 | 0xB000D014 | 0x54008001 |
| 6 | 0xB000D018 | 0x8FD7821F |
| 7 | 0xB000D01C | 0x0003F47E |
| 8 | 0xB000D020 | 0xBBA00000 |
| 9 | 0xB000D024 | 0x582D4001 |
| 10 | 0xB000D028 | 0x012E0029 |

Offline command and result:

    cmake --build build --target ldpc_configuration_tests -j2
    ./build/ldpc_configuration_tests

    LDPC C=3 six-slot packing and canonical 11-word image: PASS

This proves deterministic host computation and packing. It does not prove UDP delivery or hardware receipt.

## 3. Host transport: fire-and-forget, not ACK-before-write

lib/cmd_manager.cpp:54-62 converts the uint32_t register value to unsigned decimal text and calls:

    sendCmd(command, false)

lib/cmd_manager.cpp:21-43 performs these steps:

1. Assemble a text command.
2. Call the UDP socket send routine.
3. Only when itHasReply is true, wait for exactly four reply bytes.
4. For writeReg, itHasReply is false, so return immediately after local send success.

lib/udp_transport.cpp:110-123 treats sendto() success as success. That proves only that the local kernel accepted the datagram. UDP supplies no remote execution, ordering, duplication, or completion guarantee.

Therefore:

| Question | Answer |
|---|---|
| Is there an ACK before the next host write? | No |
| Is there an ACK after firmware parses a write? | No |
| Is there an ACK after AXI-Lite accepts a write? | No |
| Is there a per-word sequence or transaction ID? | No |
| Is there a retry on a missing write? | No |
| Is there an immediate readback? | No |
| Can the host finish all eleven calls without knowing the remote result? | Yes |

The eleven-word operation is therefore not an end-to-end transaction. It is eleven independent fire-and-forget UDP requests.

The same host control socket is also used for blocking readReg calls. Later successful readbacks prove that the control path was alive at those later instants, but they do not prove that every earlier LDPC write datagram arrived.

## 4. Firmware parser and AXI write

### 4.1 Serial processing

arm_baremetal_app/udp_driver.c:97-115 contains one loop that receives one command and calls cmdParse() before receiving the next. Commands that arrive are therefore processed serially by this task.

That substantially reduces concern about concurrent execution inside the firmware. It does not restore UDP delivery guarantees and does not create a completion receipt.

### 4.2 Write handler

arm_baremetal_app/cmd_parser.c:24-38 declares:

    writeReg <address> <value>
    argument types: l i

arm_baremetal_app/cmd_parser.c:60-68 then:

1. Reads the address as u64.
2. Reads the value as int32_t.
3. Prints it to UART.
4. Calls Xil_Out32(address, (u32)value).
5. Returns SUCCESS.

There is no Xil_In32 verification and no UDP reply.

The archived BSP implementation of Xil_Out32, member:

    HELIX_directrf_platform/psu_cortexa53_0/freertos_domain/
      bsp/psu_cortexa53_0/include/xil_io.h

is a volatile 32-bit store. The same BSP separately supplies Xil_SecureOut32(), which writes and performs two readbacks, but this firmware does not call it.

Consequently, even reaching the firmware handler is not recorded as an application-level receipt.

### 4.3 Dispatcher status bug

arm_baremetal_app/cmd_parser.c:126-190 initializes:

    int status = 0

It invokes the callback at line 172 but never assigns the callback return value to status. It then tests the unchanged status. Any callback error is therefore discarded by the dispatcher.

For writeReg this is partly masked because the host does not request a reply at all. It remains a genuine control-plane correctness defect and should be fixed before treating future command ACKs as authoritative.

### 4.4 Signed-value protocol risk

The host serializes the uint32_t value as unsigned decimal. The firmware declares the value argument as signed i and parses it with strtol() before assigning it to int.

Three canonical words exceed INT32_MAX:

| Address | Value | Unsigned decimal |
|---:|---:|---:|
| 0xB000D00C | 0xE00031E0 | 3758109152 |
| 0xB000D018 | 0x8FD7821F | 2413265439 |
| 0xB000D020 | 0xBBA00000 | 3147825152 |

On the archived A53/AArch64 GCC environment, long is wide enough for these decimal strings and the common conversion behavior preserves the low 32 bits when assigned to int and cast back to u32. Nevertheless, an out-of-range signed narrowing conversion is implementation-defined in C. The wire contract should use an explicitly unsigned 32-bit parse.

This is a real portability and robustness risk, but the current offline evidence does not show that it caused B1.

### 4.5 Receive-buffer contract risk

The command receive loop passes a 64-byte buffer to cmdParse(), while cmdParse() uses string operations. The receive path does not document an explicit NUL-termination step based on the received length. Current host commands include a newline and are short, so the normal parser usually terminates at known storage contents, but the protocol boundary is weaker than it should be.

This is a secondary control-plane hardening item, not evidence of a specific B-series LDPC corruption.

## 5. AXI-Lite register-bank acceptance and readback

### 5.1 Address, width, and write acceptance

The known-good XSA is archived as:

    /home/lab609/下載/
      HELIX_vitis_directrf_ws_noboot-20260819T214942Z-1-001.zip
      member HELIX_directrf_platform/hw/HELIX_directrf.xsa

Its design metadata records:

    instance: /rx_blocks/LDPCdecoder_v2_0
    interface: s00_axi
    base: 0xB000D000
    high: 0xB000DFFF
    transaction type: both
    AXI data width: 32
    AXI address width at the IP: 6

The HWH contains complete AW/W/B and AR/R channel connections between the processing-system interconnect and the LDPC IP. The block is therefore not write-only.

The register-bank source:

    fpga/IP_REPO/5G_TESTBED/LDPC_DECODER_V2_5G_IP/
      src/LDPCdecoder_AXI_LITE.vhd

is semantically identical to Git HEAD; the working-tree diff is only a removed trailing blank line.

At lines 224-250, a write is accepted only when both address and data valid/ready handshakes occur. At lines 252-386, 32-bit offsets 0x00 through 0x2C map to slv_reg0 through slv_reg11, with byte strobes honored. At lines 388-409, the slave produces an AXI-Lite OKAY B response after acceptance.

This AXI B response is internal to the CPU/interconnect transaction. The firmware does not turn it into a UDP/application receipt.

### 5.2 Existing configuration readback is available

LDPCdecoder_AXI_LITE.vhd:464-520 maps reads at the same offsets back to slv_reg0 through slv_reg11.

Therefore all eleven live configuration words are readable now:

    0xB000D000 through 0xB000D028

No new accepted/stalled counters are needed to answer the first question, “did the AXI-Lite bank hold the exact requested configuration?”

The current runner comment that LDPC observability is unavailable refers only to proposed counters:

    accepted count at 0xB000D030
    stalled count at 0xB000D034

It does **not** mean that the configuration bank at offsets 0x00 through 0x28 is unreadable.

### 5.3 Read-mux sensitivity-list defect

The combinational read mux at LDPCdecoder_AXI_LITE.vhd:469 lists slv_reg0 through slv_reg7 in its sensitivity list but omits slv_reg8 through slv_reg11.

This is a simulation/lint defect and should eventually be replaced by process(all) or a complete list. In synthesized combinational hardware, the logic still depends on all registers. A normal AXI read transaction also changes the address/read controls, causing the process to evaluate in simulation. It is therefore not evidence that hardware reads at 0x20 through 0x2C fail, but it should be covered by a future unit simulation.

### 5.4 Reset behavior

LDPCdecoder_AXI_LITE.vhd:252-268 clears all twelve registers whenever S_AXI_ARESETN is low. The runner’s requested image remains resident only while that AXI register bank is not reset or rewritten.

The known-good HWH also establishes reset ownership:

- LDPC s00_axi_aresetn is driven by reset_block_rst_ps8_0_96M_peripheral_aresetn, shared with the AXI interconnect and other control peripherals.
- LDPC s00_axis_aresetn/m00_axis_aresetn/m01_axis_aresetn are on the separate RX soft-reset/data-path net.
- arm_baremetal_app/rx_driver.c:12-20 shows enableRX(false) toggling HARD_RESET_RX_GPIO_PIN; it does not issue a processor-system AXI peripheral reset.

Therefore the routine RX disable/rearm operation is not, from the static design, the owner of the LDPC AXI-Lite bank reset. In the absence of a power/reset event, the completed same-profile preflight image should normally persist into B1 live even if an identical live rewrite were lost. This further lowers the weight of the “one B1-live UDP datagram alone was lost” hypothesis.

The current manifests do not include an LDPC bank readback before or after TX, so they cannot exclude:

- a write datagram not reaching the handler;
- an unexpected processor-system/peripheral reset after configuration;
- an unintended later write;
- a parser/numeric conversion defect.

## 6. CDC and the boundary beyond AXI readback

LDPCdecoder_top_v2_wrp.vhd:244-284 connects the AXI-Lite bank.

At lines 286-420, every bit of R0 through R11 crosses independently through a two-stage vt_single_sync into the data clock domain.

At lines 423-449, the synchronized words are unpacked into:

    Kdm1
    Em1_C0..C5
    RuleFirst/Last
    jump and puncture fields
    filler and zero fields
    CM1
    40-bit LDPC control
    F_R

The slice boundaries match the host packer field sequence.

However, independent bit synchronizers do not make eleven separately written words an atomic configuration transaction. During programming, the decoder clock domain can momentarily observe a mixed image. There is no:

- configuration commit bit;
- generation/version number;
- data-domain shadow latch;
- data-domain checksum;
- “configuration consumed” acknowledgment.

The runner writes LDPC while RX is disabled, then performs TX configuration, RFDC programming with two 10 ms settle intervals in the B profile, and many blocking register readbacks before enabling live acquisition. This delay is vastly longer than the two synchronizer stages at the data clock. If every bank write arrived and the bank was not reset, an ordinary CDC settling transient is therefore unlikely to explain isolated packet failures much later.

Still, exact AXI bank readback proves only:

    CPU/AXI-visible storage is correct

It does not prove:

    the decoder captured a coherent generation
    or
    the decoder used those values for a particular packet

That distinction must remain explicit.

## 7. What B1/B2/B3 currently prove

### 7.1 Positive evidence

The series proves:

- identical requested profile parameters;
- identical known-good BOOT hash;
- identical current runner hash;
- deterministic host C=3 packing;
- 20 complete RX6 payloads in each live run;
- successful stable readback of 28 non-LDPC acquisition/streaming registers in the completed preflight/live manifests;
- B2 and B3 can decode most packets exactly under this static requested profile.

B2’s 18/20 and B3’s 19/20 are strong behavioral evidence that the decoder was usable and likely configured correctly in those runs.

### 7.2 Missing evidence

The manifests explicitly record:

    configuration_delivery = requested_fire_and_forget

Their PL readback ledger omits:

    0xB000D000 through 0xB000D028

Their unavailable LDPC section refers only to 0xB000D030 and 0xB000D034 counters.

There is no preserved machine-readable UART trace of the eleven write handlers and, even if such prints existed, a print would prove handler entry rather than AXI bank content.

The series therefore does not prove exact hardware receipt of the eleven C=3 words.

### 7.3 Nuance from the two B1 preflight attempts

Before B1 live, two same-profile zero-TX preflight invocations were recorded:

1. 20260901_230118 aborted with “UDP socket creation failed: Operation not permitted.” It is not positive evidence that hardware configuration completed.
2. 20260901_230138 completed and passed the existing non-LDPC PL readback.

The completed preflight requested the same LDPC image, and B1 live requested it again roughly two minutes later, without a declared fresh boot. The firmware processes commands serially.

This materially lowers the probability that **one isolated lost LDPC write in the B1 live invocation alone** caused B1’s 0/20 result: if the completed preflight already left the same correct values resident, a missed identical rewrite would normally leave the prior values unchanged.

The XSA reset topology strengthens that statement: the runner’s RX hard/soft data-path reset is separate from the processor-system AXI peripheral reset that clears this register bank.

It does not close the issue because:

- the completed preflight’s LDPC writes were also fire-and-forget;
- neither invocation read back the LDPC bank;
- the manifests do not prove no relevant reset/rewrite occurred at the bank;
- a persistent dynamic start-state or downstream acquisition state can also produce a whole-run phenotype.

The correct ranking is therefore:

| Hypothesis | Current rank from this audit |
|---|---|
| Host C=3 packing is random/undefined in B1/B2/B3 | Low; fixed deterministic image and matching runner hash |
| A single B1-live UDP write was lost | Possible but reduced by completed same-profile preflight plus serial firmware |
| Both configuration attempts lacked exact receipt or bank was reset/overwritten | Open; no LDPC readback |
| Static LDPC configuration explains B2/B3’s isolated bad packets | Low; no per-packet reconfiguration and most packets are exact |
| Whole-run dynamic initialization/acquisition state explains B1 | Still open and comparatively plausible |
| Decoder-side C=3 input/output handoff explains isolated B2/B3 failures | Still open; outside register-receipt proof |

The B1/B2/B3 pattern alone cannot assign root cause to the LDPC configuration transport.

## 8. Existing runner readback gap

experiments/experiment_runner.cpp:4454-4464 already has a useful primitive:

    read_stable_register()

It performs two blocking readReg operations and rejects unequal values.

experiments/experiment_runner.cpp:4515-4643 uses that primitive to verify many TX/RX/streaming registers before TX. The list includes OFDM, SSB, BW mode, AGC, grid, streaming, and dynamic-buffer settings, but no LDPC configuration word.

This is the smallest concrete runner gap found by this audit:

> The exact LDPC bank was already readable, and the runner already had a fail-closed stable-readback framework, but the eleven LDPC expected values were not added to it.

## 9. Recommended minimal discriminator

Implement this as a host-only change. Do not change RTL or BOOT for this discriminator.

### 9.1 Before any TX

1. Compute get_LDPC_config() once.
2. Compute pack_LDPC_register_words() once.
3. Write the eleven words as today.
4. After all writes, read each address twice using read_stable_register().
5. Compare both reads with the exact expected word.
6. Fail closed before load/trigger/TX if any address:
   - times out;
   - produces a short reply;
   - is unstable;
   - differs from expected.
7. Persist one machine-readable ledger per run:

| Field | Required |
|---|---|
| index | 0..10 |
| address | exact 32-bit address |
| expected | exact uint32_t/hex |
| read_1 | exact uint32_t/hex |
| read_2 | exact uint32_t/hex |
| stable | boolean |
| match | boolean |
| timestamp | monotonic or phase-relative |
| BOOT hash | required |
| runner hash | required |

Do not silently rewrite a mismatch during the first discriminator. Preserve the first mismatch as evidence.

### 9.2 Interpretation

| Result | Boundary movement |
|---|---|
| Any word mismatches | Root cause boundary is host UDP/parser/AXI-bank write/reset path |
| All eleven match, then a run is 0/20 | Fire-and-forget register delivery is exonerated for that run; move to initialization/order, CDC consumption, LDPC input/handoff, or earlier RX dynamics |
| All eleven match before and after a bad packet/run | Bank reset/overwrite is strongly reduced; still not proof of data-domain consumption |
| Readback itself fails on known-good BOOT | Re-check XSA/source correspondence and AXI read path before any live test |

### 9.3 Optional no-TX hardware preflight

When the user later authorizes board access, first exercise this only as a zero-TX/no-RF preflight:

    write exact C=3 image
    -> read eleven words twice
    -> save ledger
    -> stop

That establishes readback capability without emitting RF and without changing BOOT.

### 9.4 Only if bank readback passes but the failure persists

The next hardware discriminator should be minimal and targeted:

- one data-domain configuration generation counter;
- one data-domain shadow checksum;
- one commit/consume receipt captured at packet start.

That would distinguish “AXI bank correct” from “decoder consumed this coherent image.” It should be considered only after the existing bank readback is used. It is much smaller and more causal than reopening the pre-CE sidecar.

## 10. Offline hardening backlog

No item below was implemented in this audit.

### Priority 0: host-only, no BOOT

1. Add the eleven LDPC bank words to verify_pl_configuration_registers().
2. Store the canonical expected image in the manifest, not only inferred parameters.
3. Fail closed on any mismatch before TX.
4. Add an offline test that verifies the address sequence and exact manifest ledger for the C=3 profile.

### Priority 1: firmware protocol, requires a later BOOT only if adopted

1. Parse register values as explicit uint32_t, not signed int.
2. Assign the callback return to cmdParse()’s status.
3. Define a writeRegVerified command or ACK containing:
   - address;
   - requested value;
   - readback value;
   - status;
   - transaction ID.
4. Use actual receive length and explicitly NUL-terminate the command buffer.
5. Propagate sendUDPcmd() failure instead of always returning success.

The current generic readReg command already makes these changes unnecessary for the immediate discriminator.

### Priority 2: RTL hygiene, not justified yet for this question

1. Change the AXI read mux to process(all) or include slv_reg8..11.
2. If bank readback passes but coherent-consumption remains suspect, introduce an atomic commit/shadow-bank CDC contract.
3. Expose a data-domain generation/checksum receipt, not merely host-domain write counters.

Accepted/stalled AXIS beat counters answer a different data-path question. They do not substitute for configuration readback.

## 11. Evidence ledger

| Claim | Direct evidence | Confidence |
|---|---|---|
| B-series used known-good BOOT hash | SD receipt plus B manifests | High |
| B-series used fixed packer runner | build/experiment_runner SHA-256 equals B manifests | High |
| C=3 host image is deterministic | unit test and exact eleven-word vector | High |
| Host write has no reply | lib/cmd_manager.cpp:21-62 | High |
| UDP send success is only local sendto success | lib/udp_transport.cpp:110-123 | High |
| Firmware executes arrived commands serially | arm_baremetal_app/udp_driver.c:97-115 | High |
| Firmware write has no readback/UDP ACK | arm_baremetal_app/cmd_parser.c:60-68 | High |
| Dispatcher ignores callback return | arm_baremetal_app/cmd_parser.c:126-190 | High |
| LDPC bank address/width is 0xB000D000, 32-bit | known-good XSA BDA/HWH | High |
| R0..R10 are writable | LDPCdecoder_AXI_LITE.vhd:224-386 | High |
| R0..R10 are readable | LDPCdecoder_AXI_LITE.vhd:464-520 | High |
| RTL internally creates AXI write response | LDPCdecoder_AXI_LITE.vhd:388-409 | High |
| Current runner omits LDPC config readback | experiment_runner.cpp:4515-4643 and manifests | High |
| Config crosses non-atomically per bit | LDPCdecoder_top_v2_wrp.vhd:286-449 | High |
| Exact bank image was present in B1/B2/B3 | No direct evidence | Unproven |
| Decoder consumed coherent image in B1/B2/B3 | No direct evidence | Unproven |
| A lost LDPC write caused B1 | Compatible but weakened by completed preflight; not established | Low-to-medium |

## 12. Final answer to the audit questions

### Was there ACK-before-write or write-completion?

No. Host writes are fire-and-forget. There is no end-to-end ACK at any stage.

### Were address, width, and order correct at the host?

Yes:

    base 0xB000D000
    eleven 32-bit words
    4-byte ascending addresses
    canonical C=3 packing matches RTL bit slices

The host call order is deterministic. Network delivery/order is not acknowledged.

### Can the existing hardware read the configuration back?

Yes. The known-good AXI-Lite bank implements reads for R0..R11. R0..R10 cover the eleven-word live image.

### Did existing B1/B2/B3 results prove that hardware received it?

No. They prove the requested image and many other register readbacks, but not the LDPC bank.

### Is a new RTL/BOOT needed for the next discriminator?

No. First add fail-closed host readback of 0xB000D000 through 0xB000D028.

### Would that completely prove the decoder configuration?

No. It proves AXI-Lite bank contents. A separate data-domain consume receipt is needed only if exact bank readback passes and failures persist.

## 13. Files inspected and commands run

Production/source files inspected:

- include/defines.h
- include/ldpc_configuration.h
- lib/ldpc_configuration.cpp
- lib/radio_control.cpp
- lib/cmd_manager.cpp
- lib/udp_transport.cpp
- experiments/experiment_runner.cpp
- arm_baremetal_app/cmd_parser.c
- arm_baremetal_app/udp_driver.c
- fpga/IP_REPO/5G_TESTBED/LDPC_DECODER_V2_5G_IP/src/LDPCdecoder_AXI_LITE.vhd
- fpga/IP_REPO/5G_TESTBED/LDPC_DECODER_V2_5G_IP/src/LDPCdecoder_top_v2_wrp.vhd
- tests/ldpc_configuration_tests.cpp
- B1/B2/B3 manifests, run logs, and split6 reports
- SD known-good BOOT receipt
- archived known-good XSA, BIF, firmware sources, and BSP xil_io.h

Offline verification:

    cmake --build build --target ldpc_configuration_tests -j2
    ./build/ldpc_configuration_tests
    sha256sum build/experiment_runner
    archive/source SHA-256 comparisons
    known-good XSA BDA/HWH static inspection

No RF operation, board access, SD write, BOOT generation, synthesis, implementation, or RTL/production edit occurred.
