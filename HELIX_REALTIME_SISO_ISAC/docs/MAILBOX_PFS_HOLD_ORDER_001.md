# Mailbox error／cancel 與在途 grant 的順序（PFS 許可有效）— 001

日期：2026-11-24。結果根目錄：`results/ps_board_113_integrated_mailbox_pfs_hold_001/`（收據 `RECEIPT.json`）。
來源：20656f34… 的 TX owner mount 原始 RTL（實際 AXI mailbox、XPM handshake、PFS1）。只用 XSim 行為模擬，沒有開 DCP，也沒有接觸板卡或 RF。

## 結論

通過。兩組矩陣共 1,632 案（各 816 案）全部通過：本地 veto 之後沒有任何 RAM 寫入或發布，錯誤之後也沒有新的 CTRL grant。
另外以 Codex `mailbox_verdict_baseline001` 原 testbench 重跑 96 案，MAIL／DECISION／RFEDGE 逐行相同。
這是 XSim 證據，不代表實板或 RF 已合格。

## 與 Codex baseline001 的差別

| 項目 | baseline001 | 本輪 |
|---|---|---|
| PFS | 與 owner fault 耦合，clamp 時間等於 PFS 下降時間 | `local_owner_fault` 接 0，PFS 許可全程有效（每案都斷言） |
| RF 時脈 | action 時停住 | 持續運轉，RF 緣相對 action 的相位可掃（另保留 48 案停鐘對照） |
| 首級 | 只覆蓋 mailbox 2.287／4.678 ns | mailbox 2.287／4.678 ns，搭配 profile 2.348／4.752 ns |
| 本地 veto 到 RAM 使能 | 理想 | `ctrl_owner_fault` C→44 ENARDEN 1.876／2.873 ns（clockless routed 001 的 fast／slow 最差值，屬較早版本，見限制） |
| 判定 | testbench 計數器 | 每個 RF 緣的 ledger 重建，並與 CTRL DECISION 逐筆配對 |

## 矩陣

主矩陣共 768 案：動作 4 種（cancel 寫入、malformed write SLVERR、invalid read SLVERR、opcode-3 cancel）× bank 2 × 在途狀態 6（回覆已前進 0–4 個 RF 緣，以及與 CTRL 裁決同緣碰撞）× 首級角 2 × RF 相位 4 × CTRL 持鐘與否 2。
四個 RF 相位落在 mailbox 首級 D 到達時間前後 ±300 ps，以及 veto 到達 RAM 腳位前後 ±300 ps。
另有 48 案停鐘對照，所以每組合計 816 案。
`campaign001` 使用量測首級角；`bounded001` 使用 Codex 在副本上試套首級上界後的實繞飛行（peer 467／962 ps、profile 84／198 ps，屬診斷用途）。

判定 C1–C8（`tests/rtl/mailbox_pfs_hold/analyze.py`）：
- C1：PFS 從未掉落。
- C2：本地 stop 可見後沒有 WEA。
- C3：本地 stop 可見後沒有 grid_commit。
- C4：錯誤可見後沒有 grant。
- C5：每筆 RF 發布都對應一筆同 seq／bank、且不晚於 action 緣的 grant。
- C6：clamp 後沒有輸出。
- C7：本地 stop 確實發生。
- C8：testbench 計數器與 ledger 一致。

## 競速確實被觸發（campaign001／bounded001）

- 在途 grant 先贏：418／400 案在 action 後、本地 stop 前合法發布。最後一筆合法發布與第一個 stop 緣最少相隔 4,069 ps（一個 RF 週期）。
- 同緣 grant：各 36 個 grant 與錯誤在同一個 CTRL 緣決定（CTRL 順序上先於錯誤）。它們的回覆全部在本地 stop 時被壓下，沒有任何一筆發布。觀察到「已授權回覆被 stop 擋下」的案例共 162／180 案。
- 錯誤後的決策 108 次，全部拒絕。
- veto 到達 RAM 腳位的位置：在 RF 緣前 ≤300 ps 的有 72／144 案，在 RF 緣後 ≤300 ps 的有 108／72 案。
- CTRL 停鐘時，只剩 `peer_sync` 路徑能形成本地 stop。最早 stop 距 action：未約束 fast／slow 為 10.7／13.0 ns，bounded 為 8.9／9.4 ns。

## TX 兩條首級資料上界約束（草案，未套用）

檔案：`results/ps_board_113_integrated_mailbox_pfs_hold_001/proposal/TX_FIRST_STAGE_BOUND_DRAFT.xdc`

```tcl
set_max_delay -datapath_only -from [get_cells {design_1_i/tx_blocks/helix_tx_owner_0/inst/owner/owner/profile/guard/ctrl_poison_reg}] \
  -to [get_pins {design_1_i/tx_blocks/helix_tx_owner_0/inst/owner/owner/profile/guard/ctrl_sync_reg[0]/D}] 4.069
set_max_delay -datapath_only -from [get_cells {design_1_i/tx_blocks/helix_tx_owner_0/inst/owner/owner/owner/mailbox/command_fault_reg}] \
  -to [get_pins {design_1_i/tx_blocks/helix_tx_owner_0/inst/owner/owner/owner/mailbox/peer_sync_reg[0]/D}] 4.069
```

