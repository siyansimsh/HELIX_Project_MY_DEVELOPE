# HELIX scope-pivot decision record — exact 4.900 GHz、RX7.2x Host mainline 與可重開的 FPGA debug track

> Decision ID：`HELIX-ADR-20260903-EXACT4900-RX72X`  
> 日期：2026-09-03  
> 狀態：`ACCEPTED / BOUNDED_CAMPAIGN_AUTHORIZATION_ADDENDUM_ACTIVE`  
> 決策者：Siyan(Liu Wei Cheng)  
> 內部規劃期：自本決策起約三個月，以 2026 年底前完成 MP4 為目標；目前不是 advisor formal hard deadline。  
> 本文件性質：scope／stage-gate 語意決策；不構成 FPGA source edit、Vivado build、BOOT packaging／deployment、RFSoC 操作或 live-TX 授權。

## 1. Decision

2026-09-08 20:36後續狀態：[owner新批准的接線修正後Campaign A RETEST_01](../results/operator_campaigns/exact4900_campaign_a_retest_01/REPORT.md)已完成，preflight PASS、首筆0 bytes／0 datagrams、timeout_no_data後停止，本次只有1 priming＋1 measured。原次20:22之後owner回報接線錯誤，原資料不改但分類為setup-confounded，不算正確接線failure樣本；本次則有修正接線／原20 dB／重新golden cold-boot的owner confirmation。兩份批准／ledger分開且均已terminal，不自動再跑。B1仍未通過，內部根因未確認；既有exact4.900 GHz／BW_LOW主線及Host-only工作不改，production RTL／BOOT未動。以下較早進度保留為歷史。

2026-09-08最新實測狀態：[固定Campaign A](../results/operator_campaigns/exact4900_campaign_a_v1/REPORT.md)已完成owner-confirmed golden冷開機與runtime preflight；首個measured RX7.2x grid為0/97440 bytes、0/12 datagrams、timeout_no_data。唯一process共1 priming＋1 measured，fail即停，沒有補發後4筆；離線CRC／BER unavailable，B1未通過。這更新本文件較後方「等待cold-boot」的歷史進度，不改變決策：exact4.900 GHz／BW_LOW主線不變，shared packet_sync候選機制仍需source/image與runtime因果證據，RX6/production RTL/BOOT未更動；Host-only P0／MP4可持續。原Campaign A配額已terminal，不能重試或自行切BW/carrier/split。

HELIX 自本日起採用兩條彼此解耦的工作軌：

1. **Active delivery mainline**：exact 4.900 GHz、`BW_MODE_LOW`、TX7.2x → RX7.2x grid export → Host receiver → P0 arbitrary bytes → MP4 exact reconstruction。
2. **Dormant but reopenable FPGA debug track**：保存 RX6 與所有既有 RTL、Vivado、bitstream、BOOT、燒錄、失敗 build 及量測歷史；目前不再阻塞主線，也不自動啟動新 RTL／observability build。日後只有依第 7 節的受控流程另行重開。

這是優先順序與驗收依賴的改變，不是放棄 FPGA 方法，也不是宣告 RX6 永久不可用。

## 2. Component status

### 2.1 RX6

```text
Status = FROZEN_UNRESOLVED
Defect = HELIX-RX6-NONDET-001
Role = OPTIONAL_DIAGNOSTIC_OR_COMPARISON_TRACK
```

- RX6 有成功、BER=0 與 CRC pass 的歷史證據，因此**不得**標為 `UNUSABLE`、`DISPROVEN` 或「永遠不再處理」。
- RX6 也有固定 static artifacts 下 intermittent、nondeterministic CRC／block corruption；目前不符合 deterministic reproducibility。
- RX6 不再是 exact-4900、P0、MP4 或 sensing 的必要前置路徑。
- RX6 failure 不再自動觸發 RTL 修改、Vivado implementation、新 BOOT 或 root-cause campaign。
- 未解範圍、重開條件及硬體 debug contract 由 [`HELIX_RX6_NONDET_001_DEFECT_RECORD.md`](HELIX_RX6_NONDET_001_DEFECT_RECORD.md) 管理。

