# USB webcam 影像來源（demo_prep_007 --tuned --webcam）：實作與 loopback 驗證

2026-12-28～29。只做 Host 端：不發 RF、不上板、不用 sudo，也沒有安裝或升級 .venv 套件。PL、韌體、解碼、感測、CRC／SHA、RF 授權與停場邏輯都沒改；003–006、native_joint2、demo-day 本體也沒改。本機沒有接 webcam（沒有 /dev/video*），所以所有 session 都用 GStreamer 測試圖樣，走同一支程式。真 webcam 還沒測過，狀態 UNKNOWN。

## 1. 結論

- **12/29 更新：webcam 的 joint 改為先等新影像。** 沒有新 JPEG 時最多等 1.5 s（`--joint-image-wait`），逾時才照既有規則送備援 SENSE。loopback 的 joint 120 s：JOINT 116、備援 SENSE 0，配額用到最後 1 秒。詳見第 12 節；以下各節是 12/28–29 上午的原始結果。
- `scripts/demo-day-joint --tuned --webcam /dev/videoN` 在 joint 與 tdm 都能用，也能搭配 `--sequence`。使用 `--webcam` 時：
  - 不啟動手機頁面、配對、QR 與 Tailscale Serve 8443，也不檢查它們。
  - SUMMARY 記 `Serve NOT_USED_WEBCAM`，`camera_source` 為 `USB_WEBCAM`。
  - 沒加 `--webcam` 時，行為與原本相同（單元測試逐項比對 v3 指令，見第 7 節）。
- 送圖沿用本機 `/api/camera` 入口與 producer 的授權方式：Bearer `camera` token 加 localhost Origin。
  - 只送最新一張，不排隊。
  - 裁切與縮放規則同手機（cover crop、160×90），JPEG 不超過一個 TB（2544 B）。
  - 週期等於 `--upload-period`。
- Dashboard 顯示：
  - 「影像來源：USB webcam（接在 Host）」，以及「擷取到顯示 中位數／p95」；沒有任何手機字樣（瀏覽器每秒檢查一次，全部 0 次）。
  - 中斷時顯示紅色提示；joint 照既有規則改送 frame101 SENSE（備援）。
- 拔除與恢復（以 presence 檔模擬 /dev/videoN 消失與重新出現）：
  - tdm：重新接上後 0.73 s 發布新圖。
  - joint：0.92 s 發布、1.28 s 顯示（wc4）。
  - 兩者場次都以 SECONDS_LIMIT 正常結束，沒有 FAULT。
- 與 007 同時段比較（第 5.3 節）：同為 0.06 s 送圖週期時，影像間隔相同（joint 0.49 vs 0.47 s，tdm 0.56 vs 0.57 s）；demo 用的 1.0 s 週期下間隔為 1.0 s。延遲（ingress 收到 → 發布）中位數，webcam 為 0.48–1.05 s，檔案 producer 為 1.32–1.34 s。
- 重開機後的上板環境：MTU 已由使用者改回 9000；舊開機的 STOP_ALL 已改名另存。demo-day-joint 新增開場前的 STOP_ALL 開機身分檢查。
- MATLAB：開機後 encoder 啟動 20 次、decoder 19 次、非互動檢查 2 次；只崩潰 1 次（wc2_J60 的 encoder，`malloc(): unaligned tcache chunk detected`，發生在 MATLAB 啟動階段），見第 6.3 節。啟動方式沒改。

## 2. 改了哪些檔

| 檔案 | 內容 |
|---|---|
| `results/demo_prep_007/webcam.py`（新） | 擷取（GStreamer）、裁切／壓縮、送圖、中斷偵測與重啟、收據 WEBCAM.json、dashboard 延遲統計；12/29 加 `access_problem()`（權限原因與修正指令，不執行 sudo） |
| `results/demo_prep_007/webcam.js`（新） | dashboard 每 0.9 s 讀 `/api/webcam`：擷取到顯示中位數／p95、中斷提示 |
| `results/demo_prep_007/webcam_probe.py`（新） | 讀 webcam 幾秒，存一張 160×90 JPEG（第 8 節指令 a） |
| `results/demo_prep_007/test_webcam.py`（新） | 21 項單元測試 |
| `results/demo_prep_007/demo.py`、`demo.patch` | `--webcam DEVICE`、`--webcam-test-presence`（shim 限定）；`camera_source=USB_WEBCAM`；結束時寫 WEBCAM.json。demo.patch 重新產生，套到 005 的 demo.py 可逐 byte 重現 |
| `results/demo_prep_007/viewer7.py` | 只在 `camera_source == USB_WEBCAM` 時改頁面：拿掉 QR，加來源、延遲、中斷提示；提供 `/webcam.js` 與 `/api/webcam`，其他情況回 404 |
| `scripts/demo-day-joint` | `--webcam`（需 `--tuned`）；開場前檢查 STOP_ALL 開機身分；SUMMARY 每場加影像來源與延遲 |
| `runbooks/p3_p0/DEMO_DAY_A2_OTA.md` | 文末追加第 7 節「主機重開機後」，原有內容不動 |
| `results/webcam_20261228_001/scripts/` | `run_webcam.py`（loopback driver）、`webcam_browser.py`（headless 1920×1080 dashboard 與截圖）、`day_webcam.py`（demo-day-joint ota-offline 預演）、`analyze.py`、`matlab_since_boot.py` |

## 3. 主機工具（第 4 項）

