# HELIX evidence-driven stage gates：從 RX6 reproducibility 到 ISAC

> 日期：2026-09-02  
> 狀態：`ACTIVE WORKING ROADMAP`  
> 範圍：cross-layer risk／gate review；本文件本身沒有執行 RF、修改 runner、
> RTL、firmware、Vivado design、bitstream 或 BOOT。

> **2026-09-03 scope-pivot addendum：** 本文件的歷史 evidence 與安全規則仍保留，
> 但 RX6 blocking dependency、exact-4900 split、P0／MP4 sequencing 與 promotion
> criteria 已由 [`HELIX-ADR-20260903-EXACT4900-RX72X`](HELIX_SCOPE_PIVOT_DECISION_20260903.md)
> 明確取代。新的 active candidate mainline 是 RX7.2x grid + Host receiver；不得再依
> 本文件單獨啟動 RX6 G1 或將 RX6 視為 exact-4900／MP4 前置條件。

> **2026-09-03 authorization-granularity addendum：** 本文件正文中的「每一個／逐次
> live-TX授權」保留為當日歷史，但不再是現行操作規則。現行規則是
> [`HELIX_SCOPE_PIVOT_DECISION_20260903.md` §4.4](HELIX_SCOPE_PIVOT_DECISION_20260903.md)
> 的versioned bounded-campaign authorization：一個campaign批准涵蓋其預先列明的
> preflight、runs／repetitions、capture、decode、analysis、evidence與report。本addendum
> 沒有批准任何live campaign，也不放寬scope-change、hazard或fail-stop條件。

## 1. 結論：專案方向沒有消失，但「debug 完整系統」必須改成可驗收的定義

Project owner 提出的長期方向是合理的，而且應保留：

```text
固定 2.4 GHz reference path，定位目前不穩定機制
  → 證明 frozen communication path 可重現
  → exact 4.900 GHz conducted bring-up
  → 證明 4.900 GHz conducted 可重現
  → controlled OTA
  → arbitrary application bytes / MP4 demo
  → demo 完成
  → HELIX-style OFDM sensing / ISAC
```

但工程上無法證明「整個系統從此沒有任何隱藏 bug」。本專案可證明的是：

1. 指定 BOOT、runner、waveform、PHY profile、physical path 與操作順序形成一個
   **frozen qualified path**；
2. 該 path 在明確的 cold／warm 條件下反覆得到相同、正確結果；
3. active path 上的每一個跨層交界都有成功 receipt，或至少有能 fail closed 的
   observable；
4. 已知但沒有作用於 active path 的風險被列入 backlog，而不是偷偷當成已修好；
5. 任何失敗都能先分類到 transport、control/acquisition、pre-decoder、decoder、
   post-decoder 其中一個邊界，而不是只剩一句 `transient`。

這就是本文件對「debug 完整系統」的操作定義。它比要求找出所有可能 bug 更可量測，
也能讓專案繼續往 4.9 GHz、OTA、MP4 與 sensing 前進。

## 2. 現在所處的位置

目前仍在完成 **G0：offline authority／provenance／control-contract audit**；
G1 的 2.4 GHz frozen-path qualification已有大量失敗證據，但尚未重新開放、也未通過。

| 證據 | 現況 | 能支持的結論 | 不能支持的結論 |
| --- | --- | --- | --- |
| H1/H2/H3、R1、B1/B2/B3，共 140 個 RX6 raw packets | 102 canonical、38 noncanonical | 同一條 path 能正確工作，也存在至少兩種 failure phenotype | 不能稱 reproducible |
| B1/B2/B3 transport | 60/60 為完整 2,904-byte 單一 datagram；無 truncation／NIC drop | host short receive 不是這三輪的主要現象 | 不能證明 board 上游資料正確 |
| B1/B2/B3 outcome | 0/20、18/20、19/20 | 相同 static artifacts 仍受 dynamic state／timing 影響 | 不能用一次 19/20 當 baseline |
| strict third-section phenotype | 10 packets 只在第三段 active bytes 異常，padding 全保留 | 是 full-length in-place、decoder-side boundary fingerprint | 不能直接命名為某個 FIFO／lane |
| C=3 models | rate state、bounded stalls、12,995 fork one-drop cases均未重現該 fingerprint | 目前沒有 evidence-grade RTL edit target | 不能證明 RTL 完全沒有 bug |
| exact-4900 profile | host-only、fail-closed profile／artifact validation已有證據 | 4.900 GHz software profile 可作未來起點 | 不能稱 4.9 GHz hardware baseline |

