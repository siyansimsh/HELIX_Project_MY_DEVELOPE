# BW_MODE_LOW SSB／CP／slot-length／filter-register host-only audit

Date: 2026-07-29
Scope: 4.95 GHz, `BW_MODE_LOW`, SCS 30 kHz, `n_re=145`,
TX `SPLIT7_2x`, QPSK, `code_rate=490/1024`

## 1. 結論與停止點

本次只讀取 host、bare-metal 與既有 FPGA/IP source，沒有連線控制
RFSoC、沒有 TX、沒有修改 RTL/Vivado/bare-metal firmware/BOOT.BIN，也沒有
覆寫既有 capture。

Audit 結論為：

`PASS_STATIC_DATA-RATE_CONTRACT_WITH_UNPROVEN_SSB_LATENCY`

- `BW_MODE_LOW` 並非只有 manifest metadata。TX 確實選擇專用 ×8
  interpolation；RX main path 確實選擇對稱的 ×8 decimation。
- 固定 `FFT=2048`、`CP1=400`、`CP2=144`、`slot_len=30944` 在 high/low
  mode 使用的是各自 OFDM-domain sample count。切到 low mode 後，sample
  rate 從 491.52 MS/s 降為 61.44 MS/s，因此 FFT spacing 由 240 kHz
  變為 30 kHz，而 sample counts 不需再乘 8。
- SSB detector 另外維持 256-point detector-domain timing：high mode
  detector input 是 61.44 MS/s，low mode detector input再降為
  7.68 MS/s。因此 `CP2=144` 經 ×8 decimation後為 18 samples，與現有
  CP-correlation window吻合。
- 仍缺少可追溯的 `ssb_sync=10447` 推導、BW-low wrapper-level simulation
  或 ILA evidence。現有 source 能證明資料率拓撲合理，不能證明 PSS
  detection latency 與 ring-buffer rewind 在 low mode 精確對齊。
- 因此下一個 diagnostic split 應先選 **RX8**，而不是 RX7.2x。RX8 是
  PSS/SSB event 後最早可匯出的 slot-aligned time-domain plane；
  RX7.2x 還要再經 OFDM，無法把「未 lock」與「lock 後 OFDM 失敗」
  分開。

2026-07-29後續 host-only change set已建立 RX8 exact profile、runner
allow-list、tests與 dry-run。其後另經使用者明確授權執行一次最小 RX8
hardware diagnostic；結果見第10節。

## 2. Host 實際 register contract

`radio_control::update_config_parameters()` 對 high/low mode都設定：

- `FFT=2048`
- `CP1=400`
- `CP2=144`
- `num_symbols=14`
- `ssb_sync=10447`
- `slot_len=30944`

對 `n_re=145`，active subcarriers 是 `145×12=1740`，不是 145 個
literal resource elements。`BW_MODE_LOW=1`、`tx_ifs=0` 時，host 會送出：

| Block / address | Register | Value | Interpretation |
|---|---:|---:|---|
| TX OFDM `0xB000B000` | R0 | `0x003890C8` | CP word counts 200/72, 14 symbols |
| TX OFDM `0xB000B004` | R1 | `0x00026B66` | 870 active pairs, 154 null pairs |
| TX upsample `0xB000C000` | R0 | `0x00000000` | IFS disabled |
| TX upsample `0xB000C004` | R1 | `0x00000001` | low-bandwidth ×8 path |
| RX CFO `0xB0003000` | R0 | `0x00000001` | BW-low bit set; correction disabled |
| RX filter `0xB0005000` | R0 | `0x00000001` | low-bandwidth ×8 decimation |
| RX SSB `0xB0009000` | R0 | `0x000028CF` | ring-buffer delay 10447 words |
| RX SSB `0xB0009004` | R1 | `0x000078E1` | BW-low bit plus 15472 words |
| RX OFDM `0xB0007000` | R0 | `0x00392190` | CP samples 400/144, 14 symbols |
| RX OFDM `0xB0007004` | R1 | `0x00766099` | FFT crop bounds for 1740 SC |

