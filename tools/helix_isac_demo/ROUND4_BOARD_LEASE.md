# 第四輪：Single JPEG Board Lease 修正與下次 conducted 操作

狀態：**Host-only PASS；未取得新的 RF 結果。** 2026/11/12 `_008` 的 `P3ISAC_decea719b9b2_A10_R1` 已消耗 `RECEIVE_CLAIM.json`，在 `parent_lock()` 因沒有 board lease 而停止。舊 package、batch、campaign 均封存，不可重試。

## 已驗證的 lease 契約

11/11 47-chunk conducted MP4 的實際入口是 `research/HELIX_P3_MP4_OUTPUT_POLL_BUFFER_20261111_001/p3/fast_native.sh` → `fast_coordinator.py::execute`。後者先檢查 authorization 和 Host preflight，再由 `resource_lease.py::capture_lease(q, mo)` 以非阻塞 `flock` 取得 canonical `A01_BOARD_EXCLUSIVE.lock`。它在持鎖期間重新驗證 authorization、建立 claim，然後逐 chunk 執行 P3 child。11/11 `results/p3_mp4_30s_conducted_20261111_003/report_001/REPORT.json` 的 R1/R2 各為 47/47，整檔 SHA 通過。這個 fast coordinator **沒有呼叫** `q.execute()`；新單張入口重用已驗證的 `capture_lease` helper，包住隔離 parent 的 `execute()`。

`capture_lease` 將同一個鎖檔 file description 設為 parent 的 `_capture_owner_lock`，並將鎖 FD 加入 child `Popen.pass_fds`。`parent.execute()` 的 `parent_lock(LOCK, _capture_owner_lock)` 檢查 FD 存在且 `/proc/self/fd` 指向 canonical lock；缺少它即拋 `USE_LOW_TIME_CAPTURE_COORDINATOR_WITH_BOARD_LEASE`。P3 parent 另以 `HELIX_MP4_LOCK_FD` 與 `pass_fds` 傳給 `p3_capture_timing.py`，再傳給 `run_chunk.py`、`live_capture.sh`；shell 以 `flock -n` 核對同一鎖。正常返回或 Python exception 時，context manager 在 `finally` 還原 subprocess proxy、清除 owner 並關閉 FD。child 的 EXIT/INT/TERM trap 收尾 PCAP；P3 parent 將 child 失敗記為 `STOP_FAILED_NO_RETRY`。

目前 live child 的 `subprocess.run` 與 timing wrapper 沒有整體 timeout。若 child 永久卡住，Host 不會自動在固定秒數內釋放 lease；現有 `timeout_no_data` 是 runner 內的接收分類，不等同整體程序 watchdog。此次 Host-only 測試沒有宣稱驗證卡住的實板程序。

## 新入口與封裝

修正前：`single_entry.receive` → 消耗 claim → `parent.execute()` → `_capture_owner_lock=None` → PREBOARD_STOP。

修正後：`single_entry.receive` → 驗證網頁／MATLAB READY、session、未消耗 claim → campaign lock → `p3_single_capture_coordinator.board_lease` → 消耗 claim → 建立 P3 proposal/authorization → `capture_coordinator.execute` → `parent.execute()` → P3 完成／raw 身分驗證 → 同一 raw 發布 `SOURCE_READY`。取得 board lease 失敗時，claim 尚未消耗；claim 消耗後的例外會留下 `ISAC_SINGLE_STOP.json`，不寫成功收據。沒有直接設定 `_capture_owner_lock`，沒有修改 `resource_lease.py::parent_lock` 或 P3 child/PHY。

新 package：`results/isac_p3_frame101_20261112_009/`。新 campaign：`results/isac_single_conducted_ready_20261112_003/`。固定 batch：`P3ISAC_8f0d9b4ebb8d_A10_R1`。這是新的單次 claim 命名空間；目前只有 `CAMPAIGN.json` 和 SHA，沒有 `SESSION.json`、`RECEIVE_CLAIM.json` 或 RF 結果。frame 101 JPEG 為 1,798 bytes，SHA-256 `c440320f9b610aa20030bb48ca14a9e4590556e34130b940f7268b5f33f3f1e8`，單 TB 為 2,688 bytes。固定 exact 4.900 GHz、BW_LOW、SCS 30 kHz、`n_re=145`、QPSK 490/1024、TX7.2x → RX7.2x → Host；RX-disabled priming、measured、P3 output-complete/fault gate 不變。

