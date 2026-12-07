# V3 手機相機與 Tailscale HTTPS

桌面 Chrome 在 localhost HTTPS 以 390×844 手機視窗與模擬鏡頭跑完一場 V3。瀏覽器送出 4/4 張，V3 的 MATLAB 解碼 4/4 CRC 通過，還原 JPEG 的 SHA 逐張符合手機上傳收據，同場產生 4 張 RD。RF 操作為零。手機實體鏡頭、tailnet ACL 與手機至實驗室的網路延遲留待現場驗證。[驗收](REVIEW.json) · [逐張身分與取圖時間](rehearsal1/VERIFIED.json)

## 手機到 encoder

1. 操作者啟動 V3 時指定 `--phone-origin` 與 `--phone-port`。V3 僅在 loopback 提供相機服務。預定的外部 HTTPS 埠為 8443，後端為 18765。手機可在授權前配對並開啟本地預覽，收到 READY 後開始上傳。[V3 入口](../demo_prep_003/demo.py)
2. 每場產生 80-bit 隨機配對碼，存於權限 0600 的 `PHONE_PAIR_CODE`。手機以 HTTPS POST body 換取 256-bit 相機 Bearer，成功時移除配對碼。Bearer 放在該分頁的 sessionStorage，以 Authorization header 送出。這樣操作者只需在手機輸入一次，網址、瀏覽歷史和 HTTP 存取紀錄均無需攜帶憑證。V3 原本的相機憑證留在主機。場次收尾或授權失效後，相機入口拒收。[相機後端](../../src/helix_isac/backend/phone.py)
3. 瀏覽器以 getUserMedia 擷取影像，等比例裁成 160×90，逐級調整 JPEG 品質至每張 ≤2,544 B。沿用 `POST /api/camera` 的 JPEG body、Bearer 和四個來源／時間 headers。前後端各自核對收圖回執，收到上一張相同來源、frame ID、SHA 的 encoder 取圖紀錄才傳下一張。頁面顯示上傳成功率與最近錯誤。[瀏覽器程式](../../web/phone/phone.js) · [encoder 取圖時機](../demo_prep_003/encoder.py)

## 驗收結果

| 檢查 | 觀察 |
|---|---|
| READY、來源、大小 | READY 前 409、錯誤 Origin 403、2,545 B 拒收、尚未取走 409，取走後下一張 200 |
| 配對與場次 | 同碼第二次 401、未配對 401、結束後原連線 410、新場次使用前一場 Bearer 401。手機對 STOP 路徑的請求回 404 |
| 影像與配對 | 4 張分別為 2,456、2,449、2,027、2,456 B。四筆取圖 SHA 與解碼結果一致，每張抵達均晚於 READY 與前一張取圖 |
| 停止 | 手機停止後不再產圖。操作者 Ctrl-C 正常結束 V3，RX 已關閉，64 個 SENSE grids 與 8 個 COMM grids 全在 shim |

停止手機當下畫面顯示已上傳 4 張、encoder 已取 3 張。第 4 張於停止擷取後完成取圖，測台另用同一分頁核對最後一筆 ACK、ID、SHA，以及終態的四筆解碼。預演準備時曾發現負例用的 JPEG fixture 超出尺寸上限，調整該測試影像的壓縮品質後執行正式預演。[瀏覽器收據](rehearsal1/BROWSER.json) · [HTTP 紀錄](rehearsal1/HTTP.json) · [授權與邊界測試](BOUNDARIES_SAVED.json)

## 管理者操作與存檔

已唯讀擷取實驗室主機的 Serve 設定。原有 HTTPS 443 有五個 handler，根路徑轉到學弟的 127.0.0.1:8085。前後 JSON 快照與文字快照各自逐 byte 相同。完整快照保存在本機，版本庫只收錄雜湊和專案所需的服務資訊。新增與移除 8443 的範例只由主機管理者執行，操作前後比對完整設定。[快照查核](SERVE_AUDIT.json) · [架設與移除](RUNBOOK.md)

在本機重做離線預演時，從子專案根目錄執行下列命令，以新的標籤保存收據。需有既有 MATLAB、shim、測試 JPEG、Chrome、Node 的 ws 模組與 OpenSSL。測台使用隔離 Chrome profile 和臨時憑證的公鑰 pin。

```bash
PY=/home/lab609/.venv/bin/python3
P=results/v3_phone_https_001
OPENBLAS_NUM_THREADS=1 "$PY" -B "$P/test_boundaries.py" "$P/BOUNDARIES_next.json"
OPENBLAS_NUM_THREADS=1 "$PY" -B "$P/rehearse.py" rehearsal_next
```

邊界測試預設使用合成 Serve 設定；提供 `--serve-snapshot "$P/SERVE_BEFORE.json"` 則使用當晚存檔。兩種路徑均已驗證拒絕 8443 衝突與 443 的額外改動。[合成設定驗收](BOUNDARIES_MODEL.json)
