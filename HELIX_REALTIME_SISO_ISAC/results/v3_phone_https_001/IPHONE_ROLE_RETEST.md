# iPhone 延後送第一張與續期重測

本場使用實體 iPhone Safari、tailnet HTTPS、Host MATLAB 和 `OFFLINE_SHIM`。目標是讓第一張 JPEG 在原本的 COMM 額度內完成，再用一次續期恢復 SENSE。操作者需要一個前景終端輸入 `yes`，另一個終端觀察收據。

1. 在兩個終端進入 `HELIX_REALTIME_SISO_ISAC` 子專案。依既有手冊的「建立 HTTPS 入口」第 1 步建立本場自己的 Serve 快照目錄，確認 8443 可用。終端 A 執行下列命令，把印出的完整 `R` 路徑複製到終端 B。這條啟動命令選用預設的 loopback emulator。[Serve 建立與恢復手冊](RUNBOOK.md)

   ```bash
   PY=/home/lab609/.venv/bin/python3
   R="$PWD/results/tdm3_phone_role_$(date +%Y%m%d_%H%M%S)"
   ORIGIN=https://eecslab609.tail367d1b.ts.net:8443
   printf 'R=%s\n' "$R"
   OPENBLAS_NUM_THREADS=1 "$PY" -B results/demo_prep_003/demo.py "$R" \
     --seconds 120 --extend 120 --port 0 --phone-port 18765 --phone-origin "$ORIGIN"
   ```

2. 終端 B 設定同一個 `R` 與 `SETUP`，依手冊第 3 步核對本場 `PHONE_SERVICE.json`，新增並驗證 8443 的轉送。在 iPhone 開啟上述網址，輸入本場配對碼。先停在「已配對」，保留第一張給 SENSE 耗盡後送出。將配對碼留在操作者終端。[配對及 Serve 操作](RUNBOOK.md)

3. 終端 B 執行下列觀察。出現 `SENSE_QUOTA_EXHAUSTED` 的那一列時，確認 `remaining_sense=0`、`remaining_comm=120`、`remaining_grids=240`。續期提示可能先出現，先保留提示。依實際收據決定送圖時機。

   ```bash
   tail -n +1 -F "$R/ROLE_SCHEDULER.jsonl"
   ```

4. iPhone 點「開始送圖」並允許相機，觀察送出成功數與「Encoder 已取走」增加。終端 B 的 Ctrl-C 可結束 `tail`。執行下列命令，確認第 121 筆預留為 `COMM`、`senses=120`、`comms=1`，並有第一張 `FRAME_COMPLETE`。記下手機畫面上的計數。

   ```bash
   awk -F '\t' 'NR==1 || ($1>=119 && $1<=124) {print $1,$2,$4,$5,$6,$11}' "$R/RF_RESERVATIONS.tsv"
   rg -l '"delivery": "FRAME_COMPLETE"' "$R/events" | head
   ```

5. 在原期限內，回終端 A 對續期提示輸入一次 `yes` 並按 Enter。等「續期 1 已生效」，在終端 B 核對下列資料。兩個角色上限應各為 240，總 grids 上限為 4320；累計用量延續。驗收要看到新的 SENSE 預留（`senses=121`）及對應的 RD 事件。若第一張尚未成功就到期，將這一場記為未通過，保留收據。

   ```bash
   cat "$R/LEASE.json" "$R/authorizations/accepted_1.json" "$R/USAGE.json"
   awk -F '\t' '$2=="SENSE" && $4==121 {print "resumed burst", $1, "deadline_ns", $11}' "$R/RF_RESERVATIONS.tsv"
   ```

