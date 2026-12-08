# V3 實體 iPhone 重測

目標是用 Safari 拍攝至少 10 張不同 JPEG，跨過第 8 張（generation 7、slot 1），核對每張從 ingress 到解碼的身分，以及各 burst 相對 w1 的符號收據。每個模式都使用新場次。下列第一輪為實體 iPhone 搭配 Host `OFFLINE_SHIM`，RF 次數應為零。

## 啟動與送圖

1. 進入子專案，在終端 A 執行 [手機手冊「建立 HTTPS 入口」第 1 步](../v3_phone_https_001/RUNBOOK.md)。這會建立本場專用的 Serve 快照、確認 8443 可用，並定義 `ORIGIN`、`D`、`PY`、`PHONE`、`SETUP`。在同一終端啟動預演，抄下顯示的 `R` 與 `SETUP` 供終端 B 使用。

   ```bash
   cd /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC
   R="$PWD/results/tdm3_phone_release_$(date +%Y%m%d_%H%M%S)"
   printf 'R=%s\nSETUP=%s\n' "$R" "$SETUP"
   OPENBLAS_NUM_THREADS=1 "$PY" -B "$D/demo.py" "$R" \
     --seconds 120 --extend 120 --keep 12 --port 0 \
     --phone-port 18765 --phone-origin "$ORIGIN" --polarity-correct
   ```

2. 終端 B 依 [同一手機手冊第 3 步](../v3_phone_https_001/RUNBOOK.md) 驗證 `PHONE_SERVICE.json`，只新增本場 8443 轉送。開啟 Host 終端列出的 dashboard，確認「RD 極性校正：開啟」。iPhone Safari 在 tailnet 開啟 `ORIGIN`、使用這次的一次性配對碼，等相機顯示 READY 再開始送。移動鏡頭，讓各張畫面容易辨認。
3. 送滿至少 10 張，途中可暫停幾秒再繼續。先在手機停止送圖，等已接受、Encoder 已取走與 dashboard 完整 JPEG 數一致。第 8 張要在 dashboard 成為 `FRAME_COMPLETE`。若時間不足，依終端提示續期，計時以本場收據為準。
4. 依 [手機手冊「恢復現場」](../v3_phone_https_001/RUNBOOK.md#恢復現場) 移除本場轉送並驗證 before／restored。再在 dashboard 按「停止本場」，等待 `TDM_RECEIPT.json` 和 native 收尾。用下列唯讀命令驗收。

   ```bash
   /home/lab609/.venv/bin/python3 -B results/v3_release_handoff_001/verify_phone.py \
     "$R" --mode OFFLINE_SHIM --polarity-correct
   ```

   PASS 會列出場次、JPEG 數、COMM 次數、極性 burst 數、停止原因與 RF 次數。逐代可查 `encoder/generation_00000007/{WORKER_RELEASE,RELEASE_WAIT,RING_RELEASE}.json`。`missing_retries` 大於零且終態為 `VERIFIED` 屬於成功等待。每張的所有 COMM chunk 都要 CRC 通過，最終 JPEG SHA 要與 ingress、taken 相同。核對工具也會檢查 terminal 每個已預留 burst 和 event 的符號統計，以及 native 關閉 RX、cleanup 無錯。

## 預設設定與 conducted 對照

- 驗證預設值時，用新 session 與新 Serve 快照重做，從啟動和驗收兩條指令移除 `--polarity-correct`。dashboard 應顯示「關閉」。每個 burst 照樣留下 `positive`、`negative`、`undetermined`。數量加總應等於本 burst 預留的窗數。不要求現場一定出現反相。
- 若要重測原來的 **PHYSICAL_CONDUCTED** 條件，由現場操作者另依 [conducted 手冊](../demo_prep_003/RUNBOOK.md) 核對當次 BOOTSESSION、gate、記錄器與接線。在上述啟動命令加入 `--boot-dir "${L:?請指定本次通過 gate 的開機目錄}"`，完成當次終端授權。驗收改用 `--mode PHYSICAL_CONDUCTED`，校正選項與啟動時一致。這會實際使用 RF。此次開發與自動測試只執行了零 RF 路徑。
