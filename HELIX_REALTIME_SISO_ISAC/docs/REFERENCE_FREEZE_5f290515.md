# 現行參考版本凍結清單 — 5f290515

日期：2026-11-25。本文件凍結現行參考版本 rtl_rebuild_004 `final.dcp` 的身分，以及所有生效的約束、子件、腳本與收據。

> **DCP 本身不含 waiver。** CDC-7 與 20 筆 CDC waiver 都是在 `final.dcp` 建置完成之後才寫的；建置當時的 `closure.xdc` 裡沒有任何 `create_waiver`。開啟 `final.dcp` 做 CDC 檢查，或正式重建時，**必須另外套用下表列出的 waiver XDC**，否則 report_cdc 會回到 20 筆 Critical。

## 版本身分

| 項目 | 路徑 | SHA-256 |
| --- | --- | --- |
| **現行參考 DCP** | `results/ps_board_113_integrated_rtl_rebuild_004/impl/work/final.dcp` | `5f29051512e6e29a0d17547aa63e28c9cd8212d36c8aeba7322e6811e1e5a4fb` |
| 回退版本 DCP | `results/ps_board_113_integrated_three_first_stages_001/work/qualified.dcp` | `20656f347d142431d7f695c360da0b26083eb7710e916c17e7183f93eecf5ac0` |
| 建置收據 | `results/ps_board_113_integrated_rtl_rebuild_004/RECEIPT.json` | `f617945a85c7caf34d81d5fa7e069aa856a25f8aee6f4cce84876b2b1c0baed8` |

## 生效的約束

| 項目 | 路徑 | SHA-256 | 說明 |
| --- | --- | --- | --- |
| qualified.xdc | `results/ps_board_113_integrated_three_first_stages_001/work/qualified.xdc` | `2fbec1dd55fc671390e672b8f10a0ac63125ddaa8296b48608460ded5bec9700` | 20656f34 的三條首級預算，建置時讀入 |
| closure.xdc（建置時版本） | `results/ps_board_113_integrated_rtl_rebuild_004/impl/work/closure.xdc` | `fa0f8a9d8762b7c03ded44448c4a65fb6353485f40668398afb5e78a48f88f08` | A–E 段與 E2；**不含 waiver** |
| cdc7_waiver.xdc（現行） | `tests/rtl/cdc_reset_closure/cdc7_waiver.xdc` | `30e77cae9b3e7f52ecd03a5f6f38a5bd69125a2f21c7bb4b7d8a4dc66aa7f2d8` | 1 筆 CDC-7。與 DCP 驗證時的版本 `a2294588…` 只差兩行註解 |
| cdc_critical_waivers.xdc（現行） | `tests/rtl/cdc_reset_closure/cdc_critical_waivers.xdc` | `a2ac3b1a089173ed2b78a17320e7b1b25e698647e6041c68873c65fdc5263a37` | 20 筆：18 筆既有 Critical 加上第 2、3 列改報的 CDC-10。與 DCP 驗證時的版本 `b56948bd…` 只差第 2、3 列 `-description` 與檔頭註解的文字，端點與規則相同 |
| closure.xdc 產生器 | `tests/rtl/cdc_reset_closure/run.py` | `6f536c247259c86880a34e5f1097d0ce435f9a13445c6f03b15a0ae0d4230217` | 現行版會在 A–E、E2 之後附加上面兩份 waiver |

正式重建時的約束組合：qualified.xdc ＋ 由現行產生器產生的 closure.xdc（已含 A–E、E2、CDC-7 與 20 筆 waiver）。

## 子件與網表

| 項目 | 路徑 | SHA-256 |
| --- | --- | --- |
| HPM1 子 DCP（src fabric） | `results/ps_board_113_integrated_rtl_rebuild_004/ip/work/candidate_hpm1.dcp`（同一份已放入建置複本的 HELIX.gen） | `6c64f44f8fead025e50bcfa667d753362fc8759c5abca7dafdf3218e400994aa` |
| HPM1 fabric RTL | `src/helix_isac/transport/rtl/ps_control_fabric_three_pages.sv` | `f168b30dd3c7b8ce23327b3f1270330716c5b302178b7bf856d2265486587508` |
| HPM1 reset release RTL | `src/helix_isac/transport/rtl/legacy_domain_reset_release.sv` | `21cef6b3ef281068773ab1b52f3a0f8527ff9f8d84dc6b4848cf60199797b36a` |
| link＋opt 後網表 | `results/ps_board_113_integrated_rtl_rebuild_004/opt/work/CANDIDATE.dcp` | `99660b9c1680d0e3651ba5d8d6c5c19e495e180cedf492f7add46573cf7774ff` |
| BRAM match 後網表 | `results/ps_board_113_integrated_rtl_rebuild_004/match/work/BRAM_MATCHED.dcp` | `5807b5964657e65069aa5eb1ca2cb0f4a2ae3b17f3f7f4034aadaee6ce00a520` |
| 其餘 116 個子 DCP | 見 [SUBDCP_PROVENANCE_001.md](SUBDCP_PROVENANCE_001.md) 與 `results/ps_board_113_integrated_rtl_rebuild_004_provenance_002/PROVENANCE.json` | 逐件列於 PROVENANCE.json |

