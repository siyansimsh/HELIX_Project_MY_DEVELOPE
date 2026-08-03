# HELIX OTA、Conducted Sweep 與 Sensing 下一階段計畫

日期：2026-07-18（2026-07-29 依 runtime evidence、controlled-indoor OTA
與 5.25 GHz frequency-plan decision 修訂）

## 1. 目的、術語與限制

本計畫依序完成 host-side compatibility、conducted parameter sweep、OTA
communication regression，再進入 sensing。歷史 results、raw packets 與
decoder summaries 保持不動；失敗只描述該次條件，不宣稱永久不支援。

- `n_re=145` 是 HELIX grid unit，形成 `145×12=1740` active subcarriers；
  不是 145 個 literal resource elements。
- `490/1024`、`900/1024`、`921/1024` 是 LDPC `code_rate`。
- RFDC sample rate 是 bitstream 固定的 3.93216 GSPS，與 code rate 無關。
- 本輪可修改 runner、helpers、MATLAB analyzer、manifest、catalog、campaign
  與文件；不得修改 RTL、Vivado、bitstream、bare-metal firmware 或 BOOT.BIN。
- 不再研究 n_re=73/TX7.3 root cause。
- 不刪除或覆寫既有 results；每次新 capture 使用唯一 result directory。

正式執行順序：

1. Phase 0：compatibility、decoder 與 campaign infrastructure
2. Phase 1／2 joint acquisition：保留七個分析 cells 與固定順序；只有接收
   path 經證實支援的 cell 才能執行
3. Phase 1／2 analysis：從同一批結果形成 code-rate 與 modulation-order views
4. Phase 3：OTA communication regression
5. Phase 4：5.25 GHz BW-low OTA communication baseline及相容性允許的比較
6. Phase 5：MP4 end-to-end file transmission demo
7. Phase 6：sensing metadata／channel-estimation smoke
8. Phase 7：long-duration sensing／micro-Doppler

## 2. Waveform／Artifact Re-audit

Machine-readable source of truth：
`experiments/waveform_catalog.json`。它由
`experiments/build_waveform_catalog.py` 重建，包含每個 n_re145 cell 的：

- modulation、n_re、active subcarriers、code_rate_x1024、TX split、BW
- SSB／TX／MAT path、filesystem size、int16 sample count與完整 SHA-256
- selector、decoder及hardware-pilot readiness
- normal-TX、missing normal artifact與accelerator-only的明確分類

Catalog 可用下列 host-only command 驗證；不會連接 RFSoC：

```bash
python3 experiments/build_waveform_catalog.py \
  --check experiments/waveform_catalog.json
```

### 2.1 n_re145 profile inventory

| Modulation | code_rate_x1024 | Normal SSB + TX7.3/7.2/7.2x/8 | MAT reference | 分類 |
|---|---:|---|---|---|
| QPSK | 490 | 全部存在 | `slotFR2_CH1_NRE145.mat` | exact normal-TX set |
| QPSK | 921 | normal SSB／四種 normal TX 不存在 | `slotFR2_CH1HW_ACCEL.mat` | accelerator-only artifacts存在 |
| 16QAM | 490 | 全部存在 | `slotFR2_CH1.mat` | exact normal-TX set |
| 16QAM | 900 | 全部存在 | `slotFR2_CH1.mat` | exact normal-TX set |
| 64QAM | 490 | 全部存在 | `slotFR2_CH1.mat` | exact normal-TX set |
| 64QAM | 900 | 全部存在 | `slotFR2_CH1.mat` | exact normal-TX set |
| 256QAM | 490 | 全部存在 | `slotFR2_CH1.mat` | exact normal-TX set |
| 256QAM | 900 | 全部存在 | `slotFR2_CH1.mat` | exact normal-TX set |

因此：

- 高階 QAM 490／900 artifacts 確實存在，不能標成 `MISSING_ARTIFACT`；但
  artifact 存在不等於現行 RX6 hardware decoder 支援。2026-07-22 audit 證實
  instantiated RX6 demapper 是 QPSK-only，因此高階 QAM RX6 pilot 必須阻擋。
- QPSK 921 artifacts 確實存在，但只屬 FFT／LDPC accelerator path；normal
  conducted TX7.2x campaign 所需的 SSB、TX7.2x與normal MAT mapping不存在。
