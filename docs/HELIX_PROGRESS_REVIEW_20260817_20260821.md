# HELIX 研究進度與證據回顧（2026-08-17 至 2026-08-21）

> 用途：提供指導教授、外部研究者或另一個 GPT session 獨立檢視目前進度、證據品質與下一步決策。  
> 報告區間：2026-08-17 00:00 至 2026-08-21 本文件完成前。  
> 專案主規格：`CODEX_HELIX_CONDUCTED_REPRODUCIBILITY_PIVOT_20260806.md`。  
> 文件性質：進度與證據回顧，不是 baseline 宣告，也不是 root-cause completion report。  
> 重要狀態：本期間沒有任何 4.9／4.95 GHz live conducted transmission；所有 live RF 均為 2.4 GHz conducted。

> **Post-report decision（2026-08-31）：** 本報告第 11／12 節提出的未來 2.4 GHz live bridge 已被取代。從 2026-08-31 起，所有新的 HELIX live-RF 實驗固定為 exact **4.900 GHz（4900 MHz）**；詳見 [`HELIX_CARRIER_FREQUENCY_POLICY_20260831.md`](HELIX_CARRIER_FREQUENCY_POLICY_20260831.md)。本報告對 8/17–8/21 已發生事件的記錄不變。

---

## 1. 給指導教授的一頁摘要

### 1.1 研究目標

本階段唯一最高優先目標，是建立一個：

1. 可在相同條件下嚴格重複；
2. 每個封包都有完整資料與設定 provenance；
3. 發生錯誤時能逐層定位最早 divergence；
4. 可由人類查看 waveform、grid、channel estimation、CRC 與 transport evidence；

的 ZCU208 + XM655 Direct-RF conducted communication baseline。

在此 gate 通過前，OTA、MP4、sensing、Range-Doppler 與 micro-Doppler 仍應暫停。歷史 `59/60` 及任何一次 `5/5` 或 `20/20` 均不符合本專案目前的 reproducibility 定義。

### 1.2 這五天真正得到的結果

- 8/18 的主要 RX6 diagnostic 是相同設定下 3 個 run × 20 measured packets，結果依序為 `19/20`、`17/20`、`18/20`，合計 `54/60`。因此 2.4 GHz conducted 仍是 **NON_REPRODUCIBLE**。
- 六個失敗 packet 的位置並不固定；但是 code-block audit 顯示至少有兩種 failure signature：
  - 三個 packet 是 `CB0 exact、CB1 exact、只有 CB2 近隨機`；
  - 另外三個 packet 是三個 code block 都近隨機。
- 8/19 的 RX7.2x/RX6/RX7.2x sequential A/B/A 對照為 `20/20 → 19/20 → 20/20`。它支持風險與 RX6 downstream path 有關，但三段是不同時間、不同 packet，不能當成 simultaneous tap，也不能單獨定位內部 block。
- 8/19 在一個「三個 code block 都壞」的 RX6 packet 上，同 packet 的 exported channel-estimation（CE）已顯著異常。對該 packet，最早確認的異常不晚於 CE；這不等於 CE block 本身就是 root cause。
- 新 transport instrumentation 顯示數個失敗 RX6 packet 都完整收到單一 2,904-byte datagram，且沒有 host truncation、socket overflow 或 NIC drop 增量。因此「host 少收 bytes」已不再是這些已觀測 failure 的主要解釋。
- 8/21 在 operator-attested historical known-good DirectRF BOOT 下的一個 comparator packet，仍出現 `CB0/CB1 exact、CB2 3599/7200 wrong`。它支持原 signature 可在未加入 pre-CE sidecar 的 image 上再次出現；但該次沒有 runtime cryptographic attestation，而且單一 packet不是baseline。
- 8/20–8/21 為取得 pre-CE grid 而建立 sidecar v1–v4。最後找到了 sidecar 本身的 block-level failure：104,432-byte metadata 被當成一個未分片 frame，填滿 16,384-byte UDP checksum payload FIFO，而 checksum path 又必須先看到 TLAST 才能送出，形成 backpressure/deadlock。這只解釋 **sidecar transport**，不解釋原始 RX6 CRC failure。
- 8/21 的 host code audit 發現 C=3 LDPC register packing 曾有越界讀取風險；ASan 可重現。這是實際 software/config provenance 風險，但缺乏該批 live runs 的 LDPC register readback，所以目前不能稱為 root cause。
- 一個修改過 LDPC handshake 的 candidate packet 顯示 363 個 64-bit beats 全部 accepted、stalled count 為 0，但三個 code block 都壞。因 bitstream 與 host code 都改變，而且沒有重現 CB2-only signature，此測試不能證明原問題來自 downstream backpressure。

### 1.3 最重要的判斷

原始 RX6 CRC failure 的 root cause **尚未找到**，但不確定性並非完全沒有縮小：

- 已把已觀測 packet 的 host UDP truncation／drop 顯著降級；
- 已確認至少存在兩種 RX6 failure signature，不能合理地假設只有一種原因；
- 已在一個 all-CB failure 上把最早可見異常推到 CE 或更早；
- 已在另一類 failure 上確認是 code-block-specific 的 CB2 corruption；
- 已確認 pre-CE sidecar symptom 可由觀測工具的transport design mechanism解釋，不需要另加physical board fault假說；這不是全板健康attestation，也不是RX6 root cause。

同時也必須承認：為了建立 pre-CE observability 而連續修改、合成、部署 v1–v4，消耗了大量時間，最後仍沒有取得 pre-CE numerical grid。這條支線完成了「為何 sidecar 沒資料」的 root cause，但沒有完成「為何 RX6 有 CRC error」的 root cause。

### 1.4 建議的決策原則

下一階段不應再立即製作新 bitstream。建議先：

1. 凍結並重新確認 known-good BOOT、原始 RTL、runner、waveform 與 MATLAB decoder 的 exact identities；
2. 把 code-block CRC 納入 canonical analyzer，修正／鎖定 LDPC register packing，並用 historical known-good raw data 做 host-only regression；
3. 預先定義一個能判別兩種 failure signature 的固定實驗，而不是看到一次錯誤就新增 instrumentation；
4. 把 4.9 GHz 視為後續 controlled frequency contrast，而不是直接用它取代尚未釐清的 2.4 GHz reference。