## 建置腳本

建置實際執行的是各階段目錄內的快照，而不是 tests/ 裡的現行版本：eco.tcl 與 veto.tcl 在建置之後都修改過（首級改為只重繞仍為負者、移除 `-unconstrained`）。

| 項目 | 路徑 | SHA-256 |
| --- | --- | --- |
| impl 實際執行版本 | `results/ps_board_113_integrated_rtl_rebuild_004/impl/work/impl.tcl` | `a6a0f02f3496bffa7410527728cb6082ce9b3089ee12eceec1a9f517d6068164` |
| link 實際執行版本 | `results/ps_board_113_integrated_rtl_rebuild_004/opt/work/link_rebuild.tcl` | `7cc6d958541e3de27ca24ab5a9a3745b50095152b1c660cfd8cb54719ab6239a` |
| BRAM match 實際執行版本 | `results/ps_board_113_integrated_rtl_rebuild_004/match/work/match_rebuild.tcl` | `92d59d9c58bfcac4cd9dbb8e8e0466453a1f7f8b886917ae7b7f0e9dbe651800` |
| 建置驅動（現行） | `tests/rtl/rtl_rebuild/run.py` | `42d82f874c147450701a2e4a2e0c827f9aff99e6b8b90bc9dad2d7e9f555daed` |
| IP 綜合（現行） | `tests/rtl/rtl_rebuild/synth_ip.tcl` | `d36116b107397d27f33aff8a8e97317dca85e4fde70b0a4b8bb2af636a5d06a3` |
| impl 前段（現行） | `tests/rtl/rtl_rebuild/impl_head.tcl` | `d71a5852543ae9af42aee78ce30364e075ea94cd3eb1c5f8eb138fa0656e3917` |

## 驗證收據

| 收據 | 內容 |
| --- | --- |
| `results/ps_board_113_integrated_rtl_rebuild_004_review_002/RECEIPT.json`、`REVIEW.json` | probe、veto 兩角、guards readback 與 20656f34 比較 |
| `results/ps_board_113_integrated_mailbox_pfs_hold_001/rebuild004_001/QA.json` | mailbox／PFS 順序 XSim 816／816 |
| `results/ps_board_113_integrated_rtl_rebuild_004_wea_waiver_001/RECEIPT.json` | 28 個 WEA 查證、CDC-7 waiver |
| `results/ps_board_113_integrated_rtl_rebuild_004_cdc_review_001/RECEIPT.json` | 18 筆 waiver、第 7／15／16／19／20 列 |
| `results/ps_board_113_integrated_rtl_rebuild_004_freeze_check_001/RECEIPT.json` | 21 筆 waiver、第 2／3 列核對、MTBF、methodology、check_timing、例外覆蓋 |
| `results/ps_board_113_integrated_rtl_rebuild_004_provenance_002/PROVENANCE.json` | 117 個子 DCP 溯源 |

## 凍結時的已知狀態

- 套用 21 筆 waiver 後，CDC Critical 只剩第 7 列（SID1 packetizer legacy 觸發），RTL 方案已提出、未套用。
- `rxoutclk_out[0]` 與 `txoutclk_out[0]` 被當成相關時脈計時，但兩者沒有共同節點（methodology TIMING-7），第 15 列的 recovery 裕量因此沒有物理意義，見 [CDC_CRITICAL_REVIEW_001.md](CDC_CRITICAL_REVIEW_001.md)。
- 29 個自家子件無法只靠 git 重現，xci 與 BD 也不在 git，見 [SUBDCP_PROVENANCE_001.md](SUBDCP_PROVENANCE_001.md)。
