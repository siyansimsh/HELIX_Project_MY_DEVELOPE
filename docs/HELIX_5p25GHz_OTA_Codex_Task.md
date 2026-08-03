# HELIX OTA Frequency Plan Update：新增 5.25 GHz OTA Campaign

> 2026-07-30 superseding operator decision: the deployment assumption for
> VERT2450 is `4.9–5.9 GHz`, and a separate 5.25 GHz/BW_MODE_HIGH F02 profile
> is authorized for host-only preparation. Sections below preserve the earlier
> BW-low task as historical context; the current high-mode source of truth is
> `docs/5P25_BW_HIGH_OTA_PROFILE.md`.

## 1. 背景與最新決策

目前 Direct-RF HELIX 平台已進入 controlled indoor OTA communication validation 階段。

當前正在進行的 primary baseline 為：

```text
Profile name: 2p4_qpsk490_tx7_2x_rx6
RF carrier: 2.4 GHz
TX split: SPLIT7_2x
RX split: SPLIT6
Modulation: QPSK
Code rate: 490/1024
n_re: 145
```

請先完成此 2.4 GHz baseline，以及已規劃且經 compatibility gate 允許的 2.4 GHz OTA parameter experiments。

新的 operator 決策是：

> 在正式進入 MP4 end-to-end demo 與 sensing experiments 前，額外完成一組 5.25 GHz controlled-indoor OTA communication campaign。

選擇 5.25 GHz 的原因如下：

- VERT2450 datasheet 明確支援 5.15–5.35 GHz。
- 5.25 GHz 位於該天線低 5 GHz 工作頻段中央附近。
- Datasheet 在 5.25 GHz 顯示較好的 antenna matching：
  - Return Loss：約 -20.612 dB
  - VSWR：約 1.2027
- 相較於原先規劃的 4.9／4.95 GHz，5.25 GHz 更符合 VERT2450 的保證工作頻段。

不要刪除既有 2.4 GHz results，也不要刪除或覆寫既有 4.95 GHz feasibility branch。5.25 GHz 必須建立為獨立的新 profile。

---

## 2. 新的實驗執行順序

新的正式順序如下：

```text
Phase A
完成目前的 2p4_qpsk490_tx7_2x_rx6

Phase B
完成 2.4 GHz OTA 下經 artifact／decoder compatibility gate
允許的參數比較實驗

Phase C
建立並驗證 5.25 GHz OTA baseline profile

Phase D
完成 5.25 GHz OTA 下經 compatibility gate
允許的參數比較實驗

Phase E
開始 MP4 end-to-end file transmission demo

Phase F
開始 sensing metadata、CFR、CIR、Doppler 與 RD-map experiments
```

MP4 與 sensing 不得在 5.25 GHz OTA communication baseline 尚未完成前自動啟動。

---

## 3. 5.25 GHz Primary Baseline Profile

請以以下內容建立新的 bounded profile：

```text
Profile name       5p25_bw_low_qpsk490_tx7_2x_rx6
RF carrier         5.25 GHz
XM655 path         HFB 5–6 GHz
RFDC Nyquist       Zone 3
Nyquist API parity odd / value 1
Bandwidth mode     BW_MODE_LOW
SCS                30 kHz
n_re               145 HELIX grid units
Active subcarriers 1740
Occupied grid      52.2 MHz nominal
Grid lower edge    5.2239 GHz
Grid upper edge    5.2761 GHz
TX split           SPLIT7_2x
RX split           SPLIT6
Modulation         QPSK
Code rate          490/1024
Expected RX6 bytes 2904 bytes per packet
Environment        controlled-indoor-ota
```

Expected RFDC folded NCO magnitude：

```text
5250 MHz - 3932.16 MHz = 1317.84 MHz
```

此數值只作為 expected value，必須由實際 RFDC programming 與 register readback 驗證，不可只依公式宣稱成功。

---

## 4. Bandwidth Constraint

5.25 GHz 不得沿用 `BW_MODE_HIGH`。

原因：

```text
n_re = 145
active subcarriers = 1740

BW_MODE_HIGH:
1740 × 240 kHz = 417.6 MHz
edges = 5.0412–5.4588 GHz
```

