# R1 離線稽核：runner、LDPC packing 與 BOOT provenance

> 日期：2026-09-01  
> 範圍：只分析既有檔案與 R1 capture；沒有修改板上狀態，也沒有觸發 RF transmission。

## 1. 這份稽核要回答的問題

R1 原本的目的，是以 2026-08-18 的 2.4 GHz conducted RX6 參數做一次受控 repeat，判斷原始 CRC failure 是否仍存在。這份文件區分三件容易混在一起的事：

1. **RF/PHY runtime contract 是否相同；**
2. **host runner executable／LDPC register packing 是否相同；**
3. **實際板上 BOOT 是否可被證明相同。**

只有三者都成立，才可以稱為嚴格的 historical reproduction。

## 2. R1 的已知結果

R1 result directory：

`results/operator_campaigns/20260901/R01_2p4_rx6_exact_20260818_runtime_repeat/20260901_221553_R01_2p4_rx6_exact_20260818_runtime_repeat_R1_live_review_only_rf2400_rxSPLIT6_txSPLIT7_2x`

| 項目 | R1 觀察值 |
|---|---:|
| hardware waveform sends | 21（1 warm-up + 20 measured） |
| complete RX packets | 20 / 20 |
| CRC pass | 11 / 20 |
| CRC fail | 9 / 20 |
| aggregate BER | 11,546 / 430,080 = 2.6846% |
| truncated / desynchronized packet | 0 / 0 |
| socket overflow / NIC drops | 0 / 0 |

這表示 R1 的問題不是 host short receive：每個 packet 都是單一、完整的 2,904-byte UDP datagram。

對照 R1 與 2026-08-18 rep2/rep3 的 raw RX6 bytes：

- 11 個 R1 正常封包都具有同一個 SHA-256：`f30f82d7…0ef11877`，且與歷史正常封包完全相同。
- R1 的 packet 0 約為 0.498 BER，三個 decoder-defined `K=7744` sections 都受損；8/18 rep2、rep3 的 packet 0 亦是同類 all-section startup failure。
- R1 其餘八個失敗封包主要集中在第三個 decoder-defined section；8/18 rep2 packet 15 與 rep3 packet 17 也呈現相同 third-section-only 類型。

這些 sections 是 MATLAB 依 `C=3, K=7744` 對 RX6 export 的 reshape，不可直接命名為某個 FPGA lane、FIFO 或 LDPC internal code block。

## 3. 歷史與 R1 runtime contract

比較基準：

- 歷史 manifest：`results/phase1_2_conducted_joint_sweep_20260718/20260818_234946_phase1_2_joint-sweep_p01_QPSK-n145-r490-TX7_2x_full_rep2_rf2400_rxSPLIT6_txSPLIT7_2x/manifest.json`
- R1 manifest：上述 R1 result directory 的 `manifest.json`

| 面向 | 歷史 rep2 | R1 | 判定 |
|---|---|---|---|
| RF path / profile | 2.4 GHz, MFB, conducted 20 dB | 相同 operator-attested path/profile | runtime-equivalent |
| PHY | RX6 / TX7.2x, QPSK, n_re 145, 490/1024, BW_HIGH | 相同 | runtime-equivalent |
| transport | expected 2904 B, UDP MSS/IFG、TX IFS | 相同解析值 | runtime-equivalent |
| generic order | `direct_loopback_order=false` | `false` | runtime-equivalent |
| warm-up / measured packets | 1 / 20 | 1 / 20 | runtime-equivalent |
| RFDC programming | 1 pass, 10 ms per stage | 1 pass, 10 ms per stage | runtime-equivalent |
| settle / prearm / rearm / metadata | SSB 0 ms、initial RX 0 us、無 prearm/rearm/metadata | 同一實際路徑 | runtime-equivalent |
| selected SSB/TX/MAT/post-decoder artifacts | archived hash set | byte-identical selected artifacts | equivalent |
| host runner executable SHA | `e2fa5869…eac2ad` | `5f295092…af5e5b` | **not binary-identical** |
| waveform catalog SHA | historical catalog | current catalog differs，但 selected artifacts 相同 | provenance differs, selected waveform equal |
| result name | historical full repetition name | `live_review_only` label | label-only issue；不改變 RF arguments |

R1 的 current generic runner path 與 archived source checkpoint 的主序列相符：configure platform → load SSB → warm-up TX → enable RX → each measured TX followed by receive。R1 沒有啟用 pre-CE、metadata、prearm 或 sidecar readback。

## 4. LDPC C=3 packing 修補

這個 profile 的 LDPC configuration 為：`C=3`、`K=7744`、`F=544`。

| 項目 | 歷史 checkpoint (`0e86900`) | 目前程式 | 意義 |
|---|---|---|---|
| `Em1` / `nZeros` storage | `std::vector`，只填 `i < C` 的三項 | zero-initialized `std::array<uint16_t, 6>` | 現在明確建立 RTL 所有六個 fields |
| register packing | 直接讀取 index `0..5` | `pack_LDPC_register_words()` 固定 pack 6 fields | 歷史 C=3 會讀 `3..5`，是 out-of-bounds UB |
| C=3 test | 無 canonical word check | `ldpc_configuration_tests` assert 11 words | 可重現、可檢查 |

目前 canonical 11-word image 是：