---

## 2. 證據分類與用語

本報告使用下列標記，避免把不同性質的工作混在一起：

| 標記 | 意義 |
|---|---|
| `LIVE` | runner 真的送出至少一個 TX waveform；屬於 live RF transmission。 |
| `NO-TX` | 沒有送出 TX waveform；可能是在 socket/setup 階段停止，也可能已上板做 RFDC／PL readback，必須另列 hardware/readback 子狀態。 |
| `HOST` | 只讀取既有檔案、執行 MATLAB/Python/C++ 分析或 simulation；沒有 RF transmission。 |
| `BUILD` | Vivado synthesis、implementation、bitstream／BOOT packaging；沒有 RF transmission。 |
| `OPERATOR` | 接線、衰減器、port 或 BOOT 身分由人工確認；不是軟體電性量測。 |

結論用語遵循：

- `supports`：目前證據支持，但未唯一證明；
- `contradicts`：目前觀測和該假說不一致；
- `undetermined`：缺少 block-level evidence；
- `confirmed root cause` 只用於已具有 source、runtime 或 simulation 對應的具體機制。

本報告不把 `transient` 當成 root cause。

---

## 3. 本期間主要固定設定

除特別註明的 RX split 或 BOOT candidate 外，所有 live experiments 使用：

| 項目 | 設定 |
|---|---|
| RF center | 2.4 GHz |
| RF path profile | `2p4-mfb`／MFB 1–4 GHz path |
| Bandwidth mode | `BW_HIGH` |
| SCS | 240 kHz |
| Resource allocation | `n_re=145` groups，即 1,740 active subcarriers |
| Modulation | QPSK |
| LDPC target code rate | 490/1024 |
| TX split | TX7.2x |
| Primary RX split | RX6；另以 RX7.2x 與 RX8 作 observability diagnostics |
| Physical path | conducted，固定 20 dB／50 Ω attenuator，含 DC block |
| 8/18–8/19 path record | `MFB_DAC_01 → cable → DC block → 20 dB attenuator → cable → MFB_ADC_01`；為人工確認，未記 exact XM655 port |
| 8/20–8/21 path record | `XM655 P0_228 → DC block → fixed 20 dB attenuator → P0_226`；為人工確認 |
| Primary RX6 packet size | 2,904 bytes，對應 23,232 encoded bits／3 code blocks |
| Decoded transport block | 21,504 bits |

使用者回憶 8/18 的三個 RX6 repeats 到早期 RX7.2x/RX8 期間沒有實體 power-cycle；但是8/18三份manifest及8/19早期RX7.2x/RX8 manifests均記錄 `fresh_boot_confirmed=true`，而且 auto-generated boot IDs不同；之後A/B/A才記為false。兩種紀錄彼此衝突，現階段不能把它們當成已證實的同一或不同實體boot session。這也說明為何未來應記錄可核對的 artifact identity與實際power event，而不是要求使用者提供虛構的boot-session ID或attenuator ID。

此外，8/19 所有 live manifests 的 `boot_image_sha256` 都是空字串，因此該日 packet evidence 可用，但 BOOT identity provenance 不完整。

### 3.1 本期間實際使用的觀測面

```text
RX8：PSS/SSB-gated time-domain I/Q export
  ↓
RX7.2x：OFDM/grid export，可在 host 做 equalization、constellation、BER/CRC
  ↓
RX6 side-info：同 packet 的 CE、energy、CFO
  ↓
RX6：FPGA LDPC 後的 payload，由 MATLAB 做 CB/TB CRC 與 bit comparison
  ↓
10GbE UDP / host transport evidence
```

這只是 observability surface 的排序，不表示 RX8、RX7.2x、RX6 曾在同一個 packet 同時取得。它們大多是 sequential captures。

---

## 4. 日期別過程總覽

### 4.1 2026-08-17：規劃與證據缺口

repo、`results/` 與可讀 manifest 中沒有找到日期為 2026-08-17 的 experiment result。這表示目前沒有可供第三方核對的 dated run evidence；不等於能證明現實中完全沒有討論或硬體活動。本報告不補寫無證據的實驗。

### 4.2 2026-08-18：2.4 GHz RX6 3×20 diagnostic

先完成 runner dry-run、provenance 與網路介面檢查。23:48:04 的第一次 live-mode attempt 在建立 UDP socket 時遇到 `Operation not permitted`，TX/RX 都是 0，故歸類為 zero-TX failure，而不是 RF experiment。

其後執行三個相同 PHY/RF 設定的 RX6 runs，每個 run 為 1 warm-up + 20 measured packets：

| Run | Measured delivery | CRC | Aggregate wrong bits | 結論 |
|---|---:|---:|---:|---|
| Repeat 1 | 20/20 | 19/20 | 3,475 / 430,080 | Strict FAIL |
| Repeat 2 | 20/20 | 17/20 | 24,360 / 430,080 | Strict FAIL |
| Repeat 3 | 20/20 | 18/20 | 14,107 / 430,080 | Strict FAIL |
| 合計 | 60/60 transport | 54/60 CRC | 41,942 / 1,290,240 | **NON_REPRODUCIBLE** |

失敗位置與 signature：

| Run / packet index | TB wrong bits | Dedicated CB audit |
|---|---:|---|
| Repeat 1 / P1 | 3,475 / 21,504 | CB0 exact、CB1 exact、CB2 3,500/7,200 wrong |
| Repeat 2 / P0 | 10,588 / 21,504 | 三個 CB 都近隨機 |
| Repeat 2 / P15 | 3,084 / 21,504 | CB0 exact、CB1 exact、CB2 3,107/7,200 wrong |
| Repeat 2 / P16 | 10,688 / 21,504 | 三個 CB 都近隨機 |
| Repeat 3 / P0 | 10,608 / 21,504 | 三個 CB 都近隨機 |
| Repeat 3 / P17 | 3,499 / 21,504 | CB0 exact、CB1 exact、CB2 3,528/7,200 wrong |

