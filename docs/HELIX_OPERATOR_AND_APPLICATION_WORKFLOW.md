# HELIX 共用人工操作與 P0／MP4 Host 工作流程

本工具提供 `./scripts/helix`。目前完成 **Host-only 實作與離線整合驗證**，不是 RF P0／live MP4 PASS。
既有 Monitor Phase 1.5、硬體、既有 acquisition 時序及歷史 evidence 保持原樣。

## 0. 雙線總進度與 10/7 起執行順序（2026-10-06 更新）

本節記錄 2026/10/06 對話已收斂的工作共識。使用者決定從 **2026/10/07 起，先繼續原本 PTRS candidate 的上板收發驗證；確認目標配置修復與必要回歸後，再做各參數配置排列組合的 XSim 驗證，接續定版實板回歸，最後整合應用線**。這個優先順序取代 10/1 的「CE-only 為平台線唯一活動任務」安排；0.2 保留當時的診斷紀錄與判準。

維持兩條工作線。平台線涵蓋缺陷修復、功能補齊與全面驗收；應用線保留選定配置的交付判準，本次排程將應用整合放在平台驗證之後。指定缺陷仍可在明確範圍內結案，無須等待所有新功能完成。既有展示沿用原操作計畫，新增 campaign 屬展示後的工作。

本節是工作順序與範圍紀錄，尚未建立具體板卡時段、矩陣執行配額或新的實驗結果。實際操作沿用確實適用且有效的既有授權；新增或超出範圍的部署／RF 操作依 0.4 處理。`FRESH016_RX7P2X_CROSS_BOOT_REPRODUCIBILITY_3X3` 保留既有暫緩狀態；全面驗收的重複次數及跨開機設計另於對應任務固定。本次文件更新 actual TX reservations = 0。

| 工作線 | 已確認進度／證據邊界 | 下一件排定工作 | 後續順序與停止點 |
|---|---|---|---|
| 平台修復／擴充／驗證線 | 舊 Fresh016 有 RX6／RX7.3 實板內容失敗紀錄；10/04 PTRS successor 有固定 profile 的局部 RTL＋Host 正向結果及 BOOT artifact，完整 RX6／該候選實板仍待驗證 | **10/7 起繼續原本 PTRS candidate 上板收發驗證**，先完成指定問題與必要回歸 | 若仍失敗，依新證據做下一個有界診斷；目標修復驗收通過後，進入配置矩陣 XSim、功能補齊與定版實板回歸，詳見 0.5 |
| 應用開發線 | Fresh016／exact 4.900 GHz／BW_LOW／SCS30／n145／QPSK 490/1024，TX7.2x→RX7.2x→Host decoder；共用 CLI、assembler、N=1/5/7 與 MP4 offline round-trip 已完成 | 本次排程的應用整合接續平台驗證；既有工具及原順序 A 的準備成果保留 | 選定版本通過應用 profile 回歸後，再做 live smoke、不同 payload RF P0、完整 MP4 重建／SHA／媒體驗證；應用交付有自己的實板證據 |
| n73 配置擴展（排隊，非第三條工作線） | 本共用入口尚未確認 Fresh016／BW_LOW／n73 的完整 profile／waveform／同步／解碼契約 | 待平台矩陣排定；本次未啟動 | 先確認 TX7.2x→RX7.2x，再延伸 RX7.3／RX6；歷史 TX7.3+n73 問題另列 |

### 0.1 應用主線固定原順序 A

沿用相同初始化／設定 → RX-disabled priming → 有效 fragmentation completion barrier 0→1 → enableRX → measured TX → `receive()` 內一次 triggerRX 再 collect；reset/rearm 與 timeout 不變，不自行切換 pre-arm B 或改成初始化一次多筆收發。
SSB 10392、`0xB000A000 bit0`、20 dB conducted 與既定 PHY 保留；barrier 不等於 RF idle。

最新[原順序／pre-arm 配對報告](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/helix_rx7p2x_prearm_paired_ab_001/REPORT.md)
記錄同一 operator-attested Fresh016 session 下 A=3/3、B=3/3，六筆皆固定 payload bit-exact。
此結果不支持必須將 A 改為 B；不代表不同 payload 的 P0、cross-boot 或根因已閉合。
該 campaign 的6個 processes／12次 TX reservations已用完，**不可當作下一個 smoke 的餘額**。
其 `NO_TRANSACTION_LOCAL_SAMPLE_OR_SLOT_ID`、UART僅operator observation等限制維持原記錄；不能用固定payload結果證明已排除priming residual。

[共用工具 Host-only receipt](../results/host_integration/helix_operator_app_integration_001/HOST_ONLY_SHARED_OPERATOR_APP_INTEGRATION_PASS.json)
確認既有27項共用契約、8項live gate契約、21項舊V2契約及各檔案離線重組通過，actual TX=0。
繼續沿用這套工具；frozen Monitor 不修改，另線candidate也不得直接取代應用的BOOT或library。目前共用 live adapter 只接受一筆 measured、總額 2 TX；多 chunk 合成成功及 planned 2N 不代表 multi-payload live 已完成或已獲授權。live smoke 之後才是不同 payload P0，再到完整 MP4 重建與播放；後兩項尚未啟動。

### 0.2 CE-only 歷史查核與可重用判準（2026-10-01）

以下保留 10/1 的查核結果；10/7 起優先順序以第 0 節為準。後續若需 CE-only 作診斷，可重用這些判準。

