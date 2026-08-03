# 4.95 GHz BW_MODE_LOW OTA Feasibility Profile

日期：2026-07-28

## Decision

依 2026-07-28 operator 決策，約 13 cm 的天線間距與現有機構配置不再作為
software blocking condition。新增一條獨立的 4.95 GHz feasibility branch：

```text
RF carrier       4.95 GHz
XM655 path       HFB 4-5 GHz（不是 HFB 5-6 GHz）
RFDC Nyquist     zone 3；API parity value 1 (odd)
Bandwidth mode   BW_MODE_LOW
SCS              30 kHz
n_re             145 HELIX grid units = 1740 active subcarriers
Occupied grid    52.2 MHz nominal
Grid edges       4.9239-4.9761 GHz
TX/RX split      TX7.2x / RX6
Modulation       QPSK
code_rate        490/1024
Expected RX6     2904 bytes/packet
```

這是 bounded feasibility profile，不取代已批准的 2.4 GHz/BW_MODE_HIGH
primary communication regression baseline，也不構成 4.95 GHz hardware
validation。

## Physical setup interpretation

照片顯示兩根 VERT2450 直接裝在 XM655，受機構限制而相距很近。後續
4.95 GHz 測試必須在斷電後，把 logical DAC0／ADC0 對應的天線路徑從目前
MFB 接點移至板上 silk-screen 明確標示的：

- `HFB DAC 01 4-5 GHz`
- `HFB ADC 01 4-5 GHz`

不可接到相鄰的 HFB 5-6 GHz balun。重新接線後仍須逐項記錄 port label、
天線距離、高度、極化、方向、boot session 與 SD initialization 狀態。

在相同距離的理想 free-space 模型中，4.95 GHz 相對 2.4 GHz 約多
`20log10(4.95/2.4)=6.29 dB` path loss；這支持把高頻作為較低 received
power 的合理假設，但近距離耦合、天線匹配、板面反射與 AGC 仍可能主導，
因此不能據此保證 ADC 一定不會飽和。

## Why BW_MODE_LOW is required

`n_re=145` 形成 1740 active subcarriers：

| BW mode | SCS | Nominal occupied grid | 4.95 GHz edges | HFB 4-5 result |
|---|---:|---:|---:|---|
| HIGH | 240 kHz | 417.6 MHz | 4.7412-5.1588 GHz | reject：跨越 5 GHz |
| LOW | 30 kHz | 52.2 MHz | 4.9239-4.9761 GHz | pass |

runner 仍 fail closed：4.95 GHz/BW_MODE_HIGH 會在接觸硬體前被 band-edge
validation 拒絕；generic BW_MODE_LOW 也會被拒絕，除非提供下述 exact
profile。

## Artifact and profile construction

原本 `matlab/TX_data` 完全不動。新增：

- `matlab/TX_data_BW_LOW/QPSK/N_RE_145_RATE_490/`
- `matlab/generate_4p95_bw_low_qpsk_profile.m`
- `matlab/validate_4p95_bw_low_profile.m`
- `experiments/waveform_profiles/4p95_qpsk_n145_r490_bw_low_tx7_2x_rx6.json`
- 對應 MATLAB validation JSON

SSB 與 TX7.2x 是 FPGA grid/OFDM chain 的 frequency-domain input；host audit
證明固定 allocation 下 PDSCH、DM-RS 與 PT-RS symbols/indices 在 SCS 240
與 30 kHz 完全一致，因此獨立 BW-low root 使用 byte-identical text payload。
新的 MAT reference 則明確把 `Carrier.SubcarrierSpacing` 設為 30 kHz，並
移除舊 reference 中 BW_MODE_HIGH、time-domain sample-rate 與 SSBurst
metadata，避免把 SCS 240 kHz 語意誤帶入新 profile。

檔名中的 `slotFR2` 只是現有 loader contract，不表示本實驗宣稱 4.95 GHz
是 literal NR FR2 allocation。

## Host-only validation result

2026-07-28 已完成：

- MATLAB semantic/grid validation：PASS
- PDSCH/DM-RS/PT-RS equivalence：PASS
- `trBlk`/TBS/LDPC K/C：PASS
- RX6 expected bytes：2904
- strict int16 shape：SSB 2016 values、TX7.2x 48720 values
- band edges：4.9239-4.9761 GHz，PASS
- full build：PASS
- runner BW-low fail-closed tests：PASS
- runner dry-run：PASS，`transmitted_waveforms=0`

Dry-run manifest：

```text
results/host_validation_20260728/4p95_bw_low_profile_dry_run/
  20260728_222612_4p95_bw_low_qpsk490_tx7_2x_rx6_host_validation_
  rf4950_rxSPLIT6_txSPLIT7_2x/manifest.json
```

重跑 MATLAB self-test（不覆寫 tracked validation report）：

