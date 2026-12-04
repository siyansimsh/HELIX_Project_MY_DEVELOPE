# Demo 第 0 步：既有 Host 元件與可用證據

盤點基準為本機 feature 分支 961a28c06。以下 commit 是該路徑最後一次提交；實驗身分另由 config、BOOT、waveform、binary 或 raw SHA 決定。P3P 有有限 replay 和時戳；板端 drain 指令自 P3PD 起可用。P3PDU／P3PDUA 延用 P3PD app。

| 元件／證據位置 | 既有用途、狀態 | 與本次介面相容性及沿用方式 | 最近 commit |
|---|---|---|---|
| web/index.html、web/app.js、web/style.css | 可執行，本機瀏覽器 camera → JPEG ingress、接收影格、grid/CFR 畫布 | 沿用 JPEG 媒體與 canvas／定時更新做法；舊頁依 observation、token、CameraIngress，沒有檔案型 P3 burst 狀態／RD 裁切契約 | HTML e484cd152、JS 1378449a6 |
| src/helix_isac/backend/server.py、live_dashboard.py、backend/pipeline.py | 可執行，HTTP、接收 JPEG、非阻塞 observation 分流 | 既有 camera 流程可直接使用；demo 展示須能獨立於擷取程序，只消費已發布的檔案 | server e484cd152、service 4d981248b |
| src/helix_isac/communication/camera.py、encoder_session.py、rolling_decoder.py、frames.py | 可執行。相機 ingress、常駐 MATLAB QPSK/LDPC 編碼與解碼、CRC 後分片重組 | 沿用，原始 JPEG 每 TB 最多 2544 B；97440 B 是 IQ grid。H.264 需要不同 payload/解碼契約 | camera／rolling 1378449a6、encoder 64e74735f |
| src/helix_isac/capture/p3/camera.py、jobs.py、scripts/test-p3-camera | 可執行 U2。browser → encoder → TX job → native → decoder → dashboard。results/p3_camera_test_001 有 2 張、3 TB 的 localhost 收據 | 適用 P3 runtime jobs，既有接收信用與交易綁定可沿用；同 session 的 static replay 與 runtime job 在原生 ABI 互斥 | 1378449a6 |
| src/helix_isac/capture/p3/capture.py、scripts/p3-session decode | 可執行，封存 raw 解碼，最多 12 筆一批；父專案 matlab/helix_isac_stream_worker.m 與 tools/helix_isac_demo/framing.py 實作 PHY 解碼及 JPEG assembler | 使用真 raw、CRC 和已知 JPEG SHA，優先驗證單筆，再驗證跨 TB 影格 | capture 3129b3d61；p3-session 27ef24f40 |
| src/helix_isac/capture/p3/burst.hpp、drain.hpp、p3_session_main.cpp | 可執行。每次 burst 的 TX 上傳、板端 drain、窗口配對／DONE32；既有多輪 RD 一律同一固定 X | P3PD 以上可直接用；同一開機的混合排程須區分 JPEG 的各 TB grid 與 sensing 的同框重播，並保留 RF 授權預算 | burst/drain ea91754c3、main 27ef24f40 |
| src/helix_isac/transport/fault_scheduler_model.py | 離線模型，測試故障時序 | 舊 B 線，沒有 P3 replay/drain 或相機資料介面，不用作 TDM | 3babd0d2a |
| src/helix_isac/capture/p3/rd_loop.py、scripts/test-p3pd-live-rd | 可執行，DMRS、range IFFT、Doppler FFT、GTK 圖、以 RD.json 向 native 確認完成。工作樹另有繪圖與發布程序分離 | 沿用複數訊號、FFT、tick 配對、獨立產品發布。原 live 設定固定 N=16；N=64、固定靜態 tap 極性備案與報表需補齊 | ea91754c3；另有本機未提交修改 |
| src/helix_isac/sensing/p3p_replay.py、scripts/p3p-rd | 可執行，有座標／SHA 釘選的 580 個 DMRS，支援已知 grid 與 RF tick | 沿用 pilot、I/Q 排列、range/Doppler 單位；保留原圖 | 6c63723a6 |
| runbooks/p3_p0/check_agc_polarity.py、boot_gate.py | 可執行，每窗／每 symbol 的極性與 EVM、靜態 tap 與 w1 比較、冷開機品質收據 | 沿用判讀法與品質收據；原工具只量測符號，尚未產生保留原圖的修正 RD | 9aa87185e、193e2c05a |
| docs/RUNTIME_CAMERA_TX.md、REALTIME_DASHBOARD.md、P3_CAMERA_GOODPUT.md；runbooks/p3_p0 | 歷史 U2 與瀏覽器、有限收發、12 TB 上限、候選卡與 S4/S5 流程 | 沿用每步證據與操作界線，另量 TDM 時間；過去單獨 camera／RD PASS 不能當混合路徑的實板收據 | 前兩份 4d981248b、goodput b1a3a451b；boot_gate 193e2c05a |
| results/p3_lab_20261203_P3PDU_002/{S4,S5} | 已有實機 16／64 嘗試的 config、Grid、raw、時間統計 | 只使用有身分且完整的 raw／stamp；BOOT03 是低品質開機，逐框核對 CRC | 本機 results，無個別 Git commit |
| results/p3pd_agc_ab_tM7BP9k0、results/p3pd_boot_variation_001 | BOOT02 的 A/B、舊 S4、RDGUI 三輪以及 RDGUI_WINDOWS.tsv 等獨立分析 | 驗證已接收的 frame101 與 B2/B3 極性。RDGUI Burst_2 為不變對照、Burst_3 有真實反號 | 本機 results，無個別 Git commit |
| ../results/isac_p3_frame101_20261112_010/ONE_CHUNK_PACKAGE.json | 已封存一個完整 JPEG 的 TB、TX grid、接收後比對的 JPEG 描述 | 12/03 重播同一個 1ad83112… waveform；它能驗證收到一個完整已知影格，無法代表拍攝新的連續相機畫面 | 本機 results，無個別 Git commit |

其餘同列路徑的最後提交如下。

- `web/style.css`　e484cd152
- `src/helix_isac/backend/pipeline.py`　1378449a6
- `src/helix_isac/communication/frames.py`　08d4d481f
- `scripts/test-p3-camera`　1378449a6
- `../matlab/helix_isac_stream_worker.m`　e484cd152
- `../tools/helix_isac_demo/framing.py`　e484cd152
- `scripts/test-p3pd-live-rd`　ea91754c3
- `scripts/p3p-rd`　6c63723a6
- `runbooks/p3_p0/RUNBOOK.md`　3129b3d61