解讀：

- 錯誤不固定在相同 packet index，因此「每一輪固定同一個 packet 位置錯」沒有被觀測到。
- 但 CB2-only signature 在三個不同 runs 都出現，值得當成獨立 failure class。
- all-CB near-random signature 也在兩個 runs 出現。因此應先按 output signature 分層分析；兩類是否仍共享同一個上游 root cause，目前未定。
- transport 60/60 不等於 decode reproducible；本組結果是 54/60，不是 baseline。

### 4.3 2026-08-19：RX stage observability 與 same-packet side-info

這一天依序嘗試把 RX6 的 failure boundary 往前推：

1. `RX7.2x 20 packets`：20/20 host decode、BER 0、CRC pass。
2. `RX8 1 measured packet`：取得 123,792-byte time-domain export，產生 waveform、FFT、histogram 與 host-derived PSS correlation。
3. Operator-confirmed同一實體上電狀態的sequential A/B/A：`RX7.2x 20/20 → RX6 19/20 → RX7.2x 20/20`。
4. 對 RX6 同一 packet 同時要求 payload、CE、energy、CFO。
5. 完成兩個 RX6 side-info 20-packet blocks：第一 block 20/20，第二 block 19/20。

主要結果：

- RX8 capture 為 PSS/SSB-gated slot-aligned export，不是 free-running ADC recording。其 RMS 為 0.01636 FS、peak 0.0550 FS、mean power −35.73 dBFS，沒有 observed saturation。
- Host-only BW_HIGH PSS model audit 通過：240 kHz SCS、491.52→61.44 MS/s path、NID2=0 coefficient 與 timing window 均符合 model。這驗證 host model，不是 FPGA detector telemetry。
- 第一個 RX7.2x run 的 SNR* 約 19.37–20.42；A/B/A 的 A1 約 19.13–20.22，A2 約 10.66–20.53。SNR* 是 estimator-derived normalized metric，不是 calibrated RF SNR，不可單獨用來判斷 interference、ADC level 或 link budget。
- A/B/A 中，RX6 的 failing packet 是 index 12，2,988/21,504 wrong bits；兩側 RX7.2x runs 均 20/20。這支持 RX6-specific/downstream risk，但不是 simultaneous tap，不能排除 run-to-run state。
- 02:44 的第一次 side-info export contract attempt 收到完整 2,904-byte RX6 data-plane packet，但 metadata validation 失敗且缺 manifest，因此不能產生合法 decode claim。
- 修正 contract 後的 1-packet gate 為 1/1；這只證明 contract 可用，不是 baseline。
- Side-info block 1 為 20/20；block 2 為 19/20。一次 20/20 不能叫 reproducible。

可供人工檢視的主要圖檔包括：

- RX8 waveform／FFT／histogram：`analysis/rx8_visibility/Packet_0_raw_visibility.png`；
- RX8 PSS correlation：`analysis/rx8_visibility/Packet_0_pss_correlation.png`；
- RX7.2x 每 packet constellation/grid diagnostics：`analysis/split7_2x/diagnostic_plots/Packet_<index>_diagnostics.png`；
- RX6 same-packet CE/energy/CFO summary：`analysis/rx6_sideinfo/rx6_sideinfo_diagnostics.png`。

上述相對路徑位於各自的 `results/rx_observability_20260819/<run>/` 目錄。

Block 2 的 Packet 0 是最重要的 same-packet correlation：

- RX6：10,633/21,504 wrong bits，CRC fail；
- data plane：完整 2,904 bytes，沒有 truncation、socket overflow 或 NIC drop/error；
- exported CE median 約比 passing-packet median 低 28.70 dB；
- phase-corrected coherence 約 0.1225；
- exported noise-power metric 約為 passing median 的 68.63 倍；
- signal-power ratio 約 1.003；
- CFO 在 passing-packet 範圍內。

因此，對這一個 all-CB failure，earliest confirmed exported anomaly不晚於CE boundary。其來源仍可能是更早的OFDM/timing chain、CE computation本身或CE export integrity；不能由此指定CE algorithm為root cause，也不能外推到CB2-only failure。

### 4.4 2026-08-20：Vivado 環境、DirectRF reconstruction 與 pre-CE sidecar v1–v3

為了取得 CE 之前的 OFDM/DM-RS grid，安裝並驗證：

- Vivado 2022.2；
- Soft Decision FEC license；
- ZCU208／XCZU48DR synthesis/device entitlement；
- 從另一台 build PC 取回的 DirectRF build backup 與 Vitis workspace。

這一步揭露 repository default RFDC/BOOT 並不等於實驗正在使用的 custom DirectRF + PMUFW BOOT。歷史 known-good BOOT 可由 recovered FSBL、PMUFW、bitstream 與 FreeRTOS application byte-identically 重建：

- size：35,106,504 bytes；
- SHA-256：`0da7ec420dbfca589da2d805291a90c3e810484370ade65ecd96015a1112793c`。

pre-CE sidecar 工程版本：

| 版本 | BOOT SHA-256 | Board/no-TX 結果 | 唯一 live result | 能支持的判斷 |
|---|---|---|---|---|
| v1 | `7b9a580a…f8f99` | UART application-ready；RFDC mixer readback expected `3/5/5`、observed `F/F/F`，立即停止，TX=0 | 無 | candidate 使用了錯誤 RFDC basis；不能進行 RF。 |
| v2 | `7460a832…a2734` | DirectRF RFDC + 28 PL readbacks pass | RX6 2,904/2,904 B；metadata 0/104,432 B；舊 cleanup 刪除 raw，無 decode | 找到 R0[9] write-gate sequencing bug；只解釋 sidecar empty FIFO。 |
| v3 | `3f4e7cb3…b1822` | application-ready；no-TX readbacks pass | RX6 2,904 B preserved；2,362/21,504 wrong、CRC fail；metadata 0/104,432 B | 排除 payload cleanup 與 v2 gate 為 sidecar 的完整解釋；仍沒有 pre-CE data。 |

