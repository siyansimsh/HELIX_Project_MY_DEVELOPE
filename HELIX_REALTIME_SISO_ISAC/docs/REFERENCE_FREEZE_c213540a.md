# 現行參考版本凍結清單 — c213540a（重建 A）

日期：2026-11-25。使用者同意將重建 A 的 `final.dcp` 升格為現行參考版本；前一版 5f290515 改為回退版本（[REFERENCE_FREEZE_5f290515.md](REFERENCE_FREEZE_5f290515.md)）。重建 A 的內容：PFS1 watchdog W-a（12,500,000 cycles）、S0-1 的 F2 修正（PFS1 與 HPM1）、veto B 關卡。計畫與執行紀錄見 [VIVADO_REBUILD_A_PLAN_001.md](VIVADO_REBUILD_A_PLAN_001.md)。

> **W-a 實際值以網表為準。** 重建 A 用文字替換改了 PFS1 wrapper，link 沿用舊專案的複本（BD 仍是 96）。從這個 DCP 匯出的 XSA／hwh 中，`helix_pfs1_0` 的 `WATCHDOG_TIMEOUT_CYCLES` **可能仍顯示 96**；網表實際是 **12,500,000（約 100 ms）**：網表 XSim 實測最後一次心跳到 F_TIMEOUT 為 **12,500,003.85 個 monitor 週期**（12,500,000 加上同步延遲；主線 `rebuild_a_netcheck_003_judged_001` 與韌體對話 `pfs1_f2_netlist_rebuild_a_001` B9 兩份結果一致）。韌體（config_009、stage0_probe）必須使用自己的常數 12,500,000，不得從 hwh 或 xparameters 讀這個值；看到 hwh 顯示 96 不代表建置錯誤。

> **waiver：** 建置時的 closure.xdc 已含 21 筆 waiver（CDC-7＋20 筆），所以這個 DCP 本身帶著它們（5f290515 沒有）。重建 A 另加的 2 筆（`rebuild_a_cdc_waivers.xdc`）是在關卡階段才套用的，CDC 檢查時必須另外讀入，否則 report_cdc 會多出第 2 列改報的那一筆 CDC-12。

## 版本身分

| 項目 | 路徑 | SHA-256 |
| --- | --- | --- |
| **現行參考 DCP** | `results/ps_board_113_integrated_rtl_rebuild_a_003/impl/work/final.dcp` | `c213540ad1737cffcf89255347884d56bac06f1eed46e58d56acb13fb643e4dc` |
| 回退版本 DCP | `results/ps_board_113_integrated_rtl_rebuild_004/impl/work/final.dcp` | `5f29051512e6e29a0d17547aa63e28c9cd8212d36c8aeba7322e6811e1e5a4fb` |
| 建置收據 | `results/ps_board_113_integrated_rtl_rebuild_a_003/RECEIPT.json` | `990bbb9cf7d09d748ac4e8189a1da404d98a06d0c91163a265f31d35e1eec753` |

## 約束組合

正式重建時：qualified.xdc ＋ closure.xdc（由現行產生器產生：A–E、E2、CDC-7、20 筆 waiver）＋ `rebuild_a_f2_sync.xdc`；CDC 檢查另外讀入 `rebuild_a_cdc_waivers.xdc`。合計 23 筆 waiver。