TX/RX OFDM register packing不是矛盾：TX stream每個 64-bit word承載兩個
complex samples，所以 host 對 TX CP除以 `SSR_ADC=2`；RX OFDM IP則在
內部依 SSR 解析以 samples表示的 CP。

Source evidence:

- `lib/radio_control.cpp:107-176`
- `lib/radio_control.cpp:342-365`
- `lib/radio_control.cpp:407-461`
- `include/defines.h:52-60`

## 3. CP 與 slot-length audit

Host 的 slot equation 是：

```text
14×2048 + 400 + 13×144 = 30944 complex samples
30944 / 2 = 15472 SSR=2 words
```

| Mode | OFDM-domain rate | FFT spacing | CP1 | CP2 | Slot |
|---|---:|---:|---:|---:|---:|
| HIGH | 491.52 MS/s | 240 kHz | 0.813802 us | 0.292969 us | 62.955729 us |
| LOW | 61.44 MS/s | 30 kHz | 6.510417 us | 2.343750 us | 503.645833 us |

這表示 fixed sample counts的 mode scaling在架構上成立。但 `CP1=400`
使 low-mode slot為 503.646 us，而非 nominal 500 us。這是 HELIX 的
既有 custom first-CP/slot contract，不能在文件中改稱為 exact 3GPP
normal-CP slot。現有 4.95 GHz profile只證明 frequency-grid artifact、
DM-RS/PT-RS 與 LDPC dimensions；它沒有以 RTL simulation證明這個
time-domain CP contract。

TX OFDM確實把第一個 symbol設為 CP1、其餘 symbols設為 CP2；RX OFDM
也使用同一規則：

- `fpga/IP_REPO/5G_TESTBED/OFDM_MOD_5G_IP/src/FFT_mod_top.vhd:195-196`
- `fpga/IP_REPO/5G_TESTBED/OFDM_MOD_5G_IP/src/FFT_mod_top.vhd:455-515`
- `fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/OFDM_demod_TOP_v3.vhd:174-237`

## 4. Filter 與 SSB sample-domain audit

### 4.1 TX

`TxUpsampleIFS_top.vhd` 對 `BW_SEL=0` 直接送出 high-mode samples；對
`BW_SEL=1`，先把輸入 word拆為兩個 16-bit complex samples，再通過兩個
`FIR_UPSAMPLE_X8`。所以 SCS 30 kHz frequency grid經 2048-point OFDM
產生 61.44 MS/s waveform後，會被插值到下游 491.52 MS/s RFDC fabric
domain。

Source:

- `fpga/IP_REPO/5G_TESTBED/TxUpsampleIFS_5G_IP/src/TxUpsampleIFS_top.vhd:163-215`
- `fpga/IP_REPO/5G_TESTBED/TxUpsampleIFS_5G_IP/src/TxUpsampleIFS_top.vhd:266-293`

### 4.2 RX main path

RX filter永遠計算 HBF ×8 decimation；但 main outputs `M02/M03` 只在
`BW_SEL=1` 選擇 decimated/repacked SSR=2 stream，在 `BW_SEL=0` 則
直接通過 ADC fabric stream。因此：

```text
HIGH: 491.52 MS/s -> SSB packet sync -> OFDM
LOW : 491.52 MS/s -> HBF /8 = 61.44 MS/s -> SSB packet sync -> OFDM
```

Source:

- `fpga/IP_REPO/5G_TESTBED/FILTER_DS_x8_v3_1.0/hdl/FILTER_DS_x8_v3_v1_0.vhd:245-318`

### 4.3 SSB detector branch

RX filter的 `M00/M01` 永遠是先降採樣的 SSB detector branch。SSB IP
內部還有一個 HBF ×8，並依 bandwidth mode選擇：

```text
HIGH detector: 491.52 / 8 = 61.44 MS/s, 256-point detector FFT scale
LOW detector : 491.52 / 8 / 8 = 7.68 MS/s, 256-point detector FFT scale
```