已找到既有 `experiments/experiment_runner.cpp` 的 CE metadata 路徑與
[`matlab/analyze_runner_rx6_sideinfo.m`](../matlab/analyze_runner_rx6_sideinfo.m)，優先唯讀重用或在修復線副本做最小adapter。
現有analyzer依manifest檢查CE長度、LE int16／Re0 Re1 Im0 Im1 packing與非退化內容；它不是完整時間／符號grid或根因證明。

當時唯讀查核：

- [Fresh016 RX6 exploratory manifest](../results/operator_campaigns/fresh016_rx6_atomic_live_exploratory_1p1_001/run_01/engine/manifest.json)
  及 [bracketed RX6 manifest](../results/operator_campaigns/fresh016_rx6_baseline_qualification_bracketed_1p1_001/run_02_rx6/engine/manifest.json)
  都是4.900 GHz／BW_LOW／n145，但CE、energy、CFO、pre-CE flags皆false，沒有CE檔案。
  **這是未要求CE，不是CE export已失敗。**
- [歷史side-info manifest](../results/rx_observability_20260819/20260819_025125_rx6_same_packet_sideinfo_export_gate_contractfixed_1pkt_rf2400_rxSPLIT6_txSPLIT7_2x/manifest.json)
  有6,960-byte CE，但屬2.4 GHz／BW_HIGH且CE／energy／CFO皆開；不能抵換 Fresh016 BW_LOW CE-only 驗證。
- 本次限定查核尚未定位本任務的 CE-only 專用 runner／campaign 與未消耗 live 授權；既有通用 CE 路徑不等於已封存候選 binary，不推定其他 thread 的授權自動適用。

唯一活動問題必須分開回答：

1. **可用性**：在被授權的目標 BOOT／profile／attempt 下，CE-only是否真有完整metadata，且packing、hash、attempt association、transport與control evidence可信；未收資料、截斷、ACK/data污染須分開記錄。
2. **判別能力**：CE內容能否對實際接收內容差異提供新的、可核對的區分；只有尺寸正確／可畫圖不算有判別力，單一結果也不能推出因果。
3. 結果明列「可用且有受限判別力／可用但資訊不足／本次不可用／待確認」。資訊不足時保留證據，轉向已存在的中間split或replay；不要求補跑相同final-BER來製造分母。

RX6與RX7.3可以共用證據索引與diagnostic方法，但沒有同一transaction對照時，不宣稱兩者同一根因；simulation PASS僅在其fixture範圍成立。CE 可讀或看似正常，不代表後續 EQ／PTRS／demapper／rate recovery／SD-FEC 正確。既有 analyzer 還讀取 energy／CFO 陣列；CE-only 相容性須離線確認，缺值維持 N/A，不增加採集變因。bracket 前後 RX7.2x PASS 不是中間 RX6 上游正確的同交易證明；相同 priming／measured payload 的 attribution limitation 保留。

### 0.3 隔離、板卡互斥與修復驗收

- 每條線只保留表中一個活動任務。開始實作時使用各自可寫的source snapshot／worktree、build、output；記錄來源SHA與最小diff，跨線及frozen artifacts只讀引用。不大規模搬遷既有目錄，不讓兩線同改共用工作樹或覆寫對方產物。
- 同時只能有一條線控制ZCU208；readReg也屬板卡控制範圍，不可與另一線reset、change split或收發並行。本次文件更新不取得board ownership。每次硬體操作前在該任務既有run／authorization紀錄記下owner與session；前一線runner／control clients結束並完成狀態交接後，另一線才能接手；未確認交接不得啟動。沿用既有紀錄，不新建大型管理framework。
- 修復鏈必須保留：可重現失敗案例 → 最小候選改動 → 對應離線測試 → 另行授權的受控live驗證 → RX7.2x／application regression。只有simulation PASS不得宣稱live根因已證明。
- candidate BOOT／library留在修復線，不直接覆寫應用版本；未來promotion／deployment需明確批准、來源身分與回歸結果。
- n73的新路徑成功僅增加該BOOT／profile／split的能力證據，**不等於歷史TX7.3+n73多包mapper問題已修復**。

### 0.4 新授權只在需要時一次列清楚

本輪範圍／優先序指令沒有給新RF配額或新BOOT部署權限。既有有界授權若確實適用且仍有餘額，才在原上限內準備／編譯／離線驗證；已完成campaign不重開。
需新live預算、BOOT部署或實驗變因時，先完成可獨立的Host準備，再一次列出：
**工作線及唯一問題、operator-attested session、候選身分、固定配置及唯一變因、runner／plan hashes、run數、priming／measured與TX總上限、observer／ownership交接、停止條件及清理程序；若涉及部署，再列 BOOT 身分及回復版本**。clean content FAIL 的處置依該有界任務決定；不得將其一律改成 fail-fast。
未獲批准不執行該硬體動作；本指令不授權retry、replacement、sweep或自動部署。

進度依據：