| 項目 | 路徑 | SHA-256 | 說明 |
| --- | --- | --- | --- |
| qualified.xdc | `results/ps_board_113_integrated_three_first_stages_001/work/qualified.xdc` | `2fbec1dd55fc671390e672b8f10a0ac63125ddaa8296b48608460ded5bec9700` | 三條首級預算 |
| closure.xdc（建置時版本） | `results/ps_board_113_integrated_rtl_rebuild_a_003/impl/work/closure.xdc` | `fa689910596722c75cec9cdc85e89a6d61f60e3f58b5f6c5c3ba654748ecbe05` | A–E、E2、21 筆 waiver，並在檔尾附加 F2 約束 |
| rebuild_a_f2_sync.xdc | `tests/rtl/rtl_rebuild/rebuild_a_f2_sync.xdc` | `8cc5da5ebc4728f7d04f4f73791050b45c9b9747471eb0e22d4c2f71a82a428e` | `pre_qual_sync0_reg[0]/D` datapath-only 8.000 ns、`[1]/D` 6.400 ns（取兩端較短週期）；`ps_qual_release` CLR／PRE false path |
| cdc7_waiver.xdc | `tests/rtl/cdc_reset_closure/cdc7_waiver.xdc` | `30e77cae9b3e7f52ecd03a5f6f38a5bd69125a2f21c7bb4b7d8a4dc66aa7f2d8` | 1 筆 |
| cdc_critical_waivers.xdc | `tests/rtl/cdc_reset_closure/cdc_critical_waivers.xdc` | `a2ac3b1a089173ed2b78a17320e7b1b25e698647e6041c68873c65fdc5263a37` | 20 筆 |
| rebuild_a_cdc_waivers.xdc | `tests/rtl/rtl_rebuild/rebuild_a_cdc_waivers.xdc` | `d15a1ee46022dca63d325df041bd8c949aefb3b3469f7f3a5a546d7b504bca18` | 2 筆：第 2 列在 F2 後改以 `watchdog/sticky_faults_reg[4]` 為代表來源（CDC-12、CDC-10），見 [CDC_CRITICAL_REVIEW_001.md](CDC_CRITICAL_REVIEW_001.md) 補充節 |
| closure.xdc 產生器 | `tests/rtl/cdc_reset_closure/run.py` | `6f536c247259c86880a34e5f1097d0ce435f9a13445c6f03b15a0ae0d4230217` | |

## 子件與網表

| 項目 | 路徑 | SHA-256 |
| --- | --- | --- |
| PFS1 子 DCP（W-a＋F2，2,941 FF） | `results/ps_board_113_integrated_rebuild_a_children_003/helix_pfs1_0/…/native_pfs.dcp`（建置時換入 opt 樹） | `c422128c5f5b46a3c288e2cfe251347c55f015379a3e8c9edd7da1aa36f74268` |
| HPM1 子 DCP（F2，594 FF） | `results/ps_board_113_integrated_rebuild_a_children_003/helix_hpm1_control_0/…/candidate_hpm1.dcp` | `e6c2fea49239717cbd20879cf7e18dfdae7c32893739e3853758048ead4ac809` |
| 原始碼覆蓋層 | `board/rebuild_a/OVERLAY.tsv`（9 項：W-a 3、F2 6；其餘原始碼為 board/MANIFEST） | `6d727f5898f46fde22adcc58a7d09a90474e66574b0d418f76afd87da0e4133f` |
| link＋opt 後網表 | `results/ps_board_113_integrated_rtl_rebuild_a_003/opt/work/CANDIDATE.dcp` | `2f1c163960b5eac72b3e1603a7db2550b67b14eb450d5c44156e02c5058d31d6` |
| BRAM match 後網表 | `results/ps_board_113_integrated_rtl_rebuild_a_003/match/work/BRAM_MATCHED.dcp` | `a6c41f1cbf163d2fbd1f44a572e93f8bf2d76734f914f049e66e823e780dfea0` |
| 其餘 115 個子 DCP | 和 5f290515 相同（opt 樹只換 HPM1、PFS1，換之前核對原檔 577aea17…、a2fcfb40…） | 見 PROVENANCE.json |

## 建置腳本