這會超出 VERT2450 的 5.15–5.35 GHz 規格範圍。

允許的 primary profile 為：

```text
BW_MODE_LOW:
1740 × 30 kHz = 52.2 MHz
edges = 5.2239–5.2761 GHz
```

Runner 必須 fail closed：

- `5.25 GHz + BW_MODE_HIGH`：拒絕。
- Generic `BW_MODE_LOW` without exact profile：拒絕。
- XM655 physical path 未確認為 HFB 5–6 GHz：拒絕。
- Exact waveform／MAT reference 不存在或 hash 不符：拒絕。

---

## 5. XM655 Physical Path

5.25 GHz 必須使用 XM655 silk-screen 明確標示的：

```text
HFB DAC 5–6 GHz
HFB ADC 5–6 GHz
```

不得使用：

```text
MFB 1.6–3.1 GHz
HFB 4–5 GHz
```

在 preflight 或 transmission 前，operator 必須在斷電狀態下確認：

- Logical DAC channel 對應的 HFB 5–6 GHz TX port。
- Logical ADC channel 對應的 HFB 5–6 GHz RX port。
- VERT2450 已接到正確的 TX／RX SMA。
- 無 inline attenuator 用於 OTA。
- 無 PA／LNA，除非後續另行明確授權。
- 天線間距、方向、極化與高度已記錄。

目前天線間距約 13 cm，因此 manifest／run note 必須記錄：

```text
antenna_model
tx_polarization
rx_polarization
antenna_spacing_cm
antenna_orientation
physical_port_labels
```

不得因使用 5.25 GHz 就假設 TX–RX self-interference 已消失。

---

## 6. 必須新增或更新的軟體內容

請先進行 repository audit，再完成以下內容：

1. 新增 `5p25-hfb-5to6` RF profile。
2. 新增 5.25 GHz `BW_MODE_LOW` waveform profile。
3. 建立獨立的 BW-low waveform／MAT reference root，不得覆寫原始 `matlab/TX_data`。
4. 新增 band-edge validation。
5. 新增 XM655 HFB 5–6 GHz physical-path confirmation gate。
6. 新增 RFDC expected folded-NCO validation。
7. 新增 dry-run、fail-closed 與 preflight-only tests。
8. 更新 experiment naming、manifest schema fields 與 run notes。
9. 更新 OTA campaign 文件，加入新的 phase ordering。
10. 保留所有既有 2.4 GHz、4.95 GHz、conducted 與 historical results。

建議檔案名稱：

```text
experiments/waveform_profiles/
  5p25_qpsk_n145_r490_bw_low_tx7_2x_rx6.json

matlab/
  generate_5p25_bw_low_qpsk_profile.m
  validate_5p25_bw_low_profile.m

docs/
  5P25_BW_LOW_OTA_PROFILE.md
  OTA_CAMPAIGN_SEQUENCE_2P4_TO_5P25.md
```

---

## 7. 執行 Gates

請分成四個明確階段，不得自動連續執行。

### Gate 1：Host-only validation

完成：

- Exact artifact existence。
- Strict int16 shape。
- MAT semantic validation。
- Modulation／code rate／SCS／n_re consistency。
- TBS、LDPC K/C 與 expected RX bytes。
- Occupied-band edge validation。
- Complete SHA-256 recording。
- Runner build。
- Unit tests。
- Dry-run。

此階段不得連接或控制 RFSoC。

### Gate 2：RFDC preflight-only

只有 operator 確認 HFB 5–6 GHz port 後才允許。

完成：

- RX disable。
- Zone-3 odd parity programming。
- DAC／ADC 5.25 GHz absolute frequency request。
- RFDC settle delay。
- Register readback。
- Expected effective NCO approximately ±1317.84 MHz。
- ADC calibration／status check。
- RX enable。

此階段：

- 不載入 SSB。
- 不載入 TX waveform。
- 不發射任何 packet。

### Gate 3：5-packet pilot

只有 preflight PASS 且 operator 再次授權後才執行：

```text
5 packets
QPSK
490/1024
TX7.2x
RX6
BW_MODE_LOW
5.25 GHz
```

### Gate 4：Full run／parameter sweep

只有 pilot PASS 後才能建立 sweep plan。