- [共用 CLI／assembler 離線整合結果](../results/host_integration/helix_operator_app_integration_001/REPORT.md)：P0 5 chunks、MP4 2 chunks 重建 SHA exact；全部 offline，沒有 RF P0／live MP4 PASS。
- [Fresh016 原順序 A／pre-arm B 對照](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/helix_rx7p2x_prearm_paired_ab_001/REPORT.md)：A 3/3、B 3/3，僅同 session 固定 payload。
- [RX6 bracket 結果](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/fresh016_rx6_baseline_qualification_bracketed_1p1_001/REPORT.md)：PASS → CLEAN_CONTENT_FAIL → PASS；3 processes／6 TX 已用完。RX6 CB0 PASS、CB1/CB2 FAIL，BER 4830/21504。
- [RX7.3 既有錯誤分布](../research/exact4900_candidate_fix/build_abr_cc_successor/reports/fresh_016_rx73_symbol_valid_offline_review_001/REPORT.md)：nominal symbol 5 起大量錯誤、valid mask 一致；未定位同交易 causal origin。
- [歷史 n73／TX7.3 問題](HELIX_PROGRESS_REPORT_20260710_TO_20260803.md)：2.4 GHz 歷史對照，不能當作 Fresh016／BW_LOW 新配置已驗證。

### 0.5 指定修復到平台總驗收的工作安排

**第一階段：原 PTRS candidate 上板收發驗證。** 接續已準備的固定 profile 與操作流程，確認接收完整性、CRC／BER、payload 及必要的受影響路徑回歸。候選為 `FRESH016_RX6_PTRS_DICTIONARY_SUCCESSOR_001`，BOOT SHA-256 為 `94f36a5a2841d911beb41ef7e97997624141bd61d2c8c33bcf7e1c4b3b44f906`；完整來源見 [10/04 packaging 報告](../research/exact4900_candidate_fix/build_abr_cc_successor/reports/rx6_ptrs_fixed_profile_boot_compatibility_and_packaging_001/REPORT.md)。檔案身分與實板正在執行的映像身分分別記錄。

[10/03 qualification](../research/exact4900_candidate_fix/build_abr_cc_successor/reports/rx6_ptrs_dictionary_fixed_profile_repair_qualification_001/REPORT.md) 的範圍是 BW_LOW／QPSK／n145／490/1024 固定 profile、343 個 PTRS 字典表項修正、66 拍 symbol gap 及同一 DUT 的兩個 reset epochs。修正後 LLR 經固定 Host decoder 得到 TB CRC PASS、payload errors `0/21504`；CE／MMSE 與解碼仍含 Host 模型，未驗證完整 FPGA RX6／AMD SD-FEC、其他 profile 或實體冷開機。舊版本實板失敗與新候選局部通過／實板待驗證分開記錄。

10/7 的第一件事限定為原 PTRS successor、exact 4.900 GHz／BW_LOW／QPSK／n145／490/1024 的收發驗證及必要對照；高階 QAM、BW_HIGH 與全面 split 掃描接續第二階段。通過該任務預先固定的驗收條件後，封存可追溯的 **reference version**，綁定 BOOT SHA、source commit／overlay 與實際 build inputs、profile／waveform、XSim receipts、實板 run／session 及結果。後續改版記錄其明確 successor 關係。Reference 的資格限於已測條件，不由一次成功自動延伸為跨開機或全配置可重現；此 reference 封存目前仍待實板驗收。

**第二階段：各配置的 XSim 矩陣與功能補齊。** 目標涵蓋 QPSK／16QAM／64QAM／256QAM、code rate、BW_LOW／BW_HIGH、TX split 與 RX split 的組合；具體 rate 清單、split 配對及其他 profile 維度在執行前固定。目標內尚未實作的組合保留為待開發／待整合，不能算通過或直接刪除。M-QAM 先稽核既有 IP 的完整性、modulation 設定、LLR 排列／尺度／數量、握手、封包邊界與 LDPC 接口，再決定重用與整合範圍。

大規模執行前先固定 target capability matrix 與各 cell 的設計 contract。能力狀態（例如已實作、`CAPABILITY_PENDING`、contract 待確認）與驗證狀態（可模擬、未測、局部／整合模擬結果、待實板／實板結果）分欄記錄。尚未整合 M-QAM 的 cell 不用 QPSK-only 路徑反覆累積功能 FAIL；若判定組合不合法或不列入目標，需記錄設計依據與目標範圍決策，不能把未實作當作不合法而省略。完整覆蓋指已定義的目標矩陣與測試情境。

每個 profile 核對 waveform、reference、pilot／PTRS 字典及選擇邏輯，再按 DUT 範圍驗證數值、順序、數量與邊界；加入必要的 sparse-valid、backpressure、連續封包、reset/rearm 與配置切換情境。共用 RX 前端驗證使用相應時域輸入；局部後段 replay 明列輸入邊界、Host 替代模型與未覆蓋區段。各段局部 PASS 不自動合併成完整接收鏈 PASS。

XSim 先分層檢查 profile／dictionary／pilot、BW 資料節奏、split routing／byte contract、demapper／LLR、LDPC interface，再涵蓋 READY／backpressure、reset／rearm、multi-packet continuity 與 configuration switching，最後完成 full-chain integration。每批有有限 case 清單、完成／停止點與可接續進度；失敗定位到 stage 後再展開相關 transaction／waveform。

固定 fixture、獨立預期結果、判定器、DUT／source hashes、有限 case 清單及結果摘要，交由腳本批次執行並保留進度。分析集中在失敗與首次分歧；改版依影響範圍重跑，避免每個 case 重新人工判讀全部 log。可重用測試資產，不能將舊 BOOT 的 PASS 標籤直接移植到新版本。時間與 token 成本依實際案例及失敗情況記錄，目前不承諾總工期或加速比例。

