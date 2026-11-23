# HELIX 單節點 ISAC：第一輪 Host 原型

截至 2026-11-12，本目錄提供本機網頁、JPEG 分片重組、保存資料的 DMRS CFR 擷取，以及 Host 合成 PHY 驗證。**網頁不控制板卡，也不啟動 RF 發射。** 目前可展示同一批已保存的 conducted RX 資料所形成的整檔 MP4 與複數 CFR；即時攝影機 → OTA → Host JPEG 串流及風扇 Doppler 尚未完成。

## 從專案根目錄執行

以下命令在目前這台主機的專案根目錄執行。每次只開一個網頁服務；按 `Ctrl-C` 停止後再換模式，瀏覽器開啟 <http://127.0.0.1:8765/>。

```bash
cd /home/lab609/HELIX_Project_My_Develope
python3 -m tools.helix_isac_demo.web --self-check
python3 -m tools.helix_isac_demo.web --mode conducted-replay
```

`conducted-replay` 是預設模式。左側播放 2026-11-11 R1 **實際接收、整批解碼並通過整檔 SHA-256** 的 MP4；右側依 C0→C46 順序，每秒切換一筆同批 RX7.2x grid 擷取的複數 DMRS CFR。這一秒只是網頁重播速度，影片播放位置也沒有與單筆 CFR 的 RF 時間對齊。畫面顯示單筆相對振幅與相位，實測 Doppler Hz 為 `N/A`。

其他模式各用一條命令啟動：

```bash
python3 -m tools.helix_isac_demo.web --mode offline-jpeg
python3 -m tools.helix_isac_demo.web --mode synthetic
```

| 模式 | 左側 | 右側 | 資料性質 |
|---|---|---|---|
| `offline-jpeg` | 一張經 TX7.2x 波形、合成 RX7.2x grid、MATLAB Host 解碼及 CB／TB CRC 的 JPEG | **同一筆合成 grid** 的 580 個 DMRS pilot CFR | 合成 PHY 離線重播；單張無 fps |
| `synthetic` | Host 產生、P0 包裝並逐張重組的 JPEG；frame 3 故意缺片，後續影格仍更新 | 已知 `+10 Hz` 的複數合成訊號，100 samples/s、100 點 FFT 滾動瀑布圖 | 純合成展示；非 RF 風扇量測 |
| `conducted-replay` | R1 實際接收 MP4 的**整檔**瀏覽器播放 | R1 同批 47 筆保存 grid 的單筆 CFR | conducted 歷史資料重播；非即時 OTA |

感測可以獨立於視訊 CRC。以下模式只顯示保存 grid 的 CFR，不載入影片；E1 的 C0 是 CRC FAIL，仍有可擷取的 DMRS，另外 C1／C2 是 CRC PASS。第二條命令改看 2026-11-11 OTA R2：33 筆完整 grid、14 個缺口，沒有完整影片。

```bash
python3 -m tools.helix_isac_demo.web --mode cfr-only \
  --archive results/operator_campaigns/HELIX_MP4_QPSK_THREE_CHUNK_PSS_LIVE_001/E1_20261109T131046_2c7a43_A10_R1/decoded_batch \
  --pilot-root results/isac_host_20261112_001/e1_crc_fail_dmrs

python3 -m tools.helix_isac_demo.web --mode cfr-only \
  --archive results/operator_campaigns/HELIX_MP4_QPSK_THREE_CHUNK_PSS_LIVE_001/P3OTA_3867dae07a7e_OTA_R2/decoded_batch \
  --pilot-root results/isac_host_20261112_001/ota_r2_dmrs_bound
```

瀏覽器顯示的 MP4 fps 是**瀏覽器回放顯示率**；合成模式 fps 是 Host 重組完成率。兩者都不是 live RF 接收影格率，`47` 個 TB 也不是影片影格數。

## 現有程式接點

```text
一筆已保存 RX7.2x acquisition：raw/Packet_i.bin，97,440 bytes，1740 × 14 複數 RE
                    │
                    ├─ Host 解碼：analysis.decode → summary.json + decoded_tbs/Attempt_i.tb
                    │    → CB/TB CRC、raw SHA、attempt_id 核對 → P0 有效 payload
                    │    → JPEG FrameAssembler（或既有 MP4 整檔重組）→ 網頁左側
                    │
                    └─ DMRS：export_dmrs → helix_isac_extract_dmrs.m
                         → 均衡前 RX pilot / 已知 TX DMRS → 複數 pilotCfr
                         → acquisition_id + raw SHA 綁定 → 網頁右側
```