```text
71CE3994 0000038E 01ADE000 E00031E0 430001AD 54008001
8FD7821F 0003F47E BBA00000 582D4001 012E0029
```

程式證據：

- 舊版：`git show 0e86900:include/ldpc_configuration.h` 與 `git show 0e86900:lib/radio_control.cpp`；後者在 `set_rx_ldcp_param()` 無條件讀 `Em1[3..5]` 與 `nZeros[3..5]`。
- 修補：`include/ldpc_configuration.h:49-83`、`lib/radio_control.cpp:217-223`、`lib/ldpc_configuration.cpp:551-573`。
- 測試：`tests/ldpc_configuration_tests.cpp:8-33`。

### 不能過度宣稱的地方

RTL mapping 顯示上述未定義的舊值會落到未使用的 C3–C5 fields；對 C=3，`Cm1=2` 只啟用 C0–C2。因此這是**真實 host undefined behavior 和 binary non-equivalence**，但目前沒有證據證明它污染有效 C0–C2 或就是 CRC root cause。它應列為 candidate risk，不可列為已證實根因。

## 5. BOOT provenance 更正

R1 manifest 帶有 `0da7ec…2793c`，但其欄位明確標記為：

```text
operator assertion; host cannot hash the active SD-card image
```

而 R1 launcher 在 `experiments/campaigns/20260901/R01_2p4_rx6_exact_20260818_runtime_repeat.sh:23,119` 將這個 archived known-good hash 寫進 command；它沒有 mount SD、readback 或 hash active `BOOT.bin` 的能力。

更關鍵的是，R1 之前最後一份有明確 deployment/live record 的 **operator-attested** image 是 atomic-fork candidate：

```text
224b0e86aeb00867edbbeb028ebc571d53c133f1a4c10659933a40a97ae63df9
```

在該 record 與 R1 之間，workspace 沒有找到可核對的 SD restore receipt。這不證明 R1 一定使用 atomic candidate，但代表 R1 的 actual BOOT identity 必須標為：

```text
UNKNOWN — last documented SD/board attestation was atomic-fork candidate 224b…e63df9.
```

因此先前「R1 是 known-good-BOOT control」的說法應撤回。更正後的嚴格分類是：

> **R1 是 2.4 GHz runtime-order RX6 repeat，actual BOOT identity unverified；不是 hardware-identical historical reproduction。**

這個限制不推翻 R1 的完整 UDP / codeword-section error evidence；它限制的是把 R1 與 8/18 差異歸因於 runner、RF 或 BOOT 的能力。

## 6. 已縮小與未縮小的範圍

### 已縮小

1. R1 CRC failure 不是 UDP truncated packet、socket overflow 或 NIC drop。
2. MATLAB 不是對所有 RX6 payload 固定解出錯：同一 canonical raw hash 可正常解碼，而且與歷史正常 raw 相同。
3. failure 有兩個反覆出現的型態：startup all-section 與 later third-section-biased corruption。

### 尚未能定位

1. 不可僅由 third decoder section 斷言為 FPGA 的某個 FIFO / TLAST / AXIS lane。
2. R1 不能排除 BOOT candidate 差異，亦不能作為歷史 BOOT 的嚴格 A/B。
3. LDPC packing UB 是 host-side risk；尚未證實它造成有效 C0–C2 decoding failure。

## 7. R2/R3 的凍結規則（尚未執行）

R2/R3 只能在另行明確授權後開始，且在開始前：

1. 不改 RTL、不 synthesis、不部署新 BOOT、不改 runner executable、waveform、MATLAB decoder 或 R01 PHY/runtime arguments。
2. 保留同一實體上電狀態；不把 fresh boot 或 boot-session ID 當作重複實驗的強制變數。
3. 每次開始前清理／確認沒有先前 UDP packet，使用唯一、不可覆寫的 result directory。
4. 結果必須同時紀錄 packet delivery、CRC/BER、raw SHA、三個 decoder-defined section 的 bit difference、RFDC/PL readback。
5. 若目的是 strict **BOOT-controlled** historical comparison，必須在 SD 插入前對 active `BOOT.bin` 做 host-side hash readback，留下 durable receipt；board runtime 無法自行 cryptographically attest boot image。

在 R2/R3 前，唯一可接受的離線修正是 evidence/provenance 修正；不得以解讀 R1 為理由再修改 RTL 或 BOOT。

## 8. 本次離線驗證

下列測試皆在 host-only 狀態完成，沒有連線 RFSoC、沒有 waveform load、沒有 RF transmission：

```text
ctest --test-dir build --output-on-failure \
  -R '^(ldpc_configuration_tests|operator_campaign_r01_tests)$'

2 / 2 passed
```

- `ldpc_configuration_tests`：驗證本 profile 的 `C=3`、unused C3–C5 slots 為零，及 canonical 11-word register image。
- `operator_campaign_r01_tests`：驗證 frozen R01 profile、拒絕未授權 live command、dry-run 不會接觸硬體。

`live_review_only` 是 R1 result-name 的 provenance bug，不是 review-only execution：R1 實際傳了 21 個 waveform 並收到了 20 個 packet。該 R1 directory 維持 immutable；在使用 R2/R3 前應只修正 launcher 的 future result label，不能改變任何 RF/PHY/runtime argument。
