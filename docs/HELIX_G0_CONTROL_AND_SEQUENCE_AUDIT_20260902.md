# HELIX G0 控制鏈與初始化順序稽核結論

> 日期：2026-09-02  
> 狀態：`OFFLINE AUDIT COMPLETE — NO LIVE RF / NO BOOT CHANGE`  
> 目的：回答 B1/B2/B3 為何在相同 static profile 下得到 0/20、18/20、19/20，
> 並決定下一步是否應修改 runner、firmware 或 RTL。

## 1. 一頁結論

目前還沒有能誠實命名的單一 root cause，但不確定性已經縮小，而且下一步不需要再
修改 RTL 或 BOOT。

1. B-series 的 60 個 RX6 payload 全部是完整的 2,904-byte 單一 UDP datagram；沒有
   truncation、receive desynchronization、socket overflow delta、NIC drop 或覆寫證據。
   因此 B1 的 0/20 不是 host 收短包所造成。
2. B1 是 **run-wide global invalid state**：20 包的三個 active sections 全錯，BER 約
   0.499。B2/B3 的錯包則是 **strict third-section state**：前兩段與 filler 正確，只有
   第三段 active bytes 異常。這兩種 phenotype 必須分開除錯。
3. B1/B2/B3 的 BOOT、runner binary、SSB、TX waveform、reference、PHY/RF arguments、
   RFDC readback 與目前已讀回的 28 個 PL registers 都一致。固定參數或固定 packing bug
   無法單獨解釋 0/20 → 18/20 → 19/20 的變化。
4. C=3 LDPC 的 host packing 已由 exact 11-word fixture 證明正確；但這 11 個 writes 是
   fire-and-forget UDP commands，現有 manifest 只證明 `HOST_INTENDED`，沒有證明
   `PL_READBACK_MATCHED`。
5. known-good BOOT 內的 LDPC AXI-Lite bank 原本就可以讀回
   `0xB000D000–0xB000D028`。所以第一個高價值 discriminator 是 **host-only 雙重穩定
   readback並 fail closed**；不需要新增 counter、改 RTL、synthesis 或重做 BOOT。
6. 原始 HELIX loopback 與 generic runner 的確不完全相同：generic path 多一次 RX reset、
   SSB/RFDC 順序不同、settling margin 不同，而且多個 command 的 ACK 只表示「firmware
   已回覆」，不表示 PL action 已完成。這些是可信的 dynamic start-state 風險。
7. `loadSSB` 的 early ACK 是 contract gap，但 firmware command loop 是 single-threaded；
   下一個 blocking `triggerTX` 不會在 SSB handler 完成前被處理。因此不能把 B1 直接
   歸因為「trigger overtook unfinished SSB DMA」。
8. 原始 examples 呼叫 realtime helper，而 B-series 沒有；但目前 binary沒有 file
   capability、`ulimit -r=0`，歷史 log也顯示 `SCHED_FIFO` 被拒絕。這不是已證實的有效
   realtime差異，不能列成 B1 高權重根因。
9. B1 measured packet 0 的 NIC accounting window是 196,070 bytes／27 packets，約為
   B2/B3 首包 98,071 bytes／14 packets的兩倍。runner application counter仍只有一個
   warm-up加20個measured TX，所以這不能證明重複呼叫TX；較保守的解釋是zero-settle
   邊界讓warm-up的延遲egress／accounting跨入第一個measured window。這是具體的
   run-start quiescence證據，而不是root-cause定案。

最符合 B1 的現有解釋是：**RX 在該 run 初始化時進入錯誤的 acquisition／persistent
state，之後因為整輪 continuous RX 沒有 rearm而維持 20 包。** 這已把 B1 邊界縮到
runner/firmware completion、RFDC/PL reset coverage或 PSS/timing/acquisition startup；
但目前證據還不能在這些項目中選出唯一 block。

## 2. 哪些假說已降低優先級