每個 case／stage 的小型結構化 receipt 規劃保存：`case_id`／attempt、BOOT／source／build identity、profile（TX/RX split、modulation、rate、BW）、fixture／golden hash、DUT 與模型邊界、simulation stage／結果／分類原因、expected／observed tokens、CRC／BER 及分母、first divergence cycle／signal、artifact paths／log hashes。未測或不適用的 CRC／BER 等欄位標示 null／N/A 與原因，不能填 0 冒充通過；工具失敗與 DUT 功能失敗分開分類。總表按版本與驗證 stage 列出 PASS／FAIL／BLOCKED／NOT_RUN、目標總數與覆蓋分母，保留 blocked／未測項。日常先讀 summary 與失敗 receipts，需要定位才讀完整 logs；本節僅定義後續輸出需求，尚未建立 runner、receipt schema 或矩陣執行結果。

**第三階段：定版實板回歸與完整通訊驗收。** 新的 live-RF carrier 固定 exact **4.900 GHz**，BW、modulation、rate 與 split 依目標矩陣驗證。最終結果對應同一明確交付版本及各 case 的指定操作條件，分別記錄接收完整性、CRC／BER、payload 正確性與重複性。數位功能正確與 RF 可工作範圍分開量測；模擬通過不能抵換對應實板證據，重複次數與門檻於任務執行前決定。

通過相應 XSim 驗證後，先選能檢查共用路徑與配置邊界的代表 cases 上板，再完成最終目標矩陣的實板 campaign。代表案例的成功只支持其覆蓋範圍，其他目標案例持續保留待驗證。

**第四階段：應用線整合。** 候選版本通過應用所需 profile 的回歸後，再評估切換 BOOT／library，接續不同 payload RF P0 與 MP4。完成條件須包含從實際接收資料解碼、CRC／chunk identity、重組、SHA-256、媒體檢查及播放所需證據；固定 payload 成功與離線 round-trip 不抵換 RF MP4 驗收。

### 0.6 任務邊界與三個成果里程碑

| 成果 | 完成意義 |
|---|---|
| 指定缺陷修復 | 在指定版本、profile 與操作條件下，原失敗已修復且必要回歸通過；其他功能仍可保留待辦 |
| 應用交付 | 選定配置下，不同 payload／MP4 經 RF 接收並正確重建、驗證 |
| 平台全面驗收 | 最終版本完成目標 modulation × rate × BW × TX/RX split 矩陣與定義條件 |

每次任務只固定四項：**唯一問題、版本與證據、完成／停止條件、影響範圍與回歸**。診斷型任務取得能區分假說的證據即可結束，CRC 仍 FAIL 時不得稱通訊已修復；修復型任務驗證目標缺陷及受影響路徑；交付型任務對完整矩陣負責。共用同步、reset、filter 或資料路由的改動須按影響擴大回歸，不能用改動行數代替影響分析。

新增目標不撤回已成立的局部成果；未測案例仍保留未測。新增實驗若反駁原結案範圍，再重開相關缺陷。兩線各自保留版本、build 與輸出；板卡輪流使用，可離線的工作交錯進行。有界任務完成或達停止點後釋放板卡，應用整合階段保留自己的操作時段；具體時間表尚待安排。

### 0.7 本次討論確認的歷史與架構解讀

- 7/22 P01 是接收 **60/60**、CRC **59/60**，第三輪有 `3531/430080` wrong bits；不是少收到一包。歷史 reproducible／baseline claim 已撤回，見 [歷史證據索引](HISTORICAL_EVIDENCE_INDEX.md)。
- 7 月 TX-side warm-up 與目前原順序 A 的 RX-disabled priming 都在 `enableRX` 前發送；完整流程仍須逐 run 比較初始化、barrier、settle、rearm 與 trigger 順序。completion barrier 不等於 RF idle，也未證明沒有 priming residual；文字更正不改操作順序，見 [7 月週報](WEEKLY_EXPERIMENT_REPORT_20260720_20260724.md) 與 0.1。
- HELIX LOW／HIGH 使用固定 2048 點 FFT／IFFT 與可旁路的 ×8 filter；LOW 的有效 OFDM 取樣率由 491.52 降至 61.44 MS/s，以有效資料節奏承接，不能將其解讀成 FPGA clock 必定除以 8。這是本架構選擇，並非所有 30 kHz SCS 設計都必須降採樣，見 [BW 路徑稽核](BW_MODE_LOW_SSB_CP_SLOT_FILTER_AUDIT_20260729.md)。
- 現行 instantiate 的 FPGA demapper 是 QPSK-only；[M-QAM wrapper](../fpga/IP_REPO/IP_demapper_M_QAM_5G_IP/src/demapper_M_QAM_wrp.vhd)、HLS RTL 與 MODORDER 暫存器構成可稽核的候選，尚未證明整合可用。第 51 頁高階 QAM 的 RX7.2x／Host 解碼結果不能證明 RX6 高階 QAM 已支援；該 Host 路徑的失敗也不能全部歸因於 FPGA QPSK-only，見 [歷史能力稽核](OTA_AND_SENSING_NEXT_PLAN_20260718.md)。

## 1. 共用架構與重用範圍

