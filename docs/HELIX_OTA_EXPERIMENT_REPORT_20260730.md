# HELIX OTA 實驗日報：2026-07-30

**狀態：** 已完成當日紀錄；5.25 GHz baseline 尚未成立。
**範圍：** controlled indoor OTA、2.4 GHz MFB 與 5.25 GHz HFB 的
host validation、preflight 與經授權的小型 pilot。
**不在本報告範圍：** RTL/Vivado/bitstream/bare-metal firmware/BOOT.BIN
修改、MP4 demo、sensing capture 或任何未經記錄的硬體傳輸。

## 1. 今日結論

1. **2.4 GHz、BW_MODE_HIGH、QPSK/490、TX7.2x/RX6 仍可取得資料。**
   F01E 的 transport 為 5/5，RX6 CRC 為 4/5；只有 Packet 0 失敗，
   Packet 1--4 為 CRC pass、BER 0。這是當日有效的 2.4 GHz high-mode
   path anchor，但不是 5/5 strict pass。
2. **2.4 GHz OTA 的 16QAM/490、TX7.2x/RX7.2x 在本日三次相同
   5-packet capture 中均 transport 5/5、CRC 0/5。** 因此應標記為
   `TRANSPORT_STABLE_STRICT_PHY_REPRODUCIBLE_FAIL_AT_CURRENT_OTA_OPERATING_POINT`；
   此標記只適用於本日記錄的場域與 operating point，不宣稱 16QAM 永久不支援。
3. **BW_MODE_LOW 分支未形成可用 baseline。** 5.25 GHz RX6、2.4 GHz RX6、
   與 2.4 GHz conducted RX8 diagnostics 都沒有取得 RX payload；本日依決策
   停止繼續投入 BW-low debug。這些結果是「未取得資料」，不可用來比較
   modulation、code rate、BER 或 sensing performance。
4. **5.25 GHz、BW_MODE_HIGH、QPSK/490、TX7.2x/RX6 的 baseline 尚未成立。**
   原始 F02 pilot 與 direct-order F02T pilot 都為 0/5、每個 packet 都在
   第一個 UDP datagram 前 timeout。這不是 decoder、CRC、BER 或 LDPC
   code-rate 的失敗，因為 RX6 根本未收到 payload。
5. **F02 的 runner control-order 差異是真實問題，但不是 F02T 0/5 的主要原因。**
   F02T 以新旗標重現 `examples/directrf_OTA_loopback_test.cpp` 的核心順序後，
   仍無 UDP 資料。因此目前不能再將 5.25 GHz 失敗歸因於「RX enable 後等待
   10 ms」或 generic runner order。

## 2. 固定術語與判讀規則

- `490/1024` 是 LDPC **code_rate**，不是 sample rate；RFDC sample rate
  為 bitstream 固定的 3.93216 GSPS。
- `n_re=145` 是 HELIX grid unit，對應 `145 x 12 = 1740` active
  subcarriers，不是 145 個 literal resource elements。
- `transport 5/5` 只表示 host 收到預期長度的五個 RX payload；它不等於
  CRC pass，也不等於 BER 0。
- `timeout_no_data` 表示在 host UDP socket 上未得到第一個預期 datagram。
  在此狀態下沒有 raw packet、CFR、constellation、CRC、BER 或 SNR 可供分析。
- RFDC/PL readback pass 只證明可讀取的設定暫存器符合要求；它**不能**單獨
  證明 DAC 已在天線端發射、ADC 已接到有效 RF，或 NCO update event 已造成
  類比輸出。

## 3. 實驗環境與共同條件

除非表格另註，環境為 controlled indoor OTA、VERT2450 TX/RX 天線、無 inline
attenuator。天線幾何、實際 XM655 port label、SD initialization 成功與
boot-session 狀態由 operator 在各 run note 中確認；host 端無法自行量測這些
物理條件或驗證 SD 卡上 active BOOT image hash。

所有下列 campaign 都固定：

```text
n_re = 145                 (1740 active subcarriers)
TX split = SPLIT7_2x
code_rate = 490/1024       (除非另行標示)
priming = 1 waveform
measured packets = 5       (P02 為三個 5-packet captures)
```

## 4. 今日實驗摘要