理由：
- 兩條都是 CTRL（6.4 ns）→ DAC（4.069 ns）INIT0 ASYNC_REG 兩級同步器的首級，目前被當成同步路徑，只用 0.013 ns 需求計時，造成 −2.052／−2.029 兩個 setup 違例。
  - 更正（2026-11-25）：級數寫錯。依 rtl_rebuild_004 的網表（`impl/work/final_FLOPS.tsv`）與 20656f34 的 `final_FLOPS.tsv`，profile `ctrl_sync` 是 **三級**（`ctrl_sync_reg[0..2]`），mailbox `peer_sync` 是 **兩級**（`peer_sync_reg[0..1]`），皆為 ASYNC_REG。本文矩陣只用到首級飛行時間，判定不受影響。
- 改成一個目的週期的 datapath-only 上界後，量的是真正的飛行時間，也限制了 CTRL 停鐘時 RF 端 stop 的延遲。
- 這兩條首級的順序不影響本輪的安全判定：兩組角都通過。

風險：
- `-datapath_only` 會取消這兩腳的 hold 檢查。Codex 只重繞、不加約束的版本曾新增 2 個 hold 違例。
- 重繞可能影響共享 net 的其他負載，例如 `command_fault_reg` 的 CTRL 側負載。
- Codex 試套是在副本上做 incremental 重繞，結果是 setup 16→14、recovery 10、hold 0。後續 `tx_pair_readback_001` 被判 FAILED，原因是 Python 分析的 `KeyError: 'parse_cdc'`；Vivado 量測本身已完成，但固定 cohort、CDC 與 XDC 差異尚未審。
- 正式採用必須在原生 link／place／route 中複核 coverage、本地級間 setup／hold 與 CDC-3 註記。

## 限制

- veto 飛行 1.876／2.873 ns 量自較早的 clockless routed 版（f6c9874d…），不是 20656f34… 本版。20656f34… 本版只量過 DAC valid→44 ENARDEN 0.541–3.685 ns。
- 除兩條首級與 veto 外，其他 net 都是零延遲；沒有 SDF，也沒有 metastability 模型。非同步 veto 落在 RF 緣孔徑內時，多顆 FF 可能取得不一致的狀態，這部分未建模。
- 一般故障到 DAC 封鎖 2.060–4.214 ns 只用來統計 stop 緣後的視窗：campaign001 的視窗內有 237 個輸出字，因為 C3 成立，全部屬於 veto 前已合法發布的 bank。PFS 被固定為有效，所以 PFS 路徑本身沒有被覆蓋（先前 36 案已覆蓋）。

## 後續：新版首級與 veto 飛行回填（2026-11-24，rebuild004_001）

用從 RTL 完整重建的 rtl_rebuild_004 final.dcp 實測值重跑同一個 816 案矩陣，結果 **816／816 PASS**（`PASS_MAILBOX_LOCAL_VETO_ORDER_WITH_PFS_VALID`）。

> 註（2026-11-25）：「從 RTL 完整重建」實際上只重新綜合了 HPM1 子 DCP；其餘 116 個子 DCP 沿用 Codex 的既有產物（link／opt／BRAM match 照原流程重做），見 SUBDCP_PROVENANCE_001.md。

| 角 | PEER（mailbox 首級） | FLIGHT（profile 首級） | VETO_PS（C→44 ENARDEN） |
| --- | ---: | ---: | ---: |
| campaign001（舊） | 2287／4678 | 2348／4752 | 1876／2873 |
| rebuild004_001（新） | 630／1259 | 84／243 | 1596／3922 |

各格為 Fast min／Slow max（ps）。首級取 full pin-to-pin（與 bounded001 相同口徑），veto 取 extras 的 VETO_RAM.tsv。本文「限制」一節所說「veto 1.876／2.873 ns 量自較早的 clockless 版」已被上表新值取代。

- 本地 veto 後無 RAM 寫入或發布；錯誤後無新的 CTRL grant。
- 動作後仍合法發布的案 418→394、動作後寫入 2148→2088；最後一筆合法發布到停止緣的最小間隔維持 4,069 ps。
- veto 落在 RF 緣前／後 300 ps 內的案數維持 72／108；veto 距前一個 RF 緣的最小值 226→114 ps，仍被涵蓋。
- 收據：`results/ps_board_113_integrated_mailbox_pfs_hold_001/rebuild004_001/QA.json`；飛行來源 `results/ps_board_113_integrated_rtl_rebuild_004_review_002/ITEM7_CORNERS.json`。整板結果見 [RX_BOARD_TIMING_REVIEW.md](RX_BOARD_TIMING_REVIEW.md) 的「RTL 完整重建」。
  - 註（2026-11-25）：「從 RTL 完整重建」實際上只重新綜合了 HPM1 子 DCP；其餘 116 個子 DCP 沿用 Codex 的既有產物（link／opt／BRAM match 照原流程重做），見 SUBDCP_PROVENANCE_001.md。