```text
scripts/helix
  └─ waveform_catalog.json → resolved profile → sealed plan
       └─ run (dry-run / mock / synthetic / historical replay / separately authorized live)
            └─ immutable run manifest + raw + transport + provenance
                 └─ rx_split decoder dispatcher → analysis revision
                      ├─ CRC / BER / EVM / CFR / raw & equalized plots
                      └─ HLXAPPV1 V3 receipt → assembler → SHA → media validation → explicit play
```

| 需求 | 重用實作 | 原缺口 | 最小整合 |
|---|---|---|---|
| 參數、波形與 TBS | `experiments/waveform_catalog.json`、`build_waveform_catalog.helix_rx6_model`、MATLAB `nrTBS/nrDLSCHInfo` | 缺少共同 frozen configuration | 擴充同一 catalog；MATLAB 推導與既有 Host 模型交叉檢查，衝突拒絕 |
| 一般 1+1 acquisition | 已封存 10392 runner、completion-barrier core、既有 SDK/library | 舊 executable 綁定已結束 campaign | 新 plan/authorization broker 與薄 C++ adapter；既有 Hardware/Mock/acquire 函式不改 |
| RX7.2x decode | `p0_decode_rx7_2x.m`／`analyze_runner_split7_2x.m` 的接收算法 | 固定 P0 wrapper、配置未集中 | 新 `matlab/helix_host_backend.m` 參數化 wrapper；接收數值核心不改，按實際 TBS/C 匯出 TB |
| 其他 split | `analyze_runner_split6.m`、`analyze_rx8_visibility.py` | 沒有統一 dispatch/status | 既有 backend 薄包裝；RX8 只有歷史 bounded visibility，沒有 TB decoder |
| arbitrary bytes | `helix_p0_protocol.py` framing、CRC、anti-copy assembler、AtomicCampaign；原 RX7 adapter 的身分契約 | 舊 V1/V2 固定用途、五塊入口 | 新 **HLXAPPV1_SHARED_RECEIPT_V3**，保留 V1/V2 與原 tests，不移除其檢查 |
| Monitor 相容與圖表 | 已有 manifest/raw/analysis/channel MAT layout、唯讀 `CanonicalReaders` | generic normalized output | 第一份分析在 `analysis/split7_2x`，提供 summary/channel MAT；另產生靜態 PNG，不改 Monitor |
| MP4 | 同一 application bytes 流程、環境既有媒體工具 | 缺檔案/media wrapper | MP4 當 opaque bytes；完整重組、驗證後才能要求播放 |

主要程式集中在 `scripts/helix_host/`。不新增另一套 HELIX UDP receiver。

## 2. 環境與支援狀態

在專案根目錄執行。使用既有 Python 3.10、MATLAB `/usr/local/MATLAB/R2025b` 與 5G Toolbox；圖表使用已安裝 numpy/matplotlib。工具不安裝依賴。
`help/profiles/run --dry-run` 不需要板卡；產生 waveform 與 RX7.2x decode 需要 MATLAB。

```bash
cd /home/lab609/HELIX_Project_My_Develope
./scripts/helix --help
./scripts/helix profiles list
```

TX/RX split 分開解析，接受 `7.2x`、`6`、`8` 等名稱及既有 `SPLIT...` 名稱。
接受名稱不表示任意組合都有完整 contract。

後續矩陣的每個 case 以 BOOT／source 身分、profile、TX/RX split 為識別，分開記錄能力狀態與驗證狀態；各 PASS 附 DUT、fixture／模型、實板條件及分母。下表保留共用工具既有能力與各版本的證據邊界。

