# F01 zero-TX register readback result

Date: 2026-07-30  
Boot/session: `20260730_0148_5p25_hfb_boot_sd_init_ok`  
Hardware TX: **none**

## Outcome

`PASS_ZERO_TX_RFDC_AND_PL_REGISTER_READBACK`

- Transmitted waveforms: `0`
- RFDC raw readback: PASS
- BW_MODE_LOW PL configuration readback: `28/28` exact matches
- Preflight RX enable/disable: PASS

This result contradicts the narrow hypothesis that the F01 no-data captures
were caused by `configure_radio()` writes not reaching the PL register bank.
It does not prove analog RF output, active NCO update, PSS detection, or
packet-sync completion.

## RFDC evidence

| Item | Expected | Actual | Result |
|---|---:|---:|---|
| DAC NCO word | `0x55CC00000000` | `0x55CBFFFFFFFF` | PASS, −1 LSB |
| ADC NCO word | `0xAA3400000000` | `0xAA3400000001` | PASS, +1 LSB |
| ADC paired NCO word | `0xAA3400000000` | `0xAA3400000001` | PASS, +1 LSB |
| DAC/ADC Nyquist parity | odd | odd | PASS |
| DAC/ADC update source | tile | tile | PASS |
| ADC calibration | Mode2 | Mode2 | PASS |

The requested F01 mixer signs are DAC `+5250 MHz` and ADC `−5250 MHz`.
The effective RFDC NCO magnitude is `1317.84 MHz` after zone-3 aliasing.

## PL evidence

All 28 checked registers matched exactly. The set covers:

- stream-manager RX/TX MSS and IFG;
- TX OFDM, grid insertion and BW-low ×8 upsampler selection;
- RX CFO control and BW-low ×8 filter selection;
- SSB ring-buffer delay and slot length;
- RX OFDM, AGC and dynamic-buffer configuration.

The complete address/expected/actual list is stored in `manifest.json` under
`phy.pl_configuration_readback.registers`.

## Remaining fault boundary

1. `XRFdc_ResetNCOPhase()` or `XRFdc_UpdateEvent()` did not become active even
   though the programming registers read back correctly.
2. No usable analog RF reached the selected HFB ADC path.
3. The BW-low TX/SSB waveform was emitted but the PSS detector did not assert
   `pssenergyValidOut`.
4. PSS detection occurred but `packet_sync`/RX export did not complete.

The next single-variable diagnostic keeps the exact F01 waveform, RF, split,
antenna setup and acquisition flow, changing only RFDC programming from
`1 pass / 10 ms` to `2 passes / 100 ms`.
