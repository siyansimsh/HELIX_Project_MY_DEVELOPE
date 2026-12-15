# HELIX Real-Time SISO ISAC

**RFSoC-based Hardware–Software Co-Design for Integrated Sensing and Communication**

> - **Evidence cutoff:** 2026-12-15 (UTC+8)
> - **Active hardware:** P3PDUA / P3PDUA_A2
> - **Active application:** V3 bounded TDM ISAC

本子專案將 HELIX 通訊實驗平台延伸為單站 SISO ISAC 系統：同一套 RF 鏈同時提供實體通訊、通道量測、Range–Doppler 感測與即時影像應用。重心是 FPGA、A53 Firmware、Host 軟體與 RF 的協同設計，不是單一感測演算法。

大型 B 架構於 2026-12-02 決策後凍結；現行主線是在 P3 基線上逐步改良。

---

## 1. Baseline

```
Carrier            4.900 GHz          Bandwidth mode   BW_LOW (52.2 MHz)
SCS                30 kHz             Active SC        1,740
OFDM symbols       14                 FFT size         2,048
Modulation         QPSK               LDPC rate        490/1024
Functional split   TX7.2x / RX7.2x    Host link        10 GbE / UDP
```

## 2. Validation Status

| Capability | Evidence | Status |
| --- | --- | --- |
| 4.900 GHz communication | Physical conducted | Validated |
| Phone JPEG transmission + COMM/SENSE TDM | Physical conducted | Validated |
| Finite replay, RX drain, AGC fix, RF timestamps | RTL + physical conducted | Validated |
| A2 RX tracking | Physical conducted | Single-boot PASS |
| OTA human motion sensing | Physical OTA | Experimental evidence |
| Fan micro-Doppler | Physical OTA + acoustic | Preliminary |
| A2 OTA tracking | Physical OTA (12/14, one boot, 3 × 120 s) | Validated: missing-IQ bursts 15.0% → 0 |
| OTA live demo (`demo-day --mode ota`) | Physical OTA (12/14, 12/15; P3PDUA and P3PDUA_A2) | Validated: 300 s runs, 101–115 JPEG |
| RFDC QMC ×2 gain | Physical A/B (12/14, ×1/×2/×1) | Clamp confirmed, no SNR gain; demo uses ×1 |
| Historical B architecture | Partial control-plane | Frozen |

Validation applies only to the recorded image, software version, RF setup and scope. Passing one evidence level (unit test → offline shim → RTL sim → routed → conducted → OTA) does not qualify the next.

---

## 3. Hardware Lineage

```mermaid
flowchart LR
    P3[P3 baseline] --> P31[P31 DMA/cache/GIC] --> P3P[P3P finite replay + timestamps]
    P3P --> P3PD[P3PD firmware RX drain] --> P3PDU[P3PDU UPS fix] --> P3PDUA[P3PDUA AGC fix] --> A2[P3PDUA_A2 RX tracking]
```

| Image | SHA-256 prefix | Change |
| --- | --- | --- |
| P3 | `867e2b05` | RF communication baseline |
| P31 | `41b34a93` | Firmware DMA / cache / GIC |
| P3P | `2d278e68` | Finite replay, DONE32, RF timestamps |
| P3PD | `43c559a7` | A53 multi-grid RX drain |
| P3PDU | `4b759bd1` | LOW-BW upsampling serializer under backpressure |
| P3PDUA | `af817d3b` | AGC signed fixed-point gain polarity |
| P3PDUA_A2 | `9a90142c` | Fixed-cadence RX tracking |

Short prefixes are for navigation only. Use the full hash and per-run identity checks before any experiment.

---

## 4. Architecture: What Runs Where

| Stage | Host | PS (A53 firmware) | PL + RFDC |
| --- | --- | --- | --- |
| TX | Bytes → TB → LDPC → QPSK → RE mapping + DMRS → frequency-domain grid | UDP control, DMA buffers, cache maintenance, triggering | Finite grid replay → OFDM modulation → upsampling → DAC |
| RX | Channel estimation, equalization, decoding, CRC/SHA, reassembly; CFR → Range–Doppler | Multi-grid RX drain, completion status, UDP export | ADC → AGC → PSS sync → RX tracking / RF timestamp → OFDM demodulation |

One grid = 1,740 × 14 complex values = 97,440 bytes.

**Why 7.2x on both ends:** the Host knows every transmitted symbol, so the same waveform serves communication and channel measurement.

Hardware notes:

- **P3PDU** fixes a half-word hold issue in the upsampling serializer under FIR backpressure. N=64 full-chain RTL: 7,921,664/7,921,664 DAC-bound beats, DONE32 = 64, 0 protocol faults.
- **P3PDUA** fixes AGC signed Q8 gain inversion.
- **A2** keeps a regular slow-time aperture despite ±32-tick PSS candidate jitter. It cannot recover windows with no PSS detection.

---