所有 candidate 在部署前都保留 known-good BOOT backup，且每次 live TX 前先做 boot-only／no-TX readback。這些安全程序成功避免了 v1 在錯誤 RFDC configuration 下發射。

但是從研究主目標看，v1–v3 沒有提供 pre-CE numerical data；它們主要是在修測量工具。

Vivado 的 route/WNS pass 只代表目前有 constraints 覆蓋的路徑達標，不是完整 timing sign-off。這些 builds仍有既有no-clock pins、unconstrained internal endpoints與methodology critical warnings；v3最終setup margin更接近0 ns。故不能以「implementation pass」推論整個設計已完整timing-qualified。

### 4.5 2026-08-21：v4、sidecar root cause、known-good comparator、code audit 與 handshake candidate

#### v4 status instrumentation

v4 加入只讀 STATUS0 counters，BOOT SHA-256 為 `3b3248a0…a6bd3`。Synthesis/implementation 完成，post-route WNS/TNS 為 0.008/0.000 ns；no-TX readback pass。

唯一 v4 live packet：

- RX6：完整 2,904 bytes；10,720/21,504 wrong；CRC fail；
- metadata：0/104,432 bytes；
- host 對 STATUS0 的 UDP reply timeout；
- UART 隨後顯示 `Address:B001500C Value:4003540884`，即 `0xEEA12F94`。

STATUS0 解碼顯示：pre-CE tap 呈現 12,180 beats 與一次 input TLAST；FIFO 有 output valid/read；packetizer 已進入 `SEND_PRE_CE`；但 output TLAST 與 metadata TLAST 都沒有出現。

真實 Xilinx `CHAN_FIFO_2` simulation 進一步顯示：

- exact 12,180-beat frame 可完整接受、輸出並保留 TLAST；
- continuous downstream ready 時，完整 drain 約 121.81 µs，遠短於 200 ms host timeout；
- 刻意停止 downstream ready 才會重現「已有 output transfer 但到不了 TLAST」。

最後由 UDP stack source audit 得到 sidecar 的 block-level root cause：

```text
pre-CE payload = 97,440 bytes
combined metadata = 104,432 bytes
UDP checksum payload FIFO = 16,384 effective bytes
fragmentation = disabled/commented out

FIFO 在 input TLAST 到達前先被填滿
→ downstream ready deasserts
→ packetizer 到不了 frame-end TLAST
→ shared TLAST-based arbiter 被占住
→ metadata 與後續 control UDP reply 都無法到 host
```

這是 **pre-CE observability sidecar transport root cause**。此design mechanism已足以解釋sidecar symptom，不需要假設physical board fault；但它不是全板健康證明，也不能被寫成RX6 CRC root cause。只加大FIFO也不是完整修正，因為104,432 bytes已超過單一UDP datagram的16-bit length capacity；若未來繼續此支線，必須做多datagram fragmentation與host reassembly。

#### Operator-attested known-good BOOT comparator

依operator當時的聲明，板子已切回歷史custom DirectRF known-good BOOT；其後no-TX RFDC/28-PL readback通過。該次active BOOT identity只有operator attestation，並非host對正在執行image的直接hash attestation。

唯一 live comparator packet：

- data plane：完整 2,904 bytes；
- generic TB analyzer：3,572/21,504 wrong，CRC fail；
- dedicated CB diff：CB0 exact、CB1 exact、CB2 3,599/7,200 wrong。

依當時的 operator BOOT assertion，此結果在沒有 pre-CE sidecar 的歷史 BOOT 上重現 CB2-only signature，是本日最直接連回原始 RX6 問題的證據。因沒有 runtime hash attestation，較嚴格的寫法是「支持」，而不是 cryptographically proves；它也仍只是一個 diagnostic packet。

#### Host decoder與 C/C++ audit

Host-only historical gate 對一份 2026-07-18 known-good RX6 capture 做完整重解碼：

- capture size 2,904 bytes；
- 3 個 code-block CRC 全部 pass；
- transport-block CRC pass；
- 21,504 canonical bits 與 2,688 decoded bytes exact match。

這反駁「MATLAB bit order 或 reference selection 對所有 packet 都錯」這種 universal explanation。不過 `analyze_runner_split6.m` 目前沒有保存 `nrCodeBlockDesegmentLDPC` 的第二個輸出，因此只報 TB CRC/BER，缺少 canonical CB-level pass/fail。`p0_decode_rx6_batch.m` 才同時保留 CB CRC 與 TB CRC。未來 strict analyzer 必須統一這個 contract。

C/C++ audit 另發現：歷史 C=3 LDPC config 以長度 3 的 `Em1`／`nZeros` vector，packer 卻無條件讀取 slot 3–5；ASan 確認 heap-buffer-overflow。修補後改成固定六 slots 並將 unused slots 歸零。這是真實 code defect／configuration provenance risk，但因相關 live runs 沒有保存 LDPC register readback，不能宣稱它已造成某一個 RF packet error。

#### LDPC handshake discriminator

最後建立一個不含pre-CE sidecar的LDPC atomic-fork candidate，加入accepted/stalled counters。這是會改變handshake behavior的repair，不是純被動instrumentation。BOOT SHA-256為`fb567e0c…a5701`；simulation、synthesis、route、boot-only與no-TX readback均通過。

唯一 live packet：

- RX6 2,904 bytes complete；
- atomic-fork input accepted 64-bit beats = 363，符合預期；
- stalled cycles = 0；
- 10,714/21,504 wrong，CRC fail；
- CB0、CB1、CB2 均約 0.5 hard BER。

因此只能排除「這個candidate、這一個packet在counter所涵蓋的atomic-fork input介面發生short output或observed downstream stall」。Comparator runner為`a84ae375…`，candidate runner為`5f639540…`，而且RTL handshake與host LDPC packing code均改變；原本CB2-only signature也沒有重現。這不是clean one-variable A/B，不能證明原RX6 failure是handshake問題，也不能把boundary推到某個更早block。

