# 單張 conducted JPEG：_003 STOP 與 _004 新入口

## 2026/11/12 實板結果

`_004` 已獲單次授權並執行完成；以下準備指令是本次歷史操作紀錄，**不可再執行**。[_004 結果總收據](../../results/isac_single_conducted_ready_20261112_004/CONDUCTED_RESULT_001.json) 驗證：`P3ISAC_0ff74e442ffe_A10_R1_C0` 的 RX7.2x raw 為 97,440 bytes／12 datagrams，SHA-256 `9a68cc4ff5c632035de25aabfe704262c460070a0e29090fbd4459d2e9100d72`；P3 與 E1 完成 gate 通過。常駐 MATLAB worker 從同一 raw 解出 CB CRC `[0,0,0]`、TB CRC PASS，交付 1,798-byte frame 101 JPEG，SHA-256 `c440320f9b610aa20030bb48ca14a9e4590556e34130b940f7268b5f33f3f1e8`，與已知 TX JPEG 相同。瀏覽器已取得影像並回報 `img.onload`。同一 acquisition ID／raw SHA 的 symbol 2 有 580 個複數 DMRS CFR。右側畫面是這筆 CFR 的幅度與相位，RF pilot 時戳及 Doppler Hz 仍為 `N/A`。[_004 瀏覽器畫面](../../results/isac_single_conducted_ready_20261112_004/BROWSER_RX_JPEG_AND_CFR.png) 已保存。

本次圖像內容是原有 frame 101 的小型 `HOST SYNTHETIC` JPEG fixture；「實測」指它的 bytes 經本次 4.900 GHz conducted TX／RX、raw grid 與 Host 解碼後得到。此單張結果不代表攝影機即時視訊或風扇 Doppler 已完成。

2026/11/12 的 `_003` batch `P3ISAC_8f0d9b4ebb8d_A10_R1` 已消耗單次 `RECEIVE_CLAIM.json`，結果是 `STOP_FAILED_NO_RETRY`。`live_launcher.log` 的第一個失敗是 `stdbuf` 無法執行 `_009/operator/acquisition_001/build/mp4_runner`（`Permission denied`，native exit 126）。原 runner mode `0775`，封裝 copy 後變成 `0664`。其後的 `run_chunk.py` exit 42 和 `ISAC_ACQUISITION_STOP: 42` 是衍生結果。[_003 forensic receipt](../../results/isac_single_conducted_ready_20261112_003/STOP_FORENSIC_001.json) 記錄 0 筆板卡命令、0 次 `triggerTX`／`triggerRX`、0 筆 PCAP datagram；沒有 raw、CRC、RX JPEG 或 CFR。舊 `_009` 和 `_003` 不再使用。

`p3_single.py::prepare_parent` 現在以 `shutil.copymode` 保留 runner 執行權限，`check_package` 和 `single_entry.py::check` 均在 claim 前拒絕不可執行的封裝。新 `_010` operator runner mode 是 `0775`，SHA-256 是 `50c60927f8dedc5e66f88755577d42c2884f313b5658c9f5e6c7f4c83356d97b`。Host-only 權限回歸 4/4 PASS，Board Lease 回歸 9/9 PASS；inactive authorization 仍在網路和板卡操作前被拒絕。這些檢查不代表 RF 已通過。

新封裝是 `results/isac_p3_frame101_20261112_010/`，新 campaign 是 `results/isac_single_conducted_ready_20261112_004/`，固定 batch 是 `P3ISAC_0ff74e442ffe_A10_R1`。frame 101 JPEG 為 1,798 bytes，SHA-256 `c440320f9b610aa20030bb48ca14a9e4590556e34130b940f7268b5f33f3f1e8`。10 dB conducted、exact 4.900 GHz、BW_LOW、SCS 30 kHz、`n_re=145`、QPSK 490/1024，以及 P3 priming／measured／output-complete／fault gate 均沿用。[_004 Host-only readiness](../../results/isac_single_conducted_ready_20261112_004/HOST_ONLY_READINESS_002.json) 記錄 `_004` SESSION、recovery 證據與仍未消耗的 claim。

另一次單次 RF 授權成立後，從專案根目錄啟動網頁與常駐 MATLAB worker：

```bash
python3 -m tools.helix_isac_demo.one_shot serve \
  --root results/isac_conducted_web_20261112_003 \
  --session-id P3ISAC_0ff74e442ffe_A10_R1 \
  --mode conducted --port 8767
```

等 `http://127.0.0.1:8767/` 顯示 `READY`，在可輸入 sudo 密碼的**原生 lab609 終端**執行一次：

```bash
cd /home/lab609/HELIX_Project_My_Develope
bash results/isac_single_conducted_ready_20261112_004/RUN_ONCE_NATIVE.sh
```

腳本先檢查 runner 可執行、campaign SESSION、網頁及 MATLAB READY、唯一 ZCU208 UART screen 和未使用的 claim，然後才進入 `_010 receive`。sudo 密碼只在原生終端輸入。若停止，保留 `_004` 收據，不再執行同一腳本。成功時應以同一次 raw 的 acquisition ID/SHA 核對 CB/TB CRC、RX JPEG SHA、網頁顯示和 symbol 2 的 580 個複數 CFR；實測 Doppler 仍為 `N/A`。
