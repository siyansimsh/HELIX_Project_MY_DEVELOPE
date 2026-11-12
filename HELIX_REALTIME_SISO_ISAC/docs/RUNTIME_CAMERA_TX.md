# Runtime Camera → canonical encoder → synthetic UDP → RX

已接通執行期間的 Camera HTTP upload，而非啟動前固定 TX 清單。所有 owner READY 時 Camera、measured TX 與 RX raw 都是0；之後 Chrome 才產生合成 canvas JPEG，經現有 CameraIngress、canonical framing／encoder、新 native UDP acquisition、CRC／frame 組裝，再交給獨立 Dashboard。

本文件記錄第一輪Host localhost／synthetic peer整合，沒有實體相機、LAN手機現場、RF或實測RD資格。後續`test-runtime-camera`已改為共用RuntimeCoordinator的薄QA callbacks，並接CLI／HTTPS服務，見 [RUNTIME_SERVICE.md](RUNTIME_SERVICE.md)。不能把這些Host入口當成教授最終RF操作入口。

## 邊界稽核與協定

| 原邊界 | Runtime 路徑 |
|---|---|
| `encode-camera-batch` 在啟動前固定所有 frame／job／TB SHA | `RuntimeEncoderSession` 啟動時只固定 profile、slot 路徑與容量；READY 後才收 Camera receipt，驗證 canonical TB、stage、原子發佈 ADMIT |
| native constructor 讀入全部 `measured` 波形 | `runtime_jobs` 與 `measured` 互斥；owner 一次 init／priming 後等待 `TX_i.json`，逐筆讀取新波形，沿用原25ms P3 gate |
| decoder controller 預綁全部 sources | runtime decoder 啟動時 sources=[]，只保留最多12個 slots；來源依實際 native ADMITTED／Grid 及 ledger 綁定，raw 驗證後才 publish |
| 全部 jobs 一定要填滿 | encoder／native／decoder 各有 config-bound END_INPUT，已 admission 的工作完成後可提早正常收尾，不塞 dummy TB 或把尾端算成 CRC failure |

```mermaid
flowchart LR
  C[執行中的 Camera HTTP JPEG] --> I[CameraIngress pending2 / receipt / canonical TB]
  I --> E[單 encoder process / 一個frame in-flight]
  E --> L[不可變 transaction chain / TX job]
  L --> N[Native persistent sockets / window2 / P3]
  N --> G[新 Grid + native ADMITTED identity]
  G --> D[單 decoder process / CRC / canonical frame assembler]
  D --> A[ACK + native CONSUMED credit]
  A --> N
  D --> Q[獨立 bounded Dashboard fanout]
  Q --> B[原頁面 polling / actual img.onload]
```

`communication/encoder_session.py` 重用 canonical `helix_host_backend::prepare`。每個 `ENCODE_JOB_i.json` 綁 Camera receipt、worker config、ADMIT、DONE、ACK、canonical product 與所有 waveform；`validate_encoded_job()` 重新核對輸入、slot 與產品。`communication/encoded.py::camera_frame/job_transactions` 是 batch／runtime 共用的 framing 與逐 TB mapping，沒有另一套 encoder。

`capture/runtime.py::RuntimeLedger` 為每 TB 保存 ordinal、config SHA、前一筆 transaction SHA、completed encoder job descriptor 與原始 Camera／P0 身分。原子發佈 `TX_i.json` 後，native 先核對 config／ordinal／chain／waveform bytes，才有資格送 measured TX。`ADMITTED_i.json` 與 `Grid_i.json` 均綁相同 transaction descriptor。ADMITTED 不等於已觸發 TX；真正 TX／RX 由 reservation、peer 與 final receipt 核對。

`validate_grid()` 仍要求實際 97,440-byte raw、12個 datagrams、P3 complete 與明確的 deterministic synthetic model 相符，不由 model 建立／補入 raw。最終 capture 必須重新核對完整 encoder／ledger／native／peer／credits；不靠附近時間配對。這個模型 gate 不能套成未知實板 RF 的 RX predictor。

## DSP 與執行身分

共用 `matlab/helix_isac_stream_worker.m`、canonical backend 與 DMRS extractor 均未修改。`communication/worker_overlay.py` pin 原 worker SHA `a74f7cc0dabb1bcbc4ea171c03d43c98b7009b33150a2b35c85f62106c0eef6f`，只生成 runtime IPC／END overlay 到新 output root；`build_decoder` 起的 canonical DSP 本文逐 byte 不變，保存 patch／原始來源／generated worker descriptor。不是人工維護第二份 DSP。原檔或 transformation shape 改變會拒絕生成。

