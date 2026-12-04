# Conducted demo V2 上板步驟

## 進場與上限

1. 依既有流程確認本次 BOOTSESSION、K1、板卡獨占、UART 與 pcap、enp2s0 和 UDP 10000–10002。當次接線為 DAC → 外接 10 dB → ADC，無天線、無放大器。寫卡需另外取得當次授權。[卡片流程](../../runbooks/p3_p0/CANDIDATE_CARDS.md)
2. 冷開機後先做另行授權的 boot_gate S4。FAIL 開機先記錄有窗但低品質、確認零窗或其他故障。保存收據、UART、pcap 與 raw 後按原流程處置。PASS 後，照原順序完成 P3PDUA 的 S5 N=64 及 2–3 次 RDGUI 3×16，各用當次授權。沿用這份 BOOTSESSION 的 PASS gate 與 K1。第二版相容 P3PDU、P3PDUA。[開機品質流程](../../runbooks/p3_p0/BOOT_GATE.md) · [映像驗收](../../runbooks/p3_p0/P3PDUA.md)
3. 於子專案根目錄設定兩個終端使用同一個全新 `R`。以 `L` 指向本次開機目錄，其下須有 `put_K1.json` 與 `BOOT_GATE/BOOT_GATE.json`。現場先做 2 張 1-TB JPEG、2 個感測 burst 的短場，確認兩種 TX SHA 交替後，再另行授權 30 張。相機先採用可壓至 2,544 B 以內的獨立 JPEG，較大的影格會耗用多個通訊 TB。

```bash
PY=/home/lab609/.venv/bin/python3
D="$PWD/results/demo_prep_002"
export OPENBLAS_NUM_THREADS=1
R="$PWD/results/tdm2_$(date +%Y%m%d_%H%M%S)"
echo "$R"
sha256sum "$D/native_003/p3_continuous_session"
```

核對 Host SHA-256 為 `c2ed4d66933a4912992733fc760320f679e6ea17cf379a65af658660fdc9ddb8`。第二個終端沿用印出的完整 `R`，先啟動只讀觀看頁面。

```bash
"$PY" -B "$D/viewer.py" "$R" --port 8765
```

## 本場 RF 授權與執行

操作者在場時，在第一個終端執行下列短場。相機入口會先顯示 localhost 網址與 credentials 檔路徑，用既有 Camera token 配對、啟用傳送。MATLAB 暖機及首次相機等待完成後，當場核對並逐項回答同一組問題。全場最多 2 sensing burst、2 個通訊 TB、36 個 RF grid、60 秒。確認後才啟動實體 native 程序。

```bash
"$PY" -B "$D/demo.py" "$R" --boot-dir "$L" --cycles 2 --windows 16 \
  --sensing-per-frame 1 --max-sense 2 --max-tbs 2 --max-grids 36 --max-seconds 60 --camera-wait 90
```

- 每次上傳 97,440 B。先看 `SENSE` 使用 frame101 且 DONE32 增加 16，後看 `COMM` 使用剛編碼的 TB 且 DONE32 增加 2。下一個感測段回到 frame101。每次核對 drain 終態、實收、seq、tick、lost=0、FIFO 結清。完整感測的相鄰 slot 差 123,776 ticks。完整通訊留存 w0，使用 w1 解碼，檢查 CRC 與重組 JPEG SHA。
- 同一個頁面顯示相機、RF 和 RD。「授權用量」為整場累計。PARTIAL 感測按實際窗與 tick 遮罩處理。PARTIAL 通訊或 CRC 缺口保留上張完整畫面。無相機輸入時繼續感測並顯示 `NO_INPUT_HOLD`。遇到 DONE、stamp、drain 終態或來源身分不符，查看 native 的 `first_error` 與 cleanup，保留當場資料。
- 任一時刻可在操作者終端按 **Ctrl-C**，或另一終端執行下列指令。Native 停止接受新上傳、關閉 RX、還原 replay 設定並收尾。已 commit 的有限 replay 可能播到當次 N。需要立即切斷 RF 由在場操作者斷電。關閉或暫停 dashboard 只影響觀看。

```bash
touch "$R/STOP_REQUEST.json"
```

短場通過後使用**全新的 R 與當場授權**執行 30 張的 N=16 示範。兩個終端改用同一個新 R，重新開啟觀看程式。預期一個 RFDC/PL 初始化、60 次上傳、30 張收到的 JPEG、30 張 RD、540 個已授權 RF grids。接收不足不補發。保存實際分母。

```bash
R="$PWD/results/tdm2_30_$(date +%Y%m%d_%H%M%S)"
echo "$R"
"$PY" -B "$D/demo.py" "$R" --boot-dir "$L" --cycles 30 --windows 16 \
  --sensing-per-frame 1 --max-sense 30 --max-tbs 30 --max-grids 540 --max-seconds 120 --camera-wait 90
```

同樣 30 張時，2×16 使用 `--sensing-per-frame 2 --windows 16 --max-sense 60 --max-tbs 30 --max-grids 1020`。1×64 使用 `--sensing-per-frame 1 --windows 64 --max-sense 30 --max-tbs 30 --max-grids 1980`。每個配置獨立授權，保留明確的 `--max-seconds`。

收工核對 `RF_AUTH.json.consumed`、`p3_run/AUTHORIZATION_CLAIM.json`、`p3_run/P3_SESSION_RECEIPT.json`、`TDM_RECEIPT.json`、`PUBLICATIONS.json` 與 UART/pcap。確認 `initializations=1`、`rx_enabled_after=false`、`cleanup_error` 空白及四項用量。如果要使用已審的第一版，結束本場後用第一版入口及其原有逐段授權。[V1 runbook](../demo_prep_001/RUNBOOK.md)

## 純離線重播

下列指令只讀 BOOT02 存檔。觀看第二版完整混合排程時改用 `"$D/mixed30_final/session"`。歷史檔案的整場授權用量顯示 N/A。

```bash
"$PY" -B "$D/viewer.py" "$D/archive_final/BOOT02" --port 8765
```

要從 JPEG 重新驗證整個 localhost 排程，可使用下列指令。每次選新的名稱，保留先前的收據。驗收會產生 30 張不同小圖、使用同一個 native 程序及 MATLAB 編解碼，逐張比對接收 SHA。

```bash
"$PY" -B "$D/exercise.py" "local_30_$(date +%Y%m%d_%H%M%S)" 16 1 30
```
