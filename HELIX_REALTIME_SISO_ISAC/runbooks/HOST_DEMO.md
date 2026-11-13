# Host Demo 與恢復操作

以下都從 repository root 執行；**不是 RF demo，也沒有繼承歷史 RF 授權**。

```bash
HELIX_REALTIME_SISO_ISAC/scripts/helix-isac resume-check
HELIX_REALTIME_SISO_ISAC/scripts/test
```

已準備的 saved manifest 是 `HELIX_REALTIME_SISO_ISAC/results/saved_004_manifest.json`。全新工作樹／搬機沒有 raw 時需先取得本機原始證據，不能只用 Git metadata 重建歷史 RF。首次匯入只讀歷史結果，output 需尚未存在：

```bash
HELIX_REALTIME_SISO_ISAC/scripts/helix-isac import-saved \
  --result results/isac_single_conducted_ready_20261112_004/CONDUCTED_RESULT_001.json \
  --output HELIX_REALTIME_SISO_ISAC/results/my_saved_manifest.json
```

啟動（每次選未存在的新 root；8767 若被占用會停止而不干涉原服務）：

```bash
HELIX_REALTIME_SISO_ISAC/scripts/helix-isac start \
  --manifest HELIX_REALTIME_SISO_ISAC/results/saved_004_manifest.json \
  --root HELIX_REALTIME_SISO_ISAC/results/my_replay_001 --port 8767
HELIX_REALTIME_SISO_ISAC/scripts/helix-isac status
```

開啟 `http://127.0.0.1:8767/`。從新 root 的 `CREDENTIALS.json` 在本機取 viewer／camera token，貼入相應欄位；不要將整份 credentials 貼回聊天、放 URL 或交付 control token。tokens 只保留於頁面 memory。單次 replay 顯示完會變 STALE；`--repeat` 是 Host replay loop，仍只有一筆 unique historical acquisition。

```bash
HELIX_REALTIME_SISO_ISAC/scripts/helix-isac stop
HELIX_REALTIME_SISO_ISAC/scripts/helix-isac pause
```

`stop` 只停止已追蹤的 Host 服務／MATLAB／native／Chrome QA actors並保存，專案目標不會自動標完成。`pause` 另外保存 PAUSED；如果合作式停止尚未確認則 INTERRUPTED_OR_UNKNOWN。新對話「繼續」先執行 resume-check，確認 source／HEAD／docs／程序，確認無owned／unknown actors及前次cleanup後，明確執行 `HELIX_REALTIME_SISO_ISAC/scripts/helix-isac resume` 恢復Host admission；它不啟動service／RF。

若 checkpoint 寫入中斷造成 docs 與 CHECKPOINT.json generation 不同：先檢查 `state/generations/` 的 pinned descriptors，再執行 `scripts/helix-isac recover-docs`。這只恢復兩份 docs，不動程式、不重跑 acquisition，也不自動消除 source/HEAD mismatch。

## LAN HTTPS 相機

手機的 127.0.0.1 是手機自己。選擇手機真正可到的 Host LAN IP／DNS，不能使用板卡專用 NIC 的位址冒充手機可達 LAN。以下 `LAN_IP_OR_NAME` 必須換成實際名稱，憑證 root／session root 也要換新名稱：

```bash
HELIX_REALTIME_SISO_ISAC/scripts/create-local-tls \
  --output HELIX_REALTIME_SISO_ISAC/state/tls/my_lan_001 --host LAN_IP_OR_NAME
HELIX_REALTIME_SISO_ISAC/scripts/helix-isac start \
  --manifest HELIX_REALTIME_SISO_ISAC/results/saved_004_manifest.json \
  --root HELIX_REALTIME_SISO_ISAC/results/my_lan_session_001 \
  --bind 0.0.0.0 --port 8767 --allowed-host LAN_IP_OR_NAME \
  --cert HELIX_REALTIME_SISO_ISAC/state/tls/my_lan_001/server.crt \
  --key HELIX_REALTIME_SISO_ISAC/state/tls/my_lan_001/server.key
```

