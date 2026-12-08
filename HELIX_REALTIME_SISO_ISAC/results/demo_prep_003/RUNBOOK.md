# V3 連續 conducted demo 現場流程

在子專案根目錄操作。每次使用新的 session 目錄。普通場沿用 P3PDU／P3PDUA 的 boot_gate、完整 UART 與 pcap。V3 使用同一個 native 程序交替發送固定 frame101 的 SENSE 和相機 TB 的 COMM。相機暫停時，SENSE 繼續，畫面保留上一次通過 CRC 的 JPEG。

## 開始前

1. 確認目前 BOOTSESSION 的 `put_K1.json`、`BOOT_GATE/BOOT_GATE.json` 及 gate 指向的 native 收據存在，gate 為 PASS。卡／BOOT 與 gate 相符。確認 DAC → 10 dB → ADC、無天線或放大器、板卡獨占，普通場的 HW Manager 已斷線。
2. 開妥此場 UART 和原參數完整 pcap。核對 enp2s0、MTU 9000、UDP 10000–10002 與在場 STOP 操作者。V3 自動把開機目錄內既有的 `session.pcap` 和 `uart.tsv` 自本場起算的增量計入上限。若記在其他位置，每份加一個 `--evidence-log 絕對路徑`。收尾時由操作者停止自己的 logger 並保存統計。
3. 核對 native。SHA-256 為 `103d0ded8e2b4ce5d20a07f13f35dc0d6da8174ec9ef8042c3ea1e7d36c23477`。建置來源和 shim 身分見 [BUILD_RECEIPT.json](native_final/BUILD_RECEIPT.json)。

```bash
cd /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC
PY=/home/lab609/.venv/bin/python3
D="$PWD/results/demo_prep_003"
sha256sum "$D/native_final/p3_continuous_session"
```

## 一條指令啟動

把 `L` 指向本次通過 gate 的實際開機目錄。下列指令開啟本機 dashboard、既有相機 HTTP 接收端、MATLAB encoder／decoder 和 native。看到授權提問時由在場操作者逐項回答。前置啟動與 MATLAB 暖機在授權計時之前，原 deadline 從完成確認時起算。

```bash
OPENBLAS_NUM_THREADS=1 "$PY" -B "$D/demo.py" "$PWD/results/tdm3_$(date +%Y%m%d_%H%M%S)" --boot-dir "${L:?請指定這次開機目錄}"
```

在 lab 主機開啟終端顯示的 dashboard 網址，預設 `http://127.0.0.1:8765`。既有相機使用終端顯示的另一個 origin、該 session 的 `ingress/CREDENTIALS.json` 和原有的 `POST /api/camera`。使用既有檔案 producer 時，可在同一條指令加上 `--producer-jpeg 路徑`，可重複指定。它透過相同 HTTP 入口送圖、確認 SHA、等 encoder 取走才送下一張，輸入來源會寫入設定。使用手機相機時，依專用程序新增 8443 的 Tailscale Serve 轉送，以本場一次性配對碼取得相機權限。[手機架設、配對與移除](../v3_phone_https_001/RUNBOOK.md)

預設為 SENSE N=16、COMM 每 TB N=2，初段 300 秒，每次續 300 秒。例 `--seconds 180 --extend 120 --keep 5 --disk-mib 512`。初段允許 1–900 秒，續期允許 1–300 秒。每個授權秒另配一個 SENSE、一次 COMM，以及兩者所需的 grids。300 秒、N=16 的上限為 300 SENSE、300 COMM、5,400 grids。提早用完某一角色或總 grid 額度時 native 會等待授權或期限；每次提交先全額預留。N=64 須當次明確選用 `--windows 64`。

## 續期、停止與收尾

Dashboard 會顯示本場的 RD 極性校正狀態。預設關閉，啟動時加 `--polarity-correct` 可同時保留原圖與可計算的校正圖。兩種設定都在 `TDM_RECEIPT.json` 的 `polarity_bursts` 記錄每個 SENSE／COMM burst 相對 w1 的正、負、無法判定窗數。[iPhone 交接與極性重測步驟](../v3_release_handoff_001/IPHONE_RETEST.md)

- 剩 60 秒內終端與 dashboard 顯示續期提示。在同一個操作者終端輸入小寫 `yes` 再按 Enter，待「續期已生效」後核對 `authorizations/renew_N.json` 與 `accepted_N.json`。每次只增加一段，保留原來尚餘的秒數。輸入 `no` 會留下拒絕收據，原期限內可繼續。未回答或終端 EOF 會在原期限停止。
- Dashboard「停止本場」或終端 Ctrl-C 都寫本場 `STOP_REQUEST.json`。現場也可在本場根目錄手動建立同名檔。等待已提交的有限 replay 收尾。核對 `TDM_RECEIPT.json`、`p3_run/P3_SESSION_RECEIPT.json`、`rx_enabled_after=false`、空的 `cleanup_error` 與實際終止原因。若清理失敗，保留現場，不接續下一段。維持原本現場緊急斷電流程。
- 少送可繼續的條件與停場故障見 [REPORT.md](REPORT.md)。遇到 `DEGRADED` 時對照該 event 的 `window_census`。不在另一個 socket 上手動 POP，不以同一筆授權重送。下一場取新的目錄與授權。
- 預設各保留最新 8 個感測 aperture 與 8 個相機 frame，總上限 2,048 MiB。磁碟預留不足會報 `DISK_LIMIT`。保留終態、授權、預留台帳、索引與 `retired/`。若需完整保存更多窗，開場前調整 K 與上限。
- 每輪看 `CYCLE_TIMING.json`，相鄰 COMM／成功 JPEG 的區間看 `TIMING.json`。供電／射頻品質和峰值使用該次實機的原始收據判讀。比較版本時同時註明相機斷線區間及 warm 分母。

## localhost 預演

下列一條指令使用本機 shim、既有 producer 與 JPEG。dashboard 與 STOP／續期和現場共用入口。

```bash
OPENBLAS_NUM_THREADS=1 "$PY" -B "$D/demo.py" "$PWD/results/tdm3_local_$(date +%Y%m%d_%H%M%S)" --producer-jpeg "$PWD/results/demo_prep_002/mixed30_final/fixtures/000.jpg" --seconds 90 --extend 60
```

結束後可用 `"$PY" -B "$D/viewer.py" "$R" --port 8765` 查看既有 session，其中 `R` 為實際 session 路徑。舊 frame 讀其摘要，保留期內的 frame 可查看原始產品。

2026/12/08 版的主機效能基準使用相同的 30 張 JPEG 與 localhost shim。可在本場的 HOST_TIMES、native_sync、SYSTEM 和 PUBLICATIONS 對照 SENSE、COMM、encoder 與磁碟同步，並保留原本的授權和 STOP 程序。[逐階段比較](../demo_v3_perf_001/REPORT.md)
