# SSB-guard-10 RX6 diagnostic: decision record

## Run boundary

This was one explicitly authorized 2.4 GHz conducted RX6/TX7.2x experiment:

```text
QPSK, n_re=145, 490/1024, BW_HIGH
fixed 20 dB conducted path
1 RX-disabled warm-up + 20 measured waveforms
only timing change from the historical generic profile:
  --ssb-post-load-settle-ms 10
```

No RTL, bitstream, BOOT image, waveform, rearm, per-packet configuration, or
pre-CE sidecar setting was changed. Same-packet CE, energy, and CFO exports
were enabled for the measured packets.

The immediately preceding zero-TX preflight passed RFDC raw readback, 28 PL
configuration readbacks, the two-read 11-word LDPC receipt, and both stale-UDP
queue checks.

## Delivery and decode

- 21 transmitted waveforms: one RX-disabled warm-up plus 20 measured.
- 20 / 20 complete 2904-byte RX datagrams.
- No desynchronization, UDP overflow, NIC RX drop, or short receive in either
  failed packet.
- 18 / 20 CRC pass; total BER = 13733 / 430080 = 3.1931%.

| Packet | CRC / BER | C=3 fingerprint | CE / energy observation |
| --- | --- | --- | --- |
| 0 | fail, 10752 / 21504 = 0.5 | all three sections fail; all three 68-byte filler tails exact zero | CE median -27.31 dB vs pass median; corrected CE coherence 0.0954; noise 52.31x pass median; signal power normal (1.068x) |
| 11 | fail, 2981 / 21504 = 0.138625 | first two sections exact; third section fails; all filler tails exact zero | CE median +0.18 dB vs pass median; corrected CE coherence 0.99884; noise 0.65x pass median; signal power 1.037x |

Both CFO values are within the measured passing-packet CFO range. Therefore
the scalar CFO value alone does not distinguish either failure.

## Decisions supported by this run

### 1. Post-SSB-load completion wait is not a sufficient root cause

Packet 0 remains a full failure with the 10 ms guard and retains the same
CE-collapse/high-noise signature seen in the historical sideinfo failure.
The hypothesis that the generic runner fails only because it triggers before
the SSB DMA/LBM load completes is therefore strongly rejected as the primary
explanation. A single run cannot prove that the wait never has any effect, but
it is not a justified path for further timing tweaks.

### 2. The two recurring RX6 failure shapes are separate fault boundaries

The same capture contains both patterns:

```text
Packet 0 : CE/acquisition-side abnormality -> full decoded-packet corruption
Packet 11: CE/energy/CFO normal            -> third-code-block-only corruption
```

Packet 11 is particularly important: it is a complete, unshifted UDP payload
with a normal CE observation, yet its first two decoder-defined sections are
byte exact and the third is not. This moves the third-section mechanism to a
boundary at or after the CE export / RX6 digital processing, rather than to
the RF path, PSS completion wait, or host datagram delivery.

It still does not name a particular RTL wire or FIFO. The preserved filler
tails rule out the simplest one-64-bit-beat loss model; the known C=3
`jump_first_1` rate-recovery branch remains the most specific digital boundary
to audit before making any RTL change.

## What this run does not establish

- It does not identify whether Packet 0 arises from PSS timing, AGC state,
  a CE-path state, or another acquisition event, because PSS-valid/AGC-lock
  telemetry is not exported per packet.
- It does not prove that normal CE is a mathematical proof that every RF front
  end state is ideal; it is evidence that the Packet 11 fault occurs later
  than the available CE observation boundary.
- It does not justify another BOOT deployment or an RTL modification.

## Next offline priority

Do not add another live run merely to repeat this result. Audit the C=3 third
code-block path offline: rate recovery (`jump_first_1`), LLR/decoder input,
and output handoff contract. Any later hardware test must be a narrow
confirmation of a specific predicted signature, with separate authorization.