- QPSK n_re145 RATE_900 directory不存在；只有在明確查詢這個 profile時才列
  `MISSING_ARTIFACT`，不要求每個 modulation具有相同 rates。
- 原始 `matlab/TX_data` 中所有 n_re145 normal references 的相容目標是
  `BW_MODE_HIGH`／SCS 240 kHz。generic filename selector沒有BW維度，因此
  generic `BW_MODE_LOW` 仍必須 fail closed。2026-07-28 的4.95 GHz
  feasibility branch與2026-07-29的5.25 GHz campaign都只能透過各自獨立的
  BW-low root、SCS=30 kHz MAT、MATLAB validation report及exact
  `--waveform-profile`解除；不能直接讓舊selector共用原MAT。

### 2.2 TX7.2x campaign artifact摘要

下表 hash顯示前12碼；完整64碼及其他TX splits均在JSON catalog。

| Modulation | code_rate | SSB bytes/hash | TX7.2x bytes/hash | MAT bytes/hash | Selector | RX6 / RX7.2x decoder status |
|---|---|---|---|---|---|---|
| QPSK | 490/1024 | 10,378 / `2620454e33e4` | 313,960 / `fa1fe8b1c1e3` | 751,001 / `8a371386b7c9` | ready | RX6 replay ready / RX7.2x host strict 5/5 ready |
| QPSK | 921/1024 | missing normal SSB | missing normal TX | accelerator MAT only | mapping exists, artifact absent | N/A normal acquisition |
| 16QAM | 490/1024 | 10,378 / `2620454e33e4` | 288,151 / `52109b9d4655` | 810,995 / `e91189a0174d` | ready | RX6 blocked / RX7.2x construction ready, first pilot required |
| 16QAM | 900/1024 | 10,378 / `2620454e33e4` | 287,949 / `45868253f343` | 818,290 / `694369827a88` | ready | RX6 blocked / RX7.2x held until P02 passes |
| 64QAM | 490/1024 | 10,378 / `2620454e33e4` | 276,950 / `d6022c3e078c` | 875,875 / `82c19e3d3eb7` | ready | RX6 blocked / RX7.2x held until P02 passes |
| 64QAM | 900/1024 | 10,378 / `2620454e33e4` | 277,000 / `0dc280a58cbe` | 884,954 / `6c8a58a9c3a2` | ready | RX6 blocked / RX7.2x held until P02 passes |
| 256QAM | 490/1024 | 10,378 / `2620454e33e4` | 271,941 / `ae19aabfadc2` | 941,319 / `70a399398b8e` | ready | RX6 blocked / RX7.2x held until P02 passes |
| 256QAM | 900/1024 | 10,378 / `2620454e33e4` | 271,553 / `155565e3dec5` | 953,346 / `c57f5fcdfa81` | ready | RX6 blocked / RX7.2x held until P02 passes |

## 3. Phase 0：Infrastructure 與 Host-only Gates

### 3.1 Runner／manifest interface

- Canonical CLI：`--code-rate N/1024`；只接受整數 numerator及denominator
  1024。內部唯一source of truth為integer `code_rate_x1024`。
- Deprecated `--rate` 保留；會警告並記錄 `legacy_rate_cli_used=true`。
  `--rate 0.9`依historical semantics解析為921/1024，不能用來表示900。
- Manifest schema 6保留`phy.code_rate`與`phy.code_rate_x1024`，並新增
  BW-low profile／validation report provenance；保留明確標示
  deprecated的legacy aliases，讓歷史summary工具仍可讀。
- Selector以integer code-rate directory mapping選檔，normal run永遠要求：
  exact SSB、exact split waveform及normal MAT reference。
- QPSK的`slotFR2_CH1_NRE145.mat`已納入reference mapping；
  `slotFR2_CH1HW_ACCEL.mat`不可替代normal TX reference。
- 所有waveform在連線前驗證regular/nonempty/strict int16；runner計算並記錄
  runner、SSB、TX、MAT與catalog hashes。
- `controlled-indoor-ota`是合法runner environment值。本計畫不以RF法規或
  spectrum analyzer作software blocking gate。

### 3.2 Decoder／reference mapping

