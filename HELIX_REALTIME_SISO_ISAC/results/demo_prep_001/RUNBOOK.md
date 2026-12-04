# 下週 conducted demo 操作順序

## 審查前可做的離線展示

從子專案根目錄在 lab 主機執行。第一個指令只啟動觀看頁面。開啟終端顯示的本機網址，選「依序重播」可看歷史產品更新。切換 w0／w1 或原始 RD 可查看同一筆資料。按 Ctrl-C 關閉觀看頁面。

```bash
PY=/home/lab609/.venv/bin/python3
D=results/demo_prep_001
"$PY" -B "$D/dashboard.py" "$D/replay_boot02" --port 8765
```

查看真正交錯的離線流程時，將最後的目錄換成 `"$D/tdm16_001"`。其中第二張 JPEG 的通訊 burst 為 PARTIAL，請觀察畫面先保留上一張，後續才更新。完整重跑使用新的輸出目錄，於子專案根目錄執行下列指令。這個入口預設使用 localhost 模擬板。

```bash
"$PY" -B "$D/tdm.py" "$D/tdm_offline_check_$(date +%s)" \
  --cycles 1 --windows 16 --jpeg "$D/decode_boot02_002/frames/frame_101.jpg"
```

## 審查通過後的實板順序

1. 另行取得當次寫卡授權，依候選卡流程從 P3PDU 還原原卡，再 put P3PDUA。核對 K1、12 個檔、BOOT `af817d3b…` 和 Host `36e03ef1…`，執行既有卸載、UART、pcap 與冷開機程序。[候選卡流程](../../runbooks/p3_p0/CANDIDATE_CARDS.md)
2. 冷開機第一個 RF session 為 boot_gate 的 S4 N=16。只用這份 S4 收據判定。FAIL 先保留 DONE32、drain sent／received、配對 raw／stamp、FIFO 殘留、lost、UART、pcap、逐窗 SNR／EVM／相位，再記錄「有開窗、低品質」「確認零開窗」或「證據不足／其他」。若只有 sent=0，須核對 FIFO 與 TX 完成佐證後才歸類。0 窗的 SNR 記 N/A。依原規則處理冷卻、重試或程序停止。[boot_gate](../../runbooks/p3_p0/BOOT_GATE.md)
3. boot_gate PASS 後，依原流程分別授權 S5 N=64 和每次 RDGUI 3×16。同一個 BOOTSESSION 內做 2–3 次 RDGUI，每次使用新 run-id、目錄與授權。保存未校正圖，逐 burst 對自己的 w1 比相位、逐符號檢查。兩次共 96 窗、三次共 144 窗，w0 分開列示；同次開機的 burst 共用開機狀態。若某段 FAIL，保全證據並停在該段。[P3PDUA 驗證與極性門檻](../../runbooks/p3_p0/P3PDUA.md)
4. P3PDUA 實機驗收後，另行授權第一版 demo。接線固定 DAC → 10 dB → ADC；輸入使用 live camera，感測固定 frame101、每槽 123,776 ticks，預設 N=16、極性校正關閉。先開只讀 dashboard，`R` 是新的絕對路徑，第二個指令會建立它。`L` 指本次已 PASS 的冷開機目錄，內含 put_K1.json 和 BOOT_GATE/BOOT_GATE.json。

```bash
# 觀看終端：兩個終端須使用同一個 R
"$PY" -B "$D/dashboard.py" "$R" --port 8765
```

```bash
# 操作終端，僅限本次實板授權後執行
"$PY" -B "$D/tdm.py" "$R" --boot-dir "$L" --cycles 2 --windows 16 --camera-wait 90
```

操作終端會顯示另一個 localhost 相機入口。用既有 Camera token 配對，選低解析度、啟用傳送；相機入口和主展示頁可放在不同視窗。每個感測或通訊子段各自提示原有的 `p3-session authorize`。核對段名、TX SHA、複本上限後才確認。本例最多兩個相機週期、三個 N=16 感測 burst、兩張相片合計最多 12 個 TB；每個通訊 TB 播兩次。本例 RF 上限為 72 個 grid，未用的 TB 額度不發送。輸入尚未抵達時，該相機機會略過，下一段感測照常。每段只在 RX 關閉、無 cleanup error 後交接。

**驗收。** 至少有一張新相機 JPEG 經實體接收、CRC 與重組後顯示，JPEG SHA 對上 ingress；每個感測 burst 使用同一個已知 X，RD 峰值由搜尋決定，保留 raw／stamp 和原始圖。以完整 JPEG 數、RD 數及牆鐘時間量實際更新率。PARTIAL 通訊保留上一張並記錄，漏掉的通訊資料不計入 goodput。RF fault、cleanup 不完整、身分失配時停止。終端 Ctrl-C 或其他終端 `touch "$R/STOP_REQUEST.json"` 會中止後續段並沿用當前 native STOP；已提交的有限 replay 可能播至當次上限。需要立即停止 RF 由現場操作者斷電。觀看頁面的「暫停」只暫停顯示。

第一版允許把 `--sensing-per-frame` 設為 2 增加每張影格間的感測次數；切換參數需新的 demo 與當次授權。N=64 或選用 `--correct` 的場合另留收據。風扇 OTA 等 conducted 通訊、感測和顯示都確認後再獨立規劃。