`SSB_TOP_v3` 也有 bandwidth-specific end-of-SSB latency offsets，證明
low mode不是未實作的空 flag。

Source:

- `fpga/HELIX.tcl:1166-1184`
- `fpga/IP_REPO/5G_TESTBED/SSB_v3_5G_IP/src/SSB_TOP_v3.vhd:169-203`
- `fpga/IP_REPO/5G_TESTBED/SSB_v3_5G_IP/src/SSB_TOP_v3.vhd:293-305`

## 5. 尚未證明的 SSB timing

SSB wrapper以 `pssenergyValidOut` 觸發 `packet_sync`，以 R0 的
`delayIn=10447` 將 main data ring buffer回捲，再輸出 R1 設定的
15472 words。這個 delay以「有效 SSR=2 words」計數：

| Mode | Main-path word rate | 10447-word physical time |
|---|---:|---:|
| HIGH | 245.76 Mword/s | 42.509 us |
| LOW | 30.72 Mword/s | 340.072 us |

這個 ×8 time scaling看起來是刻意設計，且與 SCS 240→30 kHz scaling
一致。但是 repository中找不到 10447 的推導式，也沒有包含
filter + detector + packet-sync wrapper 的 BW-low self-checking
simulation。

`SSB_v3_tb.vhd` 中存在 `delayIn=12662`，但該 testbench只實例化
`SSB_TOP_v3`，沒有把 `delayIn` 接入 DUT，也沒有實例化
`packet_sync`。因此 12662 是 stale/unused testbench signal，不能拿來
證明 10447錯誤，也不能當成正確替代值。

Source:

- `fpga/IP_REPO/5G_TESTBED/SSB_v3_5G_IP/src/SSB_TOP_v2_wrp.vhd:293-301`
- `fpga/IP_REPO/5G_TESTBED/SSB_v3_5G_IP/src/SSB_TOP_v2_wrp.vhd:324-430`
- `fpga/IP_REPO/5G_TESTBED/SSB_v3_5G_IP/src/packet_sync.vhd:119-214`
- `fpga/IP_REPO/5G_TESTBED/SSB_v3_5G_IP/src/SSB_v3_tb.vhd:160-169`

## 6. 為何先選 RX8

Actual routing為：

```text
RX8    = SSB packet-sync M00/M01
RX7.2x = OFDM-demod M00/M01
RX6    = LDPC decoder output
```

`arm_baremetal_app/rx_driver.c:64-86` 與 `fpga/HELIX.tcl:1191-1203`
共同確認這個順序。三者都不是 ADC-before-SSB free-running raw capture；
沒有 PSS event時，RX8 也不會自行吐出一個 slot。

| Candidate | Expected bytes | Diagnostic value | 本次決策 |
|---|---:|---|---|
| RX8 | 123792 | 最早 exported plane；證明 PSS event、slot gate與時域資料是否存在 | **先建立** |
| RX7.2x | 97440 | PSS lock後檢查 CP/FFT/crop與 frequency grid | RX8有資料後再建立 |
| RX6 | 2904 | 最終 LDPC/TB correctness | 暫不作 BW-low root diagnostic |

RX8 的 123792 bytes等於 15474 個 64-bit words。以
`udp_rx_mss=8192` 接收時，預期 16 個 ordered datagrams：
15×8192 bytes加最後 912 bytes。RX7.2x 的 97440 bytes則是 12 個
datagrams：11×8192 bytes加最後 7328 bytes。

## 7. RX8 diagnostic profile 的實作

後續 change set限於 host/profile/tests，沒有修改 hardware design：

1. 複製現有 exact 4.95 GHz profile的 RF、TX7.2x、QPSK、
   `n_re=145`、`code_rate=490/1024` 與三個 artifact hashes。
2. 建立新 profile ID
   `4p95_qpsk_n145_r490_bw_low_tx7_2x_rx8_diag`，明確標記
   `PASS_HOST_ONLY`、`hardware_validation_status=NOT_RUN`。