| 組合／版本／能力 | 能力狀態與既有離線證據 | 驗證狀態與 live scope／限制 |
|---|---|---|
| QPSK n145、TX7.2x→RX7.2x（應用主線） | generation、1740×14、97,440 B、TBS2688 B、3 CB、synthetic decode及檔案重組 PASS；歷史 RF replay CRC PASS | 封存 Fresh016 runner 有同 session A/B 及 RX6 bracket 前後 PASS；共用 adapter 尚未 live smoke，不能外推不同 payload、跨 boot 或 MP4 RF PASS |
| 共用 CLI／P0／MP4 | prepare→synthetic run→decode→assemble→verify 已通；不同 5-chunk P0 及 2-chunk MP4 SHA exact | actual TX=0；MP4 自動 video decode 已通，ffprobe/ffmpeg SKIP、audio NOT_TESTED、人工播放 NOT_RUN；下一步為 live smoke 準備，工具不重寫 |
| TX7.2x→RX6、QPSK n145（舊 Fresh016） | 已有固定 2,904 B／1 datagram parser、CRC／有效位元 BER、padding 分離與 payload SHA | Fresh016 bracket 中 RX6 CLEAN_CONTENT_FAIL，CB [PASS, FAIL, FAIL]、BER 0.224609375；這是舊版本結果，不能寫成新 PTRS candidate 已實板失敗 |
| RX6 PTRS successor、固定 BW_LOW／QPSK／n145／490（BOOT 身分見 0.5） | 已有接收路徑及 343 表項局部修正；candidate BOOT 已產生 | 局部 RTL＋Host bridge 通過，完整 FPGA RX6／SD-FEC 與該候選實板仍待驗證；10/7 起優先接續原上板任務 |
| 高階 QAM RX6／RX7.3 目標路徑 | 目標內；已有 M-QAM artifact，待相容性稽核與功能整合 | 尚無該整合路徑通過證據；本次未新增 M-QAM 模擬或整合，現行 FPGA QPSK-only 路徑不視為已支援 |
| RX6 CE-only side-info | 需沿用既定入口確認資料 contract、來源關聯與對 data/control 的影響；歷史 side-info 不自動等於 Fresh016 可用 | 目前沒有本次可用性／判別能力 PASS；不由 CE 正常推論後續數值正確，不以 final BER 重複測試替代觀測 |
| QPSK n73（下一配置擴展） | 先核對 Fresh016／BW_LOW／TX7.2x→RX7.2x 的 waveform、尺寸、TBS／CB 與 decoder contract | 尚未在此路徑資格化；先 RX7.2x，再 RX7.3／RX6。歷史 TX7.3+n73 問題另列，無修復 claim |
| QPSK n100、TX7.2x→RX7.2x | 1200×14、67,200 B、TBS1857 B、2 CB；實際生成／synthetic decode CRC PASS、BER0 | LOW 公開 PHY 由 catalog MAT 推導；SSB timing、10392、priming、硬體契約未資格化；HLXAPPV1 application 不支援此 TBS |
| 16QAM n145 | MAT 的 TBS/encoding 推導可執行；catalog MAT 與 TX text 量化契約不符，plan fail-closed | `WAVEFORM_CONTRACT_CONFLICT`，沒有調整 rounding 以繞過；沒有宣稱 offline/live validated |
| 64QAM n145 | 同樣發現 MAT/TX text 量化契約不符，拒絕 plan | 同上 |
| TX8→RX6、QPSK n145 | 獨立 split plan、RX6 2,904 B、LE uint16／每字 LSB-first；mock NO DATA 與既有 RX6 decoder dispatch 通過 | TX8 使用 catalog fixed artifact，BW_LOW TX8 waveform/timing 未資格化；RX6 現有 decoder 不輸出本 application 所需 TB receipt |
| 歷史 RX6 capture | 既有 analyzer 離線 replay，可如實保留 CRC FAIL | 原始 evidence 唯讀；修復限隔離 candidate。normalized BER 在沒有獨立配對 reference 時 N/A |
| 歷史 RX8 capture | 可 dispatch 既有 bounded visibility analyzer；只接受原 123,792 B contract | 本輪沒有 RX8 decoder／GUI／實驗；無本輪 RX8 capture PASS |
| RX7.3 | 既有診斷 runner／固定 parser／symbol-valid 離線分析可重用；目前共用 CLI 無 general adapter | 已有 Fresh016 CLEAN_CONTENT_FAIL，與 RX6 共用診斷但不預設同因；本次不啟動另一 live 任務、不套 RX7.2x 公式 |
| RX7.2 等 | 明確 unsupported reason | 缺少本入口可信 size/packing/decoder contract；不自動擴展工作範圍 |

`profiles list` 直接呈現同一 catalog 內的 capabilities、offline check evidence 與限制。
Fresh016／BOOT SHA／session 位於獨立 evidence/authorization；通用 parser 不靠 Fresh016 字串選擇資料格式。

## 3. 一般通訊：plan → run → decode

### 3.1 離線 plan

每個 `--output` 必須是**不存在的新目錄**，省略時自動在 `results/manual_host/` 產生唯一目錄。
以下目錄只是操作範例；再次執行請換新尾碼。

```bash
./scripts/helix plan \
  --profile exact4900_bwlow --modulation QPSK \
  --tx-split 7.2x --rx-split 7.2x --n-re 145 --measured 1 \
  --output results/manual_host/manual_plan_001
```

Terminal 印出 plan path、resolved PHY、schedule、尚未成立的 live prerequisites。
`plan.json` 保存 requested/resolved、public PHY/pilots、TBS/C、RX packing/scale、TX contract、MSS/expected fragments、backend/source SHA、recipe 與預算。MATLAB 推導與現有 Host 模型不一致時拒絕。

Baseline expected fragments 為 `11×8192 + 7328`；n100 是 `8×8192 + 1664`。
這些是**預期契約**，不是已接收到的 UDP datagrams。

### 3.2 本輪允許的執行模式

```bash
# 預設即 dry-run：建立 NO DATA archive；不啟動 acquisition backend
./scripts/helix run --plan results/manual_host/manual_plan_001/plan.json \
  --output results/manual_host/manual_dry_001

# 合成 identity frequency-grid model；不模擬 RF、同步、時間域或 UDP
./scripts/helix run --plan results/manual_host/manual_plan_001/plan.json \
  --synthetic --output results/manual_host/manual_synthetic_001

./scripts/helix decode --run results/manual_host/manual_synthetic_001
```

`--mock` 只建立無 capture 的 archive，適合驗證無資料行為；acquisition 狀態機的六情境 mock 由第 7 節 builder 執行。
`--without-reference` 可產生沒有 post-decode reference 的 synthetic run，此時 CRC 可 PASS、BER 仍 N/A。

### 3.3 歷史資料 replay

可直接指定已存在、帶有 manifest 的原始 runner `engine` 目錄；或含 `engine/manifest.json` 的 run。
工具會在**新的 derived archive** 解碼，不在歷史 evidence 裡寫分析。

```bash
./scripts/helix decode --run \
  results/operator_campaigns/fresh016_live_rx_monitor_phase1p5_nonintrusive_validation_001/run_A_monitor_off/engine
```

若實際歷史 root 另有層級，以該 run 的 `manifest.json` 位置為準。
也可先建立吻合 profile/count 的 plan，執行 `run --plan ... --replay <source> --output <new>`，再 `decode --run <new>`。
只有檔案而沒有可信 manifest/packing/reference 身分的任意 `.bin` 不會被猜成可解碼 grid。

