# 重建 B 的 RTL 草稿（Codex，未套用）

原樣副本，**沒有套用到 board/**。重建 B 範圍（使用者決定，2026-12-01）：只做時序與 CDC，包括第 7 列、TIMING-7、第 15 列、GPIO；DSP 與 SYSREF 依 Codex CONSTRAINTS.md 判斷，缺板外資料的項目列為 deferred。
計畫見 [docs/VIVADO_REBUILD_B_PLAN_001.md](../../docs/VIVADO_REBUILD_B_PLAN_001.md)，約束草案見 [docs/codex/REBUILD_B_CONSTRAINTS_20261201.md](../../docs/codex/REBUILD_B_CONSTRAINTS_20261201.md)。

| 檔案 | 原檔 | sha256 | 內容 |
|---|---|---|---|
| `ROW7.diff` | `results/codex_rebuild_b_plan_001/ROW7.diff` | ab77c16a05504248c52744ca426c8eebd1044f0e58b1daff33cd25e3143dc2e1 | `stream_manager_rx_owner.legacy_slot_recv` 改成在 UDP clk 用有 reset 的 FF 輸出（CDC 第 7 列）；legacy done 晚一個 UDP 拍（6.4 ns） |
