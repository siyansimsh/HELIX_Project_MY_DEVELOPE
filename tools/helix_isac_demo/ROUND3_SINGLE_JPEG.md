# 第三輪：單張 conducted JPEG 的 Host 接點

2026/11/12 更新：下方 `_008` 現場入口已在 board lease 前置條件停止，claim 已消耗並封存。新的 `_009` package、batch 與上機指令見 [第四輪 Board Lease](ROUND4_BOARD_LEASE.md)。

本輪沒有實板發射。固定規格是 exact 4.900 GHz、BW_LOW、SCS 30 kHz、`n_re=145`、QPSK 490/1024、TX7.2x → RX7.2x → Host。使用第一輪 frame 101：JPEG 1,798 bytes、P0 內層 1,878 bytes、單 TB 2,688 bytes，TB SHA-256 `2bcfa391537bee1b2f134e82f058b9224ed7e27ce92463dc543f570f9bd2c3a3`。已知 TX JPEG 只用於解碼完成後的 SHA 比對。

## 現在可執行的 Host 指令

從 `/home/lab609/HELIX_Project_My_Develope` 執行；每次選尚未存在的新結果目錄：

```bash
python3 -m tools.helix_isac_demo.one_shot_smoke \
  --root results/isac_one_shot_own_001 --session-id ISAC_HOST_OWN_001
python3 -m tools.helix_isac_demo.crc_recovery \
  --output results/isac_crc_recovery_own_001
python3 -m tools.helix_isac_demo.burst_wire \
  results/operator_campaigns/HELIX_MP4_QPSK_THREE_CHUNK_PSS_LIVE_001/P3MOV_bf67d7cb66a0_A10_R1/decoded_batch \
  0 1 results/isac_burst_wire_own_001
```

第一個指令自行啟動網頁和常駐 MATLAB、等 READY、發布已保存的合成 RX raw、啟動 Chrome，並要求兩側 acquisition ID/raw SHA 一致、JPEG SHA 通過、580 個 CFR，以及瀏覽器影像 onload。離線網頁會標示「離線合成 RX7.2x grid」及實測 Doppler `N/A`。正式收據：`results/isac_one_shot_20261112_014/RECEIPT.json`，截圖同目錄 `browser.png`。CRC 恢復正式收據：`results/isac_crc_recovery_20261112_005/RECEIPT.json`。N=2 Host wire 收據：`results/isac_burst_wire_host_20261112_003/RECEIPT.json`。

可單獨開啟持續服務，等 worker READY 才發布來源：

```bash
python3 -m tools.helix_isac_demo.one_shot serve \
  --root results/isac_manual_offline_001 --session-id ISAC_MANUAL_001 \
  --mode offline --port 8767
```

在另一終端執行 `python3 -m tools.helix_isac_demo.one_shot offline-ready --root results/isac_manual_offline_001`，然後用瀏覽器開啟 `http://127.0.0.1:8767/`。`offline-ready` 只在 matching web/worker READY 後原子發布 `SOURCE_READY.json`。

## Raw 到兩個畫面的同源關卡

```text
P3 child 完成 + PCAP 收尾 + RUN_RESULT/USAGE/E1/P3 分類
  → 單 chunk parent CHUNK_0_RESULT 綁定 acquisition ID、raw SHA、完成閘
  → 單次 SOURCE_READY 原子發布完整 97,440-byte raw（不能只看檔案存在）
  → 預熱 MATLAB worker 使用同一 raw
       ├─ symbol 2 DMRS：580 個複數 CFR → 右側（Doppler N/A）
       └─ TB/CB CRC → deliver_packet → FrameAssembler → RX JPEG → 左側
```

`one_shot.py::source_ready_conducted` 要求當前 session ID 與 capture root 相符、parent 的 `CHUNK_0_RESULT` 指向相同 RUN_RESULT、P3/E1 gate 與 raw/PCAP/control/usage 全部通過；還要核對 plan 的單 TB SHA 與 waveform SHA 都是 frame 101。它將 raw 原子複製到新 `source_archive` 及 worker receiver，工作資料夾不搜尋「最新」capture。舊 47-chunk MP4 的成功 raw 被這個 gate 拒絕，最後版本負向收據在 `results/isac_one_shot_source_guard_20261112_002/RECEIPT.json`。既有 47-chunk MP4 package 與回歸入口保持原狀。

Host receipt 的 `source_ready_host_ns` 是 service 驗證完成標記的時刻；`decoder_done_host_ns` 與 `web_image_get_host_ns`、`browser_img_onload_host_ns` 是同一 Python Host `monotonic_ns` 時基。最後一個時間是伺服器收到瀏覽器 onload 回報的時刻。單次 raw 沒有可核查的 RF symbol 2 時戳，因此不能算 Doppler Hz 或攝影機到瀏覽器端到端延遲。

## 現場邊界