## Host-only 回歸

從專案根目錄執行：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest \
  tools.helix_isac_demo.tests.test_p3_single_board_lease -v
python3 tools/helix_isac_demo/p3_single.py check \
  --output results/isac_p3_frame101_20261112_009
python3 results/isac_p3_frame101_20261112_009/operator/single_entry.py check \
  --campaign results/isac_single_conducted_ready_20261112_003
```

`results/isac_p3_board_lease_host_20261112_001/POST_PACKAGE_EXIT.json` 記錄 9/9 PASS、0 skip/fail/error、0 RF、未觸及 UART；`POST_PACKAGE_TEST.log` 有逐項名稱。`results/isac_p3_frame101_20261112_009/INACTIVE_AUTH_GATE_RECEIPT.json` 證明 inactive authorization 在網路／板卡前被拒絕、沒有 claim。`OFFLINE_LAYOUT_RECEIPT.json` 和 `PARENT_BINDING_RECEIPT.json` 證明新單 TB 的原生 layout 與 P3 binding；這些均非 live RF qualification。MP4 回歸只核對 11/11 pin/47/47 收據並測試歷史 `continuation_ok` 的 Host 邏輯，沒有重跑 47-chunk PHY。

## 下一次上機：先核對，再執行一次

以下 `confirm-board`、`receive` 指令是**未來現場執行方案**，不屬於第四輪 Host-only 授權。從 `/home/lab609/HELIX_Project_My_Develope` 執行。開始前核對：

1. 當前板卡確為 P3 BOOT，SD/BOOT image SHA-256 為 `867e2b05b92118efc8bca96a351a74ff835b2c5ee69c0ad373a0cfb6fec29a28`；記錄當前 `session_id`，並再次確認從 recovery 證據時刻至今沒有 reboot／換 SD 或 BOOT。舊 `_008` 的 20:05 power-cycle 記錄只能作歷史線索，須重新確認現在仍是同一 session。若已重啟，建立新的 session 與 recovery evidence。不要以 `0xB000D030` 作 BOOT 身分證據。
2. 10 dB conducted 接線：TX 停止後確認 TX PAD 10 dB、RX added PAD 0 dB、總衰減 10 dB；板卡、專用網路和 UART 獨占。`/dev/ttyUSB1` 應由此 ZCU208 的既有 screen 使用，不新增第二個 UART reader。對 screen 啟用本次新檔 `results/isac_single_conducted_ready_20261112_003/UART_CURRENT_SESSION.log`，驗證它可讀且屬當前 session。舊 `_002` UART log 為 0 bytes，不可當作本次操作紀錄。
3. 建立本次實際 `RECOVERY_EVIDENCE_JSON`。若選 `authorized-power-cycle`，JSON 至少要有當前 `session_id`、上述 `boot_sha256`、`operator_confirmed_current_session: true`、`power_cycle_completed: true`、實際 `boot_time_local`。若選 `completed-session-continuation`，須指向同一 session 的有效已完成 campaign，且中間沒有 STOP；舊 `_008` PREBOARD_STOP 不是完成 campaign。不得只複製舊 JSON 冒充現在的確認。
4. 在執行 `receive` 的**同一個原生終端**完成 `sudo -v` 和 `sudo -n true`。確認 PCAP 網卡 `enp2s0` 與控制路由、TCP/UDP 埠、唯一 screen 及新結果路徑均可用。`receive` 會在其既有 Host preflight 中再次驗證。

現場可在第二終端先用下列指令建立本次 UART log；`SCREEN_ID` 要手動填入 `sudo screen -ls` 顯示、確實持有此 ZCU208 `/dev/ttyUSB1` 的既有 screen，不啟動新 reader：

```bash
cd /home/lab609/HELIX_Project_My_Develope
sudo -v
sudo -n true
sudo fuser -v /dev/ttyUSB1
sudo screen -ls
python3 - <<'PY'
from pathlib import Path
node = Path('/sys/class/tty/ttyUSB1/device').resolve()
serials = [(p / 'serial').read_text().strip()
           for p in node.parents if (p / 'serial').is_file()]
