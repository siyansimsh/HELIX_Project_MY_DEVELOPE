# Capture 期間的 Host Dashboard

本單元已把逐 grid 驗證後的 observation 非阻塞送到 Dashboard，並取得第一張實際 Chrome `img.onload` 早於最後 native capture 的證據。來源是新取得的 localhost UDP／synthetic peer grid，TX 是預先編碼的四張合成 JPEG；沒有實板 RF、實體相機、runtime Camera TX 或 continuous RF 資格。

## 執行與資料界線

`backend/live_dashboard.py::DashboardService` 使用原有 `Pipeline`、token／Origin／Host gates 與 bounded HTTP server。MATLAB READY 後先啟動 HTTP／Chrome，完成 viewer 配對才啟動 native。之後每次 `FiniteDecoderSession.collect()` 驗證完成即呼叫 `submit(observation)`，只進行三個 bounded memory queue 的 put；不等待 HTTP、瀏覽器 onload、磁碟或 renderer。native credit 仍由 decoder 消費／ACK 驗證決定，browser 沒有發 credit 的途徑。

```mermaid
flowchart LR
  N[Native 新 grid] --> D[MATLAB CRC / TB / frame 驗證]
  D --> C[Decoder ACK / native credit]
  D --> Q[三個獨立 LatestQueue 各2筆]
  Q --> J[接收 JPEG]
  Q --> V[Resource grid / CFR]
  Q --> S[缺 RF time / epoch: RD N/A]
  J --> H[HTTP snapshot]
  H --> B[原網頁 1秒 polling / img.onload]
  B --> W[HTTP thread 保存 onload witness]
```

