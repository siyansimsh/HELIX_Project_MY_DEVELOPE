# G06/G07 RX8 visibility decision

G06 and G07 use the same 5.25 GHz BW_MODE_HIGH, QPSK, `n_re=145`,
`code_rate=490/1024`, TX7.2x/RX8 and direct-loopback ordering.  Both request
one priming waveform and five measured receive attempts.  The physical link is
the only intentional difference.

| Capture | Link | RX8 complete slots | Packet payload | Interpretation |
|---|---|---:|---|---|
| G06 | Controlled indoor OTA, VERT2450 antennas, no inline attenuator | 0/5 | 0/123,792 bytes per attempt | No PSS-gated RX8 slot export. |
| G07 | HFB_DAC_02 → SMA → 20 dB attenuator → SMA → SHFB_ADC_01 | 5/5 | 123,792/123,792 bytes; 16/16 UDP datagrams per packet | RX8 PSS-gated time-domain export works in the current boot session. |

G07 raw RX8 energy was stable: RMS `0.00377287–0.00379424` full-scale,
mean power `-48.467–-48.418 dBFS`, and zero saturated/near-full-scale int16
words. These are saved-digital-sample metrics, not calibrated ADC dBm.

## Decision

The G06 no-payload result is not explained by a generic RX8 export or host
transport failure: G07 reaches the same RX8 export point with complete,
instrumented UDP transport. The current 5.25 GHz OTA failure is therefore
upstream in the OTA RF/acquisition condition: antenna routing, geometry,
polarization, received level, or PSS acquisition margin.

RX8 is still PSS/SSB-gated, not a free-running ADC tap. G06 alone could not
prove zero analogue ADC energy; G07 supplies the required control showing that
this RX8 gate/export path operates for the same digital profile and boot
session. It does not identify which OTA physical factor is limiting.

No additional RF transmission was initiated after G07.