R1 的 actual BOOT identity 曾無法由 host runtime 證實；B-series 與 future run 必須依
SD 卡 host-side hash receipt 和 operator insertion record 判定。Manifest 中寫入預期 hash
不能代替 active BOOT 的實際 provenance。

## 3. 目前失敗不是一個單一問題

### 3.1 Global／run-wide failure

24 個 noncanonical packets 的三個 active sections 全錯；B1 更是連續 20/20 全錯。
這類現象的最高價值邊界是：

```text
runner control contract
  ↔ firmware command completion
  ↔ RFDC / PL persistent state
  ↔ PSS / timing / acquisition
```

它不像單一 host buffer 或 MATLAB 問題。B1/B2/B3 使用相同 functional arguments、
runner binary、waveform、reference 與 BOOT provenance，結果卻大幅不同，因此必須有
dynamic state、timing 或未被 receipt 證實的 side effect。

### 3.2 Strict C=3 third-section failure

10 個 packets 的前兩段和全部 204 filler bytes 完全正確，只有第三段 900 active bytes
錯誤。最接近的開放邊界是：

```text
third-block LLR / rate-recovery input
  ↔ SD-FEC accepted input / decoder state
  ↔ full-length hard-decision output
```

第三 block 是唯一使用 `JumpFirst1=1` 的 path，但 deterministic rate arithmetic 已通過。
因此「第三段特有」值得追查，卻不足以授權猜測式 RTL 修改。

### 3.3 兩者可能相關，也可能是兩個 root causes

較差 acquisition／CE／LLR quality 可以造成嚴重時三段全錯、較輕時只讓第三段跨過
decoder threshold；這是一個合理的共同機制。另一方面，startup/control race 與
third-block decoder state 也可能是兩個獨立問題。現有 capture 沒有 pre-RX6 LLR／CE
receipt，不能在兩者間選邊。

所以後續報告必須分別統計 `GLOBAL_INVALID`、`THIRD_ONLY`、
`THIRD_DOMINANT` 與 `CANONICAL`，不得再只報 aggregate BER。

## 4. Runner 與 RTL 隱性 bug：evidence-ranked risk register

「程式裡確實可能還有看不到的 bug」是正確的疑慮。下面把**缺陷是否真實**和
**是否符合目前 capture**分開，避免看到可疑 code 就直接重做 BOOT。

