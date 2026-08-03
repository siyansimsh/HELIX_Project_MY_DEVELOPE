# OTA Campaign Sequence：2.4 GHz → 5.25 GHz

日期：2026-07-29

> 2026-07-30 update: the prior 5.25 GHz BW-low branch is preserved as
> historical evidence, but the current candidate is F02: 5.25 GHz,
> `BW_MODE_HIGH`, QPSK/490, TX7.2x/RX6. It uses the operator-provided
> VERT2450 4.9-5.9 GHz deployment assumption. See
> `docs/5P25_BW_HIGH_OTA_PROFILE.md`; this does not authorize hardware TX.

## 正式順序

```text
Phase A
2.4 GHz TX7.2x/RX6 QPSK/490 communication baseline
        ↓
Phase B
2.4 GHz exact-artifact/decoder-gated parameter experiments
        ↓
Phase C
5.25 GHz BW-high QPSK/490 host validation
        ↓
Phase C2
5.25 GHz zero-TX RFDC preflight
        ↓
Phase C3
5.25 GHz TX7.2x/RX6 five-packet pilot
        ↓
Phase D
5.25 GHz compatibility report and supported parameter experiments
        ↓
Phase E
MP4 end-to-end file transmission demo
        ↓
Phase F
sensing metadata / CFR / CIR / Doppler / RD-map
```

## Current position

截至2026-07-29：

- 2.4 GHz TX7.2x/RX7.2x continuous-RX 5-packet control已strict PASS。
- 下一個2.4 GHz hardware cell仍是TX7.2x/RX6 continuous-RX 5-packet pilot。
- F02 5.25 GHz BW-high Phase C host validation已完成；尚未授權hardware access。
- 5.25 GHz zero-TX preflight尚未授權、尚未執行。
- 5.25 GHz pilot尚未授權、尚未執行。

因此建立5.25 GHz infrastructure不會插隊取代目前2.4 GHz RX6 baseline。

## Frequency branches

| Branch | Status | Role |
|---|---|---|
| 2.4 GHz MFB/BW-high | primary active baseline | communication regression |
| 4.95 GHz HFB 4–5/BW-low | preserved feasibility branch | historical/feasibility evidence |
| 5.25 GHz HFB 5–6/BW-low | preserved historical branch | BW-low feasibility evidence |
| 5.25 GHz HFB 5–6/BW-high | host validated, hardware not run | current F02 candidate under operator-provided 4.9–5.9 GHz antenna assumption |

不刪除或覆寫任何branch的results、raw packets、manifest或decoder outputs。

## Authorization boundaries

每一條線都必須停住等待operator：

1. 2.4 GHz RX6 pilot完成後停住。
2. 5.25 GHz host-only dry-run不會自動啟動preflight。
3. 5.25 GHz preflight完成後停住。
4. 5.25 GHz pilot完成後停住。
5. Pilot PASS不自動產生或執行parameter sweep。
6. Communication campaign未完成前不自動進入MP4或sensing。

## 5.25 GHz source of truth

Current F02 high-mode profile and commands:

- Profile and operator commands:
  `docs/5P25_BW_HIGH_OTA_PROFILE.md`
- Operator launcher:
  `experiments/campaigns/20260730/F02_5p25_bw_high_qpsk490_tx7_2x_rx6.sh`
- Campaign declaration:
  `experiments/campaigns/20260730/F02_5p25_bw_high_qpsk490_tx7_2x_rx6_profile.json`

Historical BW-low materials (preserved, not selected for the next hardware
gate):

- Profile與commands：
  `docs/5P25_BW_LOW_OTA_PROFILE.md`
- Machine-readable waveform profile：
  `experiments/waveform_profiles/5p25_qpsk_n145_r490_bw_low_tx7_2x_rx6.json`
- Operator launcher：
  `experiments/campaigns/20260729/F01_5p25_bw_low_qpsk490_tx7_2x_rx6.sh`
- Campaign declaration：
  `experiments/campaigns/20260729/F01_5p25_bw_low_qpsk490_tx7_2x_rx6_profile.json`