`matlab/analyze_runner_split6.m`改用canonical code-rate fields，並允許沒有
`FPGA_INFO`的高階QAM MAT使用`nrDLSCHInfo`推導K/C；若`FPGA_INFO`存在則必須
與推導值一致。每份summary記錄`ldpc_metadata_source`。

`matlab/analyze_runner_split7_2x.m`是manifest-pinned frequency-grid software
decoder。它強制schema 5、`RX=SPLIT7_2x`、exact MAT reference hash、analyzer
hash及`capture.rx_bytes_per_packet=97,440`，再將每個n_re145 slot解析為
`1740×14` complex int16 grid。流程包含DM-RS channel estimation、MMSE
equalization、HELIX PTRS correction、`nrPDSCHDecode`與`nrDLSCHDecoder`，
並保存每packet的complex CFR/channel product。已有analysis或channel檔案時
預設拒絕覆寫。

`matlab/validate_waveform_catalog.m`在不接觸硬體的情況下驗證：

- MAT modulation／n_re／code_rate／SCS與catalog完全一致
- `trBlk` length、`nrTBS`、`nrDLSCHInfo`、K/C、RX6 expected bytes
- catalog中的HELIX host parity model與MATLAB獨立推導結果完全一致
- MAT及catalog hash未漂移

這個 validator 只證明 reference construction、TBS、K/C 與 byte dimensions
自洽；它不測 FPGA demapper，也不能作為高階 QAM RX6 hardware readiness gate。

建議命令：

```bash
matlab -batch "addpath('matlab'); validate_waveform_catalog( ...
  'experiments/waveform_catalog.json', ...
  'OutputPath','results/host_validation_20260718/waveform_catalog_validation.json')"
```

Validator預設拒絕覆寫既有report。2026-07-22 已完成七個 normal profiles 的
MATLAB semantic/construction validation（7/7 PASS）；report 位於
`results/host_validation_20260718/waveform_catalog_validation.json`。這項 PASS
不表示高階 QAM 已在現行 RX6 FPGA path 解碼成功。

RX7.2x analyzer的獨立host-only regression命令為：

```bash
matlab -batch "addpath('matlab'); validate_split7_2x_analyzer"
```

2026-07-22最終self-test在沒有連接或控制硬體的情況下完成：

- 保留的QPSK RX7.2x capture為5/5 decode、CRC 5/5、BER 0，且存出
  5份complex channel products。
- overwrite guard PASS。
- P02 16QAM/490 analyzer construction PASS：TB 43,032 bits，grid packet
  97,440 bytes。這項僅證明construction，尚沒有P02 hardware packet decode
  evidence。
- self-test report：
  `results/host_validation_20260722/20260722_214542_807_split7_2x_analyzer_selftest/self_test_summary.json`。

### 3.3 RX6 demapper capability audit（2026-07-22）

- `fpga/HELIX.tcl` instance 是 `xilinx.com:user:demapper_top:1.0`。
- 該 IP 的 `demapper_top.vhd` 明確標示 `for QPSK only`，只由 I/Q sign 產生
  每 symbol 兩個 LLR；沒有 16QAM／64QAM／256QAM amplitude-bit demapping。
- wrapper 的 AXI-Lite register只把 base register的 `NumBLK`送入 demapper，
  沒有 modulation-order port。host 的 `mod_order` 只改寫 `NumBLK`長度。
- repository 另有 M-QAM demapper artifact，但 `HELIX.tcl` 沒有 instantiate它；
  在不重建 bitstream／BOOT.BIN 的限制下不能把它視為可用 RX6 path。
- LDPC decoder source也把目前 demapper input描述為 QPSK real/imag兩個 bits，
  並註明 higher-order QAM 尚待 generalized。

因此現行 BOOT 的 RX6 strict CRC/BER regression只適用於 QPSK。Campaign
必須以 `BLOCKED_CURRENT_RX6_DEMAPPER_QPSK_ONLY` fail closed；MATLAB catalog
PASS 不得解除此 gate。

### 3.4 已完成host-only檢查

- `experiment_runner` build PASS。
- Catalog rebuild/check PASS；8個profile、36個normal／missing／accelerator
  split cells均有filesystem inventory。
