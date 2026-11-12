# 有限 Host native acquisition／MATLAB 交錯處理

本單元使用真實localhost UDP sockets、新native process與原MATLAB worker；peer的register／counter／grid轉換明確為synthetic。沒有實板、RFDC、OFDM同步、RF連續性、相位或實體相機資格。

## 靜態plan與逐grid接收

`capture/stream_plan.py` 的 `HELIX_NATIVE_STREAM_PLAN_V1` 在接收檔不存在時，先固定config完整descriptor、encoder／TX波形、public PHY、binary/build與每TB身分。只接受`SYNTHETIC_UDP_LOOPBACK`、literal127.0.0.1、fixed QPSK／BW_LOW／exact4.900GHz與具`CREDIT_WINDOW_V1`的pinned binary。不得用作Saved RF或physical RX predictor。

未來raw的SHA只依已命名的deterministic test model計算，**不建立或補入raw檔**。實際`Grid_i.json/bin`抵達後，仍需完整97,440 bytes／12 datagrams／P3-complete／model逐byte相同，才能stage到decoder。共用的`native.capture_grid`同時供早期完整capture匯入與stream使用，沒有另一套raw parser。

每個Host archive保留immutable stream plan與該筆native grid receipt；CRC PASS後才交付P0 payload並重組JPEG。最終`finish(capture_input=...)`還要求native／peer正常收尾、binary/config/profile/encoder完全相同、所有streamed grids與最終capture逐欄相同，以及credits綁這個controller的decode job／ACK。缺最終核對不能產生完整stream PASS。

## Credits與因果證據

```mermaid
flowchart LR
  P[Immutable stream plan] --> R[MATLAB READY: raw尚不存在]
  N[Native一次初始化與priming] --> G[逐grid durable publication]
  G --> D[最多2筆publish/collect]
  D --> J[CRC/P0/frame驗證]
  J --> C[CONSUMED credit綁config SHA / ordinal / raw SHA / decoder ACK]
  C --> N
  J --> F[完整JPEG]
  N --> X[Native/peer最終收尾]
  X --> V[Final capture reconciliation]
  J --> V
```

Native可先發佈window=2個grid，之後在第`i`筆TX以前等待`CREDIT_{i-2}`。等待發生在上一個P3 output-complete以後，不修改原25ms gate、不重設／rearm、不重試TX。credit只有Host消費／流控語義，不能當CRC PASS、RF airtime、DAC completion或phase coherence證據。錯config/raw SHA或逾時會停止後續TX；等待期間可合作式停止。window上限2、timeout100..30000ms、native原max14 measured與整合decoder max12維持。

`stream_overlap_001` 的第一張3-TB JPEG完成時，native PID identity仍被觀測為running，Grid4/5尚未存在；此時先保存`FIRST_FRAME_BEFORE_FINAL_CAPTURE.json`，再釋放CREDIT2，native才可進行MEASURED4及後續接收。這是檔案／credit因果順序，沒有把Java nanoTime、Python monotonic或RF時鐘相減。

## 本輪實際結果

| 項目 | 結果與路徑（results/） |
|---|---|
| 新binary | `stream_native_build_001/BUILD_RECEIPT.json`；main先複製到build root才編譯，binary SHA `e6ebb3189459b14a7257a99c37bc6e123f45150bb4be78d847d5ee755ed8c2a8` |
| 原native回歸 | `stream_native_regression_001/NATIVE_SESSION_TESTS.json`，10/10 PASS |
| credit負向 | `native_credit_tests_001/CREDIT_TESTS.json`，4/4 PASS；timeout、錯config、錯raw、等待中stop都沒有第三個measured TX |
| 正常overlap | `stream_overlap_001/OVERLAP_RECEIPT.json` PASS；一次native初始化、1priming＋6measured、7TX／6RX、4credits accepted、6/6CRC／2JPEG、MATLAB accepted_count=6 |
| 同批次顯示 | `STREAM_OVERLAP_DISPLAY_TRACE_001.json`；整批完成後Chrome逐張顯示2JPEG，各綁3個fragment。尚非串流期間的browser proof |
| 實際CLI stop | `stream_overlap_stop_001/OVERLAP_RECEIPT.json` STOPPED_BY_REQUEST；第一張後停止兩個actor，4raw captured、3jobs submitted／validated／accepted、3decoder jobs未提交；Grid4/5與第二張JPEG不存在 |
| Host/network | `HOST_NETWORK_TESTS_022.json`，103/103 PASS |

Stopped run的第4個raw已接收但沒有提交decoder；不能把「3個未提交decoder jobs」說成「3個未開始native RX」，也不能算成CRC失敗。MATLAB原始終止仍為STOP_FAILED／AbortRequested，controller另外記錄已確認的STOPPED_BY_REQUEST。

## 尚未完成

上述 `stream_overlap_001` 的browser proof是在整批完成後；後續 `live_dashboard_001` 已以原 polling 的實際時間 Chrome 在capture期間顯示：12/12 CRC、4/4同批次onload，第一張顯示時Grid4..11尚未產生。renderer持續被阻擋時12筆acquisition／decode仍完成；三actor CLI stop通過。這組新證據及116項回歸見 [REALTIME_DASHBOARD.md](REALTIME_DASHBOARD.md)，不追溯升級舊run。

本文件的static入口仍預編碼固定，並非任意長度dynamic camera stream。後續runtime入口已接執行中的Camera upload→canonical encoder→TX transaction chain→新native grid／decoder／browser，9 CRC／3 onload與四actor stop通過，見 [RUNTIME_CAMERA_TX.md](RUNTIME_CAMERA_TX.md)。MATLAB仍max12、canonical nrDLSCHDecoder仍逐TB建立；production coordinator、長期資源、真實手機／CA／getUserMedia、RTL／RF metadata、BOOT/session/Board Lease與新RF授權仍待完成。所有RF／部署／板卡命令各0。