### 2.2 RX7.2x + Host receiver

```text
Status = EXACT_4900_CANDIDATE_MAINLINE
```

- 2.4 GHz RX7.2x 的歷史 Host-decode evidence 支持此方向，但只屬 carrier／bandwidth 不同的 diagnostic evidence。
- 在 exact 4.900 GHz、`BW_MODE_LOW` live smoke 通過前，不得稱為 established baseline。
- B1 smoke 與跨 cold-boot／session qualification 通過後，才可升格為 `CANONICAL_EXACT_4900_BASELINE`。
- `3 independent sessions × 20 measured packets` 是 formal reproducibility claim 的證據門檻；它不阻止 A1 的 Host-only P0／MP4 software development。

2026-09-07 共用路徑風險補記：`BW_LOW_PACKET_SYNC_SPARSE_VALID_OPEN`。BW_LOW packet_sync sparse-valid 相容性尚待閉合；[歷史 campaign](BW_MODE_LOW_CAMPAIGN_DECISION_20260730.md) 曾因 no-data／incomplete-slot 暫停，[新 shadow simulation](../research/helix_rx6_shadow_chain_20260904/REPORT.md) 提供「PSS 成立、packet_sync 遇合法 valid gap 後不能完成 frame」的具體候選機制。12/12 lifecycle repeatability 不代表 BW_LOW function PASS，也尚非歷史 live 根因證明。Current source 的 RX8／RX7.2x／RX6 共用此成框入口；golden XSA 支持共用外部拓撲，內部 FSM 與 deployed live cadence 仍未證實。RX7.2x 只繞過 RX6 downstream，不能據此豁免同步風險；不將本 finding 歸因於 BW_HIGH CRC/BER 或 `STRICT_THIRD_ONLY`。Source/image 分級、單一變因 simulation 提案與下一次 Campaign A 的五層 evidence／fail-stop 已加入 [current runbook §5.1、§8.1](HELIX_A1_DELIVERY_AND_B1_RUNBOOK_20260903.md#51-bw_low-packet_sync-sparse-valid歷史停用共用路徑與證據界線)。Exact 4.900 GHz 主線與 Host P0／MP4 工作持續；原 bounded-campaign 授權方式不變。

同日追加的 [單一變因 R4-host A/B](../research/helix_rx6_shadow_chain_20260904/packet_sync_gap_hold_ab/REPORT.md) 已完成：control 仍為 1 valid／0 TLAST，只有在 invalid cycle 保持 lock 的 research candidate 取得 15,474 valid／1 TLAST，PSS/CFO 及全部 upstream streams 相同。這使局部 valid-gap 機制獲得 intervention evidence；但 reference 也顯示 frame 含 prelude／model-startup-zero 歷史，slot alignment、deployed-image 對應與 export 仍待驗證。因此上述主線風險仍 OPEN，不能宣稱 BW_LOW baseline 已建立；production RTL、BOOT 與 RF 授權未改變。

後續 [固定 candidate／delay 完整-slot replay](../research/helix_rx6_shadow_chain_20260904/packet_sync_gap_hold_ab/full_slot_alignment/REPORT.md) 已把 alignment 未知縮小為受測條件下的具體 FAIL：RAM／actual OFDM CP-FIFO 資料追蹤相符，但名義 packet 起點 −111 samples，完整 short-CP symbols 各有 39 個名義來源 indices 越過 symbol CP 起點。前三組完整 14-symbol FFT inputs 可逐 word 重現，不代表 alignment 正確；連續 PSS 又在原 15,474-beat counter 完成前每 15,472 beats retrigger，總計 0 TLAST。這些是 research gap-hold candidate／固定 fixture 的 source-level 結果，不是已部署 golden 或歷史 live 根因證明；本輪未調 delay／counter、未跑完整 grid／UDP／Host decode，主線與既有授權邊界不變。

2026-09-08 [僅改 isolated delay 10447→10392](../research/helix_rx6_shadow_chain_20260904/packet_sync_gap_hold_ab/full_slot_alignment/delay_10392/REPORT.md) 已確認局部改善：10447 boundary replay 先與原全鏈 653,144 clocks 逐 byte 相同，再實際模擬 10392；名義 phase −111→−1、完整 short-CP 越界 indices 1638→0，actual CP/FIFO word mapping 零 mismatch。然而 packet 仍 51,479 valid／4 sync／0 TLAST，counter/retrigger 未解；upstream 為原固定 records，未重跑完整 FFT/grid/UDP。此為受測 candidate／fixture 的 CP boundary PASS，不是 deployed/live baseline，整體風險仍 OPEN；沒有疊加 counter 或 production RTL／BOOT／RF 修改。

後續 [frame/TLAST/IFS audit](../research/helix_rx6_shadow_chain_20260904/packet_sync_gap_hold_ab/full_slot_alignment/frame_contract_ifs/REPORT.md) 將此限制縮小：保留 candidate／10392／IQ-valid-reset，只遮掉後三個 packet-input PSS pulses，原 counter 可完成 **15474 words／1 TLAST**，第一組 14-symbol pre-FFT words/timing 與對照相同。15474 亦為既有 RX8 Host contract，不直接修改 counter；synthetic 連續 slots 不等於 `tx_ifs=0` 的 live cadence。Packet TLAST 對 AGC/overflow 邊界有 source-level 作用，但 OFDM/UDP 不直接以它成框，不能由 0 TLAST 推導末端 no-data。整體風險仍 OPEN；下一個 bounded offline boundary 是 actual FFT/crop→97440-byte RX7.2x grid，非 deployed-image／RF 驗證。主線 carrier/BW、frozen RTL 與歷史停用結論均不變。

2026-09-08 [actual FFT/crop grid replay](../research/helix_rx6_shadow_chain_20260904/packet_sync_gap_hold_ab/full_slot_alignment/ofdm_grid/REPORT.md) 已確認同一 candidate／10392／single-PSS simulation fixture 的 **14×1740 complex grid、97440 bytes、最後word TLAST PASS**，target 逐段資料核對相符；沒有變更 frozen RTL。另發現 dirty hard-reset 的內部 retained-valid 與兩拍 assertion-edge crop/grid，保留為 reset/export-impact OPEN；尚不能推論實板 transport 可見，原 aggregate mapping=false 不覆寫。此進展是離線除錯分支推進至主線的 RX7.2x grid 邊界，非 Host decode／live baseline。後續可核對 fixture provenance 後做固定 grid 的 Host 離線解碼；actual TX IFS、deployed lineage、transport 及七月 failure 根因界線仍不變。

## 3. Deliverable priority

Mandatory milestone：

```text
P0 arbitrary bytes
  → multi-block HLXAPPV1 transport
  → MP4 exact reconstruction
```

MP4 acceptance 至少包括：

- multi-block transmission；
- sequence、declared length、header／payload CRC；
- deterministic duplicate、missing、out-of-order handling 與 reassembly；
- original SHA-256 與 recovered SHA-256 完全相同；
- `ffprobe` 可解析且 recovered file 可播放。

Sensing／micro-Doppler 是 MP4 完成後的 thesis PoC。它仍是期望成果，但不得再阻塞 MP4，也不得把單一 RX7.2x grid 誤當成已具備 coherent slow-time sensing contract。

## 4. Explicit change to previous roadmaps

### 4.1 Precedence rule

自 2026-09-03 起，若本文件與 [`HELIX_EVIDENCE_DRIVEN_STAGE_GATES_20260902.md`](HELIX_EVIDENCE_DRIVEN_STAGE_GATES_20260902.md) 的 active sequencing、split selection 或 promotion criteria 衝突，以本 decision ID `HELIX-ADR-20260903-EXACT4900-RX72X` 為準。舊文件繼續作為 2026-09-02 當時狀態、evidence contract 與歷史決策的不可變紀錄，不應被回寫成彷彿當時已採用本 pivot。

### 4.2 Clauses superseded or reclassified

| 2026-09-02 stage-gate clause | 2026-09-03 disposition |
| --- | --- |
| G1 將 2.4 GHz RX6 `3×20` diagnostic 與 `5×20` confirmation設為前進條件 | **Reclassified as optional RX6 diagnostic track.** G1 不再是 exact-4900、P0、MP4 或 sensing 的 blocking gate。若未來重開，須遵守 RX6 defect record，而非自動續跑。 |
| G2 entry criteria 的「G1通過」 | **Superseded.** exact-4900 entry 改為本文件 A1 Host-only PASS + 另行授權且通過的 A2 TX-off／RF path safety gate。 |
| G2 固定 `TX7.2x→RX6` | **Superseded.** Active candidate 改為 `TX7.2x→RX7.2x grid + Host receiver`；RX6只保留 optional comparison。 |
| G2 的一次 smoke與 `4P9_CONDUCTED_BRINGUP_PASS` 語意 | **Refined.** B1 使用 `1 priming + 5 measured`；即使 strict PASS，也只支持 candidate smoke。通過三個獨立 cold-boot／session `1+5` 後才可升格 canonical exact-4900 baseline。 |
| G3 要求先 `3×20`、再 mandatory `5×20` 才完成 formal reproducibility | **Partially superseded.** `3 independent sessions ×20` 全過即可建立目前規劃的 formal reproducibility claim；`5×20` 改為依 advisor／論文可信度需求事先決定，不再自動阻塞 MP4。 |
| G3 的 RX observability signature若被解讀為 RX6-specific receipt | **Superseded for active path.** 改採 RX7.2x grid contract、Host receiver、DMRS／CFR／EVM、tail-health與 transport receipt；RX6 observable不是 mainline exit criterion。 |
| G4 controlled OTA 排在 G5 P0、G6 MP4 前 | **Superseded for delivery priority.** Conducted P0／MP4 是 mandatory mainline；OTA 與 sensing 排到 MP4 後，除非 project owner另立決策。 |

### 4.3 Rules retained

除上表外，本決策保留舊 stage-gate 的 evidence discipline、安全要求與歷史結果語意。特別是：

- 任何要求先把 RX6 做成 deterministic baseline，才能進 exact-4900、P0、MP4 或 sensing 的依賴，改由本文件的 RX7.2x + Host candidate mainline 取代。
- Host-only P0／MP4 development 可與 A1 平行，不需等 B2 formal `3×20` 才開始；live P0／MP4 仍須先通過 B1 與三個獨立 cold-boot／session 的 strict qualification。
- 2026-09-02 stage-gate 與較早 roadmap 的歷史 evidence、debugging rules 及 negative results全部保留；與上述 dependency 相衝突的 active sequencing 由本決策 supersede。
- exact 4.900 GHz carrier policy、fail-closed provenance、一次只改一個變因與失敗 evidence 不可刪除等規則繼續有效。Live 授權粒度改由第 4.4 節的 bounded-campaign addendum 管理；不再以每個 command、packet、run或analysis step逐次請示。

本決策不改寫或刪除舊文件，以保留決策演進與研究歷史。

### 4.4 Authorization-granularity addendum：bounded experiment campaign

本 addendum 由 project owner 在原 decision 後明確提出，自該訊息起優先於本文件與舊 runbook 中「每階段／每次 run／one-shot 個別授權」的操作語句。它只改變授權粒度，不降低 RF safety、immutable provenance、acceptance、fail-stop或歷史保存要求，也**不構成任何 campaign 的執行批准**。

```text
Authorization unit = ONE VERSIONED BOUNDED EXPERIMENT CAMPAIGN
Current approved live campaign = NONE
```

每份待批准 campaign 必須在執行前固定並可供人工及 machine gate 檢查：

- campaign ID／version、目的、開始條件、完成條件與有效範圍；
- carrier、BW mode、`n_re`、modulation、code rate、TX/RX split及conducted／OTA類型；
- SMA ports、實體路徑、DC block、衰減值下限，以及BOOT／runner／profile／waveform／decoder／analyzer identities；
- preflight、TX/RX sequence、最大TX trigger數、session／run／packet／independent-repetition數；
- capture、decode、BER／CRC／EVM／DMRS、evidence collection與final report步驟；
- strict failure分類、stop condition、是否允許完成已預先批准的獨立 repetitions，以及禁止的retry／參數變更；
- 不可覆寫的result root、manifest／receipt schema與campaign authorization binding。

Project owner 明確批准該完整範圍後，Codex可連續完成其中列明的preflight、TX/RX、固定repetitions、capture、decoding、analysis、evidence與report；不得對每個command、packet、run或analysis step重複要求批准。

只有下列scope change／hazard／boundary事件需要停止並重新詢問：

- 改變carrier frequency，或改變BW mode、`n_re`、modulation、code rate、functional split；
- 在conducted與OTA之間切換，或改變SMA port／實體接線；
- 降低衰減或移除衰減器；
- 改變`BOOT.bin`、bitstream、XSA或Vitis app；
- 進入RTL／Vivado debugging或destructive cleanup；
- 執行campaign未列明的retry、新實驗假設或額外repetition；
- 發現可能危害ADC、DAC、RFSoC或Host的條件；
- 實際結果越過campaign預先定義的stop condition。

在已批准範圍內，啟動既有runner、執行預定packet／run、建立output directory、保存capture／manifest／log、執行既有decoder／analyzer、讀取NIC／socket counters、計算metrics及產生正式摘要均不需重新詢問。

若需要project owner手動開關ZCU208、接線、更換衰減器或確認天線／SMA port，Codex只需清楚提出physical-action checkpoint。若完成後仍符合原campaign，這不是重新授權，確認完成即可繼續。

Strict failure時必須立即停止該repetition及後續未獲准的hardware動作，保存完整evidence並依預定規則分類；既有capture的offline decode、analysis、evidence collection與final fail report仍屬原campaign，不需重新批准。不得自行改參數、切換frequency／split／attenuation、進Vivado或重跑失敗的repetition。預設不再TX；只有campaign manifest已明列固定、相互獨立的repetitions及failure後continuation語意時，才能在不改參數下完成剩餘的預批准repetitions。超出該數量或語意必須重新詢問。

後續授權以四個互相獨立的campaign為建議粒度：

| Campaign | Bounded scope |
| --- | --- |
| A. Exact-4900 Conducted Smoke Campaign | Exact-4900 conducted preflight、B1 `1+5`、capture、decode、metrics、evidence與report |
| B. Exact-4900 Reproducibility Campaign | 預先固定的cold-session與formal repetitions；不得臨時追加樣本數 |
| C. P0 / MP4 Conducted Campaign | P0 arbitrary bytes至short-MP4 exact reconstruction的固定conducted流程 |
| D. Exact-4900 OTA and Sensing Campaign | MP4後另行固定OTA路徑、控制組、動作與sensing acceptance |

Frozen B1 Host policy中的`HELIX_B1_LIVE_APPROVAL_V1`名稱保留以維持歷史與analyzer相容性；未來Campaign A receipt必須另含`authorization_model=HELIX_BOUNDED_CAMPAIGN_V1`、campaign ID／version及完整bounds，且一份receipt涵蓋該campaign，不得轉回per-run token。Machine enforcement應由immutable campaign spec、綁定spec SHA的authorization receipt與append-only runtime budget ledger三者組成；receipt可跨該campaign已列明的stages／repetitions使用，到terminal state或budget耗盡即失效。現有V2 Host-gate receipt不是campaign authorization。

2026-09-08授權／進度補記：project owner要求「做到板子上電驗證前」；[隔離準備版](../research/exact4900_campaign_a_preparation/REPORT.md)已完成固定grid Host decode（CRC1/1、BER0/21504）、Campaign A binary/spec/admission/ledger及45個無network-syscall Host/mock cases，另有10項ledger core checks。這是Host preparation授權，不是live campaign批准；真正approval未簽發，沒有上電驗證、連板或RF。Current source sparse-valid、reset retained-valid、golden內部FSM／live cadence仍未閉合；不以模擬／mock PASS解除風險，也不因此凍結整個主線。下一個hardware步驟是完整Campaign A一次批准後的physical checkpoint與runtime preflight，接著以該campaign既有第一個measured grid作最早外部判別，fail即停，不追加TX或切carrier/BW/split。

同日後續owner批准：[固定Campaign A](../research/exact4900_campaign_a_preparation/OWNER_APPROVAL.json)已完成證據審閱並獲一次性整體批准；bounds與runner/spec SHA不變。目前尚待本次golden cold-boot physical confirmation，Host `enp2s0`無link，尚無live process／board command／TX。這是physical checkpoint，不是要求另一份campaign授權；完成後依同一批准核對actual route並執行既定runtime preflight與bounded 1+5，首個不完整grid即停後續TX。準備歷史、simulation／source/image證據界線及禁止RTL/BOOT變更均保留。

## 5. Active mainline stage order

| Stage | Authorized scope | Exit condition / stop boundary |
| --- | --- | --- |
| Priority 0 | 先保存 writer PID、executable、command line、log head／tail、size、timestamp，再停止 runaway xinstall writer；停止後才另提 cleanup | writer 已停止且證據保存；本決策不授權刪除 log 或全面 cleanup |
| A0 | 僅建立本 scope-pivot record 與 RX6 defect record | 兩份 canonical governance records 完成 |
| A1 | Host-only：exact-4900／BW_LOW／n145／QPSK／rate490 TX7.2x→RX7.2x profile、97,440-byte grid contract、historical replay、Host receiver regression／negative tests；重用 `HLXAPPV1`，建立 Host-decoded TB→P0 adapter | Host-only tests、artifact hashes、positive／negative evidence 與 frozen executable identity 齊全；仍禁止 RF |
| A2 | 另行授權的 TX-off board check：RFDC／NCO readback、PL buffer、HFB physical crosswalk、DC block、attenuator 與 safe-level／link-budget receipt | RF path 與安全 margin 正式閉合；停在 live-TX authorization 前 |
| B1 | Campaign A一次明確批准後，以單一預定衰減值執行preflight、`1 priming + 5 measured`、decode／analysis／report | 無論 PASS／FAIL 都依Campaign A stop rule結束；不得追跑到成功 |
| B2a | Campaign B預先固定三個獨立 cold-boot／session，各 `1+5` | 三組皆 strict PASS 後，才可開始 live P0／short-MP4 integration；session間不逐次請示 |
| B2b | Campaign B可預先納入`3 sessions × 20 measured` | 建立 formal exact-4900 reproducibility claim；未預先納入的`5×20`不得臨時追加 |
| C | Campaign C一次批准：P0 arbitrary bytes → fixed short MP4 | byte-exact、SHA-256、`ffprobe` 與 playback acceptance 全部通過 |
| D | Campaign D一次批准：MP4 後的 OTA 與 sensing PoC | 另立固定範圍與控制組；不得反向阻塞 C |

### B1 strict acceptance contract

- 5/5 complete RX7.2x grids；
- 每個 grid 正好 97,440 bytes，符合預期 12-fragment contract；
- 無 truncation、stale packet、unexpected source、duplicate、socket overflow 或 NIC drop delta；
- 5/5 transport-block CRC pass 且 BER=0；
- 在 runbook 中事先固定 DMRS correlation 與 EVM threshold；
- 額外檢查 symbols 10–13 的 power／EVM／CFR tail health；
- 保存 BOOT、runner、profile、waveform、MAT/reference、analyzer hash，以及 RFDC readback、physical path、衰減值與操作順序。

通過 transport 但 PHY 失敗時，只能依 evidence 分流到 RF／sync／channel、grid health 或 Host-decode contract；不得自動回到 Vivado。

## 6. Preservation and rollback policy

- 所有既有 source、dirty-work evidence、RTL variants、Vivado projects、DCP、timing report、bitstream、XSA、BOOT、SD／燒錄紀錄、UART log、manifest、raw captures 與失敗結果均保留。
- 「保留」不等於「可部署」：negative-WNS、timing-rejected、lineage 不完整或結果失敗的 artifact 必須維持明確狀態標籤。
- 已驗證 golden／rollback BOOT 為：

```text
path:   sdimage/BOOT_directrf_with_pmufw.bin
sha256: 0da7ec420dbfca589da2d805291a90c3e810484370ade65ecd96015a1112793c
role:   GOLDEN / FALLBACK / KEEP
```

- 未來 candidate 不得覆寫或重新命名成 golden path；candidate 與 deployment receipt 必須使用唯一 identity。
- Current `fpga/` tree 或任何較新的 image，不得只因 mtime 較新或曾經燒錄就宣稱 canonical。

## 7. Reopenable FPGA debug track

```text
Track status = DORMANT_REOPENABLE
Current authorization = NONE
```

FPGA debug 不是永久禁止；它被改造成 bounded、evidence-driven 的獨立 track。每個 reopen cycle 都必須：

1. 符合 defect record 的 reopen trigger 與 entry prerequisites；
2. 只有一個問題、一個主要 hypothesis、一個可否證 prediction，以及一個 independent variable；
3. 先做 simulation／offline discriminator，再決定是否進 Vivado 2022.2 implementation；
4. 固定並 hash source snapshot、tool／IP／constraints、command、baseline 與 candidate；
5. post-route timing gate 在 bitstream／XSA／BOOT packaging 前通過；任何 negative WNS candidate 均 `REJECTED / NEVER DEPLOY`；
6. 以 golden BOOT 作 rollback，candidate 使用獨立名稱與 hash；
7. 進入RTL／Vivado debug必須先取得一個版本化、bounded debug campaign授權；批准後可完成其中明列的source edit／build／evidence步驟，但BOOT packaging／SD deployment、board check或live TX若未寫入該campaign，不得由前一步自動推定；
8. 在預先核准的 time／build budget 到期或 stop condition 成立時結束，不占用 MP4 mainline 無上限地追查。

詳細 evidence schema、預設 budget、stop／resolution criteria 見 RX6 defect record。未來其他 FPGA defect 應沿用同一 contract，但不得用本決策直接授權修改。

## 8. Present non-authorizations

截至本決策建立時，以下均未獲授權：

- 修改 RTL、block design、constraints、Vitis firmware、bitstream、XSA 或 BOOT；
- 建立新的 FPGA observability build；
- 啟動 Vivado synthesis／implementation；
- 操作 RFSoC、SD card、RFDC 或發射 RF；
- 使用 0 dB conducted connection；
- 刪除、搬動或覆寫任何歷史 build、燒錄紀錄或 evidence；
- 將 2.4 GHz RX7.2x evidence 宣稱成 exact-4900 evidence；
- 將 candidate workaround 宣稱成 established baseline。

## 9. Decision basis

- [`HELIX_PROJECT_CONSOLIDATION_AUDIT_20260903.md`](../HELIX_PROJECT_CONSOLIDATION_AUDIT_20260903.md)：golden BOOT、Vivado 2022.2、source-lineage 與 rejected-build 現況。
- [`HELIX_PROGRESS_REVIEW_20260817_20260821.md`](HELIX_PROGRESS_REVIEW_20260817_20260821.md)：RX6 intermittent evidence、完整 2,904-byte transport 與 RX7.2x/RX6/RX7.2x historical A/B/A evidence。
- [`HELIX_G0_CONTROL_AND_SEQUENCE_AUDIT_20260902.md`](HELIX_G0_CONTROL_AND_SEQUENCE_AUDIT_20260902.md)：RX6 global-invalid 與 strict-third phenotype 的分流，以及 current observability boundary。
- [`RX6_C3_OFFLINE_ROOT_CAUSE_REVIEW_20260901.md`](RX6_C3_OFFLINE_ROOT_CAUSE_REVIEW_20260901.md)：offline model 能支持與不能支持的 RX6 conclusions。
- [`RX6_LDPC_PASSIVE_OBSERVABILITY_V1_20260902.md`](RX6_LDPC_PASSIVE_OBSERVABILITY_V1_20260902.md)：observability v1/v2 的 negative-WNS rejection evidence。