- 七個exact normal TX7.2x cells全部dry-run PASS：selector、SSB/TX int16
  parsing、normal MAT mapping、hash與schema-5 manifest均在無hardware連線下完成。
- 重新定義P02的runner dry-run manifest contract PASS：RX7.2x、16QAM、
  490/1024、expected bytes=97,440、observed bytes=0、transmitted
  waveforms=0，並釘住analyzer/self-test hashes。dry-run manifest位於
  `results/host_validation_20260722/p02_rx7grid_runner_dryrun/20260722_214630_p02_16qam490_rx7grid_manifest_contract_v2_rf2400_rxSPLIT7_2x_txSPLIT7_2x/manifest.json`。
- Canonical decimal輸入、BW low及QPSK921 normal TX會fail closed。
- Deprecated `--rate 900/1024`仍可用並產生warning。

## 4. Phase 1／2：Conducted Joint Campaign

共同固定條件：2.4 GHz Direct-RF、XM655 MFB、20 dB conducted
attenuation、TX7.2x、n_re145、BW high、priming1、no per-packet reset、
`radio_tx_mss=2^35-1`。P01使用RX6作QPSK strict reference；P02起改用
RX7.2x full-grid capture與manifest-pinned software decoder。

為避免重複取得rate490資料，硬體 acquisition 使用單一`joint-sweep`。固定順序
是campaign contract，不依filesystem或字母排序推導：

| Position | Cell | RX split | Expected captured bytes/packet | Acquisition gate |
|---:|---|---|---:|---|
| 1 | QPSK 490 | RX6 | 2,904 | completed; 59/60 strict packets accepted by operator |
| 2 | 16QAM 490 | RX7.2x | 97,440 | **READY for one redefined 5-packet pilot; explicit execute approval still required** |
| 3 | 16QAM 900 | RX7.2x | 97,440 | **BLOCKED until P02 strict PASS + operator authorization** |
| 4 | 64QAM 490 | RX7.2x | 97,440 | **BLOCKED until P02 strict PASS + operator authorization** |
| 5 | 64QAM 900 | RX7.2x | 97,440 | **BLOCKED until P02 strict PASS + operator authorization** |
| 6 | 256QAM 490 | RX7.2x | 97,440 | **BLOCKED until P02 strict PASS + operator authorization** |
| 7 | 256QAM 900 | RX7.2x | 97,440 | **BLOCKED until P02 strict PASS + operator authorization** |

RX7.2x的97,440 bytes是`1740 active subcarriers × 14 symbols × complex
× int16`，與modulation或code rate無關；它是captured frequency-grid byte
contract，不是RX6 LDPC `K×C/8`。P02 16QAM/490的transport block為
43,032 bits。

P02原RX6 contract已在 boot4 與 fresh boot5 各執行一次5-packet pilot。兩次都只取得前兩個
5,808-byte packets，第三包 RX timeout後緊接 TX control ACK timeout。boot5 的
兩包 CRC皆失敗、BER分別為 `21664/43032`與`21586/43032`。直接重建六個
systematic LDPC code blocks後，每個 block仍約50% BER；另窮舉常見byte／bit／
code-block packing也沒有 CRC candidate。此跨boot重現結果符合 QPSK-only
demapper餵入16QAM時缺少 amplitude bits及錯誤 `NumBLK`終止條件，不支持
20 dB attenuation或開放實驗室環境是主因。

這兩次結果保留為「RX6 contract不相容」證據，不會被覆寫或
重新解釋為RX7.2x pilot。重新定義的P02是一個新acquisition contract：
TX7.2x/RX7.2x、5 measured packets、每包97,440 bytes，然後以
`analyze_runner_split7_2x`進行16QAM/490 software decode。

每個cell依序：offline self-test → 1×5 pilot → pilot strict PASS後3×20。
Campaign不自動批次發射；每次只執行一個明確cell/stage/replicate。

```bash
python3 experiments/conducted_campaign.py --campaign joint-sweep
python3 experiments/conducted_campaign.py --campaign joint-sweep \
  --rx7-analyzer-self-test-report \
  results/host_validation_20260722/20260722_214542_807_split7_2x_analyzer_selftest/self_test_summary.json
python3 experiments/conducted_campaign.py --campaign joint-sweep \
  --cell 16QAM-n145-r490-TX7_2x --stage pilot --sequence-position 2 \
  --rx7-analyzer-self-test-report \
  results/host_validation_20260722/20260722_214542_807_split7_2x_analyzer_selftest/self_test_summary.json
```