| 風險 | 缺陷／證據狀態 | 符合 global failure | 符合 strict third-only | 下一個證據；目前處置 |
| --- | --- | ---: | ---: | --- |
| `loadSSB` ACK 早於 payload receive／LBM DMA completion | contract gap是真實的；但 firmware單執行緒會在下一個 blocking command前完成 handler | 低至中 | 低 | 不宣稱 DMA被超車；日後只驗證 completion與post-load margin，不改 BOOT |
| `triggerTX` ACK 早於 stream-manager clear/program/trigger | source-level completion defect，原始與generic flow共用 | 中 | 低 | 記錄 actual arm completion；作為sequence敏感條件而非已證root cause |
| `triggerRX` ACK 早於最後 trigger write | source-level completion gap | 中 | 低至中 | 記錄 command、actual trigger／arm completion與 TX 時序；先 audit |
| generic runner 與原始 example 的 setup order／settle 不同 | 已確認extra RX reset、SSB/RFDC order與margin差；5.25 DirectRF example另有2 passes/100 ms，不等同2.4 source flow | 中至高 | 低 | 日後只做一個 source-faithful frozen-sequence discriminator |
| B1 packet-0 NIC window約含兩份waveform traffic | B1-only dynamic observation；不能證明runner重複呼叫TX | 中至高 | 低 | 驗證warm-up egress／accounting是否跨入zero-settle首包邊界 |
| LDPC 11-word host packing | 舊版 C=3 有 UB；目前 canonical packing test通過 | 低 | 低（static cause） | 保留 canonical word fixture；不再以 static packing 解釋 intermittent failure |
| LDPC register **delivery/readback** | manifests只有 intended values；known-good bank已可讀回；same-profile preflight降低單次漏write假說 | 中 | 低 | 先做host-only 11-word雙重readback；不改 RTL／BOOT |
| RFDC／PL／acquisition persistent state | B1→B2 outcome變化支持 dynamic state | **高** | 中 | frozen order下保存 pre/post readback與 first-failure stage |
| pre-SD-FEC LLR／decoder state | 目前沒有 tap；第三 block具有唯一 branch | 中 | **高** | 若日後需要，只加 per-CB accepted count/status/checksum/energy receipt |
| 原始 64→2×32 non-atomic fork | AXI protocol defect是真實的 | 中 | **低** | 12,995 one-drop cases零重現；列 hardening backlog，不用它宣稱 root cause |
| `b3_countF` 未完整 reset | retained-state robustness defect是真實的 | 中 | 低 | 正常前兩段會歸零；stale值會破壞 filler，與 strict captures矛盾；不改 RTL |
| LDPC input FIFO 忽略 `full` | robustness defect是真實的 | 中 | 低 | profile尚有5,450 entries no-drain headroom；除非量到 overflow，不改 RTL |
| `rx_controlled_buffer` ready/full contract | source-level protocol風險 | 中 | 低 | block不知 C=3 boundary；需 internal counter先證實 loss |
| `packet_fragmentation` retained completion／trigger state | source-level reset風險 | 中 | 低 | 可解釋 global/export state，不能單獨翻轉第三段 hard bits |
| stale UDP packet／無 transaction identity | provenance gap是真實的 | 中（分類混淆） | 低 | 每輪前 drain、保存 drain receipt；未來評估 sequence ID |
| host UDP truncation／RAM／file overwrite | B-series transport與raw hashes反對 | 低 | 很低 | 維持 exact-length、source、overflow checks；非優先修改 |
| MATLAB decoder | bad bytes在 MATLAB 前已存在 | 很低 | 很低 | 保留 historical replay regression |
| 2.4 GHz environment／RF leakage | conducted降低但不消除；沒有 pre-RX6 evidence | 中 | 低至中 | 只能用 carrier/path controlled contrast，不可由猜測宣稱 |

這張表的「高／中／低」是對現有 phenotype 的 evidence match，不是數學機率。

## 5. Runner bug 與 RTL bug 的隔離規則

### 5.1 Runner／control-plane gate

在任何下一次 live test 之前，runner 必須能產出一份 machine-readable event ledger：

```text
configure request / ACK / readback
→ LDPC intended 11 words / actual accepted-or-readback receipt
→ loadSSB request / ACK / completion receipt
→ RFDC programming pass / settle / effective readback
→ RX enable-or-arm request / completion receipt
→ TX request / ACK
→ RX trigger / actual arm-or-trigger completion
→ datagram receive / packet classification
```

每一事件至少保存 monotonic timestamp、command identity、return status 與 relevant
register value。若硬體 register 不可 readback，文件必須明寫 `WRITE_ONLY_UNVERIFIED`；
不能把 host intended value寫成 actual hardware value。

原始 DirectRF example 與 generic runner 的比較只回答三個問題：

1. 事件順序是否相同；
2. 每一步 ACK 代表「命令收到」還是「動作完成」；
3. settle time是明示 contract，還是偶然由其他步驟提供。

只有來源、dry-run trace和 firmware semantics 完成比較後，才提出一個 host-only protocol
change。不同 runner executable 的結果不得合併成同一 frozen series。

### 5.2 RTL gate

先區分 **deployed RTL** 與目前 workspace RTL。B1/B2/B3 的板上 comparator 是
known-good BOOT `0da7ec…2793c`；目前 working tree 內後來修改過的 pre-CE、atomic-fork
或 counter RTL，若沒有被合成並部署到該 BOOT，就不可能反向造成 B-series 結果。這不
代表 known-good BOOT 內的原始 RTL 沒有 bug，而是 source review 必須對照已 byte-identical
重建該 BOOT 的 historical source／DCP，不得把 dirty working tree 的缺陷誤歸因到板上
capture。

