# RTL runner 的 preflight、停止與恢復

`src/helix_isac/runner.py` 為三個隔離入口加入 foreground supervisor／owned worker：

- `scripts/test-full-rx-path`
- `scripts/test-full-rx-faults`
- `scripts/test-rxr1-control`

Worker 在讀取 source identity、封存及工具啟動以前就有 PID namespace／start ticks／nonce registry。Supervisor 在短 `.operation.lock` 內啟動 worker 並保存 registration；worker 等待 matching PROCESS／registry 才能工作。長時間封存、編譯、模擬、analysis 與 cleanup 都由 worker 負責，supervisor 只負責 admission、等待及保存終止結果。

Worker 自己的 admission／receipt 檢查使用 `owner.others()`，只排除自己的完整 process identity；全域 CLI／checkpoint 仍看見它。不能靠排除所有同名 PID 或同 root 來隱藏其他 actor。

## 完成證據

Worker 不發布自己的 terminal。Supervisor 只有在 `wait()` 返回後才發布 matching terminal；還要有 durable `RUNNER_RECEIPT.json` 才能成為 `STOPPED_WITNESSED`。中間為 `FINALIZING_RUNNER_RECEIPT`，origin PID 消失但尚無 wait witness 為 `UNKNOWN_RUNNER_WAIT_WITNESS`。其他 actors 沒有獨立收尾證據時，保留 `UNKNOWN_RUNNER_CLEANUP`。

`runner/CONFIG.json` 綁定 entry／manager／Python SHA、argv、operation epoch 與 supervisor identity；`runner/PROCESS.json` 綁定 worker identity／nonce。`runner/OUTCOME.json` 是工作結果，不能代替退出證據。沒有 outcome 的 worker exit 也不當 PASS。`RUNNER_RECEIPT.json` 是整個 worker 工作的收尾，並非本機所有 shell／operator processes 已退出的聲明；直接呼叫者的 tool handle 仍須核對 terminal。

封存逐檔核對初始 source SHA、原檔與寫出 bytes，並逐檔檢查 stop。中途停止只保存 `runner/PARTIAL_ARCHIVE.json` 的實際 prefix，不發布完整 `SOURCE_ARCHIVE.json`，更不補造工具／DUT／CRC 結果。已完成的 [full RX datapath](FULL_RX_PATH.md) normal003／fault001 不因本輪 lifecycle 修改而重跑或追溯改寫。

## Pause 與 explicit Host resume

```bash
HELIX_REALTIME_SISO_ISAC/scripts/helix-isac status
HELIX_REALTIME_SISO_ISAC/scripts/helix-isac pause
HELIX_REALTIME_SISO_ISAC/scripts/helix-isac resume-check
HELIX_REALTIME_SISO_ISAC/scripts/helix-isac resume
```

Pause 在 operation lock 內先發布 `STOP_ALL.json` 的 timestamp／action／未完成 intent，再發布每個 owned actor 的 cooperative request；鎖外等待。CLI finalization 及 supervisor 的最後 checkpoint refresh 共用短 operation lock，防止晚到的 ACTIVE refresh 覆寫 PAUSED。Finalization 會重新檢查 actors，並拒絕覆寫較新的 Host control intent。

Pause intent 即使已收尾，仍阻止 fresh admission，必須明確 `resume`。Stop 的收尾期間也阻止新 admission。`resume` 要求 consistent checkpoint、owned／unknown actors 為0、前次 runtime cleanup 確認及 ACTIVE／PAUSED checkpoint；它只記錄新的 Host admission authority，不啟動 service、工具、reset、binding 或 RF。原 stop timestamp 留著，舊 operation epoch 不能藉 resume 復活。新工作仍須 fresh root／nonce／worker identity。

這個 persistent gate 已接上述三個 runner 及 CLI 的 `start`／`start-runtime`。其他 legacy standalone RTL／synthesis scripts 尚未遷移到 owned parent 或 persistent gate；不要據此宣稱所有歷史入口都已合格。`test-runtime-lifecycle` 已補 explicit resume 呼叫，但本輪沒有重跑 MATLAB／native Camera session。

已登記的 foreign PID namespace worker 仍為 UNKNOWN；pause 給 origin supervisor 有界時間發布 wait witness＋completion，不以 foreign `/proc` 不可見判定退出。等待超過45秒仍為 INTERRUPTED_OR_UNKNOWN，不 force kill。Supervisor 的 SIGINT／SIGTERM 寫入 run-root STOP，沿用 tool Tcl／bridge 的 cooperative contract；不可只寫在 `runner/` 而讓既有工具看不到。SIGKILL、Host crash／power loss、工具自身沒有及時響應或資料寫入失敗，均不能由這些 Host tests 推定已安全收尾。

當新 runner 活動時，CLI `status` 明確顯示 HOST_RTL_RUNNER／RUNNING；既有 CURRENT 的歷史 runtime session 另放 `previous_runtime_session`，避免舊 STOPPED 蓋過新的工作狀態。