Campaign預設讀取
`results/host_validation_20260718/waveform_catalog_validation.json`。P02另必須明確
提供上述RX7.2x self-test report；campaign會驗證report semantics、當前
analyzer hash及self-test hash。未提供或hash漂移時，P02必須fail closed並
不列出low-level runner command。P03–P07即使提供相同report仍必須阻擋。

預計共同output root：
`results/phase1_2_conducted_joint_sweep_20260718/`。每個run name含`p01`至
`p07`，使實際取得順序可由manifest與directory直接稽核。

新P02會在manifest釘住runner、SSB、TX waveform、MAT reference、
catalog、post-decoder與decoder self-test hashes。若P02 strict PASS，仍只是
解除後續cell的技術先決條件；不自動發射P03，必須等operator再授權。

## 5. Phase 1／2 Analysis Views

不再為兩種分析目的重複傳送rate490 cells。同一個joint acquisition產生：

- modulation-order view：positions 1、2、4、6，固定code_rate=490/1024。
- code-rate view：positions 2/3、4/5、6/7，分別比較各高階modulation的
  490/1024與900/1024。

舊的`code-rate`與`modulation`清單仍可作host-only compatibility view；正式
硬體順序及共同output只使用`joint-sweep`。

```bash
python3 experiments/conducted_campaign.py --campaign code-rate
python3 experiments/conducted_campaign.py --campaign modulation
```

這兩個view不得使用`--execute`；campaign wrapper會拒絕。它們不建立額外
hardware output directory。

### Conducted strict pass/fail

P01 RX6的strict條件維持：5/5 pilot或每replicate 20/20、每包
2,904 bytes、CRC全過、BER 0、無decoder exception。

重新定義的P02 pilot strict PASS必須同時滿足：

- manifest `capture.status=complete`、requested/received=5/5、receive
  failures=0，且五個raw packet各為97,440 bytes。
- analyzer成功decode 5/5，CRC 5/5，總BER 0，wrong bits 0，沒有
  decoder exception。
- 五份complex `estChannelGrid`/CFR channel products均已存檔。
- manifest中MAT reference、analyzer與self-test hashes和執行時檔案完全相符。
- 記錄每packet SNR*；它是unit-signal assumption下由DM-RS estimator
  noise variance得到的描述值，不是calibrated RF SNR，不單獨作
  strict gate。單一frequency grid不輸出CFO，不得虛構數值。

P02 transport通過但software decoder未通過時，狀態只能是
`TRANSPORT_PASS_DECODER_FAIL`或`TRANSPORT_PASS_DECODER_PENDING`，不能算
pilot PASS。後續full run仍需每replicate各自20/20並滿足對應decoder
strict條件；三個run不可合併掩蓋失敗。

每run必存：code rate、TBS、expected/observed bytes、packet hashes、waveform／
reference／catalog hashes、decoder exceptions、CRC與BER。任何missing/short
packet、CRC fail、nonzero BER或exception均為該run FAIL。

Hardware execute另需wrapper的`--execute --confirm-conducted-20db`、實體
attenuator ID、boot session、active BOOT hash與operator note。沒有這些確認時
只列印命令，不接觸硬體。

## 6. Phase 3：OTA Communication Regression

Phase 1／2完成後執行primary baseline：2.4 GHz controlled indoor LOS、
VERT2450×2、垂直極化、固定高度／距離／方向、no inline attenuator、
TX7.2x/RX6、n_re145、QPSK、code_rate490/1024、BW high、priming1、3×20。

每run strict PASS：20/20、RX6 expected bytes完全一致、CRC 20/20、BER 0、
無decoder exception。三個run個別PASS後，才從conducted結果挑少量穩定的高階
QAM／其他code-rate做OTA pilot；不把所有combinations一次搬到OTA。

Secondary control為TX7.2x/RX7.2x，使用相同RF/PHY/geometry，驗證symmetric
split與frequency-grid path；在獨立CRC summary完成前不取代primary baseline。