- **沒有**：ffmpeg、ffprobe、v4l2-ctl、fswebcam、OpenCV（cv2）、imageio、PyAV。
- **有**：Pillow 12.2.0、numpy、`gst-launch-1.0`，外掛包含 v4l2src、decodebin、jpegdec／jpegenc、videoscale、videorate、videotestsrc、timeoverlay。因此擷取用 GStreamer，裁切與壓縮用 Pillow，不需安裝任何套件。
- 擷取管線：`v4l2src device=DEV ! (≤1280×720 的 raw 或 MJPEG) ! decodebin ! videoconvert ! videorate max-rate=15 ! videoscale ! 320 寬、保持比例 ! jpegenc quality=90 ! fdsink`。讀取執行緒依 JPEG marker 切出每一張，只保留最新的一張。
- 測試圖樣把 v4l2src 換成 `videotestsrc pattern=smpte` 加 `timeoverlay`（畫面中央顯示管線運行時間），後段與 Python 程式完全相同。只能在 shim 中使用：demo.py 與 demo-day-joint 都拒絕在實板模式用 test-pattern。
- **權限**：lab609 不在 video 群組。V4L2 節點通常是 `root:video crw-rw----`，前景的桌面登入（seat0）由 udev uaccess 給 ACL，SSH 或遠端桌面的程序不一定拿得到。這點沒有實測（本機沒有 webcam）。
  - 沒有權限時，demo.py、demo-day-joint、webcam_probe.py、run_webcam.py 都會在開場前停下，印出原因與修正指令：暫時用 `sudo setfacl -m u:lab609:rw /dev/videoN`，永久用 `sudo usermod -aG video lab609` 後重新登入。
  - 這段訊息以 `/dev/fb0`（root:video，lab609 無權限，只做 stat／access，不開啟）驗證過。

## 4. 時間點（第 5 項）

所有時間都取自同一個主機時鐘：`time.monotonic_ns()`（CLOCK_MONOTONIC）。

- **擷取時間**：該張 JPEG 的最後一個 byte 從 GStreamer 管線讀進 Python 的時刻。
  - 不含相機曝光、USB 傳輸，以及 GStreamer 在這之前的解碼、縮放與壓縮時間，所以實際「拍到 → 顯示」會比數字略長，差多少沒有量測。
  - 這個值也放進 `X-Camera-Performance-Ms` 送給 ingress，記在 WEBCAM.jsonl 的 `capture_ns`。
- **顯示時間**：dashboard 的 `<img>` onload 後，瀏覽器 POST `/api/jpeg-loaded`，主機收到時蓋上時間，存成 `display_loads/<frame>.json` 的 `onload_host_ns`。
  - 只有開著 live 模式的 dashboard 才有這個值；沒開瀏覽器時顯示 N/A，改報「擷取到發布」。
- **發布時間**：STAGES.jsonl 的 `published_ns`，也就是事件對 dashboard 可見的時刻。
- 收據（WEBCAM.json、TDM_RECEIPT.webcam、demo-day-joint SUMMARY）與 dashboard 都報中位數與 p95（nearest rank）。

## 5. Loopback 結果（OFFLINE_SHIM，headless 1920×1080 dashboard 全程開著）

### 5.1 wc3（12/29 02:17–02:31，test-pattern，60 s；UNPLUG 90 s）

「中位數／p95」，單位 s。i2p＝ingress 收到 → 發布，i2d＝ingress 收到 → 顯示，c2p／c2d＝擷取 → 發布／顯示。

| 場次 | upload | 影像 | 備援 SENSE | 影像間隔 | i2p | c2p | c2d（張數） | CRC |
|---|---|---|---|---|---|---|---|---|
| wc3_J60 | 1.0 | 29 | 31 | 0.97／1.08 | 0.76／2.12 | 0.78／2.19 | 1.29／2.60（28） | 29／29 |
| wc3_T60 | 1.0 | 56 | 0 | 1.00／1.09 | 0.48／1.12 | 0.50／1.15 | 1.01／1.43（55） | 56／56 |
| wc3_J60F | 0.06 | 59 | 1 | 0.51／0.68 | 1.09／1.35 | 1.10／1.37 | 1.45／2.26（36） | 59／59 |
| wc3_T60F | 0.06 | 60 | 0 | 0.59／0.72 | 0.92／1.10 | 0.93／1.12 | 1.31／1.71（40） | 60／60 |
| wc3_JUNPLUG | 1.0 | 27 | 63 | 0.97／1.15 | 0.77／1.79 | 0.80／1.81 | 1.42／2.10（25） | 27／27 |
| wc3_TUNPLUG | 1.0 | 67 | 0 | 1.00／1.10 | 0.50／0.82 | 0.55／0.85 | 1.12／1.50（65） | 67／67 |

- 六場都是 STOPPED SECONDS_LIMIT，rc 0；結束後沒有殘留的 gst 與 native，埠也都已釋放。
- POST：
  - upload 1.0 的場次全部被接受（refused 0）。
  - upload 0.06 的場次有既有容量／配額規則的拒絕：J60F 有 COMM_CAPACITY_COMMITTED 92／638；T60F 有 COMM_QUOTA_EXHAUSTED 75、COMM_CAPACITY_COMMITTED 3／679，多半發生在配額用完之後。被拒的那張直接丟掉，0.25 s 後改送最新一張，場次不受影響。
  - 沒有 post_failed、encode_failed 或 sender 錯誤。
