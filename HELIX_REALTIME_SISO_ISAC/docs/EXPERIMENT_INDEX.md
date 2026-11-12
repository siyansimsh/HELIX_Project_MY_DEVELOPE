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


## 2026-11-13 native session / recovery 單元

### Native source/side-effect audit

SOURCE_AUDITED_NOT_RUNTIME_ATTESTATION

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/NATIVE_SIDE_EFFECT_AUDIT_001.json`
- SHA-256：`f10c6fb0094bfc44f7ad240ccb8e8472d21cc125bbe7bc4c26d822bcbe05db92`
- 大小：3521 bytes

### Native loopback session

10/10 PASS; real Host UDP, synthetic peer/grid, no RF

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/native_session_tests_006/NATIVE_SESSION_TESTS.json`
- SHA-256：`3070f1a7cd385f2f685c50527b9c07161476497c5d7b2dc972c3ecc14ec501eb`
- 大小：7011 bytes

### Final native build

PASS; literal loopback only

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/native_build_005/BUILD_RECEIPT.json`
- SHA-256：`5e45f6130f13ca127fc1636c0962cd19fd485ca4baa9ebdf1601d04d2589e8e3`
- 大小：4897 bytes

### Guard generator regression

16/16 SYNTHETIC_CONTROL_PASS

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/finite_guard_002/GUARD_RECEIPT.json`
- SHA-256：`51d4568c75492012544528e230ff0a0e42cef7e17dfb467c21ef3b52421d773e`
- 大小：1912 bytes

### Namespace-aware Host/network regression

47/47 PASS

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/HOST_NETWORK_TESTS_011.json`
- SHA-256：`f127a2649b9e343d26879047c3be5b2115fcd7b7936cceda65ccddd6943b5d47`
- 大小：251 bytes

### New process identity CLI lifecycle

PASS

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/cli_lifecycle_005/LIFECYCLE_RECEIPT.json`
- SHA-256：`ce6dee14da9d3aeae5b639d8a2ed4dc624e450bcb801fbf93e394a8f0e607cb8`
- 大小：709 bytes

### MATLAB decoder terminal witness

PASS; one new Host replay job, no new RF

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/persistent_decode_002/DECODE_RECEIPT.json`
- SHA-256：`adf1ede5f4e9d35c6a9eca1979c0401933bafcf80162bf83f3b093a34104d740`
- 大小：1306 bytes

### MATLAB encoder terminal witness

PASS; one Host-only synthetic Camera job

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/persistent_encode_003/ENCODE_RECEIPT.json`
- SHA-256：`5ed82ececd5af3748a12a03f298014811df485e5945bf6213d939cd5ab82de8e`
- 大小：1517 bytes

### Cross-namespace process termination audit

PASS; 40 owned registry records terminal

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/CROSS_NAMESPACE_TERMINAL_CHECK_001.json`
- SHA-256：`d718b6a14830e1b92cb01962c77229bafc3810d9760eed4d8bbc5110085cba8d`
- 大小：993 bytes

### Startup rejection before LAN bind

PASS; missing HTTPS rejected before sockets; child exit pinned

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/startup_rejection_001/STARTUP_REJECTION_RECEIPT.json`
- SHA-256：`5703b0203801571633a99575063ac9aea77c93dd6a36b7cf9c8ac87e73e3f00e`
- 大小：654 bytes

### Native 整合的失敗收據亦保留

- `native_session_tests_001`：0 TX，per-status fsync 使原 25 ms gate 判 LATE，未放寬 gate；改為判定後、下一個動作前 durable flush。
- `native_session_tests_002`：emulator 使用前一個完整 TX 作 RX，逐 byte 驗證拒絕；已修正 control/data socket 跨 plane 的 TX reservation 綁定。
- `native_session_tests_003`：前五情境通過，停止請求的 fsync 阻塞 emulator control thread；改為非收據的停止 marker，證據保存仍保留 durability。
- `_004` 8/8 通過；`_005` 加入 session 前／priming 後停止的 10/10 通過；`_006` 再驗證 namespace-aware terminal receipts 的 10/10 通過。

以上均是新的 Host test roots，不是 completed RF campaign 重跑。新 RF／實板命令／部署仍各 0。

### Actual native operator stop

PASS：CLI stop 透過 admission lock／STOP_REQUEST 結束 native batch，只啟動 success 情境，沒有下一情境或殘留 owned process。

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/native_operator_stop_driver_001/OPERATOR_STOP_RECEIPT.json`
- SHA-256：`28a0ae4ae312b814712216e5617fbb68e9b87fcde07be6248bdf654050659539`
- 大小：693 bytes