### 3.4 未來另行授權的 live 格式（本輪未執行）

```bash
./scripts/helix run --plan /absolute/path/to/new_plan/plan.json \
  --execute-live --authorization /absolute/path/to/new_approval/AUTHORIZATION.json \
  --output /absolute/path/to/new_live_run
# run 成功後會印出確切 .../run 路徑；使用該路徑
./scripts/helix decode --run /absolute/path/to/new_live_run/run
```

`--execute-live` 只是意圖；單獨使用會在任何 hardware process 前被拒絕。
新授權需包含 exact plan SHA、operator、有效期限、session、exact TX budget，及 SHA-pinned 的 eligibility、session、observers、backend 文件。

- `contract=HELIX_OPERATOR_AUTHORIZATION_V1`、`operator_intent=LIVE_RF_FOR_THIS_PLAN_ONLY`。
- `max_tx_reservations` 必須等於 plan；本版 live adapter 僅接受 baseline、一個 measured、總額2。
- `eligibility` 必須有 `QUALIFIED` 或明確 `EXPLICIT_OPERATOR_GATE_REVISION`、matching requested profile、evidence、approved_by；不能用 Monitor A/B 代替原 cold-boot gate。
- session 必須提供 active_boot、boot_full_path/SHA、boot time、operator、session_id、NIC、20 dB conducted、boot 後無 reboot/reprogram 的 attestation。
- observer 文件必須有正在執行的 UART/PCAP PID/process token、log path/inode、start times、NIC/kernel counters。broker 不自行開第二個 UART reader，也不處理 sudo 密碼。
- backend 必須是新薄 adapter 的 `BACKEND.json`，不是完成 campaign 的 executable。尚須對本次 plan/session 審核；mock review 本身不是 RF authority。
- descriptor 格式為 `{path: 相對文件路徑, size_bytes: 整數, sha256: 完整雜湊}`。authorization descriptor 相對 authorization 目錄；backend 的 executable/review descriptor 相對 BACKEND.json 目錄。
- 授權會在執行前以 exclusive `.consumed` 記錄消耗；失敗後不釋放、不重用、不 retry。

目前多塊 app plan 明列 **每塊獨立 1 priming + 1 measured**：N=5 是 planned10；N=7 是 planned14，並非1+5／1+7。多塊 live invocation 明確拒絕，需未來另外完成 recipe 與 live eligibility。不能將本輪 offline plan 當 RF 授權。
completion barrier 僅表示既有 fragmenter completion 的有效0→1，不是 RF idle。

## 4. P0／arbitrary bytes

```bash
./scripts/helix app prepare --profile exact4900_bwlow \
  --input results/host_integration/helix_operator_app_integration_001/final_roundtrips/p0/prepared/application_inputs/original.bin \
  --kind bytes --output results/manual_host/p0_prepared_001
./scripts/helix run --plan results/manual_host/p0_prepared_001/plan.json \
  --synthetic --output results/manual_host/p0_run_001
./scripts/helix decode --run results/manual_host/p0_run_001
./scripts/helix app assemble --run results/manual_host/p0_run_001
./scripts/helix app verify --run results/manual_host/p0_run_001
```

可換成任意非空 binary file。預設最多256 chunks；`--max-chunks` 可明確調整至4096，仍非 live budget。
HLXAPPV1 固定 TB2688/header64/payload2624，baseline application PHY 固定。
一般工具允許其他 TBS，但 application 會回報 `APPLICATION_CONTRACT_UNSUPPORTED`，不把2624套到其他 profiles。

RX-disabled priming 只保留 planned role。合成流程 actual TX=0、priming capture=null，不餵 assembler。
資料鏈為 raw hash → 實際 LDPC decoded TB → CB/TB CRC → attempt/TB hash → wire chunk identity → assembler。
Post-decode BER reference 與 decoder job 分開；assembler 不需要 TX bytes，隔離測試會刪掉**controlled copy**中的 reference files 再重組。

缺塊／衝突 duplicate／CRC／file ID／attempt／raw或TB hash mismatch 會保留 `.partial/FAILED.json`，不發布 `SUCCESS.json`、FILE_RECEIPT 或正式成功檔案。
亂序按 wire chunk index 重排；完全相同 duplicate 可接受且計數；不做 ARQ／補洞／retry。

## 5. MP4：完整檔案重組、媒體驗證、明確要求後播放

```bash
./scripts/helix app prepare --profile exact4900_bwlow \
  --input results/host_integration/helix_operator_app_integration_001/fixtures/helix_owned_sample.mp4 \
  --kind mp4 --output results/manual_host/mp4_prepared_001
./scripts/helix run --plan results/manual_host/mp4_prepared_001/plan.json \
  --synthetic --output results/manual_host/mp4_run_001
./scripts/helix decode --run results/manual_host/mp4_run_001
./scripts/helix app assemble --run results/manual_host/mp4_run_001
./scripts/helix app verify --run results/manual_host/mp4_run_001
# 只列出 player 命令，不播放
./scripts/helix app play --run results/manual_host/mp4_run_001 --dry-run
# 使用者真的要播放時，才執行以下指令
./scripts/helix app play --run results/manual_host/mp4_run_001
```