RTL 只有在下列任一條成立時才可成為 active fix candidate：

1. 最小 simulation 能重現**相同 byte-level phenotype**，且修補後同一 test由 FAIL→PASS；
2. unmodified BOOT 的 internal receipt已把第一個 divergence定位到該 interface；
3. source bug對目前 active profile具有 deterministic、可計算的錯誤結果，並與 capture一致。

只有「看見 AXI 寫法不漂亮」、「counter 沒 reset」或「FIFO 可能會 full」不夠。若模型
預測 filler shift、packet length改變或每包固定失敗，而實驗沒有這些 signature，該 RTL
風險只能進 hardening backlog。

任何未來 RTL candidate 都必須另外通過：

- original behavior regression；
- randomized ready/valid/backpressure simulation；
- reset、abort、consecutive-frame simulation；
- synthesis／implementation／timing；
- candidate bitstream與 BOOT hash receipt；
- known-good rollback image保留；
- live deployment另行取得 project owner 明確授權。

本文件沒有提出新 RTL candidate，也沒有提出 speculative BOOT。

### 5.3 如何依 observable 分流

```mermaid
flowchart TD
    A[一個 measured packet] --> B{UDP exact-length / source / counters正常?}
    B -- 否 --> T[Host / UDP / stale-datagram boundary]
    B -- 是 --> C{Raw RX6 是否 canonical?}
    C -- 是 --> D{CRC / analyzer仍失敗?}
    D -- 是 --> M[MATLAB / reference / report boundary]
    D -- 否 --> P[Strict packet PASS]
    C -- 否 --> E{三段皆錯?}
    E -- 是 --> G[Control / RFDC / acquisition / global PL state]
    E -- 否 --> F{只第三 active section錯且 filler完整?}
    F -- 是 --> L[pre-SD-FEC LLR / decoder state / full-length handoff]
    F -- 否 --> X[保存新 phenotype；禁止硬套既有 root cause]
```

## 6. 所有階段共用的禁止發散規則

1. 每項工作開始前只允許一個問題句、一個主要 hypothesis、一個可否證 prediction。
2. 一項行動只有在能做到以下至少一件事時才值得執行：
   - 排除一個 competing hypothesis；
   - 把 first divergence boundary 往前或往後推一個 block；
   - 驗證一項 stage exit criterion。
3. 一次 controlled contrast只改一個 independent variable。相關但不同的 order、settle、
   prearm與 RFDC pass不能包成「一個小調整」後宣稱 root cause。
4. 連續兩個 attempt仍只得到相同 `UNDETERMINED`、且 boundary沒有縮小時，凍結該分支，
   回到 evidence review或請 advisor 決策；不得再堆第三個猜測式 sidecar／BOOT。
5. 沒有 exact phenotype reproducer或 board-side localization，不修改 RTL。
6. 新 observability path先通過 byte budget、TLAST、fragmentation、host reassembly和
   backpressure simulation；優先使用小型 per-block receipt，不再直接輸出超大 sidecar。
7. 失敗 run不可刪除、覆寫、隱藏或自動重跑到成功；每輪使用唯一 result directory。
8. 每次收發前必須 drain／確認舊 UDP datagrams，保存 drain count；每次 measured TX和
   receive一一對應。若 protocol沒有 sequence identity，明確標記 provenance限制。
9. first measured packet不得事後改稱 warm-up；warm-up／priming必須事前寫入 contract。
10. BOOT hash是 artifact identity，不是強制每 run fresh boot，也不是用來配對衰減器。
    同一實體上電狀態可以連續做多個 repeats；只要 power state在 manifest中如實記錄。
11. Carrier change是研究階段轉換，不是 RX6 root-cause證據。2.4 diagnostic和4.9 formal
    result不得混在同一 reproducibility claim。
12. 每一個 live TX仍需另行由 project owner授權；本 roadmap不構成 RF 授權。

## 7. Stage gates 與量化 exit criteria

### G0 — Offline authority、provenance與風險盤點