子專案 encoder MATLAB wrapper 同時接受 V1 batch 與 V2 runtime。真實 MATLAB 回歸確認 V1 的6個 waveform SHA 與原 canonical 結果完全相同；V2 的一張後 early-END、空 END 也正常退出。這仍是 process／profile 重用，canonical `nrDLSCH`／`nrDLSCHDecoder` 物件跨 TB 重用尚未完成。

新 native binary：`runtime_native_build_001/isac_native_loopback`，SHA `84176d9ff8fb3c009ab8afe83f021376d706af01cfa1b7b040572ab8169dd663`，features `CREDIT_WINDOW_V1`／`DYNAMIC_TX_JOBS_V1`；main 先封存再編譯。新 runtime run 各自保存 `SOURCE_ARCHIVE.json` 與執行 script，最後 checkout 不能取代當時來源身分。

## 實際結果與顯示分母

路徑相對 `results/`；SHA／bytes 見 [EXPERIMENT_INDEX.md](EXPERIMENT_INDEX.md)。

| 證據 | 結果 |
|---|---|
| `runtime_native_regression_001/NATIVE_SESSION_TESTS.json` | 原10/10 localhost UDP 情境通過，未放寬原 completion／fault gate |
| `runtime_camera_001/RUNTIME_RECEIPT.json` | 新 runtime Camera 6 frame jobs／6 grids／6 CRC／6 JPEG；wire frame IDs `1,7,11,13,16,20`，native 7 TX／6 RX／4 credits |
| `RUNTIME_CAMERA_DISPLAY_TRACE_001.json` | **PASS_WITH_DISPLAY_SKIPS**：6張已解碼、5張有 onload；frame16 無 onload 回報。第一張顯示先於最後 capture；8次 Camera ingress 在最後 RX 後繼續，接收轉 STALE |
| `runtime_camera_multitb_001/RUNTIME_RECEIPT.json` | 三張執行中產生的 textured canvas JPEG，各3 TB；wire frame IDs `1,9,15`，9/9 CRC、3完整JPEG、native 10 TX／9 RX／7 credits；正常 END 時未填滿12-slot容量 |
| `RUNTIME_CAMERA_MULTITB_DISPLAY_TRACE_001.json` | PASS：9個 received TB 與當次 Camera 原始 payload／JPEG 逐筆相符，3張同批次 onload，每張綁3片來源；第一張早於最後capture，最後RX後另9次Camera ingress |
| `RUNTIME_CAMERA_MULTITB_ALL_DISPLAY_TRACE_001.json` | 原嚴格 all-frame verifier 也通過，3/3 display，不使用 subset 規則 |
| `runtime_native_boundaries_001/RUNTIME_NATIVE_TESTS.json` | 9/9：兩筆後 early-END、空 END、錯config、斷chain、錯waveform SHA、END衝突／錯身分、timeout、空等待中stop。負向均只有1次priming TX、0 measured TX／RX；CRC未評估 |
| `runtime_camera_stop_001/RUNTIME_RECEIPT.json` | 第一張後實際CLI stop，四 actors terminal；2個raw／2 submitted／1 validated／1 unconsumed，另10個未admission decoder容量 |
| `runtime_camera_idle_stop_001/RUNTIME_RECEIPT.json` | 四owners READY但Camera／encoder／decoder／measured TX均0時CLI stop；只有priming1，0 CRC evaluation |
| `runtime_camera_fault_001/RUNTIME_RECEIPT.json` | 預期FAILED，保存 `CONTROLLED_CONTROLLER_FAULT_BEFORE_CAMERA`；native先在peer仍存活時正常cleanup，first_error／cleanup_error皆空，RX disabled，四actors terminal／HTTP停止 |
| `runtime_encoder_protocol_001/RUNTIME_ENCODER_TESTS.json` | 3/3：1 frame後正常 early-END（容量3）、空END（0 accepted）、V1 legacy6波形identity；均為真實MATLAB正常退出 |
| `HOST_NETWORK_TESTS_026.json` | 134/134 Host／network 通過 |

第一個 run 的 pipeline PASS 不表示6張全數顯示。嚴格 `verify-live-display` 拒絕其6／5分母，原始收據保留；新的 `verify-runtime-display` 明列已解碼、已顯示與無onload IDs，並對每個已顯示frame核對完整來源。frame16的確切未顯示原因未被直接觀測，不將其說成CRC failure、raw loss或已證明的HTTP根因。

這個 UI 使用 bounded latest view；browser 不發 native credit、不要求 capture 等 onload。若要求顯示每一張，必須另外設計顯示緩衝／效能策略，不能把 browser 回壓插進 acquisition。舊 all-frame verifier 的預設要求保留。

