# V3 手機相機上線與移除

此流程把同一場 V3 的相機入口提供給已加入研究室 tailnet 的手機。手機只能配對、查 READY／取圖進度、上傳 JPEG。RF 授權、續期與整場 STOP 由原 V3 操作者負責。

## 建立 HTTPS 入口

1. 在子專案根目錄設定下列變數。每次用新的工作目錄保存 Serve 快照。實驗當晚再次核對主機名稱及 8443 使用情形。若 8443 已被使用，停止這組指令，保留現有設定。已有的 443 含學弟的 8085 服務和其他路徑。

   ```bash
   PY=/home/lab609/.venv/bin/python3
   PHONE="$PWD/results/v3_phone_https_001"
   D="$PWD/results/demo_prep_003"
   SETUP=$(mktemp -d "$PWD/results/phone_serve_XXXXXXXX")
   ORIGIN=https://eecslab609.tail367d1b.ts.net:8443
   tailscale serve status --json > "$SETUP/before.json" &&
     "$PY" -B "$PHONE/serve_check.py" vacant "$SETUP/before.json"
   ```

2. 啟動 V3。選一個尚未存在的 `R`。localhost 預演使用第一條命令。正式場另行取得當次 RF 授權，使用第二條並指定通過 boot_gate 的 `L`。終端會顯示手機網址與配對碼檔案的位置。

   ```bash
   R="$PWD/results/tdm3_phone_$(date +%Y%m%d_%H%M%S)"
   OPENBLAS_NUM_THREADS=1 "$PY" -B "$D/demo.py" "$R" --phone-origin "$ORIGIN" --phone-port 18765
   ```

   ```bash
   OPENBLAS_NUM_THREADS=1 "$PY" -B "$D/demo.py" "$R" --boot-dir "${L:?請指定本次開機目錄}" --phone-origin "$ORIGIN" --phone-port 18765
   ```

3. 在同一主機的另一終端沿用該場的 `R`、`SETUP`、`PHONE`、`PY`。確認 `cat "$R/PHONE_SERVICE.json"` 顯示本場 run ID、127.0.0.1 與 18765。**以下 sudo 由主機管理者執行。** 在變更前一刻核對快照仍相同，然後只新增 HTTPS 8443 的根路徑。最後以完整設定核對唯一增量。若核對失敗，停止操作並保留兩份快照。

   ```bash
   tailscale serve status --json > "$SETUP/pre_add.json" &&
     "$PY" -B "$PHONE/serve_check.py" restored "$SETUP/before.json" "$SETUP/pre_add.json" &&
     sudo tailscale serve --bg --https=8443 http://127.0.0.1:18765 &&
     tailscale serve status --json > "$SETUP/added.json" &&
     "$PY" -B "$PHONE/serve_check.py" added "$SETUP/before.json" "$SETUP/added.json"
   ```

   手機登入可存取此節點 TCP 8443 的 tailnet，以 Safari 或 Chrome 開啟 `https://eecslab609.tail367d1b.ts.net:8443/`。網址使用憑證對應的 DNS 名稱。Tailscale Serve 的 HTTPS 憑證及 tailnet 存取規則需有效。[Tailscale Serve](https://tailscale.com/docs/features/tailscale-serve)

## 配對、收圖、收尾

1. 操作者在自己的終端執行 `cat "$R/PHONE_PAIR_CODE"`，在手機表單輸入該組碼。檔案權限為 0600，成功領取後即移除。瀏覽器以 HTTPS POST 的 body 交換本場的相機 Bearer，token 存於該分頁的 sessionStorage。網址和日誌均無須包含憑證。每場配對一個手機分頁。關閉分頁後，新的分頁使用新場次再配對。
2. 點「開始送圖」並允許相機。授權前只在手機本地顯示預覽。READY 後，手機擷取 160×90、每張最多 2,544 B，符合上限才送。頁面核對回執 SHA 與來源，等 V3 encoder 留下同一 frame 的取圖收據才傳下一張。頁面顯示送入相機入口的成功率與最近錯誤。實際 RF 解碼結果看 V3 dashboard 的 CRC／JPEG。使用 getUserMedia 需 secure context 與相機權限。[MDN getUserMedia](https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia)
3. 「停止送圖」只關手機相機。停止整場沿用 V3 dashboard 的 STOP 或操作者 Ctrl-C。session 結束、授權到期或 STOP 生效後舊 Bearer 失效。保留該場的 `TDM_RECEIPT.json`、`taken/tdm-phone-*/` 和影像收據。

## 恢復現場

於本場結束時立即移除專用轉送。若管理者預先要停用手機，可在 V3 仍持有 18765 時先移除，然後結束 V3。先確認目前配置仍恰好是原快照加上本場代理。這個檢查也會偵測其他人在 8443 新增的路徑。核對失敗時停止並與服務管理者協調。成功後只對新增的 HTTPS 埠執行 off，完整核對 443 及其路徑與原快照一致。

```bash
tailscale serve status --json > "$SETUP/pre_remove.json" &&
  "$PY" -B "$PHONE/serve_check.py" added "$SETUP/before.json" "$SETUP/pre_remove.json" &&
  sudo tailscale serve --bg --https=8443 http://127.0.0.1:18765 off &&
  tailscale serve status --json > "$SETUP/restored.json" &&
  "$PY" -B "$PHONE/serve_check.py" restored "$SETUP/before.json" "$SETUP/restored.json"
```

以上兩行 sudo 分別建立與移除這一個代理。整份 Serve 配置由主機管理者保管。[Tailscale CLI 的 off 語法](https://tailscale.com/docs/reference/tailscale-cli/serve)