6. 手機點「停止送圖」。新 SENSE 已發布且手機至少一張成功後，在 Host dashboard 按 STOP，或在終端 A 按 Ctrl-C。等終端 A 收尾，執行下列交叉核對。第一張的 ingress、taken、解碼 JPEG 應有相同 SHA。第一個 COMM 使用原期限，第一個恢復的 SENSE 使用核准的新期限。最後依手冊「恢復現場」移除本場 8443，確認 `restored` 檢查通過。[Serve 恢復步驟](RUNBOOK.md#恢復現場)

   ```bash
   /home/lab609/.venv/bin/python3 -B - "$R" <<'PY'
   import csv, json, sys
   from pathlib import Path
   root = Path(sys.argv[1]).resolve()
   def read(name): return json.loads((root/name).read_bytes())
   cfg, ready, end = (read(p) for p in ('TDM_CONFIG.json','CAMERA_READY.json','TDM_RECEIPT.json'))
   assert cfg['mode'] == 'OFFLINE_SHIM' and end['mode'] == 'OFFLINE_SHIM'
   emulator = read('P3_EMULATOR_RECEIPT.json')
   assert emulator['hardware_accessed'] is False and emulator['rf_operations'] == 0
   frame = read(next(root.glob('ingress/camera/tdm-phone-*/0000000000000001/FRAME.json')))
   taken = read(Path('taken')/frame['source_id']/'0000000000000001.json')
   assert taken['run_id'] == cfg['run_id'] and taken['source_id'] == frame['source_id']
   assert taken['camera_frame_id'] == frame['camera_frame_id'] == 1
   with (root/'RF_RESERVATIONS.tsv').open() as stream:
       rows = list(csv.DictReader(stream, delimiter='\t'))
   first = next(r for r in rows if r['role']=='COMM')
   resumed = next(r for r in rows if r['role']=='SENSE' and r['senses']=='121')
   ack, grant = read('authorizations/accepted_1.json'), read('authorizations/renew_1.json')
   assert int(first['burst']) == 121 and int(first['deadline_ns']) == ready['deadline_ns']
   assert int(resumed['deadline_ns']) == int(ack['deadline_ns']) == ready['deadline_ns']+120_000_000_000
   exhausted = next(n for n in map(json.loads,(root/'ROLE_SCHEDULER.jsonl').read_text().splitlines())
                    if n['phase']=='SENSE' and n['reason']=='SENSE_QUOTA_EXHAUSTED')
   assert exhausted['monotonic_ns'] <= frame['host_received_monotonic_ns'] <= taken['taken_ns'] < grant['confirmed_ns']
   events = [read(p) for p in (root/'events').glob('*.json')]
   delivered = next(e for e in events if e.get('delivery')=='FRAME_COMPLETE' and e['frame_id']==frame['frame_id'])
   assert delivered['crc'] and delivered['frame']['sha256'] == taken['jpeg_sha256'] == frame['jpeg_sha256']
   assert any(e['name']==f"SENSE_{int(resumed['burst']):04d}" and e['state']=='COMPLETE' for e in events)
   assert int(end['usage']['limits']['communication_tbs']) == int(end['usage']['limits']['sensing_bursts']) == 240
   assert end['rx_enabled_after']=='false' and end['end_reason'] in ('DASHBOARD_STOP','CTRL_C') and end['degraded']==0
   print('PASS', cfg['run_id'], 'JPEG SHA-256', frame['jpeg_sha256'], 'COMM burst', first['burst'],
         'resumed SENSE burst', resumed['burst'], 'JPEG', end['jpeg_frames'], 'RD', end['rd_maps'], 'RF', emulator['rf_operations'])
   PY
   ```

## 12 月 8 日原場次對照

原場次的第一張 JPEG 已入列。來源為 `tdm-phone-77440ed2b1cde0ef`，相機與 Host frame ID 都是 1，2,138 B，SHA-256 為 `7e5ddf6d9824f42182829cbaa26f554dc702db5289c4d2725814927520823ceb`。入口保存的欄位對應 `Content-Type=image/jpeg`、`X-Camera-Source`、`X-Frame-Id=1`、`X-Camera-Unix-Ns=1796705988730000000` 及 `X-Camera-Performance-Ms=68348`。檔案是 160×90 的 baseline JPEG，含 EXIF、三個分量、4:2:0 取樣，Pillow 讀成 RGB。Ingress 產生一個 2,688 B 的 TB。場末的佇列計數為 accepted 1、pending 1、dropped 0、consumed 0。[FRAME.json](../tdm3_phone_20261208_125446/ingress/camera/tdm-phone-77440ed2b1cde0ef/0000000000000001/FRAME.json) · [Ingress 收尾](../tdm3_phone_20261208_125446/ingress/RECEIPT.json)

手機時間為臺北時間 12:59:48.730。Host 在 monotonic 3431204012743530 ns 受理，距 READY 已過 224.860 秒，距期限還有 74.791 秒。Host 寫入 FRAME 收據的檔案時間為 12:59:48.959，兩者相差約 0.23 秒，包含傳輸與落盤時間。此場沒有雙向校時資料可拆出手機的時鐘偏差。兩個 MATLAB worker 已暖機，第一個 SENSE 也已完成。程式從本場 ingress 的 FIFO 交給 encoder，`taken/<source>/<frame>.json` 在 encoder 發布 REQUEST 時產生。[READY](../tdm3_phone_20261208_125446/CAMERA_READY.json) · [第一個 SENSE](../tdm3_phone_20261208_125446/p3_run/Burst_1/BURST.json) · [encoder](../demo_prep_003/encoder.py)

與原先桌面 4/4 流程相比，第一個影響取圖的差異發生在 Host 選擇下一個角色。手機送出之前，Host 已發布第 301 個 SENSE JOB，native 的 300 次 SENSE 預留已全部用完，還有 300 COMM、600 grids。舊 Host 等第 301 個 SENSE 收據，直到期限都沒有再從相機 FIFO 取圖。場根有 **301 個 JOB 檔、300 筆 native 預留**。本次重測用它們的序號對照 Host 提交與 native 預留，維持既有路徑。[JOB 301](../tdm3_phone_20261208_125446/JOB_301.json) · [原場終止收據](../tdm3_phone_20261208_125446/TDM_RECEIPT.json) · [原桌面 4/4](rehearsal1/VERIFIED.json)

## 桌面回歸重現

在實驗室主機的子專案根目錄執行。這組工具使用本機已有的 MATLAB、native/shim build、JPEG fixture 與 Chrome 假相機。每個命令寫入新的目錄或檔案。兩個故障注入案例分別重現超額 SENSE 的 native 等待，以及延後 Host 看見 COMM 收據，方便逐一檢查另一個角色與 STOP。

```bash
export OPENBLAS_NUM_THREADS=1
PY=/home/lab609/.venv/bin/python3
D=results/demo_prep_003
P=results/v3_phone_https_001
N=$(date +%Y%m%d_%H%M%S)
"$PY" -B "$D/test_role_budget.py"
"$PY" -B "$P/test_boundaries.py" "$P/api_$N.json"
"$PY" -B "$P/rehearse.py" "normal_$N"
"$PY" -B "$P/rehearse.py" "late_$N" --late
"$PY" -B "$D/cases.py" "$P/limits_$N" stop expire
"$PY" -B "$D/test_native_wait.py" "$P/sense_wait_$N"
"$PY" -B "$D/test_native_wait.py" "$P/comm_wait_$N" --hold-comm-receipt
```