| 接點 | 實際函式與責任 |
|---|---|
| 既有 Host 入口 | [`../../scripts/helix`](../../scripts/helix) → `scripts/helix_host/cli.py::main`；`app prepare` 呼叫 `application.prepare`，`run --synthetic` 呼叫 `archive.run`，`decode` 呼叫 `analysis.decode`，`app assemble/verify` 維持整檔回歸。 |
| 任意 bytes／TB | `scripts/helix_p0_protocol.py::pack_data_tb`、`validate_transport_block`。QPSK TB 2,688 bytes，其中 P0 payload 最多 2,624 bytes。 |
| 一筆可交付 bytes | [`tb_delivery.py`](tb_delivery.py) 的 `deliver_packet(archive_root, analysis_dir, packet_index)` 核對 manifest、raw grid SHA、attempt_id、CB/TB CRC、decoded TB descriptor、P0 CRC／chunk index，回傳 `DeliveredPayload.payload`；它是第一個逐 TB 應用接點，尚未接入實板 live worker。 |
| JPEG 影格 | [`framing.py`](framing.py) 的 `fragment_frame`／`pack_frame_tbs` 將每張 JPEG 封成一個 HLXAPPV1 bytes 物件；`FrameAssembler.ingest` 只在片數、CRC、整張 SHA 與 JPEG 標記皆通過後交付，缺片可逾時或被較新的完整影格取代。`capture_time_ns` 是來源 Unix 時間；`ingest` 的 `now_ns` 是本機 monotonic 到達時鐘。 |
| 複數 DMRS CFR | [`export_dmrs.py`](export_dmrs.py) 依 manifest descriptor 選 raw grid；[`../../matlab/helix_isac_extract_dmrs.m`](../../matlab/helix_isac_extract_dmrs.m) 以 `nrPDSCHDMRSIndices`／`nrPDSCHDMRS` 得 580 個 pilot，算 `pilotCfr = pilotRx ./ pilotReference`，保存 pilot 的 subcarrier／symbol、raw SHA、acquisition ID。此支線不要求 TB CRC PASS。 |
| 網頁 | [`web.py`](web.py) 讀取已保存的 MP4、JPEG、CFR 與綁定收據；合成模式另有本機 feeder。它沒有攝影機或板卡收發入口。 |

現有 30 秒 MP4 live 入口仍是**先完成全部 acquisition，再批次解碼／整檔 SHA／播放**；本原型沒有改動其 TX preload、RX-disabled priming、measured、P3 完成判定、額度或原來的回歸路徑。逐 TB `deliver_packet` 使 JPEG 可獨立前進，但尚未形成實板的擷取、解碼、網頁各自前進的連續管線。

可直接讀取 `_003` 的一筆 Host 已解 TB，檢查逐 TB 接點：

```bash
python3 -m tools.helix_isac_demo.tb_delivery \
  results/isac_jpeg_offline_20261112_003/synthetic_rx \
  results/isac_jpeg_offline_20261112_003/synthetic_rx/analysis/split7_2x 0
```

這條命令已實際執行，回傳 `payload_bytes=1878`，不寫入來源。若要重新做完整離線測試，輸出目錄必須是**全新路徑**，需要本機 MATLAB R2025b；現有結果不必重跑。

```bash
python3 -m unittest discover -s tools/helix_isac_demo/tests -p test_framing.py -v
PYTHONDONTWRITEBYTECODE=1 python3 -m tools.helix_isac_demo.offline_smoke \
  --output results/isac_jpeg_offline_manual_20261112_001
```

單元測試 6/6 PASS。`offline_smoke.py` 的已執行結果在 [`../../results/isac_jpeg_offline_20261112_003/RECEIPT.json`](../../results/isac_jpeg_offline_20261112_003/RECEIPT.json)，影格 101 的 CRC 歸屬另以 [`RECEIPT_CORRECTION.json`](../../results/isac_jpeg_offline_20261112_003/RECEIPT_CORRECTION.json) 更正：一張 8,059-byte JPEG 對應 4 個 TB，另一張 1,798-byte JPEG 對應 1 個 TB；兩張都走實際 Host TX7.2x 波形產生、identity synthetic RX7.2x grid 與 MATLAB 解碼，5/5 TB 的 CB/TB CRC 均 PASS。應用入口故意在 CRC PASS 後略過前張 index 1，收 3/4 片、逾時跳過；下一張 `frame_id=101` 完整交付，接收 JPEG SHA-256 為 `c440320f9b610aa20030bb48ca14a9e4590556e34130b940f7268b5f33f3f1e8`。缺片注入不是 RF 丟包。

此輪 Host wall time：兩張的 `analysis.decode` 分別 10.37 與 10.17 秒，兩次 `application.prepare` 分別 24.67 與 26.06 秒；包含 MATLAB 啟動，並非每 TB 穩態解碼耗時或 camera-to-web 延遲。本機受限 sandbox 的 MATLAB 曾無輸出退出 1；成功的 `_003` 是在可執行 MATLAB 的 host 權限環境中完成。

## 保存收據與版本關係