| 時段 / ID | RF / path / BW | RX | 主要結果 | 正確判讀 |
|---|---|---:|---|---|
| P02 pilot + repeat 1 + repeat 2 | 2.4 GHz MFB / high | 7.2x | 三次均 5/5 transport、CRC 0/5 | 16QAM/490 在此 OTA point 為 strict PHY reproducible fail |
| F01C | 5.25 GHz HFB 5--6 / low | 6 | preflight pass；pilot 0/5 | BW-low 無 RX payload |
| F01D | 2.4 GHz MFB / low | 6 | preflight pass；pilot 0/5 | BW-low 無 RX payload，不是 HFB-only 證據 |
| F01E | 2.4 GHz MFB / high | 6 | transport 5/5；CRC 4/5 | high-mode 2.4 GHz chain 當日可工作，Packet 0 transient 存在 |
| F01F/G/H | 2.4 GHz MFB conducted / low | 8 | 0 payload 或 acquisition failure | 不支援以 BW-low/RX8 進入 sensing |
| F02 | 5.25 GHz HFB 5--6 / high | 6 | zero-TX preflight pass；pilot 0/5 | 先前 generic runner order 的結果，不作 RF capability 定論 |
| F02T | 5.25 GHz HFB 5--6 / high | 6 | direct-order pilot 0/5 | order mismatch 已排除；5.25 GHz path 仍未取得資料 |

## 5. 2.4 GHz OTA parameter capture：P02

### Profile

```text
RF / XM655 path     2.4 GHz / MFB 1.6--3.1 GHz
BW_MODE             HIGH (SCS 240 kHz; nominal grid 417.6 MHz)
TX/RX               SPLIT7_2x / SPLIT7_2x
Modulation          16QAM
LDPC code_rate      490/1024
n_re                145
```

| Capture | Transport | CRC | Aggregate BER | Strict PHY |
|---|---:|---:|---:|---|
| Pilot 1 | 5/5 | 0/5 | 1.6281% | FAIL |
| Exact repeat 1 | 5/5 | 0/5 | 6.7043% | FAIL |
| Exact repeat 2 | 5/5 | 0/5 | 9.8034% | FAIL |
| **Total** | **15/15** | **0/15** | **6.0453%** | **FAIL** |

P02 已完成足以避免「只因一次偶然失敗」而下結論的最小重複。它顯示 transport
與 RX grid export 可以持續到達，但 16QAM/490 的 strict PHY 在這個 2.4 GHz
OTA geometry 下不可重現通過。後續若重新評估 P02，必須把它當成新的、明確記錄
幾何與 RF 條件的 operating point，而不是無限制重跑以追求偶然 CRC pass。

## 6. BW_MODE_LOW 診斷分支

本日先後測試 5.25 GHz OTA (F01C)、2.4 GHz OTA path discriminator (F01D)，
以及 2.4 GHz conducted RX8 diagnostics (F01F/F01G/F01H)。F01C/F01D 的
zero-TX preflight 都完成 RFDC/PL configuration readback，但 live capture 都未
輸出 payload。conducted RX8 diagnostics 也未產生可分析的 RX grid。

這組負面結果有一個重要控制意義：它排除了「只是天線或 5.25 GHz HFB path
造成 BW-low 無資料」的簡化說法；因為 2.4 GHz 與 conducted 也未建立
BW-low data path。但它尚未定位 RTL、SSB/PSS、CP/slot/filter configuration、
stream export 或 RX8 表示格式的根因。

**本日決策：** 不再把 BW_MODE_LOW 視為主線 baseline，也不將其結果拿去做
5.25 GHz high-mode、P02 modulation sweep 或 sensing 指標比較。原始 captures
完整保留，以供未來有新的獨立驗證策略時使用。

## 7. 2.4 GHz BW_MODE_HIGH path anchor：F01E

### Profile

```text
RF / XM655 path     2.4 GHz / MFB 1.6--3.1 GHz
BW_MODE             HIGH
TX/RX               SPLIT7_2x / SPLIT6
Modulation          QPSK
LDPC code_rate      490/1024
n_re                145
Expected RX6 bytes  2904 bytes / packet
```

| Packet | Expected / observed bytes | CRC | BER |
|---:|---:|---|---:|
| 0 | 2904 / 2904 | FAIL | 127 / 21504 = 0.5906% |
| 1 | 2904 / 2904 | PASS | 0 |
| 2 | 2904 / 2904 | PASS | 0 |
| 3 | 2904 / 2904 | PASS | 0 |
| 4 | 2904 / 2904 | PASS | 0 |
| **Aggregate** | **5/5 transport** | **4/5 pass** | **127 / 107520 = 0.1181%** |

F01E 證明本日的 host → RFSoC → UDP → RX6 decode 链在 2.4 GHz BW-high 下
可以工作。它也保留了 Packet 0 的可見 transient，因此不能把一次 4/5 結果誇大為
無條件 5/5 regression pass。這是後續做 5.25 GHz diagnostic 時最有價值的
common-chain anchor。

## 8. 5.25 GHz BW_MODE_HIGH：F02 與 F02T

### 共用 profile