最後的隔離 one-chunk P3 package 是 `results/isac_p3_frame101_20261112_008/`。已為現場準備但尚未授權 RF 的 campaign 是 `results/isac_single_conducted_ready_20261112_002/`，唯一 slot 的 batch ID 為 `P3ISAC_decea719b9b2_A10_R1`。可先檢查封包和 campaign：

```bash
python3 tools/helix_isac_demo/p3_single.py check --output results/isac_p3_frame101_20261112_008
python3 results/isac_p3_frame101_20261112_008/operator/single_entry.py check \
  --campaign results/isac_single_conducted_ready_20261112_002
```

上述 batch ID 的 conducted 模式 Host 預熱已單獨跑通；最後版本收據 `results/isac_conducted_preheat_20261112_002/PREHEAT_RECEIPT.json` 記錄 READY、無 source marker／raw、0 RF。該測試服務已結束，其 root 不作正式 acquisition 使用。

現場第一終端，先啟動網頁與常駐 MATLAB；瀏覽器開啟 `http://127.0.0.1:8767/`，狀態達 `READY` 後才可執行 acquisition：

```bash
python3 -m tools.helix_isac_demo.one_shot serve \
  --root results/isac_conducted_web_20261112_001 \
  --session-id P3ISAC_decea719b9b2_A10_R1 --mode conducted --port 8767
```

以下兩條只在操作者確認 **真實接線、當前 P3 BOOT/session、10 dB conducted 衰減器、TX 停止後接線、專用網路/UART 與該 session 的 recovery 證據** 後於第二終端執行。`CURRENT_P3_SESSION`、`RECOVERY_EVIDENCE_JSON`、`CURRENT_UART_LOG` 必須換成本次實際資料；`--recovery-method` 只有在 evidence 記錄本次已授權 power cycle 時使用以下值：

此 recovery JSON 的現場欄位至少要有 `session_id`、`boot_sha256`、`operator_confirmed_current_session=true`、`power_cycle_completed=true`、`boot_time_local`；所有值須由實際 P3 session 記錄填入，不能使用本輪 Host 測試資料。

```bash
python3 results/isac_p3_frame101_20261112_008/operator/single_entry.py confirm-board \
  --campaign results/isac_single_conducted_ready_20261112_002 \
  --session CURRENT_P3_SESSION \
  --boot-sha 867e2b05b92118efc8bca96a351a74ff835b2c5ee69c0ad373a0cfb6fec29a28 \
  --tx-pad-db 10 --rx-added-pad-db 0 --total-attenuation-db 10 \
  --conducted --physical-confirmed --tx-stopped --exclusive-board --network-uart-ready \
  --recovery-method authorized-power-cycle --recovery-evidence RECOVERY_EVIDENCE_JSON
python3 results/isac_p3_frame101_20261112_008/operator/single_entry.py receive \
  --campaign results/isac_single_conducted_ready_20261112_002 \
  --session CURRENT_P3_SESSION --uart-log CURRENT_UART_LOG \
  --one-shot-root results/isac_conducted_web_20261112_001 --authorize-rf
```

`confirm-board` 只記錄現場證據，不作 RF；`receive --authorize-rf` 先驗證 matching 網頁及 worker 處於 READY，再消耗一次授權、最多一個 acquisition、兩次 TX reservation（RX-disabled priming + measured），不得重試。P3 child 的 RUN_RESULT、USAGE、PCAP 與 E1/P3 閘，以及 parent 的 CHUNK_0_RESULT 完成後，`receive` 會自動發布本次 `SOURCE_READY`；無須另下一條手動 raw 匯入指令。若 E1/P3/control/transport/身份任何一項失敗，raw 不發布給 worker。單次成功只證明一張 JPEG 是否真正經 RF 到網頁；不計 fps。舊 47-chunk MP4 入口未修改。

本次的 `CHUNK_0_HOST_TIMING.json` 位於 `results/operator_campaigns/HELIX_MP4_QPSK_THREE_CHUNK_PSS_LIVE_001/<batch_id>/`，實際路徑以 `CHUNK_0_RESULT.json.host_timing` descriptor 為準。這個沿用 P3 任務名稱的目錄由單 chunk binding 明確區分。收據記錄程序啟動、PCAP 就緒、runner 退出、PCAP 收尾、分類完成及 raw SHA 核對的 Host monotonic 觀測。網頁 `RECEIPT.json` 記錄 raw 就緒驗證、解碼完成、HTTP GET 與瀏覽器 onload 回報的 Host monotonic 時間。這些都是 Host 觀測，不代表 RF symbol 時戳。

N=2 尚無可信的 RF symbol 2 間隔、slot 缺口或 sync/NCO epoch。Host N=2 wire 測試僅證明兩份不同 saved raw 的 194,880-byte 接續、跨 datagram 邊界與缺包拒絕；下一個實板 N=2 閘需額外觀測 RX FFT symbol 2 的共同 RF sample counter 或已驗證固定 slot 間距，以及 slot/drop 和 sync/NCO epoch。