3. 將 runner 中目前只接受 `phy.expected_rx6_bytes` 與 RX6 的
   hard-coded gate，最小泛化為 split-specific
   `phy.expected_rx_bytes=123792`；仍只 allow-list RX6與這一個 exact
   RX8 diagnostic profile，不開放 generic BW-low。
4. 新增 host tests，驗證 wrong split、wrong expected bytes、wrong
   hash、wrong BW、wrong RF path與 unknown profile ID全部 fail closed；
   再 build與 dry-run。
5. 第一次 RX8 hardware diagnostic不要開 `--ce`。CE在 OFDM後方，
   會把另一條尚未證明的 metadata completion path混入 SSB診斷。
   第一包也先不要求 metadata；RX8 transport成立後，再以 paired
   diagnostic評估 `--energy --cfo`。

未來另行授權 hardware後，判讀規則為：

- RX8 exact 123792 bytes且 transport完整：PSS/SSB event與 packet-sync
  gate成立；分析 sync marker、時域功率、zero/saturation ratio與 slot
  boundary，然後才建立 RX7.2x profile。
- RX8仍 `timeout_no_data`：異常位於或早於 PSS detector/event gate；
  不應跳到 RX7.2x，也不能以增加 LDPC iteration解決。
- RX8有資料但 boundary/length錯誤：優先調查 `ssb_sync`、
  `slotLength`、filter latency與 packet-sync off-by-one。
- RX8正常、RX7.2x後續無資料或 grid異常：才把問題縮小到
  CP removal／FFT／active-subcarrier crop。

## 8. 與既有 corrected-port capture 的關係

ADC226修正後的既有 5-packet RX6 capture為 0/5：

`results/phase3_controlled_indoor_ota_4p95_20260729/`
`20260729_005648_4p95_bw_low_qpsk490_tx7_2x_rx6_pilot1_corrected_adc226_`
`rf4950_rxSPLIT6_txSPLIT7_2x`

五包都是 `timeout_no_data`，沒有 UDP truncation、socket overflow或 NIC
drop。這與「PSS/SSB event沒有抵達 exported chain」相容，但 RX6位於
chain末端，單靠該 capture不能排除 SSB lock後的 OFDM/decoder failure。
這正是先建立 RX8 diagnostic profile的理由；不是宣稱
`BW_MODE_LOW`、4.95 GHz或 ADC226永久不支援。

## 9. Host-only validation

Audit與 RX8 profile change set後執行：

```text
cmake --build build -j2
python3 tests/experiment_runner_bw_low_profile_tests.py \
  build/experiment_runner \
  experiments/waveform_profiles/4p95_qpsk_n145_r490_bw_low_tx7_2x_rx6.json \
  experiments/waveform_profiles/4p95_qpsk_n145_r490_bw_low_tx7_2x_rx8_diag.json
ctest --test-dir build --output-on-failure
```

結果：

- Build PASS。
- Exact RX6/RX8 BW-low profile tests PASS；測試明確為 host-only/no TX。
- CTest 2/2 PASS。第一次 sandbox內的 localhost sender socket建立被拒，
  在允許 localhost socket的環境重跑後，UDP transport與 BW-low profile
  tests皆通過。
- RX8 dry-run PASS：
  `results/host_validation_20260729/rx8_exact_profile_dry_run_final/`
  `20260729_011415_4p95_bw_low_rx8_exact_profile_dry_run_final_`
  `rf4950_rxSPLIT8_txSPLIT7_2x/manifest.json`。
- Manifest確認 `transmitted_waveforms=0`、expected bytes `123792`、
  16 fragments（15×8192+912）、metadata flags全關。

## 10. 2026-07-29 RX8 exact hardware diagnostic

在使用者確認實體狀態並明確授權後，只執行一次：

- 4.95 GHz／HFB 4-5 GHz path
- `BW_MODE_LOW`
- TX7.2x／RX8
- QPSK、`n_re=145`、`code_rate=490/1024`
- metadata全關
- 1 priming TX加1 measured TX
- initial RX settle 10 ms
- expected RX8 bytes 123792

