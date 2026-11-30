# 重建 C 的 RTL 草稿（Codex，未套用）

這些是 Codex 提出的功能修改 diff，原樣副本，**沒有套用到 board/**。
使用者決定（2026-12-01）：功能修改不放進重建 B，另開重建 C，等 B4 上板後再決定範圍。
報告見 [docs/codex/](../../docs/codex/README.md)。

| 檔案 | 原檔 | sha256 | 內容 |
|---|---|---|---|
| `TX_NATIVE_COLD_QUAL.diff` | `results/codex_f1_mechanism_001/` | fa684df15ee8358b2e9abcaaaa0830c90e4a3fded44822ed12fe8525171fa274 | 只修 TX native：首次 armed 前要求 PS release 連續有效 262,144 拍（約 2.62 ms）。**已被下一列取代**，保留供追溯 |
| `TX_RX_COLD_QUAL.diff` | `results/codex_rebuild_b_plan_001/` | 765de03481f64f491548161b5dc4a69ee703b5cc4afffa79a66448f98336aab2 | 同樣的 cold qual，套在 TX 與 RX（fft）兩個 native lifetime（4 檔） |
| `READY_CSR.diff` | `results/codex_rebuild_b_plan_001/` | 5c648392896483632d13173f3740e4bcb831cb1406f7a2b82971156e19a5f360 | PFS1 新唯讀 word 0xB0030204（run_udp、target release、HPM1 armed、bridge fault、IRQ），HPM1 匯出 PS 域狀態（6 檔）；對應 HW_SW_CONTRACT 第 4 缺口 (b) |

驗證層級：RTL XSim（TX 5/5、RX 11/11、ready CSR 34/34）。沒有子件綜合、整板實作或實板證據。