| 假說 | 現在判斷 | 理由 |
| --- | --- | --- |
| host UDP short receive／buffer不足 | 低 | B-series 60/60 都是完整 2,904 bytes |
| result directory覆寫／舊檔被當成本輪 | 低 | B1/B2/B3 使用獨立 timestamped directories；raw hashes可追溯 |
| MATLAB decoder產生 raw RX6錯誤 | 很低 | 異常 bytes 在 MATLAB 前就存在 |
| 現行 C=3 host packing隨機 UB | 低 | canonical 11-word fixture與 B-series runner hash一致 |
| 單一 static RF/PHY參數錯誤 | 低 | 三輪 static controls/readbacks一致，但結果完全不同 |
| 現在 dirty worktree 的 atomic/pre-CE RTL造成 B-series | 排除 | B-series 使用已核對 known-good BOOT `0da7ec…2793c`；後來未部署的 source edit不能反向影響 capture |
| simple one-lane fork loss | 低 | 12,995 個 one-drop cases沒有重現 strict-third fingerprint |
| 單次 B1-live LDPC write遺失 | 低至中 | 無 receipt所以未排除；但此前 completed same-profile preflight已寫過相同值，且 bank reset不由 RX data reset控制 |

這不代表 RAM、software 或原始 RTL 被數學上證明永遠無 bug；代表它們目前不是最符合
已保存 byte-level evidence 的第一順位。

## 3. 已確認的 runner／firmware 缺口

### 3.1 LDPC configuration receipt gap

```text
正確的 host 11-word image
  → 11 個 writeReg UDP datagrams
  → firmware Xil_Out32
  → AXI-Lite R0..R10
  → per-bit CDC
  → decoder
```

目前只有第一層被證明：host image正確。`writeReg()` 在本機 `sendto()` 成功後便返回；
firmware沒有 write ACK、readback、transaction ID或 retry。現有 PL ledger又沒有列入
LDPC bank，所以 B1/B2/B3 不能證明 hardware storage image。

既有 RTL 已支援 R0..R11 readback。對 R0..R10 做兩次穩定讀取能回答「AXI-Lite bank
是否真的存有 exact image」，但仍不能回答「decoder data clock domain是否在正確 packet
boundary一致地消費了這組設定」。後者只在 bank readback通過而失敗仍存在時才值得設計
更小的 consume receipt。

### 3.2 Completion semantics gap

- `triggerTX` firmware先回 ACK，之後才 clear/program/trigger stream manager；host可能在
  PL arm完成前開始送 waveform datagrams。
- `triggerRX` firmware在最後 trigger write之前回 ACK；host看到的是 command reply，
  不是 PL accepted receipt。
- 多數 register/config與 `enableRX` 是 fire-and-forget。後續 blocking command可提供
  firmware handler serialization，但不能證明 analog settling、PSS lock或 decoder state。
- firmware dispatcher沒有保存 callback return status；這是控制協定的實際 correctness
  defect，但尚未被證明是 B1原因。

### 3.3 Generic runner與原始流程的差異

| 項目 | 原始 2.4 loopback | B generic runner | 判讀 |
| --- | --- | --- | --- |
| RX disable/reset | `configure_radio()`內一次 | 外層一次，再於`configure_radio()`一次 | 真實差異；三輪相同，不能單獨解釋B1 |
| SSB/RFDC順序 | SSB後再設frequency | RFDC/readback後才load SSB | startup margin不同 |
| post-SSB explicit wait | 後續frequency work與10 ms提供間隔 | 0 ms，直接進warm-up | 可能形成敏感條件，未證實root cause |
| measured order | TX，再trigger/receive RX | 相同 | 不是generic新引入的順序 |
| per-packet rearm | 無 | 無 | 錯誤run-level state可維持整輪 |
| scheduler helper | 呼叫，但SCHED_FIFO通常未成功 | B未呼叫 | 只有attempt差異；不能假設source真的realtime |

B1另有一個只出現在首包的dynamic差異：其NIC counter window約含兩份waveform traffic；
B2/B3則約一份。這支持warm-up→RX enable→第一個measured packet之間缺乏quiescent margin，
但Linux NIC accounting無法證明application層真的重複送出waveform。

## 4. B1 與 strict-third 為何必須分流

### B1：global invalid

20/20 的完整 packet都近隨機，且三段 active region全錯。若是固定 LDPC bit packing、固定
waveform或固定 reference錯，B2/B3也應以同樣方式失敗。現有最高權重邊界是：

```text
run initialization / completion ordering
  ↔ reset coverage / persistent PL or RFDC state
  ↔ PSS / timing / acquisition start state
```

### B2/B3：strict third-section

只壞第三 active section、前兩段和 filler完整，表示 transport/frame length沒有崩壞。
目前邊界仍是：