使用者在此停止後續 live TX，要求回到 known-good 與原始設計思考。

---

## 5. 完整 live RF ledger

下表是本期間所有可找到的 live events。所有時間為 Asia/Taipei；legacy path 名稱只保留在 evidence locator，不作為報告敘事名稱。

| 日期時間 | RX surface / purpose | TX / measured RX | Packet outcome | Evidence status |
|---|---|---:|---|---|
| 8/18 23:48:20 | RX6 diagnostic repeat 1 | 21 / 20 | CRC 19/20 | 完整 repo manifest/raw/analysis |
| 8/18 23:49:46 | RX6 diagnostic repeat 2 | 21 / 20 | CRC 17/20 | 完整 repo manifest/raw/analysis |
| 8/18 23:50:07 | RX6 diagnostic repeat 3 | 21 / 20 | CRC 18/20 | 完整 repo manifest/raw/analysis |
| 8/19 00:24:01 | RX7.2x grid visibility | 21 / 20 | Host decode 20/20、BER 0 | 完整 repo evidence；diagnostic only |
| 8/19 00:50:41 | RX8 time-domain visibility | 2 / 1 | 123,792-byte I/Q export | 完整 repo evidence；diagnostic only |
| 8/19 02:12:09 | A/B/A：RX7.2x A1 | 21 / 20 | 20/20 | Sequential diagnostic |
| 8/19 02:13:42 | A/B/A：RX6 B | 21 / 20 | 19/20；P12 fail | Sequential diagnostic |
| 8/19 02:14:23 | A/B/A：RX7.2x A2 | 21 / 20 | 20/20 | Sequential diagnostic |
| 8/19 02:44:00 | RX6 + CE/energy/CFO first contract | exact total TX 未由 manifest 證實 | RX6 data plane 2,904 B complete；metadata gate fail | 缺 manifest/raw，限制使用 |
| 8/19 02:51:25 | Corrected side-info 1-packet gate | 2 / 1 | 1/1、BER 0 | Gate only，不是 baseline |
| 8/19 02:53:42 | RX6 same-packet side-info block 1 | 21 / 20 | 20/20 | 單一 block，不是 baseline |
| 8/19 03:09:59 | RX6 same-packet side-info block 2 | 21 / 20 | 19/20；P0 CE correlated fail | 完整 repo evidence |
| 8/20 19:53:04 | pre-CE v2 single packet | 1 / 1 data plane | RX6 complete；metadata 0；raw 被 cleanup 刪除 | forensic-only，只有事後重建manifest；不得宣稱decode |
| 8/20 21:53:05 | pre-CE v3 single packet | 1 / 1 | CRC fail；metadata 0 | `/tmp` partial manifest（metadata failure） |
| 8/21 01:23:39 | pre-CE v4 status packet | 1 / 1 | CRC fail；metadata 0；UART status recovered | `/tmp` partial manifest（metadata failure） |
| 8/21 03:14:42 | operator-attested known-good BOOT comparator | 1 / 1 | CRC fail；CB0/1 exact、CB2 corrupt | `/tmp` evidence；無 runtime hash attestation |
| 8/21 06:36:25 | LDPC handshake candidate | 1 / 1 | CRC fail；363個64-bit beats accepted、0 stalled、all-CB corrupt | `/tmp` evidence |

總計 17 個 live events。8/18 23:48:04 的 socket failure 因 `transmitted_waveforms=0`，未列入 live ledger。

---

## 6. Dry-run、no-TX、build 與 simulation ledger

### 6.1 2026-08-18

- 四個 host dry/provenance checks：23:03:41、23:04:56、23:05:21、23:43:37；全部 TX=0。
- 23:48:04 live-mode attempt：UDP socket creation permission failure，TX=0，未執行 RFDC/PL readback。

### 6.2 2026-08-19

- RX7.2x、RX8、A/B/A 各先做 dry-run／host check。
- RX7.2x no-TX preflight 第一次因 socket permission 失敗；以允許本機 socket 的環境重跑後 pass。
- RX8 與 A/B/A no-TX preflights pass。
- 所有上述 preflight 均為 `transmitted_waveforms=0`。
- 對已保存資料執行 RX7.2x analyzer、RX8 waveform/FFT/histogram/PSS analysis、RX6 side-info analysis與 CB correlation；這些都不是額外 RF transmission。

### 6.3 2026-08-20

- 安裝、授權與驗證 Vivado 2022.2、SD-FEC、XCZU48DR device flow。
- 稽核並解包兩份 DirectRF/Vitis backup，確認 custom PMUFW/RFDC provenance。
- 執行 v1、v2、v3 synthesis/implementation/BOOT packaging。
- v1 no-TX RFDC mismatch fail-stop；v2、v3 no-TX RFDC/PL readbacks pass。
- host-only pre-CE contract tests與 runner regressions pass；build/simulation 本身不是 RF experiment。

### 6.4 2026-08-21

- v4 no-TX preflight pass。
- 使用實際 `CHAN_FIFO_2` Xilinx IP 做 exact-frame、early snapshot、downstream stall與 deliberately-unaccepted-input-last simulations。
- known-good rollback no-TX preflight pass。
- 執行 historical MATLAB decode gate與 code-block audits。
- 執行 C=3 LDPC packer ASan audit，確認越界風險；修補後 host tests pass。
- LDPC handshake candidate 完成 simulation、synthesis、implementation、BOOT packaging與 no-TX preflight。

---

## 7. 假說與目前證據狀態