## 7. Phase 4／5：Sensing

Topology正式名稱：`quasi-monostatic`／`colocated bistatic 1Tx1Rx`。同一ZCU208
使用分離TX/RX天線，兩者共同朝向target area且不互相正對。

- Primary長時間候選：RX6 main plane + CE/energy/CFO metadata。RX6 decoded
  bits只作communication health reference；sensing資料是complex CE/CFR。
- RX7.2x：frequency-grid control，host以DM-RS重建CFR；不得同時啟用現有
  hardware CE metadata。
- RX8：短時同步後time-domain I/Q diagnostic，用於leakage、clipping、sync
  與software CFO/OFDM/CE；不是3.93216-GSPS raw ADC samples。

Phase 4先執行metadata off／CE-only／energy-only／CFO-only各5 packets，再做
all-metadata 3×20、RX7.2x grid control及RX8短capture。必存complex CFR、
timestamps、sequence/drop mask、CFO、SNR、energy及CRC/BER。

Phase 5才依序量測：empty scene、static metallic reflector、slowly moving
reflector、rotating fan、drone rotor/UAV micro-Doppler。長時間capture前必須先
證明metadata/main alignment、cadence與drop handling可靠。

## 8. 本輪停止點

本輪停在RX7.2x analyzer、self-test、catalog/campaign、build與dry-run；
沒有執行任何RFSoC control、conducted TX或OTA TX。當前fresh boot雖已由
UART截圖確認SD initialization成功，仍只能在operator另行明確批准
「重新定義P02 RX7.2x 5-packet pilot」後執行。P02完成後必須先分析
strict result；P03不得自動開始。

## 9. 2026-07-24 Runtime checkpoint與後續順序

### 9.1 Operator phase decision

OTA維持凍結。先繼續Phase 1／2 conducted experiments，遇到異常時先做
bounded diagnostic與host-only analysis，再決定下一個cell；不得為取得偶然
PASS而自動重跑或批次執行多個hardware cells。

這項決策維持原始phase order：

```text
Phase 1/2 conducted acquisition + analysis
→ Phase 3 primary QPSK/RX6 OTA
→ sensing smoke / long-duration sensing
```

### 9.2 Current conducted evidence

| Cell | 已完成證據 | Current strict state |
|---|---|---|
| P01 QPSK/490 RX6 | formal runs中2×20 strict PASS；第三run 19/20，aggregate 59/60由operator接受 | communication reference accepted；非3/3 literal strict |
| P02 16QAM/490 RX7.2x | 曾有1×5 strict PASS；full 18/20、same-session repeat 19/20；boundary diagnostic 3/5 | `TRANSPORT_PASS_PHY_INTERMITTENT_SLOT_TAIL_FAIL` |
| P03 16QAM/900 RX7.2x | pilots 3/5、2/5 | strict FAIL |
| P04 64QAM/490 RX7.2x | best pilot 4/5；final all-packet-rearm control無catastrophic packet、CRC 1/5、aggregate BER 0.0170405% | timing transient suppressed；strict FAIL |
| P05 64QAM/900 RX7.2x | 0/5、0/5 | reproducible strict FAIL |
| P06 256QAM/490 RX7.2x | historical one 5/5 strict PASS；final all-packet-rearm diagnostic CRC 0/5、BER 11.5146% | feasible historically；current operating point systematic strict FAIL |
| P07 256QAM/900 RX7.2x | paired pilot 0/5 | strict FAIL |

因此目前不能依原gate直接啟動P02–P07 full runs。

### 9.3 P02 boundary conclusion

新增的per-datagram instrumentation證明P02 transient packet仍為：

```text
97,440/97,440 bytes
12/12 exact datagrams
SO_RXQ_OVFL delta=0
NIC rx_dropped delta=0
```

Packet 2對Packet 1/3的host-only comparison顯示：

- raw-grid power從OFDM symbol 10開始降至controls約18%；
- equalized EVM同時從約21%升至約102%；
- CPE從symbol 11開始明顯偏移；
- estimator輸出的CFR magnitude沿symbols固定，未觀測到tail collapse；
- 異常先於demapping、rate recovery與LDPC。

詳細報告：
`docs/P02_BOUNDARY_PACKET2_VS_CONTROLS_20260724.md`。

