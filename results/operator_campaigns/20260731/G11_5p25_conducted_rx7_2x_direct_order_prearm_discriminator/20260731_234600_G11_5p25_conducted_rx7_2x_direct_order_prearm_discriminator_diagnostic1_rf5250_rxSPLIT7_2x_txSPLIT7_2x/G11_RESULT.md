# G11 live result

- Profile: 5.25 GHz conducted, HFB_DAC_02 to SHFB_ADC_01, 20 dB inline
- PHY: BW_MODE_HIGH, QPSK, n_re145, code_rate 490/1024, TX7.2x/RX7.2x
- Control: direct-loopback initialization plus RX stream pre-arm 1 ms before every measured TX
- RFDC/PL readback: PASS
- Transmitted: 1 priming + 5 measured
- Received: 0/5
- Per-packet transport: five `timeout_no_data`, zero observed datagrams
- Socket overflow: 0 for every packet
- Transport desynchronization: 0
- Observed RX-arm-return to TX-start guards: 1.079639, 1.131442, 1.063397, 1.170086, 1.124188 ms

## Decision

The pre-arm control did not restore any RX7.2x grid. Late host `triggerRX` by
itself is not a sufficient explanation for the current all-or-nothing failure.
The current capture cannot distinguish no PSS/energy event from a failure after
PSS but before stream export because the active bitstream has no pre-gate event
counters. Stop without repeat, +3 dB, OTA, or full-run follow-on.
