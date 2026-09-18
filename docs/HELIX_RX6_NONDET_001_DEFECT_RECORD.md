# HELIX-RX6-NONDET-001 — intermittent nondeterministic RX6 CRC／block corruption

> Defect ID：`HELIX-RX6-NONDET-001`  
> 日期：2026-09-03  
> 狀態：`FROZEN_UNRESOLVED`  
> 影響元件：RX6 decode／handoff path；first-divergence boundary 尚未閉合  
> 主線影響：不再阻塞 exact-4900 RX7.2x + Host、P0 或 MP4  
> FPGA debug track：`DORMANT_REOPENABLE`  
> 本文件性質：defect lifecycle、reopen gate 與 future-debug contract；不構成 source edit、build、deployment、board access 或 RF 授權。

## 1. Problem statement

在固定 RX6 profile 與完整 host transport 下，HELIX 曾同時出現 strict PASS／BER=0 與 intermittent CRC／block corruption。相同 static artifacts 的不同 run 或 packet outcome 不一致，無法滿足 deterministic reproducibility。

因此此 defect 的精確語意是：

```text
RX6 曾被證明能正確工作，但目前無法被證明能固定且可重現地正確工作。
```

`FROZEN_UNRESOLVED` **不等於** `UNUSABLE`、`ROOT_CAUSE_FOUND`、`FIXED` 或永久放棄。

## 2. Observed evidence and phenotypes

### 2.1 Supported observations

- RX6 歷史上有 strict pass、CRC pass 與 BER=0 evidence，所以不得宣稱 RX6 天生無法工作。
- B-series 的 60/60 RX6 payload 均為完整 2,904-byte 單一 UDP datagram，且已保存的 transport counters 不支持 host truncation、socket overflow 或 NIC drop 是該批 failure 的主要原因。
- 已重複觀察到兩種不同 phenotype，必須分開處理：
  - `GLOBAL_INVALID`：三個 active code-block sections 皆錯或近隨機；
  - `STRICT_THIRD_ONLY`：CB0／CB1 exact、204 filler bytes 保留，只有 CB2 active section corruption。
- RX7.2x/RX6/RX7.2x sequential A/B/A 曾得到 `20/20 → 19/20 → 20/20` Host decode outcome，支持 RX6-specific/downstream risk；因為不是 simultaneous tap，不能單獨定位 root cause。
- offline rate-state、fork 與 bounded-stall models 沒有重現 preserved strict-third byte fingerprint；它們縮小了 hypothesis space，但不能證明 deployed RTL 無 bug。
- passive-observability v1 的新增 CDC path得到 `WNS=-3.944 ns`；v2 移除該新增 CDC timing failure後，仍有既有 RFADC→AGC path `WNS=-0.100 ns`。兩者都不是可部署 image，且沒有產生 accepted replacement BOOT。

### 2.2 Open boundary

目前沒有同一 failing packet 的可信 pre-RX6 LLR／SD-FEC accepted-input／decoder-state receipt。first divergence 仍可能位於：

```text
control / acquisition / RFDC / synchronization
  → channel estimate / LLR / rate recovery
  → SD-FEC accepted input / decoder state
  → RX6 full-length output handoff
```

`GLOBAL_INVALID` 與 `STRICT_THIRD_ONLY` 可能共享一個邊緣條件，也可能是不同 root causes；現有 evidence 不能二選一。

### 2.3 Claims explicitly not supported