Result directory：

`results/phase3_controlled_indoor_ota_4p95_20260729/rx8_exact_diagnostic/`
`20260729_011803_4p95_bw_low_rx8_exact_diag1_`
`rf4950_rxSPLIT8_txSPLIT7_2x`

結果：

- RFDC raw readback PASS。
- `transmitted_waveforms=2`。
- Transport `0/1`，`timeout_no_data` before first datagram。
- Observed bytes/datagrams為 `0/0`；expected為123792 bytes／16 datagrams。
- `SO_RXQ_OVFL=0`；NIC `rx_dropped=0`、`rx_errors=0`、
  `rx_missed_errors=0`。
- 沒有 partial packet、truncation或transport desynchronization。
- 依預先定義的停止規則，沒有重跑，也沒有進 RX7.2x。

判讀：

RX8繞過 OFDM、CE、equalization、demapper、rate recovery與 LDPC。因此，
本次 no-data不能用 code-rate robustness或 LDPC iteration解釋。異常範圍
縮小到 analog/RF input、BW-low RX filter／PSS detector、
`pssenergyValidOut` event、`packet_sync` completion/TLAST，或 RX8 export
path；單靠這一包仍不能再細分是哪一項。下一步不應建立 RX7.2x profile，
而應先做 host-only SSB waveform／PSS correlation／filter-latency audit，
或設計能直接觀察 PSS energy event的最小診斷。

## 11. 2026-07-30 5.25 GHz zero-TX register readback

為區分「host requested value」與「PL actually retained value」，runner
新增 fail-closed BW-low readback；不改 RTL、Vivado、firmware或 BOOT.BIN。
同一 5.25 GHz boot/session 執行一次 zero-TX preflight：

`results/operator_campaigns/20260729/`
`F01_5p25_bw_low_qpsk490_tx7_2x_rx6/`
`20260730_022405_F01_5p25_bw_low_qpsk490_tx7_2x_rx6_`
`zero_tx_preflight_rf5250_rxSPLIT6_txSPLIT7_2x`

結果：

- `transmitted_waveforms=0`；未載入 SSB/TX waveform。
- RFDC raw register readback PASS：odd Nyquist parity、Mode2 ADC
  calibration、DAC/ADC mixer mode與 tile event source均符合 profile。
- DAC NCO word距離預期值 1 LSB；ADC block 0與 high-speed paired block 1
  均距離預期值 1 LSB，符合既有 fail-closed tolerance。
- 28/28 個 acquisition/streaming PL registers為 exact match，包括
  stream manager、TX OFDM/grid/upsampler、RX CFO/filter、SSB
  delay/slot、RX OFDM、AGC及 dynamic buffer。

因此，兩次 F01 no-data **不支持**「`configure_radio()` 寫入遺失或 PL
readback mismatch」假說。這也不等於整條路徑已證明正確：

- readback只證明 register storage value，不證明值的 timing語意一定正確；
- RFDC raw readback不證明 `XRFdc_UpdateEvent()` 已切換 active mixer state；
- 目前 bare-metal `setNCOfreq()`只檢查
  `XRFdc_SetMixerSettings()`，沒有檢查 `XRFdc_GetMixerSettings()`、
  `XRFdc_ResetNCOPhase()`或 `XRFdc_UpdateEvent()`回傳值；
- zero-TX preflight不載入 SSB，所以 SSB LBM length只能在下一個有界
  live diagnostic中於首次 TX前讀回；
- 尚未量到 DAC analog RF output，也沒有 ADC-before-PSS free-running
  capture。

下一個單變因 diagnostic為保持 F01 waveform、RF、split與 acquisition
流程不變，只把 RFDC programming從 `1 pass / 10 ms`改成 direct app曾
驗證使用的 `2 passes / 100 ms`。若仍 no-data，再將故障邊界轉向
SSB/PSS event與實際 analog RF，而不是繼續盲目改 NCO sign。

## 12. 2026-07-30 F01C live diagnostic

