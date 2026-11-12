# 實驗與驗證索引

所有相對 results 路徑均位於本子專案；大型產物／machine receipts 不提交 Git。下列 PASS 各自保留其層級，不計新的 RF。

## Host/Synthetic/localhost HTTPS

40/40 PASS

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/HOST_NETWORK_TESTS_007.json`
- SHA-256：`9163fe3f5c6fd6d417c728d7d95a53412365ba06efaff0c7f853003ccc31ff99`
- 大小：251 bytes

## 實際 Chrome＋合成 browser camera／saved RF

PASS；2 camera ingress，1 JPEG onload，RX STALE

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/browser_smoke_002/BROWSER_RECEIPT.json`
- SHA-256：`d9d84b3d9ec38cab619284b694f760196740163bc7e4827b5685a0ef4336cb2a`
- 大小：1077 bytes

## CLI lifecycle

PASS；start/status/stop/resume，無殘留 owned process

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/cli_lifecycle_004/LIFECYCLE_RECEIPT.json`
- SHA-256：`e1eec9ea2fb443b540e89f2e9b203979fd095aa31d3727e250870e28cef379bb`
- 大小：709 bytes

## Fresh persistent decoder

PASS；1 initialization，2 jobs，同一歷史 acquisition

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/persistent_decode_001/DECODE_RECEIPT.json`
- SHA-256：`2612380c84badd494dc3e62e193fe2e0560a1e83bcd9daaaf005759385bc0216`
- 大小：1806 bytes

## Canonical camera prepare

PASS；1 TB，約 23.1 s Host prepare

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/camera_encode_001/PREPARE_RECEIPT.json`
- SHA-256：`521090a0d6896f9fa384314ae9f8bf5721cb5915ef79a8510823bbd2d9a43798`
- 大小：972 bytes

## Persistent canonical encoder

PASS；兩個 frame，首張與 canonical waveform 相同

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/persistent_encode_002/EQUIVALENCE_RECEIPT.json`
- SHA-256：`5794a2588889edec08c454b4514ae73dac297f12a8ebb9f00c95f913f3b8a524`
- 大小：873 bytes

## P3 guard candidate

16/16 SYNTHETIC_CONTROL_TESTS_PASS；不是 RTL／RF

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/finite_guard_001/GUARD_RECEIPT.json`
- SHA-256：`31f61fa6431a91b273197cbf3f57c48799c6b37b3fb391b2107665734a94e7e6`
- 大小：1912 bytes

## 歷史 Host timing

94 chunks 唯讀統計

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/HISTORICAL_HOST_TIMING_001.json`
- SHA-256：`71b25fe915fe078945733e0a5a30f18ef62e1f40d12c07509fb015a2011dcb6c`
- 大小：68769 bytes

## 歷史 evidence pins

6 個描述符，本輪後仍相同

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/HISTORICAL_EVIDENCE_INDEX_001.json`
- SHA-256：`4bc22aa0223f474a3a1cb760c64cbaeed5a4b63b3a73111c3fa7b6bcb129631d`
- 大小：1648 bytes

## 歷史 RF，已消耗／不得重跑

11/11：`results/p3_mp4_30s_conducted_20261111_003/report_001/REPORT.json`、`PLAYBACK_RESULT.json`（repository root）。R1/R2 各 47/47；兩份 121,772-byte MP4 SHA `1929b0f358fbd05362425c64b69316e543b1b7490201462683941558b54ae19b`，後者保存使用者畫面／聲音／至結尾確認。較早 report 的 NOT_RUN 為播放前快照，未覆寫。

11/12 `_004`：`results/isac_single_conducted_ready_20261112_004/CONDUCTED_RESULT_001.json`（repository root）。raw 97,440 B SHA `9a68cc4ff5c632035de25aabfe704262c460070a0e29090fbd4459d2e9100d72`；JPEG 1,798 B SHA `c440320f9b610aa20030bb48ca14a9e4590556e34130b940f7268b5f33f3f1e8`；CB/TB CRC PASS、580 CFR。單張 conducted 不等於 live camera／OTA／Doppler。

11/12 `_001`～`_003` single JPEG 的已消耗／STOP claims 保留原位；特別 `_003` 是 runner mode 造成的 pre-board STOP，不能記為 CRC FAIL。`_004` claim 也已消耗。11/11 原始 STOP campaigns（含 `p3_comparison_20261111_003`）不再補跑。

## 本輪失敗收據（保留，不覆寫）

- `results/replay_smoke_001/SESSION.json`：restricted executor localhost socket PermissionError；STARTUP_FAILED_NO_RF，已在 native Host 測試環境解決。
- `results/cli_lifecycle_001/LIFECYCLE_RECEIPT.json`：啟動早期 status 沒有 mode，已修正並於 `_002` 通過。
- `results/HOST_TESTS_003.json`：checkpoint 故障注入的 temp-root fixture 未隔離 REPO，兩個測試錯誤；修正 fixture 後 `_004` 38/38 通過。
- `results/persistent_encode_001/ENCODE_RECEIPT.json`：明確指定但未被 ingress 接受的 frame 2 不存在；未啟動 MATLAB，改用實際保存的 frame 1／5 後 `_002` 通過。

本輪合計：0 新 RF、0 部署、0 板卡命令、0 新 RF claim。

## 最終 sensing／checkpoint／多 Camera 回歸

31/31 Host/Synthetic PASS；另有前一版 9/9 network PASS。新增 RF counter rollover 拒絕測試。
- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/HOST_TESTS_008.json`
- SHA-256：`7ef6510ff63620ee030b9a0e0781a575456fbcd484cdaa07aa111b45b0678aa2`
- 大小：251 bytes

最後修正：stop 後的持久 status 現為 STOPPED；最終 31 項 core 回歸與 CLI lifecycle `_004` 通過，無殘留 owned process。