- 未證明 ambient RF 是 root cause。
- 未證明 host、MATLAB 或 UDP 是所有歷史 failure 的共同原因。
- 未證明 `JumpFirst1`、FIFO full、output fork、retained counter、lastIn timing 或某一條 lane 是 root cause。
- 未證明 observability sidecar failure 與 RX6 data corruption 是同一缺陷。
- 未證明 current dirty `fpga/` source 是 golden BOOT 的 byte-reproducible source。
- 未證明 changing carrier 或改用 RX7.2x 已修復 RX6。
- 2026-09-07 boundary update：BW_LOW packet_sync sparse-valid 成框 FAIL 已有 [shadow simulation evidence](../research/helix_rx6_shadow_chain_20260904/REPORT.md)，但尚未證明與歷史 BW_LOW live no-data 的因果關係，更未證明是本記錄 BW_HIGH intermittent CRC/BER 或 `STRICT_THIRD_ONLY` 的根因。此共用同步風險同時涉及 RX7.2x mainline，列於 [current runbook §5.1、§8.1](HELIX_A1_DELIVERY_AND_B1_RUNBOOK_20260903.md#51-bw_low-packet_sync-sparse-valid歷史停用共用路徑與證據界線)，不因此將本 defect 標為 resolved，也不自動重開 production RTL／BOOT track。

## 3. Current containment

1. RX6 從 delivery critical path 移除，改為 optional diagnostic／comparison track。
2. Active delivery mainline 使用 `EXACT_4900_CANDIDATE_MAINLINE` 的 RX7.2x grid + Host receiver；建立 baseline 前仍保留 candidate 語意。
3. 不因任何 RX6 failure 自動修改 RTL、開 Vivado、build observability image 或產生新 BOOT。
4. 所有成功、失敗、rejected implementation、燒錄與 rollback evidence 均保留；不得只保存成功 run。
5. Golden／rollback identity 固定為：

```text
sdimage/BOOT_directrf_with_pmufw.bin
SHA-256 0da7ec420dbfca589da2d805291a90c3e810484370ade65ecd96015a1112793c
```

6. RX6 defect 狀態不得因 RX7.2x mainline 成功而改成 `RESOLVED`；那只證明 workaround／functional-split path 可用。

## 4. Reopen criteria

### 4.1 At least one substantive trigger is required

只有下列至少一項成立，才可提出 reopen：

1. exact-4900 RX7.2x + Host 在 transport 已完整且 Host contract 已通過後，仍出現 evidence 指向 shared FPGA upstream boundary 的重複 failure，而一個 RX6／internal observation contrast 能明確區分 competing hypotheses；
2. RX6 成為 advisor 明確要求、論文 necessary claim 或不可替代的產品需求；
3. 新 evidence 把 first divergence 定位到一個可觀察 FPGA interface，且能提出單一、可否證的 simulation／measurement hypothesis；
4. recovered golden-source lineage、DCP 或其他新 artifact 提供 current evidence 所沒有的 discriminative path；
5. 主線 MP4 已達成，project owner 決定用剩餘時間進行獨立 FPGA research／hardening contribution。

「RX6 又失敗一次」、「看到可疑 RTL」、「想加入更多 counter」或「希望試試新版 BOOT」本身都不是 reopen trigger。

### 4.2 All entry prerequisites are required

即使有 trigger，reopen 前仍須全部具備：

- project owner 對該 cycle 的書面／可追溯明確授權；
- 一頁以內的 cycle charter，只有一個 question、primary hypothesis、falsifiable prediction 與 independent variable；
- known-good baseline、failing phenotype、held constants、required evidence、stop condition 與 rollback plan；
- immutable source snapshot 與 SHA-256 manifest；若 golden source lineage 尚未閉合，必須明標 `SOURCE_LINEAGE_UNRESOLVED`，不得偽稱 golden rebuild；
- exact Vivado toolchain固定為 Vivado 2022.2（已知 active install build 3671981、IP build 3669848）、target `xczu48dr-fsvg1517-2-e`、ZCU208 board definition，以及所有 IP／constraints／Tcl inputs 的 identity；
- golden BOOT 至少一份 hash-verified rollback copy，且 candidate path／SD handling 不會覆寫它；
- 預先核准的 time／build budget；
- debug cycle 不阻塞已排定的 MP4 mainline gate。

## 5. Single-hypothesis debug workflow

每個 reopen cycle 僅允許以下順序：

```text
evidence review
  → frozen phenotype fixture
  → simulation-first discriminator
  → source change or passive-observability candidate
  → regression
  → Vivado 2022.2 synth / implementation
  → post-route timing acceptance
  → separately authorized package / deploy / TX-off / live check
  → conclusion and rollback receipt
```

### 5.1 One hypothesis / one variable

Cycle charter 必須寫出：

```text
Question
Known-good baseline
Failing phenotype
Primary hypothesis
Competing hypothesis
One independent variable
Held constants
Falsifiable prediction
Evidence that would support it
Evidence that would contradict it
Stop condition
```

- 不得把 order、settle time、reset、counter、CDC 與 data-path edit包成同一 candidate。
- 若改變超過一個 independent variable，必須拆成不同 cycle；後一 cycle 要重新授權與計算 budget。
- 結論只能是 `SUPPORTED`、`CONTRADICTED` 或 `UNDETERMINED`，不得因 candidate 偶然 PASS 宣稱 root cause。

### 5.2 Simulation-first gate

Fix candidate 在 full build 前必須：

- 以保存的 byte-level phenotype 或最小 interface trace建立 failing fixture；
- 在未修改 candidate 下重現預先定義的 failure／discriminator；
- 修改後同一 fixture得到預測的 FAIL→PASS，且不改變不相關 output contract；
- 通過 original behavior、consecutive-frame、reset／abort、randomized ready／valid／backpressure、TLAST／length／filler boundary regression。

純 observability candidate 不必先重現 root cause，但必須 simulation 證明：

- tap／counter 不回饋 data、ready／valid、TLAST、reset、FIFO 或 control path；
- counter crossing、snapshot consistency、address map、reset point、wrap／saturation與 Host fail-closed semantics符合 contract；
- observation bandwidth／fragmentation 不改變 primary payload path；
- 其輸出能真正區分 charter 中的兩個 competing hypotheses。

若 simulation 只能產生不同於實測的 packet length、filler shift 或 deterministic failure，該 hypothesis 應標為 `CONTRADICTED` 或 `UNDETERMINED`，不得直接進 full build。

### 5.3 Source and build identity

每個 full build 必須在開始前保存：

- Git HEAD／tree、tracked diff、untracked source inventory 與 aggregate SHA-256 manifest；
- Tcl、RTL、constraints、XCI／IP、BD inputs、board files與任何 reused DCP 的 individual hash；
- tool executable path、Vivado SW/IP build、part、board、license mode與 environment receipt；
- exact non-interactive commands、working directory、cycle ID 與 clean output directory；
- baseline source snapshot與 candidate patch；不得在 generated project內做未回寫 canonical source 的 GUI-only edit。

Generated XPR、DCP 或 mtime 較新的 directory 不能單獨成為 source authority。

### 5.4 Timing and packaging gate

Post-route acceptance 必須同時滿足：

- setup `WNS >= 0 ns`、`TNS = 0 ns`、failing setup endpoints = 0；
- hold `WHS >= 0 ns`、`THS = 0 ns`、failing hold endpoints = 0；
- unconstrained paths = 0，或每一例都有事前審核的 explicit justification；
- 新 CDC path 經 structural／timing review，不能只靠 blanket false path；
- synthesis／implementation critical warnings、DRC 與 methodology findings逐項分類保存。

Timing acceptance 必須發生在 bitstream、XSA 或 BOOT packaging 前。若工具流程已提前產生 bit：

```text
negative WNS or other timing-gate failure
  → REJECTED / NEVER DEPLOY
```

不得 package、燒錄、上板或以「只做一下確認」作例外。不得用不同 Vivado major version 的結果替代 2022.2 qualification。

### 5.5 Authorization boundaries and rollback

下列每一層都是獨立 authority boundary；上層批准不自動包含下層：

1. reopen／offline source-edit cycle；
2. full synthesis／implementation；
3. bitstream／XSA／BOOT packaging；
4. SD write／board deployment；
5. TX-off readback；
6. live RF transmission。

Candidate 必須使用唯一名稱、SHA-256 與 manifest，絕不可覆寫 golden path。任何 deployment 前後都要保存 SD hash receipt、operator insertion／UART record；cycle 結束時保存 golden rollback 或 candidate-retention 狀態。Host-side SD receipt不可冒充 runtime cryptographic attestation。

## 6. Default bounded budget and stop rules

除非 project owner 在 cycle charter 中事先另定，單一 reopen cycle 的預設上限為：

- 最多 5 個工作天；
- 一個 primary hypothesis與一個 independent variable；
- 最多 2 次 full synthesis／implementation attempts，timing-failed attempt也計入；
- 最多 1 個 timing-accepted candidate BOOT；
- 預設 0 次 deployment／live run；若另行授權，最多 1 次 TX-off deployment check 與 1 組 `1 priming + 5 measured` live discriminator。

任一條成立即停止並保存 evidence：

- simulation 未產生預定 discriminator或與實測 phenotype 矛盾；
- timing／DRC／CDC gate 失敗；
- 同一 cycle 連續兩次得到相同 `UNDETERMINED`，first-divergence boundary沒有移動；
- build／time／deployment budget用盡；
- candidate 破壞 golden-compatible regression、transport length、filler、reset或其他 held constant；
- 下一步需要改第二個 independent variable；
- debug 工作開始影響 MP4 mainline milestone；
- live discriminator 已得到足以判定 `SUPPORTED` 或 `CONTRADICTED` 的結果。

Budget extension 必須在新 cycle／新 charter 中重新核准，不得在原 cycle 內邊做邊擴張。

## 7. Minimum evidence schema

每個 cycle 使用唯一、不可覆寫的 result directory，至少保存：

| Group | Required fields / artifacts |
| --- | --- |
| Identity | `cycle_id`、`defect_id`、date、operator、authorization references |
| Question | phenotype、question、primary／competing hypothesis、prediction、one variable、held constants |
| Baseline | known-good BOOT／runner／profile／waveform／MAT／source snapshot hashes |
| Source | Git commit／tree、diff、untracked inventory、file hash manifest、candidate patch |
| Toolchain | Vivado path、SW/IP build、part、board、environment／license receipt |
| Simulation | exact commands、seed、fixture hash、expected／actual outcomes、regression summary |
| Implementation | synth／place／route logs、timing summary、DRC／CDC／methodology reports、DCP hashes |
| Packaged artifacts | bit／XSA／ELF／BIF／BOOT hashes與 explicit `ACCEPTED`／`REJECTED` label |
| Deployment | SD before／after hash, operator insertion／UART record, rollback receipt；若未做則 `NOT_RUN` |
| Hardware run | physical ports、cables、DC block、attenuation、RFDC readbacks、power state、priming／measured contract、raw captures、transport counters；若未做則 `NOT_AUTHORIZED` 或 `NOT_RUN` |
| Decision | `SUPPORTED`／`CONTRADICTED`／`UNDETERMINED`、first-divergence movement、stop reason、remaining unknowns、next authority required |

Failure、negative-WNS與 `UNDETERMINED` bundles 與 PASS bundle具有同等保存義務。禁止自動覆寫或重跑到成功後只留最後一次。

## 8. State transitions and closure

允許的 defect state transitions：

```text
FROZEN_UNRESOLVED
  → REOPENED_ACTIVE          (trigger + prerequisites + explicit authorization)
  → FROZEN_UNRESOLVED        (budget/stop condition reached, unresolved)
  → RESOLVED                 (closure criteria all met)
```

`RESOLVED` 必須同時具備：

1. first divergence已由 board/internal receipt或 exact phenotype simulation 定位；
2. single-variable candidate 在同一 fixture 上產生預測的 FAIL→PASS；
3. full regression與 Vivado 2022.2 timing／DRC／CDC gates 通過；
4. candidate source、bit、XSA、BOOT與 deployment provenance完整；
5. separately authorized board qualification 在預先固定的 RX6 contract 下跨獨立 session 通過；
6. golden rollback receipt與所有 negative evidence均保存；
7. closure review 明確區分 root-cause fix、risk hardening與 workaround。

RX7.2x + Host mainline 通過只允許記錄 `WORKAROUND_VALIDATED`；本 defect 仍維持 `FROZEN_UNRESOLVED`，除非上述 closure criteria 全部成立。

## 9. Evidence references

- [`HELIX_SCOPE_PIVOT_DECISION_20260903.md`](HELIX_SCOPE_PIVOT_DECISION_20260903.md)
- [`HELIX_PROGRESS_REVIEW_20260817_20260821.md`](HELIX_PROGRESS_REVIEW_20260817_20260821.md)
- [`HELIX_G0_CONTROL_AND_SEQUENCE_AUDIT_20260902.md`](HELIX_G0_CONTROL_AND_SEQUENCE_AUDIT_20260902.md)
- [`RX6_C3_OFFLINE_ROOT_CAUSE_REVIEW_20260901.md`](RX6_C3_OFFLINE_ROOT_CAUSE_REVIEW_20260901.md)
- [`RX6_LDPC_PASSIVE_OBSERVABILITY_V1_20260902.md`](RX6_LDPC_PASSIVE_OBSERVABILITY_V1_20260902.md)
- [`HELIX_PROJECT_CONSOLIDATION_AUDIT_20260903.md`](../HELIX_PROJECT_CONSOLIDATION_AUDIT_20260903.md)