目的：確定哪個 runner／BOOT／waveform／decoder／physical contract有權代表 baseline。

Exit criteria：

- frozen profile完整列出 carrier、BW/SCS、QPSK、`n_re`、rate、TX/RX split、MSS/IFG、
  packet timing、warm-up、RX arm policy、RFDC order與 physical path；
- runner executable、source tree、waveform、MAT/reference、BOOT的 SHA-256可追溯；
- active SD BOOT有 host-side hash receipt；runtime只能使用 operator insertion attestation，
  不偽裝成 cryptographic board readback；
- historical results分成 `REFERENCE_EVIDENCE`、`DIAGNOSTIC_ONLY`、
  `NON_REPRODUCIBLE`，沒有把一次成功升格成 baseline；
- host-only tests、historical replay與 C=3 models可重跑；
- runner／firmware order diff和 LDPC register-delivery audit有書面結論。

若 register delivery無法被現有硬體 readback，G0仍可完成，但必須把它標成
`OBSERVABILITY_GAP`，並先設計最小 receipt；不能假設已關閉。

### G1 — 2.4 GHz frozen-path debug與 operational reproducibility

目的：以歷史最熟悉的 2.4 GHz conducted profile隔離 runner／state／RX6 問題。這是
carrier policy允許的 diagnostic exception，不是未來正式 carrier。

Live entry criteria：G0完成、known-good BOOT、原始或明確 frozen control sequence、
無 metadata sidecar／RTL candidate、stale UDP drain、唯一 result directories，並取得逐次
live-TX 授權。

Diagnostic exit：同一 contract `3 independent runs × 20 measured packets` 全部符合：

- delivery 60/60，無 timeout、partial、unexpected source、duplicate、stale、truncation、
  overflow或 NIC drop delta；
- CRC 60/60、每包 BER=0、aggregate BER=0；
- 60/60 raw image符合 frozen expected image或該 packet的明確 expected payload；
- runner event ledger與 LDPC/config receipt完整；
- first packet和其後 packets均納入，不靠事後 priming；
- failure phenotype count全為零。

Confirmation exit：再完成 `5 independent runs × 20 measured packets`，100/100 strict
PASS；至少包含一個已記錄的 cold-start run與一個同實體上電狀態的 warm repeat。
這不要求每一 run重新上電，也不引入 boot/session ID做參數配對。

任何一個 packet失敗即不通過；先分類 phenotype和 first divergence，不立即改 code。

### G2 — Exact 4.900 GHz conducted bring-up

目的：證明 exact-4900 profile在正確 XM655 HFB-4TO5 conducted path上可安全送收；
這一階段只叫 `BRINGUP_PASS`，不叫 reproducible。

Entry criteria：

- G1通過；
- exact `4900 MHz` profile與全部 artifact hash通過 host-only validation；
- no-TX RFDC/NCO/Nyquist/effective-frequency readback符合預期；
- operator確認 `HFB-4TO5 DAC01 → DC block → fixed 20 dB attenuator → HFB-4TO5 ADC01`
  或當時正式核對的等價 exact path；
- BW_LOW/SCS 30 kHz、QPSK、n145、490/1024、TX7.2x→RX6固定；
- 4.9 GHz結果不可與2.4 GHz比較後宣稱只有 carrier變因，因為目前 BW/SCS和 RF path也不同。

Exit criteria：

- boot/no-TX preflight全部 PASS；
- 一次明確授權的最小 smoke run取得所有 expected packets，transport和CRC/BER strict PASS；
- RFDC/PL pre/post readback無 drift，無 ADC safety／clipping警訊；
- 保存 waveform、FFT/histogram、PSS correlation及可取得的 CE/energy/CFO evidence；
- 結論只寫 `4P9_CONDUCTED_BRINGUP_PASS`。

### G3 — Exact 4.900 GHz conducted reproducibility

目的：建立未來 OTA、MP4和 sensing共同使用的正式 communication baseline。

Exit criteria與 G1相同：先 `3×20` diagnostic全過，再 `5×20` confirmation全過；同時：

