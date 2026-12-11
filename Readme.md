# HELIX — Real-Time Monostatic SISO ISAC

**Hardware–Software Co-Design and Implementation on an RFSoC Platform**

基於 HELIX RFSoC 平台之即時單站 SISO OFDM 整合感測與通訊系統設計與實作

> - **Status:** Experimental validation and thesis consolidation
> - **Active branch:** `feature/20261113-realtime-siso-isac`
> - **Evidence cutoff:** 2026-12-11 (UTC+8)

---

## Overview

This project extends the HELIX experimentation platform (*High-speed Real-Time Experimentation Platform for 6G Wireless Networks*, ACM MobiSys 2025) into a real-time monostatic SISO integrated sensing and communication (ISAC) system on an AMD ZCU208 RFSoC.

One transmitted OFDM waveform yields two receiver products: **decoded application data** and **channel measurements for sensing**. The focus is system-level hardware–software co-design across the Host, A53 firmware (PS), FPGA datapath (PL) and RF front-end.

Current capabilities:

- 4.900 GHz direct-RF OFDM communication
- Smartphone camera → JPEG → RF → decoded image, verified by CRC and SHA-256
- Channel frequency response (CFR) estimation from known transmitted symbols
- Range–Doppler sensing; human-motion and fan micro-Doppler observations (OTA, preliminary)
- Bounded experiment sessions with traceable receipts

The active implementation lives in [`HELIX_REALTIME_SISO_ISAC/`](HELIX_REALTIME_SISO_ISAC/README.md).

---

## Baseline Configuration

| Parameter | Value |
| --- | --- |
| Platform | AMD ZCU208 + XM655, direct-RF |
| Topology | Monostatic SISO |
| Carrier | 4.900 GHz |
| Bandwidth / SCS | 52.2 MHz (BW_LOW) / 30 kHz |
| Resource grid | 1,740 subcarriers × 14 OFDM symbols, FFT 2,048 |
| Modulation / coding | QPSK / LDPC 490/1024 |
| Functional split | TX7.2x → RX7.2x → Host |
| Host link | 10 GbE / UDP |
| Toolchain | Vivado / Vitis 2022.2; C/C++, Python, MATLAB |

Other carriers, modulation orders and splits are historical or experimental unless stated otherwise.

---

## System Architecture

```mermaid
flowchart LR
    subgraph HOST[Host]
        APP[Phone camera / app data] --> ENC[Encoder + grid generation]
        REF[Known sensing grid]
        ENC --> TDM[COMM / SENSE scheduler]
        REF --> TDM
        DEC[Comm decoder + CRC/SHA] --> WEB[Dashboard]
        SEN[CFR + Range–Doppler] --> WEB
    end

    subgraph BOARD[ZCU208 RFSoC]
        PS[A53 firmware: control, DMA, RX drain]
        TXPL[PL TX: finite replay, OFDM, upsampling]
        RXPL[PL RX: AGC, PSS sync, tracking, FFT]
    end

    TDM -->|frequency-domain grid over UDP| PS --> TXPL --> DAC[RFDC DAC] --> CH((RF channel)) --> ADC[RFDC ADC] --> RXPL
    RXPL -->|frequency-domain grid over UDP| DEC
    RXPL --> SEN
```

Communication (COMM) and sensing (SENSE) share one RF chain through bounded time-division multiplexing inside a persistent session. This supports continuous application-level operation through successive finite RF bursts; it does not claim gapless streaming or hard real-time deadlines.

---

## Selected Results

**Conducted, continuous communication + sensing sessions**

| Date | Hardware image | Host | JPEG | RD maps | DEGRADED | Mean JPEG interval |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-07 | P3PDUA | V2.3 | 30 | 30 | 0 | 1.823 s |
| 2026-12-09 | P3PDUA | V3 | 108 | 145 | 0 | 1.972 s |
| 2026-12-10 | P3PDUA_A2 | V3 | 313 | 318 | 0 | 2.140 s |

Run configurations and timing boundaries differ between sessions; see the subproject README before comparing.

- **RX tracking (A2, conducted, 852.8 s):** 318/318 complete SENSE bursts, 4,770/4,770 exact RF intervals, 0 tracking loss. OTA qualification pending.
- **OTA human motion:** about +10 dB at ±31 Hz Doppler while walking versus static control.
- **OTA fan (preliminary):** +8.6 dB band energy (±155–186 Hz) with fan on; an independent acoustic peak at 167.72 Hz is consistent. RPM reference and multi-speed tests pending.

---

## Repository Map

```
HELIX_Project_MY_DEVELOPE/
├── HELIX_REALTIME_SISO_ISAC/   # Active ISAC implementation, tools, docs and results
├── fpga/                       # Upstream HELIX FPGA design and IP
├── arm_baremetal_app/          # Upstream embedded application
├── lib/, include/, tools/      # Upstream Host libraries and utilities
├── matlab/                     # Communication and signal processing
└── docs/, research/, results/  # Historical documentation and results
```

## Documentation

| Document | Purpose |
| --- | --- |
| [ISAC subproject README](HELIX_REALTIME_SISO_ISAC/README.md) | Technical architecture, validation and operation |
| [Experiment index](HELIX_REALTIME_SISO_ISAC/docs/EXPERIMENT_INDEX.md) | Chronological experiment evidence |
| [Design decisions](HELIX_REALTIME_SISO_ISAC/docs/DECISIONS.md) | Architecture decisions and scope changes |
| [Current status](HELIX_REALTIME_SISO_ISAC/docs/CURRENT_STATUS.md) | Generated checkpoint summary |

Raw IQ, pcap files, boot images and Vivado artifacts are kept outside Git, so a clone alone cannot reproduce every experiment.

---

## Limitations and Next Steps

- A2 tracking and the latest live demo still need OTA validation
- OTA synchronization margin (PSS detection at low signal level) is limited in the tested geometry
- Fan micro-Doppler needs an independent RPM reference and repeated tests
- Range bin spacing is about 2.87 m, so nearby targets are mainly separated by Doppler
- Final thesis scope is subject to confirmation with the academic advisor

## Upstream and License

Based on *HELIX: High-speed Real-Time Experimentation Platform for 6G Wireless Networks* (ACM MobiSys 2025). Upstream functionality and local research contributions are attributed separately. Use is subject to the repository LICENSE and the licenses of upstream and third-party components.