產物位於 `application/assembly_<timestamp>/recovered.mp4`，必須先 SHA exact match。
media validation 在輸入與重組後各執行一次：

1. 有 ffprobe 時執行 format/streams 檢查。
2. 有 ffmpeg 時執行完整媒體 decode-to-null。
3. 本機無兩者；本輪使用既有 Chrome 的 pipe protocol，自動將自製無音訊影片解碼至 ended，記錄 frames/duration/drops。沒有新增 server/網路埠或下載影片。
4. Chrome 結果是 **video decode**；ffprobe/ffmpeg 分別 SKIP、audio NOT_TESTED、human playback NOT_RUN。不能互相抵換。
5. 無可用 validator 時記錄 dependency/SKIP；檔案整合仍可完成，但 `app play` 會拒絕未驗證 media。

`app play` 需桌面、已通過 media validation，使用既有 ffplay 或 xdg-open。
成功啟動 player 只記 `PLAYER_LAUNCH_REQUESTED / UNCONFIRMED`，不自動宣稱人工觀看成功。
此 prototype 不實作 H.264/AAC codec、串流、部分檔案播放或自動重傳。

## 6. 歸檔、指標與重解碼

```text
prepared/plan.json + .sha256
         profile/{public_phy.mat,ptrs.mat,phy_contract.json,canonical.tb,canonical_waveform.bin}
         waveforms/ + application_inputs/        # app 才有
run/manifest.json + .sha256
    raw/Packet_N.bin                             # 檔名沿用既有 convention
    transport/ metadata/ logs/ observers/ public/ provenance/ references/
    analysis/split7_2x/summary.json + channel/*.mat + decoded_tbs/*.tb + signal_preview.png
    analysis/revisions/decode_.../               # 再次 decode，不覆寫第一次
    application/assembly_.../FILE_RECEIPT.json + recovered.bin|mp4
```

最初分析保留 Monitor 已支援 layout；後續 revision 不覆蓋 Monitor 已讀過的第一份 summary。
Frozen Monitor 已驗證可讀 raw grid、CFR 與 equalized MAT；V3 的 CRC／BER／decision-directed EVM 在 CLI／JSON 呈現。既有 GUI 的 fixed-decoder scalar schema 未擴張，因此不宣稱 GUI 已顯示全部 V3 指標，也不冒用舊 known-TX EVM 欄位。

原始檔、manifest 與分析關聯均有 SHA；這是完整性檢查，不是防惡意竄改的數位簽章。
plan 會 pin backend；backend 改版後舊 plan 不能默默改用新碼，應重新 resolve/new archive。

normalized summary 分四層：transport／decode／signal analysis／payload verification。
`ARCHIVE_COMPLETE` 只表示檔案齊，不是 decode PASS；decode PASS 不等於 application 重組 PASS。

- CRC 與 BER 分開；BER 只在 raw hash／attempt 對應的 reference 可用後事後計算，否則 N/A。
- EVM 是 **decision-directed、MMSE + PTRS correction 後 RMS EVM**；不要直接與歷史 known-TX EVM 的26%或16%比較。
- raw constellation 與 equalized PDSCH constellation 分別標示。
- CFR 是 Host DMRS estimator 的 magnitude/phase；不推論 ADC/FPGA causal location。
- BW_LOW CFO 持續 N/A；physical calibrated SNR N/A，已有 estimator 值另標其假設。
- synthetic/dry-run/mock actual TX=0，UDP actual datagrams、PCAP、UART 為 N/A，不拿 expected shape 代入。
- historical capture 是 `HISTORICAL_CAPTURE_REPLAY`；合成是 `SYNTHETIC_DIGITAL_PATH_STIMULUS`；未來真實收集才是 `NEW_LIVE_CAPTURE`。
- offline decode 的 actual TX=0 指本次分析操作；歷史 RF transactions 留在 source manifest，不重新計為本輪 TX。

## 7. 軟體回歸／adapter build（全部無板卡）

```bash
python3 -B tests/helix_p0_protocol_tests.py
python3 -B tests/helix_p0_rx7_adapter_tests.py
python3 -B tests/helix_p0_rx7_offline_tests.py \
  --bundle results/host_integration/fresh016_rx7_2x_p0_integration_001/offline_attempt_002/rx \
  --output-directory results/manual_host/v2_contract_001
python3 -B tests/helix_host_contract_tests.py \
  --run results/host_integration/helix_operator_app_integration_001/final_roundtrips/p0/run \
  --plan results/host_integration/helix_operator_app_integration_001/final_roundtrips/p0/prepared/plan.json \
  --output results/manual_host/shared_contract_001
python3 -B tests/helix_host_live_gate_tests.py \
  --plan results/host_integration/helix_operator_app_integration_001/final_roundtrips/one/prepared/plan.json \
  --output results/manual_host/live_gate_contract_001
PYTHONPATH=scripts python3 -B -m helix_host.build_acquisition \
  --output results/manual_host/acquisition_build_001
```

builder 依賴本 checkout 已封存的 runner overlay、object/library 與 hashes，產生新 binary 和 `BACKEND.json`；不執行 live main、不初始化 radio。六個 mock 的 reservation 是 **simulated**，actual TX=0。
若來源不存在或 hash 不同則拒絕，不能以舊 campaign executable 取代。

本輪詳細結果、限制、來源 SHA 與 preservation checks 見
[驗證報告](../results/host_integration/helix_operator_app_integration_001/REPORT.md)。