### 9.4 Next single hardware diagnostic

下一個hardware authorization point不是P03/P04 full，而是：

```text
Diagnostic: QPSK/490 RX7.2x modulation-independence control
RF: 2.4 GHz conducted, 20 dB inline attenuator
TX/RX: TX7.2x / RX7.2x
n_re: 145
modulation: QPSK
code_rate: 490/1024
BW: BW_MODE_HIGH
priming TX: 1
initial RX settle: 10 ms
measured packets: 5
expected bytes: 97,440 per packet
expected UDP shape: 11×8192 + 7328
```

目的只改modulation，保留相同RX7.2x transport/grid path：

1. 若QPSK也出現相同symbol-10/tail collapse且transport乾淨，支持
   modulation-independent RX7.2x upstream／slot-boundary問題；停止並轉向
   RX8／existing RTL observability audit，不直接跑下一cell。
2. 若QPSK為5/5且沒有tail collapse，支持16QAM waveform/profile-dependent
   interaction；下一步才是同session P02 16QAM/490 paired control，仍需另行
   hardware authorization。
3. 本diagnostic完成後一律停止，不自動執行paired P02。

Host-only dry-run已PASS：

```text
results/rx7_2x_slot_tail_diagnostics_20260724/
  20260724_154907_rx7_2x_slot_tail_qpsk490_control_
  rf2400_rxSPLIT7_2x_txSPLIT7_2x/
```

Dry-run驗證QPSK exact waveform／MAT reference hashes、97,440-byte contract、
12-fragment shape、artifact pins、`enp2s0` counters與hardware TX=0。

### 9.5 Conducted ladder closure after final P06

2026-07-24 final paired diagnostic對P04與P06使用相同boot/session、20 dB
conducted path及all-packet RX rearm 10 ms。P04與P06均無catastrophic packet，
證明此timing procedure抑制了先前的packet-zero／sporadic transient，但結果為：

```text
P04 64QAM/490: CRC 1/5, aggregate BER 0.0170405%
P06 256QAM/490: CRC 0/5, aggregate BER 11.5146%
P06 transport: 5/5, each 97,440 bytes and 12/12 datagrams
```

P06五包BER集中於11.30–11.67%，皆到達10次LDPC iteration上限；不是單包
catastrophic failure。相同約24.8% EVM下，P06 pre-LDPC hard BER為19.726%，
高於P04的10.499%，符合256QAM在目前operating point低於可靠decoding
threshold。歷史P06 5/5證明artifact/decoder可行，但其不同session/timing
provenance與較佳EVM不能用作本次exact paired control。

因此Phase 1／2 conducted ladder在此停止：

- 不再重跑P04、P05、P06或P07；
- 不執行P06/P07 full run；
- 不為取得偶然PASS繼續調整timing；
- 保留所有capture、transport timeline、CFR與decoder products。

下一hardware authorization point移至Phase 3 controlled-indoor-LOS OTA：
TX7.2x/RX6、QPSK、`code_rate=490/1024` primary communication baseline。
執行前仍須由operator確認兩根VERT2450、垂直極化、距離、方向、位置及
無inline attenuator的OTA幾何。

完整報告：`docs/P06_FINAL_PAIRED_DIAGNOSTIC_20260724.md`。

## 10. 2026-07-28 4.95 GHz／BW_MODE_LOW feasibility branch

Operator接受約13 cm的現有機構幾何，並授權建立4.9／4.95 GHz profile、
runner與host-only validation。選定4.95 GHz搭配`BW_MODE_LOW`：

```text
center=4950 MHz
XM655=HFB 4-5 GHz
Nyquist=zone 3 / API odd parity 1
n_re145=1740 active subcarriers
SCS=30 kHz
nominal grid=52.2 MHz
edges=4923.9-4976.1 MHz
TX7.2x/RX6, QPSK, code_rate=490/1024
RX6 expected bytes=2904
```

原本2.4 GHz/BW high primary baseline沒有被刪除；4.95 GHz目前是獨立
feasibility branch。generic BW low與4.95/BW high均fail closed。

已建立並驗證：