- carrier/effective readback固定為 exact 4900 MHz；
- physical path、20 dB attenuator與 connector狀態固定並記錄；
- waveform/BW/SCS/split/rate/runner/BOOT不變；
- RX observability signature需落在 diagnostic gate事前定義範圍；
- 所有 failure rate為0，無 hidden retry或 cherry-picking。

若 4.9只做到單次20/20，狀態仍是 `PASS_ONCE`。

### G4 — Controlled OTA communication

目的：在已通過的4.9 conducted baseline上只引入「conducted path→固定 OTA geometry」
這個主要變因。

Entry criteria：G3通過、天線／頻譜／功率安全確認、固定距離／高度／方向／極化／環境、
conducted reference可在同一實驗日重現。

Exit criteria：

- 實驗日的 conducted anchor strict PASS；
- OTA先3×20 diagnostic，再5×20 confirmation；
- delivery、CRC、BER均100% strict PASS，或由 advisor事前批准另一個應用層可靠度標準；
- geometry、環境、天線、host radios、時間與失敗結果完整保存；
- OTA異常必須對照 RX8/PSS、grid/CE、RX6與transport stage，不能只看CRC。

若目標只是探索可行性，可標記 `OTA_FEASIBILITY`，但不能越過此 gate進入正式 demo。

### G5 — Arbitrary application bytes（MP4之前的 P0）

目的：先證明不是重播固定已知 waveform，而是真正傳送會變動的 application payload。

沿用既有 P0 design：11,875-byte deterministic fixture、HLXAPPV1 framing、5個不同
2,688-byte transport blocks、anti-copy assembly與 SHA-256 exact reconstruction。

Exit criteria：

- 每個 chunk帶 sequence、length和 CRC；duplicate、missing、out-of-order會 fail closed；
- 五個 chunks確實產生不同 TX payload／artifact hash；
- receiver reconstruct SHA-256與 input完全一致；
- conducted先通過，然後才把同一 protocol帶到已通過的 OTA setup；
- 至少3次完整 object transfer全過，沒有 retry或人工補檔。

### G6 — MP4 minimum viable demo

目的：把已通過的 arbitrary-byte transport套到真實 MP4 file，不改 PHY來迎合檔案。

Exit criteria：

- input MP4 hash、size、chunk count、每chunk CRC和 output MP4 hash完整；
- 至少3次 end-to-end transfer output SHA-256等於 input；
- output由標準播放器完整播放；
- packet loss時 protocol明確報錯，不輸出看似成功的破損檔；
- throughput、latency、retry policy和有效 goodput有量測。

### G7 — Demo hardening與完成

目的：把一次成功變成可以交給指導教授重複操作的 demo。

Exit criteria：

- 一鍵但 fail-closed的 operator流程、接線圖、preflight、runbook與 rollback文件完成；
- fresh process啟動後至少5次完整 demo全過，包含一次 cold-start和 warm repeats；
- 沒有手動修改中間檔、隱藏 retry或重跑到成功；
- advisor／另一位 operator依文件可重現；
- known limitations與 failure recovery寫入交付報告。

### G8 — HELIX-style OFDM sensing / ISAC

目的：在通信 baseline之上使用 HELIX既有 OFDM、DM-RS／CFR能力建立 sensing，
不是另起一套 chirp radar。

建議依序分成：

```text
CFR/raw-IQ acquisition contract
→ static target / no-motion control
→ packet-to-packet phase stability
→ clutter removal
→ slow-time STFT
→ rotating fan / propeller micro-Doppler
→ repeatable ISAC demo
```

第一個 sensing exit criteria：

- N個連續 observations全部有可信 timestamp／sequence，無 missing／duplicate；
- CFR shape、subcarrier mapping、DM-RS estimator與 phase convention固定；
- static scene的 phase/amplitude stability和 noise floor量化；
- known motion／no-motion A/B可重複產生可區分的 Doppler signature；
- sensing run同時保留 communication CRC/BER，不能用 sensing圖取代通信完整性；
- Range-Doppler／micro-Doppler axes有由 SCS、packet interval、CPI推導的物理單位，
  不只是一張好看的 heatmap。

## 8. 現有成果如何保留並在之後重用