手機開 `https://LAN_IP_OR_NAME:8767/`。只傳輸 `ca.crt` 並在測試手機安裝／啟用信任，私鑰留在 Host。iOS/iPadOS 安裝 CA profile 後，還需在「設定 → 一般 → 關於本機 → 憑證信任設定」啟用該 CA 的完整信任。沒有執行系統 trust 安裝；實際選單、網路與裝置信任仍需現場核對。建議只用隔離測試裝置／LAN，完成後按裝置政策移除測試 CA。

憑證 SAN 與 Host allowlist 必須對應網址。只有在手機瀏覽器視為可信 secure context 後，相機才有資格要求權限。支援前後鏡頭、解析度、JPEG 品質與 fps；「傳送至 Host TX queue」目前只封裝 TB，**尚未發射 RF**。camera spool 滿額會停止 upload，需新 bounded session。

技術依據：[MDN getUserMedia](https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia)、[MDN Secure Contexts](https://developer.mozilla.org/en-US/docs/Web/Security/Defenses/Secure_Contexts)。

## 重驗入口

```bash
HELIX_REALTIME_SISO_ISAC/scripts/test --network HELIX_REALTIME_SISO_ISAC/results/my_network_tests.json
HELIX_REALTIME_SISO_ISAC/scripts/browser-smoke \
  --manifest HELIX_REALTIME_SISO_ISAC/results/saved_004_manifest.json \
  --root HELIX_REALTIME_SISO_ISAC/results/my_browser_proof_001
HELIX_REALTIME_SISO_ISAC/scripts/lifecycle-smoke \
  --manifest HELIX_REALTIME_SISO_ISAC/results/saved_004_manifest.json \
  --root HELIX_REALTIME_SISO_ISAC/results/my_lifecycle_proof_001
HELIX_REALTIME_SISO_ISAC/scripts/decode-saved \
  --manifest HELIX_REALTIME_SISO_ISAC/results/saved_004_manifest.json \
  --root HELIX_REALTIME_SISO_ISAC/results/my_decode_001 --copies 2
```

network 測試需要本機允許 loopback sockets；localhost TLS 測試需先有 `state/tls/localhost_001`，否則該項會 SKIP。Chrome 測試 Camera Source 是明確合成 canvas，沒有測試真實鏡頭。decode-saved 是新鮮 Host 解碼而非新 RF，重播次數不能當 acquisition 數。輸出根不得覆寫。

`prepare-camera-frame --frame NEW_CAMERA_FRAME_JSON --root NEW_PREPARE_ROOT` 以已保存 camera receipt 產生 Host-only canonical QPSK TX plan。尚無網頁 RF 發射按鈕，不能用這個 plan 自行上板。

## Native owner 的 loopback 驗證

```bash
HELIX_REALTIME_SISO_ISAC/scripts/test-native-session \
  --root HELIX_REALTIME_SISO_ISAC/results/my_native_001 \
  --profile-plan HELIX_REALTIME_SISO_ISAC/results/camera_encode_001/plan/plan.json \
  --encoder-receipt HELIX_REALTIME_SISO_ISAC/results/persistent_encode_002/ENCODE_RECEIPT.json
```

這會在新 root 建置 native binary，再跑十個 loopback 情境。只有 `127.0.0.1` synthetic peer，沒有 physical endpoint 模式。重用 binary 時需明確傳 `--binary`，測試收據保留其 SHA 與 BUILD_RECEIPT。

恢復檢查會核對 PID namespace。看不到 foreign Host PID 時，沒有 pinned terminal witness 就必須先做 Host context 的唯讀檢查，不能自行當作已停止；native／MATLAB／web wrapper 正常退出後均會保存 `PROCESS_TERMINAL.json`。`stop`／`pause` 會對 owned native 發 STOP_REQUEST、對 MATLAB 發 ABORT，並阻止同一個 native 測試 batch 自行開始下一情境。

## 已保存 native capture 的新鮮解碼與顯示

以下每個 output/root 需尚未存在。`my_native_001` 是上節成功完成的 Host loopback batch；不能傳實板 campaign 或診斷失敗情境。

```bash
HELIX_REALTIME_SISO_ISAC/scripts/import-native \
  --tests HELIX_REALTIME_SISO_ISAC/results/my_native_001/NATIVE_SESSION_TESTS.json \
  --run HELIX_REALTIME_SISO_ISAC/results/my_native_001/success \
  --output HELIX_REALTIME_SISO_ISAC/results/my_native_input_001.json
HELIX_REALTIME_SISO_ISAC/scripts/decode-capture \
  --input HELIX_REALTIME_SISO_ISAC/results/my_native_input_001.json \
  --root HELIX_REALTIME_SISO_ISAC/results/my_native_decode_001
HELIX_REALTIME_SISO_ISAC/scripts/browser-smoke \
  --manifest HELIX_REALTIME_SISO_ISAC/results/my_native_decode_001/REPLAY_MANIFEST.json \
  --root HELIX_REALTIME_SISO_ISAC/results/my_native_browser_001
HELIX_REALTIME_SISO_ISAC/scripts/verify-display-trace \
  --decode HELIX_REALTIME_SISO_ISAC/results/my_native_decode_001/DECODE_RECEIPT.json \
  --browser HELIX_REALTIME_SISO_ISAC/results/my_native_browser_001/BROWSER_RECEIPT.json \
  --output HELIX_REALTIME_SISO_ISAC/results/my_native_display_trace_001.json
```

Dashboard 也接受這個 decoded manifest：把 `helix-isac start --manifest` 指到它，畫面應顯示 SYNTHETIC UDP LOOPBACK。`lifecycle-smoke` 同樣接受明確 Host mode。Browser proof 是受控逐影格顯示；加 `--width 390 --height 1200` 可測窄螢幕版面，不能當成實體手機／live fps。完整 source gates、legacy ID 與已保存的更正見 [CAPTURE_STREAM_CONTRACT.md](../docs/CAPTURE_STREAM_CONTRACT.md)。

## 多 TB Host fixture

以下建立新的合成 JPEG；每張跨3 TB，不呼叫實體鏡頭。時間由 Host 模擬 camera headers。所有 root 仍須不存在。

```bash
HELIX_REALTIME_SISO_ISAC/scripts/create-host-camera-fixture \
  --root HELIX_REALTIME_SISO_ISAC/results/my_multitb_fixture
HELIX_REALTIME_SISO_ISAC/scripts/encode-camera-batch \
  --frame HELIX_REALTIME_SISO_ISAC/results/my_multitb_fixture/camera/HOST_SYNTH_MULTI_TB/0000000000000001/FRAME.json \
  --frame HELIX_REALTIME_SISO_ISAC/results/my_multitb_fixture/camera/HOST_SYNTH_MULTI_TB/0000000000000002/FRAME.json \
  --profile-plan HELIX_REALTIME_SISO_ISAC/results/camera_encode_001/plan/plan.json \
  --root HELIX_REALTIME_SISO_ISAC/results/my_multitb_encode
HELIX_REALTIME_SISO_ISAC/scripts/test-native-session \
  --root HELIX_REALTIME_SISO_ISAC/results/my_multitb_native \
  --profile-plan HELIX_REALTIME_SISO_ISAC/results/camera_encode_001/plan/plan.json \
  --encoder-receipt HELIX_REALTIME_SISO_ISAC/results/my_multitb_encode/ENCODE_RECEIPT.json
```

後續使用上一節 import／decode／browser／verify 指令，把 `my_native_001` 換成 `my_multitb_native`，並為 input／decode／browser／trace 選新名稱。預期6個raw、6個CRC PASS、2完整JPEG；前兩個TB狀態PENDING，第三個COMPLETE。完整 suite 要求2..12個measured TB；Camera jobs 的所有 waveform 都會使用，超額直接拒絕。canonical encoder 仍可為較大的 frame 產生更多 TB，但目前這條 finite decoder 整合上限是12 TB。

## READY後逐筆提交／回壓與停止

```bash
HELIX_REALTIME_SISO_ISAC/scripts/test-decoder-session \
  --input HELIX_REALTIME_SISO_ISAC/results/multitb_capture_input_001.json \
  --root HELIX_REALTIME_SISO_ISAC/results/my_decoder_session
```

輸入需是已保存的至少3筆synthetic captures；沒有啟動新acquisition。成功測試在真正READY後才建立JOB/raw，先填滿2筆窗口、確認第三筆回壓，再消費全部並驗證正常退出。可在新root加`--stop-stage ready`或`--stop-stage first-ack`驗證停止；`--stop-stage operator-ready`會實際執行CLI全域stop，因此要求沒有其他owned session。詳細分母、MATLAB ABORT的原始分類與未完成項見 [DECODER_SESSION.md](../docs/DECODER_SESSION.md)。

## 新native acquisition與MATLAB交錯（僅loopback）

```bash
HELIX_REALTIME_SISO_ISAC/scripts/test-stream-overlap \
  --root HELIX_REALTIME_SISO_ISAC/results/my_stream_overlap \
  --profile-plan HELIX_REALTIME_SISO_ISAC/results/camera_encode_001/plan/plan.json \
  --encoder-receipt HELIX_REALTIME_SISO_ISAC/results/multitb_encode_001/ENCODE_RECEIPT.json
```

未指定binary時在新root建置具CREDIT_WINDOW_V1的隔離候選；也可明確傳入已驗證的新binary，舊無credit契約binary會在preflight被拒絕。需至少一張完整frame之後還有超過2個TB，才能證明最後capture尚未完成；目前六TB fixture符合。輸出 `FIRST_FRAME_BEFORE_FINAL_CAPTURE.json`、final capture、decoder與OVERLAP_RECEIPT。此入口確實進行新的localhost synthetic acquisition，不是重播舊raw，也不是實板RF。

新root加`--operator-stop-after-first-frame`可在第一張後用CLI stop停止兩個actor；入口要求沒有其他owned session。成功資料整批收尾後可用既有browser-smoke／verify-display-trace讀取`decoder/REPLAY_MANIFEST.json`。capture期間的browser入口見下一節，stream契約見 [STREAM_OVERLAP.md](../docs/STREAM_OVERLAP.md)。

## Capture 期間的實際時間 Chrome（僅 Host synthetic）

使用已保存且已驗證的四張／12 TB encoder receipt 與 credit-capable native binary，新建 output root：

```bash
HELIX_REALTIME_SISO_ISAC/scripts/test-stream-overlap \
  --root HELIX_REALTIME_SISO_ISAC/results/my_live_dashboard \
  --profile-plan HELIX_REALTIME_SISO_ISAC/results/camera_encode_001/plan/plan.json \
  --encoder-receipt HELIX_REALTIME_SISO_ISAC/results/dashboard_encode_001/ENCODE_RECEIPT.json \
  --binary HELIX_REALTIME_SISO_ISAC/results/stream_native_build_001/isac_native_loopback \
  --dashboard

HELIX_REALTIME_SISO_ISAC/scripts/verify-live-display \
  --overlap HELIX_REALTIME_SISO_ISAC/results/my_live_dashboard/OVERLAP_RECEIPT.json \
  --browser HELIX_REALTIME_SISO_ISAC/results/my_live_dashboard/chrome/BROWSER_RECEIPT.json \
  --output HELIX_REALTIME_SISO_ISAC/results/my_live_dashboard_trace.json
```

這會啟動新的 localhost acquisition／真實 MATLAB／Chrome；沒有 physical entry。HTTP／Chrome 先就緒，之後 decoder 將每筆 validated observation 非阻塞交付 Dashboard。原頁面仍以1秒 polling，不開 virtual time、不逐張餵資料、不以 onload 控制 native credit。有限 run 太短或 Host 太慢，可能無法得到第一張 onload 早於最後 capture 的 witness；驗證器會拒絕，不能自動重跑或放寬判準。原本保存的 `live_dashboard_001` 已取得該 witness 與4張同批次顯示。

負向測試每次另選新 root：把 `--dashboard` 換成 `--stalled-renderer`，會持續阻擋 communication worker，確認12筆 native／decode 完成時 renderer 仍未釋放且 queue drop>0。另用 `--dashboard --operator-stop-after-first-frame` 測實際 CLI stop，包含 native／MATLAB／Chrome 三 actors；stop 測試要求沒有其他 owned sessions，不將未提交 jobs 算 CRC fail。

如需全新 fixture 與 encoder receipt，以下各 output root 也必須尚未存在：

```bash
HELIX_REALTIME_SISO_ISAC/scripts/create-host-camera-fixture \
  --root HELIX_REALTIME_SISO_ISAC/results/my_four_frames --frames 4

HELIX_REALTIME_SISO_ISAC/scripts/encode-camera-batch \
  --frame HELIX_REALTIME_SISO_ISAC/results/my_four_frames/camera/HOST_SYNTH_MULTI_TB/0000000000000001/FRAME.json \
  --frame HELIX_REALTIME_SISO_ISAC/results/my_four_frames/camera/HOST_SYNTH_MULTI_TB/0000000000000002/FRAME.json \
  --frame HELIX_REALTIME_SISO_ISAC/results/my_four_frames/camera/HOST_SYNTH_MULTI_TB/0000000000000003/FRAME.json \
  --frame HELIX_REALTIME_SISO_ISAC/results/my_four_frames/camera/HOST_SYNTH_MULTI_TB/0000000000000004/FRAME.json \
  --profile-plan HELIX_REALTIME_SISO_ISAC/results/camera_encode_001/plan/plan.json \
  --root HELIX_REALTIME_SISO_ISAC/results/my_four_encode
```

預期每張3 TB，若 JPEG library 版本改變則 fixture 會拒絕，應先查 receipt，不能猜格式。

本輪 Camera PREVIEW／upload 是另一路合成 canvas，沒有被當作 TX；TX 四張仍預編碼固定。所有證據、來源封存、HTTP 斷線修正與限制見 [REALTIME_DASHBOARD.md](../docs/REALTIME_DASHBOARD.md)。

## 執行期間的Camera upload→encoder→native（僅localhost synthetic QA）

前節是預編碼固定TX；新的runtime入口由所有owners READY後的Camera HTTP upload產生內容。操作、trace與Host metrics指令見 [RUNTIME_CAMERA_TX.md](../docs/RUNTIME_CAMERA_TX.md)。目前驗證的多TB入口為：

```bash
HELIX_REALTIME_SISO_ISAC/scripts/test-runtime-camera \
  --root HELIX_REALTIME_SISO_ISAC/results/my_runtime_camera \
  --profile-plan HELIX_REALTIME_SISO_ISAC/results/camera_encode_001/plan/plan.json \
  --binary HELIX_REALTIME_SISO_ISAC/results/runtime_native_build_001/isac_native_loopback \
  --frames 3 --textured-camera
```

新root必須尚未存在；實際啟動兩個MATLAB process、native與Chrome四actors。每個session總計最多12 TB，超額整張拒絕；這不是production HTTPS／手機入口。`--operator-stop-after-first-frame`與`--operator-stop-before-camera`會實際執行CLI stop，故入口要求沒有其他owned sessions。`--fault-before-camera`為明確故障注入，預期FAILED／非零退出及各actor正常cleanup證據。

用 `scripts/verify-runtime-display --runtime <ROOT>/RUNTIME_RECEIPT.json --browser <ROOT>/chrome/BROWSER_RECEIPT.json --output <NEW_TRACE>`核對來源與實際onloads。它會明列無onload IDs；若需每張全數顯示，另用原`verify-live-display --overlap <ROOT>/RUNTIME_RECEIPT.json`入口，不可只看pipeline PASS。既有單TB run有6 decoded／5 onloads，多TB run則9 CRC／3 decoded／3 onloads。

## 現在可用的獨立runtime服務

`start-runtime`已把同一coordinator接上既有HTTPS／Camera頁面，瀏覽器可獨立操作；上節`test-runtime-camera`現在只加QA callbacks。完整localhost／LAN HTTPS指令、token角色、STARTING觀察／stop／pause／fresh resume與證據路徑見 [RUNTIME_HOST_SERVICE.md](RUNTIME_HOST_SERVICE.md)。新Chrome假裝置經真正getUserMedia／upload頁面有6 CRC／6 onload，仍沒有實體手機或RF驗收。
