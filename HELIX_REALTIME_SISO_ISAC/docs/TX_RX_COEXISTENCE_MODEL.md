# Same-owner TX SDK and Context RX coexistence model

This is a finite offline integration gate toward the continuous SISO ISAC
system. It is not RF loopback, indefinite streaming, live video, coherent RD,
physical ADC timing, a firmware deployment or a production25ms qualification.
The RX input is new arithmetic stimulus; it is not the transmitted TX waveform.

The first candidate adds three test files to the accepted source988 platform:
`tests/rtl/ps_context_combined_tb.sv`, `tests/ps_context_combined_checks.py` and
`tests/ps_context_combined_analysis.py`. Source991 leaves every prior source988
hash unchanged. Production RTL, C backends, BSP, original routed P3 DCP,
license and shared bitstreams are unchanged. Qualification remains scoped to
the exact run receipt, source map and executed dependencies.

## Ownership and sequence

The same original MAC and `ps_context_bulk_platform_island` contain the
retained ARP/state-machine/bulk paths, guarded FFT and three MAC completion
owners. HRC controls and ordinary SDK commands share one C HSC/HFS/HMS and one
SDK DMA register model. The new actor does not add a parallel HDS owner.

```mermaid
flowchart LR
    RX[Original MAC RX] --> R[Retained routing]
    R --> HRE[HRC to HRE]
    HRE --> C[One SDK DMA model and C HSC/HFS/HMS]
    R --> C
    C --> AXM[HCT and actual AXM callbacks]
    AXM --> CFG[FCG1 and RXS1 through PS AXI model]
    C --> HRT[HRT owner0]
    C --> ASCII[Original TX handlers and LWE owner1]
    R --> TX[Stream manager and TCC1 / IFFT / CP / FIR]
    TX --> DAC[DAC trace]
    TX --> START[Actual first TX start event]
    START --> INPUT[New arithmetic RX input]
    INPUT --> FFT[Guarded FFT and retained source Context]
    FFT --> DATA[RXM1 owner2]
    HRT --> MAC[Same original MAC TX]
    ASCII --> MAC
    DATA --> MAC
```

The retained normal TX sequence remains loadSSB ticket2, actual ACK16 MAC
completion, modeled DMA/cache/IOC, original loader and GPIO path, actual TX
handlers, TGP1/TCR1, and two distinct canonical full-grid admissions. All RX
FCG1/RXS1 requests are fresh Ethernet HRC transactions after that loader phase.
HRE control sequence, SDK RX transfer ticket and global SDK TX sequence are
different identities and are recorded independently.

RX PREPARE/START precede the finite TX source epoch. Only the actual first TCC
RF start event launches the arithmetic RX input. No new RPC is inserted between
the two TX grid admissions or before END. After the original END sequence,
the model waits for complete TX and all12 RXM1 MAC TERM events before allowing
idle RF-clock gating during the subsequent native RX STOP/bank/release calls.
There is no clock pause inside the observed arithmetic/data epoch.

## Mandatory oracles

- At least137 fresh native controls, all RX registers over Ethernet, three
  exact RXS1 banks (`0x33`, `0x285`, `0x131`), actual C HWE bank reads and ACK
  after native retirement, with one shared HSC/HFS/HMS owner.
- Actual RX XGMII frame sequence equal to the newly published HRC/SDK input
  sequence, with original MAC good-frame counts matching all played frames.
- Exact source-window ordinal -> SOF Context and all12 received RXM1 Contexts,
  six UInt64 fields above2^53, 15,360 input words and 12,180 tap/selected/RAM
  words, and97,440 tap-to-Host bytes identical. Metadata values are TB
  assertions, not measured ADC/applied synchronization/CFO/CPE/NCO epochs.
- Actual same-RF-edge overlap of RX input and FFT output with DAC valid, using
  an event trace from the model. Neighboring Host timestamps are not evidence.
- Complete AXIS/MAC frame stream with correct byte order, minimum-frame
  padding, Ethernet FCS, IP/UDP checksums and all three owner totals. Every
  ASCII reply binds actual C payload, RX ticket and HLE completion bank to its
  owner1/frame ordinal. The actor does not decode a partial online MAC suffix
  or assume that a control operation adds exactly one global MAC frame.
- Original TX CONFIG-to-FINAL closure, two canonical grids,24 UDP fragments,
  24,360 grid words,30,944 OFDM words and247,552 DAC words with no valid gap.
  A separate completed-data numerical analysis must still check the actual
  IFFT, bit slice, CP, FIFO, FIR input, FIR convolution and DAC cast. A
  functional coexistence PASS alone leaves that numerical gate pending.

Owner status logs retain the first sample and every counter/pending/fault
transition. Unchanged idle duplicate rows are omitted. Complete AXIS and MAC
byte traces remain available for independent counter-prefix checks.

## Execution and recovery

The first execution, `results/rx_context_combined_001`, stopped during RTL
compilation because the owner-trace wires preceded the counters they
referenced. No C actor or simulator was started. The correction only moved
that identical declaration block after the DUT; removing the block from both
versions yields identical text. Production RTL and C are unchanged. See
`results/rx_context_combined_correction_001/CORRECTION_001.json`.

Execution002 compiled/elaborated successfully and reached the loader's
callback91 settle of1,002 model microseconds. Its C actor then actually exited
with `TimeoutError`: the new bridge override had accidentally replaced the
qualified parent callback91 Host wait of1,800 seconds with180 seconds. The
failed receipt, source pins and actual parent waits remain preserved.

Correction002 changes only the new Python actor: existing callbacks now
delegate to the qualified parent's wait policy, and only new completion
callback134 has its own1,800-second Host wait. C/model deadlines and production
RTL/C are unchanged. This is a corrected attempt after witnessed process
termination, not a restart because a tool observation timed out.

Preparation003 is under
`results/rx_context_combined_execution_preparation_003`; its execution root is
`results/rx_context_combined_003`. Its receipt determines the outcome. The
driver uses actual origin parent waits, a sticky top failure latch, the DSP
failure marker, immutable source/dependency pins, and cooperative stop files.
The six-hour Host group bound is separate from C/model transaction deadlines.
The retained TX SDK008 peer runtime was approximately10,961 seconds.

Read `CURRENT_STATUS.md` for the current process handle and outcome. Poll the
same admitted job; an observation timeout is not permission to restart it.
Freeze its source map while it is running. Preserve all failed attempts and
original receipts. No original P3 open, deployment, board, wiring or RF action
is authorized by this model.

The subsequent numerical adapter is prepared under
`results/rx_context_combined_numeric_preparation_001`. It copies the established
no-fit numerical algorithm byte-for-byte and adapts only the receipt/input
gate to this owned run. The separate runner refuses admission while any owned
job is active or the functional run lacks its PASS receipt. It validates all
nine original successful origin waits and records its own actual parent wait.
It analyzes the same completed trace files in a fresh output root; no model,
TX, RF, decoder or CRC experiment is rerun. The numerical gate remains pending
until that separate analysis actually completes.