## 已保存的驗證

`runner_lifecycle_004/RUNNER_LIFECYCLE_QA.json` 為現版8個實際 Host 情境 PASS：

1. 真實 full-RX entry 的 owned preflight／CLI pause，以及 concurrent admission 拒絕。
2. Pause 完成後仍拒絕 fresh worker；明確 Host resume 才恢復 admission。
3. 真實 full-fault entry 在封存前停止。
4. 真實 RXR1 entry 的 supervisor SIGTERM 合作式轉送。
5. 新 root／nonce／operation epoch 的正常 Host fixture。
6. Pause 等待 owned worker 與實際 Python tool 的 matching terminal。
7. Worker failure 保留 FAILED／原錯誤。
8. Worker exit7 且缺 outcome 保留 FAILED，沒有自動 PASS。

`runner_lifecycle_validation_001/TOOL_SIGNAL_QA_002.json` 額外核對 SIGTERM 時的 live Python tool rc0；`FOREIGN_PAUSE_QA_003.json` 由實際不同 PID namespace 的 CLI pause 等待 origin witness，之後 PAUSED 且 owned0，再以 Host-only resume 完成受控測試。這些 pause 是測試動作，沒有暫停 active goal 或發出 RF。

Unit checks 另覆蓋 source archive 中途停止只保存第一檔、stop epoch 不被後續 preflight 重設、pause／stop-finalizing gate、old epoch 不復活、resume 拒絕 owned actor且不 Popen，以及新 runtime 在 pause 時於 output／supervisor admission 前拒絕。

001 QA 的 READY marker 早於 registry 發布，driver 過早檢查完整 actor 清單，4個案例後 FAILED；cleanup 的50秒觀察逾時並非退出，Python tool 後以自身60秒 deadline rc2 終止。原 pending snapshot 保留，稍後 terminal 另記 `FIRST_QA_CLEANUP.json`。002 修正 readiness wait、run-root signal forwarding 後為前版7 cases PASS；003 再加入 persistent pause／explicit resume；004 採用 atomic metadata 修正後的現版 CLI／checkpoint。舊 receipts 不追補成現版 PASS；舊 preflight 版本的 source pins 和可用 fixture archives，各按實際保存範圍核對。

## Checkpoint metadata 的實際 lost-update 修正

`LOST_CHECKPOINT_METADATA_001.json` 保存了兩份真實 generations：`20261113T134025_52377f0d` 有255筆 test entries與新WIP，較晚的 `20261113T134112_35f0b1a1` 卻回到252筆且WIP消失。原收據檔都還在；舊 `save_current()` 在取得 checkpoint flock 前讀取 previous fields，排隊中的自動 refresh 因而可能寫回舊清單。

現版 `save_current()` 不再先讀 metadata；`checkpoint.save()` 在同一把 checkpoint lock 內，對 `None` 欄位選擇最新 committed value。明確空清單仍是有效更新。確定性兩writer測試先暫停 automatic writer 的 lock admission，完成另一個完整手動 generation，再讓 automatic writer提交，核對status／目標／completed／tests／unresolved／next action均保留。

`METADATA_RECOVERY_RUNTIME_QA.json` 另保存實際live-worker證據：在同一 origin namespace 確認 PID仍live時，恢復到256筆索引並加入WIP；合作式停止後經worker／supervisor／CLI自動refresh，所有指定metadata欄位與256筆索引仍相同。這補上實際觀測到的資料競態；不宣稱任意兩個明確覆寫同一欄位的操作會自動合併。

本輪沒有編譯器或 DUT 執行、沒有新 FFT／CRC／RF／部署／板卡／NIC 設定。原 full-RX003 的實際 compile inputs、payload／raw receipts 仍獨立核對；新 runner 的 preflight PASS 不等於重新執行過現版完整 FFT simulation，更不授予 full physical CDC／routed timing／RF time-phase 資格。

現版完整回歸 `HOST_NETWORK_TESTS_054.json` 為389／389 PASS；`RUNNER_LIFECYCLE_FINAL_AUDIT_001.json` 核對378來源／9明示prior變更／5新增、38個新owned wait witnesses、493 terminal registry rows與owned0。80shared sources、6歷史descriptors、3既有dirty、P3／guard／native及14generated post hashes保持。舊operator有1筆exit code未觀察，origin PID missing witness保留null；不以0補值。

後續[完整RX synthesis](FULL_RX_SYNTHESIS.md)已將 `synth-rxr1-control` 與 `synth-full-rx-path` 加入相同owned-worker／persistent gate。實際Vivado source-read後stop-before-synthesis、完整mapping、同DCP review及component defaults各有新收據；原004的八個Host cases保持原scope，不追補成新增兩入口的歷史證據。其他未使用的legacy入口仍未全面遷移。
