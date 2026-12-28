# USB webcam 影像來源（demo_prep_007 --tuned --webcam）：實作與 loopback 驗證

2026-12-28～29。只做 Host 端：不發 RF、不上板、不用 sudo，也沒有安裝或升級 .venv 套件。PL、韌體、解碼、感測、CRC／SHA、RF 授權與停場邏輯都沒改；003–006、native_joint2、demo-day 本體也沒改。本機沒有接 webcam（沒有 /dev/video*），所以所有 session 都用 GStreamer 測試圖樣，走同一支程式。真 webcam 還沒測過，狀態 UNKNOWN。

## 1. 結論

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
  - wc3_J60 在 38.9 s 用完，007 的 abn1_J60 在 54.8 s 用完；之後到 SECONDS_LIMIT 前沒有新 burst。這是既有規則，webcam 沒改。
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

```bash
scripts/demo-day-joint --mode ota --sequence joint,tdm --tuned --webcam /dev/video0 --gate-profile weak-atten --image P3PDUA_A2 --k1 results/p3_card_a2_ota_20261215_001/put_K1.json --ota-geometry "雙 VERT2450 直接接板約 13 cm、水平平放、彼此平行、指向遠離路由器" --seconds 300 --upload-period 1.0 --keep 1000 --renewals 1
```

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
- 實板上 joint 的備援 SENSE 頻率，以及 webcam 長時間中斷時 SENSE 配額的消耗速度：UNKNOWN。
- 所有數字都來自 OFFLINE_SHIM loopback，不代表實板或 RF 的表現。
