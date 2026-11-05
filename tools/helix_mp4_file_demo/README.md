# HELIX QPSK 影片展示操作

2026-11-05 新增「開始後 1～2 分鐘內播放」目標；已準備 **47 塊壓縮湖景＋無逐塊 ILA** 的獨立入口，見 [FAST_DEMO.md](FAST_DEMO.md)。目前完成 Host 驗證，長片 OTA 與達標時間尚未量測。以下保留原本含雙 ILA 的診斷入口與 63 塊版本。

目前展示方式固定為：完整檔案收發 → 每塊 CRC／內容身分 → 完整檔案 SHA-256 → 自動播放接收端影片。這是無線檔案傳輸展示；影片收完前不播放，不稱為即時串流。

GitHub 發布只包含程式與操作文件；本機已資格化的 package、媒體、授權／收據及實驗輸出不隨附。以下 `pkg` 請改成操作者已檢查的本機 package 路徑。文件與範例命令本身不是 RF 授權；只有取得當次明確授權並核對開機 session 後，才可執行會收發 RF 的 `receive`。

本入口在這台 Ubuntu 主機上使用既有 e81 BOOT、4.900 GHz、BW_LOW、QPSK、TX7.2x→RX7.2x、VERT2450 OTA。每塊維持原本一次 priming、一次 measured acquisition 與雙 ILA，全部收發結束才用一個 MATLAB process 解碼。timeout 會保留紀錄並繼續後續塊；控制、清理指令或證據核對異常則停止。每批沒有重傳。

## 目前能展示什麼

| 項目 | 狀態 |
|---|---|
| 原 1.164 秒、7,708 bytes、三塊短片 | 既有指定 OTA 批次完整 CRC／SHA 通過；可獨立重播 |
| 新湖景實拍 | 約 30 秒、854×480、12 fps、H.264、AAC 16 kHz mono，163,811 bytes、63 塊 |
| 新片離線資格 | 63/63 fresh PHY decode、189/189 CB CRC、63/63 TB CRC、逐 TB SHA、完整檔案 SHA 與影音解碼通過 |
| 新片收發入口 | 63/63 compiled offline layout 通過；新入口與長片的實板收發尚未執行 |