## 5. Real-Time ISAC Application

```mermaid
flowchart LR
    PHONE[Phone camera] --> HTTPS[HTTPS ingress] --> Q[Latest pending JPEG] --> ENC[MATLAB encoder]
    ENC --> SCHED[TDM scheduler]
    KNOWN[Known sensing grid] --> SCHED
    SCHED --> NATIVE[Persistent C++ session] --> BOARD[ZCU208]
    BOARD --> VERIFY[Integrity + window checks]
    VERIFY --> DEC[Decoder] --> GUI[Dashboard]
    VERIFY --> RD[Sensing processor] --> GUI
```

- **COMM:** JPEG → transport blocks → grid → RF → decode → CRC / SHA-256 → publish. One TB carries up to 2,544 bytes of JPEG data (5,088 bytes with two TBs).
- **SENSE:** finite replay of a known grid with RF timestamps. N = 16 windows gives 124.10 Hz Doppler bins; N = 64 gives 31.02 Hz.
- **V3 session:** persistent native session, phone authentication, latest-frame replacement, independent COMM/SENSE scheduling, renewable authorization, rolling retention, dashboard STOP.

Application publication rate is not PHY throughput or RF duty cycle.

## 6. Sensing Processing

```
Known TX symbols X[k,m] + received Y[k,m]
  → CFR  H[k,m] = Y[k,m] / X[k,m]
  → range IFFT → complex range profile
  → slow-time Doppler FFT → Range–Doppler map
```

| Grid period | Doppler (N = 16) | Range bin spacing |
| --- | --- | --- |
| 503.646 µs (123,776 ticks @ 245.76 MHz) | ±992.76 Hz, 124.1 Hz bins | ≈ 2.87 m |

Optional processing: MTI clutter suppression, Hann window, `amp_slot` / `amp_mean` amplitude compensation. When a near target shares the direct-path range bin, removing common phase can also suppress the target, so compensation is chosen per scenario with controls.

---

## 7. Selected Physical Results

| Date | Image | JPEG | RD maps | DEGRADED | Mean JPEG interval |
| --- | --- | --- | --- | --- | --- |
| 2026-12-07 | P3PDUA | 30 | 30 | 0 | 1.823 s |
| 2026-12-09 | P3PDUA | 108 | 145 | 0 | 1.972 s |
| 2026-12-10 | P3PDUA_A2 | 313 | 318 | 0 | 2.140 s |

Host version history: V2 4.717 s → V2.1 3.397 s → V2.2 2.085 s → V2.3 1.823 s. Configurations and timing boundaries differ, so compare with care.

- **AGC (12/07, static conducted):** 0/2,704 polarity inversions; 152/152 original RD peaks at 0 Hz.
- **A2 (12/10, conducted, 852.8 s):** 318/318 SENSE bursts, 4,770/4,770 exact 123,776-tick intervals, 11 early / 22 late candidates, 0 miss / 0 loss.
- **OTA walking (12/10, N = 64):** +10.7 dB at −31 Hz and +10.5 dB at +31 Hz versus static control. This shows motion sensing, not calibrated range or velocity.
- **OTA fan:** band energy (±155–186 Hz) vs. FAN_OFF: FAN_ON +8.6 dB, BOOK shield +9.4 dB, METAL shield +1.5 dB. Acoustic Welch peak 167.72 Hz. RPM reference pending.

### OTA results (2026-12-14 / 12-15)

Dual VERT2450 antennas about 13 cm apart, no external attenuation, no amplifier, phone camera input, N = 64 sensing windows.

| Date | Image | JPEG | RD maps | DEGRADED | CRC failures | Mean JPEG interval | Receipt |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-14 BOOT02 | P3PDUA | 101 | 103 | 43 | 0/101 | 2.87 s | [SUMMARY](results/p3_lab_20261214_P3PDUA_boot2/SUMMARY.md) |
| 2026-12-15 BOOT04 m1 | P3PDUA | 110 | 106 | 7 | 0/110 | 2.61 s | [TDM_RECEIPT](results/P3PDUA_20261215_BOOT04_ota_demo_m1/TDM_RECEIPT.json) |
| 2026-12-15 A2 BOOT01 | P3PDUA_A2 | 83 | 83 | 0 | 0/83 | 3.51 s (host screen recording) | [SUMMARY](results/p3_lab_20261215_P3PDUA_A2_boot1/SUMMARY.md) |
| 2026-12-15 A2 BOOT02 | P3PDUA_A2 | 115 | 118 | 6 | 1/116 | 2.52 s | [SUMMARY](results/p3_lab_20261215_P3PDUA_A2_boot2/SUMMARY.md) |

