# F01C zero-TX preflight result

Date: 2026-07-30  
Boot/session: `20260730_0148_5p25_hfb_boot_sd_init_ok`

## Result

`PASS_ZERO_TX_F01C_2PASS_100MS`

- RFDC programming passes: `2`
- Settle after each Nyquist/NCO stage: `100 ms`
- Total programmed-stage wait: `400 ms`
- RFDC raw readback: PASS
- BW_MODE_LOW PL readback: `28/28` exact matches
- RX enable/disable preflight: PASS
- SSB waveform loaded: no
- TX waveform loaded: no
- Transmitted waveforms: `0`

The two-pass/100-ms programming sequence is accepted by the current
boot/session and produces the same expected RFDC register values as F01.
This preflight does not distinguish an active-mixer update failure from a
PSS/acquisition failure because it intentionally emits no waveform.

## Next bounded decision

The prepared F01C live diagnostic changes only RFDC repetition/settling
relative to F01. It retains:

- 5.25 GHz, XM655 HFB 5–6 GHz;
- BW_MODE_LOW;
- TX7.2x/RX6;
- QPSK, n_re=145, code_rate=490/1024;
- one priming waveform, 10 ms initial RX settle, five measured packets;
- the exact pinned F01 SSB, TX and MAT-reference artifacts.

Before its first TX, the runner must also read back the SSB LBM length
register. Maximum live transmissions are exactly one priming plus five
measured waveforms, with no automatic follow-on.
