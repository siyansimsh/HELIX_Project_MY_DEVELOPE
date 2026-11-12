# HELIX Real-Time SISO ISAC 本機交接

更新：2026-11-13T02:12:02.960216+08:00；狀態：**ACTIVE**；generation：`20261113T021202_4f122c18`。

恢復請讀 README → 本文件 → state/CHECKPOINT.json → PROGRESS → Git status／最近 commits → 最後收據。
執行 `scripts/helix-isac resume-check`，先處理 mismatch／不明程序，不能自動重發 RF。

目前目標：Exact 4.900 GHz / 30 kHz SISO ISAC：常駐decoder逐筆提交與回壓已驗證，接續逐grid source binding／native overlap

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
- 前一輪 70/70 Host/network 通過；44 owned registry records 皆終止、6 歷史 descriptors 未變；新 RF／部署／板卡命令各0
- 本機 finite capture/decode/display 恢復 commit 08d4d481f8391894e4017f0b4336e8f5c0c7afdb 已保存；無 push，commit 後 checkpoint 已刷新
- Camera job 逐 TB 平坦化已接 native，原P0 index與所有waveform保留、最多12 TB且超額在network前拒絕；舊單TB manifests相容
- 兩張各3TB合成JPEG：一次encoder process／2frame jobs、native一次初始化／7TX／6RX／6raw，10/10 loopback情境通過
- 新鮮MATLAB 6/6 CRC/TB SHA、2完整JPEG；每張PENDING/PENDING/COMPLETE，桌面與390px同批次onload綁3個fragment
- 實際decoded TB out-of-order／缺片不補圖後框恢復與80/80 Host/network通過；56 registry records終止、6歷史descriptors不變；新RF/部署/板卡命令各0
- 多TB Host整合本機恢復commit 91c6e4c2eae6f8c98f2cdc1567d90c519101d2c5 已保存，無push
- Python controller抽為FiniteDecoderSession；MATLAB/DSP不改，READY後逐筆stage/publish/collect，最多2筆未消費且滿額不丟job
- 真實MATLAB6/6 CRC／2完整frame／同批次Chrome onload、READY前0job與窗口2回壓通過；仍使用預綁saved captures，沒有新acquisition
- READY停止0submitted／6unsubmitted；pending停止1validated／1unconsumed／4unsubmitted；實際CLI stop、matching terminal與worker error優先保留通過
- Saved RF serial wrapper經新class：2CRC jobs／1historical acquisition／1JPEG；90/90 Host/network通過，61 registry records終止，6歷史identities未變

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
- CAPTURE_STREAM_FINAL_AUDIT_001：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/CAPTURE_STREAM_FINAL_AUDIT_001.json`
- NATIVE_CAPTURE_DECODE_BROWSER_CORRECTION_001：SUPERSEDED_MIXED_DECODE_ROOTS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/NATIVE_CAPTURE_DECODE_BROWSER_CORRECTION_001.json`
- Synthetic JPEG fixture：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/multitb_camera_001/FIXTURE_RECEIPT.json`
- Persistent canonical encoder：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/multitb_encode_001/ENCODE_RECEIPT.json`
- Native loopback suite：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/multitb_native_001/NATIVE_SESSION_TESTS.json`
- Explicit six-grid input：PINNED_INPUT；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/multitb_capture_input_001.json`
- Fresh persistent decoder：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/multitb_decode_001/DECODE_RECEIPT.json`
- Exact-batch desktop display：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/MULTITB_DISPLAY_TRACE_001.json`
- Exact-batch 390px display：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/MULTITB_MOBILE_DISPLAY_TRACE_001.json`
- Historical/process audit：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/MULTITB_FINAL_AUDIT_001.json`
- Incremental MATLAB submission：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/decoder_session_001/SESSION_TEST_RECEIPT.json`
- Same-batch Chrome display：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/DECODER_SESSION_DISPLAY_TRACE_001.json`
- Stop after READY：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/decoder_session_stop_ready_001/SESSION_TEST_RECEIPT.json`
- Stop with pending job：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/decoder_session_stop_pending_001/SESSION_TEST_RECEIPT.json`
- Actual CLI operator stop：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/decoder_session_operator_stop_001/SESSION_TEST_RECEIPT.json`
- Saved RF serial-wrapper regression：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/persistent_decode_004/DECODE_RECEIPT.json`
- Final Host/network regression：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/HOST_NETWORK_TESTS_020.json`
- Source/process/history audit：PASS；`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/DECODER_SESSION_FINAL_AUDIT_001.json`

未完成與限制：

- 真正手機／平板 LAN、CA trust 與 getUserMedia 尚未現場驗證；Camera queue 尚未接到 acquisition/RF
- FiniteDecoderSession已可READY後逐筆publish/collect，但source preflight仍需完整capture input及既有raw；尚未接native逐grid來源、acquisition/decode overlap與credits
- Native max14 measured、整合decoder max12 TB；dynamic jobs／長期spool、身分集合與資源管理仍需有界設計
- MATLAB process／profile初始化重用，不代表canonical nrDLSCH／nrDLSCHDecoder物件已跨TB重用；需保留DSP等價回歸
- Native owner只有loopback entry；physical Board Lease／本次授權／BOOT-session-recovery／NIC-MTU／E1-readback gates待實作驗證
- 多框RTL／FIFO／RFDC／CDC／routed timing未合格；RX wire缺RF sample ticks／sequence／sync-CFO-CPE-NCO epoch
- Data-aided mapping、phase coherence、leakage/range校準、OTA camera video／fan RD與實測fps/goodput/latency未驗收

下一個安全動作：建立僅loopback的靜態stream plan與逐grid transaction/raw驗證，解除decoder啟動需等待整個native capture完成的限制；再接native逐grid publication／有界credits，驗證實際overlap及stop。保留final session reconciliation，不做RF/部署。

硬體：本輪沒有新 RF、BOOT 部署、板卡命令或接線變更。當前實體板卡狀態 UNKNOWN；歷史 session 不等於當前資格。
11/11 已完成 47-chunk campaigns、11/12 `_001`～`_004` single JPEG claims 不重跑、不繼承授權。
新 RF 需要本次有界授權、lease、BOOT/session/recovery 與 P3 完成／fault 契約。

本輪追蹤程序：0。詳細身份／SHA／Git dirty list 見 CHECKPOINT.json。

暫停：停止展開新工作，使用 `scripts/helix-isac pause` 保存；無法確認的操作標記 INTERRUPTED_OR_UNKNOWN。
後續對話只須說「讀取 `HELIX_REALTIME_SISO_ISAC/docs/HANDOFF_CURRENT.md` 並繼續」。