- **OTA live demo:** every run above ended on its 300 s limit with RX disabled. In OTA demo mode a single CRC failure is not published, the last good frame stays on screen and the session continues; five consecutive failures stop it. A2 BOOT02 exercised this once on hardware (held 6.3 s, then resumed). A2 BOOT01 (screen recording on the Host) averaged 3.51 s, A2 BOOT02 (no recording) 2.52 s; 0.88 s of BOOT01's extra 0.90 s over m1 was synchronous-write wait. This is consistent with host I/O load from screen recording (one A/B pair, not a confirmed cause). Details: [LAB_20261214_SUMMARY §8, §11](docs/LAB_20261214_SUMMARY.md), [LAB_20261215_SUMMARY §4, §8, §9](docs/LAB_20261215_SUMMARY.md), [three-run analysis](results/lab_20261215_a2_boot2_analysis_001/).
- **A2 OTA tracking (12/14, 3 × 120 s):** complete 64-window bursts 79.0% (P3PDUA, 4 runs) → 95.8% (A2); bursts with opened windows but missing IQ 15.0% → 0. A2 does not recover windows with no PSS detection (unopened 0.42% → 0.10%, not credited to A2). Walking vs. static at ±31/±62 Hz: +8.9 dB (95% CI 7.3–10.4) vs. control +0.8 dB. Receipts: [LAB_20261214_SUMMARY §7](docs/LAB_20261214_SUMMARY.md), [walk_rd2](results/P3PDUA_A2_20261214_OTA01_walk_rd2/SUMMARY.tsv), runs `results/P3PDUA_A2_20261214_OTA01_a2_{off_w64,walk_w64,off_w64_r3}`.
- **QMC ×2 (12/14, ×1/×2/×1):** received level +5.97 dB (theory 6.02 dB, ×1 drift 0.017 dB), judged `CLAMP_CONFIRMED`: AGC is already at maximum gain and does not absorb the extra gain. Signal and noise rise together, so SNR did not improve (16.8 dB at ×1, 16.6 dB at ×2). The demo therefore keeps QMC at ×1. Receipts: [LAB_20261214_SUMMARY §3](docs/LAB_20261214_SUMMARY.md), [qmc_judge.json](results/P3PDUA_20261214_QMC01_qmc_judge.json).

Details: [EXPERIMENT_INDEX.md](docs/EXPERIMENT_INDEX.md).

---

## 8. Operation

Offline (zero RF), from this directory:

```bash
scripts/test-demo-day --sense-every 2 --frames 6
scripts/demo-day --mode offline
scripts/demo-day --mode ota-offline --ota-geometry "雙 VERT2450 相距 13 cm"
```

Physical conducted runs follow the demo-day runbook: image verification, exclusive hardware use, UART/pcap recording, cold-boot quality gate, bounded authorization, V3 session, controlled stop.

Physical OTA uses `demo-day --mode ota` with an explicit `--ota-geometry`. It ran on hardware on 12/14 (P3PDUA) and 12/15 (P3PDUA and P3PDUA_A2, with automatic A2 TRACK ON); see §7. Do not screen-record on the Host during a demo.

All physical RF, card deployment, cabling or RFDC changes require separate operator authorization. The hardware is shared, so confirm exclusive use first.

## 9. Known Limitations

- **OTA synchronization margin:** OTA grid power is well below conducted, so AGC may sit at its gain limit and PSS detection is sensitive to low amplitude. The ~2–4 dB margin is a model estimate, not a measurement.
- **QMC gain:** ×2 clamps (+5.97 dB level, no SNR gain, see §7), so it is not a fix for weak OTA links; the demo uses ×1.
- **OTA empty bursts:** in OTA demo mode only, a zero-stamp, zero-IQ burst is logged as DEGRADED, with a limit on consecutive empty bursts.
- **Window identity:** UDP IQ has no in-band window ID, so pairing is `ORDERED_CANDIDATE`, not proof of a mismatch-free pairing.

## 10. Historical B Architecture (Frozen)

A separate large-scale reconstruction (PFS1, AXM/HPM, RXR1/RXM1, mailbox, CDC closure) is preserved. B4.1 passed 18/18 physical control reads, but the RX transaction returned zero data bytes and TX was never qualified. It is not a capability of the active P3PDUA/A2 system.

## 11. Environment and Documents

Linux host · Python ([requirements.txt](requirements.txt)) · C/C++ (Boost, OpenSSL) · MATLAB + 5G Toolbox · Vivado / Vitis 2022.2 · Chrome · Tailscale Serve for phone HTTPS.

| File | Purpose |
| --- | --- |
| [docs/EXPERIMENT_INDEX.md](docs/EXPERIMENT_INDEX.md) | Chronological experiment evidence |
| [docs/DECISIONS.md](docs/DECISIONS.md) | Design decisions and scope changes |
| [docs/CURRENT_STATUS.md](docs/CURRENT_STATUS.md) | Generated checkpoint summary (may lag dated reports) |
| [CLAUDE.md](CLAUDE.md) | Development and shared-environment rules |

Raw datasets and large generated artifacts are kept on laboratory storage, not in Git. New experiments use new output directories; historical failures are preserved.
