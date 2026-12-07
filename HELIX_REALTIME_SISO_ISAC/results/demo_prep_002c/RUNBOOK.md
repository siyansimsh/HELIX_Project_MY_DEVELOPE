# V2.2 conducted 上板及效能量測

1. 使用本次冷開機的 BOOTSESSION、K1 與 boot_gate PASS。依 [V2.1 上板流程](../demo_prep_002b/RUNBOOK.md) 核對 UART、完整 pcap、獨占、SFP 與 DAC → 10 dB → ADC。每場使用新的輸出目錄與原本完整的 RF 授權。秒數從當場授權後建立的 deadline 起算。
2. 終端一設定下列變數。將相同的 L、R、OLD、PY、D 值提供給另外兩個終端；L 應已指向實際冷開機目錄。native 核對 SHA-256 為 `550d2de7b54a860ccbc5bf91098e192ac005f92269c7f06cd0886ab593aac215`。控制器、worker 計時程式及 RD reader 的 SHA 列在 [REVIEW.json](REVIEW.json)。

   ```bash
   cd /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC
   PY=/home/lab609/.venv/bin/python3
   D="$PWD/results/demo_prep_002c"
   OLD="$PWD/results/demo_prep_002b"
   R="$PWD/results/tdm22_$(date +%Y%m%d_%H%M%S)"
   export OPENBLAS_NUM_THREADS=1
   sha256sum "$OLD/native/p3_continuous_session"
   taskset -pc $$
   ```

3. 沿用原終端二的 `"$PY" -B "$OLD/viewer.py" "$R" --port 8765`，並在終端三啟動逐張 producer。驗證場固定來源與順序，授權前只有預覽。使用自然 CPU 親和性、相同 Python/MATLAB 版本、相同檔案系統與完整 pcap；避免同時執行人工 CPU 壓測。

   ```bash
   "$PY" -B "$OLD/producer.py" "$R" --wait-taken --interval 0.1 \
     "$PWD/results/demo_prep_002/mixed30_final/fixtures/000.jpg" \
     "$PWD/results/demo_prep_002/mixed30_final/fixtures/001.jpg"
   ```

4. 終端一以新授權跑兩張短場。

   ```bash
   "$PY" -B "$D/demo.py" "$R" --boot-dir "$L" --cycles 2 --windows 16 \
     --sensing-per-frame 1 --max-sense 2 --max-tbs 2 --max-grids 36 \
     --max-seconds 60 --camera-wait 60
   ```

   通過條件為 JPEG 2/2 CRC 及來源 SHA 一致、兩張 RD、DONE32 依序為 16、18、34、36，最終 RX 關閉。各 COMM event 指定的 decoder_proof 應能通過下列離線檢查。若有來源、額外 stamp、CRC、封存或同步異常，保存原始收據並先停。Ctrl-C 或 `touch "$R/STOP_REQUEST.json"` 依原生流程停止，需即刻切斷發射時由操作者斷電。

   ```bash
   PYTHONPATH="$D" "$PY" -B -c 'import sys; from pathlib import Path; from check import inspect_proof; print(inspect_proof(Path(sys.argv[1]))["result"]["crc_pass"])' "$R/decode_proof/0000.zip"
   ```

5. 短場通過後用新的 R 與另一份當次授權跑 30 張。終端三換成固定 30 個 fixture，其他參數相同。終端一改為 `--cycles 30 --max-sense 30 --max-tbs 30 --max-grids 540 --max-seconds 120`。預期 30/30 JPEG CRC、30 RD、零 drop、零 PARTIAL、DONE32=540、GRID_LIMIT。到 deadline 即依實際分母記錄。若需與 V2.1 在同一次開機交錯比較，每次使用相同 30 個輸入、完整抓包、相同環境與各自新授權。
6. 保存完整目錄，尤其是 PUBLICATIONS、TDM_RECEIPT、HOST_TIMES、native_sync、SYSTEM、HOST_START／END、IPC_WAITS 與兩個 MATLAB_WAITS。以第 2 次已發布 JPEG 到第 30 次的 28 個相鄰間隔比較平均、線性插值 p95、最大值與逾 2 s 的數量。下式只讀實機收據。延遲達標與完整性分開判定。

   ```bash
   PYTHONPATH="$D" "$PY" -B -c 'import sys; from pathlib import Path; from audit import summarize; r=summarize(Path(sys.argv[1])); print(r["cycle_s"], "over_2s",sum(x>2 for x in r["intervals_s"]))' "$R"
   ```

退回 V2.1 使用它的入口與新授權。收據目錄分開保存。[V2.1 runbook](../demo_prep_002b/RUNBOOK.md)