assert '582512176741' in serials, 'UART is not the expected ZCU208'
print('ZCU208_UART_ID_PASS')
PY
SCREEN_ID='ACTUAL_ROOT_SCREEN_ID'
UART_LOG="$PWD/results/isac_single_conducted_ready_20261112_003/UART_CURRENT_SESSION.log"
sudo screen -S "$SCREEN_ID" -p 0 -X log off
sudo screen -S "$SCREEN_ID" -p 0 -X hardcopy -h \
  "$PWD/results/isac_single_conducted_ready_20261112_003/UART_INITIAL_SCREEN.log"
sudo screen -S "$SCREEN_ID" -p 0 -X logfile "$UART_LOG"
sudo screen -S "$SCREEN_ID" -p 0 -X logfile flush 1
sudo screen -S "$SCREEN_ID" -p 0 -X log on
sudo chmod 0644 "$UART_LOG"
test -r "$UART_LOG"
```

`UART_INITIAL_SCREEN.log` 可用來人工核對當前 BOOT/session；新 log 從此時起記錄本次嘗試。`CURRENT_UART_LOG` 應設為上面 `UART_LOG` 的絕對路徑。若 `screen`、USB serial、log 或 BOOT/session 身分不相符，停在 `confirm-board`／`receive` 之前；不得用舊 `_002` 的 0-byte log。

第一終端先啟動網頁和持續 MATLAB worker，瀏覽器開 `http://127.0.0.1:8767/`，等 `READY`：

```bash
cd /home/lab609/HELIX_Project_My_Develope
python3 -m tools.helix_isac_demo.one_shot serve \
  --root results/isac_conducted_web_20261112_002 \
  --session-id P3ISAC_8f0d9b4ebb8d_A10_R1 \
  --mode conducted --port 8767
```

第二終端在完成上述現場核對後執行；將 `CURRENT_P3_SESSION`、`RECOVERY_EVIDENCE_JSON`、`CURRENT_UART_LOG` 換成本次實際值。以下 recovery method 只適用於已實際完成且可證明的 power cycle：

```bash
cd /home/lab609/HELIX_Project_My_Develope
python3 results/isac_p3_frame101_20261112_009/operator/single_entry.py confirm-board \
  --campaign results/isac_single_conducted_ready_20261112_003 \
  --session CURRENT_P3_SESSION \
  --boot-sha 867e2b05b92118efc8bca96a351a74ff835b2c5ee69c0ad373a0cfb6fec29a28 \
  --tx-pad-db 10 --rx-added-pad-db 0 --total-attenuation-db 10 \
  --conducted --physical-confirmed --tx-stopped --exclusive-board --network-uart-ready \
  --recovery-method authorized-power-cycle \
  --recovery-evidence RECOVERY_EVIDENCE_JSON
sudo -v
sudo -n true
python3 results/isac_p3_frame101_20261112_009/operator/single_entry.py receive \
  --campaign results/isac_single_conducted_ready_20261112_003 \
  --session CURRENT_P3_SESSION --uart-log CURRENT_UART_LOG \
  --one-shot-root results/isac_conducted_web_20261112_002 --authorize-rf
```

`receive` 是單次 RF 授權；最多一個 P3 acquisition、一次 RX-disabled priming 與一次 measured，無重試。成功後 `ISAC_SINGLE_COMPLETE.json`、parent `CHUNK_0_RESULT.json`、`SOURCE_READY.json`、網頁 `RECEIPT.json` 應綁定同一 acquisition ID/raw SHA，並有 RX JPEG SHA/CRC 及 symbol 2 的 580 個複數 CFR。若失敗，保留 `ISAC_SINGLE_STOP.json`、parent/child 收據和 UART log，按最先失敗的 gate 分類；不可重跑同一 claim。
