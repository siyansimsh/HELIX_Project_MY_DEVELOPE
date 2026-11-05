# QPSK 兩分鐘播放目標：Host 準備結果

本輪依操作者「希望 1～2 分鐘內開始播放」準備精簡入口，沒有執行 RF、板卡命令、BOOT 修改或建立有效 live 授權。狀態為 `FAST_47_QPSK_HOST_READY_LIVE_NOT_RUN`。

## 耗時證據

原成功批次 `HELIXLOW_QPSK_ALL3_20261105_002` 的三塊均值：

| 階段 | 每塊秒數 | 證據性質 |
|---|---:|---|
| 整塊含 ILA | 15.404 | CHUNK 結果 UTC 起訖 |
| ILA 啟動到雙 ILA ready | 8.435 | Host monotonic 事件 |
| 子流程啟動到退出，含初始化／收發／PCAP 分析 | 1.847 | command／exit 檔案 mtime 推估 |
| 子流程退出到 ILA manager 完成 | 4.980 | exit mtime 與 Host 事件；包含匯出／收尾 |
| 原生程式 connected 到末次收發後檢查 | 0.652 | 原生時間紀錄；不是整塊或純 RF airtime |

詳細數值見 `TIMING_AUDIT.json`。因此不能把每塊 15 秒解讀為純通訊吞吐限制。

## 本輪改動

- 新 `helix-demo-fast`／`fast_cli.py`／`fast_coordinator.py`／`fast_observer.py`／`fast_native.sh`，不啟動 Vivado、hw_server 或逐塊 ILA，不更改原子流程的 PHY、初始化、priming、measured acquisition、PCAP、cleanup、CRC 或 SHA。
- 新 30 秒湖景 CRF 38 版本，121,772 bytes／47 塊；原 163,811 bytes／63 塊 CRF 34 版本保留。解析度 854×480、12 fps、原環境聲 AAC 16 kbps 不變，較強壓縮犧牲細節。
- 逐塊只嘗試一次；全部收發完成後用一個 canonical MATLAB process 解碼，完整 CRC／TB identity／檔案 SHA 才自動播放本批接收影片。
- 新增每塊及解碼階段 monotonic 耗時。`timing` 命令核對實際接收批次與 PLAYBACK_STARTED 身分後，計算 CLI 開始到播放器進入 PLAYING 的時間，含人工輸入密碼；另列 sudo 完成後時間。

`ACQUISITION_EQUIVALENCE.json` 記錄 47 塊與原 63 塊共九個 native／child 來源檔案 byte-identical。精簡入口直接使用 `package_47` 已建好的 binary，不另編譯不同收發核心。`FAST_VARIANT_DIFF.patch` 記錄與原診斷 coordinator／native launcher 的差異。

## 驗證

- `package_47`：47/47 synthetic ideal-grid fresh PHY decode，141/141 CB CRC、47/47 TB CRC、逐 TB SHA、完整檔案 SHA 與原生影音解碼通過；47/47 compiled offline layout 通過。
- 完整檔案 SHA-256：`1929b0f358fbd05362425c64b69316e543b1b7490201462683941558b54ae19b`。
- 23 項 Host 測試通過，包含不啟動 ILA 程序、timeout 後續塊順序／無重試、控制或用量異常停止、缺塊不可播放、程式 hash 變更拒絕，以及缺播放事件／不符影片身分不能宣告達標。
- 實際 47 塊 inactive proposal 被拒絕，尚未走到 child／Host preflight；未建立有效授權。
- 新精簡包、原 63 塊包完整性檢查通過，shell syntax 通過。新 native sudo／UART／收發整合尚未執行。

47×1.847 秒＋本輪 synthetic MATLAB 解碼約 14.359 秒＝101.168 秒，尚需前置、更多來源核對、重組與播放。規劃估 **110～130 秒**；不是實測吞吐或 ≤120 秒保證。移除 ILA 也縮短塊間間隔，對 RF 穩定性的影響未知；若有 timeout，可能超時且無完整影片可播。RX disable 仍只有原始清理命令已送出的證據，未增加獨立狀態讀回。

操作方式見 [FAST_DEMO.md](../../tools/helix_mp4_file_demo/FAST_DEMO.md)。下一筆有資訊價值的實板驗證是由操作者啟動一次 47 塊完整收發，保存每塊結果、完整 CRC／SHA 及 command-to-playback；成功一次仍不代表穩定性驗收。