```bash
matlab -batch "addpath('matlab'); validate_4p95_bw_low_profile"
```

Profile dry-run：

```bash
./build/experiment_runner \
  --dry-run --mode loopback \
  --name 4p95_bw_low_qpsk490_tx7_2x_rx6_host_validation \
  --rf-profile 4p95-hfb-4to5 \
  --rf-environment controlled-indoor-ota \
  --bandwidth low \
  --rx-split 6 --tx-split 7.2x \
  --mod QPSK --n-re 145 --code-rate 490/1024 \
  --packets 5 --expected-rx-bytes 2904 \
  --waveform-profile \
    experiments/waveform_profiles/4p95_qpsk_n145_r490_bw_low_tx7_2x_rx6.json \
  --waveform-profile-sha256 \
    1d4b450490eb28a06691e8c4cfe452dd45ad6e4b53aef16bcd547e30c11b89f3
```

## Current stop point and next authorization gate

本輪到此停止。沒有 RFSoC connection、沒有 NCO programming、沒有 SSB
load，也沒有 waveform TX。

下一步不是直接送五包，而是 operator 斷電重接 HFB 4-5 GHz port 後，另行
授權一次 `--preflight-only`。該 preflight 會控制 RFSoC、設定 odd Nyquist
與 ±4.95 GHz request，並驗證 effective NCO ±1017.84 MHz、RFDC readback
與 ADC calibration mode，但仍不載入或發射 waveform。

已規劃但本輪**沒有執行**的 preflight command：

```bash
./build/experiment_runner \
  --mode loopback --preflight-only \
  --name 4p95_bw_low_zero_tx_rfdc_preflight \
  --rf-profile 4p95-hfb-4to5 \
  --rf-path-confirmed \
  --rf-environment controlled-indoor-ota \
  --bandwidth low \
  --rx-split 6 --tx-split 7.2x \
  --mod QPSK --n-re 145 --code-rate 490/1024 \
  --packets 1 --expected-rx-bytes 2904 \
  --rfdc-program-passes 1 --rfdc-settle-ms 100 \
  --result-root results/phase3_controlled_indoor_ota_4p95/
```

只有 preflight PASS、physical HFB 4-5 path 再確認、且 operator 再次明確
授權後，才允許一組 5-packet QPSK pilot。不得自動進入 20-packet full run、
modulation sweep、code-rate sweep 或 sensing。

Pilot command已準備但同樣**不得在未取得新授權時執行**。執行前須把
`BOOT_SESSION_ID`與`ACTIVE_BOOT_SHA256`換成該次實際值，並在build後重新
確認所有hash沒有漂移：

```bash
./build/experiment_runner \
  --mode loopback \
  --name 4p95_bw_low_qpsk490_tx7_2x_rx6_pilot1 \
  --rf-profile 4p95-hfb-4to5 \
  --rf-path-confirmed \
  --rf-environment controlled-indoor-ota \
  --bandwidth low \
  --rx-split 6 --tx-split 7.2x \
  --mod QPSK --n-re 145 --code-rate 490/1024 \
  --warmup-packets 1 --initial-rx-settle-us 10000 \
  --packets 5 --expected-rx-bytes 2904 --require-all-packets \
  --fresh-boot-confirmed --boot-session-id BOOT_SESSION_ID \
  --boot-image-sha256 ACTIVE_BOOT_SHA256 \
  --run-note "HFB 4-5 GHz ports; VERT2450 vertical; geometry recorded" \
  --waveform-profile \
    experiments/waveform_profiles/4p95_qpsk_n145_r490_bw_low_tx7_2x_rx6.json \
  --waveform-profile-sha256 \
    1d4b450490eb28a06691e8c4cfe452dd45ad6e4b53aef16bcd547e30c11b89f3 \
  --runner-sha256 \
    126b9ccdf7110f115355e62518207bfdc5f29c1ea4f1b61d72a84e9cf614966a \
  --ssb-sha256 \
    2620454e33e4bc7fc84206564de696a17b197119245b6c4776cb0fe869f74175 \
  --tx-sha256 \
    fa1fe8b1c1e3e6bc07d2633f8b6cd1363eeb3fd481eee0bdce7bd1ce90c8c42c \
  --mat-reference-sha256 \
    37619bbd4ba6704490322a6da502c80704245c934c3b530f8d899ce346a6977e \
  --result-root results/phase3_controlled_indoor_ota_4p95/
```

未來 pilot pass criteria：

- transport 5/5，observed bytes 每包 2904
- RX6 CRC 5/5、aggregate/per-packet BER 0
- 無 transport desynchronization、decoder exception
- requested/actual RFDC readback完全一致
- 記錄天線 geometry、boot/session、SD initialization、git state、
  runner/profile/waveform/reference hashes
- 若 energy/CFO/SNR side information 未啟用或 decoder 不支援，明確記為
  unavailable，不填造數值
