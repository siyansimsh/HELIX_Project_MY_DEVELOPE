# HELIX Real-Time SISO ISAC 本機交接

更新：2026-11-13T00:39:09.843994+08:00；狀態：**ACTIVE**；generation：`20261113T003909_bb815cad`。

恢復請讀 README → 本文件 → state/CHECKPOINT.json → PROGRESS → Git status／最近 commits → 最後收據。
執行 `scripts/helix-isac resume-check`，先處理 mismatch／不明程序，不能自動重發 RF。

目前目標：Real-time SISO ISAC：Host foundation 完成首個可恢復工作單元；接續 native persistent session 與 RF timing/phase observability

已完成：

- 獨立子專案、完整需求 TASK、README／架構／roadmap／decision／runbook／evidence index
- flock＋原子 checkpoint generations，resume/source/HEAD 核對、recover-docs 與 cooperative pause/stop
- 明確 _004 saved RF 匯入，raw→CRC→P0 TB→JPEG 與同 raw 的 580 CFR 數值核對
- 分離 Camera Preview／RF-Received Video 的 Dashboard、頻域 magnitude／waterfall／CFR／身分與 STALE
- HTTPS／分離 viewer-camera-control token／Origin-Host gate／bounded workers-queues-spool／多 Camera wire ID
- 真實 Chrome onload 與 synthetic Camera ingress 的 RF bypass 負向通過
- 單 MATLAB process 的 2-job canonical encoder／decoder、ACK accepted_count 與正常退出通過
- 稀疏 DMRS 座標、synthetic range-Doppler FFT 與 RF timing/phase gates 通過
- 隔離 P3 finite guard candidate，16/16 synthetic control tests；原 guard／BOOT 未修改
- 歷史 94 chunk timing audit；所有 pinned 歷史收據 SHA 未變；新 RF／部署／板卡命令均 0

驗證與收據（下列 PASS 的證據層級不會自動升級）：

- Host+network 39 tests：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/HOST_NETWORK_TESTS_005.json`
- Final Host/Synthetic 31 tests：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/HOST_TESTS_006.json`
- Chrome saved RF + synthetic Camera bypass：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/browser_smoke_002/BROWSER_RECEIPT.json`
- Final CLI lifecycle：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/cli_lifecycle_003/LIFECYCLE_RECEIPT.json`
- Persistent decoder 2 fresh jobs：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/persistent_decode_001/DECODE_RECEIPT.json`
- Camera canonical prepare：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/camera_encode_001/PREPARE_RECEIPT.json`
- Persistent encoder 2 jobs equivalence：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/persistent_encode_002/EQUIVALENCE_RECEIPT.json`
- P3 finite guard synthetic 16 tests：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/finite_guard_001/GUARD_RECEIPT.json`

未完成與限制：

- 真正手機／平板的 LAN 連線、CA trust 與 getUserMedia 尚未現場驗證
- 本入口仍是 Saved RF Replay，Camera queue 尚未接到 RF acquisition；新 RF/session/BOOT/deploy 授權為無
- encoder／decoder worker 各為有限 max12 jobs；native persistent control/data socket owner 尚未實作
- P3 finite guard 僅 synthetic control；多框 RTL/FIFO/RFDC／CDC／timing／RF 尚未合格
- RX wire 無 RF sample ticks／grid sequence／phase epoch；實測 Range–Doppler、data-aided mapping 與 leakage 校準未完成
- OTA live video、fan 四階段 sensing、實際 fps/goodput/RD rate／端到端延遲均未驗收

下一個安全動作：先讀 docs/CONTINUOUS_CONTRACT.md；唯讀追蹤 lib/helix.cpp constructor 與 sealed ApplicationHardware::preflight/cleanup/reset/NCO 副作用，再在本子專案實作不連線硬體的 native persistent Session owner 與 completion/fault 整合測試。不得呼叫舊 claim 或 execute-live。

硬體：本輪沒有新 RF、BOOT 部署、板卡命令或接線變更。當前實體板卡狀態 UNKNOWN；歷史 session 不等於當前資格。
11/11 已完成 47-chunk campaigns、11/12 `_001`～`_004` single JPEG claims 不重跑、不繼承授權。
新 RF 需要本次有界授權、lease、BOOT/session/recovery 與 P3 完成／fault 契約。

本輪追蹤程序：0。詳細身份／SHA／Git dirty list 見 CHECKPOINT.json。

暫停：停止展開新工作，使用 `scripts/helix-isac pause` 保存；無法確認的操作標記 INTERRUPTED_OR_UNKNOWN。
後續對話只須說「讀取 `HELIX_REALTIME_SISO_ISAC/docs/HANDOFF_CURRENT.md` 並繼續」。