- JPEG 中位數 2440–2470 B，quality 36；擷取間隔 1.000 s（upload 1.0）。
- 每場最大值 6.0–6.8 s 都是第一張圖：它要等 encoder 第一次產生波形，第二張以後就 ≤ 2.6 s。
- 擷取 → ingress 中位數 0.02–0.05 s。
- 「影像間隔」在 upload 1.0 時就是 1.0 s，由送圖週期決定。shim 的 joint burst 比 1 s 快，沒有新圖的 burst 依既有規則改送 frame101 SENSE。這就是 wc3_J60 有 31 個備援的原因；upload 0.06 時只有 1 個。
- **SENSE 配額**：shim 的 joint 會在秒數到之前用完 SENSE 配額（`limits.sensing_bursts`＝秒數；JOINT 與備援 SENSE 各算 1）。
  - wc3_J60 在 38.9 s 用完，007 的 abn1_J60 在 54.8 s 用完；之後到 SECONDS_LIMIT 前沒有新 burst。這是既有規則，webcam 沒改。（12/29：webcam 的 joint 已改為先等新影像，配額撐到場次結束，見第 12 節。）
  - 實板 12/24 的 joint 300 s 只用了 159／300（JOINT 158＋備援 1）。實板上 webcam 長時間中斷時，備援 SENSE 多快會用完配額，沒有量過（UNKNOWN）；既有的續期是另加 300 SENSE。

### 5.2 拔除與恢復（第 7 項）

用 `--webcam-test-presence` 檔模擬裝置節點：driver 刪除它表示拔除，重新建立表示接回。這個選項只能在 shim 中用，而且只能搭配 test-pattern。

| 場次 | 拔除 → 偵測 | 中斷長度 | 中斷內發布 | 接回 → 連線 | 接回 → 第一張發布／顯示 | 結果 |
|---|---|---|---|---|---|---|
| wc3_TUNPLUG（tdm） | 0.04 s | 20.3 s | SENSE 40、影像 1（偵測前已送出） | 0.28 s | 0.73 s／0.81 s | STOPPED SECONDS_LIMIT |
| wc3_JUNPLUG（joint） | 0.06 s | 20.4 s | 備援 SENSE 35、JOINT 1 | 0.42 s | 無（配額已用完） | STOPPED SECONDS_LIMIT |
| wc4_JUNPLUG2（joint） | 0.02 s | 8.2 s | 備援 SENSE 25、JOINT 1 | 0.16 s | 0.92 s／1.28 s | STOPPED SECONDS_LIMIT |

- wc3_JUNPLUG：中斷期間的備援 SENSE 約 0.3 s 一個，拔除後 12.6 s 就把 90 個 SENSE 配額用完，所以接回時已經沒有 burst 可送。webcam 本身在接回 0.42 s 後恢復連線，之後 40 張 POST 都被接受，但沒有 burst 帶它們出去。
- 因此加跑 wc4_JUNPLUG2（120 s，ready 後第 10–18 s 拔除），讓配額撐到接回之後，joint 的恢復因此得到驗證。
- 截圖：
  - 中斷中：`screenshots/wc3_JUNPLUG_joint_outage_t040.png`，紅色提示「影像中斷：USB webcam 沒有新畫面，本場改送固定網格 SENSE（既有退回規則），重新接上後自動恢復（DEVICE_MISSING）」，RD 標「SENSE（備援）」。
  - 接回後：`screenshots/wc4_JUNPLUG2_joint_recovered_t032.png`，影像與 RD 來自同一個 burst（58），圖樣時間從 0 重新計時，表示管線已重啟。
  - tdm：
  - 中斷中：`screenshots/wc3_TUNPLUG_tdm_outage_t040.png`，提示不含 SENSE 那段；COMM 顯示 NO_INPUT_HOLD，SENSE 照常送。
  - 接回後：`screenshots/wc3_TUNPLUG_tdm_recovered_t070.png`。
- 一般畫面：
  - joint：`screenshots/wc3_J60_joint_t020.png`。
  - tdm：`screenshots/wc5w_T60_tdm_t045.png`。
- 瀏覽器取樣顯示，中斷提示只在中斷期間出現（wc4：14–21 s）。

### 5.3 與 007 同時段比較（wc5）

12/29 02:38–02:50 交替執行：檔案 producer（`file-producer`，argv 與 12/25 abn 相同：30 張 fixture、`--producer-period 0.06`）→ webcam 0.06 → webcam 1.0 → 檔案 tdm → webcam tdm 0.06 → webcam tdm 1.0。load average 約 2–3。12/25 的 abn 列出作參考，當時 load average 約 4–10，條件不同。

i2p、i2d 的定義與 12/25 的「手機到顯示」相同：都從 ingress 收到該張 JPEG 起算。`analyze.py` 第一版的 SHA join 對循環送的 fixture 配錯（abn 的 p95 被算成 21–26 s），已改為「同一個 SHA、在發布前最後一次收到」的那筆；本表是修正後的數字。

| 場次 | 來源 | upload | 影像 | 備援 SENSE | 影像間隔 | i2p | i2d | c2d | RD 間隔 | CRC |
|---|---|---|---|---|---|---|---|---|---|---|
| wc5f_J60 | 檔案（007） | 0.06* | 59 | 1 | 0.47／0.62 | 1.34／2.34 | 1.66／2.78 | — | 0.47／0.62 | 59／59 |
| wc5w_J60F | webcam | 0.06 | 59 | 1 | 0.49／0.65 | 1.05／1.29 | 1.43／2.02 | 1.45／2.04 | 0.49／0.69 | 59／59 |
| wc5w_J60 | webcam | 1.0 | 28 | 32 | 0.97／1.20 | 0.74／1.63 | 1.19／1.62 | 1.22／1.68 | 0.39／0.71 | 28／28 |
| wc5f_T60 | 檔案（007） | 0.06* | 60 | 0 | 0.57／0.71 | 1.32／1.61 | 1.66／2.42 | — | 0.57／0.74 | 60／60 |
| wc5w_T60F | webcam | 0.06 | 60 | 0 | 0.56／0.73 | 0.86／1.08 | 1.26／1.96 | 1.26／1.98 | 0.57／0.72 | 60／60 |
| wc5w_T60 | webcam | 1.0 | 56 | 0 | 0.99／1.10 | 0.48／1.07 | 1.02／1.42 | 1.05／1.46 | 0.47／0.78 | 56／56 |
| abn1／abn2_J60（12/25） | 檔案 | 0.06* | 59／59 | 1／1 | 0.65／0.91、0.62／0.87 | 1.93／2.89、1.80／2.66 | 2.27／3.17、2.19／2.87 | — | | 59／59 |
| abn1／abn2_T60（12/25） | 檔案 | 0.06* | 60／60 | 0／0 | 0.77／1.03、0.75／1.03 | 1.92／2.91、1.89／2.62 | 2.38／4.14、2.37／3.16 | — | | 60／60 |