| 用途 | 現行保存位置與證據 |
|---|---|
| conducted R1：影片與同批 CFR | [`../../results/p3_mp4_30s_conducted_20261111_003/received/R1/VERIFIED.json`](../../results/p3_mp4_30s_conducted_20261111_003/received/R1/VERIFIED.json) 綁定 `P3MOV_bf67d7cb66a0_A10_R1/decoded_batch`；[`../../results/isac_host_20261112_001/conducted_r1_dmrs_bound/BINDING.json`](../../results/isac_host_20261112_001/conducted_r1_dmrs_bound/BINDING.json) 與同目錄 `DMRS_EXPORT.json` 綁定 47/47 個 grid、每筆 580 pilots。 |
| 離線 JPEG：影像與同 grid CFR | `_003/RECEIPT.json` 與 `RECEIPT_CORRECTION.json` 綁定 `isac_jpeg_offline_20261112_003/synthetic_rx`；[`../../results/isac_host_20261112_001/synthetic_jpeg_dmrs_003/BINDING.json`](../../results/isac_host_20261112_001/synthetic_jpeg_dmrs_003/BINDING.json) 綁定該 synthetic acquisition 的 1/1 grid。 |
| 感測獨立性與 OTA 缺口 | `results/isac_host_20261112_001/e1_crc_fail_dmrs/`：3/3 保存 grid，含一筆 payload CRC FAIL；`ota_r2_dmrs_bound/`：33/47 保存 grid、14 個缺口。兩者均不提供可驗證的完整影片。 |

`isac_jpeg_offline_20261112_001` 是受限 sandbox MATLAB 失敗紀錄；`_002` 曾驗證一張 JPEG 全鏈，但缺片影格只走 P0 framing。**`_003` 取代 `_002` 作為此輪多片 JPEG 與後續完整影格的 Host 合成全鏈證據**。`conducted_r1_dmrs/` 初次嘗試未產生可用 export；`conducted_r1_dmrs_002/` 有 pilot export，但現行網頁使用補足時間來源與缺口欄位的 `conducted_r1_dmrs_bound/`。`synthetic_jpeg_dmrs/` 綁定舊 `_002`；現行使用 `synthetic_jpeg_dmrs_003/`。不要混用不同根目錄的 grid、decoded TB、JPEG 或 CFR。

`_003/RECEIPT.json` 原產生器將影格 100 迴圈的 `packet` 誤用於影格 101 的 CRC 欄位；兩者數值相同，但來源歸屬錯誤。`RECEIPT_CORRECTION.json` 以影格 101 自己的 `synthetic_rx/analysis/split7_2x/summary.json`、decoded TB SHA 與 CB／TB CRC 核對更正；沒有重跑實驗。後續程式已改用 `loss_packet` 避免覆蓋影格 101 的變數。

既有 MP4 回歸保留在 [`../../results/p3_mp4_30s_conducted_20261111_003/report_001/RESULT.md`](../../results/p3_mp4_30s_conducted_20261111_003/report_001/RESULT.md)：R1、R2 各 47/47 TB CRC／身分與整檔 SHA PASS，兩份實收檔均為 121,772 bytes、SHA-256 `1929b0f358fbd05362425c64b69316e543b1b7490201462683941558b54ae19b`；其 `PLAYBACK_CONFIRMATION.json` 記錄操作者確認影像、聲音與結尾。2026-11-11 OTA R1／R2 則合計 39/94 完整接收、55 次 `timeout_no_data`，39 個完整塊 CRC／TB 身分均 PASS，**沒有 OTA 完整 MP4**；見 [`../../results/p3_mp4_30s_ota_20261111_001/report_001/RESULT.md`](../../results/p3_mp4_30s_ota_20261111_001/report_001/RESULT.md)。

## 量測邊界與下一個接點

RX7.2x grid 有 30 kHz 的**頻率**間距，沒有保存 pilot 在空中的共同 sample counter。`BINDING.json` 可列出 Host `triggerTX` 指令時間，但它不是 pilot 的空中到達時間；網頁每秒切換 CFR 也只是重播速度。跨 acquisition 相位是否可比尚未驗證，因此現行單筆 CFR 可顯示，**真實 Doppler Hz、風扇微都卜勒與 Range–Doppler 熱圖不能宣告**。需要同一次 acquisition 身分下的 RF pilot 時基、跨次相位／CFO 校正資格與缺口處理，才可把多筆 CFR 作慢時間分析。

尚需將攝影機拍攝與 `frame_id`／時間戳、每片既有 TX preload／priming／measured acquisition、逐 TB Host CRC 解碼、獨立 DMRS 擷取，以及網頁完成影格推送連成一條實板 OTA 管線。現有網頁、保存資料重播及合成測試不構成這條 live 管線或現場風扇實驗的驗收。