新片來源為 Extemporalist 的 [Last of the Winter Ice at Saline Lake Mahoney](https://commons.wikimedia.org/wiki/File:Last_of_the_Winter_Ice_at_Saline_Lake_Mahoney.webm)，檔案頁標示 CC0。保留原始環境聲，沒有把短片循環成 30 秒。原始素材、轉碼及授權來源紀錄在 `research/HELIX_MP4_30S_OPERATOR_DEMO_20261105_001/`。

依最近三塊的 46.211566 秒收發＋ILA 時間線性推估，63 塊約 **16.17 分鐘**，尚未加前置檢查、解碼與播放。這不是長片實測速度，也不保證完整接收成功。480p 是解析度；12 fps、CRF 34 是此版縮小檔案的選擇，畫質需由展示者確認。

## 在終端機開始

開 Ubuntu 終端機，輸入：

```bash
cd /path/to/HELIX_Project_My_Develope
demo=./tools/helix_mp4_file_demo/helix-demo
pkg=/path/to/locally-qualified-package
```

這兩個變數只在目前終端機有效。以下工作都不需要 Codex 或網路服務；事前波形產生與收發後解碼需要這台主機既有 MATLAB 環境。

## 先演練播放已接收資料

```bash
"$demo" replay
```

這會驗證並播放 2026-11-05 已成功的**三塊短片批次**，不會收發 RF，也不是新湖景的 OTA 成果。視窗明示「已保存的實際接收結果」。它不會用 TX 原片冒充接收影片。

## 現場自行收發新湖景一次

1. 板卡已用 e81 BOOT 上電；接好原本 OTA 天線、專網與 USB。專網為 `enp2s0`，主機 `192.168.5.1`、板卡 `192.168.5.128`。UART 為 `/dev/ttyUSB1`。不要同時開其他板卡操作程式。
2. 檢查已準備好的套件：

```bash
"$demo" check --package "$pkg"
```

3. **以下指令會真正發射 RF。** `--boot e81 --ota --session ...` 是你對本次已開機設定的聲明。每次重上電、重開機、換 SD 或重新載入 PL 後，使用新的 session 名稱；同一次開機內可沿用。

```bash
"$demo" receive --package "$pkg" \
  --boot e81 --ota --session e81_demo_20261105_boot1
```

執行前將範例 session 換成當次唯一且經操作者確認的名稱。若已量天線距離，可在指令後加 `--distance-m 1.0` 並填入實際公尺數；未填保持未知。

指令會顯示本批 63 塊、126 次 TX／63 次 RX 上限與資料夾，必要時在本機終端機要求 sudo 密碼，接著檢查 USB／專網／UART、啟動自身的硬體伺服器與原 ILA 檢查，並開啟進度視窗。無須自己編輯 JSON 或替換實驗編號。

進度以接收端已發布的區塊結果更新，不是預估動畫。收齊後顯示等待解碼；所有 CRC、內容與 SHA 通過才自動播放本批重建的影片。播放結束可按「再次播放」。新準備包目前只有 Host 資格，第一次用這個指令仍是新入口／63 塊影片的實板驗證，不能先稱為穩定完成。

## 結果與失敗時的處理

- 終端機印出的 `操作紀錄` 位於 `results/mp4_operator_runs/MP4_.../`，含本次額度、UART、指令與 stdout/stderr。
- `接收結果` 位於 `results/operator_campaigns/HELIX_MP4_QPSK_THREE_CHUNK_PSS_LIVE_001/MP4_.../`。`BATCH_RESULT.json` 是整批結果，各 `CHUNK_n_RESULT.json` 保存每塊結果。
- `FULL_FILE_SHA_PASS_ONCE` 表示這一批成功；不是長時間穩定性宣告。若任何塊失敗，不自動播放或拿舊片補上。
- 失敗後先保留畫面與資料夾，不要修改檔案或無限重試。再次執行 `receive` 就是新的完整 RF 嘗試，會建立新批次與新額度。
- 若提示已有 `hw_server` 或 UART 不唯一，先檢查是否有自己開著的 Vivado／其他實驗；入口不會殺掉別人的程序。前置檢查失敗時先看 `PREFLIGHT.stderr` 或 `JTAG_PREFLIGHT.stdout`。
- `TERMINAL_EXIT_CODE.txt` 為終端機流程的退出碼；RX 清理證據沿用原流程的「停用命令已送出」，沒有新增獨立硬體狀態讀回。

要重播特定成功批次：

```bash
"$demo" replay --batch /完整路徑/MP4_實際批次名稱
```

## 換其他影片，只在事前做一次

輸入素材須有一條視訊及一條音訊，且至少約 30 秒。輸出資料夾必須是新名稱，拒絕覆寫既有資料。先轉為此展示規格：

```bash
"$demo" media --input /完整路徑/其他影片.mp4 \
  --output ./results/my_video_media_001
"$demo" inspect --input ./results/my_video_media_001/demo_30s_480p.mp4
```

`inspect` 顯示檔案大小、塊數及等待時間。若檔案超過 256 塊（671,744 bytes），本入口拒絕準備；可提高 `media --crf`（最大 40）降低畫質與檔案大小，或另選更易壓縮的素材。不可只手改區塊數或額度。

```bash
"$demo" prepare --input ./results/my_video_media_001/demo_30s_480p.mp4 \
  --output ./results/my_video_package_001
```

這一步不發射 RF，會產生所有波形、每塊真實離線 PHY 解碼、核對 CRC／SHA、重組影音，再建立各塊綁定的 Host 收發程式。成功後，現場只需把 `pkg` 改成新準備包目錄，執行同一組 `check`／`receive` 指令。

也可直接 `prepare --input 已選好的.mp4`，保留原片長度及格式，但仍受檔案大小與原生影音解碼檢查限制。所有 source／binary／plan 綁定會核對；日後改動工具或 PHY 原始碼時，準備包可能被拒絕，應重新準備而不是修改既有 hash。

## 本機依賴與實作範圍

入口使用 `/usr/bin/python3`、既有 Gtk 3／GStreamer、MATLAB R2025b、g++、Vivado 2022.2、screen、tcpdump、getfacl／setfacl。轉碼會優先使用本機 `deps/ffmpeg/`；若不存在，則使用 `PATH` 中的 `ffmpeg`。第三方 `.deb` 與解包函式庫是本機依賴，刻意不納入 GitHub；使用不同 FFmpeg 版本時應另行記錄版本與雜湊。本機套件沒有隨程式碼發布。

新版本程式位於本目錄 `demo_cli.py`、`acquisition.py`、`parent.py`、`coordinator.py`、`manager_observer.py`、`viewer.py` 與 `run_native.sh`。舊 `demo.py`、三塊實驗、FPGA／BOOT 與 DSP 保留。離線測試不是 RF；操作腳本的 sudo／UART／ILA／實板整合仍需在第一次人工收發時驗證。
