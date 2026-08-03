# BW_MODE_LOW campaign decision — 2026-07-30

## Decision

`BW_MODE_LOW` is **suspended** for the present HELIX communication and sensing
campaigns.  No further low-bandwidth pilot, repeat, sweep, or OTA test should
be scheduled from the current BOOT/bitstream image.

This is a scope decision, not a claim that the low-bandwidth waveform artifacts
are invalid or that the hardware has been permanently disproven.

## Evidence

| Check | Result | Meaning |
|---|---|---|
| Host configuration and raw PL readback | PASS | `BW_MODE_LOW=1` reaches the intended low-bandwidth filter/SSB selection; this is not a host LOW/HIGH polarity error. |
| RX8 slot contract | PASS_STATIC | `123,792` bytes, delivered as `15×8192 + 912`, is the correct expected raw-slot transport shape. |
| F01F, 2.4 GHz conducted RX8 | no data | No complete raw slot arrived. |
| F01G, 2.4 GHz conducted RX8 | one 20-byte datagram | The data plane was active but did not deliver a valid raw slot; runner failed closed. |
| F01H, RX pre-arm discriminator | control ACK timeout | Starting raw RX before `triggerTX` is not a usable remedy because raw-stream output and bare-metal ACK traffic share the outbound UDP route. |

The remaining unknown is inside the live PSS-detection → packet-sync → raw-slot
path.  Its exact signal state cannot be observed from the host.  Resolving it
requires a permitted internal observation (for example ILA) or a modified
hardware image; neither is allowed in the current campaign.

## Consequences

- Do not retry BW-low simply to seek an occasional pass.
- Retain all BW-low profiles, waveform files, manifests, logs, and tests.
- Resume communication work only with an already supported high-bandwidth
  profile and a separately authorized physical setup.
- Begin sensing preparation with static/channel-side-information audits rather
  than assuming that BW-low RX8 is a viable capture path.

## Re-entry criteria

BW-low may be reopened only after a separate hardware-debug scope explicitly
allows one or more of:

1. Internal PSS / `packet_sync` / stream-manager observation (ILA or equivalent).
2. A controlled firmware or hardware-image experiment that reports the runtime
   PSS and slot-export state.
3. A full raw RX8 slot demonstration with the existing image, including the
   exact 16-datagram transport contract.

Until then, the result label is:

```text
BW_LOW_HOST_CONFIGURATION_CONFIRMED__RUNTIME_RAW_SLOT_UNRESOLVED__CAMPAIGN_SUSPENDED
```