## 第二輪：逐筆 raw grid → MATLAB → RX JPEG 網頁

[`stream_replay.py`](stream_replay.py) 用第一輪 `_003` 的**已保存合成 RX7.2x raw grid**，由接收執行緒按序把完整 97,440-byte grid 放進有界佇列。獨立解碼執行緒重用既有 `research/HELIX_MP4_PERSISTENT_MATLAB_HOST_QUALIFICATION_001/matlab_adapter/generated/helix_persistent_decode_worker.m`：單一 MATLAB 程序初始化 decoder 一次，逐 grid 呼叫與正式 Host backend 相同的 DSP 核心。每筆解碼後以 `deliver_packet` 核對新建的唯一 acquisition ID、raw SHA、CB／TB CRC、TB 檔案與 P0 CRC，再交給 `FrameAssembler`；網頁只提供**本次解碼後**寫出的 JPEG。原 TX JPEG 只在全部解碼後比較 SHA。

從專案根目錄執行以下**單一命令**可自動啟動本機網頁、以 headless Chrome 取得第一張影像、確認 `<img>.onload`、儲存畫面與收據，然後在最後一筆 grid 解碼完後返回 shell。每次使用全新的 `--output` 目錄；下方路徑只是新執行的範例，勿覆寫已完成的 `_003`／`_004`。

```bash
cd /home/lab609/HELIX_Project_My_Develope
PYTHONDONTWRITEBYTECODE=1 python3 -m tools.helix_isac_demo.stream_replay \
  --output results/isac_stream_replay_manual_normal_001 --auto-browser-proof
```

若想自己觀察頁面，省略 `--auto-browser-proof`，開啟 <http://127.0.0.1:8766/>；最後一筆 grid 會等待瀏覽器影像載入，完成後按 `Ctrl-C` 停止服務。故意讓**原始中間 grid C1 不進接收端**的恢復測試則用：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m tools.helix_isac_demo.stream_replay \
  --output results/isac_stream_replay_manual_loss_001 --loss-middle --auto-browser-proof
```

已完成的正常重播收據是 `results/isac_stream_replay_20261112_003/RECEIPT.json`，Chrome 畫面是同目錄 `BROWSER_FIRST_FRAME.png`：frame 100 是 128×96 灰階隨機圖，JPEG 實際 **8,059 bytes／4 個 TB**；frame 101 是 96×64 RGB，JPEG 實際 **1,798 bytes／1 個 TB**。前張的四筆 `grid_id`、各自 raw SHA／decoded TB SHA 與 JPEG SHA 都寫在收據。網頁已能顯示 frame 100 時，Chrome 截圖顯示 `4/5` 筆 grid；其最後 decoded payload 交付、web available、HTTP 取圖、`img.onload`、最後 grid 輸入，依同一 Python monotonic clock 分別是 `1163221464947633`、`1163221465049736`、`1163222535114669`、`1163222536858539`、`1163223028324665` ns。最後 grid 在 `img.onload` **491.5 ms 後**才輸入；這個間距由測試 gate／延遲控制，**不是系統吞吐率**。本機 headless Chrome 畫面已人工檢視，確有 frame 100 像素與 `4/5` 狀態。

同次重播 MATLAB spawn→decoder READY 為 **4.138 s**；第一筆 submit→DONE **0.749 s**，後續四筆 **0.219、0.204、0.145、0.193 s**。接收佇列最大積壓 3 筆、溢位 0。`results/isac_stream_replay_20261112_004/RECEIPT.json` 則預先只排 C0、C2、C3 與 frame 101 的 C0：frame 100 只收到 3/4 片，理由 `superseded_by_complete_frame`；frame 101 經本次 raw grid 解碼後完整顯示，Chrome 畫面與 SHA 也保存於 `_004`。這是**缺 raw grid 的注入**，不是 RF 丟包或 CRC FAIL。

現有 persistent worker 的這個 adapter 每次最多預先宣告 12 筆 job，且 CRC FAIL 時停止，仍須擴充為可持續接納新 acquisition、遇單筆 CRC FAIL 能留下 gap 並繼續前進，才能接入實板即時視訊。此測試沒有改動 11/11 的 TX preload、priming、measured 與完成判定，也沒有執行板卡或 RF 指令。

最終程式加上自動結束與失敗時非零 exit code 後，另以相同一命令方式重跑於 `results/isac_stream_replay_20261112_006/`（正常）及 `_007/`（缺 C1）；兩次皆 exit 0 且收據 PASS。`_006` Chrome 截圖仍顯示 frame 100 與 `4/5`，`img.onload` 比最後 grid 輸入早 441.3 ms；`_007` 仍跳過 3/4 片的 frame 100 並顯示 frame 101。這兩份是最後程式版本的操作收據；上段 `_003`／`_004` 保留原始逐事件分析。