| 假說 | 狀態 | 依據與限制 |
|---|---|---|
| Host UDP short receive／truncation 是已觀測 RX6 failure 的原因 | `contradicts`（限新 instrumentation packets） | 多個 failing packets 都是完整 2,904 B，無 truncation、socket overflow、NIC drop/error；不能外推到未保存 transport sidecar 的歷史 runs。 |
| MATLAB reference 或 bit order 全面錯誤 | `contradicts` 作為 universal cause | Historical known-good raw 可由 dedicated decoder 得到 CB/TB CRC 全 pass且 canonical bits/bytes exact；同一 analyzer chain 也有大量 zero-error packets。 |
| Generic MATLAB analyzer 已足以做 strict CB-level gate | `contradicts` | 它沒有保存 code-block desegmentation CRC outputs；需以 dedicated decoder 或修正版補齊。 |
| 所有原始 failures 都具有相同 output signature | `contradicts` | 已觀察 CB2-only 與 all-CB near-random 兩種 phenotype。 |
| 兩種 output signatures 是否共享同一個 upstream mechanism | `undetermined` | 不同 phenotype不排除共同上游原因；目前沒有足夠same-packet stage evidence。 |
| CE 或更早 stage 對 all-CB failure 有異常 | `supports` | 8/19 block2 P0 的 same-packet CE amplitude/coherence/noise metrics 明顯偏離 passing packets。只適用該 failure class/packet。 |
| LDPC downstream fork backpressure 是 CB2-only root cause | `undetermined`，目前單包不支持 | Candidate packet有363個accepted 64-bit beats、0 stalled，但signature變成all-CB；因implementation/config已改變，不能作乾淨A/B。 |
| C=3 LDPC host packing defect造成 live CRC error | `undetermined` | ASan 已證明越界 defect，但缺失敗 runs 的 actual register readback，無法建立 live causal chain。 |
| 2.4 GHz 外部 Wi-Fi／Bluetooth 干擾是主因 | `undetermined` | Conducted cable/20 dB path會降低但不保證完全消除耦合；一個 failing CE 的 DC-centered collapse不符合最簡單的寬頻外部干擾圖像。沒有做只改 external-radio 狀態的受控對照。 |
| pre-CE sidecar 的 metadata timeout 是 CHAN_FIFO_2 吞 TLAST | `contradicts` | 實際 IP simulation exact 12,180 beats完整保留 TLAST。 |
| pre-CE sidecar timeout 是 oversized unfragmented UDP/checksum FIFO deadlock | `confirmed`，僅限 sidecar | Source + STATUS0 + actual-IP simulation 建立完整 block-level mechanism。 |
| 板卡硬體故障 | `undetermined / not supported` | 目前沒有足以宣稱物理硬體損壞的證據；RFDC/PL readbacks與大量 passing packets反而不支持簡單永久故障。 |

---

## 8. 我們確實縮小了什麼，仍缺什麼

### 8.1 已縮小

1. **Transport boundary**：對有完整 sidecar 的 failing packets，host short receive、truncation與 NIC drop已不再是優先假說。
2. **Failure taxonomy**：錯誤可分成 CB2-only 與 all-CB兩類，不再只看 aggregate BER。
3. **All-CB earliest visible boundary**：至少一例在 CE export已異常，故不需只盯著最後 CRC。
4. **Operator-attested comparator**：依當時BOOT assertion，不含pre-CE modification的image仍可出現CB2-only failure；沒有runtime cryptographic attestation。
5. **Measurement-tool failure**：sidecar metadata path的 deadlock已定位，避免誤把工具沒有資料解讀成 OFDM block沒有輸出。

### 8.2 尚未縮小到可宣稱 root cause

1. CB2-only corruption最早在哪一個 FPGA block開始，仍沒有 same-packet upstream tap。
2. All-CB failure的 CE異常究竟起於 synchronization/timing、OFDM handoff、CE calculation、RF path或 run state，仍未區分。
3. 兩種 failure signature是否共享一個上游 trigger，或是兩個獨立問題，未知。
4. 目前沒有 exact 4.9 GHz conducted evidence可判斷 frequency dependence。
5. 目前 repo/worktree與 executable並未形成可由第三方一鍵重建的 frozen snapshot。

---

## 9. 對除錯流程的檢討

本期間最大的流程問題，不是「完全沒有找到任何東西」，而是研究問題與測量工具問題混在一起：

1. 原始目標是解釋 RX6 CRC failure。
2. 為了取得 pre-CE evidence，開始修改 FPGA sidecar。
3. Sidecar v1–v4 本身連續出現 RFDC basis、trigger sequencing、payload cleanup與 oversized UDP frame問題。
4. 每個修補都需要 synthesis、implementation、BOOT packaging、SD replacement、boot/no-TX validation與另一次 live authorization。
5. 最後雖定位 sidecar transport，但仍未取得 pre-CE numerical grid。

這代表工具開發缺少清楚的 stop rule。未來只要一個 instrumentation change沒有在預先約定的工作量內交付原研究問題所需資料，就應先停下來重新評估，而不是自動進入下一版 BOOT。

另外還有四個流程風險：

- 多項關鍵 8/20–8/21 evidence 只在 `/tmp`，不是 durable archive；
- runner、host library、FPGA Tcl與部分 headers仍有未提交修改，不能把「目前工作樹」稱為 frozen known-good source；
- 單一 diagnostic packet太容易改變 failure signature，無法建立 reproducibility；
- 修改 bitstream與host configuration code後再比較結果，會混入多個變因。

---

## 10. 2026-08-21 結束時的系統狀態

### 10.1 SD／BOOT

- 歷史 known-good custom DirectRF + PMUFW BOOT：
  `0da7ec420dbfca589da2d805291a90c3e810484370ade65ecd96015a1112793c`。
- 本次session的terminal operation record顯示：在handshake run之後，SD active `BOOT.bin`已用保留的known-good檔替換，並完成host-side hash readback、byte comparison、sync與unmount。
- 這次final restore沒有另寫獨立restore manifest或durable hash inventory；因此最後一份durable candidate manifest仍會把當時的active image列為`fb567e0c…`。對外部review而言，SD目前狀態應標成`SESSION-ATTESTED RESTORE / PENDING INDEPENDENT RECHECK`，而不是把兩個不同時間點的紀錄混讀。
- Final restore之後尚未再次把板子開機並做application-ready／no-TX register readback。因此presently booted image為`UNKNOWN`；下一次板子上電時仍需先完成boot-only/no-TX gate，且不能把host-side SD hash寫成runtime attestation。
- 本文的`known-good`只表示該archived DirectRF BOOT具有已核對的artifact provenance與歷史成功證據，不表示它是已通過目前strict gate的baseline，也不保證每個packet正確。