`backend/chrome_probe.py::ChromeProbe` 是本機 QA owner，使用已安裝 Chrome 的 loopback DevTools endpoint；stdlib `LocalCDP` 實作有界 WebSocket framing、mask、fragment／ping 與 command-response 配對。沒有新增外部套件或使用 virtual time。啟動時保存實際 Chrome version 與 `/json/protocol`；協定參考 [RFC 6455](https://datatracker.ietf.org/doc/html/rfc6455) 與 [Chrome DevTools Protocol](https://chromedevtools.github.io/devtools-protocol/)。

`tests/live_browser.py` 只負責實際時間的配對、合成 preview／Camera upload 與截圖，不改 RX image、不逐張餵 observation、不等待 onload 才允許 capture，也不改原網頁 1 秒 polling。Camera upload 是另外的 160×90 canvas PREVIEW、每秒2張；本輪沒有把這些 upload 編碼送入 native。接收的四張則是 `dashboard_camera_001` 預先生成、由 canonical encoder 產生的 TX。

HTTP thread 收到已驗證的 onload 後，記錄當時 native 的完整 PID identity、是否仍 running，以及未存在的 grid ordinal。這個 observer 不控制 acquisition。Browser performance clock 與 Host receipt clock 分開保存，不據此推算 RF 延遲。

## 實際結果

以下路徑均相對 `results/`；SHA／bytes 見 [EXPERIMENT_INDEX.md](EXPERIMENT_INDEX.md)。

| 證據 | 結果 |
|---|---|
| `dashboard_camera_001/FIXTURE_RECEIPT.json`、`dashboard_encode_001/ENCODE_RECEIPT.json` | 四張合成 JPEG，各3 TB；一次 canonical encoder process，4 frame jobs／12 TB |
| `live_dashboard_001/OVERLAP_RECEIPT.json` | PASS；native 一次 init、1 priming＋12 measured、13 TX／12 RX／10 credits；MATLAB submitted／validated／accepted 各12，完成4 JPEG |
| `live_dashboard_001/FIRST_BROWSER_ONLOAD_BEFORE_FINAL_CAPTURE.json` | frame1 onload 時 native identity 仍 running，Grid4..11 尚未產生；沒有以 browser 回覆節奏控制 native |
| `LIVE_DASHBOARD_DISPLAY_TRACE_001.json` | PASS；12/12 CRC、4/4 同批次 onload，各 frame 綁完整3片 raw／TB 來源；重新核對 final capture／decoder／browser identity |
| `live_dashboard_001/chrome/BROWSER_RECEIPT.json` | 實際時間的4個 onload；28次獨立 Camera ingress；最後 RX 後仍有6次 ingress、接收狀態轉 STALE；virtual time／controlled feeder／browser credit control 均 false |
| `stalled_dashboard_001/STALLED_RENDERER_PROOF.json` | communication renderer 持續被阻擋時，native 與12個 decoder jobs 仍完成；communication queue drop=9、capacity=2，renderer 只於收尾才釋放 |
| `live_dashboard_stop_001/OVERLAP_RECEIPT.json` | STOPPED_BY_REQUEST；實際 CLI stop 停止 native、MATLAB、Chrome 三個 owned actors；4 raw 已捕獲、3 submitted／validated／accepted、9 decoder jobs 未提交；沒有 Grid4..11 或第二張補圖 |
| `chrome_realtime_probe_003/PROBE_RECEIPT.json` | standby 階段實際 CLI stop，Chrome 正常退出，後續 page command 辨識為 BrowserStopped |
| `chrome_realtime_probe_004/PROBE_RECEIPT.json` | 最終 command wrapper 的實際 Chrome 配對／evaluate／截圖／正常退出通過，現行中性 waterfall caption 已核對 |
| `HOST_NETWORK_TESTS_025.json` | 116/116 Host／network regression 通過 |
| `LIVE_DASHBOARD_FINAL_AUDIT_001.json` | 92筆 registry records 均 terminal、owned processes=0；6個歷史 descriptors 未變；新 RF／部署／板卡命令各0 |

只證明第一張 onload 在 capture 完成以前；四張的全數來源／顯示核對另由 trace 完成，不能宣稱四張均早於最後 capture。renderer drop 是驗證後 fanout 的舊 event 被替換，不能算成 native raw loss 或 CRC failure。停止時有一個已收到而未提交的 raw，9個未提交 decoder jobs 不能全部當成未開始的 native RX。

## 程序與併發修正

Chrome 登記為 `BROWSER_TEST`，保存 PID／start ticks／boot ID／namespace；CLI stop 寫 STOP_REQUEST，由獨立 watcher 透過 `Browser.close` 合作式關閉。即使 parent 正在等 CLI subprocess，也能收尾。只有實際 poll／wait 確認後才發佈 matching terminal witness；不能確認的 channel／process 保持 UNKNOWN，不猜 PID 或 force-kill。

兩個 fanout 邊界也已修正並有針對性回歸：`Pipeline.snapshot()` 不再持 receiver lock 等 Camera spool 的 status lock；`LatestQueue.put()` 在滿額判定後允許 consumer 先取走項目，避免合法競態造成 Empty 或虛增 drop。這些修正保持各 queue capacity=2。

`chrome_realtime_probe_002` 收尾時觀察到 client 關閉使 HTTP body write 觸發 BrokenPipe，舊 exception handler 隨即再送400而第二次 BrokenPipe。`server.send()` 現在將斷線標為未送達並結束該連線；Dashboard 不為未送達 response 執行 display observer。mock regression 確認只嘗試一次200 response，後續 probe003／004 沒有再出現該 traceback。這是 HTTP 收尾錯誤，不是解碼或 RF failure。

原 `live_dashboard_001/chrome/browser.png` 的 waterfall caption 仍寫「Host replay 更新順序」。數值是當次新 synthetic grids；現行 HTML 已改為「Host 資料事件順序」，並由 probe004 核對。保留原截圖／收據與執行來源，不回寫歷史。`SOURCE_ARCHIVE.json` 封存8個 runtime source，`HTTP_SOURCE_ARCHIVE.json` 另封存修正前 server；後續 fixes 由 Git 與 checkpoint source SHA 識別。

## 後續進度與限制

本文件的 `live_dashboard_001` TX 固定且預編碼；後續runtime Camera admission及共用coordinator／CLI／HTTPS已另完成，見 [RUNTIME_CAMERA_TX.md](RUNTIME_CAMERA_TX.md) 與 [RUNTIME_SERVICE.md](RUNTIME_SERVICE.md)，不追溯升級本run。新getUserMedia假裝置6 CRC／6 onload與148項回歸通過；max12 TB／static native max14／window2及逐TB DSP物件限制仍在。接續Host分階段效能與長期有界資源。真實手機、physical entry／lease／BOOT session、RTL metadata／相位與 RF sensing 均尚未合格；所有新RF、部署與接線仍需當次明確授權。