| 項目 | 路徑 | SHA-256 |
| --- | --- | --- |
| impl 實際執行版本 | `results/ps_board_113_integrated_rtl_rebuild_a_003/impl/work/impl.tcl` | `82e50edc12f826e795e9910d7df470d12ed37b62f43ed284d959b5324909a52a` |
| link 實際執行版本 | `results/ps_board_113_integrated_rtl_rebuild_a_003/opt/work/link_rebuild.tcl` | `4862262e484a945223a94253fa51c327d69ec8660d849d81e22362ed82aca169` |
| BRAM match 實際執行版本 | `results/ps_board_113_integrated_rtl_rebuild_a_003/match/work/match_rebuild.tcl` | `92d59d9c58bfcac4cd9dbb8e8e0466453a1f7f8b886917ae7b7f0e9dbe651800` |
| 建置驅動 | `tests/rtl/rtl_rebuild/rebuild_a.py` | `41ee8e318cb85dce9903e074ebf9e8d1bc04c49b5b2fcea5b9976e87690d0bde` |
| impl 前段 | `tests/rtl/rtl_rebuild/impl_head.tcl` | `d71a5852543ae9af42aee78ce30364e075ea94cd3eb1c5f8eb138fa0656e3917` |
| closure 尾段 | `tests/rtl/cdc_reset_closure/eco.tcl` | `0a262dd2fc1639e9a362a01a72d5627dd68bc3e72f28736fa0f5fee7c0028cfb` |

incremental 參考為 5f290515；首級只重繞 route 後仍為負者。

## 驗證收據

| 收據 | SHA-256 | 內容 |
| --- | --- | --- |
| `results/ps_board_113_integrated_rtl_rebuild_a_003_gates_002/GATES.json` | `b0262d4e86f98c3f433e0b36d7afb3ed3f9239aff43c4a51d341bc027a3353f9` | 9 項關卡 PASS：timing WNS +0.003、TNS 0、違例 0；CDC Critical 只剩第 7 列；veto 3,912 ps；readback；watchdog_windows；F2 約束；F2 端點；age_cycles 32；第 2／3 列名稱 |
| `results/ps_board_113_integrated_rebuild_a_children_003/RECEIPT.json` | `7fced5e7774d93b3fbaac546509fc9b20155cd1a729d6d061a75c79ac87ca13f` | 子件綜合：FF 2,941／594；native.tcl 斷言都沒有觸發 |
| `results/ps_board_113_integrated_rebuild_a_netcheck_003_judged_001/RECEIPT.json` | `713d8f55296c72ff45923b5038c6ed8f6de0a7e30337b3fc90474ba4fe0b8d4d` | 網表常數：時脈邊緣取樣值相同、輸出埠固定 +0.1 ns、W-a 12,500,003.84 週期 |
| `results/pfs1_f2_netlist_rebuild_a_001/RECEIPT_CORRECTION_001.json`（韌體對話） | `54576642774e95adc57985519dbd777350fa1b821bc7f53ce4feb2b4540df322` | F2 實際值案例 B1–B9 在子件網表上通過，B9 W-a 12,500,003.85 週期 |
| `results/ps_board_113_integrated_rebuild_a_regress_002/RECEIPT.json` | `3e486e445442a4a7fc81f4057a8c3757e7fc545eebb90aeed4c22417c473323a` | 7 項回歸（shared_s02＋F2）和韌體對話結果逐行相同 |
| `results/ps_board_113_integrated_rtl_rebuild_004_wd_windows_001/work/WD_EDGES.tsv` | `1ea35201d43d72f5b01c11142281ea3b265762094c1dd0dd413f160381df61c1` | watchdog_windows 基準（5f290515） |

## 凍結時的已知狀態

- CDC Critical 只剩第 7 列（SID1 packetizer legacy 觸發），排在重建 B。
- veto 3,912 ps，在 816 案涵蓋的 3,922 ps 之內；PEER／FLIGHT 與 5f290515 相同，816 案不需重跑。
- TIMING-7、第 15 列、GPIO 約束、DSP IP 的 vt_single_sync false path、pl_sysref 約束：都留給重建 B。
- final.dcp 的 tx_dac 沒有測試涵蓋（上 TX 之前必須補測）；udp terminal TB 的 case 11 依 96 週期撰寫。
- 尚未產生 bitstream／BOOT；Stage 0b 由韌體對話從這個 DCP 匯出。