### 10.2 Source tree／executable

- Repo source中的pre-CE與LDPC handshake diagnostic主要功能性delta已回復/停止繼續開發，candidate artifacts保留於`/tmp`；這句只描述source tree，不代表目前板上正在執行哪一個image。
- 目前 git worktree仍有大量既有與本期間變更，並非 clean/frozen tree。
- `fpga/HELIX.tcl`仍保留 custom DirectRF RFDC/single active ADC/DAC path，相對 repository HEAD不是零差異。
- Host LDPC six-slot packing修補與相關 tests仍在工作樹。
- 目前 `build/experiment_runner` SHA-256 為 `5f639540d954fa2186367fcd3f6c3ac9ca65c2f53047a6b970d286080bd27d9e`，不是早期 historical runner identity。
- 恢復 source不等於已重新產生一個可宣稱 known-good的新 bitstream；本報告沒有執行任何新的 synthesis、BOOT build或 live experiment。

因此下一次實驗前需要做一份「runtime artifact freeze」，不能只說「看起來回到原版」。

---

## 11. 4.9／4.95 GHz 的合理位置

把 4.9 GHz 納入後續 conducted research 是合理的，因為它可以作為 frequency-dependent contrast，並避開實驗室2.4 GHz Wi-Fi/router最強的共頻環境。但目前不能直接推論它一定會解決問題：

- conducted path大幅隔離外界，但 cable、connector、board與未屏蔽區域仍可能受耦合；2.4 GHz interference並非不可能；
- 現有證據沒有建立「外部2.4 GHz干擾 → CE或CB2 corruption」的完整因果鏈；
- 本報告區間沒有任何4.9／4.95 GHz live conducted run；
- 歷史4.95 GHz evidence是 OTA/observability gap，沒有可直接比較的 usable raw payload；
- 既有2.4 reference使用 BW_HIGH，而已知 high-band setup多為 BW_LOW。若同時改 frequency、BW/SCS、RFDC path與NCO，就不能知道是哪一個變因造成差異。

若由教授同意把4.9 GHz列為下一階段，一個較乾淨的 bridge是：

```text
Frozen 2.4 GHz / BW_HIGH reference
→ 只改 BW：2.4 GHz / BW_LOW
→ 再只改 center/path：4.9 GHz / BW_LOW
```

每一步都必須使用同一 input pattern、modulation、code rate、packet policy、analyzer contract與不可覆寫結果目錄。這是未來提案，不是已完成的實驗。

---

## 12. 建議提供教授／外部 GPT 討論的三條路

### 路線 A：先凍結 software authority，再回到 RX6 reproducibility（建議優先）

先完全 host-only：

1. 定義唯一 canonical RX6 decoder，同時保存三個 CB CRC、TB CRC、BER與bit diff；
2. 用 historical pass、8/18 CB2-only、8/18 all-CB與8/21 known-good comparator建立 regression corpus；
3. 固定 six-slot LDPC register packing並加入 expected-register unit test；
4. 對 runner、waveform、MAT、BOOT與實驗設定產生一份 frozen manifest；
5. 在沒有新 RTL的前提下，再設計3×20 test。

優點是直接降低「decoder/host config本身有錯」的不確定性，且不需要立即燒新 BOOT。限制是仍無法直接看到 FPGA內部最早 divergence。

### 路線 B：把4.9 GHz當成受控 frequency contrast

先做 host-only 4.9 path、RFDC/NCO/Nyquist、port與ADC safety review，再按上一節的2.4 HIGH→2.4 LOW→4.9 LOW bridge執行。這能回答「failure是否強烈依賴2.4 GHz頻段」，但不能取代 root-cause工作，也不能一次改多個變因。

### 路線 C：日後再完成 pre-CE observability

只有在教授認為 pre-CE tap是不可替代證據時才繼續。必須先離線完成：

- metadata fragmentation；
- 每個 datagram獨立TLAST、fragment index、total fragments、packet identity與CRC；
- host reassembly與loss/duplicate tests；
- simulation中覆蓋最大frame、backpressure與control-reply共存；
- 明確 stop rule。

完成上述 gate前不再部署新 BOOT。即使 sidecar成功，它仍只是定位工具，不保證立刻得到 RX6 root cause。

### 建議請教授直接回答的問題

1. 是否接受「先凍結 decoder/runner/LDPC config，再做任何 RF」為最高優先？
2. 是否把 CB2-only 與 all-CB failure分成兩個獨立 work package？
3. 是否批准4.9 GHz作為 controlled contrast，而非新 baseline宣告？
4. pre-CE sidecar是否值得完成 fragmentation，或應暫停以控制研究時間？
5. 對下一個 diagnostic gate，希望採用多少 runs/packets與何種 stop rule？

---

## 13. 主要 evidence locator

以下 internal directory names僅供 traceability；外部報告不使用 P0/P01/P06等代號描述研究意義。

### 13.1 Repository-resident evidence

- Project pivot：`docs/CODEX_HELIX_CONDUCTED_REPRODUCIBILITY_PIVOT_20260806.md`
- RX observability matrix：`docs/RX_OBSERVABILITY_MATRIX.md`
- 8/18 zero-TX socket failure：`results/phase1_2_conducted_joint_sweep_20260718/20260818_234804_phase1_2_joint-sweep_p01_QPSK-n145-r490-TX7_2x_full_rep1_rf2400_rxSPLIT6_txSPLIT7_2x/`
- 8/18 three RX6 repeats：
  - `results/phase1_2_conducted_joint_sweep_20260718/20260818_234820_phase1_2_joint-sweep_p01_QPSK-n145-r490-TX7_2x_full_rep1_rf2400_rxSPLIT6_txSPLIT7_2x/`
  - `results/phase1_2_conducted_joint_sweep_20260718/20260818_234946_phase1_2_joint-sweep_p01_QPSK-n145-r490-TX7_2x_full_rep2_rf2400_rxSPLIT6_txSPLIT7_2x/`
  - `results/phase1_2_conducted_joint_sweep_20260718/20260818_235007_phase1_2_joint-sweep_p01_QPSK-n145-r490-TX7_2x_full_rep3_rf2400_rxSPLIT6_txSPLIT7_2x/`