\* 檔案 producer 在 encoder 取走上一張 0.06 s 後送下一張（`--producer-period 0.06`）；`--upload-period 1.0` 對它不起作用。

- 影像間隔：同時段、同週期（0.06）下，webcam 與檔案 producer 相同（joint 0.49 vs 0.47 s，tdm 0.56 vs 0.57 s）。demo 指令用的 1.0 s 週期下，間隔就是 1.0 s。
- 延遲：同時段下，webcam 0.06 的 i2p 中位數 0.86–1.05 s，檔案 producer 是 1.32–1.34 s。兩種 producer 送圖的時機不同（webcam 依擷取時間排程；檔案 producer 在 encoder 取圖後才送下一張），差異的機制沒有拆解，只報數字。
- 擷取 → ingress 中位數 0.02–0.05 s，所以 c2d 與 i2d 幾乎相同。
- dashboard 上的手機字樣：webcam 場次每秒取樣都是 0；檔案 producer 場次是 1（非 webcam 頁面保留原本的手機 QR 區塊，行為不變）。

### 5.4 demo-day-joint 零 RF 預演（runs/DAYWC_SEQ）

- 指令：`scripts/demo-day-joint --mode ota-offline --sequence joint,tdm --tuned --webcam test-pattern --gate-profile weak-atten --seconds 60`，由 12/24 的 pty driver（day_seq.py，原檔不改）驅動。
  - 在該模組內只換掉兩個每場的 helper：不送 fixture、不配對手機。
- 結果：
  - MATLAB 檢查通過；gate PASS；兩場都是 STOPPED SECONDS_LIMIT，rc 0；SHA256SUMS 核對 rc 0。
  - TCP 8443 在開始前、結束後都是空的；沒有 PHONE_SERVICE.json；`camera_source=USB_WEBCAM`。
  - SUMMARY 每場有「影像來源 USB webcam（test-pattern）· 擷取到顯示 N/A · 擷取到發布 中位數 0.684 s／p95 1.726 s（23 張）· 中斷 0 次」；沒開瀏覽器，所以顯示為 N/A。
- 終端機出現「手機」字樣的只有一行說明：「不啟動手機頁面、配對、QR 與 Tailscale Serve 8443，也不檢查它們。」
- 預演產生的 boot 與 session 目錄照 demo-day 慣例放在 `results/demo_day_shim_20261229_P3PDUA_A2_boot1` 與 `results/tdm3_ota_demo_demo_day_shim_20261229_*`；`runs/DAYWC_SEQ/` 內是指向它們的連結與 `WEBCAM_DAY_CHECK.json`。

### 5.5 探測程式與 Ctrl-C

- `webcam_probe.py test-pattern`：4 s 讀到 61 張（15.2 fps，第一張 0.05 s），存成 160×90、2450 B、quality 36（`probe_test_pattern/`）。
  - `/dev/video9`：印出 DEVICE_MISSING，exit 2。
  - `/dev/fb0`：印出 DEVICE_NO_PERMISSION 與修正指令，exit 2。
- run_webcam.py 的 Ctrl-C（wc6）：啟動後 35 s 只對 driver 送 SIGINT，等同在終端機按一次 Ctrl-C，因為子程序在自己的 session，不會直接收到。
  - driver 對 demo.py 送一次 SIGINT；demo.py 以 STOPPED CTRL_C 結束（43.8 s），STOP_REQUEST.json（reason CTRL_C）與 WEBCAM.json 都寫出。
  - 後面排定的 T60 印出「skipped after Ctrl-C」。
  - 沒有殘留的 gst、瀏覽器或 native，埠也都已釋放。

### 5.6 失敗的場次（收據保留）

| 場次 | 終因 | 原因 |
|---|---|---|
| wc1_J60 | FAULT `DecoderStopped`（14.8 s） | `state/runtime/STOP_ALL.json` 是 11/18 舊開機留下的（boot 03274987），它的 `requested_host_monotonic_ns` 大於新開機的時鐘，decoder 的 check_stop 立刻成立。經使用者同意，以 `mv -n` 改名為 `STOP_ALL.json.stale_boot_03274987`（內容與 SHA 不變） |
| wc2_J60 | FAULT `MATLAB encoder exited`（10.3 s，0 事件） | MATLAB encoder 啟動時崩潰（第 6.3 節） |
| wc2_T60、wc2_J60F | FAULT `RX route MTU cannot carry 8192-byte UDP payload`（16 s） | 重開機後 enp2s0 MTU 1500；使用者改回 9000 後，之後各場都正常 |

wc2 之後原本排定的 JUNPLUG、TUNPLUG、T60F 沒有執行；我停下自己的批次，確認沒有殘留程序後才重跑（wc3）。

## 6. 重開機後的環境（12/28 14:09:52，boot 768ad3fe）

### 6.1 只讀檢查（第 1 次回報時）

- enp2s0：NO-CARRIER／DOWN、沒有 IPv4、MTU 1500（板子沒開，沒連線是正常的）。
  - NM 設定「有線連線 1」是手動 192.168.5.1/24、MTU 9000、autoconnect；裝置狀態 unavailable，網卡沒連線時不會套用。
  - 使用者已執行 `sudo ip link set dev enp2s0 mtu 9000`，12/29 讀回 9000。