不得假設所有 modulation、code rate 與 split 均可使用。必須先根據：

- Waveform catalog。
- Exact BW-low artifact availability。
- RX6 hardware demapper support。
- MATLAB decoder support。
- Expected RX packet format。

產生 compatibility matrix。

Unsupported cell 必須標記原因並 fail closed，不得為了完成矩陣而重用錯誤 artifact。

---

## 8. 5.25 GHz Parameter Campaign

先建立 compatibility report，再決定可執行 cells。

優先順序：

1. `QPSK 490 TX7.2x / RX6` primary baseline。
2. 相同 QPSK／490 下，評估其他已存在 exact artifact 且接收路徑支援的 TX split。
3. 只有在 decoder 與 artifact 均證實相容時，才評估其他 modulation 或 code rate。
4. 不得把 accelerator-only waveform 當成 normal OTA waveform。
5. 不得把 `BW_MODE_HIGH` artifact 未經驗證地共用於 `BW_MODE_LOW`。

每個可執行 cell 使用唯一 result directory，至少記錄：

```text
transport packet count
RX bytes per packet
CRC pass count
aggregate BER
per-packet BER
CFR availability
SNR/CFO availability
RFDC requested/readback values
boot session
active BOOT SHA256
runner/profile/artifact/MAT hashes
antenna geometry
physical XM655 port labels
```

---

## 9. Pilot Pass Criteria

5.25 GHz primary pilot PASS 必須同時符合：

```text
Transport       5/5
RX bytes        2904 bytes per packet
RX6 CRC         5/5
Aggregate BER   0
Per-packet BER  0
RFDC readback   matches requested profile
Desync          none
Decoder error   none
```

如果收得到 packet 但 CRC／BER 失敗，應保存所有 raw capture、manifest、CFR 與 decoder outputs，並標記為 PHY FAIL，不得覆寫。

如果 transport 不完整，應先定位：

```text
RF physical path
RFDC programming
antenna coupling / received power
slot boundary
MSS / IFG
RX rearm timing
```

不得直接把失敗歸因於天線或頻率。

---

## 10. 文件更新要求

目前的 `HELIX_OTA_decision_and_next_steps.md` 是早期風險與決策紀錄，其中部分「Direct-RF 尚未驗證」的敘述已屬歷史背景。

不要刪除該文件，而應：

- 加入 superseded／historical 標記。
- 指向目前的 Direct-RF runtime 與 OTA campaign 文件。
- 新增 2026-07-29 的 5.25 GHz operator decision。
- 明確說明 2.4 GHz 仍是 primary baseline。
- 明確說明 4.95 GHz branch 被保留，但 5.25 GHz 是新的 antenna-matched OTA validation frequency。
- 不修改或重寫既有實驗結果。

---

## 11. 本次任務停止點

本次先完成：

- Repo audit。
- Implementation。
- Build。
- Host-only tests。
- Waveform/profile validation。
- Dry-run。
- 文件更新。
- 建議的 preflight command。
- 建議的 pilot command。

不要自行執行：

- RFSoC preflight。
- NCO programming。
- SSB load。
- OTA waveform transmission。
- Parameter sweep。
- MP4 demo。
- Sensing experiment。

完成後請回報：

1. 修改檔案列表。
2. 5.25 GHz profile 的完整參數。
3. Waveform／MAT 來源與 hashes。
4. Band-edge calculation。
5. Expected RFDC readback。
6. Host-only tests 與 dry-run 結果。
7. 尚未解決的硬體或 artifact blocker。
8. Operator 下一步應執行的唯一 command。

---

## 12. 研究順序摘要

```text
2.4 GHz QPSK490 baseline
        ↓
2.4 GHz supported parameter regression
        ↓
5.25 GHz BW-low QPSK490 baseline
        ↓
5.25 GHz supported parameter regression
        ↓
MP4 end-to-end demo
        ↓
5.25 GHz sensing baseline
        ↓
self-interference / static clutter characterization
        ↓
CFR → CIR → Doppler → RD map
```

5.25 GHz 是較合理的天線工作頻率，但不是 self-interference 的解法；13 cm TX／RX coupling 仍須在 sensing 前獨立量測。