```text
RF center            5250 MHz
XM655 path           HFB DAC 5--6 GHz / HFB ADC 5--6 GHz
RFDC                 Nyquist zone 3; API odd parity / value 1
BW_MODE              HIGH (SCS 240 kHz)
Nominal grid         417.6 MHz; 5.0412--5.4588 GHz
TX/RX                SPLIT7_2x / SPLIT6
Modulation           QPSK
LDPC code_rate       490/1024
n_re                 145
Expected RX6 bytes   2904 bytes / packet
```

此 profile 依 operator 指定的 VERT2450 `4.9--5.9 GHz` deployment assumption
建立。這是操作決策，不等同於本報告對天線增益、matching、EIRP、法規或 ADC
headroom 的獨立量測保證。

### F02：generic runner control order

F02 zero-TX preflight 已通過；RFDC raw readback、PL 28 個 acquisition/streaming
register readback 皆為 pass，且 `transmitted_waveforms=0`。F02 pilot 送出 1 個
priming waveform 加 5 個 measured waveforms，但五個 measured packet 都是
`timeout_no_data`：

```text
transport = 0/5
observed bytes = 0/2904 for every measured packet
CRC / BER / SNR / CFO = unavailable (no RX payload)
transport desynchronization = 0
```

事後 source audit 發現 F02 的 generic runner sequencing 與
`examples/directrf_OTA_loopback_test.cpp` 的 order 不同，故 F02 本身不能被
當作 5.25 GHz RF capability 的定案測試。

### F02T：direct-loopback order control

為排除上述差異，F02T 只改變 host-side execution order，保持 RF profile、
waveform artifacts、split、modulation、code rate、`n_re`、預期 bytes 與
environment 不變。F02T 的執行順序為：

```text
digital configuration
→ SSB load
→ RFDC programming pass 1 + 100 ms
→ RFDC programming pass 2 + 100 ms
→ 10 ms post-SSB wait
→ 1 priming TX
→ RX enable
→ immediately transmit measured Packet 0--4
```

這個順序由 `--direct-loopback-order` fail-closed gate 強制，並以 host test
檢查 source-order；它不是重寫或取代原本的 direct loopback application。

| Item | F02 | F02T |
|---|---:|---:|
| RFDC raw readback | PASS | PASS |
| PL configuration readback | PASS | PASS |
| TX waveforms | 6 | 6 |
| Received packets | 0/5 | 0/5 |
| Observed bytes per measured packet | 0 | 0 |
| Transport desynchronizations | 0 | 0 |
| SSB post-load wait | 0 ms | 10 ms |
| Initial RX settle after enable | 10 ms | 0 ms (direct order) |
| `direct_loopback_order` | false | true |

F02T 仍在第一個 UDP datagram 前 timeout，故它排除的只是已知 host timing/order
差異。它**沒有**證明 5.25 GHz HFB port、天線、類比 NCO output、ADC input、
SSB acquisition 或 export gate 的任一項正常或失常。

### RFDC readback 的正確邊界

F02T 的 readback 記錄 DAC/ADC NCO words、Nyquist、Mode2 calibration 與 tile
event source 為 pass；預期 folded NCO magnitude 為 1317.84 MHz。這支持「host
已發出並讀回設定 register」；但 current firmware 沒有 semantic API readback，
也沒有量測儀器回授。因此它不能單獨證實 5.25 GHz 天線端有正確頻譜或 ADC input
有可解調 signal。

## 9. 當日軟體與驗證變更

為使 future operator 能明確 review F02T 的實際控制流程，今日新增／更新：

- `experiments/experiment_runner.cpp`：加入 fail-closed
  `--direct-loopback-order` 分支，強制 direct loopback source 的核心順序與
  timing parameters。
- `experiments/campaigns/20260730/F02T_5p25_bw_high_qpsk490_tx7_2x_rx6_direct_order.sh`：
  operator-facing 的 print/dry-run/live command wrapper。
- `experiments/campaigns/20260730/F02T_5p25_bw_high_qpsk490_tx7_2x_rx6_direct_order_profile.json`：
  machine-readable profile。
- `tests/experiment_runner_direct_loopback_order_tests.py`、
  `tests/operator_campaign_f02t_tests.py`：驗證 order gate 與 campaign command。

F02T 前已通過：

```bash
cmake --build build -j4
ctest --test-dir build -R \
  '(experiment_runner_direct_loopback_order_tests|operator_campaign_f02t_tests|operator_campaign_f02_tests)' \
  --output-on-failure
python3 experiments/build_waveform_catalog.py --check experiments/waveform_catalog.json
```