- 8/19 RX7.2x/RX8/A-B-A/side-info：`results/rx_observability_20260819/`
- BW_HIGH host PSS audit：`results/host_validation_20260819/bw_high_ssb_pss_chain_audit_1/`
- Historical known-good capture：`matlab/RX_data/20260718_conducted_2p4_nre145_20db_control/SPLIT6/Packet_0.bin`
- Canonical TX reference：`matlab/TX_data/QPSK/N_RE_145_RATE_490/slotFR2_CH1_NRE145.mat`

### 13.2 Ephemeral `/tmp` evidence requiring archival

- pre-CE v1 manifest：`/tmp/helix_boot_candidate_20260820/candidate_manifest.json`
- pre-CE v2 manifest/live：`/tmp/helix_directrf_prece_candidate_v2_20260820/`、`/tmp/helix_directrf_prece_v2_live_20260820/`
- pre-CE v3 manifest/live：`/tmp/helix_directrf_prece_candidate_v3_20260820/`、`/tmp/helix_directrf_prece_v3_live_20260820/`
- pre-CE v4 build/live：`/tmp/helix_directrf_prece_status_v4_impl_evidence_20260820/`、`/tmp/helix_directrf_prece_v4_live_20260821/`
- Actual FIFO simulation：`/tmp/helix_chan_fifo2_sim_20260821/`
- Historical CB signature audit：`/tmp/helix_20260818_rx6_cb_pattern_audit/`
- Historical decoder gate：`/tmp/helix_code_audit_historical_gate_20260821.json`
- Known-good comparator：`/tmp/helix_known_good_rx6_discriminator_live_20260821/`
- LDPC handshake candidate/live：`/tmp/helix_ldpc_discriminator_candidate_20260821/`、`/tmp/helix_rx6_handshake_discriminator_live_20260821/`

### 13.3 Dry-run／no-TX locator

- 8/18 dry/provenance roots：`/tmp/helix_g3_dryrun/`、`/tmp/helix_g3_dryrun_current/`、`/tmp/helix_g3_dryrun_current_pinned/`、`/tmp/helix_auto_provenance_test/`
- 8/19 RX7.2x dry/preflight：`/tmp/helix_rx7_2x_stage_test_plan/`、`/tmp/helix_rx7_2x_stage_preflight/`、`/tmp/helix_rx7_2x_stage_preflight_escalated/`
- 8/19 RX8 dry/preflight：`/tmp/helix_rx8_stage_preflight_plan/`、`/tmp/helix_rx8_stage_preflight/`
- 8/19 A/B/A host/preflight：`/tmp/helix_same_power_aba_hostcheck/`、`/tmp/helix_same_power_aba_preflight/`
- 8/20 pre-CE dry/v1 no-TX：`/tmp/helix_pre_ce_dryrun_20260820_cp2dME/`、`/tmp/helix_prece_smoke_dryrun_20260820/`、`/tmp/helix_prece_smoke_preflight_20260820/`
- 8/20 v2/v3 no-TX：`/tmp/helix_directrf_prece_v2_preflight_20260820/`、`/tmp/helix_directrf_prece_v3_preflight_20260820/`
- 8/21 v4/known-good/handshake no-TX：`/tmp/helix_directrf_prece_v4_preflight_20260821/`、`/tmp/helix_known_good_rollback_preflight_20260821/`、`/tmp/helix_rx6_handshake_discriminator_preflight_20260821/`

### 13.4 Provenance limitations

- 8/20–8/21 多數 candidate/build/live evidence 仍位於 `/tmp`，可能因重開機或清理而消失；正式交付前應做 hash inventory與durable archival。
- Live manifest中的 BOOT hash多半是人工輸入／先前SD readback的provenance，不是對正在執行BOOT的硬體remote attestation。
- 8/19全部live manifests的BOOT hash為空；另外operator的continuous-power recollection與manifest的`fresh_boot_confirmed`／auto boot IDs衝突，physical boot-session identity應列為未定。
- 20 dB衰減、接線與port identity是operator confirmation，不是軟體量測。
- RFDC/PL readback只證明register value，不證明analog output level、實際cable或ADC input power。
- RX6、RX7.2x、RX8是sequential runs，不是same-packet simultaneous taps。
- 8/19 02:44 result缺manifest，證據層級低於其他runs。
- 8/18 code-block taxonomy依賴`/tmp/helix_20260818_rx6_cb_pattern_audit/*.json`；數字可回指raw與reference，但JSON未pin analyzer script SHA與MATLAB版本，因此analyzer provenance不完整。
- Vivado route/timing結果只涵蓋目前有constraints的路徑；既有no-clock、unconstrained endpoints與methodology warnings仍未關閉，不是完整sign-off。

---

## 14. 截至本報告的正式狀態

- 2.4 GHz conducted RX6：`NON_REPRODUCIBLE`。
- 原始 RX6 CRC root cause：`UNDETERMINED`。
- Earliest confirmed exported anomaly：依failure class而異；一個all-CB packet不晚於CE boundary已異常，但來源可能含CE export integrity；CB2-only class仍缺上游same-packet boundary。
- pre-CE observability sidecar：transport root cause已確認，但numerical grid尚未取得。
- 4.9 GHz conducted：尚未在本報告期間執行。
- 5.25 GHz：歷史資料保留；一次成功不能稱為baseline。
- Attenuation sweep：本報告期間未執行；所有live path均為固定20 dB人工確認值。
- 下一個 live RF：尚未授權，也不應由本報告自動觸發。

STOP BEFORE LIVE RF TRANSMISSION