- isolated `matlab/TX_data_BW_LOW` artifacts
- SCS30 minimal MAT，沒有stale BW high/time-domain metadata
- exact profile JSON與MATLAB validation report
- runner profile/hash/CLI semantic validation
- build、MATLAB self-test、band-edge tests與dry-run

Dry-run manifest記錄`transmitted_waveforms=0`；本輪未連接或控制RFSoC。
下一個hardware停止點是斷電改接XM655 **HFB 4-5 GHz** DAC01/ADC01後，另行
批准一次zero-TX RFDC preflight。preflight成功也不自動授權5-packet pilot。
完整profile、hash與pass/fail criteria見
`docs/4P95_BW_LOW_OTA_FEASIBILITY_20260728.md`。

## 11. 2026-07-29 VERT2450-matched 5.25 GHz OTA campaign

VERT2450 datasheet列出的工作頻帶為：

```text
2.4-2.5 / 5.15-5.35 / 5.725-5.85 GHz
```

5.25 GHz位於5.15-5.35 GHz頻帶內；datasheet在5.25 GHz的marker為
return loss `-20.612 dB`、VSWR `1.2027`。因此新的5 GHz主campaign採用
5.25 GHz；既有4.95 GHz feasibility artifacts與results仍保留，但4.95 GHz
不再作為VERT2450規格內的主baseline。

Exact baseline：

```text
center=5250 MHz
XM655=HFB 5-6 GHz
Nyquist=zone 3 / API odd parity 1
BW_MODE_LOW / SCS=30 kHz
n_re145=1740 active subcarriers
nominal grid=52.2 MHz
edges=5223.9-5276.1 MHz
TX7.2x/RX6, QPSK, code_rate=490/1024
RX6 expected bytes=2904
one priming waveform, continuous RX, five measured packets
```

`BW_MODE_HIGH`在5.25 GHz會形成5041.2-5458.8 MHz，超出VERT2450的
5.15-5.35 GHz規格頻帶，因此runner fail closed。5.25 GHz hardware access
另要求operator確認XM655 `HFB DAC 5-6 GHz`與`HFB ADC 5-6 GHz` physical
ports；只有exact profile、artifact hashes、band edges及兩個physical gates
全部相符才允許進入未來的RFDC preflight。

2026-07-29停止點只包含host-side generator、MAT validation、catalog、
runner build/tests、operator campaign與dry-run，沒有連接RFSoC、program
NCO、載入waveform或TX。正式順序仍是：

```text
完成2.4 GHz baseline與允許的2.4 GHz comparisons
→ 5.25 GHz zero-TX preflight（另行授權）
→ 5.25 GHz five-packet pilot（再次另行授權）
→ 允許的5.25 GHz comparisons
→ MP4 demo
→ sensing
```

完整profile與operator gates見：

- `docs/5P25_BW_LOW_OTA_PROFILE.md`
- `docs/OTA_CAMPAIGN_SEQUENCE_2P4_TO_5P25.md`
- `experiments/campaigns/20260729/F01_5p25_bw_low_qpsk490_tx7_2x_rx6_profile.json`

## 12. 2026-07-30 operator decision: 5.25 GHz BW_MODE_HIGH branch

Operator指定 VERT2450 的本次使用假設為 `4.9–5.9 GHz`；因此不再以舊的
`5.15–5.35 GHz` operational gate 拒絕 5.25 GHz/BW_MODE_HIGH。新增的
F02 profile 使用既有 normal-TX high-mode catalog artifact，不重用已暫停的
BW-low artifact：

```text
center=5250 MHz; HFB 5-6 GHz
BW_MODE_HIGH / SCS=240 kHz
n_re145=1740 active subcarriers
nominal grid=417.6 MHz; edges=5041.2-5458.8 MHz
TX7.2x/RX6; QPSK; code_rate=490/1024
expected RX6 bytes=2904
```

此範圍假設是operator提供的部署條件，不是repository獨立的天線性能、法規、
EIRP或ADC headroom保證。F02目前只完成host-side validation，未連線、未控制
RFSoC、未發射。任何硬體動作仍需確認HFB 5-6 GHz physical ports，先進行另行
授權的zero-TX preflight，再由operator決定是否授權five-packet pilot。

完整命令與stop point見 `docs/5P25_BW_HIGH_OTA_PROFILE.md`。