上述變更沒有要求 RTL、Vivado、bitstream、bare-metal firmware 或 BOOT.BIN
重建／重新打包；所有 captures 使用唯一 result directory，既有 results 未被覆寫。

## 10. 證據與限制

### 可由本日資料支持的說法

- 2.4 GHz BW-high 的 QPSK/490 RX6 path 在 F01E 確實曾輸出五個完整 payload，
  且其中四個 packet CRC pass。
- 2.4 GHz BW-high 的 16QAM/490 RX7.2x 在三個 five-packet captures 都有完整
  transport，但 CRC 均未通過。
- F02 與 F02T 在 5.25 GHz BW-high 下都沒有任何 RX6 UDP payload。
- F02T 已排除 F02 所使用的 generic runner start/order 作為唯一解釋。

### 本日資料不能支持的說法

- 不能聲稱 5.25 GHz、4.9 GHz 或任何 5 GHz 位置「永久不支援」。
- 不能將 F02/F02T 0/5 解讀為 LDPC waterfall、code-rate robustness、CRC fail、
  EVM 差或 BER 高，因為這些 quantities 都未生成。
- 不能由 RFDC register readback 推論天線端實際 output power、ADC headroom、
  direct leakage 或 SSB correlation 一定正常。
- 不能把 F01E 的 4/5 當作已完成 2.4 GHz primary regression 的 strict pass。
- 不能以 BW-low failed captures 建立 sensing CFR、CIR、Doppler 或 RD-map 結論。

## 11. 建議的停止點與下一步

**本報告完成時停止硬體 TX。** 不重跑 F02/F02T 以追求偶然收到 packet，也不直接
開始 5.25 GHz parameter sweep、MP4 或 sensing。

下一個最小、可區分原因的 live control（需另行明確授權）為：

```text
2.4 GHz / MFB / BW_MODE_HIGH
QPSK / 490/1024 / n_re=145
TX7.2x / RX6
5 measured packets, 1 priming
same --direct-loopback-order branch as F02T
```

判讀：

- **若此 2.4 GHz direct-order control 有 payload：** `--direct-loopback-order`
  runner branch 與 common digital/UDP chain 可工作；下一步應把檢查範圍縮到
  5.25 GHz HFB physical/analog path、NCO/actual RF output、SSB acquisition 或
  RX export gate。
- **若同樣完全無 payload：** 問題可能位於 common runner state、實驗 session，
  或 direct-order branch 本身；應先停止 5.25 GHz hardware attempts，做 host
  source/configuration audit。

無論哪一種結果，都應先取得可觀測的 RX payload 或 raw grid，再討論 decoder、
channel estimation、CFR、CPE、SNR、CFO、EVM、LLR、LDPC iteration 或 sensing。

## 12. 原始資料索引

| Evidence | Path |
|---|---|
| P02 three-capture root | `results/phase3_ota_parameter_sweep_20260730/` |
| F01E manifest | `results/operator_campaigns/20260730/F01E_2p4_bw_high_path_anchor_rx6/20260730_040511_F01E_2p4_bw_high_path_anchor_rx6_pilot1_rf2400_rxSPLIT6_txSPLIT7_2x/manifest.json` |
| F01E RX6 report | `results/operator_campaigns/20260730/F01E_2p4_bw_high_path_anchor_rx6/20260730_040511_F01E_2p4_bw_high_path_anchor_rx6_pilot1_rf2400_rxSPLIT6_txSPLIT7_2x/analysis/split6/report.txt` |
| F02 preflight | `results/operator_campaigns/20260730/F02_5p25_bw_high_qpsk490_tx7_2x_rx6/20260730_051210_F02_5p25_bw_high_qpsk490_tx7_2x_rx6_zero_tx_preflight_rf5250_rxSPLIT6_txSPLIT7_2x/manifest.json` |
| F02 pilot | `results/operator_campaigns/20260730/F02_5p25_bw_high_qpsk490_tx7_2x_rx6/20260730_051256_F02_5p25_bw_high_qpsk490_tx7_2x_rxSPLIT6_txSPLIT7_2x/manifest.json` |
| F02T pilot | `results/operator_campaigns/20260730/F02T_5p25_bw_high_qpsk490_tx7_2x_rx6_direct_order/20260730_052433_F02T_5p25_bw_high_qpsk490_tx7_2x_rx6_direct_order_pilot1_rf5250_rxSPLIT6_txSPLIT7_2x/manifest.json` |
| F02T run log | `results/operator_campaigns/20260730/F02T_5p25_bw_high_qpsk490_tx7_2x_rx6_direct_order/20260730_052433_F02T_5p25_bw_high_qpsk490_tx7_2x_rx6_direct_order_pilot1_rf5250_rxSPLIT6_txSPLIT7_2x/run.log` |
