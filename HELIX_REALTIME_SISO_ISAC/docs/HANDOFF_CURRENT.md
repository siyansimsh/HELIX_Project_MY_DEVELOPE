# HELIX Real-Time SISO ISAC 本機交接

更新：2026-11-13T01:46:23.599347+08:00；狀態：**ACTIVE**；generation：`20261113T014623_131632c2`。

恢復請讀 README → 本文件 → state/CHECKPOINT.json → PROGRESS → Git status／最近 commits → 最後收據。
執行 `scripts/helix-isac resume-check`，先處理 mismatch／不明程序，不能自動重發 RF。

目前目標：Exact 4.900 GHz / 30 kHz SISO ISAC：有限 loopback capture→新鮮 decoder→同批次 Dashboard 已接通，接續多 TB 與 runtime stream

已完成：

- 獨立子專案、完整 TASK／README／架構／roadmap／runbook／實驗索引，開發限子專案；既有 dirty files 保留
- flock＋原子 checkpoint generations、source/HEAD/docs 核對、recover-docs、合作式 stop/pause 與 PID namespace／terminal witness
- 歷史 _004 Saved RF raw→CRC→P0 TB→JPEG 與同 raw 的 580 CFR 數值核對；歷史 6 個 descriptors SHA 未變、claims 不重跑
- 分離 Camera Preview／接收影格、HTTPS／viewer-camera-control token、Origin/Host gate、bounded workers/queues/spool、多 Camera wire ID
- 單 MATLAB process 的 canonical encoder／decoder、ACK accepted_count 與正常退出；synthetic sparse DMRS RD 座標／RF timing-phase 拒絕 gates
- 隔離 native value-owned owner／原始 P3 guard 候選：16/16 synthetic control、10/10 真實 Host UDP＋synthetic peer 情境；literal loopback only
- Native source／init／SSB timing／stream MSS／cleanup 副作用 audit 與 actual CLI cooperative stop；沒有 shared production source、BOOT 或 RF 修改
- 本機恢復 commits ab7403bad、0f4c98d1c、c16d13a68cdae63abc1093875ad5af4c4a43cd86；沒有 push
- 有限 native capture input 綁 config/TX/peer/raw/public PHY，capture ID 改用 CONFIG_DESCRIPTOR_V1，legacy 可讀且同 capture 不重複計數
- Saved RF／Synthetic 共用新鮮 MATLAB decoder；CRC PASS 後才用 canonical assembler 重組，frame 綁所有 accepted fragment，pending／duplicate／gap 與 CRC fail 分開
- Native 2 raw→2 CRC/TB/JPEG→同批次 desktop 與390px Chrome逐張 onload／camera bypass；CLI synthetic start/status/stop/resume 通過
- Saved RF 共用引擎回歸：2 jobs CRC PASS、1 historical acquisition、1 completed frame；同批次 Chrome 顯示通過
- 混用 decode roots 的舊總索引已另存更正並撤換，原檔保留；驗證器會拒絕 raw/JPEG 相同但批次不同
- 最終 70/70 Host/network 通過；44 owned registry records 皆終止、6 歷史 descriptors 未變；新 RF／部署／板卡命令各0

驗證與收據（下列 PASS 的證據層級不會自動升級）：

- HISTORICAL_EVIDENCE_INDEX_001：PINNED_READ_ONLY；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/HISTORICAL_EVIDENCE_INDEX_001.json`
- GUARD_RECEIPT：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/finite_guard_002/GUARD_RECEIPT.json`
- NATIVE_SESSION_TESTS：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/native_session_tests_006/NATIVE_SESSION_TESTS.json`
- OPERATOR_STOP_RECEIPT：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/native_operator_stop_driver_001/OPERATOR_STOP_RECEIPT.json`
- DECODE_RECEIPT：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/native_decode_002/DECODE_RECEIPT.json`
- NATIVE_DISPLAY_TRACE_002：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/NATIVE_DISPLAY_TRACE_002.json`
- NATIVE_MOBILE_DISPLAY_TRACE_001：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/NATIVE_MOBILE_DISPLAY_TRACE_001.json`
- DECODE_RECEIPT：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/persistent_decode_003/DECODE_RECEIPT.json`
- SAVED_DISPLAY_TRACE_001：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/SAVED_DISPLAY_TRACE_001.json`
- LIFECYCLE_RECEIPT：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/native_cli_lifecycle_001/LIFECYCLE_RECEIPT.json`
- HOST_NETWORK_TESTS_017：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/HOST_NETWORK_TESTS_017.json`
- CAPTURE_STREAM_FINAL_AUDIT_001：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/CAPTURE_STREAM_FINAL_AUDIT_001.json`
- NATIVE_CAPTURE_DECODE_BROWSER_CORRECTION_001：SUPERSEDED_MIXED_DECODE_ROOTS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/NATIVE_CAPTURE_DECODE_BROWSER_CORRECTION_001.json`

未完成與限制：

- 真實手機／平板 LAN、CA trust 與 getUserMedia 尚未現場驗證；Camera queue 尚未接到 acquisition/RF
- Native importer 目前要求一 TB per Camera job；跨 TB assembler 已有 Host 測試，實際 native 多 TB capture→新鮮解碼尚待整合
- Native max14 measured、encoder/decoder max12 finite jobs；尚非 acquisition 與 decode 同時運行，runtime dynamic jobs／長期 spool與身分集合需另做有界管理
- Native owner 只有 loopback entry；physical Board Lease／本次授權／BOOT-session-recovery／NIC-MTU／E1-readback gates 待實作驗證
- 多框 RTL／FIFO／RFDC／CDC／routed timing 未合格；RX wire 缺 RF sample ticks／sequence／sync-CFO-CPE-NCO epoch
- Data-aided mapping、phase coherence、leakage/range 校準、OTA camera video／fan RD 與實測 fps/goodput/latency 未驗收

下一個安全動作：先完成 native 多 TB Camera job 的平坦化與每 TB transaction/fragment attribution，再用新鮮 MATLAB 與同批次 browser 驗證；其後設計 runtime bounded jobs。不做 RF／部署。

硬體：本輪沒有新 RF、BOOT 部署、板卡命令或接線變更。當前實體板卡狀態 UNKNOWN；歷史 session 不等於當前資格。
11/11 已完成 47-chunk campaigns、11/12 `_001`～`_004` single JPEG claims 不重跑、不繼承授權。
新 RF 需要本次有界授權、lease、BOOT/session/recovery 與 P3 完成／fault 契約。

本輪追蹤程序：0。詳細身份／SHA／Git dirty list 見 CHECKPOINT.json。

暫停：停止展開新工作，使用 `scripts/helix-isac pause` 保存；無法確認的操作標記 INTERRUPTED_OR_UNKNOWN。
後續對話只須說「讀取 `HELIX_REALTIME_SISO_ISAC/docs/HANDOFF_CURRENT.md` 並繼續」。