- UDP sysctl：rmem_max／rmem_default／wmem_max／wmem_default 都是 134217728，與 `/etc/sysctl.d/99-helix-network.conf`（7/31）一致。
  - 12/24 當天的值沒有記錄，但 12/24 native 的 buffer preflight 通過。netdev_max_backlog 1000、udp_rmem_min 4096。
- MATLAB：非互動檢查通過（5.6 s，5G Toolbox license 正常）。
- UART：demo-day 預設的 `/dev/serial/by-id/usb-Xilinx_ZCU208_…-if01-port0` 不存在（板子沒開，屬正常），也沒有 ttyUSB。
- 磁碟：剩 2.0 TB（已用 43%）。
- state/runtime：8,762 個 PROCESS_* 與 CURRENT.json 都來自舊開機 03274987（2 個沒有 boot_id）。
  - `helix-isac resume-check`：REVIEW_REQUIRED，mismatches 9，checkpoint ACTIVE，running 0。
  - 有 1 個 currently-owned UNKNOWN_TERMINAL_IDENTITY（12/23 Q_COMM2 decoder registry）。是否在重開機前就已存在，沒有查證。
  - 以上只回報，沒有修改。

### 6.2 STOP_ALL 檢查（demo-day-joint）

- 開場前、任何 RF 授權問題之前，讀 `state/runtime/STOP_ALL.json` 的 `requester_identity.boot_id`，與 `/proc/sys/kernel/random/boot_id` 比對。
  - 不同，或沒有記錄 boot_id 時：用中文說明原因（兩個 boot_id、舊的時鐘值不能和本次比較），印出 `mv -n … STOP_ALL.json.stale_boot_<前 8 碼>`，然後 exit 2。
  - 不會自動改名；check_stop 與所有停場邏輯都沒改。
  - STOP_ALL 屬於本次開機或不存在時，行為不變。
- 測試：`StaleStopAll` 兩項。一項是判斷規則；另一項確認 main 在 MATLAB 檢查之前就以 2 結束，marker 原封不動。

### 6.3 MATLAB 啟動與崩潰（開機後；`analysis/MATLAB_SINCE_BOOT.json`）

| 項目 | 次數 | 說明 |
|---|---|---|
| encoder MATLAB 啟動 | 20 | 每個 session 一個（wc1–wc6、DAYWC 兩場） |
| encoder 崩潰 | **1** | wc2_J60（12/28 20:10:55，pid 785026） |
| decoder MATLAB 啟動 | 19 | wc1 的 decoder 在 STOP_ALL 下沒有啟動 |
| decoder 崩潰 | 0 | wc2 三場的 decoder 以 exit 1、`HELIX:Persistent:AbortRequested` 結束，原因是 session FAULT 後 Python 要求停止，不是崩潰 |
| 非互動 MATLAB 檢查 | 2 | 12/28 的環境檢查、DAYWC 的開場檢查，兩次都通過 |
| 開機後 crash dump | 1 | `~/matlab_crash_dump.785026-1` |

wc2_J60 的崩潰：
- 訊息：`malloc(): unaligned tcache chunk detected`，接著 `MATLAB is exiting because of fatal error`（encoder/matlab.log 只有這 3 行）。
- 階段：MATLAB 啟動中，還沒進入 encoder 程式。session 10.3 s FAULT，事件 0、JPEG 0。
  - crash dump 的 `Interpreter 0: Executing request` 解碼後是 `detail/DefaultMVM.cpp`。
  - 崩潰的執行緒是 `GTP_5`（MATLAB 的 thread pool）。堆疊：`libmwfoundation_threadpool` → `libDeclarativeServices` → `libCppMicroServices` `LDAPProp` → `std::string::_M_append` → `operator new` → glibc abort。
- 這是 glibc 偵測到 heap 損壞後主動 abort；損壞的來源無法從 dump 判斷。
- 開機前也有類似紀錄：12/23 三次（16:41、22:47 abort；23:08 segfault）、12/24 21:26 abort。其中 `joint_v1_board_entry_20261223_001/runs/DJ1_matlab_crash` 的 encoder log 是同一句 `unaligned tcache`。
  - 12/23 22:47 與 12/24 21:26 的 dump 都停在 `runtime/initializeIqm.cpp`，也是啟動階段。
- 依使用者指示只回報，不改啟動方式。之後 18 次 encoder 啟動都正常。

## 7. 測試

- `results/demo_prep_007/test_webcam.py` 21／21 OK：
  - JPEG 切割（含 DQT 內的 FF D9）；cover 裁切與 quality 階梯；管線參數。
  - 只保留最新一張、中斷與恢復（假 GStreamer 程序）；送圖 header、429 拒絕、週期。
  - 收據 join；demo.py 參數互斥與 shim 限定；webcam 頁面沒有手機字樣，非 webcam 頁面不變。
  - demo-day-joint 的 v3 指令（有 webcam 時沒有手機參數；沒加時與原本相同）；STOP_ALL 開機身分。
  - access_problem 與 webcam_probe（12/29 新增 2 項）。