使用者確認同一 5.25 GHz HFB OTA boot/session及實體路徑並明確授權後，
只執行一次 F01C：

- 5.25 GHz、HFB 5--6 GHz、`BW_MODE_LOW`
- TX7.2x / RX6
- QPSK、`n_re=145`、`code_rate=490/1024`
- one priming waveform加five measured waveforms
- initial RX settle 10 ms
- RFDC programming 2 passes，每個 Nyquist/NCO stage後等待100 ms

Result directory：

`results/operator_campaigns/20260730/`
`F01C_5p25_bw_low_rfdc2pass100ms_rx6/`
`20260730_023117_F01C_5p25_bw_low_rfdc2pass100ms_rx6_pilot1_`
`rf5250_rxSPLIT6_txSPLIT7_2x`

首次 TX前的驗證全部通過：

- RFDC 2/2 passes完成，四個 stage總等待400 ms。
- RFDC raw readback PASS；DAC及兩個 high-speed ADC paired block的 NCO
  word皆在預期值1 LSB內，且 odd Nyquist、Mode2 calibration與 tile
  event source相符。
- 28/28個 BW-low PL registers exact match。
- SSB LBM length readback為預期的 `0x0006007E`。

Live結果仍為：

- `transmitted_waveforms=6`。
- RX transport 0/5。
- 每包都是 `timeout_no_data`，observed bytes/datagrams皆為0/0。
- 沒有 partial datagram、truncation、socket overflow、transport
  desynchronization或 NIC RX drop/error。

判讀：

`RFDC_TWO_PASS_100MS_NOT_SUFFICIENT`

因此「F01只因 RFDC寫入次數不足或等待不夠而失敗」已被本次單變因
diagnostic否定；`configure_radio()` register delivery與 SSB LBM length
也已有 live pre-TX readback證據。RX6連第一個 datagram都沒有，所以問題
不在 CRC、LDPC、code rate、expected bytes或 UDP fragment assembly。

目前仍無法只靠 register readback區分：

1. DAC analog RF未形成、ADC analog path未收到，或 RFDC update event未
   真正切換 active mixer state；
2. analog input存在，但 BW-low filter、PSS correlation、
   `pssenergyValidOut` event或 packet-sync/TLAST未成立。

下一步先做 host-only PSS/filter與 RFDC active-update boundary audit，不再
盲目重跑 F01C；任何新的 live diagnostic都需要新的明確授權。

## 13. F01D 2.4 GHz MFB/BW-low path discriminator

F01C後建立了下一個單一、可判別原因的cell，但本節只完成host-only
準備，沒有連接RFSoC也沒有發射。

F01D固定：

- 2.4 GHz、XM655 MFB 1.6--3.1 GHz、Nyquist API even parity 2。
- `BW_MODE_LOW`／SCS 30 kHz。
- TX7.2x／RX6、QPSK、`n_re=145`、`code_rate=490/1024`。
- one priming加five measured waveforms。
- RFDC two passes、每個Nyquist/NCO stage後100 ms。
- expected RX6 payload 2904 bytes。

相對F01C只把5.25 GHz HFB／odd-Nyquist RF branch換回已多次使用的
2.4 GHz MFB／even-Nyquist branch；SSB與TX7.2x frequency-grid text
payload保持byte-identical，BW-low PL/PSS/packet-sync/RX6 chain保持不變。

新增的exact profile：

`experiments/waveform_profiles/`
`2p4_qpsk_n145_r490_bw_low_tx7_2x_rx6.json`

MATLAB host-only validation確認：

- isolated MAT的SCS為30 kHz，沒有沿用BW-high time-domain metadata；
- PDSCH、DM-RS與PT-RS grid mapping與來源完全一致；
- TBS為21504 bits，LDPC `K=7744`、`C=3`，RX6為2904 bytes；
- nominal occupied bandwidth為52.2 MHz，edges為2373.9--2426.1 MHz；
- SSB/TX payload與來源SHA-256完全相同。

