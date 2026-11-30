# Codex 審查報告（原樣副本）

以下檔案是 Codex 結果目錄中報告的逐 byte 副本（2026-12-01 複製，SHA 與 Codex 的 SHA256SUMS 相符）。
內文連結是相對於**原結果目錄**的路徑，從本目錄點開會失效；請到原目錄查看收據與 log。

| 本目錄檔名 | 原檔 | sha256 |
|---|---|---|
| `F1_MECHANISM_REPORT_20261130.md` | `results/codex_f1_mechanism_001/REPORT.md` | 76c8ebb15712c486a3c51f8a77a7225b58d63d49def80de38a9b0dcec816bc2c |
| `REBUILD_B_RX_NATIVE_REPORT_20261201.md` | `results/codex_rebuild_b_plan_001/REPORT.md` | af2af851f36e53ca2651fd1423a385b4f01cc1e9defdb50ac0e04a22535a4c9c |
| `REBUILD_B_CONSTRAINTS_20261201.md` | `results/codex_rebuild_b_plan_001/CONSTRAINTS.md` | 11898ebc1504e436a22a97a573ce5c03f5acb3c48787281dda37dd6c5be837eb |

重點：
- **F1 機制**：在整合 RTL 模型中，舊 FSBL 的第一個短高脈衝讓 TX native 設定介面進入有效期，接著的低脈衝讓 TX profile 記下 `F_RESET`，經 TX owner／ATB OR 送到 watchdog `F_REQUEST`，鎖住 emergency（su=0x53470130）。改成 F1 單次釋放後，逐值重現 B3（0x53470100 → 0x53470101）。實板上最先動作的子來源沒有量到。
- **RX native**：舊 FSBL 也會讓 RX 設定路徑失效，ADC 早起時產生 FCG1 fault，晚起時 FCG1 讀不到。只修 TX 不夠，所以修正要 TX＋RX 一起（`firmware/rebuild_c_drafts/TX_RX_COLD_QUAL.diff`）。
- **PFS1 ready CSR 草稿**（0xB0030204）：只適用新映像。在 A 與沿用 A 的 B4 上讀這個位址會 SLVERR，並鎖住 local fault，**不可在舊映像探測**。
- **B4**：報告沒有提出「要先換 PL 才能測 B4」的新依賴。

使用者決定（2026-12-01）：重建 B 只做時序與 CDC（含第 7 列 RTL，`firmware/rebuild_b_drafts/ROW7.diff`）；cold qual 與 ready CSR 等功能修改歸到重建 C，等 B4 上板後再定。

### 2026-12-01 追加（B4／B4.1 審查與重建 B）

| 本目錄檔名 | 原檔 | sha256 |
|---|---|---|
| `B4_REVIEW_20261201.md` | `results/codex_b4_review_001/REVIEW.md`（B4 c806b2f7：不可上板） | f99c7a8b4801e8a9a4c2bb9c8f9ecfedcde786a443394afa00485e336c8d0bae |
| `B41_REVIEW_20261201.md` | `results/codex_b4_review_002/REVIEW.md`（B4.1 97083f92：有條件可上板；建置者同一方，非獨立） | 5f53163600b6ff645796669ce0910b69871269c80ad7c8dfe0bbda66a4645bb2 |
| `REBUILD_B_PLAN_REVIEW_20261201.md` | `results/codex_b4_review_002/REBUILD_B.md`（重建 B 定稿審查） | c59135a653a2c2a537d15f02051b09404e6c0ba8b8a44a8458d116f1ad849556 |
| `REBUILD_B_SIGNOFF_20261201.md` | `results/codex_rebuild_b_signoff_001/REPORT.md`（B002 整板驗收，18/19） | 56ffe2f39b92451295d67a15dd97cc214fe33b4af9a4158becc29641ece82f90 |
| `REBUILD_C_PLAN_20261201.md` | `results/codex_rebuild_c_plan_001/PLAN.md`（重建 C 設計與驗收計畫，起點 B002；尚未執行） | bc92bcc3ddaa597e90a379bd0ca27af050becd981b7e4a90dd5d85c16427d889 |

B4.1 的獨立複審見 [../B41_REVIEW_CLAUDE_20261201.md](../B41_REVIEW_CLAUDE_20261201.md)（`results/claude_b41_review_001/REVIEW.md` 的原樣副本，證據在原目錄的 evidence/）。