Camera queue 本輪可核對 `accepted = consumed_by_host_encoder + dropped_before_tx + pending`。第一個 run 為39 = 6 + 31 + 2；被更新取代的 pending frames 不會編碼或重送，wire ID 間隔保留。RX 永遠從 received decoded TB 重組，沒有直接複製 preview／TX JPEG。

## 有界資源與停止

Camera pending2、encoder一個frame in-flight、native credit window2、decoder最多2筆未消費、三個Dashboard queue各2。每個 session 最多12 TB／12 frame slots、Camera最多256張／64MiB JPEG；超額整張拒絕，不截斷TB、不刪舊證據。當前 run 結束後需新 session；沒有無限 spool 或自動session rollover。

CLI stop 同時對兩個 MATLAB owners 寫 ABORT、對 native／Chrome 寫 STOP_REQUEST；獨立Chrome watcher執行 Browser.close。只在實際 poll／wait後發 terminal witness。`managed_peer()` 在例外時也先等待 native cleanup，再關 peer，避免控制器故障時先斷開 cleanup channel。不能確認的退出保持UNKNOWN，不force-kill；Host cleanup不代表類比RF靜音。

## Host metrics

兩份 `RUNTIME_CAMERA*_HOST_METRICS_001.json` 使用同一Host的Python monotonic，分母從第一張已admission Camera的Host接收時刻，到最後一次CRC／frame驗證。含canonical暖機，**不含process startup**，是有限synthetic工作量的速率，不是穩態或實板RF goodput。

| 有限工作量 | JPEG bytes／完整frames／CRC grids | Host處理窗 | JPEG goodput | 驗證grid rate |
|---|---|---|---|---|
| 單TB | 8,275／6／6 | 25.282716197 s | 2,618.39 bit/s | 0.2373 grid/s |
| 多TB | 19,980／3／9 | 30.479402461 s | 5,244.20 bit/s | 0.2953 grid/s |

Browser onload另有自己的Host receipt分母；Camera Date.now／performance、Java nanoTime與RF時鐘不相減。實際物理camera fps、RF latency、RF packet loss仍UNKNOWN／N/A，RD為UNQUALIFIED。網頁的LIVE metrics未拿上述synthetic數字冒充RF數字。

## 操作與下一步

新的QA root必須尚未存在：

```bash
HELIX_REALTIME_SISO_ISAC/scripts/test-runtime-camera \
  --root HELIX_REALTIME_SISO_ISAC/results/my_runtime_camera \
  --profile-plan HELIX_REALTIME_SISO_ISAC/results/camera_encode_001/plan/plan.json \
  --binary HELIX_REALTIME_SISO_ISAC/results/runtime_native_build_001/isac_native_loopback \
  --frames 3 --textured-camera

HELIX_REALTIME_SISO_ISAC/scripts/verify-runtime-display \
  --runtime HELIX_REALTIME_SISO_ISAC/results/my_runtime_camera/RUNTIME_RECEIPT.json \
  --browser HELIX_REALTIME_SISO_ISAC/results/my_runtime_camera/chrome/BROWSER_RECEIPT.json \
  --output HELIX_REALTIME_SISO_ISAC/results/my_runtime_trace.json

HELIX_REALTIME_SISO_ISAC/scripts/runtime-host-metrics \
  --runtime HELIX_REALTIME_SISO_ISAC/results/my_runtime_camera/RUNTIME_RECEIPT.json \
  --output HELIX_REALTIME_SISO_ISAC/results/my_runtime_metrics.json
```

不指定binary會在新的QA root建隔離候選；舊無`DYNAMIC_TX_JOBS_V1`的binary會被拒絕。合成canvas固定160×90、每秒2次HTTP upload，textured選項只改內容複雜度，不依onload調節來源節奏。`--operator-stop-after-first-frame`、`--operator-stop-before-camera` 與 `--fault-before-camera` 每次另選新root；最後一項預期非零退出與FAILED收據，需核對原始故障及cleanup，不能當成CRC失敗。

後續coordinator／HTTPS／CLI start/status/stop/pause已另通過，包括Chrome假裝置的實際getUserMedia UI與6 CRC／6 onload；原本節run不追溯升級。接續剖析Host各階段、補長期有界資源／spool／身份集合與效能，再研究跨TB DSP重用及突破12／14筆限制的counter／RTL／timing契約。真實手機、Board Lease／BOOT session／readback／新RF授權、RF sample ticks／phase epoch／sensing qualification仍未完成。新RF／部署／板卡命令各0。