- 既有：`demo_prep_007/test_tuned.py` 28／28、`demo_prep_006/test_deferred.py` 18／18、`demo_prep_004/test_deferred.py` 24／24、`serve_scope_20261224_001/test_serve_scope.py` 16／16，都 OK。
- Host 測試 `scripts/test`：1131 項：1 failure、10 errors（12/29 執行，沒有寫收據）。
  - test_runner 的 2 項（cli.py SHA 釘選）：CLAUDE.md 記載的既有問題。
  - 其餘 9 項是歷史證據測試的系統執行檔身分不符：`/usr/bin/python3.10` 6 項、`x86_64-linux-gnu-g++-11` 2 項、`cc1plus` 1 項。
    - dpkg.log 顯示系統自動升級了 python3.10（12/08 06:07，22.04.18 → .19）與 gcc／g++-11（12/13、12/15）。測試釘選的是升級前 binary 的 SHA。
    - 與本次改動和 12/28 重開機無關（本次沒動 src／tests，也沒碰系統套件）。只回報，測試與釘選都沒改。
    - CLAUDE.md「只有 test_runner 2 項失敗」的描述，最晚從 12/08 起就已過時。

## 8. 拿到 webcam 後自己測（不發 RF、不上板）

在 `/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC` 執行：

(a) 確認抓得到，並存一張 160×90：

```bash
/home/lab609/.venv/bin/python3 -B results/demo_prep_007/webcam_probe.py /dev/video0
```

- 印出 `OK：… 送出版 160×90 … B` 與 `看畫面：results/webcam_probe_<時間>/FRAME_160x90.jpg`；原圖是同目錄的 `SOURCE.jpg`。
- 沒有權限或找不到裝置時，會印出 `[DEVICE_NO_PERMISSION]` 或 `[DEVICE_MISSING]`、原因與修正指令（sudo 指令要你自己執行），exit 2。
- 讀不到畫面時會印出 GStreamer 訊息與常見原因：被別的程式占用、選到 metadata 節點，這時換另一個 /dev/videoN。

(b) 用真的 webcam 跑 joint loopback 60 秒：

```bash
/home/lab609/.venv/bin/python3 -B results/webcam_20261228_001/scripts/run_webcam.py /dev/video0 cam1 J60
```

- 先檢查權限與 UDP 10000–10002／TCP 8765、18765、8443、native 是否被占用；有問題就印出原因並停止。
- 終端機會印出 `cam1_J60: Dashboard http://127.0.0.1:<埠>`，在這台主機的瀏覽器打開（只綁 127.0.0.1）。程式另外開一個 headless 瀏覽器量顯示延遲並截圖；兩邊都開時，以先回報 onload 的那個為準。
- 結束：60 s 後自動以 SECONDS_LIMIT 結束（含收尾約 2 分鐘）。要提前結束，在同一個終端按一次 Ctrl-C：driver 會對 demo.py 送一次 SIGINT（CTRL_C 停場），收據照常寫出。也可以按 dashboard 的「停止本場」。
- 結果放在 `results/webcam_20261228_001/runs/cam1_J60/`（標籤要用沒用過的）。看數字：`/home/lab609/.venv/bin/python3 -B results/webcam_20261228_001/scripts/analyze.py results/webcam_20261228_001/analysis/COMPARE_cam1.json results/webcam_20261228_001/runs/cam1_J60`

## 9. 上板用的一行指令（需當場授權；不要在未授權時執行）

12/29 版（加 `--joint-image-wait 1.5`，只影響 joint 場；不寫時預設也是 1.5 s，寫出來是為了讓指令與收據一目了然）：

```bash
scripts/demo-day-joint --mode ota --sequence joint,tdm --tuned --webcam /dev/video0 --joint-image-wait 1.5 --gate-profile weak-atten --image P3PDUA_A2 --k1 results/p3_card_a2_ota_20261215_001/put_K1.json --ota-geometry "雙 VERT2450 直接接板約 13 cm、水平平放、彼此平行、指向遠離路由器" --seconds 300 --upload-period 1.0 --keep 1000 --renewals 1
```

（已被上面的 12/29 版取代：12/28 版沒有 `--joint-image-wait`，當時的 demo.py 會立即送備援 SENSE。）

前提：
- enp2s0 MTU 9000。
- STOP_ALL 不存在或屬於本次開機（demo-day-joint 會檢查）。
- 開板前先做 runbook 第 7 節的 60 秒 loopback。
- webcam 用 (a) 確認過。
- 卡片仍是 A2（K1 與 `--image` 依 CHEATSHEET 核對）。

## 10. 檔案位置

- `runs/`：各場原始資料，不 commit。
  - wc1、wc2 是失敗的場次；wc3–wc6 是測試圖樣與檔案 producer；DAYWC_SEQ 是 demo-day-joint 預演。
- `analysis/`：
  - `COMPARE_wc3.json`、`COMPARE_wc4.json`、`COMPARE_wc5.json`：analyze.py 的輸出，含 007 abn 基線。
  - `MATLAB_SINCE_BOOT.json`。
  - `receipts/`：每場的 WEBCAM.json、TDM_RECEIPT.json、PRE／POST.json、瀏覽器 LIVE.json，以及 DAYWC 的 SUMMARY 與檢查結果。
- `screenshots/`：1920×1080 dashboard 截圖。
- `probe_test_pattern/`：探測程式的輸出。

## 11. 未驗證與限制

- 真 webcam：沒有測過。包括 v4l2src 實際協商到的格式與 fps、uaccess ACL、拔插時 /dev/videoN 編號是否改變、曝光造成的延遲。
- 擷取時間點之前的延遲（曝光、USB、GStreamer）沒有計入，也沒有量測。
- 實板上 joint 的備援 SENSE 頻率，以及 webcam 長時間中斷時 SENSE 配額的消耗速度：UNKNOWN。（12/29：loopback 上中斷期間約 1.8 s 一個，第 12 節；實板仍未量。）
- 所有數字都來自 OFFLINE_SHIM loopback，不代表實板或 RF 的表現。

## 12. joint 先等新影像（`--joint-image-wait`，12/29）

