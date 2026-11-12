# HELIX Real-Time SISO ISAC 本機交接

更新：2026-11-13T01:09:30.220494+08:00；狀態：**ACTIVE**；generation：`20261113T010930_6ad84839`。

恢復請讀 README → 本文件 → state/CHECKPOINT.json → PROGRESS → Git status／最近 commits → 最後收據。
執行 `scripts/helix-isac resume-check`，先處理 mismatch／不明程序，不能自動重發 RF。

目前目標：Exact 4.900 GHz / 30 kHz SISO ISAC：loopback native persistent owner 已驗證，接續 capture→新鮮 decoder→Dashboard 整合與 RF timing/phase observability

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
- 本機 Git 恢復節點 ab7403bad 與後續 STOPPED 修正 commit 已建立；沒有 push；最終 all40/core31 與 lifecycle004 通過
- Native 初始化／cleanup 副作用 audit 已保存；native owner 與真實 UDP loopback 測試入口已建立，目前尚在整合驗證
- Native 真實 Host UDP／合成 peer 10/10 情境通過；已確認 Host 與 restricted executor 的 PID namespace 不同，加入 namespace-aware process identity 與 pinned terminal witness
- Native preflight/cleanup/initPlatform/RX-reset/SSB timing/stream MSS 副作用與來源 audit 完成
- 隔離 value-owned native Bundle 重用 HELIX UDP/command/stream/control，10/10 真實 Host UDP＋synthetic peer 情境通過；僅接受 literal loopback
- Native 1 priming＋2 measured 共用一組 sockets／一次初始化，raw 與指定 TX digital model 逐 byte 相同；沒有宣告 CRC/RF 資格
- No-data、partial、P3 fault、遺失控制回覆及三個停止邊界都有獨立收據；沒有後續 TX/retry
- Namespace-aware process identity、pinned terminal witness、Host 唯讀 audit 與實際 CLI cooperative native stop 通過
- 最終 47 項 Host/network、16 項 guard、10 native loopback 情境通過；未修改 shared library／原 BOOT／歷史實驗

驗證與收據（下列 PASS 的證據層級不會自動升級）：

- Host+network 39 tests：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/HOST_NETWORK_TESTS_005.json`
- Final Host/Synthetic 31 tests：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/HOST_TESTS_006.json`
- Chrome saved RF + synthetic Camera bypass：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/browser_smoke_002/BROWSER_RECEIPT.json`
- Final CLI lifecycle：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/cli_lifecycle_003/LIFECYCLE_RECEIPT.json`
- Persistent decoder 2 fresh jobs：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/persistent_decode_001/DECODE_RECEIPT.json`
- Camera canonical prepare：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/camera_encode_001/PREPARE_RECEIPT.json`
- Persistent encoder 2 jobs equivalence：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/persistent_encode_002/EQUIVALENCE_RECEIPT.json`
- P3 finite guard synthetic 16 tests：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/finite_guard_001/GUARD_RECEIPT.json`
- HOST_NETWORK_TESTS_007：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/HOST_NETWORK_TESTS_007.json`
- HOST_TESTS_008：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/HOST_TESTS_008.json`
- LIFECYCLE_RECEIPT：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/cli_lifecycle_004/LIFECYCLE_RECEIPT.json`
- NATIVE_SIDE_EFFECT_AUDIT_001：SOURCE_AUDITED_NOT_RUNTIME_ATTESTATION；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/NATIVE_SIDE_EFFECT_AUDIT_001.json`
- GUARD_RECEIPT：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/finite_guard_002/GUARD_RECEIPT.json`
- NATIVE_SESSION_TESTS：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/native_session_tests_005/NATIVE_SESSION_TESTS.json`
- PROCESS_NAMESPACE_AUDIT_001：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/PROCESS_NAMESPACE_AUDIT_001.json`
- Final Host/network 47 tests：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/HOST_NETWORK_TESTS_011.json`
- Native loopback 10 scenarios：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/native_session_tests_006/NATIVE_SESSION_TESTS.json`
- Shared guard generator 16 tests：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/finite_guard_002/GUARD_RECEIPT.json`
- Namespace-aware web lifecycle：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/cli_lifecycle_005/LIFECYCLE_RECEIPT.json`
- Namespace-aware decoder exit：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/persistent_decode_002/DECODE_RECEIPT.json`
- Namespace-aware encoder exit：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/persistent_encode_003/ENCODE_RECEIPT.json`
- Actual native cooperative stop：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/native_operator_stop_driver_001/OPERATOR_STOP_RECEIPT.json`
- Cross-namespace terminal check：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/CROSS_NAMESPACE_TERMINAL_CHECK_001.json`
- Pre-bind startup rejection：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/startup_rejection_001/STARTUP_REJECTION_RECEIPT.json`

未完成與限制：

- 真正手機／平板 LAN、CA trust 與 getUserMedia 尚未現場驗證；Camera queue 尚未接到 RF
- Native owner 只具 loopback 入口；physical Board Lease、BOOT/session/recovery、NIC/MTU、E1/readback 與本次 RF authorization gate 尚待實作／驗證
- 新 native capture 尚未接上新鮮 MATLAB decoder／Dashboard，必須標 SYNTHETIC_UDP_LOOPBACK，不可誤標 saved RF 或 live
- 目前有限 native max14 measured、encoder/decoder max12 jobs；runtime dynamic jobs／multi-TB frame assembly 與長時間資源管理待擴展
- 多框 RTL/FIFO/RFDC／CDC／routed timing 未合格；RX wire 缺 RF sample ticks／sequence／sync-CFO-CPE-NCO epoch
- Data-aided mapping、phase coherence、leakage/range 校準、OTA camera video／fan RD 與實測 fps/goodput/latency 未驗收

下一個安全動作：讀 docs/NATIVE_SOURCE_AUDIT.md；以 native_session_tests_006/success 的明確 CONFIG、NATIVE_RECEIPT、EMULATOR_RECEIPT 與逐 Grid descriptor 建立 SYNTHETIC native archive；重構共用有限 MATLAB decoder 接受明確 provenance 的新 capture，先驗證兩張 JPEG TB/CRC/SHA，再接 Dashboard。只做 Host；禁止 execute-live／舊 claim／部署。

硬體：本輪沒有新 RF、BOOT 部署、板卡命令或接線變更。當前實體板卡狀態 UNKNOWN；歷史 session 不等於當前資格。
11/11 已完成 47-chunk campaigns、11/12 `_001`～`_004` single JPEG claims 不重跑、不繼承授權。
新 RF 需要本次有界授權、lease、BOOT/session/recovery 與 P3 完成／fault 契約。

本輪追蹤程序：0。詳細身份／SHA／Git dirty list 見 CHECKPOINT.json。

暫停：停止展開新工作，使用 `scripts/helix-isac pause` 保存；無法確認的操作標記 INTERRUPTED_OR_UNKNOWN。
後續對話只須說「讀取 `HELIX_REALTIME_SISO_ISAC/docs/HANDOFF_CURRENT.md` 並繼續」。