注意：固定2400 MHz中心使下緣2373.9 MHz低於VERT2450 datasheet nominal
2.4--2.5 GHz band，因此F01D只是一個故障隔離cell，不宣稱整個grid符合
天線規格。保持2400 MHz是為了使用既有MFB control operating point，
而不是建立新的OTA performance baseline。

Host結果：

- `experiment_runner` build PASS。
- full CTest 12/12 PASS；localhost UDP transport tests在允許socket的
  host環境執行。
- catalog rebuild/check PASS。
- dry-run PASS，`transmitted_waveforms=0`：

`results/host_validation_20260730/`
`f01d_2p4_bw_low_path_discriminator_dry_run/`
`20260730_024449_F01D_2p4_bw_low_path_discriminator_rx6_`
`host_validation_rf2400_rxSPLIT6_txSPLIT7_2x`

判讀規則：

1. 若F01D transport／strict PHY成功，表示現有BW-low
   filter/PSS/packet-sync/OFDM/RX6 chain至少能在MFB branch運作，根因應
   優先轉向5 GHz HFB physical path、analog RF、RFDC active mixer state或
   5 GHz alias/NCO branch。
2. 若經確認的MFB path仍為0/5 `timeout_no_data`，則相同失敗已跨越兩個
   RF branch重現，根因應優先鎖定BW-low filter、PSS detection、
   `pssenergyValidOut`或packet-sync/export，而非繼續調5.25 GHz NCO。

F01D目前狀態為`HOST_VALIDATED_NOT_AUTHORIZED`。執行前必須關機改回MFB
ports、重新上電並確認SD initialization、記錄新的boot session與幾何，
而且需要新的明確live-TX授權。F01C授權不延伸到F01D。

## 14. BW-low SSB artifact與PSS detector host loopback

F01D取得live授權後、實體路徑切換前，先完成不連接RFSoC且不發射的
SSB/PSS semantic audit。使用：

`matlab/audit_bw_low_ssb_pss_chain.m`

此工具逐項重現：

1. `TX_BLOCK_TOP_v2`的DMA word格式：每word先八個real、再八個imag；
2. RTL中的`b0_data_{re,im}(7-ii)` lane reversal；
3. `n_re=145`為奇數時，每個240-subcarrier SSB symbol兩側各加入六個
   sample，因此LBM輸出為`4 × 252 = 1008` complex samples；
4. 2048-point、30 kHz OFDM，輸入sample rate為61.44 MS/s；
5. repository `HBF_64.mat`的x8 DDC、`PSS_PRE_FILTER.mat`與三組
   `PSS_filter_coeff` correlators。

結果：

- SSB text為2016個int16，unpack後為1008個complex samples。
- 四個symbol的nonzero counts為`[127, 240, 223, 240]`。
- 第一個symbol的central 127點（one-based indices 63--189）精確等於
  `16384 × nrPSS(0)`。
- frequency-domain normalized correlation：
  `NID2=0: 1.000000`，`NID2=1/2: 0.007874`。
- 完整host detector model偵測`NID2=0`；主峰相對dynamic threshold為
  `3.530`，NID2=1/2分別只有`0.269`與`0.201`，均未過門檻。

Machine-readable結果與plot：

`results/host_validation_20260730/`
`bw_low_ssb_pss_chain_audit_1/summary.json`

`results/host_validation_20260730/`
`bw_low_ssb_pss_chain_audit_1/pss_correlation.png`

因此已排除：

- profile使用空白或錯誤PSS waveform；
- SSB text的I/Q或八lane packing順序錯誤；
- 由240 kHz改成30 kHz後，理想條件下x8 DDC與PSS coefficient無法工作。

本測試仍不涵蓋實際DAC/ADC analog path、RFDC active-update狀態、fixed-point
RTL handshake/TLAST或live `pssenergyValidOut`。F01D的live授權已取得，但
執行仍以operator先完成5.25 GHz HFB到2.4 GHz MFB的關機接線切換、重新
開機、UART SD initialization、boot session ID與幾何紀錄為前提。