**問題**：12/28 版在沒有新 JPEG 時立刻送備援 SENSE。以 wc3_J60（upload 1.0 s）為例：
- JOINT 29 個、備援 SENSE 31 個，joint 變得像 TDM；
- SENSE 配額（＝秒數）在 38.9 s 用完。以 native 時鐘看，60 s 的 RF 視窗中最後一個 burst 在第 33.0 s 開始，之後沒有任何 burst；
- dashboard 穩定後，只有 6／49 次取樣顯示「影像與 RD 來自同一個 burst」。

**改法**（只在 `--webcam` 且 `--schedule joint` 時生效；tdm、沒加 `--webcam` 的 joint 都不變）：
- 沒有新 JPEG 時，排程每 5 ms 回到主迴圈一次，看新圖到了沒有；主迴圈本來就會檢查 STOP（含 Ctrl-C）、native 是否還在（到期與 FAULT）以及配額，所以等待期間仍會立即回應。
- 新圖一到就照原路徑送 JOINT；等滿上限仍沒有新圖，才照既有規則送一個 frame101 備援 SENSE。每個 burst 之後重新計時。
- 上限是 `--joint-image-wait`：預設 1.5 s，範圍 0–5，0 等於 12/28 的立即備援。寫進收據：
  - TDM_CONFIG：`joint.image_wait_s`，以及 `joint.fallback`（`FRAME101_SENSE_AFTER_IMAGE_WAIT`）；
  - TDM_RECEIPT：`joint_image_wait`，包含等待次數、因新圖結束或逾時的次數、中位數與最大值。
- 這兩個 config 欄位 native 不讀（native 只檢查 `joint.schema`、`tbs_per_burst`、`replays`），授權也只綁這三個欄位，所以 RF 授權額度與停場規則都不變。

### 12.1 改了哪些檔

| 檔案 | 內容 |
|---|---|
| `results/demo_prep_007/demo.py`、`demo.patch` | `--joint-image-wait`、`JOINT_IMAGE_WAIT_S=1.5`、joint_cycle 的等待、收據欄位；docstring 變更清單加一項。demo.patch 重新產生，套到 005 可逐 byte 重現 |
| `scripts/demo-day-joint` | `--joint-image-wait`（只能搭配 `--webcam`，0–5），只加在 joint 場的 V3 指令；開場訊息印出等待上限 |
| `results/demo_prep_007/test_webcam.py` | 新增 4 項（共 25 項） |
| `results/webcam_20261228_001/scripts/` | `run_webcam.py` 新增 J120、JUNPLUG3 兩個場景；新增 `analyze_wait.py`（burst 組成、備援時間、配額、狀態行）與 `board_idle_gaps.py`（實板 burst 間隔） |
| `runbooks/p3_p0/DEMO_DAY_A2_OTA.md` | 文末追加第 8 節 |

### 12.2 多等最多 1.5 s 會不會觸發逾時（第 3 項）

依程式碼逐項確認：

- **native**：TDM／joint 走 `run_tdm`（p3_session_main.cpp 第 425–426 行）。它等下一個 `JOB_i.json` 的迴圈沒有逾時，每 1 ms 只檢查 STOP、END 與到期（native_tuned/tdm_session.hpp 第 45–54 行）。
  - 有逾時的 `await_job`（`input.timeout_ms`，`RUNTIME_JOB_TIMEOUT_NO_RETRY`）與 `await_credit` 只在非 TDM 分支（第 443、446 行），這裡不會呼叫。
- **burst 內的時限**：guard 輪詢 25 ms、fragmenter、`REPLAY_SETTING_TIMEOUT` 都是 job 到達之後才開始計時，burst 之間的閒置不算在內。每個 burst 結束後 native 會 `disable_rx()`，所以閒置時 RX 是關的。
- **lease**：native 等待時呼叫的 `stop_requested()` 會順便執行 `renew_if_available()`，續期照常處理。Python 的 Lease 每 0.05 s 檢查一次，只看續期與到期，沒有閒置時限。
- **MATLAB**：decoder 的閒置時限已在 demo.py 改為 intmax（第 472–475 行，既有）。encoder 在任何停圖期間本來就會閒置，例如 12/28 wc4 的 8 s 中斷。
- **韌體**：`run_tdm` 在 burst 之間不送任何控制命令給板子。韌體內部有沒有閒置時限，從 Host 看不到，所以改看實板證據（`analysis/BOARD_IDLE_GAPS.json`）：
  - 12/21–12/24 有 burst 的 17 場實板 session，burst 之間的最大閒置是 0.94–6.79 s，單場最多有 27 次超過 1.5 s；
  - 這些場次的結束原因只有 SECONDS_LIMIT、DASHBOARD_STOP 與一次 CONSECUTIVE_CRC_FAILURES，沒有逾時；
  - 另一場 0 個 burst，是開場時 MATLAB encoder 崩潰，與閒置無關。

  新做法的閒置是 1.5 s 加上原本的開銷。loopback 中最長的是：拔除期間備援 SENSE 開始時間相隔 1.87 s，JOINT 之間相隔 1.18 s，都低於實板已經出現過的值。

**結論**：native 與 lease 依程式碼不會逾時；韌體依實板紀錄，閒置到 6.8 s 都沒有出問題。新做法在實板上的實際表現仍待上板驗證。

### 12.3 loopback 結果（wc7，12/29 11:03–11:11，test-pattern，upload 1.0 s，headless dashboard）

以 12/28 版的 wc3／wc4 為對照。配額一欄用 demo.py 的經過時間；「最後 burst」用 native 時鐘，從 RF 視窗開始算。