```text
third-block LLR / rate recovery input
  ↔ SD-FEC accepted input / decoder state
  ↔ full-length output handoff
```

它可能是 acquisition quality較差時第三段先跨過 decoder threshold，也可能是另一個獨立
state bug。現在沒有 pre-decoder/consume receipt，不能把它和 B1強制合併。

## 5. 下一個唯一建議（尚未實作、沒有 live 授權）

先做一個不改 intended radio behavior的 host-only evidence patch：

1. 將 canonical 11-word LDPC image加入既有 `read_stable_register()` 驗證框架。
2. 每一 word讀兩次；timeout、unstable或 mismatch立即在任何 TX前 fail closed。
3. manifest保存 address、expected、read1、read2、stable、match和 timestamp。
4. generic live path每輪綁定 socket後先做 stale UDP queue fail-closed check，並保存 drain/
   queue receipt；不只在特殊 P0 path執行。
5. 保存 effective scheduler policy，而不是只記 `realtime_requested`。
6. 為上述行為新增 host-only regression tests；不碰 firmware、RTL或 BOOT。

這個 patch完成後的判讀規則是：

| 結果 | 直接結論 |
| --- | --- |
| 任一 LDPC word mismatch | 邊界縮到 UDP/parser/AXI bank write/reset path |
| 11 words全對，之後某 run仍0/20 | 排除該run的 LDPC bank delivery；轉向 initialization/acquisition/reset state |
| 11 words在 bad run前後都相同 | 進一步降低 bank reset/overwrite；仍不等於 decoder coherent consumption |

這一步完成並通過 host tests後，才由 project owner另行決定是否授權：

```text
zero-TX/no-RF register-readback preflight
  → 一次 frozen 20-packet sequence discriminator
```

那一次 live discriminator應以 known-good BOOT與完全相同 PHY/RF profile，採原始
source-faithful setup order作為受控對照；它不是新的 blind `3×20`。任何 live TX仍須另行
明確授權。

## 6. 專案方向與目前位置

大方向已固定為：

```text
G0 offline authority/control audit
  → G1 2.4 GHz diagnostic reproducibility
  → G2 exact 4.900 GHz conducted bring-up
  → G3 4.900 GHz conducted reproducibility
  → G4 controlled OTA
  → G5 arbitrary application bytes
  → G6/G7 MP4 demo與hardening
  → G8 HELIX OFDM sensing / ISAC
```

目前位於 **G0接近完成、G1尚未通過**。2.4 GHz只作為歷史 bug的 diagnostic reference；
未來正式 carrier policy仍是 exact 4.900 GHz。先在2.4把相同已知問題定位，是為了不把
carrier、RF path、BW/SCS與runner changes混成同一輪。

G1必須先通過 `3×20` strict diagnostic，再通過 `5×20` confirmation；每包 CRC、BER、
raw image、transport和 receipt皆須通過。之後才進4.9 GHz，不用一次成功冒充
reproducibility，也不要求每個repeat都fresh power-cycle。

## 7. Evidence與驗證

詳細稽核：

- [`LDPC register receipt audit`](../results/host_analysis_20260902/ldpc_register_receipt_audit/REPORT.md)
- [`DirectRF source vs generic runner`](../results/host_analysis_20260902/directrf_sequence_diff/REPORT.md)
- [`RX6 C=3 offline root-cause review`](RX6_C3_OFFLINE_ROOT_CAUSE_REVIEW_20260901.md)
- [`Evidence-driven stage gates`](HELIX_EVIDENCE_DRIVEN_STAGE_GATES_20260902.md)

本輪離線 regression：

```text
ldpc_configuration_tests                         PASS
experiment_runner_direct_loopback_order_tests   PASS
operator_campaign_r01_tests                     PASS
operator_campaign_b01_tests                     PASS
rx6_c3_failure_model_tests.py                    PASS
rx6_c3_rate_state_model_tests.py                 PASS
rx6_original_fork_min_model_tests.py             PASS
  searched one-drop lane pairs: 12,995
  target fingerprint reproductions: 0
```

本文件與兩份稽核沒有操作板卡、沒有開 socket、沒有發 RF、沒有改 production runner、
firmware、RTL、bitstream或 BOOT。

**STOP BEFORE LIVE RF TRANSMISSION**