| 現有資產 | 保留角色 | 不得宣稱 |
| --- | --- | --- |
| 140-packet H1/H2/H3/R1/B1/B2/B3 raw corpus | failure classifier、runner/RTL regression fixture | 2.4 reproducible baseline |
| canonical raw SHA `f30f82d7…11877` | RX6 exact-byte oracle | packet freshness proof |
| C=3 rate/fork/TLAST models | 防止重做已反駁的 RTL猜測 | FPGA已完全正確 |
| known-good DirectRF+PMUFW BOOT `0da7ec…2793c` | frozen comparator與 rollback artifact | 每個歷史 run都一定載入它 |
| pre-CE／atomic-fork candidate images與 build receipts | negative evidence、build provenance | active baseline或已修復 root cause |
| LDPC canonical 11-word test | host packing regression | 實際 hardware register delivery receipt |
| historical 2.4 conducted／OTA results | phenotype與可行性 evidence | strict current baseline |
| 4.95／5.25 results | frequency/path diagnostic history | exact 4.900 GHz evidence |
| exact-4900 host-only profile與 validation | G2 entry artifact | live 4.9 success |
| P0／HLXAPPV1設計與 MP4文件 | G5/G6起點 | application bytes已上板完成 |
| RX7.2x channel products、RX8 I/Q與 sensing example | G8 analyzer fixtures與 observability設計素材 | slow-time sensing baseline完成 |

保留不是把舊結果算成新 gate的 PASS；保留是讓每個未來 change都能跑 regression，
避免再花一天重新發現同一件事。

## 9. 近程工作順序

G0 的兩個 offline audit items已於2026-09-02完成：

1. LDPC host packing與address正確，但11個writes為fire-and-forget；B-series未保存
   `PL_READBACK_MATCHED`。known-good bank已支援R0..R10讀回。
2. 原始flow與generic runner的extra reset、SSB/RFDC order、settling與completion semantics
   差異已逐事件列出；`loadSSB` DMA overtaking和有效realtime scheduler均未被證據支持。

下一個唯一建議是host-only evidence patch：將LDPC 11 words加入既有雙重穩定readback、
manifest ledger與fail-closed pre-TX gate，並把stale UDP queue檢查套用到generic path。
這項patch尚未在本輪實作。除非後續 evidence符合第5.2節的 RTL門檻，否則不 synthesis、
不 implementation、不產 candidate BOOT。

## 10. Evidence references

- [`RX6_C3_OFFLINE_ROOT_CAUSE_REVIEW_20260901.md`](RX6_C3_OFFLINE_ROOT_CAUSE_REVIEW_20260901.md)
- [`HELIX_G0_CONTROL_AND_SEQUENCE_AUDIT_20260902.md`](HELIX_G0_CONTROL_AND_SEQUENCE_AUDIT_20260902.md)
- [`LDPC register receipt audit`](../results/host_analysis_20260902/ldpc_register_receipt_audit/REPORT.md)
- [`DirectRF source vs generic runner`](../results/host_analysis_20260902/directrf_sequence_diff/REPORT.md)
- [`R1_RUNNER_LDPC_BOOT_AUDIT_20260901.md`](R1_RUNNER_LDPC_BOOT_AUDIT_20260901.md)
- [`CODEX_HELIX_CONDUCTED_REPRODUCIBILITY_PIVOT_20260806.md`](CODEX_HELIX_CONDUCTED_REPRODUCIBILITY_PIVOT_20260806.md)
- [`HELIX_CARRIER_FREQUENCY_POLICY_20260831.md`](HELIX_CARRIER_FREQUENCY_POLICY_20260831.md)
- [`HELIX_PROGRESS_REVIEW_20260817_20260821.md`](HELIX_PROGRESS_REVIEW_20260817_20260821.md)
- [`../results/host_analysis_20260901/rx6_c3_origin_audit/HISTORICAL_FORENSICS.md`](../results/host_analysis_20260901/rx6_c3_origin_audit/HISTORICAL_FORENSICS.md)
- [`Next_sensing_and_MP4/MPEG4_demo_plan.md`](Next_sensing_and_MP4/MPEG4_demo_plan.md)

**STOP BEFORE LIVE RF TRANSMISSION**
