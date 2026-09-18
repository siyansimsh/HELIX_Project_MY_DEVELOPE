# F01G transport trace and F01H discriminator — 2026-07-30

## Scope and stop point

This analysis does not alter the RFSoC, RTL, firmware, BOOT image, waveform
artifacts, or any existing result.  F01H was subsequently executed once under
an explicit authorization; its result is recorded below.  No further
BW_MODE_LOW RF transmission is authorized by this document.

## F01G observed fact

F01G was conducted at 2.4 GHz on the attested XM655 MFB path with the 20 dB
inline attenuator, `TX=SPLIT7_2x`, `RX=SPLIT8`, QPSK,
`n_re=145`, `code_rate=490/1024`, `BW_MODE_LOW`, one warm-up TX, one measured
attempt, and a 20 ms guard after the SSB load.

The measured attempt did **not** create a raw capture.  Its transport record
is [Packet_0_transport.json](../operator_campaigns/20260730/F01G_2p4_bw_low_conducted_rx8_ssb_settle/20260730_042509_F01G_2p4_bw_low_conducted_rx8_ssb_settle_diagnostic1_rf2400_rxSPLIT8_txSPLIT7_2x/transport/Packet_0_transport.json):

| Field | Observation |
|---|---:|
| Expected RX8 transfer | 123,792 bytes, 16 fragments (`15×8192 + 912`) |
| Observed data datagrams | one |
| Observed wire length | 20 bytes from `192.168.5.128:10001` |
| Result | `unexpected_datagram_size`; `desynchronized=true`; fail closed |
| Socket overflow / NIC drops | zero |
| TX complete → first data datagram | 205,113 ns |

The runner deliberately wrote neither a partial `Packet_0.bin` nor a later
packet.  The 20-byte datagram is therefore evidence of a data-plane activity,
but it is **not** a complete RX8 grid and cannot prove that PSS, full-slot
packet synchronization, or the low-bandwidth data path completed correctly.

## What the source trace establishes

- `SPLIT8` exports raw frequency-grid data from the RX path.  It bypasses the
  RX6 LDPC/CRC path, so this event cannot be a decoder or rate-recovery error.
- It also does not rely on the side-information packetizer used by the
  metadata planes; a packetizer dummy pattern is consequently not an adequate
  explanation for this RX8 result.
- In `packet_sync.vhd`, an SSB/PSS synchronization event gates the output and
  a slot counter defines its output length.  A late synchronization event or
  an incomplete slot can therefore reach the downstream transport as a
  partial export.  This is a source-level mechanism, not a claim that F01G
  has proven it happened.
- The existing runner order for a measured packet is `transmit()` followed by
  `receive()`.  `receive()` sends `triggerRX` only after the TX payload has
  been queued.  The original direct-loopback example uses the same broad
  ordering, but F01G shows that the BW-low RX8 path still merits an explicit
  timing discriminator.

## F01H: one discriminating host-side change

F01H keeps every F01G physical and PHY condition fixed, including the
20 ms SSB post-load guard, one warm-up TX, 2.4 GHz MFB conducted path, 20 dB
attenuation, TX7.2x/RX8, QPSK, `n_re=145`, `490/1024`, and `BW_MODE_LOW`.

For its sole measured packet it will:

1. Enable RX as in F01G.
2. Send and acknowledge `triggerRX` **before** measured TX.
3. Wait 1 ms after that arm returns.
4. Send the measured TX waveform.
5. Collect the already armed transfer without issuing a second `triggerRX`.

The new transport JSON (schema 4) records the arm command and return times,
plus the arm-return-to-TX interval.  The host helper consumes an arm exactly
once, so a failure cannot be accidentally collected in a later packet.

### F01H interpretation contract

| F01H result | Supported conclusion | Not supported |
|---|---|---|
| Full 123,792-byte RX8 transfer | Late host RX stream arming was material for F01G. | That all BW-low waveforms or RF configurations are stable. |
| Same 20-byte fragment or no data | Post-TX host arming is excluded as the sole explanation.  The next focus is BW-low PSS / packet-sync / slot-boundary state or active hardware-image/source mismatch. | Which of those lower layers is individually at fault. |
| Transport complete but malformed grid | Host transport ordering is adequate; analyze PSS/DM-RS/CFR grid content next. | RX6 LDPC performance; RX8 has no LDPC output. |

## Host validation completed

- `cmake --build build -j4`: passed.
- `python3 -m unittest tests/operator_campaign_f01f_tests.py tests/operator_campaign_f01g_tests.py tests/operator_campaign_f01h_tests.py`: 9 tests passed.
- `experiments/campaigns/20260730/F01H_2p4_bw_low_conducted_rx8_prearm.sh --dry-run`: passed with no RFSoC connection and no TX.

The operator-facing F01H command is preserved in its dry-run output and in
its [campaign script](../../experiments/campaigns/20260730/F01H_2p4_bw_low_conducted_rx8_prearm.sh).  It requires a separate explicit live-TX authorization and the normal physical attestations.

## F01H executed result and final scope decision

F01H was run once on 2026-07-30 with the stated physical and PHY conditions.
It sent exactly one priming waveform.  After RX had been pre-armed for 1 ms,
the subsequent `triggerTX` control command timed out waiting for its four-byte
ACK.  Consequently **no measured waveform was transmitted** and no measured
RX8 grid was captured.  The immutable run directory is:

```text
results/operator_campaigns/20260730/F01H_2p4_bw_low_conducted_rx8_prearm/
20260730_043924_F01H_2p4_bw_low_conducted_rx8_prearm_diagnostic1_rf2400_rxSPLIT8_txSPLIT7_2x
```

Source routing explains why this is not a viable normal acquisition order.
`triggerRX` starts the raw stream manager, while bare-metal command replies
and the raw stream share the sole outbound UDP AXI interconnect before the UDP
stack.  In the `triggerTX` handler, bare-metal sends its ACK before it disables
the active RX stream.  Thus an active raw RX stream can prevent that ACK from
being observed by the host.  F01H rules out RX pre-arm as a safe workaround;
it does not establish any RF or decoder failure.

Combined evidence now supports these bounded conclusions:

1. `BW_MODE_LOW=1` was written and read back consistently, and source confirms
   that this selects the low-bandwidth filter branch; it is not a LOW/HIGH
   polarity error.
2. RX8's 123,792-byte / 16-datagram contract is correct.  F01G's sole
   20-byte data-port datagram is not a valid RX8 grid, and F01F supplied no
   data-plane datagram.
3. The remaining unobservable boundary is runtime PSS detection through
   packet synchronization and raw-slot production.  Verifying that boundary
   needs an internal RTL/ILA observation or a hardware-image change, both
   outside this campaign's authorized scope.

**Decision (2026-07-30):** suspend and exclude `BW_MODE_LOW` from the current
communication and sensing campaigns.  Preserve its profiles, artifacts,
host tests, and these results for a later hardware-design investigation; do
not interpret the decision as deleting or disproving the static low-bandwidth
artifact contract.