| 場次 | JOINT | 備援 SENSE | 影像間隔中位數（p95） | 擷取到顯示中位數／p95 | SENSE 配額 | 最後 burst／RF 視窗 |
|---|---|---|---|---|---|---|
| **wc7_J120**（joint 120 s） | 116 | **0** | 0.997 s（1.139） | 1.24／1.66 s（114 張） | 116／120，沒用完 | 119.5／120 s |
| **wc7_JUNPLUG3**（joint 120 s，第 30–50 s 拔除） | 96 | 11，全在中斷期間 | 1.004 s（1.108） | 1.24／1.68 s（93 張） | 108／120，沒用完 | 119.0／120 s |
| **wc7_T60**（tdm 60 s） | — | — | 0.991 s（1.113） | 1.07／1.74 s（54 張） | SENSE 60／60，40.1 s 用完 | 59.5／60 s |
| wc3_J60（12/28 版，joint 60 s） | 29 | 31 | 0.967 s（1.083） | 1.29／2.60 s（28 張） | 60／60，38.9 s 用完 | 33.0／60 s |
| wc3_JUNPLUG（12/28 版，拔除 20 s） | 27 | 63（中斷期間 35） | 0.966 s（1.149） | 1.42／2.10 s（25 張） | 90／90，48.4 s 用完 | 42.9／90 s |
| wc3_T60（12/28 版，tdm 60 s） | — | — | 1.002 s（1.086） | 1.01／1.43 s（55 張） | SENSE 60／60，39.2 s 用完 | 59.5／60 s |

超過 2.6 s 的延遲只出現在各場的第一張圖（最大 5.99–6.66 s），要等 encoder 第一次產生波形；wc7 三場的擷取到發布已逐張確認，第二大的值 ≤ 1.98 s。wc3 的間隔與延遲取自 `analysis/COMPARE_wc3.json`。

- **開場**：J120 與 JUNPLUG3 的第一個 JOINT 都在開場後約 5.3–5.4 s，第一張圖在等待上限內就到了，所以開場也沒有送備援 SENSE。
  - J120 的 113 次等待全部因新圖結束，中位數 0.29 s，最長 0.39 s。
- **CRC**：J120 為 116／116，JUNPLUG3 為 96／96。
- **拔除期間（JUNPLUG3，20.2 s）**：
  - 共送 11 個備援 SENSE（收據顯示 11 次等待逾時），前後兩個的開始時間相隔 1.78–1.87 s，中位數 1.81 s。這是 1.5 s 的等待再加上一個 SENSE burst 本身約 0.3 s；12/28 版同樣情況是 0.31 s 一個（wc3_JUNPLUG，中斷期間 35 個）。
  - 接回後 1.06 s 發布新圖、1.17 s 顯示。
- **tdm**：程式路徑沒改（測試會檢查 tdm 迴圈不含等待程式碼）。配額照舊在 40.1 s 用完，wc3_T60 是 39.2 s；之後只剩 COMM。
- **已知的 shim 現象**：J120 有 1 個 JOINT（burst 74）只收到 40／64 個 IQ 視窗，RD 依既有規則跳過（INCOMPLETE_APERTURE），JUNPLUG3 也有 1 個。12/28 的 wc3_TUNPLUG、wc4_JUNPLUG2、wc5w_J60F 與 12/25 的 007 場次都出現過，與這次修改無關。
- 收據：`analysis/WAIT_wc7.json`（analyze_wait.py）、`analysis/COMPARE_wc7.json`（analyze.py），以及 `analysis/receipts/wc7_*`。

### 12.4 Dashboard（第 4 項，頁面沒改）

狀態行在影像所在的 burst 等於 RD 所在的 burst 時，才顯示「影像與 RD 來自同一個 burst（N）」（demo_prep_007/tuned.js 第 56–57 行）。

統計範圍是瀏覽器約每秒一次的取樣，從第一個 JOINT 後 5 s 到 RF 截止，排除中斷期間：
- **wc7_J120**：108／109 次顯示同一個 burst。唯一的例外是上面 burst 74 的 RD 被跳過，那一刻 RD 停在 burst 73。
- **wc7_JUNPLUG3**：86／86 次。中斷期間依既有規則顯示紅色中斷提示，接回後恢復。
- **12/28 版的 wc3_J60**：6／49 次。

RF 截止後，session 的 HTTP 伺服器關閉，頁面顯示「Failed to fetch」，因此不計入。

截圖：
- `screenshots/wc7_J120_joint_t060.png`（穩定後，狀態行「影像與 RD 來自同一個 burst（52）」，感測 burst 53／120、秒數 56.5／120）；
- `screenshots/wc7_JUNPLUG3_joint_outage_t040.png`（中斷中）；
- `screenshots/wc7_JUNPLUG3_joint_recovered_t060.png`（接回後）。

### 12.5 測試

- `test_webcam.py` 25／25 項通過，比 12/28 多 4 項：選項規則、tdm 與非 webcam 路徑不含等待、demo-day-joint 只把選項加在 joint 場、demo-day-joint 的參數檢查。
- `test_tuned.py` 28／28、006 18／18、004 24／24、serve_scope 16／16 都通過。
- Host `scripts/test` 共 1131 項，1 failure、10 errors，與 12/29 上午相同（test_runner 2 項加系統執行檔釘選 9 項），沒有新增。
- 版本：wc7_J120 開跑時，demo.py 的內容是加入 docstring 變更清單項目之前的版本（SHA-256 `cac5f306…`）；JUNPLUG3 與 T60 用的是最終版（`bbd97b04…`）。兩版只差 docstring。

### 12.6 未驗證

- 實板上 JOINT 的實際節奏：實板 burst 比 shim 慢，12/24 的 joint 300 s 只有 159 個 burst。
- 實板上 1.5 s 等待與韌體的互動。依實板紀錄，閒置到 6.8 s 都沒有出問題，但這次的版本還沒上過板。
- 真 webcam 仍未測。
