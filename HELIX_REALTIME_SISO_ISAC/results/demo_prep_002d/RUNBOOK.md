# V2.3 conducted 驗證

V2.3 是獨立的 Host 入口。沿用本次 P3PDU／P3PDUA 冷開機的 O_DIRECT K1、BOOT_GATE PASS、完整 UART 和 pcap；同一個 BOOTSESSION、4.900 GHz、DAC → 10 dB → ADC、無天線／放大器。私有 ILA 診斷是另一個程序。對照入口見 [V2.2 runbook](../demo_prep_002c/RUNBOOK.md)。

1. 在子專案設定 `PY=/home/lab609/.venv/bin/python3`、`D="$PWD/results/demo_prep_002d"`、`OLD="$PWD/results/demo_prep_002b"`。L 是實際開機目錄，R 選新的 session 目錄，傳給三個終端。先以 `sha256sum "$D/native/p3_continuous_session"` 核對 `93ebb083499fb390638bf956c1db9dfb485cc5470a2a0eb5dab0a008315329f6`；控制器與 worker 身分見 [放行收據](REVIEW.json)。保持自然 CPU 親和性、OPENBLAS_NUM_THREADS=1、原完整抓包及相同輸入。
2. 短場由終端二啟動既有唯讀 dashboard，`"$PY" -B "$OLD/viewer.py" "$R" --port 8765`。終端三用 `"$PY" -B "$OLD/producer.py" "$R" --wait-taken --interval 0.1 "$PWD/results/demo_prep_002/mixed30_final/fixtures/000.jpg" "$PWD/results/demo_prep_002/mixed30_final/fixtures/001.jpg"`。它會等服務、先送 preview，授權通過才開始正式逐張送。若本次改用相機 producer，仍遵守 CAMERA_READY 和既有 drop 規則。
3. 短場命令如下。授權在 MATLAB 暖機、preview 之後逐項詢問，拒絕或檢查失敗即停。確認 JPEG 2/2 CRC、源 SHA、兩張 RD、DONE32 16→18→34→36、零 lost/partial、RF_RESERVATIONS 有四筆，以及 RX 關閉。每個 COMM event 須指向最終 BURST.json 與可驗的 proof。

```bash
"$PY" -B "$D/demo.py" "$R" --boot-dir "${L:?}" --cycles 2 --windows 16 \
  --sensing-per-frame 1 --max-sense 2 --max-tbs 2 --max-grids 36 --max-seconds 60 --camera-wait 60
```

4. 短場通過後另取 R、重新由操作者授權。producer 換成同組 000.jpg 到 029.jpg。長場使用 `--cycles 30 --windows 16 --sensing-per-frame 1 --max-sense 30 --max-tbs 30 --max-grids 540 --max-seconds 120 --camera-wait 60`。用 [REPORT.md](REPORT.md) 記錄的預設排程。感測每筆 16、通訊每筆 2、N 次播完即停；終態預期 30 JPEG、30 RD、零 gap、DONE32=540、GRID_LIMIT。若遇多一筆 stamp、SHA 錯誤、磁碟錯誤、異常 cleanup，保留收據，停止本場。成對 PARTIAL 仍按原規則處理。Ctrl-C 或 `touch "$R/STOP_REQUEST.json"`；必要時操作者可立即斷電。
5. 保存 TDM_CONFIG、RF_AUTH、native receipt、RF_RESERVATIONS.tsv、USAGE.json、各 BURST／raw／index／proof、events、PUBLICATIONS、HOST_TIMES、兩端 worker waits、native_sync、SYSTEM、UART／pcap。本機-only `CAPTURE.ready.json` 是 decoder 的暫時輸入；完成的 COMM 有等內容同 inode 的 BURST.json。中斷時保留目錄，不在同一份授權上續跑。以第 2 至第 30 張已發布 JPEG 的 28 個間隔算 mean、線性 p95、max 和 >2 s 次數。實驗不完整時保留實際分母。

## 長場結束後核對暖態週期

V2.3 沿用 [V2.2 的 audit.summarize](../demo_prep_002c/audit.py#L44)。從子專案根目錄執行下列唯讀命令，`R` 指向已完成的 **30 張長場**。直接匯入函式可指定這一場；直接執行 `audit.py` 的主程式會重算內建的歷史場次並寫入 V2.2 的 TIMING.json。

```bash
"${PY:-/home/lab609/.venv/bin/python3}" -B - "${R:?請指定已完成的長場目錄}" <<'PY'
import sys
from pathlib import Path

sys.path.insert(0, str(Path("results/demo_prep_002c").resolve()))
from audit import summarize

result = summarize(Path(sys.argv[1]).resolve())
period = result["cycle_s"]
intervals = result["intervals_s"]
print(f"暖態 n={period['n']}  平均={period['mean']:.3f} s  "
      f"p95={period['p95']:.3f} s  最大={max(intervals):.3f} s  "
      f"超過 2 s={sum(value > 2 for value in intervals)}/{len(intervals)}")
PY
```

計時採 PUBLICATIONS.json 中相鄰 COMM 發布的單調時鐘。從第 2→3 張開始，30 張有 28 個間隔，p95 為線性插值。兩張短場只核對 JPEG、RD、用量與終態，暖態分母為零。BOOT04 長場依此入口得 1.823／2.053／2.197 s（平均／p95／最大），4/28 輪超過 2 s。[實機對照](../demo_onboard_20261207_v23/REPORT.md)
