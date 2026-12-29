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

## 2026-11-13 finite capture → decode → display 單元

範圍：已保存的真實 localhost UDP／synthetic peer capture；新鮮 MATLAB Host 解碼與受控 Chrome 顯示。沒有實板 RF、runtime acquisition 或實體手機驗收。

| 證據 | 路徑（results/） | 結果 | SHA-256 | bytes |
|---|---|---|---|---|
| Native capture input config-bound | `native_capture_input_002.json` | PINNED_INPUT; 2 synthetic captures | `37a961459def45d30fa04fc3a8025c73a773fb590782116e97a176557a7286cf` | 7434 |
| Fresh native decode | `native_decode_002/DECODE_RECEIPT.json` | PASS; 2 CRC/TB jobs, 2 frames, one MATLAB process | `94324e4fbd6eaac550c96cc77a1093901aebbd6356f36e7427ddce83e4edb9e7` | 2191 |
| Exact-batch desktop display | `NATIVE_DISPLAY_TRACE_002.json` | PASS; 2/2 completed frames | `14cb6f9eaac2ccd22ec421808f9eb275b38772f0f7be8f1080a51c792c13ef30` | 2767 |
| Exact-batch 390px display | `NATIVE_MOBILE_DISPLAY_TRACE_001.json` | PASS; 2/2, viewport only | `8e04df64981b75750b487099a557cf2a93c09e1f853cc8c8fc6b56ff5a58e591` | 2774 |
| Shared-engine saved RF regression | `persistent_decode_003/DECODE_RECEIPT.json` | PASS; 2 CRC jobs, 1 historical acquisition, 1 complete frame | `b499ac54c9aed8993578a9501612960e2c34451002aaac778fa009600015ac8f` | 2200 |
| Saved RF exact-batch display | `SAVED_DISPLAY_TRACE_001.json` | PASS; 1/1 frame | `0e9a7a9c6b842262ea35d4917ca9d2bcc8a439fdfba9b0754f65ff6090cec4d5` | 2059 |
| Synthetic CLI lifecycle | `native_cli_lifecycle_001/LIFECYCLE_RECEIPT.json` | PASS; start/status/stop/resume-check | `32a541580c7d7e6a3df986f0e97fc2f267287242c6849c8d872b405117c702eb` | 1031 |
| Final Host/network regression | `HOST_NETWORK_TESTS_017.json` | PASS; 70/70 | `a62bd25d70cb39318529178006b5247789e6583f77e82b7c71bb58d1b5dafdfc` | 251 |
| Historical/source-process audit | `CAPTURE_STREAM_FINAL_AUDIT_001.json` | PASS; 6 historical descriptors unchanged, 44 registry records terminal | `485d3bce1f31f8982d3bdf8a92f8920581a28fb3d318c5a3fffe076299ca7697` | 9679 |
| Mixed-root aggregate correction | `NATIVE_CAPTURE_DECODE_BROWSER_CORRECTION_001.json` | SUPERSEDED_MIXED_DECODE_ROOTS; original preserved | `e6ae123715dd69393e4e5b5127d4acfd78f3018304747e0ffabb9e52b59ffdc3` | 724 |

`NATIVE_CAPTURE_DECODE_BROWSER_001.json` 原 PASS 總索引混用了不同 decode roots，已被上列 correction 明確撤換，不能再作為同批次證據。個別 decode／browser 原始收據均保留。其正確配對由 `NATIVE_DISPLAY_TRACE_001.json` 重驗，最新桌面／窄螢幕配對是上列 `_002`／`MOBILE_001`。

固定歷史 claims 未重跑；同 raw 的不同 decode jobs 不增加 acquisition。所有 decoder source、worker／public PHY identity 與 terminal witness 以各 decode root 實際保存收據為準；後續來源 gate 強化由 70 項回歸覆蓋。詳見 [CAPTURE_STREAM_CONTRACT.md](CAPTURE_STREAM_CONTRACT.md)。

## 2026-11-13 多 TB native capture／fresh decode／display 單元

範圍：程式生成的 synthetic JPEG，真實 localhost UDP sockets／synthetic peer；沒有實板／RF／實體手機，沒有改 shared production source 或舊收據。

| 證據 | 路徑（results/） | 結果 | SHA-256 | bytes |
|---|---|---|---|---|
| Synthetic JPEG fixture | `multitb_camera_001/FIXTURE_RECEIPT.json` | PASS; 2 generated JPEGs, 3 TB each | `f9335747968a4c3b2b7de90df26d8cf81bc0f00d8809bc17fee796298be321e8` | 2260 |
| Persistent canonical encoder | `multitb_encode_001/ENCODE_RECEIPT.json` | PASS; 2 frame jobs / 6 TBs, accepted_count=2 | `e5b620cd199291cd1f0c82e157037767dabf5d56eae93d4790f71e52fe4f7c34` | 3550 |
| Native loopback suite | `multitb_native_001/NATIVE_SESSION_TESTS.json` | PASS; 10/10 scenarios, success 7 TX / 6 RX | `a2da1362e1971db326cdcab53fa3d7e352a3257de973be9e55efede84814ed41` | 6918 |
| Explicit six-grid input | `multitb_capture_input_001.json` | PINNED_INPUT; indexes 0,1,2 / 0,1,2 | `ff0cc5719d740fc588f24ae2324c711e8f71dbc67598c00ae0580c89998bc82b` | 15537 |
| Fresh persistent decoder | `multitb_decode_001/DECODE_RECEIPT.json` | PASS; 6/6 CRC/TB, 2 JPEGs, accepted_count=6 | `dc5dd47d0ca67e84e035cf36b325a3744af0dce89e2165daff31e6683cac1826` | 4192 |
| Exact-batch desktop display | `MULTITB_DISPLAY_TRACE_001.json` | PASS; 2 frames, 3 source fragments each | `aba42475cd54831d739e060ea0dfafcd6d42fa661f732d393ac177fc08736263` | 4632 |
| Exact-batch 390px display | `MULTITB_MOBILE_DISPLAY_TRACE_001.json` | PASS; 2 frames, viewport only | `164df801563af67d5bcbe1fd27714c6a1809ba58893e6232c426485ecb885814` | 4639 |
| Final Host/network regression | `HOST_NETWORK_TESTS_018.json` | PASS; 80/80 | `bea6e00f4f7186eed24fb6fb7ef5e9e25fc9f23c296cd8d5752281561297f18f` | 251 |
| Historical/process audit | `MULTITB_FINAL_AUDIT_001.json` | PASS; 6 historical descriptors unchanged, 56 terminal registry records | `5796ac400112afc49707ee1895bd1f1227c4be7068be6e4d7aacc0346b7b1d3f` | 11921 |

Native binary 仍是 `native_build_005/isac_native_loopback`，BUILD_RECEIPT SHA `5e45f6130f13ca127fc1636c0962cd19fd485ca4baa9ebdf1601d04d2589e8e3`；沒有 rebuild/reflash 或放寬25ms P3 gate。Native suite 使用完整的6個waveforms，成功時一次初始化／1 priming＋6 measured，停止／fault情境不重試。

新 source 為 `communication/encoded.py`，沿用 canonical frame/TB parser，沒有複製 encoder 或 DSP。舊單 TB capture manifests 逐欄仍可讀。

桌面／窄螢幕的兩張 JPEG SHA：`e01b0cb8c2004df8be410aac268403874ef13291544a2863fd9b56d1a44516a8`、`3f2c9d343311e531ca9937188e56f9c53339308521a9f745817d0eb138a0081c`。每張各3個raw/TB來源；6個CRC均在各自新fresh job通過。

離線負向以實際 decoded TBs 不送 frame1 的中間片段：frame1不交付、frame2完成，frame gap為2/3 fragments superseded；不是RF CRC failure。Out-of-order delivery亦保持原始chunk attribution。

仍是 capture 全部保存後才啟動 decode／browser。不能據此宣告 runtime streaming、live fps、RF coherence 或實測RD。下一單元接 runtime submit／acquisition-decode overlap與bounded backpressure。

## 2026-11-13 decoder READY／publish／collect／backpressure 單元

範圍：預先綁定已保存raw的新鮮MATLAB解碼，無新acquisition、native overlap、RF或部署。共用MATLAB／DSP沒有修改。

| 證據 | 路徑（results/） | 結果 | SHA-256 | bytes |
|---|---|---|---|---|
| Incremental MATLAB submission | `decoder_session_001/SESSION_TEST_RECEIPT.json` | PASS; 6 submitted/validated, window 2 | `a2912c3f39b360c2c682333d21ad4fcb5f567deb544295a3a5d8016fecb7f69c` | 1351 |
| Same-batch Chrome display | `DECODER_SESSION_DISPLAY_TRACE_001.json` | PASS; 2 JPEGs, 3 fragments each | `cce5ce01c62f3add5d65c3f3bd05707df16fb9cf60ed1ccdefd3ae418365acfa` | 4667 |
| Stop after READY | `decoder_session_stop_ready_001/SESSION_TEST_RECEIPT.json` | PASS; 0 submitted, 6 unsubmitted | `bca4336fa1da2e8d0b13bc1cfb65c914caee3b4011fdf3583e0ce43f7d9d53b8` | 1376 |
| Stop with pending job | `decoder_session_stop_pending_001/SESSION_TEST_RECEIPT.json` | PASS; 2 submitted, 1 validated, 1 unconsumed, 4 unsubmitted | `a9abc2e308ded08caf05cdd57c39f183295e4b5f1315aa42230f5d7c9dabb141` | 1656 |
| Actual CLI operator stop | `decoder_session_operator_stop_001/SESSION_TEST_RECEIPT.json` | PASS; owned MATLAB stopped and terminal witnessed | `849695a205337b637bf96d58cf9bd9c38c2cfc85a70cb0f8ae9c2fdf97d85de5` | 1664 |
| Saved RF serial-wrapper regression | `persistent_decode_004/DECODE_RECEIPT.json` | PASS; 2 CRC jobs, 1 historical acquisition, 1 JPEG | `fa5741b97cebabce8b609e1bf2575d13b5df7e06f35318e4000e469acd06f652` | 2603 |
| Final Host/network regression | `HOST_NETWORK_TESTS_020.json` | PASS; 90/90 | `fdd9a44902d2f775ecb4406c68edc123a5af62c6bcc0a850642eacf347646cf5` | 251 |
| Source/process/history audit | `DECODER_SESSION_FINAL_AUDIT_001.json` | PASS; 61 terminal registry records, 6 unchanged historical identities | `a9e47008e7e8e15c283511f3a81402f9a65e024f15f726f35651c9d7f256ccce` | 5894 |

成功時真正READY前沒有job raw／JOB發佈；來源raw本來已保存並預先驗證，不能改稱acquisition已同時運行。controller events以Host monotonic保存發布／消費，full source／terminal identity由各root收據及執行source archive保留。

合作式停止的原MATLAB WORKER_EXIT維持STOP_FAILED／AbortRequested；controller另分類STOPPED_BY_REQUEST。Pending停止時worker實際attempt_count=2、accepted_count=1，沒有把第二筆未消費或四筆未提交算成CRC fail。新的worker failure優先保留邏輯另有故障注入測試；舊執行版本以EXECUTED_CONTROLLER.py保存。

詳細API、限制與下一步見 [DECODER_SESSION.md](DECODER_SESSION.md)。接續loopback stream plan／逐grid binding與有界credits，尚未啟動新的native／RF實驗。

## 2026-11-13 static stream plan／native credits／有限overlap單元

範圍：新的localhost UDP／synthetic peer acquisition與真實MATLAB交錯處理。TX list預編碼固定，沒有continuous RF或實體Camera資格。

| 證據 | 路徑（results/） | 結果 | SHA-256 | bytes |
|---|---|---|---|---|
| Credit-capable native build | `stream_native_build_001/BUILD_RECEIPT.json` | PASS; archived compiled main, loopback only | `7788c8732482399a5261d3974dd9504ef2e6bcfa2d46ae57bbacc3019b23ab92` | 5287 |
| Native baseline regression | `stream_native_regression_001/NATIVE_SESSION_TESTS.json` | PASS; 10/10 | `b7745f19686978b72734fcf30a63ae21644b2aae051de44b75a1c015a23284fa` | 7082 |
| Credit negative boundaries | `native_credit_tests_001/CREDIT_TESTS.json` | PASS; 4/4; no third measured TX | `a8c268802d792996735f43e4ac6f4092b45ab25735a07fd0d77ecbc518bc999e` | 4571 |
| New native / MATLAB overlap | `stream_overlap_001/OVERLAP_RECEIPT.json` | PASS; first JPEG before Grid4/5; 6 CRC/TB, 2 frames | `58f771de6572505f96613240fba3d03e0c25c4cdcc40b8d9fb7d66d93d4e1218` | 1573 |
| Dual-actor CLI stop | `stream_overlap_stop_001/OVERLAP_RECEIPT.json` | STOPPED_BY_REQUEST; 4 raw, 3 validated jobs, no Grid4/5 | `1f08bb95529de52fb0fb36616e0c054035b7f046070d7268e5834f2724a3f47f` | 1602 |
| Same-batch Chrome display | `STREAM_OVERLAP_DISPLAY_TRACE_001.json` | PASS; after stream completion, 2 frames / 3 fragments each | `e0ae80a8445d9e67c462a8fb1c5f6686dbb112ad312b7ece298e768b0aa18488` | 4663 |
| Final Host/network regression | `HOST_NETWORK_TESTS_022.json` | PASS; 103/103 | `27f4cd1c0ba58bde0b7de99bc9e9fb5a2eb53d9342c2fc4ee89c519155f887de` | 252 |
| Source / process / history audit | `STREAM_OVERLAP_FINAL_AUDIT_001.json` | PASS; 79 registry records terminal, 6 historical identities unchanged | `24ac771c796df3f6166bda545408b5edfacff3f4721f005405c92eeb30788196` | 3562 |

正常run在MATLAB READY時六個native raw均不存在，第一張JPEG完成時native identity仍running、Grid4/5尚未產生；之後的CREDIT2與MEASURED4為因果順序證據，未用跨clock timestamp相減。最終native一次init、1priming＋6measured、7TX／6RX／4credits，MATLAB accepted_count=6。

Stopped run的MATLAB attempt_count=3、accepted_count=3；native捕獲4raw但controller只提交3jobs，另3decoder jobs未提交。不能把未提交jobs全當未開始native RX或CRC failures。原始MATLAB STOP_FAILED／AbortRequested保留；兩個owned process都有terminal witness。

新native source已封存於build root的session_main.cpp；binary SHA e6ebb3189459b14a7257a99c37bc6e123f45150bb4be78d847d5ee755ed8c2a8。Python執行driver與binding adapter版本依各root archives及SOURCE_IDENTITY核對；後加mode gate前的binding adapter以hash吻合重建保存。

完整契約見 [STREAM_OVERLAP.md](STREAM_OVERLAP.md)。下一步接capture期間的Dashboard，renderer不可回壓acquisition；目前Chrome proof仍於整批完成後執行。所有新RF／部署／實板命令各0。

## 2026-11-13 capture期間的非阻塞Dashboard／實際時間Chrome單元

範圍：預編碼的4張合成TX、12個新localhost UDP／synthetic peer grids，真實MATLAB與實際時間Chrome。不是實體Camera、dynamic TX、continuous RF或實測RD。

| 證據 | 路徑（results/） | 結果 | SHA-256 | bytes |
|---|---|---|---|---|
| Four synthetic JPEG fixture | `dashboard_camera_001/FIXTURE_RECEIPT.json` | PASS; 4 frames, 3 TB each | `6385c606eecfd6581b233b4216f605091c49e4093425b3cb4c5a43601ca46e9c` | 3186 |
| Canonical encoder | `dashboard_encode_001/ENCODE_RECEIPT.json` | PASS; 4 frame jobs / 12 TB, one process | `128acaabdd0ddd44250b4f8e7c691012ef64993a11ffe2b261d01ebeffab9158` | 6545 |
| New acquisition / decode / dashboard | `live_dashboard_001/OVERLAP_RECEIPT.json` | PASS; 12 CRC / 4 JPEG, 13 TX / 12 RX / 10 credits | `b9704be82ec5433a7ef3c4282b9227938fb3b5b325eca0ba0d295e36c2ee5450` | 2823 |
| Actual first onload witness | `live_dashboard_001/FIRST_BROWSER_ONLOAD_BEFORE_FINAL_CAPTURE.json` | frame1; native running, Grid4..11 absent | `4e81d7e3266ac45590bf501a38bd8eb01a7dd516547e7395a8b23f96e9a34985` | 1030 |
| Exact-batch real-time display trace | `LIVE_DASHBOARD_DISPLAY_TRACE_001.json` | PASS; 12 CRC / 4 onloads; 6 later Camera events | `1eede017b8b14693730688944925aaa0ce5fe21fa71b2ec1dfe7adde5ce610ed` | 8867 |
| Actual Chrome receipt | `live_dashboard_001/chrome/BROWSER_RECEIPT.json` | PASS; 4 onloads, 28 independent Camera uploads, STALE | `0932fb2894106a89a5b467495d251c104e7f917e0939e55f937e02bb618e0ff3` | 3985 |
| Executed runtime source archive | `live_dashboard_001/SOURCE_ARCHIVE.json` | PINNED; 8 runtime sources; pre-fix originals preserved | `96ce763bbecb4751ae384ef76fb314de6c6697d49c083742f9632001a1529cb3` | 4510 |
| Executed HTTP source archive | `live_dashboard_001/HTTP_SOURCE_ARCHIVE.json` | PINNED; original server before disconnect fix | `081f5970c9ed3b1c4bbcc41ec92048877c2d162497df95693001887d3ce5c467` | 521 |
| Stalled renderer | `stalled_dashboard_001/STALLED_RENDERER_PROOF.json` | PASS; 12 jobs complete while held, communication drops=9 | `40a5260a9472019be46cbb3053e04c97b6ca88c2370787aadb9ae89b76838b6a` | 248 |
| Three-actor CLI stop | `live_dashboard_stop_001/OVERLAP_RECEIPT.json` | STOPPED_BY_REQUEST; native / MATLAB / Chrome terminal | `0429ee576fc7fcc2c3a83f23206ec7859dc7828d56cdca0a954b4b6c959ed22a` | 2850 |
| Standby CLI stop / disconnect regression | `chrome_realtime_probe_003/PROBE_RECEIPT.json` | PASS; BrowserStopped after cooperative exit | `d0c9354f1797b6e8c4b84a2d00ab67d9f865271e550a81140ae440705e80cc68` | 280 |
| Final Chrome command wrapper probe | `chrome_realtime_probe_004/PROBE_RECEIPT.json` | PASS; pair / evaluate / screenshot / clean exit | `04869bc2a899a8da05b95b71dc72c54ec5566e1c81f1a17c86628d900fa1f0d6` | 335 |
| Final Host/network regression | `HOST_NETWORK_TESTS_025.json` | PASS; 116/116 | `47fc763f8c332801e747c1d2f535755641ea2cd7b2bbe95c4ae4d745a52df69f` | 252 |
| Final history / process audit | `LIVE_DASHBOARD_FINAL_AUDIT_001.json` | PASS; 92 terminal records, 6 historical descriptors unchanged | `234c38e8c8f3d4153f814afaf96c5411ae8ae468d08f2f17660194d2308aa6c4` | 2419 |

第一張onload時native仍running且Grid4..11未存在；只宣稱第一張早於最後capture。四張全數顯示另經相同decode root、CRC/TB/raw、每張3片來源、MATLAB accepted_count=12及terminal identity核對。原頁面polling沒有改，virtual time／controlled frame feeder／browser credit control均false；onload observer不控制acquisition。

獨立canvas Camera ingress共28次，最後RX frame之後仍有6次，接收影格轉STALE；這些upload沒有進TX，不以preview持續更新宣稱RX video持續。held-renderer負向在renderer仍未釋放時已完成12筆native／decode，communication queue capacity=2、drop=9；不是raw loss。

三actor停止run有4 raw captured、3 jobs submitted／validated／accepted、9 decoder jobs未提交；Grid4..11與第二張JPEG不存在。原始worker ABORT分類與controller STOPPED_BY_REQUEST分開；未提交不是CRC failure。所有actors有matching terminal witness且HTTP thread結束。

原截圖的waterfall caption「Host replay 更新順序」已在現行HTML改成「Host 資料事件順序」，原截圖／收據／source archive保留，probe004核對現行文字。probe002曾觀察HTTP client退出導致二次BrokenPipe；server修正為斷線後不重送response，mock與後續standby／normal Chrome probes通過。

本輪沿用binary `e6ebb3189459b14a7257a99c37bc6e123f45150bb4be78d847d5ee755ed8c2a8`，沒有native rebuild／shared MATLAB／RTL／BOOT修改。新RF／部署／板卡命令各0。完整契約與下一個runtime Camera audit見 [REALTIME_DASHBOARD.md](REALTIME_DASHBOARD.md)。以上結果不追溯升級前一節整批完成後的browser proof。

## 2026-11-13 runtime Camera admission／dynamic native／完整來源單元

範圍：所有owners READY後才開始的實際Chrome合成canvas HTTP upload，經canonical encoder、逐TB immutable TX ledger、新localhost UDP acquisition、新鮮MATLAB CRC／P0／JPEG與browser。不是實體Camera、production HTTPS coordinator、無限串流或RF。

| 證據 | 路徑（results/） | 結果 | SHA-256 | bytes |
|---|---|---|---|---|
| Runtime-capable native build | `runtime_native_build_001/BUILD_RECEIPT.json` | PASS; CREDIT_WINDOW_V1 / DYNAMIC_TX_JOBS_V1 | `15c1e470689be8b5e1e7d8fc73ce717f77edd02c368593240bed9ef9ee2e431f` | 5326 |
| Original native regression | `runtime_native_regression_001/NATIVE_SESSION_TESTS.json` | PASS; 10/10 | `910b93e5f3b08e5154af3462fff018894e6d3beb84a35bdab4e301d1644469d6` | 7099 |
| Runtime native admission boundaries | `runtime_native_boundaries_001/RUNTIME_NATIVE_TESTS.json` | PASS; 9/9, fault cases priming only / 0 measured | `1d0f496c093fc275e472a7bae60599bc106c8f230ad53fe4a9d39e8b7845f421` | 9854 |
| Actual encoder protocol / V1 regression | `runtime_encoder_protocol_001/RUNTIME_ENCODER_TESTS.json` | PASS; 3/3; early-END / empty-END / legacy6 waveform SHAs | `3c1db16f638270918f743ba53473fe41cf554d5bb80e47a4914f619f6a72e161` | 2818 |
| Single-TB runtime pipeline | `runtime_camera_001/RUNTIME_RECEIPT.json` | pipeline PASS; 6 CRC / 6 JPEG / 5 onloads; see display accounting below | `620696bc72dbd50dc945e51bf154231a232af3d988ac11739b45caca363125e1` | 2130 |
| Single-TB runtime source/display trace | `RUNTIME_CAMERA_DISPLAY_TRACE_001.json` | PASS_WITH_DISPLAY_SKIPS; frame16 has no onload report | `3bb67c02439464f956b7746239997e357ecb9da67172fa6c6c25cca08bfe675a` | 11035 |
| Runtime multi-TB pipeline | `runtime_camera_multitb_001/RUNTIME_RECEIPT.json` | PASS; 3 runtime frames / 9 grids / 9 CRC / 3 onloads | `81c7d973080ba354681e9d2e6bc14faf7f1bbad8be6758c228c2032a04488a94` | 2349 |
| Multi-TB final native capture | `runtime_camera_multitb_001/CAPTURE_INPUT.json` | PINNED; actual admission / encoder / native / peer reconciliation | `49d9ba5d1599ec203a3de5e1f608a72e4de1a5d11acf136bd12a673c5f5f3995` | 24919 |
| Multi-TB runtime source/display trace | `RUNTIME_CAMERA_MULTITB_DISPLAY_TRACE_001.json` | PASS; every ingress payload / 3 fragments per displayed frame | `9c34e29b4e0fe97947402d7451c9ebe04beba119eec29ac173932706ca0c3fe2` | 10884 |
| Multi-TB strict all-display trace | `RUNTIME_CAMERA_MULTITB_ALL_DISPLAY_TRACE_001.json` | PASS; original strict verifier also accepts all3 | `5e0bd879ce0baed214963c1a9a4cd1d10d5dc1a6f049928ccecbe771b8c202f9` | 7282 |
| Executed multi-TB source archive | `runtime_camera_multitb_001/SOURCE_ARCHIVE.json` | PINNED; executed subproject sources, not current checkout inference | `252866a4523f5a623f46e6c103281ac89ec62097a9560c8be303ea6507f44426` | 42464 |
| Generated canonical-DSP IPC overlay | `runtime_camera_multitb_001/decoder/worker_overlay/OVERLAY_RECEIPT.json` | PASS; canonical DSP body byte-identical | `77bfca04508c536139c7cbd770c4245116c3f16e68d76f29b1346a637560c3a3` | 1206 |
| Four-actor actual CLI stop | `runtime_camera_stop_001/RUNTIME_RECEIPT.json` | STOPPED_BY_REQUEST; 2 raw / 2 submitted / 1 validated / 1 unconsumed | `e2b0059120bdbe92a6f7e4de7adf093b57eade627ddef8ecef3cac17d4419ccc` | 2346 |
| Idle four-actor actual CLI stop | `runtime_camera_idle_stop_001/RUNTIME_RECEIPT.json` | STOPPED_BY_REQUEST; 0 Camera / encode / decode / measured TX | `744ef63b890996df6316465d6aab38be28a88d02cc32826d6fcb72f5496468bf` | 1229 |
| Controlled controller failure | `runtime_camera_fault_001/RUNTIME_RECEIPT.json` | EXPECTED FAILED; original controller diagnostic retained; all actors terminal | `d2128359f2c7cee7a699fac7c24b19c7633a5f928f4cf63010cd8106569d2db4` | 1262 |
| Controller-fault native cleanup | `runtime_camera_fault_001/success/native_run/NATIVE_RECEIPT.json` | STOPPED_BY_REQUEST; first_error and cleanup_error empty | `a01aa78b677ff617b1f2ec50099b25ef12f07cdc66567b41d4a994553b2aa975` | 411 |
| Single-TB Host metrics | `RUNTIME_CAMERA_HOST_METRICS_001.json` | 6 frames / 8275 JPEG bytes / 25.282716197s; not RF metrics | `908d274b402c08267fba698624685358acf0bf4c40322c0eac8c7f5904a7bcf0` | 3693 |
| Multi-TB Host metrics | `RUNTIME_CAMERA_MULTITB_HOST_METRICS_001.json` | 3 frames / 19980 JPEG bytes / 30.479402461s; not RF metrics | `f7708fe55ea990633915ac91a86900e59110a5d451ceae6fea88a6a5cbe92f86` | 3668 |
| Full Host/network regression | `HOST_NETWORK_TESTS_026.json` | PASS; 134/134 | `59706f16abc6b139256efceb03c2f3d09cea8de85f00d8dd85ced6ba25443fa5` | 252 |
| Final source / history / process audit | `RUNTIME_CAMERA_FINAL_AUDIT_001.json` | PASS; 134 terminal records, 80 unchanged shared source hashes, history6 unchanged | `f9f04eee586e914665a7f66135b375cd6c28be012889821f018ce73fa47df4e9` | 22808 |

單TB run的6／5顯示分母由原嚴格verifier拒絕，原pipeline／browser收據均保留。runtime verifier另列frame16無onload，未將其當CRC failure或raw loss，確切原因未直接觀測。多TB run的3／3則同時通過runtime來源驗證與原strict all-frame verifier；不修改原網頁polling、沒有virtual time或browser credit pacing。

native runtime9個邊界情境使用已保存encoder jobs，CRC未評估；只有兩筆正常early-END情境有measured TX／RX，其餘均只有priming。controller fault是刻意注入，driver FAILED與native正常cleanup分開，不能宣稱整個故障run為live PASS。四actor stop的未admission容量10與已提交未消費1分開，不將容量算CRC分母。

新binary SHA `84176d9ff8fb3c009ab8afe83f021376d706af01cfa1b7b040572ab8169dd663`。共用MATLAB／lib／include／RTL未改，generated decoder overlay的原DSP本文逐byte相同；執行source archives保留當時版本，不以最後checkout替代。六個歷史descriptors與原已消耗claims未重跑，新RF／部署／板卡命令各0。

完整契約、Host metrics分母、限制與production coordinator下一步見 [RUNTIME_CAMERA_TX.md](RUNTIME_CAMERA_TX.md)。

## 2026-11-13 共用RuntimeCoordinator／CLI／HTTPS service單元

範圍：有限Host service、正式HTTPS getUserMedia／capture／upload UI的Chrome假裝置、實際localhost native／MATLAB與同批次來源；不是實體手機、RF或無限串流。listener綁0.0.0.0，測試client只連本機127.0.0.1及Host自身192.168.50.227，沒有系統／裝置trust安裝。

| 證據 | 路徑（results/） | 結果 | SHA-256 | bytes |
|---|---|---|---|---|
| Empty service normal END | `coordinator_empty_001/RUNTIME_RECEIPT.json` | COMPLETE_NO_INPUTS; priming1 / measured0 | `8f3ed91a3d2af0d24337181e9b82d0cf5ce57abb7a654db6eeced23b0faef01f` | 1130 |
| Empty decoder proof | `coordinator_empty_001/decoder/DECODE_RECEIPT.json` | COMPLETE_NO_INPUTS; 0 accepted / 0 CRC evaluation | `2bd314fa79b42aea9f6e9128aa32f068dd63d5fc9b1b57216b527db74aa67fbc` | 1415 |
| Actual HTTPS/getUserMedia UI QA | `coordinator_https_001/SERVICE_QA_RECEIPT.json` | PASS; 6 CRC / 6 JPEG / 6 onloads | `ed50599266d34b4d44f3a7acecc9f9ab1d1fd51b0f2886a8efe31f8f533ef720` | 404 |
| HTTPS role / CA / SAN / TLS bounds | `coordinator_https_001/HTTPS_ACCESS_TESTS.json` | PASS; 11/11; own Host LAN address, no physical client | `d96bea9b2ae81783d60e7afd757c6a485bbaf4abc511b390e16fe1fd396c01de` | 1790 |
| Synthetic getUserMedia device | `coordinator_https_001/GETUSERMEDIA_DEVICE.json` | fake_device_0; 160x90 / 2fps / secure context | `af858309fa4123f4ff0ddb3eaa32a4cc5af44bc27c739149830a1e0781b0be7e` | 570 |
| Exact service source/display trace | `coordinator_https_001/SERVICE_DISPLAY_TRACE.json` | PASS; 6/6, first onload before last capture | `64dd8b2fc5bed2d4df3d204160cc61d8bf68f2f997f43ba3f94604f2fe213f22` | 12050 |
| Actual HTTPS Chrome receipt | `coordinator_https_001/chrome/BROWSER_RECEIPT.json` | PASS; SPKI-scoped QA trust / no virtual time / no RX feeder | `62d4fd16d2ce470ea7cc43e5e53c07026f944a37e0ca80945d659d8498e74a78` | 5488 |
| Executed service source archive | `coordinator_https_001/SOURCE_ARCHIVE.json` | PINNED; actual run sources before later fixes | `439731c454a775401b6835e72c542ea3cae3f2d7b9c78f3a23b7fcfd0433a154` | 46073 |
| Monitoring operational snapshot | `coordinator_https_001/STATUS_MONITORING.json` | MONITORING; finite inputs sealed, preview remains independent | `e5effbba841596323911c9087566fd724c099e44389c68f1d641377e772a0592` | 2329 |
| HTTP control accepted | `coordinator_https_001/HTTP_STOP_ACCEPTED.json` | STOP_REQUESTED; local control role only | `f3cac53b743c1af8051ce3229807a0d90a546a5f38d6dac6bcc415d8d66b7bdd` | 33 |
| Confirmed service stop | `coordinator_https_001/OPERATOR_STOP.json` | STOPPED; origin supervisor witness published | `ec0fdebc203b439fdac05c79ae8abd5961e1b642919bd4ec1870d2025c73bc94` | 264 |
| Startup pause / fresh resume lifecycle | `coordinator_lifecycle_001/LIFECYCLE_RECEIPT.json` | PASS; no Camera / encode / RX jobs | `e7e5e4fb80575c59b862839fd1015ad32bac157947adbab78aceba0c0386e221` | 245 |
| Paused checkpoint recovery | `coordinator_lifecycle_001/RESUME_CHECK_PAUSED.json` | CONSISTENT / PAUSED / owned0 | `adf25fb2bee876bad36c455d8d9b4f4688e9dd2b47e7b68d40f1c1ca5a68785a` | 500 |
| Refactored multi-TB QA trace | `COORDINATOR_MULTITB_DISPLAY_TRACE_001.json` | PASS; one shared coordinator, 9 CRC / 3 JPEG / 3 onloads | `52661e67a8b3fd90249aec9dd0fca4d40f84848159bd71912b9a8b9985ca1971` | 10925 |
| Controlled shared-controller fault | `coordinator_fault_001/RUNTIME_RECEIPT.json` | EXPECTED FAILED; original fault retained, all children terminal | `7108aa2d75aaf0f7c8e0f469c250f58085051751fab5b29a1eb9cbc4f686c9b1` | 1172 |
| Fault native cleanup | `coordinator_fault_001/success/native_run/NATIVE_RECEIPT.json` | STOPPED_BY_REQUEST; first_error / cleanup_error empty | `a01aa78b677ff617b1f2ec50099b25ef12f07cdc66567b41d4a994553b2aa975` | 411 |
| Finite HTTPS Host metrics | `COORDINATOR_HTTPS_HOST_METRICS_001.json` | 7251 JPEG bytes / 6 frames / 35.729517353s; no RF rate claim | `62efda4bfe1b4fbcbc4ce030106c197cbef0404204fbda90cd58a8646e28e85d` | 3725 |
| Full Host/network regression | `HOST_NETWORK_TESTS_029.json` | PASS; 148/148 | `7734a3158d6959159f4259ac7481aa5d5349f0f7eb10f9cdbfc815c4fd16aa51` | 252 |
| Final source/history/process audit | `COORDINATOR_FINAL_AUDIT_001.json` | PASS; registry152 terminal, supervisor4 / child18 witnesses, shared80 / history6 unchanged | `96f1773d0639c438ecb4bc83d97f7e77e4e41fd3642d8288dfaca727d70ac5b3` | 30951 |

HTTPS run的wire IDs為1,10,18,23,33,39，6張均由當次Camera payload編碼後經raw／CRC／P0重組，最後RX後另16次保存的Camera ingress。accepted76 = consumed6 + replaced-before-TX68 + pending2；輸入sealed後沒有增加native TX。Browser leaf SPKI allowlist限新QA profile，Python SSL另驗CA／SAN／served leaf及未信任CA拒絕，不能把這些結果當作手機trust已驗收。

148項回歸含stop發生於preflight期間時拒絕supervisor Popen、1024筆有界onload ledger不被256筆一般event ring擠出、兩個HTTP response強制交錯仍綁自身client event，以及合法大JPEG整張budget拒絕／0 staging。正常空END不產生REPLAY_MANIFEST，0 CRC evaluation不等於CRC failure。Controlled fault的FAILED是指定controller故障；native正常停止、peer RX disabled與worker ABORT狀態分別保留。

Detached supervisor由origin PID missing/reused witness確認，OS returncode可能N/A，不捏造0；child wait/poll exit code另有實際witness。registry152是當前registry rows，另外逐一核對四個獨立service roots的supervisor及本輪18個child witnesses，不把它當成152個本輪新程序。六組source archives保留當時版本；共用MATLAB／lib／include未改，synthetic peer原文逐byte相同，沒有native rebuild或RF／部署／板卡命令。

原runtime_camera_001的6 decoded／5 onload與frame16 UNKNOWN保持原判讀；新service 6／6不追溯證明舊根因已修復。完整生命週期、metrics分母與操作見 [RUNTIME_SERVICE.md](RUNTIME_SERVICE.md)／[runbook](../runbooks/RUNTIME_HOST_SERVICE.md)。


## 2026-11-13 Host timing／nonblocking encoder drain
各run為不同動態假鏡頭資料，保留分母與中間較慢結果；不把單次差值當穩態增益。沒有新RF、部署、板卡命令、native rebuild、共用DSP修改或trust安裝。詳見HOST_PERFORMANCE.md。

### 保存基線stage profile，DMRS缺測明列
- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/COORDINATOR_STAGE_PROFILE_BASELINE_001.json`
- SHA-256：`4714392c7d7b3a3c0bcd3f2879435265d70f6eb647cdca07d9c54c7c69c3720d`
- 大小：17550 bytes

### 新計時run，6 CRC／6 frame／6 onload
- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/COORDINATOR_STAGE_PROFILE_INSTRUMENTED_001.json`
- SHA-256：`ab16e5122db284473a18385a6849387ca5b8e8edb881287e75132ada7e817ba6`
- 大小：41410 bytes

### 完整stage與DMRS／fsync profile
- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/COORDINATOR_STAGE_PROFILE_DRAIN_001.json`
- SHA-256：`04f3a85e6891a9afe93218c08f9c5ac5f30e9690d2b56f08c6d8fb6b06f9f2b0`
- 大小：41849 bytes

### Host comparison與同clock drain交錯
- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/COORDINATOR_DRAIN_ANALYSIS_001.json`
- SHA-256：`4bd2fe5ba5f459ff7507b5491f669a5f624d6926ef173bda6be7906642befa23`
- 大小：15006 bytes

### 6 frame／7461 JPEG bytes／34.775026512s
- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/COORDINATOR_DRAIN_HOST_METRICS_001.json`
- SHA-256：`6987d2fb400bf5275d2cdfca00c696215fa9f04d018a2a44dbaca27aea6033ac`
- 大小：3745 bytes

### 新HTTPS假鏡頭6 CRC／6 onload
- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/coordinator_drain_https_001/SERVICE_QA_RECEIPT.json`
- SHA-256：`ed50599266d34b4d44f3a7acecc9f9ab1d1fd51b0f2886a8efe31f8f533ef720`
- 大小：404 bytes

### 新HTTPS角色／CA／SAN／TLS 11 checks
- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/coordinator_drain_https_001/HTTPS_ACCESS_TESTS.json`
- SHA-256：`ca61185850d78ca364c4889803b78f00699d0c799b9dd3a456a4fe9d72cb2160`
- 大小：1790 bytes

### 新多TB9 CRC／3 frame／3 onload
- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/COORDINATOR_DRAIN_MULTITB_DISPLAY_001.json`
- SHA-256：`154e85c57b3e11489f9654cffb2c9eca94ef00d720c0eb47067e10df4cc8310f`
- 大小：10964 bytes

### STOPPED_BY_REQUEST，1 CRC成功，不是CRC failure
- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/coordinator_drain_stop_001/RUNTIME_RECEIPT.json`
- SHA-256：`35ab3e88387eff733b3f576b5ea02f24f6705527c64f3cf32b7aa27f846e7cdb`
- 大小：1159 bytes

### 封存後encoder仍running的停止前觀察
- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/coordinator_drain_stop_001/STOP_OBSERVATION.json`
- SHA-256：`d2636f2b82c07dbb1e2efaa72211cf7d9b89a971b4047b35b19a360916274158`
- 大小：369 bytes

### 正常空END，0 CRC evaluation／priming1
- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/coordinator_drain_empty_001/EMPTY_END_TEST.json`
- SHA-256：`f060a20a1d1e0b10be72f3bdc193efd944c815df9c30d0f0796d7176eb717468`
- 大小：1222 bytes

### 157/157 Host/network PASS
- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/HOST_NETWORK_TESTS_030.json`
- SHA-256：`beebd6e3d6fc2915aacab6f87a2e05511fc6cddc8b5ad5e95facaa05c2a4a4bb`
- 大小：252 bytes

### 171 registry terminal／3 supervisor＋19 child witnesses／5 archives
- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/COORDINATOR_DRAIN_FINAL_AUDIT_001.json`
- SHA-256：`2f2d12307507990a701bb265007b84ef2a7416534504d0a284a54c632b5e5a7e`
- 大小：51155 bytes


## 2026-11-13 bounded durable payload／IPC單元
只計Host／synthetic／保存資料回歸；程序exit注入不是拔電驗證。新產品barrier補足MATLAB fclose／movefile缺少明確fsync的邊界；舊成果不追溯升級。新RF／部署／板卡命令、native rebuild、共用DSP修改及trust安裝均0。詳見DURABLE_IPC.md。

### 四個Host process-crash boundaries與五組saved-byte寫檔比較

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/durable_payload_tests_001/PAYLOAD_TEST_RECEIPT.json`
- SHA-256：`935af45df11b7760ddd1f5d7b2a6ae9dcc89a3a646907e7de75386406ceecbb3`
- 大小：13452 bytes

### 新HTTPS6 CRC／6 frame／6onload，含產品barrier

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/durable_https_001/SERVICE_QA_RECEIPT.json`
- SHA-256：`ed50599266d34b4d44f3a7acecc9f9ab1d1fd51b0f2886a8efe31f8f533ef720`
- 大小：404 bytes

### 11項本機CA／SAN／角色／Origin／Host／TLS checks

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/durable_https_001/HTTPS_ACCESS_TESTS.json`
- SHA-256：`5b18e27d401a466b60e1a486a47e1703eddc4284e61df1f13b2a35cebd2f8eb7`
- 大小：1790 bytes

### serial與parallel payload timings分開

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/DURABLE_STAGE_PROFILE_001.json`
- SHA-256：`e6fc9eea27c0eedb9f32e25419cbafb8ee0324fd55054ee71538be8971b43a70`
- 大小：43127 bytes

### 170 atomic＋26 payload batches／62產品同步，非穩態增益

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/DURABLE_STAGE_ANALYSIS_001.json`
- SHA-256：`8ca4225714e45212198e1eabd9fa3175899f2083cd471dd2c435f39898b730d0`
- 大小：11641 bytes

### 7725 JPEG bytes／6 frame／27.158116245s Host window

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/DURABLE_HOST_METRICS_001.json`
- SHA-256：`ab07c9e552588ee33186c26aaf85d9a679c2e9d5b9cf87f5a1c75c89b6779834`
- 大小：3699 bytes

### 新多TB9 CRC／3 frame／3onload

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/DURABLE_MULTITB_DISPLAY_001.json`
- SHA-256：`9188698dd923e449012453de9d5c30cb78e01090e8b8de090a50629c0b9613ac`
- 大小：10834 bytes

### STOPPED_BY_REQUEST，1已驗證CRC／四child terminal

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/durable_stop_001/RUNTIME_RECEIPT.json`
- SHA-256：`033613714f6c78b39114ef66d2971abb2d06f1ec5b568296e10bf134a6136570`
- 大小：1139 bytes

### 正常空END，0 CRC evaluation／priming1

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/durable_empty_001/EMPTY_END_TEST.json`
- SHA-256：`11d1d39f2d6728fe9eb98d6316a1520403a0b98bbfb83420b0236f03448384e5`
- 大小：1175 bytes

### 新Saved RF Host decode2 CRC jobs／1 historical acquisition／1 JPEG

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/durable_saved_decode_001/DECODE_RECEIPT.json`
- SHA-256：`e6eb1b45e61cb1fab989a5ed149ad9713e03438db04f5e79589cfac123029aa2`
- 大小：2677 bytes

### 170/170 Host/network PASS

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/HOST_NETWORK_TESTS_031.json`
- SHA-256：`696ab29da2ae1ebde0b418cb9a8b3a58677aa8b38b77ae0d8586b4ca001db141`
- 大小：252 bytes

### 191 registry terminal；2 supervisor＋20 child；4 runtime archives及fault／Saved來源綁定

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/DURABLE_FINAL_AUDIT_001.json`
- SHA-256：`d449bf91aa5ab965aaea74cb927a707900fdbac8a1035dc7a7cd0ae483651ae6`
- 大小：50712 bytes


## 2026-11-13 rolling Host decoder／counter contract單元
單MATLAB process動態處理Saved RF jobs，不是新的acquisition或continuous RF。retired products明示不可用，72-job processing rate缺完整Host window為METHOD_NOT_COVERED。原native／RTL／BOOT／RF gates未動。

### Rolling MATLAB兩job握手

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/rolling_decoder_smoke_001/ROLLING_TEST_RECEIPT.json`
- SHA-256：`a58bec2f8776901604a83cd1e1ce413e87c7d14a900d4497c8ae0121c958525b`
- 大小：2707 bytes

### 單process72 CRC／ACK／CONSUMED；兩slot退休70／摘要64

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/rolling_decoder_72_001/ROLLING_TEST_RECEIPT.json`
- SHA-256：`9ed22fffd2e49026699c9c9b80ce3667aef9af7c12e07c2dd29980edf776bc51`
- 大小：53976 bytes

### 四-slot window16 jobs／退休12

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/rolling_four_slots_001/ROLLING_TEST_RECEIPT.json`
- SHA-256：`6e0b20a9e01bb67b1442bc7c91404e4ee4639dbbfdacc82fdbf031f78f9d3a7a`
- 大小：14233 bytes

### 實際CLI READY stop，0submitted

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/rolling_stop_ready_001/ROLLING_TEST_RECEIPT.json`
- SHA-256：`bec5430a86c1c402afece11174731b5952fa296f4ee901d5e60aabada9273bc6`
- 大小：1188 bytes

### 實際CLI pending stop，2submitted／1verified／1unconsumed

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/rolling_stop_pending_001/ROLLING_TEST_RECEIPT.json`
- SHA-256：`eb4ecd383e6aa3614941033b044f94ad4a5f5fb9dea719209187e4f8234a7dbd`
- 大小：2060 bytes

### 預期controller FAILED，陌生檔與slot payload保留

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/rolling_unowned_001/ROLLING_TEST_RECEIPT.json`
- SHA-256：`0dc8cc8482e68b0bf92dc638c93d3239409e5b7c49c311ac87d4b8d5a378a755`
- 大小：2895 bytes

### 正常空END，0 decode／CRC／frame

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/rolling_empty_001/ROLLING_TEST_RECEIPT.json`
- SHA-256：`8c520461315aaf2e0b4f53529be82447ccdcfc10e72925b2993e2b387d7f981f`
- 大小：1168 bytes

### 共用hooks原finite入口回歸，2jobs／1historical acquisition

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/rolling_finite_regression_001/DECODE_RECEIPT.json`
- SHA-256：`3e05333173b10846a0133c9d94867f913ed11b084b8a105d23d535bbab11c194`
- 大小：2690 bytes

### reference source推導counter alias，非runtime觀察、不放寬guard

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/CONTINUOUS_COUNTER_AUDIT_001.json`
- SHA-256：`be966bc6692d7552ff6565bd17b5c16af52e5b6cd2145034c672c17d317afdd5`
- 大小：3280 bytes

### 184/184 Host/network PASS

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/HOST_NETWORK_TESTS_032.json`
- SHA-256：`02439e160c104489a3fdf6202c7735ba0be701341b80b1db945d10eafd18dfc8`
- 大小：252 bytes

### 199 registry terminal／8 child witnesses／7 source archives／8 retained products再核對

- 路徑：`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ROLLING_DECODER_FINAL_AUDIT_001.json`
- SHA-256：`21244aa2c0298e592570b046400fea1136292d3e0aca4e5e2fd9de535d0072be`
- 大小：49686 bytes

## 2026-11-13 rolling decoder接新Runtime Camera／synthetic UDP單元

所有資料均為Host／localhost synthetic，沒有新RF、native rebuild、部署或板卡命令。原12 TB閘未改。

| 證據 | results相對路徑 | SHA-256 | bytes |
|---|---|---|---|
| Rolling新Camera多TB，同批次display，9 CRC／3 frame／3 onload | `rolling_runtime_multitb_001/RUNTIME_DISPLAY_TRACE.json` | `8890e0c54edaf1521abbb1a1e324fe0222b11859833a3a25d59ebdccf63984e3` | 11027 |
| Rolling多TB compact proof，退休7 generations | `rolling_runtime_multitb_001/decoder/COMPACT_INDEX.json` | `129a81dacd90a60c22fc9e5b49b223ad3ef4851c51a846d988bf964526652f63` | 6738 |
| Rolling HTTPS getUserMedia假鏡頭，6 CRC／6 frame／6 onload | `rolling_runtime_https_001/SERVICE_QA_RECEIPT.json` | `ed50599266d34b4d44f3a7acecc9f9ab1d1fd51b0f2886a8efe31f8f533ef720` | 404 |
| Rolling HTTPS compact proof，退休4 generations | `rolling_runtime_https_001/decoder/COMPACT_INDEX.json` | `71f1e5fdf5dd61e49e216425f6017f43dc744d00398c1f84e1026abf8f597188` | 5015 |
| Retirement-aware stage profile | `rolling_runtime_https_001/HOST_PROFILE.json` | `4aa2c45499cfbf4807b2fe86e996c74ea757314ec786daec933c4fab3058c810` | 46752 |
| 有限Host timing／7575 received JPEG bytes／6 frames／36.826598741s | `rolling_runtime_https_001/HOST_METRICS.json` | `5322f23b1af5bb05d181f754569b2dc5b3c4f3ecadb5ce4ab574b65e91700889` | 3733 |
| 正常空END，0 CRC evaluation／priming1 | `rolling_runtime_empty_001/EMPTY_QA_RECEIPT.json` | `ccb55948444c025560f0876c31df285fd32c03a7878ea36c127c620cbf3eaa54` | 187 |
| 首張後stop；encoder／native已退出，非running-stop證據 | `rolling_runtime_stop_001/RUNTIME_RECEIPT.json` | `91f676a902a58d7d0f967cd9b462a695e42e964036a5d7282060477dfbeac74b` | 1184 |
| Running owners實際CLI stop，2 submitted／1 CRC／1 unconsumed | `rolling_runtime_stop_pending_001/RUNTIME_RECEIPT.json` | `db2ca1f6b7807ae247271e6e436c6d469c6ed1e10451aa54479d266143f4656f` | 1201 |
| 明確finite mode多TB回歸，9 CRC／3 frame／3 onload | `rolling_runtime_finite_001/RUNTIME_RECEIPT.json` | `d7d1ecc0748e7ff2f716affc67a0836094ceff18d0a9669e91be3b6d40728afe` | 2302 |
| 199／199 Host／network tests | `HOST_NETWORK_TESTS_033.json` | `e2c371d13826505c72adb41d4df20dc24b87b24d431967343638023472d8bf50` | 252 |
| Rolling runtime最終來源／程序／歷史identity稽核 | `ROLLING_RUNTIME_FINAL_AUDIT_001.json` | `0236805f3ea78955ac4098a94cc266c219cc4c5c22f8a3e5ce3742c272aa3b74` | 57689 |

Saved rolling仍是單一歷史acquisition重解碼；新runtime嚴格綁每筆admission／transaction／grid／raw。原始IPC只封存不改路徑，重播產品明示rebase，channel MAT只在hot slot保留。compact每筆≤512KiB／整批≤6MiB；不宣稱長期無界archive或power-loss recovery。

Pending stop的兩個MATLAB owner原始return code 1／STOP_FAILED／AbortRequested保留，對應合作式停止；未消費一筆不計CRC FAIL。空END沒有REPLAY_MANIFEST。原stop_001在encoder／native已退出後發生，與stop_pending_001的running-stop證據分開。

最終222 registry rows均terminal，25 matching process witnesses、6 source archives、80 shared hashes與6歷史descriptors通過。第一個多TBrun的runtime_evidence validator與最終版有差異；執行版本封存原位，最終reader重新驗證舊批次，沒有追溯更換來源。完整限制與操作見[ROLLING_DECODER](ROLLING_DECODER.md)。

## 2026-11-13 ISQ1 TX sequence／reset epoch隔離候選

沒有新RF、BOOT／native rebuild、實板命令或metadata address map；仍維持native12 TB／25ms閘。

| 證據 | results相對路徑 | SHA-256 | bytes |
|---|---|---|---|
| Reference clock／reset／counter來源稽核 | `SEQUENCE_ABI_SOURCE_AUDIT_001.json` | `3791e2817e0f8890cb6d00edf181ca9b7970394b3c91cdf0b8fd5c30d9a49791` | 2023 |
| 初版XSim17情境，保留output初始值warning | `sequence_abi_xsim_001/SEQUENCE_ABI_RECEIPT.json` | `f8da0003229de666479d76c6ce5f10d1bc053b2a06a454ba07d83b6d06dfc608` | 22221 |
| Explicit initial／cold-state版XSim18情境 | `sequence_abi_xsim_002/SEQUENCE_ABI_RECEIPT.json` | `2d7d6687707316f9039ab432975e3370acbec300fe5c438881a9f5e570c98eb8` | 22266 |
| 現版XSim18情境／20 monitor frames／3 sealed kernels | `sequence_abi_xsim_003/SEQUENCE_ABI_RECEIPT.json` | `2547005084ab24ea26e5a2bee0c680bb364a7490a8efd5723269e7ffddbbe46d` | 31417 |
| Live PID startup-stop，未證明simulation time前進 | `sequence_abi_stop_001/STOP_QA_RECEIPT.json` | `85066fe2d46d8ca25caee7bf98901a7b905e971b5225cc85461acc437d4759d4` | 1261 |
| 第一個完整monitor frame後且PID live的CLI stop | `sequence_abi_stop_002/STOP_QA_RECEIPT.json` | `158ba4eb20437d1c1bac44297e312ed686733b8a6f7e2edc8955aed15cedf847` | 1290 |
| 當前sealed版本第一個monitor frame後CLI stop | `sequence_abi_stop_003/STOP_QA_RECEIPT.json` | `fb96183081c0c939c076c1aae73ebcaba3caa9c992f3875765ab2b8ccf9fcb16` | 1290 |
| 219／219 Host與localhost network回歸 | `HOST_NETWORK_TESTS_036.json` | `49abd6c3ea1acb165a168a51f87f1ebad929e35119171196b7c014cdb4cb1a9c` | 252 |
| Sequence最終source／kernel／terminal／historical稽核 | `SEQUENCE_ABI_FINAL_AUDIT_002.json` | `d01b7a81abf17db3f83db4ccf309dd4c0907fa48afd4eeac4b62c28f842031bf` | 67113 |

現版20個P3 monitor握手frames跑原15,472 CP words／123,776 output beats及tail；第16筆原nibbles回0，wide sequence仍為16。這不含CP／OFDM／FIFO I/Q資料。32-bit carry／64-bit exhaustion為明示constructed seeds，不是數十億個實際TX。

001 startup-stop只證明PID live；002／003 stop有首個完整frame bank及PID still-live witness。003另綁工具launcher／binary、compile inputs及三個生成kernel的執行前後SHA；未封存所有dynamic libraries。舊範圍不追溯升級。

219/219回歸通過；264 registry rows均terminal、42 matching witnesses、6 source archives、80 shared hashes、6歷史descriptors及原native binary核對。完整wire layout、event predicates、clock/reset假設及未完成項見[SEQUENCE_ABI.md](SEQUENCE_ABI.md)。

## 2026-11-13 ISQ1 C++ reader／guard候選

重用保存的31個XSim banks，沒有重跑XSim／RF，無實際register transport或新native live binary；原12TB／25ms gates保持。

| 證據 | results相對路徑 | SHA-256 | bytes |
|---|---|---|---|
| 初版63 compiled cases | `isq1_cpp_001/NATIVE_SEQUENCE_RECEIPT.json` | `ec3cfd89c138ea8a85074fcd988d7688c5aa8a6e429ccf8d6af552bd706a1136` | 5080 |
| 重入／receive強化68 cases | `isq1_cpp_002/NATIVE_SEQUENCE_RECEIPT.json` | `9473b3637ae721d6e95834a8cdea01659062cef89e9256108fb1a6bd92ac4258` | 5080 |
| Bounded status／deadline版71 cases | `isq1_cpp_003/NATIVE_SEQUENCE_RECEIPT.json` | `588ee4ec5ca02e7335da2cd2e38da15f6958663fb10bdf123987d3ec54530bca` | 5080 |
| 現版74 cases／cookie起點／UBSan | `isq1_cpp_004/NATIVE_SEQUENCE_RECEIPT.json` | `616ac83f0664bca704ffc03bca898661bdb481530d9ad61aaeec5d556306318b` | 5080 |
| 現版31-bank C++／Python核對與23份candidate pins | `isq1_cpp_004/CROSS_LANGUAGE.json` | `1b6618ad19399d83966afd065e315a9be8c1946be5d5ccba5607f4857fae68ed` | 6170 |
| 63／68版live C++ standby stop | `isq1_cpp_stop_001/STOP_QA_RECEIPT.json` | `9bcb337db7ffab56aa81317a004f4429ed528cbe172974d6f59a0c4654a6797b` | 1246 |
| 71版live C++ standby stop | `isq1_cpp_stop_002/STOP_QA_RECEIPT.json` | `1de0d4e325fae8c39a87b2cec4ebdb4f37cb96255be4ddfdbdb562cf8291c01d` | 1246 |
| 現版live C++ standby stop | `isq1_cpp_stop_003/STOP_QA_RECEIPT.json` | `e8aed2656f9b298d567e3674109d6a207d2ad82d1e6af4a9ebaa68f125a7db22` | 1246 |
| 前版230 Host／network tests | `HOST_NETWORK_TESTS_037.json` | `34b39bfd382a16269ccae486c51ce57f43fccc348835d52cf4bdc97246d56fcf` | 252 |
| 前版C++ identity稽核 | `ISQ1_CPP_FINAL_AUDIT_001.json` | `7109b8f82b7aa082b298ddbd86aaba045803df271c351357ec57c19319a5dd8d` | 46350 |
| 現版231 Host／network tests | `HOST_NETWORK_TESTS_038.json` | `3b119db8dbab82a807348c64577f04dafe682a52621c4cc72947020ad5a107ae` | 252 |
| 現版C++ identity稽核 | `ISQ1_CPP_FINAL_AUDIT_002.json` | `a1f7ed0b4540c0b8690da616f1a7fabfd6de7cfc9e52a5f9931fe1bec0f21617` | 50832 |

現版74個compiled callback-model cases，包含32個word逐一read失敗、fallible command／release、共享deadline、clock／resource bounds、fault／persist priority、reentry與明確cookie起點。23 requests／22 releases／23個實際file及directory fsync candidates／20 committed保存monitor snapshots；最後valid-hole fault未release或增加完成。

RTL cookie不隨TX soft reset歸零，reader可由受治理的last_request_cookie起點開始；不能靠Host時間猜起點，不恢復舊TX prefix或自動reset／rearm。實際frontend提供該證據的路徑仍未合格。

CLI stop實測為live C++ standby；mid-word stop是deterministic callback case。Synthetic persist hook旗標與23份真實fsync檔案分開。001／002／003結果不追溯升級為74 cases。

現版231/231 Host/network PASS；278 registry rows均terminal、14 matching child witnesses、7 source archives、191 source hashes、80 shared hashes與6歷史descriptors核對。register frontend／RX metadata／CDC／timing及power-loss資格仍未完成，詳見[SEQUENCE_NATIVE.md](SEQUENCE_NATIVE.md)。

## 2026-11-13 ISQ1 symbolic register frontend／adapter

隔離AXI4-Lite slave／instance CDC提供retained-cookie frozen context；尚無實板base map或SDK transport。原native binary／12TB／25ms gates維持。規格與證據範圍見[REGISTER_FRONTEND.md](REGISTER_FRONTEND.md)。

| 證據 | results相對路徑 | SHA-256 | bytes |
|---|---|---|---|
| 初版RTL 13情境／5 exports | `isq_register_rtl_001/REGISTER_RTL_RECEIPT.json` | `a4a6c69c826941f9fe36b0ad20b438b907f4ed41189b2ac1f53c333056ae6f1d` | 15003 |
| 現版RTL 14情境／6 exports | `isq_register_rtl_002/REGISTER_RTL_RECEIPT.json` | `b1950327c462ff9e841c96e72d5c5384bccc620f0f54270a63752276dc10b806` | 15317 |
| 初版C++ compile FAILED／returncode1 | `isq_register_cpp_001/REGISTER_CPP_RECEIPT.json` | `364c8b229061b432c480d719b5285d79f476cda6c1fc68da590166f7a3fa63fd` | 2914 |
| 前版C++ 40 cases | `isq_register_cpp_002/REGISTER_CPP_RECEIPT.json` | `19071ed67be8b63009eed57750535748def6179a46e3370aac59a0af7d2ce797` | 5109 |
| 前版C++ 48 cases | `isq_register_cpp_003/REGISTER_CPP_RECEIPT.json` | `11c7ebf17c4dfbeb7517166643dd09770386dca6b082a5a24d336ed5ad7454f4` | 5109 |
| 現版C++ 51 cases／UBSan | `isq_register_cpp_004/REGISTER_CPP_RECEIPT.json` | `681730abee260854d2889040b1cc0843f0e130f6074dd75b6077f1aeeacc5c31` | 5109 |
| 16-word context與3個raw banks跨語言核對 | `isq_register_cpp_004/CROSS_LANGUAGE.json` | `575e0b4569eef0c3857880dcd1087419c298a255f51dc84e08d54cdcbfd05c88` | 1990 |
| 受限sandbox回歸：11個socket PermissionError | `HOST_NETWORK_TESTS_039.json` | `6584fe04e706a1d9615b7eecd8597c92f6c6312a4c1bfd87cd9534a19513a729` | 1062 |
| 前版239 Host／network PASS | `HOST_NETWORK_TESTS_040.json` | `c72e4aee3b25d47571b414dcfabe3cb46aa1e98d0338517f96117f5e5c077490` | 252 |
| 現版239 Host／network PASS | `HOST_NETWORK_TESTS_041.json` | `c72e4aee3b25d47571b414dcfabe3cb46aa1e98d0338517f96117f5e5c077490` | 252 |
| 前版register identity audit | `ISQ_REGISTER_FINAL_AUDIT_001.json` | `03f6861ea0cd55ff6828be94f7eded7b3d36579f8055ad665bfe3137b606aa82` | 49270 |
| 現版register identity audit | `ISQ_REGISTER_FINAL_AUDIT_002.json` | `a1921f4e3f2adc785f1b1285fcabea079388c18dfb016fc68e3c197784bea847` | 52330 |

RTL002共14情境、6個exports；CPP004為51 compiled cases，使用保存的原始context與new_epoch／armed／frame banks。scalar與transport batch均驗證，但不是AXI burst或實體transport。完整backend fault優先於late reply；Reader／backend masks分開，新request staging前清掉舊trace。沒有新增CRC或RF frame。

CPP001的strict-warning編譯失敗原位保留；CPP002的40、003的48 cases不升級成51。Sandbox039的11 errors均為socket PermissionError，完整log在validation002並由audit002 pin；040／041於允許localhost sockets的context各239/239 PASS，不覆寫失敗收據。

最終audit002核對291 registry rows均terminal、13 matching child witnesses、6組source archives、201目前source hashes、80 shared hashes及6歷史descriptors；原Reader／core／snapshot port／reference／guard／native binary未變。工具與kernel／執行版本差異留存。尚缺實體map／transport、合併durable adapter trace、RX metadata、完整CDC／routed timing與RF資格；本單元未新增CLI stop測量。

## 2026-11-13 RX source audit／RXM1 pure Host候選

新格式與來源邊界見[RX_METADATA.md](RX_METADATA.md)。未改共用SDK／RTL／firmware或原native binary，沒有RTL producer、實板wire／RF time／phase資格。

| 證據 | results相對路徑 | SHA-256 | bytes |
|---|---|---|---|
| 14份RX source與anchors稽核 | `rx_metadata_source_001/RX_SOURCE_AUDIT.json` | `f221755309304d355ef87551bcd392ffa1f8ce31423dcb33c391716b4f39f6ce` | 27729 |
| Archived-source RXM1 QA | `rxm1_host_001/RXM1_RECEIPT.json` | `063cf6b5c86dfbc33f2639e23495b177d3397853cb861a0789b7d842984ba545` | 3318 |
| 26個pure Host unit cases | `rxm1_host_001/UNIT_TESTS.json` | `3b5bad3621305042c2cfdec2340e3e03c03b83218d8a8a4ef45cc5a19c2a96a3` | 2516 |
| 1000 grids／12000 datagrams有界model | `rxm1_host_001/BOUNDED_STREAM.json` | `a8fe2ebfe06c602ccd9f4fb57cde006040fe80a921a02310ca39d9d2020bb8f5` | 223 |
| 保存RF raw＋Host構造header重組 | `rxm1_host_001/SAVED_RAW_WIRE_MODEL.json` | `a4e5020e94607539b58c06b0f2fe0abae6c3caff74be1726f4202763d3cc8f5d` | 4716 |
| Legacy等長swap／duplicate限制 | `rxm1_host_001/LEGACY_AMBIGUITY.json` | `e1392cd5aaad4f3082fc590b1dc08e2202d39d0c74435d501337ea9d72b11448` | 1595 |
| 271項Host／localhost network回歸 | `HOST_NETWORK_TESTS_042.json` | `36be52c145d014115d75744b71f59d720e9b2fdc951916fb3f1bccbe1366c759` | 252 |
| RX source／wire／歷史／process稽核 | `RXM1_FINAL_AUDIT_001.json` | `4d233c674b9c42f9e03fa5aa0c3e2b0357029bb6ec5a73a94a44731aacdb91f6` | 65322 |

Worker執行archive來源，26個unit tests全部PASS。synthetic 1000-grid model在四grid反序／封包反序下交付1000，retained payload峰值389760 bytes、結束0；此數字不是process RSS／真實UDP／RF吞吐率。

歷史`_004` raw僅作保存bytes oracle；Host構造的RXM1 headers無RF tick／phase欄位。12包換序後仍為原97440 bytes／同一SHA，new acquisition與CRC evaluation各0。另兩份離線等長swap／duplicate bytes形狀完整但SHA不同，不宣稱歷史曾有此故障。

完整271/271回歸；292 registry rows均terminal、1個matching QA child witness、14份RX source／anchors及1組執行archive核對。201 prior source hashes、80 shared hashes、6歷史descriptors、P3／guard／原native binary未變；目前206 source hashes。新RF／部署／板卡命令各0。新版002增加constructed counter耗盡的整批退休precheck，舊001與source archive保留。下一步為隔離RTL producer與Host wire一致性，不直接接既有top或放寬12TB／25ms。

現版追加：

| 證據 | results相對路徑 | SHA-256 | bytes |
|---|---|---|---|
| 27-case current QA | `rxm1_host_002/RXM1_RECEIPT.json` | `5a4779332dc9c53e3bca27005fb6979d2c43b1b5cdd09c0f3b8b955d50ed510a` | 3318 |
| 27-case unit result | `rxm1_host_002/UNIT_TESTS.json` | `185d5b8a2ff13c221d8737086e08affcf10203b6954082ee1fb517f50e378ba6` | 2624 |
| Current bounded model | `rxm1_host_002/BOUNDED_STREAM.json` | `a8fe2ebfe06c602ccd9f4fb57cde006040fe80a921a02310ca39d9d2020bb8f5` | 223 |
| Current saved raw＋Host header model | `rxm1_host_002/SAVED_RAW_WIRE_MODEL.json` | `d891ed5089ba333b6a0e4021efc76d867a0fb94fc60ad5bf76eac84cb55277c8` | 4716 |
| 272 Host／network | `HOST_NETWORK_TESTS_043.json` | `943435ff6bc335a657fae888d4759efd4259ddf3fdac02ad6171b38faa0e3910` | 252 |
| Current source／history audit | `RXM1_FINAL_AUDIT_002.json` | `a12d804c86889f7e2f9da3b1a0787b65ab85177d33ed647f2b337c161b3b9ec1` | 65971 |

目前為27 unit cases／272完整回歸／293 terminal registry rows；206 sources及201 prior hashes不變。001的26 cases／271回歸／292rows保留為前版，與002的source差異明列於audit002；沒有把舊收據補成新版。

## 2026-11-13 RXM1 isolated RTL producer

規格與限制見[RXM1_RTL.md](RXM1_RTL.md)。單clock、兩個97440-byte bank；input_fire／SOF／whole-grid LAST來自TB，沒有真實RX source、ADC、OFDM或UDP stack整合。

| 證據 | results相對路徑 | SHA-256 | bytes |
|---|---|---|---|
| 初版RTL／24情境 | `rxm1_rtl_001/RXM1_RTL_RECEIPT.json` | `55df3bd2c842720e75635708ae2bd9422a18c283d1379fbfac77160310edf00b` | 25705 |
| 獨立input scoreboard版 | `rxm1_rtl_002/RXM1_RTL_RECEIPT.json` | `6437045227ccd241ed1f9f9445c7804e98c4d4b56bcb8a31f819c3c498afb52b` | 25705 |
| 同步RAM版 | `rxm1_rtl_003/RXM1_RTL_RECEIPT.json` | `a74c25b57e05cbe0326a270d69f378021c29ba6698a0d357afe0ff28807df7f4` | 25705 |
| 現版RTL／24情境 | `rxm1_rtl_004/RXM1_RTL_RECEIPT.json` | `ccf913d1d09e3a7853213515cffea7b1287690780dd02d5f9c6b2f1d8cc0c3a1` | 25705 |
| 現版13grids／156包／Host原始bytes核對 | `rxm1_rtl_004/CROSS_LANGUAGE.json` | `3ae0b4c2b635f58a4577e6152d36fdeaa0aa0730d9a2208e9f97db948d7f9710` | 52472 |
| 首grid後live XSim standby CLI stop | `rxm1_rtl_stop_001/STOP_QA_RECEIPT.json` | `01fe5e58a78fd5d6b1dbb1a5f2d94fc80371face289b1c84786f2afc21851e49` | 1268 |
| 首版resource映射FAILED：tool rc0／RAMB0 | `rxm1_synth_001/SYNTH_RECEIPT.json` | `6fea0def601e27001a480889d885c660b002f1a380f7cd28f4a74efab99bdca3` | 3769 |
| 同步RAM OOC resource PASS：RAMB36 43 | `rxm1_synth_002/SYNTH_RECEIPT.json` | `67661b668768293f10e50b5a2ebf734417d21783e8001d9e08a38e17fea88962` | 3721 |
| 280項Host／network回歸 | `HOST_NETWORK_TESTS_044.json` | `8d2e7675a83f03850b0e720781ca89445602704a5225f6591afd01df9e1dd072` | 252 |
| RTL／kernel／RAM／歷史／process稽核 | `RXM1_RTL_FINAL_AUDIT_001.json` | `7346336cb887f0b092800830fc4320851240bc3867ce3344142f50eff80e9fdd` | 80395 |

各完整run皆24個SV情境／13grids／156datagrams，但sources／kernel不同；現版004包含獨立input scoreboard、同步RAM／prefetch與standby marker修正。13份payload均與同run的input events逐byte相同；12份為synthetic，1份為歷史raw通過RTL。四個run重用同一歷史raw，不算四個新RF acquisition，均未做新CRC。

首版Vivado synthesis tool rc0／有DCP，但RAMB0，verification FAILED；新同步埠版43RAMB36E2／1646LUT／2230registers，僅resource synthesis，沒有clock constraint／place／route／timing PASS。warnings保留，舊DCP／收據不改。

實際CLI stop先觀察完整首grid／12包及live XSim PID，再合作式停止simulation standby；STOPPED_BY_REQUEST／matching terminal，沒有整批PASS或把剩餘情境算CRC FAIL。

280/280 Host／localhost network PASS；310 registry rows均terminal、17 matching child witnesses、5執行archives、211目前sources與206 prior hashes核對。80shared hashes／6歷史descriptors／P3／guard／native binary保持，新RF／部署／板卡命令各0。實際RX SOF／I-Q mapping、clock/reset／CDC／routed timing、physical transport與sample／phase qualification仍缺。

## RX72 reference full FFT／vendor FIFO 邊界驗證（2026-11-13）

來源／方法與限制見[RX72_BOUNDARY](RX72_BOUNDARY.md)。兩種FIFO models各自25個SV情境／24grids／288包，不合併為獨立RF樣本。相同ordered synthetic input368640 beats；兩model各2,338,560 bytes輸出中有2,258,446 bytes不同，24／24 grids內容不同且first export cycle相同；不推導RF delay／loss因果。

| 收據／範圍 | 本機結果路徑 | SHA-256 | Bytes |
|---|---|---|---|
| RX72001 VHDL analysis order FAILED | `results/rx72_boundary_001/RX72_BOUNDARY_RECEIPT.json` | `aa9016e4b710c7cdd4f7ea88ff40f43763d2adb438dc78cd019fd68037846148` | 33767 |
| RX72 behavioral comparison 25 cases／24 grids／288包 PASS | `results/rx72_boundary_002/RX72_BOUNDARY_RECEIPT.json` | `23d565c5aab16824ef12dbc26ff49e9d0f26d4775d21e3376e1bd845e1fe5509` | 47773 |
| RX72 inventory preflight FAILED／0 tool children | `results/rx72_boundary_003/RX72_BOUNDARY_RECEIPT.json` | `e138777d5e580b5e25ce29f191a8a57151cf0e68d2250ed6714349ea9b7a7afc` | 12509 |
| RX72 vendor full reference 25 cases／24 grids／288包 PASS | `results/rx72_boundary_004/RX72_BOUNDARY_RECEIPT.json` | `4ceb491480109bc91693009d20afabf5a1a83f401cd3b60af1c597ccd7dac649` | 57605 |
| IP generation001 FAILED／tool rc0／path deviation | `results/rx72_vendor_fifos_001/VENDOR_FIFO_RECEIPT.json` | `12395b63035e1c18647a235650fff0319113afbf1908722026b6323d0b0b1c59` | 4478 |
| IP generation002 guarded import／FWFT params PASS | `results/rx72_vendor_fifos_002/VENDOR_FIFO_RECEIPT.json` | `29ded55b2a93ee9b9d113895d111c0baf72e8cb9b5f1721929a7289808222240` | 5136 |
| 14 generated files outside subproject／preimage UNKNOWN | `results/rx72_vendor_fifos_001/GENERATED_PATH_DEVIATION.json` | `6ad5d3d61d8afbc213c5d761983b3a5ba3c1a977e822334230815195731bb543` | 8510 |
| Same ordered input／24 different grids comparison | `results/rx72_boundary_validation_001/MODEL_COMPARISON.json` | `757bc0fdcc286470bb5c293a26e1cc3a2283e9ec4e31a5dc074a16b2d1c74765` | 23672 |
| 97 source pins／reference clock-reset trace | `results/rx72_boundary_validation_001/RX72_SOURCE_BOUNDARY_AUDIT.json` | `55f43c403e055f8a3078faa76eb08c404fa1fa910f7174bbd28ce0c5985005e9` | 24343 |
| 289 Host／localhost tests PASS | `results/HOST_NETWORK_TESTS_045.json` | `0a41e929015aadd0f0b2857c49ae41984bdd3c512c88bad0e6b029d56da78ffd` | 252 |
| Auditor echoed-Tcl count assertion FAILED／corrected | `results/rx72_boundary_validation_001/AUDIT_ATTEMPT_001.json` | `1c918403ccb2ed14d71acca60389f943091dddad220062a8856cc2b9f069ebdd` | 432 |
| 312 sources／325 terminal registry／15 witnesses audit | `results/RX72_BOUNDARY_FINAL_AUDIT_001.json` | `343a538ba75b118d2e9beafd6bdf4a23fadb81595db4f1a3cb9f4ec96620cc09` | 111889 |

最終audit為`PASS_WITH_RECORDED_GENERATED_PATH_DEVIATION`：210／211 prior code hashes保持，唯一修改為checkpoint.py追蹤VHDL及外部RX依賴；97 reference pins、4個執行archives、15個matching tool terminals、325 registry rows均核對。80 shared hashes、6歷史descriptors、P3／guard／native binary維持，新RF／部署／板卡命令各0。

首次IP generation在legacy `.tmp/...gen/sources_1/ip/{FIFO_SYM_OFFSET,FFT_SHIFT_FIFO}`寫入14檔／6,219,820 bytes；preimage UNKNOWN，不能證明有無覆寫，未刪除或猜測還原。修正版生成前檢查import後實際root，002與現版模擬只使用子專案內產物。原reference XCI／pinned sources未變；不得宣稱所有子專案外檔案未變。

## RXM1 frame CDC／UDP-IP serializers／原SDK相容性（2026-11-13）

方法與限制見[RXM1_TRANSPORT](RXM1_TRANSPORT.md)。16個SV情境含10fault／2legacy negative／4clock cases；同三份保存的synthetic-input reference RTL grids重用四次，共144個Ethernet frames、12份重組輸出，不能算12次RF acquisition。UDP／IPv4 checksum與原RXM1 bytes逐份核對；new acquisition／CRC evaluation各0。

| 收據／範圍 | 本機結果路徑 | SHA-256 | Bytes |
|---|---|---|---|
| 20份transport sources audit | `results/rxm1_transport_source_001/TRANSPORT_SOURCE_AUDIT.json` | `c51c2b13d9b476469cd299706f5458e4f1d4c8ccd43fab6e81da55fb2ccb556c` | 16514 |
| Host MTU唯讀快照／非fronthaul身份 | `results/rxm1_transport_source_001/HOST_LINKS.json` | `31638a830133917ee0c4dacb8e71322a99f309313dd23f61160e501f7ad5e194` | 1079 |
| transport001 fixture compile FAILED | `results/rxm1_transport_001/RXM1_TRANSPORT_RECEIPT.json` | `f00a8c92cfe0f15a87908dad357a04b0863b00ca02a7b8906cee3bceecff29b7` | 22261 |
| transport002 fixture compile FAILED | `results/rxm1_transport_002/RXM1_TRANSPORT_RECEIPT.json` | `840cf4d3d85b148433c6188b147a89e58d3417023e0d0edd3ded76f9e316e57d` | 22269 |
| transport003 CDC8 PASS／legacy fixture deadline FAILED | `results/rxm1_transport_003/RXM1_TRANSPORT_RECEIPT.json` | `51c48317ad64f4d8ab7276e1ae42de53b22298bef3bd52655c5f1d2f0676735b` | 34240 |
| transport004 16情境／144frames PASS | `results/rxm1_transport_004/RXM1_TRANSPORT_RECEIPT.json` | `a265f48ec7f43362049002534a1863d9286b83d10be842326c759ef12d5efb36` | 42096 |
| checksum／bytes／3 distinct grids×4 cases／legacy negative | `results/rxm1_transport_004/CROSS_LANGUAGE.json` | `76a67c6206b602628c141ca58ea930c81a594165488d5044313589e56ac20c76` | 91497 |
| OOC 4RAMB36＋1RAMB18／176LUT／286FF／2FDPE | `results/rxm1_transport_synth_001/TRANSPORT_SYNTH_RECEIPT.json` | `54b405ec4922dfbbe532bc91fc821b5805877387e519d070b7adc3b080f5b525` | 4636 |
| compiled original SDK 4 loopback cases | `results/rxm1_sdk_compat_001/SDK_COMPAT_RECEIPT.json` | `b18e5b0ee55d3f4058ff9beb1b4b57a4f06bc872cf0cfc42c68d69cf93c6e463` | 14052 |
| SDK負向相容性／單grid bytes核對 | `results/rxm1_sdk_compat_001/SDK_COMPATIBILITY.json` | `8db16350970499a6174d7cf270eb069ff06b40671e98fa7deff8ff696a323f26` | 1663 |
| 300 Host／localhost regression | `results/HOST_NETWORK_TESTS_046.json` | `7cf1a816e187e621641e4a36a2383da2f59e021c7c9a8785c2095eba690e8145` | 252 |
| 336 sources／342 terminal registry／17 witnesses audit | `results/RXM1_TRANSPORT_FINAL_AUDIT_001.json` | `c5c50c591b043a798946a61033fe34cd3793fd32bdfd6e5a8799b937ac6d8d7f` | 121964 |

最大UDP payload8320／IPv48348／Ethernet8362 bytes（不含FCS）；Host link快照eth MTU1500，實際fronthaul介面UNKNOWN，未改NIC。cached register slice REG_CONFIG1與XCI0不符；原fragmenter負向比較輸出24768／24767 words、25／24包，與fixture兩grid輸入合併bytes皆不同，不推導部署或RF根因。

原SDK send將8320重切為8192＋128；default receive為truncated；MSS8320單grid12包／98976 bytes完整，但一次收兩grid在7456-byte短尾包失敗，validated prefix91520、後續desynchronized。UBSan loopback helper不建構helix／control owner，原native binary及12TB／25ms gate保持。

OOC為4 RAMB36E2＋1 RAMB18E2（4.5 tiles）／176LUT／286registers／2 INIT0 FDPE，沒有timing constraint／place／route或完整CDC qualification。最終audit核對5份執行archives、17個matching tool terminals、342 terminal registry rows；336目前sources及311／312 prior hashes保持，唯一prior code修改為checkpoint追蹤UDP依賴。80shared／6歷史descriptors／P3／guard／native保持，新RF／部署／板卡命令各0。

前單元14份legacy路徑偏移生成檔的UNKNOWN preimages與post hashes仍保留，未猜測還原；本單元沒有IP regeneration或新的子專案外IP產物。

## RXS1 fenced bootstrap／bounded datagram receiver（2026-11-13）

方法、32-word ABI、cancel與界線見[RXS1_SESSION_RECEIVER](RXS1_SESSION_RECEIVER.md)。現版17fault/control＋5正常流程，共22個SV情境；同instance ticket起點依序epoch1/first1、epoch1/first3、quiet reset後epoch2/first1。正常admit4grids／48720 words／48個實際producer-CDC packets，只重用3份保存的synthetic reference raw，新RF acquisition／CRC evaluation各0。

| 收據／範圍 | 本機結果路徑 | SHA-256 | Bytes |
|---|---|---|---|
| RXS1_001 fixture STOP timeout FAILED／16 fault partial PASS | `results/rxs1_session_001/RXS1_SESSION_RECEIPT.json` | `393b64ac30e6608d47bd3db110308d76d5b12d0551190936bf840e615414654c` | 43168 |
| RXS1_002 first fenced integration21 cases PASS | `results/rxs1_session_002/RXS1_SESSION_RECEIPT.json` | `08e021b6214d4883f20fcd3f49fa97ec504bbd5c09347aec77b35fed09b00975` | 43438 |
| RXS1_003 lifetime cancel／22 cases PASS | `results/rxs1_session_003/RXS1_SESSION_RECEIPT.json` | `3fb8beb2d879ced0fdae057113a7f614593b6bc3b3099ed500274d3664507c08` | 44202 |
| RXS1 actual banks／3 bindings／4 grids48包 | `results/rxs1_session_003/CROSS_LANGUAGE.json` | `78efca8df782af33a059e2ac4f4809677c343b27b9854d1ea826a11061689667` | 47261 |
| RXS1 synthesis001前版OOC | `results/rxs1_synth_001/RXS1_SYNTH_RECEIPT.json` | `5269ed498498a1d579e187eb66194a470ec272b28f8758ae60159a0f6a4fe3b0` | 9000 |
| RXS1 synthesis002現版OOC／3FDPE | `results/rxs1_synth_002/RXS1_SYNTH_RECEIPT.json` | `48876980866fa1c2323ad78ec01a63d9dbb9b564c7b2e65051e0f04ef9dade91` | 9000 |
| Socket001 builtin module preflight FAILED／0child | `results/rxs1_socket_001/SOCKET_RECEIPT.json` | `6e452fd3d211eb1146b808453fcc2c81f02aa824b90bd551b0a7c622b4466f21` | 1387 |
| Socket002 original9 cases PASS | `results/rxs1_socket_002/SOCKET_RECEIPT.json` | `2d5611eca44235998b195d96b34bf6146946d12046076586b82a056a7aca8e16` | 4891 |
| Socket003 ACK／capacity guards9 cases PASS | `results/rxs1_socket_003/SOCKET_RECEIPT.json` | `e859da422d734adc641e878fb751275c6db0a3a58d345d292525a599e1ab7bba` | 4892 |
| Socket004 current-RXS1 banks9 cases PASS | `results/rxs1_socket_004/SOCKET_RECEIPT.json` | `f3c134c844e84e6b5147a480ce940f46d541af90322f0718118303bcb1b819e5` | 4892 |
| Socket004實際loopback／queue overflow／durable ACK | `results/rxs1_socket_004/SOCKET_QA.json` | `4e525b0e8df032d7fb3b995a9cc83342409e1022db6b00c514ba88bd9e44a472` | 70059 |
| Reference binding V1 metadata label更正／原收據不改 | `results/rxs1_validation_001/REFERENCE_BINDING_METADATA_CORRECTION.json` | `95d381ced71bb9009a344ab2d7d2d19e9be010374bea61e46e409b73bf8d9dd2` | 1992 |
| 前版326 Host／localhost PASS | `results/HOST_NETWORK_TESTS_047.json` | `35a6c5887f9fb671166218018da7785fc429c29d13795aee8f583043aedf1cd3` | 252 |
| 現版328 Host／localhost PASS | `results/HOST_NETWORK_TESTS_048.json` | `9e644597fe636baa9a6dedded298d53f513c8481732396e4afe721085c2563d8` | 252 |
| 349sources／362terminal registry／20witnesses final audit | `results/RXS1_RECEIVER_FINAL_AUDIT_001.json` | `41029587d7f3b84b3e180d1c87b182ff0fc7fd4ed1e3ca13aea78022fbc120a9` | 129112 |

現版9個真實Host loopback cases重組4份完整raw、分開缺片與source-declared未觀察tail，並保留wrong epoch／peer、truncation與conflicting duplicate。Queue probe送65包，Host owner實收3包、SO_RXQ_OVFL counter=62，只證明該Host socket queue drop，不推導NIC／FPGA／RF掉包或CRC。

取消測試在RF clock停止時排隊START，再latch不等待READY的cancel；復鐘後ever_running=0、0 accepted tokens。正常STOP仍完成在途grid並排空，不等同Host socket close。Actual bank／current control-fault observation共同建立binding；magic、nonce或Git HEAD都不授予BOOT/RF資格。

現版combined OOC為47 RAMB36E2＋1 RAMB18E2（47.5 tiles）、2635LUT／10894registers／3 INIT0 FDPE。沒有clock constraints、place／route、完整CDC／routed timing或實體control transport。原native12TB／25ms gates、80 shared hashes、6歷史descriptors、P3／guard／binary保持。

最終audit核對349目前sources、335／336 prior hashes保持，唯一prior code修改為UDP reference binding V2 metadata label更正；7份執行archives、20個matching tool witnesses、362 terminal registry rows均核對。V1 SDK binding列的SV順序不是實際SDK compilation；權威CPP/header inputs／commands一直保存在runner receipt，原收據與資格不改。前單元14份生成偏移檔的UNKNOWN preimages／post hashes仍保留，本輪沒有IP generation、RF／部署／板卡命令或NIC設定變更。

## RXR1 AXI／durable control-data integration（2026-11-13）

| 證據 | 子專案相對路徑 | SHA256 | Bytes |
|---|---|---|---|
| RXR1_001 fixture階層elaboration FAILED | `results/rxr1_control_001/RXR1_CONTROL_RECEIPT.json` | `d942c793a9f9801dd0c33a0d6ed11acbf666d49e7585b0406c2666c7dfb3a5d9` | 14410 |
| RXR1_002 28-word prefix／bridge deadline FAILED | `results/rxr1_control_002/RXR1_CONTROL_RECEIPT.json` | `49bf436386964d125e7448c8a5a8954655ee13b475f646b50b8c6632c60482a0` | 24149 |
| RXR1_003 full bank／release deadline FAILED | `results/rxr1_control_003/RXR1_CONTROL_RECEIPT.json` | `1c91fbf2be19b859c3775d9d87777740e223b3261b652750971225401b473a98` | 24151 |
| RXR1_004 24 emitted／0 received complete FAILED | `results/rxr1_control_004/RXR1_CONTROL_RECEIPT.json` | `6bf5f24060cc7cc13bef8d1b0b1bcc3814225e631d9bfac326ada45424cbcbfa` | 21433 |
| RXR1_005 10 AXI cases＋actual Host/RTL integration PASS | `results/rxr1_control_005/RXR1_CONTROL_RECEIPT.json` | `e0007d57be1ca21d8bdac4c26d52c2e1b7701bd1a7cdbf3ad5e0398ab1430641` | 21284 |
| RXR1 actual banks／3 raw／36包／cancel | `results/rxr1_control_005/CONTROL_QA.json` | `72a83cb1c81955808f54db0d748d28ca7edc1209850d4ddea70f4eea49fa209a` | 33952 |
| RXR1 OOC resource／CDC review required | `results/rxr1_synth_001/RXR1_SYNTH_RECEIPT.json` | `c82c4c00d4c5b2482ce6d9fd93aee93aa6bc76af8355edaea2e079ba349d32e3` | 11440 |
| CDC Critical3未解／clock constraints僅model | `results/rxr1_validation_001/CDC_REVIEW_001.json` | `c37de47e6ec43e313afe2d0ed8dacba5fbf7bc031c81f09705e739ee92c56906` | 4258 |
| 352 Host／localhost tests | `results/HOST_NETWORK_TESTS_049.json` | `c229cb0fee9971bd8597bedef78c6bafc5402955268f6dc65ebd763f362ecfe5` | 252 |
| 358 source／349 prior unchanged／390 terminal audit | `results/RXR1_CONTROL_FINAL_AUDIT_001.json` | `14477fc2842ea898dc15d7832c6218c38a33baea26434b44b5c520b320722f31` | 137526 |

現版Host實際驅動AXI BFM，沒有用callback register model代替RTL。接收raw各自SHA匹配三份保存reference；normal windows與刻意timeout/cancel之後faults分開保存。Transient IPC無逐字fsync，真正intent／bank／terminal／event barriers有fsync；12-packet grid relay不保留RTL spacing，不構成RF／SDK25ms資格。

OOC為47.5BRAM tiles／4152LUT／11666registers／4 INIT0 FDPE。假設clock下的CDC有3個Critical未解，4個single-bit與1個multi-bit missing ASYNC_REG warnings，另有2260 bundled/clock-enable warnings；不以resource或synthesis WNS PASS取代CDC／routed timing。349 prior source hashes全數保持；28個新tool witnesses與390 registry rows均terminal。無RF／板卡／部署／NIC操作，完整系統goal仍ACTIVE。

## Registered CDC／instance constraints（2026-11-13）

| 證據 | 子專案相對路徑 | SHA256 | Bytes |
|---|---|---|---|
| Fault-level001 mask assertion fixture FAILED | `results/fault_level_cdc_001/FAULT_LEVEL_RECEIPT.json` | `68571fd7991df2c7499ac36c2ed1d424f75d9365d0b0d729fac17b882fd233ee` | 12883 |
| Fault-level002 mask assertion仍FAILED | `results/fault_level_cdc_002/FAULT_LEVEL_RECEIPT.json` | `1bbfed423eeeedbb3513132b3f9d74af5324900845016f84f73b8ac6ec2bc384` | 12883 |
| Fault-level003 5 labels／counter watcher incomplete FAILED | `results/fault_level_cdc_003/FAULT_LEVEL_RECEIPT.json` | `19a2cd27d0f2005cc3e7224266b6481dbb7cc54f20ec9ea6f561db128ad723b2` | 11552 |
| Fault-level004 counter watcher deadline診斷FAILED | `results/fault_level_cdc_004/FAULT_LEVEL_RECEIPT.json` | `ef0ae0810969080f20b8518d0c7cd040c695a878257b7ee83d630a22279cbb16` | 13113 |
| Fault-level005 6 current fault-level cases PASS | `results/fault_level_cdc_005/FAULT_LEVEL_RECEIPT.json` | `dce6ac4472e8b92608bcfad77611c131deea1d213447b4f1a6221c23084ccfb3` | 11992 |
| 6 cases／3 receiving-edge bounds／stopped-clock resets | `results/fault_level_cdc_005/FAULT_LEVEL_QA.json` | `7324b48bc3e97c2dee3114b390712ef0d78ba93965119f305ad0b29d6bb672ae` | 1576 |
| Current transport16 cases／144frames | `results/rxm1_transport_005/RXM1_TRANSPORT_RECEIPT.json` | `c4dc45e4cc128776b6cffd4e483649464a7324321478a05a15547fbd6b1ba9ff` | 42096 |
| Current UDP/IP checksum／bytes／fault results | `results/rxm1_transport_005/CROSS_LANGUAGE.json` | `11e6353fd52a79357729fb320605a3336c0efda8f9da103f1e663aacbe9f1899` | 91497 |
| Current RXS1 22 cases | `results/rxs1_session_004/RXS1_SESSION_RECEIPT.json` | `24fd21d5e6e9bf33dc886b3397efe138a120d80bcc2c6ec36003ab7f4b42b9df` | 44202 |
| Current 4 grids48包／3 reserved bindings | `results/rxs1_session_004/CROSS_LANGUAGE.json` | `f46c84a9373b40454fdf8eeb3511d239d421b31a381e258719e59e2379404353` | 47261 |
| Current actual Host/RTL control integration | `results/rxr1_control_006/RXR1_CONTROL_RECEIPT.json` | `a1a42e3684b476d7c6e7b1d82af4f8825eae022295ba06608aef4c718f92614e` | 21284 |
| Current 3 received raw／36包／cancel evidence | `results/rxr1_control_006/CONTROL_QA.json` | `bb0f8e504a234fc6ebd296f754f1f7380bd20a51849402de222826aae13984cb` | 36813 |
| Code-only OOC Critical3→0／6 FDPE | `results/rxr1_synth_002/RXR1_SYNTH_RECEIPT.json` | `5f0c14361781501de6912245ffc99b9f1d237bfa231658a32ac130944e8e252e` | 11515 |
| Scoped33FF／14bits／5timed buses OOC | `results/rxr1_synth_003/RXR1_SYNTH_RECEIPT.json` | `93ebc8880a43bed429f61c0cca626bf62225490c791d16521c9956980cfa7afb` | 14706 |
| CDC comparison／bounded paths／physical unqualified | `results/cdc_registered_validation_001/CDC_REVIEW_002.json` | `829ab6a5d2e0e3b215c76390670da35618416f87c0b12d4efd5b915d9c2f0b33` | 5131 |
| 359 tests／historical source-pin ERROR保留 | `results/HOST_NETWORK_TESTS_050.json` | `76dcbcb51e5e7f69f4c0081b2645d2f07c2640d5f7b6a451fae4fda016f02461` | 380 |
| 359 current Host／localhost PASS | `results/HOST_NETWORK_TESTS_051.json` | `74f04082313bc4384eb87b5827be3a67100801662e4530726683a6e2f3440dd8` | 252 |
| 362 sources／425 terminal／35 witnesses audit | `results/REGISTERED_CDC_FINAL_AUDIT_001.json` | `1066896f8180c02ee5dc630d365f3f953b94e1be8679d67523f1b42764038001` | 149632 |

Critical3→0先發生於未套新instance constraints的code-only OOC；限定規則另核對33個receiving FF、14條single-bit initial-stage exceptions，以及5組仍有max-delay timing paths的buses。CDC-6×1與CDC-15×2260保留，synthesis timing／skew使用unplaced估計，不作physical／routed qualification。原reference FIFO與native12TB／25ms gates未改。

6個fault-level情境、current transport16／RXS1 22及actual Host-XSim control-data均通過；normal bytes源自保存reference，無新FFT／RF acquisition／CRC evaluation。根據359項完整Host regression與362-source audit核對當前來源；歷史與失敗roots不改寫。無新RF／部署／板卡／NIC操作，完整系統goal仍ACTIVE。

## 完整 reference FFT→RXM1 Ethernet 同路徑（2026-11-13）

| 證據 | 子專案相對路徑 | SHA256 | Bytes |
|---|---|---|---|
| Full001 net宣告順序compile FAILED | `results/full_rx_path_001/FULL_RX_PATH_RECEIPT.json` | `bfaaf0c2f64ad57ae55852219ae7cff198d75976e1fb3574b7e9ac1aeb2f2b24` | 52068 |
| Full002 mixed alias宣告compile FAILED | `results/full_rx_path_002/FULL_RX_PATH_RECEIPT.json` | `c47c96ea03ec3d9f9591cc481cdf3f0aa8e62b6872d49fd27bfc82a7b7cc732a` | 52068 |
| Full003 完整FFT／8windows／276frames PASS | `results/full_rx_path_003/FULL_RX_PATH_RECEIPT.json` | `281b437c3b4320b5718e2fdd1ce1a06fc0413c481b542978ebc9bba49b7df738` | 65970 |
| 24source選23grids／8 final-LAST STOP／checksum bytes | `results/full_rx_path_003/CROSS_LANGUAGE.json` | `d29105c047de65d20035741d36fada26119cfcb6dbfcfd803376083e3b1286a0` | 295135 |
| Actual localhost8owners／23同次raw／durable ACK | `results/full_rx_path_003/SOCKET_QA.json` | `b970c4d81abd7a0ef3b39cb4695c5fa1db42c5d33f4dff2cc5f905a56ec11c96` | 33323 |
| Profile／short UDP reset／counter 3cases PASS | `results/full_rx_faults_001/FULL_RX_FAULT_RECEIPT.json` | `cc43bd6a895ee387fc32f13ffdfc0d7ce043e9b32106281aa90a4cf47292c280` | 58840 |
| Fatal banks／1000-word abort／MAX64 oracle | `results/full_rx_faults_001/FAULT_QA.json` | `eeb0c9495505b648d17a71d51aa69e5653ac8c571fc684e64167b25e333717e0` | 5692 |
| Current RXS1 udp_path_faults tie0／22cases | `results/rxs1_session_005/RXS1_SESSION_RECEIPT.json` | `28d1524d2a93c1346485ace43af007e03b7e7eca4c03970691a37e4a64430ed3` | 44202 |
| Current RXS1 4grids／48packets | `results/rxs1_session_005/CROSS_LANGUAGE.json` | `ec7b58c272e682bc418fec45568c1e7d4c07ffd80fccf8da0e642212764120aa` | 47261 |
| RXR1_007 deadline／current mailbox cancel FAILED | `results/rxr1_control_007/RXR1_CONTROL_RECEIPT.json` | `6ba13c0652d7ced45e7b3205b6b626047091e643623de32fbc23da35052fde2a` | 21402 |
| RXR1_007 0-word prefix／unconfirmed cancel | `results/rxr1_control_007/control/103/terminal/RECORD.json` | `008ccea5fabf4e2b707c3a8e5472690bea67cad9d45e877294b4570910503dda` | 2902 |
| RXR1_008 FIFO bridge／10frontend cases PASS | `results/rxr1_control_008/RXR1_CONTROL_RECEIPT.json` | `5932431de04360c9a9aa84e0f7f475c6e565946d89fc333cec0c36bcd0539ac2` | 21286 |
| Actual queued START／cancel zero admission／3raw36packets | `results/rxr1_control_008/CONTROL_QA.json` | `c05190e7cb899b2693564bd25340808ab7ecd5f4d47f20c833385796f4832432` | 45019 |
| 369 Host／localhost regression PASS | `results/HOST_NETWORK_TESTS_052.json` | `00947b6099bf4b3d80fb0d34f50f7a952032de2d4f4c47a57979bae025591687` | 252 |
| 373sources／7archives／30witnesses／455terminal audit | `results/FULL_RX_PATH_FINAL_AUDIT_001.json` | `e168b0ec5116f5b9fb3cba5ef034dbec0360456167ebeb65ecd815c96eac1e61` | 96047 |

Normal003含完整reference VHDL FFT／vendor models、同次tap／RXS1／producer／CDC／UDP-IP-Ethernet，24source grids中phase0第3grid未admission，23selected輸出276frames。8個STOP皆先保持final Ethernet LAST而不發布bank，再解除後healthy STOP；同次localhost反序重組23raw與tap SHA一致。Fault001的profile在1000words中止、0.3ns UDP reset後START零admission及constructed MAX64飽和分開計數。沒有CRC或新RF。

API重驗RXS1_005通過；RXR1_007正常3raw已保存，但200ms fixture deadline在START staging階段發生，current mailbox覆寫令queued CANCEL未確認，整體FAILED保留。008改atomic獨立序號request FIFO、1s simulation-only deadline且明確核對COMMAND START回覆，再以停鐘／復鐘零admission驗證取消。原production25ms／native12TB／DSP／P3不變。

373來源中362prior的353份未變，9份為isolated wrapper接口／fixtures／bridge及test指向修改，另新增11份。7archives／30matching tool witnesses與455registry rows均terminal；80shared hashes、6歷史descriptors、3既有dirty檔及先前14份generated post hashes保持，preimages仍UNKNOWN。本輪無新IP生成、RF／部署／板卡／NIC操作，physical ADC／SDK／MTU／full CDC／routed timing／RF time-phase與完整系統goal仍未完成。Parent archive preflight未登記是保留的lifecycle限制；詳見[FULL_RX_PATH](FULL_RX_PATH.md)。

## Owned preflight／persistent Host pause-resume／atomic metadata（2026-11-13）

| 證據 | 子專案相對路徑 | SHA256 | Bytes |
|---|---|---|---|
| QA001 READY／registry race FAILED保留 | `results/runner_lifecycle_001/RUNNER_LIFECYCLE_QA.json` | `5f60321533585ca09ebd3e65587daa2993fa3657263aaeb17670bb5e6b5a0dea` | 19237 |
| QA001稍後terminal／tool deadline rc2 | `results/runner_lifecycle_validation_001/FIRST_QA_CLEANUP.json` | `6ba83c017fa01e6f15fd5af32c3532e45828444712b60e8e91fdf0e08fbdcc7b` | 1173 |
| QA002前版7個Host cases | `results/runner_lifecycle_002/RUNNER_LIFECYCLE_QA.json` | `4593fbbd2fc545a788ce036633a69ccfe3752b0d0667376686e745d95476df8d` | 25000 |
| QA003初版persistent gate 8cases | `results/runner_lifecycle_003/RUNNER_LIFECYCLE_QA.json` | `8090b61929e4442a226a85e98aadab94158d660df4c4df572344e0116e79413e` | 30018 |
| QA004現版atomic metadata／8cases | `results/runner_lifecycle_004/RUNNER_LIFECYCLE_QA.json` | `e2d09b94b30d40f353e118199f87f4d506af62ca19c840c3b5691e726f9aa51a` | 30018 |
| Actual live-tool SIGTERM cooperative rc0 | `results/runner_lifecycle_validation_001/TOOL_SIGNAL_QA_002.json` | `4191d9c80f38e1157c5ea36ef8d82b11b0ee3920594c0240ff36b6db0d2a115c` | 1317 |
| Current foreign namespace pause／PAUSED／owned0 | `results/runner_lifecycle_validation_001/FOREIGN_PAUSE_QA_003.json` | `bbd0d9485f2155f838047c723222fdf5daa56de70b261add6f77bea1127b9466` | 1610 |
| Explicit Host resume／0 RF | `results/runner_lifecycle_validation_001/FOREIGN_HOST_RESUME_003.stdout` | `0214a7f34924f8f914b363adcd4e61e89a19cf7bf553bb8fc190d7b75d117675` | 133 |
| Actual metadata 255→252 lost-update incident | `results/runner_lifecycle_validation_001/LOST_CHECKPOINT_METADATA_001.json` | `dcf86039682aec84060b9df2eaebac44419962768078cee4f9d77da6e806ee43` | 1314 |
| Live-worker refresh retained256 metadata entries | `results/runner_lifecycle_validation_001/METADATA_RECOVERY_RUNTIME_QA.json` | `17fb61fd532b2590e12d1bb8b416079dc7c0b74dc15969fd653043e3bf6f5fcc` | 1176 |
| 前版385 Host／localhost PASS | `results/HOST_NETWORK_TESTS_053.json` | `ef7bc8194824aabbf560eff39d3b989bc0ca17a415587c4db1e62a4c94458b29` | 252 |
| Current389 Host／localhost PASS | `results/HOST_NETWORK_TESTS_054.json` | `ad7aa6bfadc2862b77ab19390b0df77f1cb4143a20d9f326490eb65266d304b9` | 252 |
| Current378-source post-execution seal | `results/runner_lifecycle_validation_001/CURRENT_SOURCE_ARCHIVE.json` | `58e39bb6099a4da2dbd2fc3859ce9a9c7d2c0c674f30235825dace35bcca9754` | 161881 |
| Old fixture current-path audit attempt FAILED保留 | `results/runner_lifecycle_validation_001/AUDIT_ATTEMPT_001.json` | `df35788c2d2d426b82bcfb7a600f3573b96d2c1cd0c51fab5eaca39b295534ec` | 409 |
| 378sources／493terminal／38new wait witnesses audit | `results/RUNNER_LIFECYCLE_FINAL_AUDIT_001.json` | `54bc4ed9aeb9c1dc3f04dfab1d6b387816151b6b2e47f21b433397b7842614d9` | 222459 |

三個真實full／full-fault／RXR1入口已在source archive前owned。Current004含8個Host lifecycle cases，pause intent持續拒絕fresh admission，明確Host-only resume不啟動service或RF；SIGTERM及foreign PID namespace另有實際wait／completion證據。本輪無compiler／DUT／FFT／CRC或RF重跑，原full003的實際compile inputs與23raw／276frames另行核對，不追溯升級成new-wrapper完整執行。

實際metadata lost-update保留兩代255→252索引及WIP差異，原receipt檔未刪。現版save_current不在flock前讀欄位，checkpoint.save在鎖內保留None欄位；並發回歸與live-worker期間新增256筆metadata經自動refresh保留均PASS。385為修正前版本回歸，389為現版完整Host regression。

378來源含373prior中的364份未變、9份明示變更及5新增，38個新owned wait witnesses（32workers／6Python tools）與493registry rows均terminal，owned0。舊QA001 outer invocation有1個exit code未觀察，origin PID missing witness另保存且保持null，不填0。80shared hashes／6歷史descriptors／3既有dirty／P3／guard／native及14generated post hashes保持。其他legacy standalone RTL／synthesis入口尚未全面遷移；physical SDK／clock-reset／full CDC／routed timing／RF time-phase及完整ISAC goal仍未完成。詳見[RUNNER_LIFECYCLE](RUNNER_LIFECYCLE.md)。

## Full FFT→RXS1→Ethernet OOC mapping／same-DCP scoped review（2026-11-13）

| 證據 | 子專案相對路徑 | SHA256 | Bytes |
|---|---|---|---|
| Actual Vivado stop after sources／no synthesis | `results/full_rx_synth_validation_001/READ_STOP_QA.json` | `c05a921663a380dd335cb84edc59e08708c7ed291d7937456b5f980dbf01a2cb` | 1527 |
| Reference clock trace／physical UNKNOWN | `results/full_rx_synth_validation_001/REFERENCE_CLOCK_AUDIT.json` | `48cc73ef7d531759a63d583d55a384d0f03de63b27219f19b2521000e29a4300` | 8743 |
| Full001 non-XCI property selector FAILED | `results/full_rx_synth_001/FULL_RX_SYNTH_RECEIPT.json` | `4797149f6e115379767bac043625082e193872bf70fc9db2a701dd51126a8285` | 38254 |
| Full002 VHDL Tcl positional arguments FAILED | `results/full_rx_synth_002/FULL_RX_SYNTH_RECEIPT.json` | `7fda5ebea98b304c47e7ad866ea919a77b645a13cf6a6817fdd6c6766d8cdda6` | 41008 |
| Full003 first nonblackbox mapping／8 duplicate warnings | `results/full_rx_synth_003/FULL_RX_SYNTH_RECEIPT.json` | `e015ebbdb510eab4630229aea7455622cf282d9d62d48c674f5046303fb3f780` | 42898 |
| Full004 single-XPM mapping／0 compiler Critical | `results/full_rx_synth_004/FULL_RX_SYNTH_RECEIPT.json` | `e1c6699d597ad0a8deee215dd57bacaf1ec23bc272d4c61ab9f65136f6424160` | 43237 |
| Review001 preliminary same-DCP constraints | `results/full_rx_cdc_review_001/FULL_RX_DCP_REVIEW.json` | `83efcd53f1be44cc26f32e969a1372f74b089226412dc78b38d3855edb862f1b` | 10528 |
| Review002 preflight source-change FAILED／0tool | `results/full_rx_cdc_review_002/RUNNER_RECEIPT.json` | `baa1151800f909a7caaff53c06bdc665f04c7c18825da2eaadc151285ae1833f` | 1091 |
| Review003 current004 DCP／15bits5buses | `results/full_rx_cdc_review_003/FULL_RX_DCP_REVIEW.json` | `9c8ac91b5403b6833f06bad953a51d117352d2d719cd17fbc7c6c0d063eef5a7` | 10528 |
| Preliminary resource／scoped review summary | `results/full_rx_synth_validation_001/RESOURCE_REVIEW_001.json` | `ff4f2a0fe7809ba1188769085fd9dbdcf5856e8591d8fcc444c11f9791e361a8` | 6638 |
| Current resource／35receivingFF／timed pruned buses | `results/full_rx_synth_validation_001/RESOURCE_REVIEW_002.json` | `57abae76af23cce8d2b522d1be2fca32d5a48ade7ff2043eac5bd0f58b6a75d0` | 4958 |
| Component004 defaults／6INIT0 events | `results/rxr1_synth_004/RXR1_SYNTH_RECEIPT.json` | `5cf489e009a84738fe02e40da0a77ec1ddecc0b07931b2fd98a5239733589e95` | 10856 |
| 399 Host／localhost prior guard version | `results/HOST_NETWORK_TESTS_055.json` | `dc0a4759dcb9b53ee192973d64dfdb36945a112155e4ce279b3fb55b88c40e55` | 252 |
| 400 Host／localhost current defaults regression | `results/HOST_NETWORK_TESTS_056.json` | `492e2ef68edf9ba3fcbb91e13ae81979617ac6c7b7d7ace33c98c97faa30dfcf` | 252 |
| 381-source post-execution seal | `results/full_rx_synth_validation_001/CURRENT_SOURCE_ARCHIVE.json` | `4123483ec3e6b2f7740d32ab05cc70b2a64d9b6afda43912475816d51fe38af7` | 163356 |
| 381sources／510terminal／17wait witnesses audit | `results/FULL_RX_SYNTH_FINAL_AUDIT_001.json` | `0941fbf7ac8612c325214eeabc4769f6edc41217ea25a0d6c09d035446e9f1d6` | 92755 |

Full004映射完整81 VHDL FFT／guarded vendor FIFO synthesis targets／RXS1／producer／CDC／shared serializers，黑盒0，13225LUT／28890FF／59RAMB36＋12RAMB18（65tiles）／36DSP，8個INIT0 custom events。Project單一XPM_CDC library移除003的8個duplicate-definition compiler Critical Warnings，原vendor bytes保持。

Review003讀取004同SHA DCP，無resynthesis／newIP；reset broad exceptions後採35 receiving FF、15 scoped first-stage paths、5組有效max-delay／skew。RF621／1024、UDP1002／1024符合實際constant pruning。48125筆tokenized/sorted cell-type-INIT rows SHA `b017324191d927048e3b75a81a514d6c654cc4a548eed6404f250bd4c4d56e17` 前後相同，Critical0保留CDC-6×1／CDC-15×12；XPM bundles另有timing witness，不能把CDC表列數當全部crossing bits。

Unplaced model WNS+0.449ns／WHS+0.033ns，248inputs與366outputs無I/O delay，沒有HD.CLK_SRC／physical clocks／PNR資格。原reference PS control requested100MHz與model10.6ns不同，FFT config AXI原PS domain與candidate RF domain需明確conversion／reset整合。Component004另驗證原6INIT0／14single-bit及1024／1024 default counts；review entry的較早archive保留，component新guard在其default branch獨立驗證。

381sources含378prior中的374未變／4明示變更／3新增；9個worker jobs共17個matching wait witnesses與510registry rows均terminal，owned0。80shared hashes／6歷史descriptors／3既有dirty／P3／guard／native／14inherited generated post hashes保持；本輪新FIFO synthesis targets限fresh results，prior preimages仍UNKNOWN。Full001/002 Tcl FAILED與review002 source-guard FAILED原位保留。原FFT simulation／RF claims未重跑，新CRC／RF／部署／板卡／NIC操作各0；完整ISAC goal仍ACTIVE。詳見[FULL_RX_SYNTHESIS](FULL_RX_SYNTHESIS.md)。


## FCG1 configuration conversion / sealed full RX (2026-11-13)

| Evidence | Path under project | SHA256 | Bytes |
| --- | --- | --- | --- |
| Guarded vendor converter IP | `results/fft_config_ip_001/FFT_CONFIG_IP_RECEIPT.json` | `d063758c3b152d841554ec4d049afe6b72a8a04391e10d9c27825f0244ed226e` | 7638 |
| First elaboration FAILED; no XSim | `results/fft_config_001/FFT_CONFIG_RECEIPT.json` | `c0d0236728eafcecd22096b1692a2a21928833b96d28bbb821038fd42cb74ef6` | 57056 |
| 14+4 actual XSim cases; outer analysis FAILED | `results/fft_config_002/FFT_CONFIG_RECEIPT.json` | `5efd561b61ff6ea822f4111aa6fbaab43d589e8930c96974682c32b7270e68b3` | 78803 |
| Saved normal trace analysis PASS; 0 new simulation | `results/fft_config_analysis_001/FFT_CONFIG_RECEIPT.json` | `be2e5df99639e6eab19f872c98a17806aafe41c1a972c2f71f2300f6041bb57b` | 12096 |
| 2 actual idle XSim cases; outer analysis FAILED | `results/fft_config_idle_001/FFT_CONFIG_RECEIPT.json` | `64e767f4fe3a00da4f680445b871a30bc57dea2d6116a04835f699c70c82f492` | 71312 |
| Saved idle trace analysis PASS; 0 new simulation | `results/fft_config_idle_analysis_001/FFT_CONFIG_RECEIPT.json` | `3140c4149aa083e01db9563968474b1550f8a55de05530d499c20339bf6d7ada` | 8618 |
| 2 grids / 24 Ethernet frames / same tap bytes | `results/fft_config_analysis_001/CONFIGURED_PATH_QA.json` | `333675b6b29925bed790f141c9922d7079c7c616ca1f523daecf9bc7b78dd35f` | 19202 |
| Zero-input START faults, no completion | `results/fft_config_idle_analysis_001/CONFIGURED_IDLE_QA.json` | `0fec9cf78a08fd8c35bfcfa15d348cee122357d1c377579de6fff3e54cf38bcc` | 2652 |
| 408 Host regression initial identity errors preserved | `results/HOST_NETWORK_TESTS_057.json` | `156537396443e7e097ff9b903b71496fbddacf196f5e675613479b89ca53ee31` | 627 |
| 408 Host / localhost regression PASS | `results/HOST_NETWORK_TESTS_058.json` | `cb8e7ef676487b2c21bcb2297bb78244a7dc13be0079e42a69ad6515ccaa3cb1` | 252 |
| 392-source post-execution seal | `results/fft_config_validation_001/CURRENT_SOURCE_ARCHIVE.json` | `709b86696a1f3fc85c54a3b9ae77a83d3b66a4ff62266920ab23a77129b99fc7` | 170905 |
| 392 sources / 530 terminal / 20 wait witnesses audit | `results/FFT_CONFIG_FINAL_AUDIT_001.json` | `17626567729737009191aab39c74994cf9a6019df68b6560edb798d9dcc6875d` | 113979 |

Actual002 executed 14 guard + 4 full-path cases with the vendor converter and original81 VHDL FFT. Two completed grids / 24 frames match the same-run tap bytes after Host reverse-order reassembly; the third reservation epoch2 / sequence2 aborts after1018 source words. Configuration fault asserts data reset, so the current fault-bank epoch is3, not the aborted reservation epoch. The aborted-epoch register itself was not exported.

Additional idle001 executed2 new cases with zero ADC input. Locked write or0.3ns RF config reset causes FATAL START response, RUNNING0 and zero source / Ethernet completion. START_ACK is a command-response marker and coexists with FATAL; Host Binding rejects it. Both original outer receipts remain FAILED for their analyzer assumptions; analysis001 and idle_analysis001 use pinned saved traces, start0 new simulators and preserve all original receipts. First001 missing-XPM elaboration and Host057 three historical-source identity errors remain saved.

392 sources = 374 prior unchanged / 7 explicit edits / 11 additions. Six managed jobs provide20 matching wait witnesses;530 registry rows are STOPPED_WITNESSED, owned0. Vendor simulation libraries88pins in successful actual jobs; all current executed DUT/testbench inputs match their archives. Unit-suite source seal is post-execution, not a retroactive prelaunch pin.80 shared hashes / 6 historical descriptors / 3 protected dirty files / P3 / guard / native / 14 inherited generated post hashes remain unchanged; inherited preimages remain UNKNOWN.

New configured composition has no OOC / physical clock-reset / full CDC / routed timing qualification. Earlier full004 mapping applies to its prior source revision. Generated clock annotations include catalog defaults; simulation model10ns control is not actual PS binding. No CRC / RF / deployment / board / NIC operation, native12TB / 25ms limits unchanged. Goal ACTIVE. See [FFT_CONFIG.md](FFT_CONFIG.md).


## Configured RX OOC / complete scoped bundle coverage (2026-11-13)

| Evidence | Path under project | SHA256 | Bytes |
| --- | --- | --- | --- |
| Configured full FFT/vendor converter OOC | `results/configured_rx_synth_001/CONFIGURED_RX_SYNTH_RECEIPT.json` | `6b3b61b594addd7c1369a170803894b3a4e02a849d179b04b4ea57e70b954e6a` | 48504 |
| First review source/destination cardinality FAILED | `results/configured_rx_cdc_review_001/CONFIGURED_RX_DCP_REVIEW.json` | `e728d185e6d61dc807547c5656426507288a119ebc7d08d5e69fcf50cd0bd475` | 10558 |
| Second review constant-fanin method FAILED | `results/configured_rx_cdc_review_002/CONFIGURED_RX_DCP_REVIEW.json` | `b857d948552d3802d766332a051354d5aa37cfeee247ac20dbae6af2fd3c271d` | 10826 |
| Current same-DCP net/timing/constant review | `results/configured_rx_cdc_review_003/CONFIGURED_RX_DCP_REVIEW.json` | `a8186bf4ece42ca353e783f2df7fa66d63106683294a0fd5267211645d0d55cc` | 13645 |
| Actual INIT and vendor-source mapping audit | `results/configured_rx_synth_validation_001/MAPPING_AUDIT_001.json` | `3e376809d47bd7673d9bdfdc8ce4638b9759a12089351168959fc784fd2ecf27` | 9974 |
| Mapping / per-source and per-destination summary | `results/configured_rx_synth_validation_001/RESOURCE_REVIEW_001.json` | `7b4e5014d69210e10460e1f585217888b400bf2d96759779c4c13400905917ce` | 3766 |
| 418 Host / localhost regression | `results/HOST_NETWORK_TESTS_059.json` | `b71b452cf8f6028e07fb4dc7ee751e58c5d6340c405217168a5fce2dff90dadb` | 252 |
| 395-source post-execution seal | `results/configured_rx_synth_validation_001/CURRENT_SOURCE_ARCHIVE.json` | `f0777da258d779618d1ce80decd0300462a069e6ed123c07791bf964e3afb893` | 175060 |
| 395sources / 538terminal / 8matching waits audit | `results/CONFIGURED_RX_SYNTH_FINAL_AUDIT_001.json` | `3cd5f34caa33a6a7c2a3364a7ee287eab513b99bcb2029cd3de9f4137c2753ed` | 87459 |

Configured OOC001 maps the current FCG1 converter/guard/reset adapter plus full81VHDL FFT/RXS1/Ethernet:13430LUT /29326FF /59RAMB36+12RAMB18=65tiles /36DSP /blackbox0.10 INIT0 FDPE events and45 mapped guard output FF INIT0 are verified despite8 retained Synth8-11014 declaration warnings; compiler Critical Warnings0. Converter/infrastructure vendor HDL bytes match prior simulation generation.

Review003 reads the same pinned DCP, without resynthesis or IP generation.26 scoped first-stage exceptions /10 timed bundles /71 audited receiving stages. Actual source1942 -> timed destination1956, including14 RF-bank aliases proven by common Q/D net identity;418 remaining destinations have explicit GND/VCC leaf-driver evidence. All2374 destinations are accounted for. RF bundle now622/1024, not historical621.48903 normalized cell/type/INIT rows identical before/after.

Critical0 retains CDC-6 Warning1 /CDC-15 Warning12. Unplaced model WNS+0.324ns /WHS+0.033ns,268 input /381 output ports without IO delay, no HD.CLK_SRC /physical clocks-reset /PNR qualification. Initial review001 saved224 timing witnesses before cardinality assumption failed;002 saved860 before all_fanin omitted a constant driver. Both FAILED receipts and absent reviewed DCPs remain preserved. One synthesis only; all reviews reuse that DCP.

418/418 Host/localhost PASS;395sources=389 prior unchanged /3 explicit entry-test edits /3 additions. Four managed jobs provide8 matching wait witnesses;538 registry rows STOPPED_WITNESSED, owned0. Original RTL and completed20-case FCG1 XSim inputs remain unchanged and no XSim rerun; native12TB/25ms and binary,80shared hashes /6 historical descriptors /3 protected dirties /P3/guard/14 inherited generated post hashes unchanged. Unit source seal is post-execution, not retroactive prelaunch identity. NewRF/deployment/board/NIC/CRC0. Goal ACTIVE; next is physical platform source/reset/address/endpoint audit and isolated integration. See [CONFIGURED_RX_SYNTHESIS.md](CONFIGURED_RX_SYNTHESIS.md).


## Reference platform / original MAC replay / explicit drain gap (2026-11-13)

| Evidence | Path under project | SHA256 | Bytes |
| --- | --- | --- | --- |
| Platform source audit, no Tcl execution | `results/platform_mac_001/PLATFORM_SOURCE_AUDIT.json` | `3e773f1822f7614dcbfcbb6c93fcc5bd904a054a05b2907c791a33488a1f8de4` | 32129 |
| Original MAC replay4-case execution | `results/platform_mac_001/PLATFORM_MAC_RECEIPT.json` | `79638b9fbf4bd0bcf4435ddb83d8be59c53f26f9d54f9c63730ef1f48dc707e2` | 14795 |
| 24 saved Ethernet frames with FCS | `results/platform_mac_001/PLATFORM_MAC_QA.json` | `2bab08480d14d851cb55788266034de114b11f45713b3f8b3fa707f2760e44db` | 20740 |
| Actual ingress / XGMII frame identity and tail | `results/platform_mac_validation_001/MAC_BOUNDARY_AUDIT_001.json` | `3be9205ffb783cd5d3f2cbfeba59a0124e57bb0e7cf450515d39d30da103401d` | 29457 |
| SDK source spans / unassigned new windows | `results/platform_mac_validation_001/SDK_SOURCE_MAP_001.json` | `752de7476ad58ebeb348bbbfa9b8a4448ecf47a6cfa5b6b33fa4e95e2fc75b46` | 11560 |
| Read-only Host MTU snapshot | `results/platform_mac_validation_001/HOST_NETWORK_SNAPSHOT_001.json` | `884c03456695ef0ef3f27d1bcbd54c214b50d19bc0bd9ed6fc1977ae4fa6aa62` | 950 |
| Historical P3 source/DCP lineage preserved | `results/platform_mac_validation_001/BASE_PLATFORM_LINEAGE_001.json` | `ca618323f8df4df3d2709018aae4c74f667a99d3aa4cb606b02fd37bde35548e` | 11459 |
| Proposed platform contract, not elaborated | `results/platform_mac_validation_001/PLATFORM_INTEGRATION_CONTRACT_001.json` | `937bc6151fbf8f16c7869e4cd213856c390ff6ccc2ee5681599c14852112e04d` | 4036 |
| 426-suite historical current-pin FAIL preserved | `results/HOST_NETWORK_TESTS_060.json` | `4edd9e5702a37777324d41efc57ec257f3dc66953e12a4baa5aa747428477aa5` | 381 |
| 427-suite missing archive-path FAIL preserved | `results/HOST_NETWORK_TESTS_061.json` | `19a761121d0b92e799b32117fd86c2970fc10b4a488870c3edc313e059502cc6` | 381 |
| 427 Host / localhost current PASS | `results/HOST_NETWORK_TESTS_062.json` | `fc492da969e55ceec7b1c7927b2556a07208b71c2f3ae9cca3a1b50ceee8c140` | 252 |
| Host062 source / entry / Python prelaunch pins | `results/platform_mac_validation_001/host_regression_062/INPUT.json` | `cb82cb4e9a39c5457eab15a3802d484722e7f5255b54b91726d311bf7aaa4a62` | 54818 |
| Host062 exact source postcheck | `results/platform_mac_validation_001/host_regression_062/SOURCE_POSTCHECK.json` | `3422a5befbcebb34ebddd0861d5ec6cda10ac74d9dab4ac3e482a7ab1c5f8e87` | 340 |
| 409-source final source seal | `results/platform_mac_validation_001/CURRENT_SOURCE_ARCHIVE.json` | `1572d264a452325a8098fab70f6e709335cdee65f8efdcfeedba3a46e2173518` | 178903 |
| 409sources / 542terminal / 4matching waits audit | `results/PLATFORM_MAC_FINAL_AUDIT_001.json` | `97cd53a69f727639eab050becdc3bf614bf7289e02ccfddb85659ffb21f5d780` | 79004 |

20 reference platform/SDK/MAC sources pinned;31 declared addresses checked per address-space, reference FFT0xB0007000/4096 and new RXR1/ISQ1 windows UNASSIGNED. ADC uses clk_out2, old capture buffer uses DAC clock; output-ready ports declaration-only and legacy wr_en/rx_init gates are retained source observations. Source Tcl/project not executed/opened. Historical P3 actual-final-source11 /input8 pins and routed DCP550d367c58a1dfa2130bb78158cd79014a2c7a4ed597c1c102dc88c69c3e1ed4 match; actual deployed BOOT remainsUNKNOWN. Exact P3 RX/platform boundaries have not yet been queried from that DCP.

Original same-width64 MAC actual XSim4 cases PASS.24 saved synthetic FFT frames /24888beats -> actual MAC input and XGMII identical bytes,24 correct Ethernet FCS. Added bad-TUSER replay and constructed17000B oversize remain separate:26 AXI frames,24good/1bad/1overflow,24wire frames. Last normal input LAST52800 vs actual TERM53745:945 model cycles /6.048us; explicit input ordinal/full bytes bind the frames. No RXR1 STOP command in this simulation, actual STOP response timing NOT_MEASURED. START lane0 only; lane4,PTP,width adaptation,32bit,PHY/PCS/PMA not covered.

Read-only Host snapshot physical interfaces MTU1500; long RXM1 needs IPv4MTU8348, fronthaul not selected and NIC unchanged. Candidate TEST-NET endpoint is not physical binding. Whole-frame arbitration/owner queue/MAC drain and joint RXR1 STOP remain PROPOSED_NOT_ELABORATED, no top/overlay generated.

Current427/427 Host/localhost PASS.060 retains one historical source-vs-current assertion FAIL;061 retains a missing fixture-archive path ERROR.062 prelaunch source/entry/Python pins, matching local wait and postcheck prove409 sources unchanged across that run. Historical checkpoint save/resume AST unchanged; old lifecycle manager/checkpoint evidence stays bound to retained byte identities.409 inventory entries =391 prior unchanged /4 edited child sources /14 added pins (6 child sources plus8 existing external reference files).542 global registry rows STOPPED_WITNESSED,4 new matching owned waits,owned0;3 local Host-suite waits are separately recorded, not retroactively registered as global actors.80 shared hashes/6 historical descriptors/3 protected dirties/P3 guard/native/14 inherited generated hashes preserved. No full FFT rerun/RF/new CB-TB CRC/deployment/board/NIC changes; native12TB/25ms unchanged. GoalACTIVE. See [PLATFORM_INTEGRATION.md](PLATFORM_INTEGRATION.md).


## RXR1 MAC owner-drain / pinned P3 query

三個main情境在同次RXR1／RXS1／原serializer／原MAC完成，另修正unit取樣點後只重跑14個unit cases。全部屬Host／saved synthetic inputs，無新FFT／RF／CB-TB CRC。原FAILED與先前MAC replay保持；此輪不是full FCG1/FFT/MAC或physical platform資格。細節見[MAC_OWNER_DRAIN.md](MAC_OWNER_DRAIN.md)。

| Evidence | Status / scope | Bytes | SHA256 |
| --- | --- | ---: | --- |
| [P3 DCP read-only query](../results/p3_boundary_query_001/P3_BOUNDARY_RECEIPT.json) | FAILED; sd_fec license before boundary query | 3943 | `e423a1c106237c23cc8268eff082d2a79bb5f726c6df5ee8b395c14d1aa88e36` |
| [P3 license / embedded metadata limit](../results/p3_boundary_validation_001/P3_QUERY_LIMITATION_001.json) | BLOCKED_IP_LICENSE_BEFORE_QUERY | 4064 | `bfebc43ee1e849088b0dbf3b425675866bfc752116ec67f0c89442d6bd2a93fc` |
| [First owner campaign](../results/mac_owner_001/PLATFORM_MAC_RECEIPT.json) | FAILED; XSim kernel startup, no RTL scenarios | 18986 | `97a1abc3fe7e833f6148c5a8c542eb256b79a184c92b6b2b647909ffd1b28759` |
| [Same-run RXR1 / MAC campaign](../results/mac_owner_002/PLATFORM_MAC_RECEIPT.json) | outer FAILED; main3 PASS, separate unit fixture sampling failed | 29326 | `604559004a4191f9ee49d163efa347c92def81cdf1ba0298ec8943963d89b35b` |
| [Corrected owner units only](../results/mac_owner_units_001/PLATFORM_MAC_RECEIPT.json) | PASS14; completed main not rerun | 12401 | `5a9a4570e9f886a30cee7f1ead628ba3fff757afc6b9402c97f51ed245383ba3` |
| [Saved main analysis](../results/mac_owner_analysis_001/SAVED_MAC_OWNER_ANALYSIS.json) | PASS; new XSim0 | 5968 | `d9fd618b605a53bb6239805ee190bd6234833bc038092f930705c48a33c8cd4b` |
| [Owner bytes / FCS / STOP banks](../results/mac_owner_analysis_001/MAC_OWNER_QA.json) | PASS; RX24 / legacy24 / FCS48, CB-TB CRC0 | 29747 | `11d2d6aef7b3cd4a18280584199431e7683fcae915ee9ba05bd3f8d0462a3bcc` |
| [Integration contract](../results/p3_boundary_validation_001/MAC_OWNER_INTEGRATION_CONTRACT_001.json) | isolated RXR1/MAC PASS; physical integration pending | 3222 | `7e4071f174796517c9743f036067dd5597c80dae833e208499dc54091cb06075` |
| [Host / localhost regression063](../results/HOST_NETWORK_TESTS_063.json) | PASS437/437 | 252 | `275e9e79bcad8c0f891458259b9a32c81d2a8917709ed312ca7b8836c12d4f80` |
| [Final source / process audit](../results/MAC_OWNER_FINAL_AUDIT_001.json) | PASS;417sources /558terminal /16matching waits | 87510 | `0a85bcb9fc210d8feacd6a9a459e98093683187e4a27ca7f264726719af2fca8` |


## MAC frame / head progress deadlines and scoped OOC

New RTL version on saved synthetic FFT words; main3 / unit25 / timeout-bank2. Timeout banks use held-idle XGMII with no original MAC/FFT/RX payload. Resource synthesis includes RXR1/RXS1/serializer/owner, with MAC/FFT external; one synthesis, two same-DCP reviews. Failed review budget method and fixture compile are preserved. No RF/board/deployment/NIC operations; complete goal remains ACTIVE. Details: [MAC_DEADLINES_OOC.md](MAC_DEADLINES_OOC.md).

| Evidence | Status / scope | Bytes | SHA256 |
| --- | --- | ---: | --- |
| [New deadline RTL / same-run MAC](../results/mac_deadline_001/PLATFORM_MAC_RECEIPT.json) | PASS main3 + units25; RX24 / legacy24 / FCS48 | 35064 | `9f8583dd008e318cf7228740e01ed9cbcf4b40378f38510e16883de652b58447` |
| [Exported owner / deadline units](../results/mac_deadline_001/MAC_OWNER_UNITS_QA.json) | PASS25, including11 deadline cases | 18294 | `b7ce8c12f36fea8b44a030fc1ae185bf28961285fcccab1f0e71853ca21c7512` |
| [Timeout bank first compile](../results/mac_deadline_banks_001/PLATFORM_MAC_RECEIPT.json) | FAILED fixture declaration; no simulation | 14464 | `2de91d239592ef7f5d5b4af9f39b544ce45a3628a4cb993103e7b42248c5ba86` |
| [Timeout to RXR1 STOP fatal banks](../results/mac_deadline_banks_002/MAC_DEADLINE_BANK_QA.json) | PASS2; selected RX0, original MAC0 / FCS0 | 4231 | `e803ee023e7d8f70ea7b44d768afc4d22d380460bef0c530806680b3ba8a2323` |
| [Owner OOC resource mapping](../results/mac_owner_synth_001/MAC_OWNER_SYNTH_RECEIPT.json) | RESOURCE_PASS_CDC_REVIEW_REQUIRED; MAC/FFT external | 10724 | `c6018ff5f6479c78660afe0fe478b4594e42d75efd19ac3264cafc3437713fd4` |
| [Mapped INIT / warnings / resources](../results/mac_deadline_validation_001/MAC_DEADLINE_MAPPING_001.json) | INIT0 observed; six warnings retained;5152LUT/12273FF/52BRAM | 33901 | `61073b905ba8b58e24af93cbbd6c193940051614268d66a7daca01b742a4c7af` |
| [First same-DCP review](../results/mac_owner_cdc_review_001/MAC_OWNER_DCP_REVIEW.json) | FAILED review budget method;1248 partial paths | 8105 | `da414c9adca3fecd652a010616afcaf4122aecb612eb4f88611a6cda73fec1a7` |
| [Corrected same-DCP review](../results/mac_owner_cdc_review_002/MAC_OWNER_DCP_REVIEW.json) | CONSTRAINT_REVIEW_PASS_PHYSICAL_UNQUALIFIED;2272 paths | 10849 | `fc82a8bddd93805ce77eb9ea2ac1f44b0eff002c2526510d1c175764715d9d3d` |
| [Deadline / OOC summary](../results/mac_deadline_validation_001/MAC_DEADLINE_SUMMARY_001.json) | Critical0;CDC-6 warning1 / CDC-15 warning2260 retained | 4498 | `5fedd7675d2f787679c7ac36519f437b6c343786172b3f44aeab18afb0ec4492` |
| [Integration contract](../results/mac_deadline_validation_001/MAC_DEADLINE_INTEGRATION_CONTRACT_001.json) | physical/full FFT-MAC/SDK pending | 2978 | `adcde6e215f672248955008d029dca5d75db46adfafc03a989b93b4eeb4e0399` |
| [Host / localhost regression064](../results/HOST_NETWORK_TESTS_064.json) | PASS452/452 | 252 | `ae1308ea3247ff4455c3f2c72840ee7b8acb6289c894e67fa9d7fa24c013688e` |
| [Final source / process audit](../results/MAC_DEADLINE_FINAL_AUDIT_001.json) | PASS421sources /576terminal /18matching waits | 94416 | `1a2a98ccb1d00deca43cab83cc2741d444a7c24211d92480e62fa89ad0a5ddeb` |

## Configured complete FFT and MAC, same-run integration

Fresh synthetic FCG1/full FFT/RXR1/serializer/owner/original MAC simulation. Details: [CONFIGURED_MAC_INTEGRATION.md](CONFIGURED_MAC_INTEGRATION.md). Two complete grids,49 wire/FCS, one aborted partial grid, actual bad drop1. No new RF or CB/TB CRC, board/deployment/NIC0; physical integration pending. Original complete simulation retained while a later legacy saved-idle oracle compatibility correction is separately bound.

| Evidence | Scope/status | Bytes | SHA-256 |
|---|---|---:|---|
| [Fresh full configured FFT/MAC execution](../results/configured_mac_001/CONFIGURED_MAC_RECEIPT.json) | PASS6; synthetic complete FFT and actual MAC, no RF | 76202 | `7c9073e8ec83952f72217fed976acfdcbae8b9132f958caf728f10a000c024f6` |
| [Independent bytes/identity/FCS analysis](../results/configured_mac_001/CONFIGURED_MAC_QA.json) | PASS2 grids /24 RX +25 legacy /49 FCS | 47465 | `94cda688ba34ec6b6d44e42c3175ec568801fd3c4f1aeef36fa8febf6b2053ad` |
| [Literal FFT/tap composition binding](../results/configured_mac_validation_001/FFT_TAP_COMPOSITION_BINDING_001.json) | PASS2822-byte block equal | 1646 | `5780421d489820374b5dfbe62cfea2e20016c78c86656c98a7325d98a6d082cd` |
| [Prior synthetic vector comparison](../results/configured_mac_validation_001/FFT_SAVED_VECTOR_COMPARISON_001.json) | PASS2 fresh raws exact same bytes; historical claims unchanged | 1975 | `8e84ea1ad6263b901f1fd2e88c01514b6a3bf125d9d38620bf3f932fa124227c` |
| [First Host regression065](../results/HOST_NETWORK_TESTS_065.json) | PASS462/462 before compatibility correction | 252 | `b18319e6ab1a4e21e779cb15784ad464d044b854046137f49be60edb29717d12` |
| [First source/process audit](../results/CONFIGURED_MAC_FINAL_AUDIT_001.json) | PASS427sources /581terminal; prior entry | 77637 | `166160008c92f6139680ad12499fcfa599ac412a1ec9acb1c601d3e4ab56ac0d` |
| [Saved idle compatibility analysis](../results/configured_mac_compat_idle_001/FFT_CONFIG_RECEIPT.json) | PASS2 retained idle traces, no new simulation | 8685 | `e0fe68e4d512b477400995bed5da1cc4b1a909ef0b90813b6ff9395af781646c` |
| [Entry compatibility change binding](../results/configured_mac_validation_001/ENTRY_COMPATIBILITY_CHANGE_001.json) | Separate executed MAC entry and current legacy oracle selection | 1676 | `89f9e4dd5de39bcf6c075b989fd603b91c14f816a2971851821906a5aac78340` |
| [Final Host regression066](../results/HOST_NETWORK_TESTS_066.json) | PASS463/463 | 252 | `d6a3ecf3b1d66109b2bd57224364c7a9127366eba0092424bd78dc856255f24c` |
| [Final source/process audit002](../results/CONFIGURED_MAC_FINAL_AUDIT_002.json) | PASS427sources /582terminal /6matching owned waits | 79130 | `0299dec91e1feffb70653cede641378b251447cdd9ffcfcdc74dff84550cf66a` |
| [Final current source seal002](../results/configured_mac_validation_001/CURRENT_SOURCE_ARCHIVE_002.json) | Host066 pre/post pins; actual XSim archive separately retained | 192909 | `d8d091056e40f52a650428e9c8d521d1bc2b893326c8756862267ed1e5db0887` |
| [Proposed staged board validation](../results/configured_mac_validation_001/BOARD_VALIDATION_PLAN_001.json) | PROPOSED_NOT_READY_FOR_BOARD; no authority | 3933 | `8a98f9c8adf52554bf4ee0c9b017145958e1ddd8b4ad2574712b6556536ec7ce` |

## Full configured FFT and original TX/RX MAC OOC

One synthesis; two same-DCP reviews; no new XSim/CRC/RF. Post-mapping query failures preserved while complete inventory/type/INIT stays identical. Details: [FULL_MAC_XGMII_SYNTHESIS.md](FULL_MAC_XGMII_SYNTHESIS.md). Reference RX uses a recovered PHY clock; subsequent source audit found `clk=phy_tx_clk`. Actual P3 clock identity, routing and RF remain unqualified.

| Evidence | Scope/status | Bytes | SHA-256 |
|---|---|---:|---|
| [Complete mapping with retained post-DCP query failure](../results/configured_mac_synth_001/CONFIGURED_MAC_SYNTH_RECEIPT.json) | FAILED postcheck; actual full resource DCP retained | 52171 | `b9d3d6e86721c4b792bd3e96a2f906992edb1bcc2f8865ccd39131eba6d27280` |
| [First same-DCP diagnostic review](../results/configured_mac_cdc_review_001/FULL_MAC_DCP_REVIEW.json) | FAILED unused hierarchy clock alias check;372partial net witnesses | 5009 | `3aefc4c245fd88006754d5b6656c08a33fb6b801ddd564f3f2e6c07b0a05fae1` |
| [Completed same-DCP scoped review](../results/configured_mac_cdc_review_002/FULL_MAC_DCP_REVIEW.json) | PASS371nets /1254C-pins /1949sources /2374destinations | 13917 | `de2973d59c9c7beadc194cc6591ffcb9341b65b669ba1e5e751d8bdecc68dd78` |
| [Mapped resources and INIT/warnings](../results/configured_mac_synth_validation_001/FULL_MAC_MAPPING_SUMMARY_001.json) | 15799LUT /30753FF /74BRAM /36DSP;14warnings retained | 48335 | `c20f2f41f8ede35ed80386ec55a2648dc87e18dffd7af79f03eb23fc0614e90c` |
| [Reference versus model MAC clocks](../results/configured_mac_synth_validation_001/MAC_CLOCK_BOUNDARY_CONTRACT_001.json) | Historical port-name audit; subsequent source alias correction below; actual P3 UNKNOWN | 2560 | `ad600ae8fda4d473d14faf62f20a6b175ad4ad2252c6d1eaf353abaf0970f816` |
| [User-requested .gen inspection](../results/configured_mac_synth_validation_001/P3_GEN_INSPECTION_001.json) | 9XML sd_fec@2018.04;186project gen files /noDCP,HWH; block not resolved | 13608 | `3784ed73a4fa3dee02113178e28be71e7c933c037b3a45248188e7682eb4318b` |
| [Host regression067](../results/HOST_NETWORK_TESTS_067.json) | PASS473/473 exact pre/post431 source map | 252 | `f31a827846df7972055738d531dff3db1a89a73d2d11d644e2a1ea74942dec55` |
| [Full MAC final source/process audit](../results/FULL_MAC_SYNTH_FINAL_AUDIT_001.json) | PASS431sources /588terminal /6matching waits | 87745 | `2211beff3ea49d9587ef351aa63a19ac21e7b528c539b6e471bb4954973002b2` |
| [Final full MAC source seal](../results/configured_mac_synth_validation_001/CURRENT_SOURCE_ARCHIVE.json) | Actual synthesis/review method versions separately archived | 197453 | `4d1244ae6c2b0110736207a20bd3a1ae43b66ebf712b189c4fb3a05958dcdc09` |

## Actual SD-FEC checkout and one read-only P3 retry

License checkout and pinned routed DCP open succeeded. Boundary query failed on raw-name object handling; FAILED receipts retained. Correction is verified only in an offline API model. Original one-retry budget consumed; extra read-only open awaits explicit authority. Reference source declares `clk=phy_tx_clk`; actual P3 clock identity remains UNKNOWN. Observer draft is uncompiled and not integrated. Details: [SDFEC_P3_DIAGNOSTIC.md](SDFEC_P3_DIAGNOSTIC.md). No synthesis/XSim/CRC/RF/board/deployment/NIC operations.

| Evidence | Scope/status | Bytes | SHA-256 |
|---|---|---:|---|
| [Initial lmutil ELF-loader failure, no checkout started](../results/sdfec_license_diagnostic_001/DIAGNOSTIC_FAILURE.json) | LMUTIL_NOT_STARTED_MISSING_ELF_INTERPRETER | 862 | `235fd4bb10068829ecf6a1f72f6add2f6afbcd0772bd9024cbd322db86a180ba` |
| [Actual SD-FEC checkout diagnosis in explicit child context](../results/sdfec_license_diagnostic_002/LICENSE_DIAGNOSTIC.json) | LMDIAG_PERMITTED_READY_FOR_SINGLE_READ_ONLY_P3_RETRY | 9866 | `0f1d0a60c9b5e61016483c5001e08737ed4be2290aa2255b2e44e81243611e4e` |
| [Only authorized P3 retry: open succeeded, query method failed](../results/p3_boundary_query_002/P3_BOUNDARY_RECEIPT.json) | FAILED | 4189 | `7127cfa8f2085491a0cdbb277dfb6b50afa7bca6194dc7a4ef7c633cd196e510` |
| [Typed-object inventory contract mock, not Vivado](../results/sdfec_license_diagnostic_002/query_contract_mock_002/QUERY_CONTRACT_QA.json) | PASS | 4749 | `9ef6aa4cdb57f7b3048f902faff5e68e2fbf6dc6694b307f946fa8ca0c04cf73` |
| [Concrete corrected query awaiting extra one-open authority](../results/sdfec_license_diagnostic_002/P3_QUERY_CORRECTION_PLAN.json) | CORRECTION_MOCK_VERIFIED_AWAITING_ADDITIONAL_OPEN_AUTHORIZATION | 2233 | `cdc12f6699ea3e5f2ff5e28ebf74406f102e5fc706515142b2cb1c0a54c9209d` |
| [SD-FEC/P3 diagnostic and reference alias summary](../results/sdfec_license_diagnostic_002/DIAGNOSTIC_SUMMARY.json) | LICENSE_VALID_AND_P3_OPEN_SUCCEEDED_BOUNDARY_QUERY_METHOD_FAILED | 3797 | `2e8e49522d46aa8ea4254b11b05f7365ecc922d6869932d0403d0d72540c6db9` |
| [Host regression068 477/477](../results/HOST_NETWORK_TESTS_068.json) | PASS | 252 | `660d0f90526612ebc8de0fc6fb914c621397f8151eda19fd48a4b955270c9383` |
| [SD-FEC/P3 diagnostic final source/process audit](../results/SDFEC_P3_DIAGNOSTIC_FINAL_AUDIT_001.json) | PASS_DIAGNOSTIC_EVIDENCE_BOUNDARY_QUERY_UNAVAILABLE | 83881 | `d6cc8dd3ec6ebf9a93710208a4caab3d79e7987b1a04c4d4c4ac35c3a8d6417d` |
| [Current source seal including uncompiled observer WIP](../results/native_mac_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 196517 | `48c67c5a6b820f87d907e0bd7c07d790246850418d2c03890d8f2355e746d580` |

Final source seal after test-file whitespace cleanup; prior Host068/audit001 remain historical. No extra P3 open.

| Evidence | Scope/status | Bytes | SHA-256 |
|---|---|---:|---|
| [Final Host069 477/477 after test-file whitespace cleanup](../results/HOST_NETWORK_TESTS_069.json) | PASS | 252 | `660d0f90526612ebc8de0fc6fb914c621397f8151eda19fd48a4b955270c9383` |
| [Final diagnostic source/process audit002](../results/SDFEC_P3_DIAGNOSTIC_FINAL_AUDIT_002.json) | PASS_DIAGNOSTIC_EVIDENCE_BOUNDARY_QUERY_UNAVAILABLE | 83889 | `284125564722df775be607cf7f3ff842634f2857a16838d08c6c02cb7fcce05b` |
| [Final current source seal002, observer remains uncompiled WIP](../results/native_mac_validation_001/CURRENT_SOURCE_ARCHIVE_002.json) | PINNED | 197465 | `52f5c670eba6520e8f075376612db2379efb8ae8cf18db2821c33c10c1fa0bee` |

## Host-driven FCG1 configuration control

14 callback-model tests and four archived-artifact checks; four actual Host/AXI converter/guard/original VHDL slave cases. First fixture FAILED with AW/W timeout despite Host markers and simulator rc0; fresh002 fully PASS. No FFT input, CRC, RF, board, deployment, DCP open or synthesis. Actual late SEAL B is retained without adoption; deadline-time AXI handshake state NOT_CAPTURED. Details: [FCG1_HOST_CONTROL.md](FCG1_HOST_CONTROL.md).

| Evidence | Scope/status | Bytes | SHA-256 |
|---|---|---:|---|
| [First Host FCG1 fixture retained failure](../results/fcg1_host_001/FCG1_HOST_RECEIPT.json) | FAILED | 37903 | `8799300321c5722a8c2f7832536811ba688e421c932ed24c7283d8bbf05bb03f` |
| [Actual Host-to-FCG1 converter/guard/VHDL four cases](../results/fcg1_host_002/FCG1_HOST_RECEIPT.json) | PASS | 35549 | `caa5ebaf403fcd6067d665517edb874e88e1059a9c89caa67de5d6e3b951d1ab` |
| [Four actual FCG1 Host cases and durable barriers](../results/fcg1_host_002/FCG1_CONTROL_QA.json) | PASS | 24529 | `0205ce77aa6cfecaefc5ec99888f78d466a5dbec531d3ad4602ad4410bdf089b` |
| [FCG1 Host integration summary and late reply boundary](../results/fcg1_host_validation_001/FCG1_HOST_SUMMARY.json) | PASS_HOST_CONFIG_ACTUAL_AXI_PHYSICAL_PENDING | 5273 | `da4b4fee38c3bfb1f7dcb0b96f88b20191c432094053efbebcd9cdad4e5a5875` |
| [Host regression070 495/495](../results/HOST_NETWORK_TESTS_070.json) | PASS | 252 | `17d8f6a9c8fe92b25e693dfad9279413deaa45c2e1b4b69ba3d935ea33b87490` |
| [FCG1 Host final source/process audit](../results/FCG1_HOST_FINAL_AUDIT_001.json) | PASS_FCG1_HOST_CONTROL_ACTUAL_AXI_PHYSICAL_UNQUALIFIED | 104601 | `ce6c5510debefccc1a191dad5a2ccc32d7fae3f1c86363fade9f450f5e47d479` |
| [Current Host070 source seal](../results/fcg1_host_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 199900 | `08cb94d829101366b692823040c228541ce82986331080035bccb0f35438a168` |

## Same-run Host configured full FFT and MAC

Actual Host controls both FCG1/RXR1 AXI windows; two received raw grids match same-run tap bytes,24 RX +2 legacy /26 wire FCS,9 banks and two final-TERM STOP fences. Third epoch2/sequence2 abort retains1045 selected words without new packets; cancel/data-hold are not RF stop. First before-input failure and second internally misclassified stop are retained with separate correction. No new DCP/synthesis/IP generation/CB-TB CRC/RF/board/deployment/NIC. Details: [CONFIGURED_HOST_CONTROL.md](CONFIGURED_HOST_CONTROL.md).

| Evidence | Scope/status | Bytes | SHA-256 |
|---|---|---:|---|
| [First configured Host run before-input timeout-limit failure](../results/configured_host_001/CONFIGURED_HOST_RECEIPT.json) | FAILED | 70720 | `fd268c147c40d9ac6437a12d847e18a6c2ca9ddd78139b609b3fafcca825faff` |
| [Second configured Host run original misclassified stop receipt](../results/configured_host_002/CONFIGURED_HOST_RECEIPT.json) | STOPPED_BY_REQUEST | 69724 | `6a4d402ffb6927d9b164235ebf1222212f7ea8f6cb9c22741c57f9f028e6da9c` |
| [Second run classification correction, originals preserved](../results/configured_host_validation_001/CLASSIFICATION_CORRECTION_002.json) | FAILED_FIXTURE_WALL_DEADLINE_NOT_OPERATOR_STOP | 1562 | `f96cf2b29b0b168ad8f55ea49a2a9f61f6b969ffd99413735162cdfa6c80a43e` |
| [Actual same-run Host config/full FFT/RXR1/original MAC](../results/configured_host_003/CONFIGURED_HOST_RECEIPT.json) | PASS | 69901 | `697065e9443e97ca137dedc76b9570ef3b5c0f405b56b5dc0d68ea648bd5c00d` |
| [Independent same-run wire/FCS/banks/received raw analysis](../results/configured_host_003/CONFIGURED_HOST_ANALYSIS.json) | PASS_SAME_RUN_HOST_CONFIG_FFT_MAC_AND_RECEIVED_BYTES | 15059 | `23df89b3d47562a28f9314bcde03e88f2c7663b0bd0dfbd9f22104162896cbac` |
| [Host regression071 513/513](../results/HOST_NETWORK_TESTS_071.json) | PASS | 252 | `6317a31f0a3af6f276e2b767b1781ab921ab747837b3879d68fe16c0e71adfe3` |
| [Configured Host final source/process audit](../results/CONFIGURED_HOST_FINAL_AUDIT_001.json) | PASS_SAME_RUN_HOST_CONFIG_FFT_MAC_PHYSICAL_UNQUALIFIED | 122267 | `9662f3d82b949c8b064b634d47be3b73dd43fb178a850687f796e884462d37bf` |
| [Current Host071 source seal](../results/configured_host_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 204244 | `e4fbcffb9c695cd2645de5418bdb2a54f24b26c7d8cc960e718b83e363d1687e` |

## Canonical ideal OFDM numerical probe and same-batch received JPEG

One saved canonical frequency grid was explicitly converted to ideal OFDM, passed through original FFT/wrapper and actual Host-controlled full FFT/MAC, and decoded from actual localhost-received bytes. Core relative RMS0.06131% is not bit-exact proof; wrapper input/shift/crop stages are exact for this stimulus. Export EVM0.187575%;12 wire FCS/three banks; one fresh TB CRC and three CB pass, decoded TB/JPEG SHA match. Original outer FAILED and misleading crc_evaluated=false remain with a separate completed-DSP correction. Saved analysis adds zero simulations/decoders/CRC. No original TX RTL, new camera/browser, RF/board/deployment/NIC/DCP/synthesis/IP generation. Details: [FFT_NUMERIC_OFDM.md](FFT_NUMERIC_OFDM.md).

| Evidence | Scope/status | Bytes | SHA-256 |
|---|---|---:|---|
| [Actual original core/wrapper numerical probe](../results/fft_numeric_001/FFT_NUMERIC_RECEIPT.json) | COMPLETED_NUMERICAL_PROBE | 48389 | `c930726b188b1f3ac5931d5f609dd2659a55a7eff1a8a86d96697542ebf36577` |
| [Six original FFT numerical stage checks](../results/fft_numeric_001/FFT_NUMERIC_QA.json) | PASS_NUMERICAL_CHECKS | 3770 | `3fc8309e190ef83d0025ecc16a8cb8d2bd6e31a5e621cd804459382697c03e30` |
| [OFDM full Host run retained assembler-method failure](../results/ofdm_host_001/OFDM_HOST_RECEIPT.json) | FAILED | 71690 | `fdc29bf71c0f17bc23a9d9ccc1aa0f8bbebc8e7241bf3f6444976752fbd2f9e9` |
| [Actual OFDM Host/raw/12FCS/three banks](../results/ofdm_host_001/OFDM_HOST_QA.json) | PASS | 24494 | `75ca43a45772345e21ea8477f254198fae4909c7e9bce21b44892eeead9d36fd` |
| [Saved completed-DSP analysis without new executions](../results/ofdm_host_analysis_001/OFDM_SAVED_ANALYSIS_RECEIPT.json) | PASS | 1253 | `533c92b580293f449296348daa7497119cdcc2fa8cdbb8d9a3c3ac6f68c0261e` |
| [Canonical received TB/CRC/JPEG products](../results/ofdm_host_analysis_001/OFDM_DECODE_QA.json) | PASS_IDEAL_OFDM_FULL_PATH_CB_TB_JPEG | 3255 | `78c60656f8fa12d62517ac579c3d9a7c82e8828cfa4950020af8927f629393de` |
| [Independent same-batch ideal OFDM full-path analysis](../results/ofdm_host_analysis_001/OFDM_FULL_PATH_ANALYSIS.json) | PASS_IDEAL_OFDM_SAME_BATCH_FFT_MAC_HOST_CB_TB_JPEG | 3569 | `ac3477b199809e23e1bb34bb9a4a0a8d31c142c35b6f6e91a721fcc4e298154e` |
| [Actual one decoder/TB and three CB stage correction](../results/fft_numeric_validation_001/ACTUAL_DSP_STAGE_CORRECTION.json) | ACTUAL_ONE_DECODE_AND_ONE_TB_CRC_COMPLETED_BEFORE_ASSEMBLER_FAILURE | 1139 | `1d16cf4721f063ec3ea6760870c2724ab8c86b3b50f71eb477ac75d697fe06a6` |
| [Host regression072 523/523](../results/HOST_NETWORK_TESTS_072.json) | PASS | 252 | `b3b41257bb0cd3ea346cc477b47a5d53acd5d6f071102a6b96f012b1cecf1e82` |
| [Ideal OFDM final source/process audit](../results/IDEAL_OFDM_FINAL_AUDIT_001.json) | PASS_IDEAL_OFDM_FFT_MAC_HOST_CRC_JPEG_PHYSICAL_UNQUALIFIED | 109640 | `c7dfd8faf987434fe7a526feb30a800aca422df8807695f561ae243ef8772ee1` |
| [Current Host072 source seal](../results/fft_numeric_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 208341 | `470a568d3b6c7d23a902867bf3408443e6bf1cb4c188a1b0c0f9bc9873f6d53e` |

## SDK control source audit and HRC1 localhost candidate

Eight SDK/firmware references and15 line anchors confirm no device write ACK and four-byte read data without transaction/address/AXI identity. Portable C HRC1 service plus Python literal-localhost client:24 checks PASS;132 server requests; FCG1 model configure/verify28 and RXR1 model open/PREPARE83 transactions with real fsync. No deployed firmware integration/physical base/SDK or production25ms qualification. First23-case deadline/API errors and Host073/074 failures remain preserved; final Host075 is531/531. No new FFT/MAC simulation, encoder/decoder/CRC, DCP open, board/RF/deployment/NIC. Details: [REGISTER_RPC.md](REGISTER_RPC.md).

| Evidence | Scope/status | Bytes | SHA-256 |
|---|---|---:|---|
| [SDK and firmware control source audit](../results/register_rpc_validation_001/SDK_CONTROL_SOURCE_AUDIT.json) | LEGACY_CONTROL_CANNOT_SUPPLY_REQUIRED_TRANSACTION_ACK | 13054 | `eb6d33a02fefaa1dd2c19b110fb841b7ea8ec6633a73d9aad1cc883aa0936fc8` |
| [First HRC1 run retained deadline/API failures](../results/register_rpc_001/REGISTER_RPC_RECEIPT.json) | FAILED | 8134 | `3a8ee8b86c5eebd0aab6ade931c54a77348fd48819452313e42d4312482cbccc` |
| [Second HRC1 run with explicit deadline outcomes](../results/register_rpc_002/REGISTER_RPC_RECEIPT.json) | PASS | 6493 | `6f11b5b70b1f005a3bc74a06686653fdda777883fd748771345bfb4508d0b7aa` |
| [Current HRC1 C service and actual localhost run](../results/register_rpc_003/REGISTER_RPC_RECEIPT.json) | PASS | 6493 | `a0698ca00f515320701993766477a7375ed731a1defb7ca37d6f06d949c52ffd` |
| [Current C/local UDP 24 checks and model owner observations](../results/register_rpc_003/REGISTER_RPC_QA.json) | PASS | 119927 | `f95dba373d23a335f449ae809601a49588347ab53854890f68c7c44b57d32887` |
| [HRC1 scoped protocol and owner summary](../results/register_rpc_validation_001/REGISTER_RPC_SUMMARY.json) | PASS_SCOPED_LOCALHOST_REGISTER_PROTOCOL_PHYSICAL_UNQUALIFIED | 37425 | `11601318633ecf2a7a26b68b5cca990713cb34e5a738fbae0f54acce43d9a7d8` |
| [Host073 retained historical manager path errors](../results/HOST_NETWORK_TESTS_073.json) | FAIL | 617 | `ea90e144907f425c0e193f8578b4d181e8d0419e0844ab6a4c825a4778d16cbc` |
| [Host074 retained indentation import error](../results/HOST_NETWORK_TESTS_074.json) | FAIL | 306 | `1fd03559ebc02a9cffe0b9a55267a1a5b15b80668a1c6322147c656847b326d4` |
| [Host075 531/531 full regression](../results/HOST_NETWORK_TESTS_075.json) | PASS | 252 | `66670421a0e33f30ceff2dd855cb5eb91044a2908d55b7c112a5bd5b3f1e6fc4` |
| [Register RPC source/process final audit](../results/REGISTER_RPC_FINAL_AUDIT_001.json) | PASS_HRC1_LOCALHOST_C_SERVICE_PHYSICAL_UNQUALIFIED | 80169 | `2d0499788950b47872ac39cc68e71b95daa62c860b9a6a70493fd3646060b4ef` |
| [Current Host075 source seal](../results/register_rpc_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 213704 | `57823fb5fb91f19302ca3ddf9bb139ffb74dc42b78494787389c15343b27be3a` |

## Control DMA metadata envelope and native dispatcher

Reference DMA returns status without exact received length/peer, while legacy reply IP follows the latest UDP header. New isolated HRE1 capture:14 XSim scenarios;6 actual96-byte envelopes/576bytes through compiled C dispatcher/HRC1 and22 checks. Register backend remains a callback model. Fresh OOC427LUT/1020registers/zero blackboxes;27warnings and158input/269output bits without I/O delay preserved. No physical DMA/firmware/reply TX integration or routed timing. Host076534/534; no repeat of completed FFT/MAC/DSP/HRC24/RF, no original P3 DCP open. Details: [CONTROL_ENVELOPE.md](CONTROL_ENVELOPE.md).

| Evidence | Scope/status | Bytes | SHA-256 |
|---|---|---:|---|
| [DMA control and mutable reply reference audit](../results/control_envelope_validation_001/DMA_CONTROL_REFERENCE_AUDIT.json) | REFERENCE_DMA_METADATA_AND_REPLY_BINDING_GAPS_CONFIRMED_DEPLOYED_UNKNOWN | 14768 | `fd9d4e8a55d42e67223a6d3f1e05ce1ffc1ff67683646d936d65ca944c2d0825` |
| [Actual new control-envelope RTL and native C run](../results/control_envelope_001/CONTROL_ENVELOPE_RECEIPT.json) | PASS | 13934 | `75b5eaf5436eebd04e81810e6580d9ec0dd979ee3967aeca5ae2c81d2a8b6f5c` |
| [Six actual RTL envelopes and22 native dispatcher checks](../results/control_envelope_001/CONTROL_ENVELOPE_QA.json) | PASS_RTL_ENVELOPES_AND_C_DISPATCH_CALLBACK_MODEL | 8836 | `8e017c11dd5c0527e01e122fd66ea8512d24445906fab34cf3a0578652afc7e4` |
| [Single fresh envelope OOC mapping](../results/control_envelope_synth_001/CONTROL_ENVELOPE_RECEIPT.json) | PASS | 4073 | `1e6df86f60359ef94eb4b12771154b5030e1001d60f2ebb0a0aa5741856d0c13` |
| [Envelope427 LUT/1020 registers no-blackbox resource result](../results/control_envelope_synth_001/CONTROL_ENVELOPE_SYNTH_QA.json) | RESOURCE_MAPPING_ONLY_PHYSICAL_UNQUALIFIED | 1584 | `11b07edc26faa95c898860a25c33b5c2471e6501ed79db4fd763fda3d73f3ef2` |
| [Mapping warnings and input/output-delay limits retained](../results/control_envelope_validation_001/CONTROL_ENVELOPE_MAPPING_REVIEW.json) | RESOURCE_ONLY_WARNINGS_AND_IO_LIMITS_RETAINED | 5831 | `7f56d80e532567e5f475b5c1f4dc3bb91decc3e2e7aa2d66de9d6ea3d58920a9` |
| [Host076534/534 full regression](../results/HOST_NETWORK_TESTS_076.json) | PASS | 252 | `90c7ca15f4a1a17dc607d6943ab1f5839e33808710da88093376975de7f3d15d` |
| [Control envelope final source/process audit](../results/CONTROL_ENVELOPE_FINAL_AUDIT_001.json) | PASS_CONTROL_ENVELOPE_RTL_C_RESOURCE_PHYSICAL_UNQUALIFIED | 80018 | `cf901b81cdae9d74d47e487430964cb2838e11ede973a0e25186d6570e9402c5` |
| [Current Host076 source seal](../results/control_envelope_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 221539 | `24c79516a140ec6632d7dcbb56ae6a1f9898a5f8b3424ae11378fc9e41081138` |

## Explicit-peer replies and reusable shared-MAC boundary

Pinned HRE/C HRA outputs -> new native HRT packing -> reusable TX/legacy/RXM1 boundary -> original external MAC -> wire/FCS and literal-localhost bytes. Current003:17 scenarios,10 frames(7HRC/2constructed ARP/1saved synthetic RXM1),7payloads; saved analysis proves exact selected MAC input+FCS and whole-frame source tags. No fresh RPC/register backend/RX14/C22/HRC24/FFT/DSP/RF. Direct001 PASS and wrapper002 compile FAILED retained. OOC MAC external:1874CLB LUT/2618FF/4.5BRAM,0blackbox; original2037 LUT primitive label separately corrected without new synthesis.38warnings/173input/551output bits without I/O delay retained. Host078539/539. Details: [CONTROL_REPLY.md](CONTROL_REPLY.md).

| Evidence | Scope/status | Bytes | SHA-256 |
|---|---|---:|---|
| [First direct reply-route wire fixture](../results/control_reply_001/CONTROL_REPLY_RECEIPT.json) | PASS | 21786 | `6ce18dd909017f46dc9c3553c5b6534aaf13d05aff39c212e5e4a00781774683` |
| [Wrapper fixture net-declaration compile failure retained](../results/control_reply_002/CONTROL_REPLY_RECEIPT.json) | FAILED | 19029 | `cab0004775306772b7daca58240f9893aeab59dd8cb6e9f982459fec3c99780e` |
| [Current reusable control/legacy/RXM1 reply boundary](../results/control_reply_003/CONTROL_REPLY_RECEIPT.json) | PASS | 22117 | `c6f01f3a974036ef922ddcf703bd6742bf027684da6e97cef0f70bb63769d4a1` |
| [Pinned saved HRE/C HRA and native HRT input binding](../results/control_reply_003/CONTROL_REPLY_INPUT.json) | PREPARED_FROM_PINNED_SAVED_OUTPUTS | 11616 | `dec8b40d1a6ac6bb58b1d84aa25aa59a45bfe1a6fedc225e3531005993187bff` |
| [Current17 scenarios/10wire FCS/7localhost payloads](../results/control_reply_003/CONTROL_REPLY_QA.json) | PASS_SAVED_C_REPLY_RTL_MAC_AND_LOCALHOST_BYTES | 8085 | `0d9d4faf875a739bdee077766c51e57340e79619d1916044b60a08955bd5e5b7` |
| [Independent same-run whole-frame owners and MAC bytes](../results/control_reply_analysis_001/CONTROL_REPLY_WIRE_ANALYSIS.json) | PASS_SAME_RUN_WHOLE_FRAME_OWNERS_AND_MAC_BYTES | 4542 | `ccbfcbc78221f8404df53e4d8d8e89f1f08ec45980d2078f755bb45334939560` |
| [Single reply boundary OOC with MAC external](../results/control_reply_synth_001/CONTROL_REPLY_RECEIPT.json) | PASS | 7391 | `957c6b51d8439cdb22a295fb86fb4d11658923fd034b489931209f2ce3404c86` |
| [Original resource QA with LUT primitive count retained](../results/control_reply_synth_001/CONTROL_REPLY_SYNTH_QA.json) | RESOURCE_MAPPING_ONLY_PHYSICAL_UNQUALIFIED | 2215 | `c191a9bbb4b439a79a2f239ea2f4ad3713eeda1eab14d961d426ce4a0022a00f` |
| [Saved mapping utilization-table accounting correction](../results/control_reply_mapping_analysis_001/CONTROL_REPLY_SYNTH_QA.json) | RESOURCE_MAPPING_ONLY_PHYSICAL_UNQUALIFIED | 2911 | `cf633c1668931645dac39520cc336bf6c8476f92f499af8475ed581c05e7502f` |
| [Mapping warning and I/O constraints review](../results/control_reply_validation_001/CONTROL_REPLY_MAPPING_REVIEW.json) | RESOURCE_REPORT_ACCOUNTING_CORRECTED_ORIGINAL_QA_RETAINED | 9711 | `4aea73c00824a8a1cd983ad6456e7ee331f877cb24d46d9fffee7e34ea19f5dd` |
| [Host077539/539 before mapping label correction](../results/HOST_NETWORK_TESTS_077.json) | PASS | 252 | `c25186a5d281745c4b26608868a91fdcf82a2e1073e8484b67b298e92be1b771` |
| [Final Host078539/539 after mapping label correction](../results/HOST_NETWORK_TESTS_078.json) | PASS | 252 | `c25186a5d281745c4b26608868a91fdcf82a2e1073e8484b67b298e92be1b771` |
| [Reply boundary final source/process audit](../results/CONTROL_REPLY_FINAL_AUDIT_001.json) | PASS_REUSABLE_REPLY_BOUNDARY_WIRE_OOC_PHYSICAL_UNQUALIFIED | 86800 | `26083bff35fa8cdb5c3d3e3a8d805e721edaaeedd72445273a95ee97c99738f3` |
| [Current Host078 source seal](../results/control_reply_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 229094 | `f59865900a1d131c53255d92448e52b4de02da9804417516c5ec1ddc517f4377` |

## AXI transaction engine and frozen completion banks

Single-clock engine22 RTL scenarios/32banks;10 transactions connect existing FCG1 guard/original VHDL/RXR1 frontend, including actual SLVERR.6timeouts and8late completions preserve original outcomes; native19accepted/13rejected and18mutations. C consumes saved banks through unchanged HRC service, no fresh RPC/device MMIO/PS frontend. Engine-only OOC335CLB LUT/879FF,0BRAM/DSP/blackbox;5warnings and429input/571output bits without I/O delay retained. Host079544/544,484source pins,679terminal registry/owned0. No new FFT/MAC/CRC/RF/board/P3 open. Initial schema/count analysis-method failures retained separately, no simulation or native rerun. Details: [AXI_TRANSACTION_ENGINE.md](AXI_TRANSACTION_ENGINE.md).

| Evidence | Scope/status | Bytes | SHA-256 |
|---|---|---:|---|
| [Single-clock AXI engine and native saved-bank execution](../results/axi_transaction_001/AXI_TRANSACTION_RECEIPT.json) | PASS | 16771 | `48487732f6c57272aa9ae5b925e077ba1024fea9f5c6bbc2dc50e3e1eecbc72e` |
| [Pinned original VHDL register-only target](../results/axi_transaction_001/REGISTER_REFERENCE.json) | PINNED | 646 | `009036fd4608cd7050a4db5ad085f09c1fad7a4398ddb6e63839fd144c00d584` |
| [22 scenarios/32 frozen banks/native19 accepted13 rejected](../results/axi_transaction_001/AXI_TRANSACTION_QA.json) | PASS_FROZEN_AXI_BANKS_NATIVE_DECODER_AND_HRC_REPLAY | 36178 | `319a9b05e2e2faf51fcd20930c88dd32df080e17677aa7feea3ddbc86b9b7bdf` |
| [Independent saved-bank association and late rejection](../results/AXI_TRANSACTION_ANALYSIS_001.json) | PASS_SAVED_BANK_ASSOCIATION_AND_LATE_REJECTION | 29503 | `ed958e3a591dc48375d226c7f3e134626448330d3686451e3f2d09c568357ad2` |
| [First saved-analysis schema-method failure closure](../results/axi_transaction_validation_001/ANALYSIS_FAILURE_CLOSURE.json) | ORIGINAL_METHOD_RECONSTRUCTED_BYTE_EXACT | 1282 | `3f594871160336fd601727aaeb1b1967b5599a45a92d8772a69a5491b71c4716` |
| [First audit pin-versus-copy count method failure retained](../results/axi_transaction_validation_001/FINAL_AUDIT_ATTEMPT_001.json) | FAILED_AUDIT_COUNT_METHOD | 540 | `108edea351dde27e33b875d93c64038efb0358b55230f4d8f943cadc79118d2c` |
| [Engine-only OOC execution](../results/axi_transaction_synth_001/AXI_TRANSACTION_RECEIPT.json) | PASS | 4083 | `4fdf9e2109d21b7ce496262db05006fd6799c94af47a61fa483a3330fede1c8b` |
| [Engine utilization335LUT/879FF/0blackbox](../results/axi_transaction_synth_001/AXI_TRANSACTION_SYNTH_QA.json) | RESOURCE_MAPPING_ONLY_PHYSICAL_UNQUALIFIED | 1618 | `01d5b577b415cad904ee0bb2d29df6a21ce8fc66c7b250de99b5565873625d86` |
| [Engine mapping warnings and physical limitations](../results/axi_transaction_validation_001/AXI_TRANSACTION_MAPPING_REVIEW.json) | ENGINE_ONLY_MAPPING_PHYSICAL_RESET_AND_TIMING_UNQUALIFIED | 2172 | `14d9fccd1fcd6696a28b9711b7375223a5d7dd06c9629af51dbe252e933b2ca8` |
| [Final Host079544/544 current484-source pre/post](../results/HOST_NETWORK_TESTS_079.json) | PASS | 252 | `77c330eb37cedfcba9de937c0702bccf5225ac993e1926c9ffc0f901fc438c10` |
| [AXI transaction source/process/frozen-bank final audit](../results/AXI_TRANSACTION_FINAL_AUDIT_001.json) | PASS_AXI_BANK_ENGINE_AND_DECODER_PS_FRONTEND_UNINTEGRATED | 83901 | `dd7806c802cff5654f673fbe4e7ec334201d6c844c31ef370cd86a39ffe93591` |
| [Current Host079 source seal](../results/axi_transaction_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 235640 | `f46f9f7c72e4b05fb2b6f5c91565edbbf01d3eac0b25eacb0884da1b21d45574` |

## AXM1 mailbox and fresh native C backend

Fresh C HRC -> native backend -> symbolic PS AXI mailbox/unchanged AXT1/actual FCG1-original VHDL or RXR1 -> coherent held bank -> C HRA. Current002:15 RTL units,7 bridge cases,15 HRC requests(10 actual responses including SLVERR,5 backend failures),1229 PS file requests individually associated. No physical MMIO/fresh UDP/HRE-HRT-MAC full roundtrip. Prior001 PASS retained;002 improves fixture initialization/unknown counter checks. Saved-analysis staging filter failure retained/corrected without new execution. OOC1345CLB LUT/1946FF,0BRAM/DSP/blackbox;5warnings/108input/136output without I/O delay. Host080550/550 includes one native saved-transcript release-hook failure check, no new RTL for that check.492source pins/695terminal registry/owned0; no new FFT/MAC/CRC/P3 open/RF/board/NIC. Details: [AXI_MAILBOX_BACKEND.md](AXI_MAILBOX_BACKEND.md).

| Evidence | Scope/status | Bytes | SHA-256 |
|---|---|---:|---|
| [First fresh C/mailbox execution with prior fixture initializers](../results/axi_mailbox_001/AXI_MAILBOX_RECEIPT.json) | PASS | 17636 | `054943624a829ce46b0e8d450832c9db32d7df420f56768ebca6bfdb132fa719` |
| [Current fresh C/mailbox execution with explicit counter exports](../results/axi_mailbox_002/AXI_MAILBOX_RECEIPT.json) | PASS | 17637 | `9564942bffc0cdad026b0c27c6a523705b81e030bf9e3b1455d497d040969924` |
| [Current15 RTL units/7bridges/15 fresh C HRC requests](../results/axi_mailbox_002/AXI_MAILBOX_QA.json) | PASS_FRESH_NATIVE_MAILBOX_AND_ACTUAL_REGISTER_TARGETS | 12745 | `55edbde5964f01ad31e1df32ee233eb453faa455d55a611844f2ad901634293d` |
| [Native same-call HRC/backend/PS requests and diagnostics](../results/axi_mailbox_002/NATIVE_MAILBOX_QA.json) | PASS_FRESH_C_REQUEST_TO_RTL_COMPLETION | 1002641 | `5b1e95a66681d9c16035ce16769e9a9d20bcde34db2d388ed26a2fcd4f421552` |
| [Independent1229 PS files and request/bank/reply association](../results/AXI_MAILBOX_ANALYSIS_001.json) | PASS_SAME_RUN_REQUEST_PS_BANK_REPLY_ASSOCIATION | 13909 | `5059fc87b4222a3e8a5b6836334a56bcdfef1f772a0da2cc68397bc782417e74` |
| [Initial saved-analysis request versus release-stage method failure](../results/axi_mailbox_validation_001/ANALYSIS_ATTEMPT_001.json) | FAILED_SAVED_ANALYSIS_STAGE_FILTER_METHOD | 549 | `128b54b841a40aafe6f4c702d62d101749f7fa3e0cd62c41c624b6a4427a991c` |
| [Single mailbox plus engine OOC execution](../results/axi_mailbox_synth_001/AXI_MAILBOX_RECEIPT.json) | PASS | 4303 | `af1ec14b0af8fe62a50e972dd550212064a004aba40209dc155f574e201b8e33` |
| [Mailbox engine utilization1345LUT/1946FF/0blackbox](../results/axi_mailbox_synth_001/AXI_MAILBOX_SYNTH_QA.json) | MAILBOX_AND_ENGINE_MAPPING_PHYSICAL_UNQUALIFIED | 1704 | `2a9a56d54a4f430c63aef82f9fc940ff4cf582e898edf6b2cc14730e78068ae3` |
| [Mailbox engine warning and timing limitation review](../results/axi_mailbox_validation_001/AXI_MAILBOX_MAPPING_REVIEW.json) | MAILBOX_ENGINE_MAPPING_PHYSICAL_UNQUALIFIED | 2070 | `1669d9a4cc70389dbfe23607eac6b8e87b40b45d84454acdf14c9615350e7a4f` |
| [Final Host080550/550 current492-source pre/post](../results/HOST_NETWORK_TESTS_080.json) | PASS | 252 | `4a8d0834bb70eb20ae18d90f70166649508017d5846ba075386c349ea4f5c53a` |
| [Mailbox native/PS/source/process final audit](../results/AXI_MAILBOX_FINAL_AUDIT_001.json) | PASS_FRESH_NATIVE_PS_MAILBOX_TARGET_PATH_PHYSICAL_UNQUALIFIED | 86241 | `523f44a15e100cb4f96d01dff1ec9b9e272c441847f2e3a9e1e4537f07d1b633` |
| [Current Host080 source seal](../results/axi_mailbox_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 240416 | `5d33eb2c36b18c1b83dd5f9ba918b8b31cf7b9b7f1a55ba7270ae92101da09e6` |

## Same-request HRE/C/AXM/HRT/original-MAC control path

Fresh localhost request -> explicitly mapped decoded UDP header -> RTL HRE -> new C HCT/unchanged HRD-HRC-AXM -> actual PS mailbox/target -> HRT/shared boundary/original MAC -> actual wire payload -> localhost.13requests/12dispatch-HRE-HRT/11backend-wire-Host replies/2expected no-reply;13FCS includes2saved background frames.1018command identity analysis and7no-replay/init API checks; native short-HRE unit uses saved26PS bootstrap only. Host081556/556/500source pins/702terminal registry/owned0.11Host replies40.268..825.229ms all exceed25ms;10s is fixture only. No physical RX MAC/UDP parser, DMA/firmware/MMIO, new synthesis/FFT/CB-TB CRC/P3 open/board/RF/NIC. Existing RTL unchanged; new C glue/fixture only. Details: [CONTROL_TRANSACTION.md](CONTROL_TRANSACTION.md).

| Evidence | Scope/status | Bytes | SHA-256 |
|---|---|---:|---|
| [Fresh same-request HRE/C/AXM/HRT/original MAC execution](../results/control_transaction_001/CONTROL_TRANSACTION_RECEIPT.json) | PASS | 27561 | `ae8ae160c496105ce84e4329bb851299341d7cf94b5a579955ad16cf204b1ee0` |
| [Saved background and exact derived serializer glue only](../results/control_transaction_001/CONTROL_TRANSACTION_INPUT.json) | SAVED_BACKGROUND_ONLY_NO_SAVED_CONTROL_REPLY | 3850 | `29bf942c450d76b014718257778fa5553d891f32a810cd088a83434849593174` |
| [Native13 localhost requests/12dispatch/11backend and replies](../results/control_transaction_001/CONTROL_TRANSACTION_NATIVE_QA.json) | PASS_FRESH_LOOPBACK_HRE_C_AXM_HRT_MAC_REPLY | 873148 | `8b2ccaf5762b65b0b3f89c0f402cd94a9e41d45beca3096070221ea72b06f763` |
| [Actual13FCS/whole-frame MAC inputs/same Host reply bytes](../results/control_transaction_001/CONTROL_TRANSACTION_QA.json) | PASS_SAME_REQUEST_LOOPBACK_TO_ORIGINAL_MAC_AND_REPLY | 15029 | `1186e24c4abd0d5b7d1c1cdbaf11e3b1b9a68658dddb8ab38ea41fa414779bf4` |
| [Independent1018 fixture commands and full identity chain](../results/CONTROL_TRANSACTION_ANALYSIS_001.json) | PASS_SAME_TRANSACTION_IDENTITY_AND_UNCERTAIN_DELIVERY | 9111 | `d7fbd612be700f90c833bbd07b833f758f03c39e034c17e276fed73e70bb989a` |
| [Execution warnings and all11Host replies over25ms](../results/control_transaction_validation_001/EXECUTION_REVIEW.json) | DIGITAL_EXECUTION_ONLY_PRODUCTION_25MS_NOT_QUALIFIED | 6845 | `09b9cc3a89f3190a3ab896800878590c050a74469a96b3ea4ada521bc3250096` |
| [Final Host081556/556 current500-source pre/post](../results/HOST_NETWORK_TESTS_081.json) | PASS | 252 | `3a2515763348deb9e0ad1b77030fda407ae4b0b317b4ba7f996180d65cf4e147` |
| [Control transaction final identity/source/process audit](../results/CONTROL_TRANSACTION_FINAL_AUDIT_001.json) | PASS_SAME_CONTROL_TRANSACTION_DIGITAL_PATH_PHYSICAL_UNQUALIFIED | 84627 | `b73435157fbdfb702f90879d50fff3734c327d6fb833aa6030c4703543cefc24` |
| [Current Host081 source seal](../results/control_transaction_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 248868 | `c416ac8268e2f914912939467070d1abd53ccab1c510131cb860b191a9c52c82` |

## Original RX MAC/IP/UDP and complete HRC datagram validation

Fresh Host payload -> constructed Ethernet/XGMII -> original RX MAC/frameFIFO/3pinned parsers -> complete UDP guard -> HRE/C/AXM/actual target -> original TX MAC/Host.21Hostframes:8reply/13reject(MAC FCS1/IP checksum1/guard11),19observed UDPheaders; separate2constructed frames test output stalls/no C.683command identity,10TX FCS includes2saved background. First001 duplicate fixture array compile FAILED/0XSim retained;002 PASS. OOC endpoint1510CLB LUT(1470logic+40memory)/2529FF/0BRAM/DSP/blackbox, MAC/PS/C external,15warnings/77input/437output without IOdelay; no physical qualification. Host082562/562/513pins/714terminal registry/owned0; all8reply wall105.888..939.049ms>25ms. IPv4 checksum0 permitted by RFC but unsupported by this HRC policy. RF/ARP/legacy routing/reference top unchanged, no physicalNIC/DMA/MMIO/P3open/RF/board/NIC/CB-TB CRC. Details: [CONTROL_RX_INGRESS.md](CONTROL_RX_INGRESS.md).

| Evidence | Scope/status | Bytes | SHA-256 |
|---|---|---:|---|
| [Initial RX fixture duplicate-array compile failure preserved](../results/control_rx_ingress_001/CONTROL_RX_RECEIPT.json) | FAILED | 20744 | `cc0e0d2a8b17e42ff081e9c578329ccce7b4a1951ebc5f882dd0f392b9ddce9e` |
| [Current raw Ethernet/RX parsers/guard/C/TX execution](../results/control_rx_ingress_002/CONTROL_RX_RECEIPT.json) | PASS | 28632 | `dbe6e86e71f19523e952cc843f30b79aab407c213c7eeed6dcec7f148ef4c532` |
| [Pinned reference source observations and legacy ready contract](../results/control_rx_ingress_002/RX_SOURCE_AUDIT.json) | REFERENCE_SOURCE_OBSERVATIONS_NOT_P3_IDENTITY | 1757 | `6f325b80c3e624e12de880c9643223d71fda21418d0979e503b5dde105a6017a` |
| [Three unmodified Ethernet/IPv4/UDP RX references](../results/control_rx_ingress_002/CONTROL_RX_REFERENCE.json) | PINNED | 2042 | `a59045957583a76eaa9c2e858be1961248233374823fe5282045397f34c34e51` |
| [Actual21Host frames/8replies/13rejects and2constructed stall frames](../results/control_rx_ingress_002/CONTROL_RX_NATIVE_QA.json) | PASS_RAW_ETHERNET_TO_RX_MAC_PARSERS_HRE_C_AND_REPLY | 622764 | `68b7a2e18ac201e853022d7256f7bbdab4e146bb22acde3bdd862c5ac4f8ecb1` |
| [Original RX MAC to validated HRE/C and original TX MAC](../results/control_rx_ingress_002/CONTROL_RX_QA.json) | PASS_ORIGINAL_RX_PARSERS_GUARDED_HRE_C_AND_TX_MAC | 7688 | `a284bd8d44e10520e737e72d58ed06d2e6f0cbfff452e254a556dc736ea26bdb` |
| [Independent683commands Ethernet/header/HRE/bank/reply identity](../results/CONTROL_RX_ANALYSIS_001.json) | PASS_RAW_ETHERNET_HEADER_HRE_BANK_AND_REPLY_IDENTITY | 20653 | `4b7e07f626d65696331028eba689df79b32f88496afb8637e1206d2dd02bda9b` |
| [Single RX endpoint OOC execution with MAC external](../results/control_rx_ingress_synth_001/CONTROL_RX_SYNTH_RECEIPT.json) | PASS | 4729 | `42eda520d098eab4248ef598a6178e82af5d5df09c20e883d2dc42425b372ae5` |
| [RX endpoint utilization1510LUT/2529FF/0blackbox](../results/control_rx_ingress_synth_001/CONTROL_RX_SYNTH_QA.json) | RX_PARSERS_GUARD_HRE_MAPPING_PHYSICAL_UNQUALIFIED | 1920 | `c4a0ab171d328a3004f34bc22b5352121988186f148001a610ba6fc68aa3762e` |
| [RX mapping warnings and105..939msHost replies above25ms](../results/control_rx_ingress_validation_001/EXECUTION_MAPPING_REVIEW.json) | RX_CONTROL_MAPPING_AND_HOST_TIMING_PHYSICAL_UNQUALIFIED | 10311 | `45dcdfb479cf2ab249b0bd7583cc4078a3a4907bef48d0dc80657516f70e96fd` |
| [Final Host082562/562 current513-source pre/post](../results/HOST_NETWORK_TESTS_082.json) | PASS | 252 | `2d01142e391cd80fec5274c542a3a641e81299465faeac11649ebfba7a94fb84` |
| [RX endpoint final source/identity/process audit](../results/CONTROL_RX_FINAL_AUDIT_001.json) | PASS_ORIGINAL_RX_PARSERS_CHECKED_CONTROL_PATH_PHYSICAL_UNQUALIFIED | 88626 | `81b98d1b41d9d4e4cd2f37aa350769b676ff364966e8bec8b0f6dd8345848c1b` |
| [Current Host082 source seal](../results/control_rx_ingress_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 256522 | `ffe2558eaeabc521719bc2835d8bd0080a640530a76dc57205386856affc097a` |

## P3 additional read-only query and compact resume status

One explicitly authorized additional open completed;7292TX rows identical/36430pins/889MAC C-pins,150of152originalMAC aliases. Remaining TX READY/RX LAST aliases stay unobserved; no additional open. CURRENT_STATUS is SHA-pinned and recovered with the same atomic generation; full existing PROGRESS prefix retained, future entries record deltas. Host083 one historical AST assertion failure preserved; Host084565/565 PASS, current checkpoint9checks. No new RTL simulation/synthesis/board/RF.

| Evidence | Status | Bytes | SHA-256 |
|---|---|---:|---|
| [Additional one-open P3 execution, budget consumed](../results/p3_boundary_query_validation_003/EXECUTION_RESULT.json) | PASS | 2115 | `278f617267f01fb338836abbff7f877b4cf67b50a492334f509ac02d3a3c3f86` |
| [Pinned actual P3 boundary query and unchanged7292TX rows](../results/p3_boundary_query_003/P3_BOUNDARY_RECEIPT.json) | PINNED_P3_BOUNDARY_QUERIED_PHYSICAL_UNQUALIFIED | 6304 | `f29f054e3cfed32d49a67d5529eb130ee012be07729f4fd39cc445f1045f1fcd` |
| [Saved P3 clocks/reset/MAC net-set analysis,150of152aliases](../results/p3_boundary_query_validation_003/P3_BOUNDARY_ANALYSIS.json) | SAVED_P3_BOUNDARY_ANALYZED_PHYSICAL_UNQUALIFIED | 204692 | `08bb1e19d12ee29a5c6688cc3616b0fa5258bf64c6081013307e6c0d3dac96b5` |
| [Read-only P3 source/process/immutable-artifact audit](../results/P3_BOUNDARY_FINAL_AUDIT_003.json) | PASS_READONLY_BOUNDARY_PHYSICAL_UNQUALIFIED | 84327 | `8a3fdc4d1657cfd7ca7bb36e53956c4c4e3d7dc753b67e631a5af12e0576f4cd` |
| [Host083 historical checkpoint AST assertion failure preserved](../results/HOST_NETWORK_TESTS_083.json) | FAIL | 381 | `8614ae5867a48a80d746c2aa32a696899889f9977ee215f5b2672386fd8a900e` |
| [Host084 compact status/recovery/full565checks](../results/HOST_NETWORK_TESTS_084.json) | PASS | 252 | `bdd6b5a3207be7d938fef8423804ddb81336b468f73ac4e30e22b36135c70ab7` |
| [Current checkpoint/docs regression513-source execution seal](../results/current_status_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 383563 | `a8447b5bd108015e5297a64f03bf1ae437fdcc3918f967b355cc10fe05b1aa59` |
| [Compact resume/version/five blockers/history integrity](../results/current_status_validation_001/CURRENT_STATUS_QA.json) | PASS_COMPACT_STATUS_RECOVERY_AND_HISTORY | 2294 | `3c537f3770e238bf1e45e3facbac5c55b873d49dcde48a7322f3aa0c5b8807a9` |
| [Current compact status and preserved P3/source/process audit](../results/CURRENT_STATUS_FINAL_AUDIT_001.json) | PASS_CURRENT_STATUS_AND_P3_PRESERVED | 83114 | `4097df38df799dce2cbc41cadb62685a790dde7a1bdad88bfd146e4f18145ce1` |

## Shared raw MAC RX routing and complete control graph

21freshHost/8reply/13unadmitted(MAC1/IP1/guard8/legacy3),5additionallegacy and2constructedstall frames;8legacy raw AXI frames exact,688commands/16parsedUDPheaders.11unit prefix in FAILED002 retained;003sameDUT/TB reused/no newunits.001declaration compile fail,002invalid-lane oracle fail preserved. NewOOC2206CLBLUT(1990logic+216memory)/3328FF/0BRAM/DSP/blackbox;MAC/PS/C/legacyconsumer external,16warnings,79input/773output noIOdelay. Model timing notphysical. Host085571/571,current520pins,735terminalregistry. No newFFT/grid/CB-TBCRC/P3open/board/RF/NIC. Details:[SHARED_CONTROL_RX.md](SHARED_CONTROL_RX.md).

| Evidence | Scope/status | Bytes | SHA-256 |
|---|---|---:|---|
| [Shared RX001 fixture declaration compile failure retained](../results/shared_control_rx_001/SHARED_RX_RECEIPT.json) | FAILED | 27605 | `f99a9bf2d0d58d3fbbad796c863f184debc8560a3983ddb9b31aa0d5db5958a0` |
| [Shared RX002 complete units then invalid-lane oracle failure retained](../results/shared_control_rx_002/SHARED_RX_RECEIPT.json) | FAILED | 35237 | `2fb12fe0bc1290a8e42b61c7b5580898909156219a2da94203d6de9b05c1c93a` |
| [Eleven complete router units in failed outer002, no whole-run upgrade](../results/shared_rx_routing_validation_001/UNIT_PREFIX_QA_002.json) | PASS_UNIT_PREFIX_OUTER_INTEGRATION_FAILED | 17912 | `01af8858f6ce2654bf5efc9df08155c91eb855e776a0b8616f1c1f0402b5bffb` |
| [Saved raw MAC bits prove invalid-lane oracle correction, no rerun](../results/shared_rx_routing_validation_001/ORACLE_CORRECTION_QA.json) | PASS_SAVED_ORACLE_CORRECTION_NO_NEW_EXECUTION | 1323 | `d5d447c2368618ff8468ed65b58f095aa4ce7a8c03d72035d598173893b270d6` |
| [Shared RX003 original MAC/fullC/target/TX/localhost execution](../results/shared_control_rx_003/SHARED_RX_RECEIPT.json) | PASS | 35700 | `2b6d5c51054f1e41ddf831e0c7e1baaaeca4b99eacd1b2b24289fea1c518cd03` |
| [Shared21Host/8reply/13unadmitted and8legacy/11saved units](../results/shared_control_rx_003/SHARED_RX_QA.json) | PASS_SHARED_ROUTER_ORIGINAL_MAC_COMPLETE_CONTROL_GRAPH | 24237 | `b45a15b7bcdcd7fd5930ee147ca0fa6c2fc8da211f8a084a82f33a514f21cc71` |
| [Shared raw-router/parsers/guard/HRE OOC execution](../results/shared_control_rx_synth_001/SHARED_RX_SYNTH_RECEIPT.json) | PASS | 5326 | `18dcf1cd3a2f31257511093e258bfd44ffae5b18bbf74ffa937855b8640198d9` |
| [Shared OOC2206CLB LUT/3328FF/distributed-memory mapping](../results/shared_control_rx_synth_001/SHARED_RX_SYNTH_QA.json) | SHARED_ROUTER_PARSERS_GUARD_HRE_MAPPING_PHYSICAL_UNQUALIFIED | 2100 | `ea219c7fbb5fc562604fc194e550d75ec7679eef4c9e427296244b158976bf68` |
| [Shared16warnings/79input773output/noIOdelay/Host141..689ms](../results/shared_rx_routing_validation_001/MAPPING_AND_LATENCY.json) | MAPPING_AND_FIXTURE_WALL_TIME_REVIEW_PHYSICAL_UNQUALIFIED | 6041 | `76044396c7d60138955411a933e650d942cb8bfa9814c43593d4105cba12ae5b` |
| [Saved4promoted MAC control nets,2original aliases stillUNKNOWN](../results/shared_rx_routing_validation_001/MAC_ALIAS_TRACE.json) | PROMOTED_CONTROL_NETS_OBSERVED_TWO_ORIGINAL_ALIASES_STILL_UNRESOLVED | 4699 | `2036eeb3cc96c8a5f343be701c2dbd4e110e6d097e1a98d04b022fe1cfe61313` |
| [Host085571of571 current520-source regression](../results/HOST_NETWORK_TESTS_085.json) | PASS | 252 | `a686b020286bc42170fc2dab50308b69b3e3a93ca185c94fa53211ce63696851` |
| [Current520source execution seal, normal/OOC519same](../results/shared_rx_routing_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 390492 | `711bcfb626d61064e040ac60db2615e21450d3eb125d8edbb1647b44783b5b01` |
| [Independent688commands/16headers same-frame route/HRE/C/reply](../results/SHARED_RX_ANALYSIS_001.json) | PASS_SAME_FRAME_RAW_MAC_ROUTER_HRE_C_AND_REPLY | 37856 | `441b4e6b9cb5a56260e63df213b2d1fac43e41a63e3879c178c1fba7becb2c09` |
| [Shared RX final source/process/legacy-raw scope audit](../results/SHARED_RX_FINAL_AUDIT_001.json) | PASS_SHARED_RX_CONTROL_GRAPH_LEGACY_RAW_PHYSICAL_UNQUALIFIED | 90068 | `9fa7327604d1544a6f545accb6f64bc748364d88edcfc2c6ab1020cd5f1da985` |

## Explicit external C actor fault candidate

79 C actors／75 callback fault positions／7904 saved mailbox callbacks; no new RTL/target/MAC/network transaction. Sticky poison preserves pending identity and rejects later requests without I/O; matching completion can account for the existing reply once. Inflight backend is not preempted. Normative C bytes/driver unchanged; later worker archive-cancel classification and test verified in Host087576/576, source526. Actual router delivery, firmware/DMA, physical timing/reset/CDC/25ms remain unbound. Details:[CONTROL_EXTERNAL_FAULT.md](CONTROL_EXTERNAL_FAULT.md).

| Evidence | Scope/status | Bytes | SHA-256 |
|---|---|---:|---|
| [Explicit C external fault candidate with saved mailbox replay](../results/control_external_fault_001/EXTERNAL_FAULT_RECEIPT.json) | PASS | 64981 | `f71712c0bffb60411da2e677b76c092e1212517388a7b333183f8e8037cc5932` |
| [79 C actors and75 callback fault positions preserve identity](../results/control_external_fault_001/EXTERNAL_FAULT_QA.json) | PASS_C_ACTOR_FAULT_SAVED_MAILBOX_REPLAY | 73119 | `aab6ceada251e59317f795e6b888f0581f5d05905e238d8a6032f0e9e7f259d8` |
| [Host086575of575 before cancellation review](../results/HOST_NETWORK_TESTS_086.json) | PASS | 252 | `d2c6b0e43a726d7bb9e40558522c700f7e75c29e1622593d797a35afbba51ca5` |
| [Host087576of576 incl archive cancel without compiler](../results/HOST_NETWORK_TESTS_087.json) | PASS | 252 | `59de65f4679ff20fa1d7fbbe2634152287526272db67330cbd2e75739d14d666` |
| [Current526source seal, native/driver unchanged from79actor execution](../results/control_external_fault_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 397898 | `6a1fb1539d95bd9efce27d617b345ded5390d708ceea7bc319db82146ccb7bcd` |
| [C fault replay final source/process/protected-artifact audit](../results/EXTERNAL_FAULT_FINAL_AUDIT_001.json) | PASS_C_FAULT_REPLAY_NOT_LIVE_DELIVERY | 87798 | `81f7669f88611e6f1929a8e127de0471ef2b5be6073867c0e100ad3ad3b62b82` |

## Full legacy ARP-IP-UDP and RF upload receive integration

Original full SM negative1536→1622words/86hidden; candidate normal22+fault28 MACframes,each1553words/113LAST/3PS/1ARP reply,3transfers and exactrawlegacy bits. Original/failedfixtures preserved; no C actor/ASCII command/FW/DMA. SeparateUDP OOC1621LUT/2738FF/1.5BRAM,SM920/1169/2;0blackbox/DSP,153warnings each,SM41interclockfails/WNS-.418 retained/no waiver,noPNR. Host088583/583,current556pins,761terminalregistry. No FFT/decoder/CRC/P3open/board/RF. Details:[LEGACY_RX_INTEGRATION.md](LEGACY_RX_INTEGRATION.md).

| Evidence | Scope/status | Bytes | SHA-256 |
|---|---|---:|---|
| [Legacy original001 missing glbl elaboration failure retained](../results/legacy_rx_original_001/LEGACY_RX_RECEIPT.json) | FAILED | 42918 | `918b57ac33b4e78226b599a00322e8f47f29f7a9e91f6aac7737ffacb0461955` |
| [Legacy original002 RF READY assertion failure despite XSim rc0 retained](../results/legacy_rx_original_002/LEGACY_RX_RECEIPT.json) | FAILED | 45930 | `961bb9c7ca5c7953880c4b67ed28abbc3367028c5abd7df8d5e5f16819cc539b` |
| [Original full stream-manager negative execution with proper READY drive](../results/legacy_rx_original_003/LEGACY_RX_RECEIPT.json) | PASS | 45151 | `23c7d129ac9137ffc3aebf23804c3888955e48c844e24ebbc316291523c2f2e4` |
| [Original1536in1622out and86hidden captures observed](../results/legacy_rx_original_003/LEGACY_RX_QA.json) | OBSERVED_ORIGINAL_HIDDEN_CAPTURE_AND_RF_CORRUPTION | 4496 | `14a179450f08f5861809c445fb6a476ee9e134a359b97b63c21a7d041d482fa5` |
| [Candidate full MAC legacy RF three-transfer mixed burst execution](../results/legacy_rx_candidate_001/LEGACY_RX_RECEIPT.json) | PASS | 54252 | `5f00fa7e6dfd54b356aa2856819ed3076fc02db3efa7fe33fbadeae7fd819f02` |
| [Normal22frames andfault28frames each1553words and113LAST](../results/legacy_rx_candidate_001/LEGACY_RX_QA.json) | PASS_BOUNDED_MIXED_MAC_LEGACY_RF | 8120 | `a3e6996a81f3b28c05ca0686592835f1de1a37ee2ca183ecbe818715db9d2532` |
| [Legacy OOC001 output-log directory collision before tool retained](../results/legacy_rx_synth_001/LEGACY_RX_RECEIPT.json) | FAILED | 31213 | `a40337651b1370a980fac058e0981c9d71f34b7b69135552a16bf60fb9cd8bc4` |
| [Separate full UDP andstream-manager component OOCs](../results/legacy_rx_synth_002/LEGACY_RX_RECEIPT.json) | PASS | 34430 | `a2afb3039a9cd397800d5c4b6eee7c009879b17355ce74fb955c1b0167367d3b` |
| [UDP1621LUT2738FF1.5BRAM andSM920LUT1169FF2BRAM no blackbox](../results/legacy_rx_synth_002/LEGACY_RX_SYNTH_QA.json) | PASS_SEPARATE_LEGACY_COMPONENT_OOC_PHYSICAL_UNQUALIFIED | 3453 | `39a3804e9f129898954696ef4961a4c0c091f571deb0953ed799e0916a32806e` |
| [Independent saved exact UDP RF PS frame-word accounting](../results/LEGACY_RX_ANALYSIS_001.json) | PASS_SAVED_WORD_AND_FRAME_ACCOUNTING | 6104 | `82d84c04198aefdda77999d4089871d72a77fbaa45a5fa2eea5f0f599c2dc11c` |
| [Mapping warnings153each andSM41interclock setup fails retained](../results/legacy_rx_integration_validation_001/MAPPING_REVIEW.json) | REVIEWED_SEPARATE_MAPPING_NOT_PHYSICAL_TIMING | 57909 | `a8c5c2c54d0b966722aa51297be462d608426b810d19630f92e655969aaf9313` |
| [Reference ready Boolean source table not P3 runtime proof](../results/legacy_rx_integration_validation_001/REFERENCE_READY_LOGIC.json) | PINNED | 1560 | `66fc06cf36be451eaa6143941a06a5d9a48b9717a66b5401767ca12503eda918` |
| [Host088583of583 with556sourcepins](../results/HOST_NETWORK_TESTS_088.json) | PASS | 252 | `09cfa598e6f59b55135d28b49c0cb223ce3c71009e84abbb966e151d0fd2e258` |
| [Current556source archive and18new reference pins](../results/legacy_rx_integration_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 420668 | `b07b6a2da58a218c1e93f7fb339ee9df3ac78a21e61c6ce206cab8e8342372f5` |
| [Legacy RF final source-process-identity andscope audit](../results/LEGACY_RX_FINAL_AUDIT_001.json) | PASS_BOUNDED_LEGACY_RX_RF_OOC_TIMING_UNQUALIFIED | 98501 | `43474ca0572f93dd89b0fd371db40bd6a074a8a837cde8a959504e0a8a7b0901` |
| [Isolated TX candidate source diffs with originals unchanged](../results/legacy_rx_integration_validation_001/DERIVATIONS.json) | PINNED | 1825 | `228453738aeab13ae55f7fa44dd3ad4d5d9096197aab3dc757a515e69da32d60` |

## Legacy RX cooperative synthesis cancellation review

Worker now waits naturally for monolithic synthesis;8 actual Tcl gate-only processes verify normal andparent/runner/component stop markers. No newVivado/RTL/OOC. Host089fixture lock missing FAIL retained;090584/584/current556 PASS. Current compiledDUT/TB same as prior completed tools; fullworker archive identity is not upgraded.

| Evidence | Scope/status | Bytes | SHA-256 |
|---|---|---:|---|
| [Host089 new cancellation fixture missing runtime lock retained](../results/HOST_NETWORK_TESTS_089.json) | FAIL | 374 | `a2fc75ca2c9360f246277d142e00792a0086256c3ff606b66f685c02fbe2d238` |
| [Host090584of584 withcooperative synthesis pause control](../results/HOST_NETWORK_TESTS_090.json) | PASS | 252 | `112d561c90eb7610a82ebcaf067935063ab9dd09f2bc8761ec81e8140eee08ab` |
| [Eight actual generated Tcl gate-only processes no Vivado](../results/legacy_rx_integration_validation_001/stop_gate_review_001/STOP_GATE_QA.json) | PASS_EIGHT_GENERATED_TCL_GATE_EXECUTIONS_ONLY | 20604 | `f2825b7eef3108552298919bd241defc7a460c47ff5a7187bbc3030c5944591f` |
| [Current556 seal aftercontrol-only pause correction](../results/legacy_rx_integration_validation_001/CURRENT_SOURCE_ARCHIVE_002.json) | PINNED | 422892 | `c8bc0ea32f07f5ce167607186854519dbd0118508108c0f002a2631c2cc74aac` |
| [Legacy RF audit002 control correction andunchanged compiledDUT](../results/LEGACY_RX_FINAL_AUDIT_002.json) | PASS_BOUNDED_LEGACY_RX_RF_OOC_TIMING_UNQUALIFIED | 100128 | `677cfe84970538bd42e750d370b28c1725c65c32e54593c09c138f8884c0975f` |

## Legacy duplex and scoped CDC closure in new OOC model

All41 old endpoints=36Gray/4reset/1CriticalCDC10; newregistered RXenable andowned RX/TX, two constructed profiles each1553upload/113return exact. OOC884LUT/1298FF/2BRAM; scopedreview36Gray+101receivingstage paths timed/5firststagecuts,WNS+2.962/setup0/Critical0,8warnings unwaived. FullEDIF only timestamp differs. Host091591/591,current565pins,786terminalregistry. No ADC/decoder/C/ASCII/FW/DMA/physicalqualification/P3open/RF. Details:[LEGACY_CDC_REVIEW.md](LEGACY_CDC_REVIEW.md).

| Evidence | Scope/status | Bytes | SHA-256 |
|---|---|---:|---|
| [NewOOC inventory001 missing output-root Tcl failure retained](../results/legacy_cdc_inventory_001/LEGACY_CDC_RECEIPT.json) | FAILED | 6140 | `8ee9f117555c44db47246610600c499a12a07c4dee2a99bcf127baf963fd0334` |
| [Readonly oldSM all41 timedcrossing endpoints andnetlist inventory](../results/legacy_cdc_inventory_002/LEGACY_CDC_RECEIPT.json) | PASS | 6261 | `540e396be261e6692c1548269a734e53b661722979126eaa9825026ad66e1ba2` |
| [Actual41 topology36Gray4reset1CriticalCDC10 and101chain edges](../results/legacy_cdc_validation_001/CLASSIFICATION_002.json) | ALL41_CLASSIFIED_ONE_REAL_CDC10_NOT_WAIVED | 67309 | `a06506834e2f897d21b466c40d8f2d640458dba8bf683c5fb51bed091cbe0185` |
| [Duplex001 fixture declaration compile failure retained](../results/legacy_duplex_001/LEGACY_RX_RECEIPT.json) | FAILED | 53606 | `87113a781e2ee788949d923e41e1630c8c31e69d9ff39b2bd211ff738080339f` |
| [Duplex002 unknownREADY source-model bound failure retained](../results/legacy_duplex_002/LEGACY_RX_RECEIPT.json) | FAILED | 54982 | `ed3e861f0d19bdd6e62319cb4f04198eba042469f3f45e4af53b911574214fd8` |
| [Duplex003 originalMAC upload plusconstructed RF return execution](../results/legacy_duplex_003/LEGACY_RX_RECEIPT.json) | PASS | 54093 | `48f41086efc1f0e236af6ef2132cb0acc8ed5bd094ca206e6076724757950ba5` |
| [Two clockprofiles each1553upload113return exact nohidden captures](../results/legacy_duplex_003/LEGACY_DUPLEX_QA.json) | PASS_DUPLEX_CONSTRUCTED_RF_RETURN_AND_MAC_UPLOAD | 2715 | `4b50b7c9188f4a853b87017a077b4d936b8cc6d5bcffb7a734c1fcb2f01c32fc` |
| [Newregistered enable andowned RXTX fullSM OOC execution](../results/legacy_duplex_synth_001/LEGACY_RX_RECEIPT.json) | PASS | 33384 | `f2f5558751e75a2b73a9969108740e7c33a56e04807d4d045626d80902df1a95` |
| [FullSM884LUT1298FF2BRAM zeroDSP blackbox](../results/legacy_duplex_synth_001/LEGACY_RX_SYNTH_QA.json) | PASS_SEPARATE_LEGACY_COMPONENT_OOC_PHYSICAL_UNQUALIFIED | 2085 | `7f60274f3c5de66a0163d910e4161ed4f1620b9f6fa297367e0bab1b0cbb119b` |
| [Review001 design-name identity guard failure retained](../results/legacy_cdc_review_001/LEGACY_CDC_RECEIPT.json) | FAILED | 6418 | `f6eee1746fe96e709926a74f6468a5f0d5cebf774f8a2bb2291fd32d7937bc99` |
| [Review002 falsepath query-object assumption failure retained](../results/legacy_cdc_review_002/LEGACY_CDC_RECEIPT.json) | FAILED | 6418 | `665e7e9e796d39f9e3ff4c5dcd3a4861239c13a205bf6e7288aafe2df30ffb55` |
| [Same newDCP scoped36Gray and5single-bit first-stage review](../results/legacy_cdc_review_003/LEGACY_CDC_RECEIPT.json) | PASS | 6535 | `1188432ddb37165a27908d9a6215536ff2fe797fd5c58b533119db19f72b1426` |
| [Critical0 modelsetup0 WNS2.962 and101receiving paths timed](../results/legacy_cdc_review_003/LEGACY_CDC_QA.json) | PASS_SCOPED_LEGACY_CDC_REVIEW_PHYSICAL_UNQUALIFIED | 46411 | `2ec17f32af2c7df5b66f3d13e97b94812da85e999d13c8139c6d42030992f9d2` |
| [Independent saved226return3106upload andscoped timing accounting](../results/LEGACY_CDC_ANALYSIS_001.json) | PASS_SAVED_DUPLEX_AND_SCOPED_TIMING_ACCOUNTING | 3437 | `3d07c4d6cc8227f7082908153042b9dbfa74aa05161743e63c58c8cb8e6219a9` |
| [FullEDIF identical exceptone serialization timestamp](../results/legacy_cdc_validation_001/NETLIST_IDENTITY.json) | FULL_EDIF_EQUAL_EXCEPT_ONE_SERIALIZATION_TIMESTAMP | 1758 | `0a584f0925e366e0a9542bebb7e8c09218b30e1804585a5b397d1cf2047452fa` |
| [ReferenceRX trigger source sideinfo disabled ACKbeforewrite](../results/legacy_cdc_validation_001/REFERENCE_RX_MODE.json) | REFERENCE_SOURCE_RX_TRIGGER_SIDEINFO_DISABLED | 597 | `0e6222089a6d2040737ee1f7d6d64d6f8abbc850e450921767c7315764fe4ddd` |
| [Host091591of591 current565source regression](../results/HOST_NETWORK_TESTS_091.json) | PASS | 252 | `bb02ef2d6acd05bbb287fc5e31b97594264f54e84e7481052d2c328b08db642e` |
| [Current565 source archive andcompiledDUT identity](../results/legacy_cdc_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 421460 | `32742dba0c11edc3653ea6018528b5e9cb3e722c1eefebc9a618caa00e0292e6` |
| [Duplex CDC final source-process-scope audit](../results/LEGACY_CDC_FINAL_AUDIT_001.json) | PASS_DUPLEX_SCOPED_CDC_REVIEW_PHYSICAL_UNQUALIFIED | 104719 | `59a39d796293624316e4d676eaf28d591f6493712cf1fdb2465f6b61a31da52e` |

## ASCII consumer boundary and original memory violations

Original known/unknown commands overrun cmdtab; long/no-NUL inputs confirmed separately. Isolated candidate14grammar/46checks/10000byteinputs; six SAVED PS payloads→original readReg body with Host stubs only. Host092586nonnetworkPASS+11socket-denied retained; same581sources Host093 localhost11/11PASS. 809terminalregistry/owned0. No actual DMA/FW/router-fault delivery or new RTL/P3/RF. Details:[LEGACY_ASCII_CONSUMER.md](LEGACY_ASCII_CONSUMER.md).

| Evidence | Status/scope | Bytes | SHA-256 |
|---|---|---:|---|
| [ASCII001 original Fortify abort specificity failure retained](../results/ascii_consumer_001/ASCII_CONSUMER_RECEIPT.json) | FAILED | 17415 | `021c290585e1a45f282badd8a8e69859308d341ce7d2956cde4d0897c01debcf` |
| [ASCII002 original negatives valid but LSan ptrace blocked retained](../results/ascii_consumer_002/ASCII_CONSUMER_RECEIPT.json) | FAILED | 20598 | `45b335d42a761a2e263ec8629c64c46b9f4467cfdba4ae222e1340c5d836baf8` |
| [ASCII003 original ASan negatives and strict isolated candidate execution](../results/ascii_consumer_003/ASCII_CONSUMER_RECEIPT.json) | PASS | 25042 | `efefbdae302a8c27ecc6b28df632bc00d7eee9fe0f87dad8235a8817e48b26fe` |
| [Four original memory violations 14command46checks10000byteinputs six savedPS](../results/ascii_consumer_003/ASCII_CONSUMER_QA.json) | PASS_ISOLATED_ASCII_LENGTH_AND_GRAMMAR | 4259 | `7144e6d3a6194eeae0d2633449fac2b13ec8ec93173d6c7e3f43d8c2b5dd3935` |
| [Actual source recv status-only missing BSP and length contract](../results/ascii_consumer_validation_001/REFERENCE_FINDINGS.json) | SOURCE_OBSERVATIONS_NOT_DEPLOYED_IDENTITY | 3392 | `b6d09752a7706a23bee44f8b4593c2192911410ccdd1daddf8eba2b9609ac8ba` |
| [Host092586nonnetwork PASS eleven restricted socket errors retained](../results/HOST_NETWORK_TESTS_092.json) | FAIL | 1062 | `d4a703b1db33699a321f6a5d11be07814a3191f2e77e56046b82b7edf9cd11c5` |
| [Host093 same581source localhost HTTP TLS elevenofeleven PASS](../results/HOST_NETWORK_TESTS_093.json) | PASS | 278 | `1d02b3d03de3efd53064b6981e018cd879ae7a0f8d87e4278e1c2f3f52d4bdd2` |
| [Current581source archives with original command references](../results/ascii_consumer_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 435361 | `4fd534be05dc042ca07710b28ec5d79d5e5d6a0526fc41e7cd585a38ff1def13` |
| [ASCII sourceprocessscope audit protected original files](../results/ASCII_CONSUMER_FINAL_AUDIT_001.json) | PASS_ASCII_HOST_STUBS_AND_SAVED_PS_REPLAY | 96343 | `f642808d33894a4e41109e173fd967f518ef6e425a1bade3caa447efa288f98b` |

## Same-run legacy MAC and C event delivery

New MAC/SM/C execution:9eventACKs/6freshPS/2freshHRE/1routerfault,127freshRTLcallbacks/1originalregisterwrite/1pendingHRT/0TXcompletion. Fault after2PS continues; each1553upload/113constructedreturn exact. Host095604/604/current586pins/820terminal. 001compileFAIL and Host094reader failures retained; direct library pin and base-template scope clarified without changing002. Actual FW/DMA/IRQ/returnTX/physical/25ms/RF unqualified. [Details](LEGACY_CONTROL_EVENTS.md).

| Evidence | Status/scope | Bytes | SHA-256 |
|---|---|---:|---|
| [LegacyControl001 declaration order compile failure retained](../results/legacy_control_001/LEGACY_RX_RECEIPT.json) | FAILED | 62170 | `66a9623f129b25d8320a88f50c1faf3c05a2e8e3c261a3fa1d6a016bdb6b3216` |
| [LegacyControl002 same-run MAC duplex and real C actor execution](../results/legacy_control_002/LEGACY_RX_RECEIPT.json) | PASS | 74370 | `fbd1aa04060f2ca1e59c47e7526671d98e97b1f820e3238e9f1b0c311f839364` |
| [Nine event ACKs six PS two HRE one router fault and pending HRT](../results/legacy_control_002/LEGACY_CONTROL_QA.json) | PASS_SAME_RUN_MAC_ASCII_AND_C_ROUTER_FAULT | 2979 | `b799dece035ecb848f1351909dba5c7f0e76a274a4d492ce0b52bdab0ba9fc13` |
| [Fresh C callbacks127 one real register transaction zero TXcomplete](../results/legacy_control_002/LEGACY_CONTROL_NATIVE_QA.json) | PASS_FRESH_MODEL_EVENTS_TO_C_ACTOR | 120435 | `4b963d4eda01f2da2390fd1b0860cdf49cbb081bc0a2d6f60c9b315dd37f1bd9` |
| [Independent accepted trace bytes and ACK cycle identity accounting](../results/LEGACY_CONTROL_ANALYSIS_001.json) | PASS_INDEPENDENT_ACCEPTED_TRACE_EVENT_ACK_BYTES | 5860 | `6abe6212e3893d7e2768ef88dee5da46c34c4b476fa5a4cb7f7913e0f6b5ec07` |
| [Native binary pinned in QA and future receipt-only field change](../results/legacy_control_validation_001/NATIVE_BINARY_BINDING.json) | PINNED_WITHOUT_REWRITING_ACCEPTED_RECEIPT | 1715 | `edcdec4a7fb826f2a8af8f63a04c6c8bc22e4e05333c4badf4cd3eccfc92555b` |
| [Base component template C flags scoped against composite proof](../results/legacy_control_validation_001/COMPONENT_SCOPE_NOTE.json) | CORRECTION_WITHOUT_MUTATING_ORIGINAL_OUTPUTS | 1909 | `47a8fecee09b6f670194a2492bf7dde4ee67f17ee3def41575211a7172ddc853` |
| [Host094 new trace-reader and receipt-field failures retained](../results/HOST_NETWORK_TESTS_094.json) | FAIL | 513 | `e75b3dc048c7110d875aacd61498bfdb3a8adea54cf0bc8e26ee415b119e0fc1` |
| [Host095 full604of604 current586source regression](../results/HOST_NETWORK_TESTS_095.json) | PASS | 252 | `da056519358c3f1ad4391769f02e36841d0e1cc778aceeae41dfdfd5ddb7dc5f` |
| [Current586 source archives executed DUT driver C bytes unchanged](../results/legacy_control_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 439104 | `16f7a3aa06833361311a55c999609f854ad6846cb00be9bc0528ebf1a5f64667` |
| [Same-run event final source process and scope audit](../results/LEGACY_CONTROL_FINAL_AUDIT_001.json) | PASS_SAME_RUN_MAC_C_EVENT_DELIVERY_FIRMWARE_UNQUALIFIED | 96831 | `4f3b5de968d690a92e58cdf005416769463fbb346d17e0a20a152a385a803307` |

## Same-run return MAC and matching C TX completion

68wire/FCS=6PS/58SM/2HRT/2ARP; C pending retired after2matching digitalTERM events, normalfinal0fault/0pending/seq2;202freshRTLcallbacks/2originalVHDLwrites. MACstall679onlycase0; case1RXfault/0MACstall, combinationunqualified. 001static-taskFAIL prefixeffects retained;002XSim/C7commands0 butoldanalysisoverassertionFAIL kept;newreadonlysavedanalysisPASS, no simulationrerun. Host096612/612/current590pins/836terminal. Actual FW/DMA/PHY/TXfault/cancel/continuousRF unqualified. [Details](LEGACY_RETURN_CHAIN.md).

| Evidence | Status/scope | Bytes | SHA-256 |
|---|---|---:|---|
| [Return001 concurrent static wait task failure and partial effects retained](../results/legacy_return_001/LEGACY_RX_RECEIPT.json) | FAILED | 77196 | `eee3ad54106e276c36e187a4c23c5c12a550738f6b523e706816f2d811e634e5` |
| [Return002 seven commands success but old analysis overassertion retained](../results/legacy_return_002/LEGACY_RX_RECEIPT.json) | FAILED | 77168 | `4662c516697c13e09c64318846d0b54ba6aea3c17276ca4849f85fc3bc5b8033` |
| [Fresh C return actor202callbacks two matching TXcomplete and clean seq2](../results/legacy_return_002/LEGACY_RETURN_NATIVE_QA.json) | PASS_FRESH_MODEL_EVENTS_TO_C_ACTOR | 183945 | `dba9087b862ce9585ba8362244541016a582c385c8fb96ef2e7a431891385593` |
| [Saved analysis68FCS sixPS58SMtwoHRT with exact C bytes and owner](../results/legacy_return_saved_analysis_001/LEGACY_RETURN_QA.json) | PASS_SAME_RUN_RETURN_MAC_AND_C_TX_COMPLETION | 35525 | `efca21998abfbaf73b84d95597e44fa9bbc576ec02e20d25cfe364b17037dac9` |
| [Exact saved analysis method archived for future module edits](../results/legacy_return_validation_001/SAVED_ANALYSIS_METHOD_BINDING.json) | PINNED | 754 | `2e9d48ae33108c7c41d464f4a2dbf994a7f6d5cf263cc9e6a23491e21f88ada2` |
| [Generator constants prepare driver prefix unchanged after execution002](../results/legacy_return_validation_001/GENERATOR_PREFIX_IDENTITY.json) | EXACT_BYTES_IDENTICAL | 846 | `dde1e99cf6f1959f2dcead9b8e91e7cdc274920433ecb57e11a3d82080dc6a79` |
| [Failed001 known two successful C AXI outputs with incomplete run scope](../results/legacy_return_validation_001/FAILED_PREFIX_SCOPE.json) | PARTIAL_EFFECTS_RETAINED_NOT_EXECUTION_PASS | 1192 | `dd4f479ecf8fdd39060f24826d51e2e894bd1d2fa8a8d6f8dad97aba6696ac46` |
| [Current590source full archive and original shared source preservation](../results/legacy_return_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 441573 | `2b8129d18a75bd053f52921015b3903df92fb8286f62923b57834ca6e70921e5` |
| [Host096 complete612of612 current590source regression](../results/HOST_NETWORK_TESTS_096.json) | PASS | 252 | `cad3958804262beb594d334dbf39a7b5c76029bbb63564727450d17e54a17f12` |
| [Return MAC C final evidence source process and physical scope audit](../results/LEGACY_RETURN_FINAL_AUDIT_001.json) | PASS_SAVED_ANALYSIS_OF_SAME_RUN_RETURN_MAC_C_COMPLETIONS | 97296 | `37dffc9cec150820d0c15919ab708d9c0a1ec1005dabbbc0a580161013e812da` |

## Same-run return faults, late completion, C cancel and RX queue/MAC stall

Five cases107wire/FCS,430freshcallbacks/4originalVHDLwrites; fault+TERM nohealthycredit, latecallback rejected, twoC-onlycancels keepstickyfault and account submittedTX once. RXqueuefault+79stall with postfault2PSwire replies. Faultreturn107input/88out/19buffered/6unaccepted and8/56byteMACpartial preserved. Compile001FAIL kept;002sevencommands0/PASS; originalanalysis25unstartedlabel corrected in newreadonlyanalysis002, no simulationrerun. Host097620/620/current595sources/847terminal. Actual FW/DMA/physicalclock/25ms/RF_STOP/RF notqualified. [Details](LEGACY_RETURN_FAULTS.md).

| Evidence | Status/scope | Bytes | SHA-256 |
|---|---|---:|---|
| [Return fault001 generated syntax compile failure no C or XSim](../results/legacy_return_faults_001/LEGACY_RX_RECEIPT.json) | FAILED | 86337 | `1b8283e7dd6cedcc986313386446eaa5982b244e76c23ad576e371a67886578a` |
| [Return fault002 five same-run cases seven successful commands](../results/legacy_return_faults_002/LEGACY_RX_RECEIPT.json) | PASS | 99084 | `e24a829780c0b048b3868ea39dc5a616689e35b29c12d7963fd5a8d68df75e3a` |
| [New430callbacks four originalVHDL writes and exact C fault cancel closure](../results/legacy_return_faults_002/LEGACY_RETURN_FAULT_NATIVE_QA.json) | PASS_SAME_RUN_FAULT_CANCEL_C_ACTOR | 407077 | `b94a981f23cd866d603292cde943a234ff94c3c9227c809a990d5e1ebb49ca59` |
| [Same-run107wire and corrected accepted buffered unaccepted prefix analysis](../results/legacy_return_fault_saved_analysis_002/LEGACY_RETURN_FAULT_QA.json) | PASS_SAME_RUN_RETURN_FAULT_CANCEL_AND_RX_STALL | 94764 | `e9ec78e05dfc5053cd3a902f0eaabd2b957736cba79cacdc3492958b4165af30` |
| [Execution and original analysis preserved with explicit classification correction](../results/legacy_return_fault_validation_001/ACCEPTED_EXECUTIONS.json) | PINNED | 1882 | `3628080dbbded25ccb6eb2e14e9ef561c01842758f5cfecb223969cafcdbb63d` |
| [Exact saved fault analysis method archive binding](../results/legacy_return_fault_validation_001/SAVED_ANALYSIS_METHOD_BINDING.json) | PINNED | 828 | `45731a1ff42e76e0fb065f9058212653547b70e8fbe0e7dfa81e896f2b5f867e` |
| [Current595source complete archive](../results/legacy_return_fault_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 449008 | `0a2188b94cf632e6977a6ec83d3f1b9623cf3b282b7c77fdb052fd915e808f4f` |
| [Host097 complete620of620 current595source regression](../results/HOST_NETWORK_TESTS_097.json) | PASS | 252 | `dc106d7730e81214ad551086a08465e6d5b2ee944ee783ae66745a25c945b713` |
| [Fault cancel RXstall final source process immutable history audit](../results/LEGACY_RETURN_FAULT_FINAL_AUDIT_001.json) | PASS_RETURN_FAULT_CANCEL_AND_RX_STALL_OFFLINE | 104074 | `c709c57091238dd950b1a55e165d5756545f6f10bfed419ee28941cbf9027c25` |

## Full legacy RX/return assembly resources and endpoint accounting

One originalMAC/sharedRX/legacyUDP/bidirectionalSM/return top OOC11148LUT/13368FF/26BRAM/0blackbox. Firstresource DCP kept afterconstant-alias queryFAIL; newownDCP readonlyquery/savedanalysis noresynth/P3open.1043bits=968sharednet/65aliases/9constants/1unusedinputLAST;13426clockpins/8947resetendpoints. CDC Critical0/29warnings, setup41/WNS-.327 andnumericKEEPcritical retained. Newtopbehavior/independentreset/actualfirmware/physical/25ms/RF pending. Host098627/627/current602sources/851terminal. [Details](LEGACY_ASSEMBLY_MAPPING.md).

| Evidence | Status/scope | Bytes | SHA-256 |
|---|---|---:|---|
| [Assembly001 resource mapped but constant hierarchy query failure retained](../results/legacy_assembly_synth_001/LEGACY_RX_RECEIPT.json) | FAILED | 40267 | `7dd1e15ce0185eae17b0c5cc4f4be3a2e1c527aeaa54cc321298e7a43a6d9966` |
| [Mapped assembly DCP resource prefix and unclosed timing warning scope](../results/legacy_assembly_validation_001/RESOURCE_PREFIX.json) | MAPPED_DCP_RETAINED_AFTER_BOUNDARY_QUERY_FAILURE | 3435 | `16f2224a94131fa8c1811458a47c5b5e5293e13a8e14d3c8fc64925d1512ae3e` |
| [New assembly DCP read-only query no resynthesis or P3 input](../results/legacy_assembly_review_001/LEGACY_ASSEMBLY_REVIEW_RECEIPT.json) | PASS | 3903 | `6f3a59c37e24c1ff31786122b113d15b0dbec49333a9f27b2e7e7fbe4c0ba46b` |
| [All1043 endpoint observations with aliases preserved before classification](../results/legacy_assembly_review_001/LEGACY_ASSEMBLY_OBSERVATIONS.json) | READONLY_MAPPED_ENDPOINT_OBSERVATIONS_REQUIRES_CLASSIFICATION | 19864 | `a4e456769c7cf7f7ddedb349b8be557be7a4c91bb8ba1bcc9482642f7180e788` |
| [Full assembly saved accounting968nets65aliases9constants1unusedLAST](../results/legacy_assembly_saved_analysis_001/LEGACY_RX_SYNTH_QA.json) | RESOURCE_PASS_LEGACY_ASSEMBLY_CDC_REVIEW_REQUIRED | 450341 | `6fa2f15b92b81d732fd1fbd6b24a93d7b9405b1df18969c158bb76c36763dfe7` |
| [Exact assembly synthesis classification review method archives](../results/legacy_assembly_validation_001/METHOD_BINDING.json) | PINNED | 1834 | `2d3135fe39e0089b43f2f7f6e585e7968d91ad0e93afa052d4d2ccb83b7cebb1` |
| [Five exercised instance bodies mechanically composed into new top](../results/legacy_assembly_validation_001/TOP_DERIVATION.json) | PINNED | 21996 | `b95ff6b74b1e52558c294fdc92954110f88d5b2860552cf78a9848593d40151b` |
| [Historical XSA and installed Vitis compiler DMA sources only no BSP binding](../results/legacy_assembly_validation_001/FIRMWARE_INPUT_DISCOVERY_002.json) | VITIS_CROSS_COMPILER_FOUND_GENERATED_PROJECT_BSP_STILL_UNBOUND | 1529 | `75348453043eafafa1cdfc780ee58e43f2024f32656e0d7dd6d9e70635114b5b` |
| [Current602source complete archive](../results/legacy_assembly_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 452104 | `799e33b8b1a146607a381e7f73acad15b60ac998b16b13a35ca7b12c06352911` |
| [Host098 complete627of627 current602source regression](../results/HOST_NETWORK_TESTS_098.json) | PASS | 252 | `08ce9b27cd035063e370afe0faf73421c3b29cc6674f350f466c70a10fb83091` |
| [Assembly resource endpoint source process historical artifact final audit](../results/LEGACY_ASSEMBLY_FINAL_AUDIT_001.json) | PASS_RESOURCE_AND_ENDPOINT_ACCOUNTING_BEHAVIOR_CDC_PHYSICAL_PENDING | 98990 | `6005f45121be0f01cfe0115a1a4f95586d062109acdac1500b2c0b02e52b0d9d` |

## Canonical assembly behavior, cold reset orders and retained reset lifetime gap

Actualtop two cold profiles/new same-run68wire/202callbacks/2VHDLwrites,1553upload/113return each,2matchingC TERM completions.001posedgeREADYrace FAIL retained with2HREwords/onePS;negedgeREADY002sevencommandsPASS. Three completed reset-onlyprobes9FCSframes fromFAILED001 reused without reexecution, separate from002C: RX interruptedHRC noHRE/no fault, RFreset auto-resume/no fault, UDPreset retainedfault1/fence. Newtop naturalMACstall0/0; actualFW/domainresetlifetime/physical/25ms/RF_STOP pending. Host099636/636/source606/867terminal. [Details](LEGACY_ASSEMBLY_BEHAVIOR.md).

| Evidence | Status/scope | Bytes | SHA-256 |
|---|---|---:|---|
| [Canonical assembly001 posedge READY race failed main prefix retained](../results/legacy_assembly_behavior_001/LEGACY_RX_RECEIPT.json) | FAILED | 85524 | `41ff7715d5e595388d82cbae9064f5342f2ed169805700c9ab7207f02f16704c` |
| [Three completed reset-only probes9FCSframes inside FAILED001 preserved](../results/legacy_assembly_behavior_validation_001/RESET_PREFIX_QA.json) | PASS_BOUNDED_RESET_OBSERVATIONS_WITH_LIFETIME_GAP | 6726 | `0c5d935616da0496990b51f45bd783624d332512dc3d9cef252ed4711a996b41` |
| [Canonical assembly002 actual top seven commands PASS](../results/legacy_assembly_behavior_002/LEGACY_RX_RECEIPT.json) | PASS | 82708 | `dc56fc484c064aa40e20e2371cf0cbfa5ba3fb2aad76f01c6ca7e5522ac3f1eb` |
| [New canonical top C202callbacks two VHDLwrites and two matching TERM](../results/legacy_assembly_behavior_002/LEGACY_RETURN_NATIVE_QA.json) | PASS_FRESH_MODEL_EVENTS_TO_C_ACTOR | 188906 | `4805e08ba169f7cb70123886e1a45af3cdadfe47bac6390569034b35cb9d22f3` |
| [New canonical top same-run68wire exact C source and full streams](../results/legacy_assembly_behavior_002/LEGACY_RETURN_QA.json) | PASS_SAME_RUN_RETURN_MAC_AND_C_TX_COMPLETION | 35085 | `e237cb9451c77fc0183c4e15d71f9696f3d675fdec5d67321ff82d97463b9b43` |
| [Canonical behavior two cold orders and retained reset lifetime gap](../results/legacy_assembly_behavior_002/LEGACY_ASSEMBLY_BEHAVIOR_QA.json) | PASS_BOUNDED_CANONICAL_ASSEMBLY_WITH_RESET_LIFETIME_GAP | 6628 | `192c06226cf0c188933e091b8022fa8bfd95ead327520279c7bd9396b0986872` |
| [Exact generator analysis bytes and scoped artificial stall diff](../results/legacy_assembly_behavior_validation_001/METHOD_BINDING.json) | PINNED | 1480 | `5e754c10ef2c2fa8f0a8561161cf5a58b0a1ddb39f4f90323185f253e9e17b93` |
| [Current606source complete archive](../results/legacy_assembly_behavior_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 460627 | `37c600313fc65b5115259aff125abb5544b07d4b7a08629ecae3412bc07817db` |
| [Host099 complete636of636 current606source regression](../results/HOST_NETWORK_TESTS_099.json) | PASS | 252 | `f5b56ffa1d3ced39b441c87a1a30bd0e8b152931a63beeadde8b2a5ebdd7c612` |
| [Canonical behavior reset-prefix identity source process final audit](../results/LEGACY_ASSEMBLY_BEHAVIOR_FINAL_AUDIT_001.json) | PASS_BOUNDED_CANONICAL_ASSEMBLY_RESET_LIFETIME_GAP_REMAINS | 99652 | `af978228437efe4e3b32649f7245de53a3b05892850286c4cc31d1b128d6c313` |

## Registered reset lifetime / destination-domain release

Five current MAC/C cases110wire/505callbacks/5VHDLwrites; three warm reset causes2/4/1 retained, no healthy HRT completion. Initial OOC111Critical and first domain OOC2Critical preserved; current registered launch zeroCritical but timing/warnings/physical pending. Seven guard units and34check unit retained from earlier executions, not rerun. Fixture teardownFAIL preserved, actual final VHDLcounter unavailable there. Host102646/646/current622source; historicalHWH DMA map not currentBOOT. [Details](LEGACY_RESET_LIFETIME.md).

| Evidence | Status/scope | Bytes | SHA-256 |
|---|---|---:|---|
| [Initial fence OOC saved resource and111Critical observations analysisFAIL preserved](../results/legacy_lifetime_validation_001/OOC_PREFIX_001.json) | RESOURCE_SAVED_ANALYSIS_FAILED_NEW_CDC_CRITICAL_REQUIRES_FIX | 88926 | `f5c99a535ea96267ed1cdc767a84423ed7e65b62cbce2633b05007480702472e` |
| [First domain fixture teardownFAIL complete nativeQA retained finalVHDLcounters unavailable](../results/legacy_lifetime_cdc_001/LEGACY_RX_RECEIPT.json) | FAILED | 104381 | `545e90013b8f9dc6e6d4e0c597ee0a1fe549d7365f13b133731d51e85e833f5d` |
| [Completed domain reset34checks insideFAILED001 preserved without unit rerun](../results/legacy_lifetime_validation_001/DOMAIN_UNIT_PREFIX_001.json) | COMPLETED_34_CHECKS_INSIDE_FAILED_CDC001_RETAINED_NOT_REEXECUTED | 1426 | `03190fb88b312874e65c408ed0375b073eb0ebad89bc85ad1c27aef06c5c2df9` |
| [Domain release five same-run110wire C cases after teardown fix](../results/legacy_lifetime_cdc_002/LEGACY_LIFETIME_QA.json) | PASS_DESTINATION_DOMAIN_FENCE_AND_C_OWNER | 102131 | `4ae050c1d8a4b6c7bdb84f54f12197269f97aa030440f8f861374951f090ab82` |
| [First domain release OOC resource with two remaining combinational reset CDC10](../results/legacy_lifetime_cdc_synth_001/LEGACY_RX_SYNTH_QA.json) | RESOURCE_PASS_RESET_LIFETIME_CDC_TIMING_REVIEW_REQUIRED | 456032 | `19543963e5a0fc2ac326ecf3c237d14bcab97c8441a0d94835ff5957b56107d2` |
| [Registered reset launch current five cases110wire exactprefix and fault completion](../results/legacy_lifetime_cdc_003/LEGACY_LIFETIME_QA.json) | PASS_DESTINATION_DOMAIN_FENCE_AND_C_OWNER | 102131 | `1d349e5662c84516f0f14b7cd49a41c3acccee51bd9475c7e289476fd18f14ae` |
| [Registered launch same-run505callbacks5originalVHDLwrites C fault ledger](../results/legacy_lifetime_cdc_003/LEGACY_LIFETIME_NATIVE_QA.json) | PASS_OBSERVED_LIFETIME_FAULT_TO_C_OWNER | 452463 | `13e7faa3552b578ff69d1b9713495cd486c5170c48fe7049bfb9cdc4a82ba72b` |
| [Registered launch full legacy assembly OOC zeroCritical CDC unqualified physical timing](../results/legacy_lifetime_cdc_synth_002/LEGACY_RX_SYNTH_QA.json) | RESOURCE_PASS_RESET_LIFETIME_CDC_TIMING_REVIEW_REQUIRED | 455947 | `64e01e4a88dbf6583715f55e60e22608a4b348105a62d79cfc86b056ddc0c4ec` |
| [Historical HWH two simple DMA and PLIRQbits source binding BSP and BOOTunknown](../results/legacy_lifetime_validation_001/HISTORICAL_HWH_DMA_BINDING_001.json) | HISTORICAL_METADATA_BOUND_CURRENT_BSP_AND_BOOT_UNKNOWN | 121778 | `0a75b3719c9a82758752cf4492e00e8263278032539bbf477d456c4c06a3a908` |
| [Host102 full646of646 current622source matching wait and prepost pins](../results/HOST_NETWORK_TESTS_102.json) | PASS | 252 | `6ced700752e3b2cb837558842b0872e5e3b31a6cb36bba50237be644edaac92d` |
| [Current622source complete archive registered reset launch](../results/legacy_lifetime_validation_001/CURRENT_SOURCE_ARCHIVE_002.json) | PINNED | 470120 | `55982081ba254956d1cf73a41d0aa4396deb7ed4fab77d53c52cb030cc990c76` |
| [Lifetime current registered launch sources receipts history process final audit](../results/LEGACY_LIFETIME_FINAL_AUDIT_002.json) | PASS_DIGITAL_FENCE_AND_RESOURCE_REVIEW_PHYSICAL_UNQUALIFIED | 106642 | `5bcd99bbe642ba6066416495a79f2b5517a36cc05434e887f8028e586de4ed78` |

## Lifetime scoped model timing and historical A53 platform inputs

New own-DCP review44FAIL→0/WNS+2.633/Critical0;36Gray/105receiving arcs/two same-clock reset paths remain timed, netlist/INIT unchanged. Actual SM reset INIT1 cold-clock-stop contract pending. Historical BSP1109files/privateCMake overlay, IDs0/1 and GIC121/122,11A53objects=6retained+5new; no firmwarelink/actualDMA/currentBOOT. Host103657/657/source627/914terminal. [Details](LEGACY_LIFETIME_TIMING.md).

| Evidence | Status/scope | Bytes | SHA-256 |
|---|---|---:|---|
| [Timing policy derivation firstFAIL before Vivado admission retained](../results/legacy_lifetime_timing_review_001/LEGACY_LIFETIME_TIMING_RECEIPT.json) | FAILED | 2856 | `fed806ec5d6c9f679790692e0c5c3b0ee9a72bf19f64d3b5454c4e75f248c687` |
| [Actual44 endpoint pairs equal Tcl quoting correction evidence](../results/legacy_lifetime_timing_validation_001/QUERY_CORRECTION_001.json) | ACTUAL_44_ENDPOINT_PAIRS_IDENTICAL_TCL_STRING_REPRESENTATION_DIFFERED | 1045 | `27943a05bf763646814c93192fb2dc40caf25c7d1563cf3551a6df6a1cb9ab34` |
| [SM reset reference INIT1 observation original guardFAIL retained](../results/legacy_lifetime_timing_review_003/LEGACY_LIFETIME_TIMING_RECEIPT.json) | FAILED | 8348 | `323a57f43f52d1ee0b9608e0ffd5254283b8f05565c848250da7634f8e6fc265` |
| [Scoped whole-model timing zeroFAIL WNS2.633 Grey36 stages105 resetpins4](../results/legacy_lifetime_timing_review_005/LEGACY_LIFETIME_TIMING_QA.json) | PASS_SCOPED_MODEL_TIMING_PHYSICAL_UNQUALIFIED | 35197 | `59902ff85efb8c15cd4cd29c5b38d0e5b86234290f10c190b39520db18109a0c` |
| [Derived policy exact diff and installed vendor timing sources](../results/legacy_lifetime_timing_review_005/METHOD_BINDING.json) | PINNED | 3144 | `8d7b2733fc22a7b712d2772ccd5c6ba91458626df6f6251b7c020209c627f990` |
| [Historical BSP firstFAIL bundled CMake libidn11 ABI retained](../results/historical_a53_bsp_001/RECEIPT.json) | FAILED | 1679 | `b38c01ac048295e5509927d8c4afb7ab589663cfb31c8877225b8efc77f92c8e` |
| [Historical BSP1109sources private CMake overlay only no currentBOOT](../results/historical_a53_bsp_003/RECEIPT.json) | PASS_HISTORICAL_BSP_SOURCE_GENERATION_ONLY | 1853 | `7323e78a0f516c2fad5f2a49c38af0a58cb179a198485931728df69e8892c454` |
| [Generated real BSP headers installed by vendor make include targets](../results/historical_a53_headers_001/RECEIPT.json) | PASS_GENERATED_REAL_BSP_HEADER_INSTALL_ONLY | 362615 | `fec75ee83ffd67c748476929cc4100bd774e9f4c8fb8679dadee179533639ac3` |
| [A53 objectonly11 aggregate6retained5new actual headers no firmwarelink](../results/historical_a53_control_objects_004/RECEIPT.json) | PASS_AARCH64_OBJECTS_ONLY_NOT_FIRMWARE | 129389 | `7718020d99b2131fdfacdd4b795d7b494ddb6ff14cfee6f51ddcf4c3adbb029f` |
| [Host103 full657of657 current627source matching wait](../results/HOST_NETWORK_TESTS_103.json) | PASS | 252 | `6f6fc25b53d8385983c1055647b54e85235ac0f240073360ec8fbb0dbb234d3f` |
| [Current627source complete timing review archive](../results/legacy_lifetime_timing_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 476050 | `392be880b1f3966f688ab640e95f396d4cba0b49eba222b350dba7112fd35a34` |
| [Timing source history process BSP and A53 object identity final audit](../results/LEGACY_LIFETIME_TIMING_FINAL_AUDIT_001.json) | PASS_MODEL_TIMING_HISTORICAL_BSP_AND_A53_OBJECTS_PHYSICAL_UNQUALIFIED | 103687 | `1f831b0d0191ef0071f098b5600ed633fce49547535a7241db8edb1fbe26501a` |

## Cold-clock profiles and DMA RX owner / real-BSP A53 partial link

Two bounded cold profiles68wire/202callbacks/2writes; lateSMreset-low0/FIFObusy45/admission47. Native9/9 fake hooks; A53 partial11=4retained+1new+6historical. Firmware/IRQ/TXowner/physical/25ms pending. Host105671/671/source639/960terminal. [Details](DMA_RX_OWNER.md).

| Evidence | Scope/status | Bytes | SHA-256 |
|---|---|---:|---|
| [Two bounded cold clock MAC-C execution68wire202callbacks2writes](../results/legacy_cold_start_001/LEGACY_RX_RECEIPT.json) | PASS | 82645 | `a7a8fecf2646caf1f1a7e56a590f9d7c116128d51d2153a60b0d6c95fb625369` |
| [Late RF clock INIT busy gating admission47 no observed reset pulse](../results/legacy_cold_start_001/LEGACY_COLD_START_QA.json) | PASS_TWO_BOUNDED_RF_COLD_CLOCK_PROFILES | 3481 | `c15a9356e40704c6da180a7f180d826a5b17e678ba05a43a59b6df2e441406d5` |
| [DMA firstFAIL archived evidence path threeERROR retained](../results/dma_rx_owner_001/RECEIPT.json) | FAILED | 29723 | `afb4ce0b922eb1d8e4685ebd0160c6ccd74bf0d55f86c5b030d26c35dbeb073a` |
| [Two null start identities exact parent waits audited no invented ticks](../results/legacy_cold_start_validation_001/PARENT_WAIT_CORRECTION_001.json) | RESOLVED_TWO_MATCHED_PARENT_WAITS_NO_START_IDENTITY_INVENTED | 2084 | `4c8fddf2f83b55fa1b036927aef6028b0f1b838c98b24a62724b14a662010516` |
| [DMA nine nativePASS fourA53objects vendor GNU asm C11FAIL retained](../results/dma_rx_owner_002/RECEIPT.json) | FAILED | 116290 | `5fff9be4b69ea0cbddc1f20f569aef009332a547fbe4259b29a9769ac59e8bbc` |
| [DMA owner backend actual vendor A53 partial11objects fourretained onenew sixhistorical](../results/dma_rx_owner_003/RECEIPT.json) | PASS_HOST_OWNER_AND_A53_PARTIAL_LINK_NOT_FIRMWARE | 149938 | `edefdd050fd96d0a58e20b08bc8d3c322a9b6956c8a4567b227e5feeaba086d5` |
| [Host104 historical source pin mismatch retained FAIL](../results/HOST_NETWORK_TESTS_104.json) | FAIL | 485 | `8443ac8814c1594e3a4d05397867277dafd09f74ade020f6a195f465b9dee651` |
| [Host105 current639source671of671 matching wait PASS](../results/HOST_NETWORK_TESTS_105.json) | PASS | 252 | `afbec226a0d91c4b153846145d1c33c9ab6a7c154ad72eeda9d2faad84ec218e` |
| [Current639source complete cold DMA integration archive](../results/legacy_cold_start_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 482210 | `7129250b35ba703abe561f512cfc55969cb01baddca5c4c8b37b6217b08457df` |
| [Cold DMA accepted execution scope and supervisor metadata correction](../results/legacy_cold_start_validation_001/ACCEPTED_EXECUTIONS.json) | PASS_COLD_MODELS_AND_HOST_DMA_OWNER_A53_PARTIAL_ONLY | 3732 | `f0a8fc5047fa0dac9974a5534c58a812232f18ffa993dfecfa0170b3fe845e68` |
| [Cold DMA final source history processes BSP and A53 audit](../results/LEGACY_COLD_DMA_FINAL_AUDIT_001.json) | PASS_COLD_MODELS_DMA_OWNER_AND_A53_PARTIAL_LINK_PHYSICAL_UNQUALIFIED | 102156 | `9ebb4a980ee821014a800f1a4bf20937a4193183c3a676c4ae8eec2fe24b801b` |

## DMA RX/HCT/TX supervisor and A53 live relocation closure

Native15 fake-hook checks; DMA IOC is separate from exact MAC lifetime/sequence completion. A53 current4retained+1new,67public roots/98relocations/0liveundefined; raw UND2 preserved. ET_REL only,actual event CSR/MMIO/IRQ/firmware/physical pending. Host107688/688/source649/992terminal. [Details](DMA_DUPLEX_CONTROL.md).

| Evidence | Scope/status | Bytes | SHA-256 |
|---|---|---:|---|
| [DMA duplex native15PASS full vendor heap debug dependency FAIL retained](../results/dma_duplex_001/RECEIPT.json) | FAILED | 275068 | `1de841f1d1fce8f43a5e0e22b623c9b815aa0d65684583e9ea893a1bff6ceb85` |
| [All67public roots vendor section GC raw UND checker FAIL retained](../results/dma_duplex_002/RECEIPT.json) | FAILED | 408291 | `1da86724ec1648d82c81990e076445fb8cf8c1bc3fc412543452c93815884e3e` |
| [One read-only retained A53 ELF relocation query matching wait](../results/dma_duplex_validation_001/link_analysis_001/RECEIPT.json) | QUERY_COMPLETE_NOT_YET_ANALYZED | 1431 | `c743aa34619e360990e96ba463ce015a3b2a1f6aefc426b054f4a66daafaf7df` |
| [Saved analysis96relocations zero live undefined raw UND2 retained](../results/dma_duplex_validation_001/A53_RELOCATION_CLOSURE_QA.json) | PASS_ALL_PUBLIC_ROOTS_AND_LIVE_RELOCATIONS_CLOSED_NOT_FIRMWARE | 3935 | `e634f1f1b7fd3f52bfbaf845fa41531269726175887c6a24d02411564ef9419a` |
| [Historical parser exact old SHA recovered archive correction](../results/dma_duplex_validation_001/PARSER_PROVENANCE_CORRECTION_001.json) | EXACT_HISTORICAL_PARSER_BYTES_RECOVERED_SHA_MATCH | 1320 | `c87f1e2becdabe142857bb9c7b09b3c17d54343b24c9366f99d9720a424e0f9f` |
| [Current duplex guards native15 realA53 retain4 new1 public67 relocs98](../results/dma_duplex_003/RECEIPT.json) | PASS_DUPLEX_C_AND_A53_DEPENDENCY_CLOSURE_NOT_FIRMWARE | 570702 | `2da8730bdd30d6c9fdd15dd6a35e30921fbe936bcd9ead6e994eae1467faa0d5` |
| [Host107 current649source688of688 matching wait](../results/HOST_NETWORK_TESTS_107.json) | PASS | 252 | `221672c6406783d1caf11794eb4a2a5ca5915f1613516ad16cf1d22c33f03055` |
| [Current649source complete duplex integration archive](../results/dma_duplex_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 485478 | `1bac548a20be42d9198888b7607e3df06ba0725c386897beaaf93b7f2c0ad3cc` |
| [Duplex selected execution and old results distinction](../results/dma_duplex_validation_001/ACCEPTED_EXECUTIONS.json) | PASS_DUPLEX_C_AND_A53_PARTIAL_LIVE_RELOCATION_CLOSURE | 3037 | `67f670bf75a79169d29f75a7014749446f08bb771f42103df586694cef3fbb07` |
| [Duplex final source history processes BSP and link audit](../results/DMA_DUPLEX_FINAL_AUDIT_001.json) | PASS_C_DUPLEX_OWNERSHIP_A53_CLOSURE_PHYSICAL_UNQUALIFIED | 103062 | `09882239299a884b47caf8b44118aa61d3901a92db9bdfcd71c293f6d73a5d91` |

## HRT v2 exact-packet wire-event CSR / original MAC / C consumer

V1 historical;v2 commit/readback96B and gate every beat,14units/3MACcases/1event2faults, payload lastword mismatch fenced after88B/0wire/no fakeIOC. C reads same-run CSR; DMA/cache/clock fake and AXM replies saved. RealBSP2objects/104relocations/raw-live0/84globals ET_REL only. Host108697/697/source661/1016terminal. [Details](HRT_WIRE_EVENT_CSR.md).

| Evidence | Scope/status | Bytes | SHA-256 |
|---|---|---:|---|
| [Historical v1 sequence-only CSR prototype PASS superseded not current v2](../results/wire_event_001/RECEIPT.json) | PASS | 541117 | `944c38aae41366ee462caa5df2d9800b83a7f99f08525e7ce04f42c465bb99ec` |
| [Current v2 committed96byte CSR originalMAC C execution](../results/wire_event_002/RECEIPT.json) | PASS | 541119 | `43a82b3e2012260fcc81b8ff1e55cf18053105fdbeba5b116260751cd648904b` |
| [Same-run exact event one success two faults fakeDMA savedAXI disclosed](../results/wire_event_002/WIRE_EVENT_NATIVE_QA.json) | PASS_FRESH_C_CSR_TO_SAME_MAC_HRT_EVENT | 340951 | `86317577ea1699021276ce534c70004ac9c37efe7b57e71f51d86ef74fa994a4` |
| [Fourteen CSR units three MAC cases payload mismatch beforeLAST fence](../results/wire_event_002/WIRE_EVENT_QA.json) | PASS_SAME_RUN_HRT_CSR_ORIGINAL_MAC_C_EVENT | 6222 | `f538e82e99e1c425292748bab53216e75420d7c420a0c006f3d8cc8d8eb51dfc` |
| [RealBSP two event/MMIO A53 objects partial104relocations raw/live0](../results/wire_event_002/A53_WIRE_EVENT_QA.json) | PASS_REAL_BSP_EVENT_SOURCE_MMIO_OBJECTS_PARTIAL_ONLY | 17362 | `182966559ea69db18a0d5f8762ee8c449f7b9d0e78387db0306f3711f200bda2` |
| [One symbol query corrected against73 actual prior globals plus11 APIs](../results/wire_event_validation_001/link_symbols_001/RECEIPT.json) | PASS_ALL_PRIOR_GLOBALS_AND_EVENT_APIS_PRESERVED | 4733 | `b11feac577f87d26cb047990bca4d73f036db6920601a6205e1457c1bb63bede` |
| [Host108 current661source697of697 matching wait](../results/HOST_NETWORK_TESTS_108.json) | PASS | 252 | `837ae9b4baeacf2dcf4adef86c178c9b9630e14ddb5bc22d55997ee0fb621af4` |
| [Current661source exact-packet event integration archive](../results/wire_event_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 494707 | `1757071b20480a49576b53ca7d340c961be6a77a692a38b0aecc73ce89409e17` |
| [V1 historical versus selected v2 event phase bindings](../results/wire_event_validation_001/ACCEPTED_PHASE.json) | PASS_V2_COMMITTED_HRT_ORIGINAL_MAC_CSR_C_EVENT | 2207 | `9b6bfac4a18d89e7963c8ce9d4889aec02bdd038527b117568a4db759433bf5d` |
| [Wire-event final source history MAC C CSR and A53 audit](../results/WIRE_EVENT_FINAL_AUDIT_001.json) | PASS_V2_PACKET_BOUND_DIGITAL_MAC_CSR_C_EVENT_PHYSICAL_UNQUALIFIED | 104992 | `7cb9f2501ce84b2f1d87f6c648fe91e95c6e477335a8271be4cbfdd5faebc519` |

## Observed HDS commit before MM2S and automatic MAC retire/ACK

Three fresh original-MAC cases;24readbacks beforeTXhooks,retire beforeACK;current HDS15 legacy cases. Host109708/708/source667;87A53globals/126live closed ET_REL;DMA/cache/clocks fake/AXM replay. [Details](OBSERVED_DMA_CONTROL.md).

| Evidence | Status | Bytes | SHA-256 |
|---|---|---:|---|
| [Observed HDS current C and same original MAC CSR execution](../results/observed_control_001/RECEIPT.json) | PASS | 601046 | `66e00c5b9ef7fbda17c3c9ca13b3c6c8ca860a8fabb56b2dc3ab59123246dbda` |
| [Three MAC cases commit beforeDMA retire beforeACK currentHDS15](../results/observed_control_001/WIRE_EVENT_NATIVE_QA.json) | PASS_HDS_COMMIT_BEFORE_DMA_AND_SAME_MAC_RETIRE_ACK | 419335 | `b153dfb8ba3e309d99e75b977c5b22e95a6c16d06906a32eaff081df065af8e3` |
| [Four current A53 objects live126closed raw2unused notfirmware](../results/observed_control_001/A53_WIRE_EVENT_QA.json) | PASS_REAL_BSP_EVENT_SOURCE_MMIO_OBJECTS_PARTIAL_ONLY | 25652 | `f06b53bf10d0eea02b351019da5f3d9b7e682a09f576c8d80cac6145c1694a1b` |
| [All prior84globals plus3APIs preserved](../results/observed_control_001/A53_OBSERVED_SYMBOLS.json) | PINNED | 46052 | `d9fff9a3d792e902c3cfe5eb81e609024d51a220cedd86beb30f54c2eecbb892` |
| [Failed evidence field lookup preserved corrected without RTL rerun](../results/observed_control_validation_001/METHOD_CORRECTION.json) | CORRECTED_RECEIPT_FIELD_LOCATION_FULL708_PASS | 1344 | `582e05be69720458636b694ea439f73842353b32ce7602cc928539861553be31` |
| [Host109708of708 current667source prepost](../results/HOST_NETWORK_TESTS_109.json) | PASS | 252 | `9555a7338216d24544216ac34dbbe5e43a3c11b6021b2922ac12af3cdf7433e9` |
| [Current667source archive HDS beforeDMA integration](../results/observed_control_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 503250 | `bed7ff993296ebe64bab5489ecbf7f09e73d9101c4826ab8d47ddc39d1fe6106` |
| [Observed control final source C MAC CSR A53 audit](../results/OBSERVED_CONTROL_FINAL_AUDIT_001.json) | PASS_CURRENT_HDS_COMMIT_BEFORE_MM2S_MAC_EVENT_RETIRE_ACK_PHYSICAL_UNQUALIFIED | 106517 | `fcfe078adbea693d7b989ffe03470ebb93a69c906b23bcbac893da40f39cc8f0` |

## Full lifetime observed HWE assembly / new OOC / scoped model timing

Six fresh full-wrapper cases,PS64bytes/3FCS,event-beforeIOC,three stopped-domain resets/preoffer/postACK retention;current C/A53 retained. NewOOC14650LUT16227FF26BRAM;44→0modelFAIL/WNS+1.292/HWE300timed;29CDCwarnings/KEEPcritical. Two original postprocess FAIL preserved; no resynthesis/policy replay. Actual HRE/HDS/AXM/MMIO/IRQ/firmware/physical/RF incomplete. Host110715/715/source677. [Details](LIFETIME_OBSERVED_ASSEMBLY.md).

| Evidence | Status | Bytes | SHA-256 |
|---|---|---:|---|
| [Fresh full lifetime HWE wrapper six cases](../results/lifetime_observed_001/RECEIPT.json) | PASS | 132439 | `dba18a62b6e9fddf9700d5d370c88ac9034b33e537fc89d2ba671a7f31b762f9` |
| [Full wrapper C events beforeIOC three stopped resets raw preoffer](../results/lifetime_observed_001/LIFETIME_OBSERVED_NATIVE_QA.json) | PASS_FULL_LIFETIME_CSR_AND_RETAINED_HDS_C | 729886 | `329722abd67ee434e76f1bee72252d5df7cde60e3101de2cf25444094b9cc8c5` |
| [Retained current C/A53 byte checks no rebuild or old15 rerun](../results/lifetime_observed_001/RETAINED_C_AND_A53.json) | CURRENT_C_AND_A53_INPUTS_UNCHANGED_NOT_REBUILT | 1352 | `9c2067723aeca19e69d04bd1dd9c7fd2c8f61b88ba9f2657596e693ba1bc3605` |
| [NewOOC14650LUT16227FF26BRAM raw44 method error corrected saved](../results/lifetime_observed_validation_001/SYNTHESIS_CORRECTED_QA.json) | MAPPED_RAW_MODEL_REVIEW_REQUIRED_METHOD_CORRECTED_NO_RESYNTH | 7151 | `7788a9f6bcff2102ad6bb4450ada23fe646ed751ec49a96ee2b10ba0992bc86d` |
| [New scoped model44to0 WNS1.292 logic invariant oldFAIL preserved](../results/lifetime_observed_validation_001/TIMING_CORRECTED_QA.json) | PASS_SCOPED_NEW_OBSERVED_MODEL_TIMING_PHYSICAL_UNQUALIFIED | 13537 | `c9d7cadb85b0857ae183b8db18977273ff7490aeea5c8af8cfe88a1c21a3ce3f` |
| [Postpolicy HWE300paths and permit still timed no policy replay](../results/lifetime_observed_event_query_001/EVENT_QUERY_QA.json) | PASS_POST_POLICY_HWE_AND_PERMIT_MODEL_TIMING | 3942 | `23fe9b6dec086ac7c9c04529355636ce0f53a1e3a3bf17c507a31904b7efd71f` |
| [Host110715of715 current677source prepost](../results/HOST_NETWORK_TESTS_110.json) | PASS | 252 | `e4c33c0ab5d5c96275d29688025eb3d77325701e8b568e78a6e8f481d801875f` |
| [Current677source full lifetime archive](../results/lifetime_observed_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 511699 | `031b7712a6a42e73174acc68dbd7d99ca8657aadd26a26dca985dd0b67e794a6` |
| [Full lifetime model final evidence/protection audit](../results/LIFETIME_OBSERVED_FINAL_AUDIT_001.json) | PASS_FULL_LIFETIME_HWE_AND_SCOPED_MODEL_TIMING_PHYSICAL_UNQUALIFIED | 110074 | `d35e2baae2ba20e9bd70fecd1d582ed88ba95c2eaafc1cd0ac82567861be2551` |

## Same-run RX/HRE/HDS/actual AXM/HWE/MAC control closure

12freshHRC/11actualHRE/10actualAXM/8normal+1SLVERRreply/9FCS; fresh target B/R identity, no saved request/AXM response. FakeDMA/cache; no MMIO/IRQ/firmware/physical25ms. No C/A53 rebuild/synthesis/FFT/NRCRC. Host111722/722/source682. [Details](TRANSACTION_OBSERVED_CONTROL.md).

| Evidence | Status | Bytes | SHA-256 |
|---|---|---:|---|
| [Fresh joint RX HRE HDS AXM HWE MAC execution](../results/transaction_observed_001/RECEIPT.json) | PASS | 133271 | `2d0a0ff57251471d545f6635f872cf2bdcdccd01d7d9987c9dbbaf31e2a4ad10` |
| [Fresh12HRC11HRE10AXM eightcontrol plusone errorreply](../results/transaction_observed_001/TRANSACTION_OBSERVED_NATIVE_QA.json) | PASS_FRESH_RX_HRE_HDS_REAL_AXM_HWE_MAC_RETIRE_ACK | 2928177 | `3d193e369cacbe473288f592cbd8ce35948e1d3d667d6f43ac1359de4e2bff7c` |
| [Actual target completions and same payload wire identities](../results/transaction_observed_001/TRANSACTION_OBSERVED_QA.json) | PASS_SAME_TRANSACTION_RX_HRE_HDS_ACTUAL_AXM_HWE_MAC | 45855 | `c192d9ea8c04ebf16eac3c51d8b1dbc6f2b8465c8aea6b0025c71b7096fee33e` |
| [Current C A53 retained and all compiled inputs unchanged](../results/transaction_observed_001/RETAINED_C_AND_A53.json) | CURRENT_C_AND_A53_INPUTS_UNCHANGED_NOT_REBUILT | 1352 | `9c2067723aeca19e69d04bd1dd9c7fd2c8f61b88ba9f2657596e693ba1bc3605` |
| [Host111722of722 current682source prepost](../results/HOST_NETWORK_TESTS_111.json) | PASS | 252 | `dea7f08c99ffcf9255b9b81fca0c62b9676fd4b736edc4d5d8321017a5bbf825` |
| [Current682source same-transaction archive](../results/transaction_observed_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 517571 | `69b8cb8dc8241fdfef17676bf608a6750d352148fa4206988936e80c1c88962e` |
| [Same-transaction final source history and scope audit](../results/TRANSACTION_OBSERVED_FINAL_AUDIT_001.json) | PASS_FRESH_SAME_TRANSACTION_HRE_HDS_AXM_HWE_MAC_PHYSICAL_UNQUALIFIED | 108950 | `135d9e5d779eb88474e33da32e7d7f3c9c6e9ada0dd162756cefae40ff987da9` |

## PS aperture decode and clock bridge

Current00616cases, actual AXM/HWE/ISQ1 fixture; OOC002137LUT572FF0blackbox/CDC6Info. Reset recovery -0.153ns remains FAIL; no timing exception or physical qualification. [Details](PS_CONTROL_FABRIC.md).

| Evidence | Status | Bytes | SHA-256 |
|---|---|---:|---|
| [PS reference BD address clock schema; no physical allocation](../results/ps_control_fabric_006/REFERENCE_SCHEMA.json) | PINNED | 7414 | `045dadac8fa612f6389e34f2a919a938fd93b69a1fa32989276ca7392af18a00` |
| [PS fabric current sixteen-case execution](../results/ps_control_fabric_006/RECEIPT.json) | PASS | 12041 | `50a198e1baa0320d8273681f2abdfa0fed9ffdefaed8a07dd16eb70bde0531cc` |
| [PS fabric actual AXM HWE ISQ1 and late reset counts](../results/ps_control_fabric_006/PS_CONTROL_QA.json) | PASS_PS_DECODE_CDC_AND_ACTUAL_REGISTER_TARGETS | 10272 | `ca9dd2a218f8c6839cdd4cbd71fa2d51cd775c4136d13acf4d8477648de73293` |
| [PS fabric reference-part OOC synthesis](../results/ps_control_fabric_synth_002/RECEIPT.json) | PASS | 4587 | `9c273d93a1066b59ee1c519db6d01a67f2e53889774313c6d301905817c51ecb` |
| [PS fabric CDC info6 and raw negative recovery review](../results/ps_control_fabric_validation_001/SYNTHESIS_REVIEW.json) | RESOURCE_AND_CDC_OBSERVED_TIMING_NOT_MET | 1382 | `ab6801c085687956dabb442c89e4f9680c488be3c1d7d430da44eeadb3cdc745` |
| [PS fabric failed and passed attempts preserved](../results/ps_control_fabric_validation_001/DEVELOPMENT_ATTEMPTS.json) | PINNED | 12568 | `a678f2356b2698598f493cabebf1b9b6aa09efecdfa74ca030fed2f874aaa848` |
| [Host112729of729 current688source prepost](../results/HOST_NETWORK_TESTS_112.json) | PASS | 252 | `0a4e2cd9b4d7fa4bc0ed692cc962466a35e944b58287a68edebe2e105535b724` |
| [Current688source PS fabric archive](../results/ps_control_fabric_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 520060 | `206dcf8a45fce356491bfcde5a95e39c830312e27744cbe1669fce238a11940d` |
| [PS fabric final history source and physical-scope audit](../results/PS_CONTROL_FABRIC_FINAL_AUDIT_001.json) | PASS_PS_FABRIC_LOGIC_AND_RESOURCES_RESET_RECOVERY_UNRESOLVED | 109454 | `38e27e6aef5ed970eca388fa7ac6fd9b942bcf3076d8f931c76a651c5828bb93` |

## Reset-cone successor and same-run PS aperture control chain

18reset cases; 2348actual PS callback transactions/8normal+1errorreply/9FCS. New OOC136LUT580FF/CDC8Info/WNS+5.035/0FAIL, no custom timing cut. Formal SoC/GIC/firmware/physical25ms remain unqualified. [Details](PS_CONTROL_INTEGRATED.md).

| Evidence | Status | Bytes | SHA-256 |
|---|---|---:|---|
| [Raw reset event successor eighteen-case execution](../results/ps_control_fabric_007/RECEIPT.json) | PASS | 12041 | `afd2a2d3addfc2a81b4649cc7697aa2ea5209bdb346122de96eb13486da86fb7` |
| [Queued request and stopped PS reset target counters](../results/ps_control_fabric_007/PS_CONTROL_QA.json) | PASS_PS_DECODE_CDC_AND_ACTUAL_REGISTER_TARGETS | 11482 | `75b6d2809d63e4501e750a7be61bd25a80bcb0a57025980923ba75d6039cb512` |
| [Fresh same-run RX HDS PS aperture CDC AXM HWE MAC execution](../results/ps_control_integrated_002/RECEIPT.json) | PASS | 134064 | `2b1cd172c849af7f5c1b274ff3acb034a080d76f19cb11d880fcfc4ee226a3fb` |
| [Exact2348PS callbacks and target handshakes plus9FCS](../results/ps_control_integrated_002/PS_CONTROL_INTEGRATED_QA.json) | PASS_SAME_RUN_RX_HDS_PS_APERTURE_CDC_AXM_HWE_MAC | 572921 | `c99d8aa6f78ffc08fb8d13851d4e9f4e15a564071ecd2cfe30616abae4829cec` |
| [Reset cone reference-part OOC synthesis](../results/ps_control_fabric_synth_003/RECEIPT.json) | PASS | 4587 | `910e05f67f41ad0b721dbe6e4d3b79f8a9a59f5d5d425e86b786a7dd15f51620` |
| [Reset cone no custom cut scoped STA and archive review](../results/ps_control_integrated_validation_001/RESET_CONE_REVIEW.json) | PASS_RAW_RESET_CAPTURE_AND_SCOPED_INTERNAL_STA_NOT_PHYSICAL | 5553 | `550e2647678a51e72eadc64b0d921b6897bcc1c32915a0cc5f7e939910fc4fcf` |
| [Host113737of737 current692source prepost](../results/HOST_NETWORK_TESTS_113.json) | PASS | 252 | `4890522fde344e819e921177fb96bd17b0b05de9888f1b85d935fe40728887fa` |
| [Current692source reset and integrated PS archive](../results/ps_control_integrated_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 525905 | `db51349e52a29a0c40f74d90dd1b0cba726cf7fdfa772f7c904c92e2cf2c8386` |
| [Reset and same-transaction PS fabric final evidence audit](../results/PS_CONTROL_INTEGRATED_FINAL_AUDIT_001.json) | PASS_RESET_CONE_AND_SAME_TRANSACTION_PS_FABRIC_PHYSICAL_UNQUALIFIED | 111572 | `42b75508434d7c2efd01869eef048c7f9915e16fa1be23d5e3c3a8af59838379` |

## Vendor AXI128 entry and full-address CSR guard

Six actual CSR cases; 33source requests/32complete+1explicit reset-abort; 12B/24R beats. Independent saved trace projection, OOC1550LUT2088FF/CDC8Info/WNS+4.981/0FAIL. Test-only map; 128bit full HDS/MAC/SoC/firmware/physical25ms pending. [Details](PS_AXI128_ENTRY.md).

| Evidence | Status | Bytes | SHA-256 |
|---|---|---:|---|
| [Isolated vendor AXI128 width and protocol IP generation](../results/ps_axi128_ip_002/RECEIPT.json) | PASS | 3745 | `a787d81834e09add58ec3587b670583ee14c63695bddd72823cf1ed956630b7d` |
| [AXI128 guarded actual CSR six-case execution](../results/ps_axi128_001/RECEIPT.json) | PASS | 27341 | `f53a81c09526ba30f856787a3123b48ba301765c32e34b87487a77ea4571b837` |
| [AXI128 actual source and target counters](../results/ps_axi128_001/QA.json) | PASS_VENDOR_AXI128_NARROW_BURST_ID_AND_FULL_ADDRESS_GUARD_TO_ACTUAL_CSR | 5611 | `9b9948e2ec228654f00b6b209ba82d0617b9d0e7116e30998818c5b88f3b19cc` |
| [Independent saved AXI128 Lite target byte-lane ID projection](../results/ps_axi128_analysis_001/ANALYSIS.json) | PASS_SOURCE_LITE_TARGET_BYTE_LANE_AND_ID_PROJECTION | 20886 | `8441134663cd5b4958a37f337a806495672a2b184bc05bb6bd3885515c97e9dd` |
| [AXI128 entry vendor copied-IP OOC synthesis](../results/ps_axi128_synth_001/RECEIPT.json) | PASS | 5006 | `e40400e6b5ae1cdcc3f949a40bdb19da965dae8542a16d83a56b82aa2f0a7054` |
| [AXI128 parameters no cut and scoped synthesis review](../results/ps_axi128_validation_001/AXI128_REVIEW.json) | PASS_VENDOR_CONVERSION_GUARD_AND_SCOPED_OOC_NOT_PHYSICAL | 5419 | `dccef46a6d4f73e73c9820a11e8d4d915a190c3974f1fe3f3843194de58a0cb2` |
| [Host114745of745 current704source prepost](../results/HOST_NETWORK_TESTS_114.json) | PASS | 252 | `def38dd6ce3894c92ac22dad459b7548aec373ef8283807a75a0b06bcd55a412` |
| [Current704source AXI128 entry archive](../results/ps_axi128_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 526639 | `58ad5c2ff54559723cf575108059e3fece617af049b11a84e400db2f760c42be` |
| [AXI128 source history and scope final audit](../results/PS_AXI128_FINAL_AUDIT_001.json) | PASS_AXI128_VENDOR_GUARDED_CSR_ENTRY_PHYSICAL_UNQUALIFIED | 112797 | `1fcb71ac72579e7225a6ae6f82dff12099feecfec0370a67da6d72b7287c3e4c` |

## Same-run vendor AXI128 RX HDS MAC control chain

2348 actual C callbacks/2375 IPC commands; P128/Lite40/target12 projection and FFFF-to-0000 ID roundtrip. 8 normal controls plus 1 error reply form 9 complete FCS frames. Read-only IPC probe component stop checked separately; first wildcard elaboration failure retained. Host115753/753; no new IP/C/A53/synthesis/P3/board/RF. Formal SoC, real BSP/GIC, physical timing and continuous RF pending. [Details](PS_AXI128_INTEGRATED.md).

| Evidence | Status | Bytes | SHA-256 |
|---|---|---:|---|
| [Same-run vendor AXI128 RX HDS MAC execution](../results/ps_axi128_integrated_001/RECEIPT.json) | PASS | 151832 | `c4e4c30a332293b6c5a3aa970b046b4f9e897829220b9a02e648b754ec373dfc` |
| [Actual2348 vendor AXI128 callback projection and nine FCS](../results/ps_axi128_integrated_001/PS_AXI128_INTEGRATED_QA.json) | PASS_SAME_RUN_RX_HDS_VENDOR_AXI128_LITE_CSR_HWE_MAC | 648071 | `3f87cf36b98e46a013f2cc46926e7fe4da9286a7444ff9fcd952b06215f9a26a` |
| [Same-run native control ownership and return bytes](../results/ps_axi128_integrated_001/TRANSACTION_OBSERVED_NATIVE_QA.json) | PASS_FRESH_RX_HRE_HDS_REAL_AXM_HWE_MAC_RETIRE_ACK | 2472700 | `ca04700c21dbc8279bb45ac366f2311de852f8cf719d0872aa3a39b1996e00b4` |
| [Isolated file probe pending stop execution](../results/request_file_probe_002/RECEIPT.json) | PASS | 6933 | `53e6487fd70d86dd4ec2854c0fb10eb559e1b12c1205ab1d6557da688db7723b` |
| [File probe absent wrong matching serial and pending stop](../results/request_file_probe_002/QA.json) | PASS_REQUEST_PROBE_ABSENT_WRONG_MATCHING_AND_PENDING_STOP | 1023 | `4bfda17c30ec7ceceef47242668f8c907698a780ccd725e73a9bce2c0d10afb1` |
| [Retained vendor IP and precompiled library identities](../results/ps_axi128_integrated_001/RETAINED_VENDOR_IP.json) | PINNED | 1072 | `3e7ded29c2652b051b4075a743dc7caec2be3bf6ec2ca1be0fe6b42d58f5df73` |
| [Host115753of753 current710source prepost](../results/HOST_NETWORK_TESTS_115.json) | PASS | 252 | `a45514e9fb2e3916f6607134eb5057b3a0465bf41118244bc7415cdb3c02143b` |
| [Current710source full AXI128 control archive](../results/ps_axi128_integrated_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 538970 | `0e428a68f815aaa7eeca0e5af631a0ea43031a16f0169491e02f6c3d101d44de` |
| [Full AXI128 source history process and scope audit](../results/PS_AXI128_INTEGRATED_FINAL_AUDIT_001.json) | PASS_SAME_RUN_VENDOR_AXI128_RX_HDS_MAC_PHYSICAL_UNQUALIFIED | 112536 | `6d95e8b8f8b4f7a5585b7bed56ea2568a3806e0a133f54a7328a99a77878d8a8` |

## Three actual targets under one AXM control island

Four cases/179 AXT1 banks; normal176, FCG1 original VHDL2writes/2reads, full RXR1 PREPARE/START/STOP with constructed12180word grid/12datagrams/97440exact bytes, independent TX ISQ1 binding/cookie77/four events. SLVERR, retained warm-reset write and invalid window remain distinct. Reference PS39signals observed; USER/REGION adapter/128bit full-chain/SoC/physical pending. First two elaboration failures preserved. [Details](CONTROL_ISLAND.md).

| Evidence | Status | Bytes | SHA-256 |
|---|---|---:|---|
| [Three actual targets four-case execution](../results/control_island_003/RECEIPT.json) | PASS | 37594 | `ddb35bce089539a8ea585c5217c83c2939c1bcfbc1feace06e621fa9f9dd8585` |
| [AXM179banks RXR full session and TX snapshot](../results/control_island_003/QA.json) | PASS_THREE_ACTUAL_TARGETS_RX_SESSION_AND_TX_SNAPSHOT | 50178 | `90f78b4f6ab7c633f31c9a1551d8687ba54190759c3353ca4cb6acae69f343f8` |
| [Reference PS39signals map clock reset and pending adapter](../results/control_island_003/PS_REFERENCE_CONTRACT.json) | OBSERVED_REFERENCE_SCHEMA_SOC_MOUNT_PENDING | 13116 | `8bfbee857bfc2fff0bba091f1f58f04ee6c3a997ce5b13a9ec5357201e013ed7` |
| [Control island source scope and failed attempts review](../results/control_island_validation_001/CONTROL_ISLAND_REVIEW.json) | PASS_ACTUAL_TARGET_ISLAND_PS_SOC_MOUNT_PENDING | 6080 | `2312d2f0abcfd61f93fa0a33df9361224c078f2ac5dcd373cea31d39d13884ae` |
| [Host116761of761 current716source prepost](../results/HOST_NETWORK_TESTS_116.json) | PASS | 252 | `ef1a16d1889fd2ba74cb4f5342e5e6c2e42e61a64a540b8de4dff92ba172cc74` |
| [Current716source control island archive](../results/control_island_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 539323 | `063ceab08aadab44cf9c27a83d1b7dea1a10972b41ea61a7e6160240a7753939` |
| [Control island history process source and scope audit](../results/CONTROL_ISLAND_FINAL_AUDIT_001.json) | PASS_THREE_ACTUAL_TARGETS_PS_SOC_PHYSICAL_PENDING | 112847 | `6b8a287df898b5a975810f87959536dd6846f017b38c986bd02f5f46e83165ff` |
| [Initial missing FIFO elaboration failure retained](../results/control_island_001/RECEIPT.json) | FAILED | 36158 | `677fadf3c90923cc9d80cb3b8509949696597072184fb238ae8eab42196c4b2e` |
| [Missing XPM library elaboration failure retained](../results/control_island_002/RECEIPT.json) | FAILED | 37485 | `c0a09dbe51a10f3120732f41172221f805b0b0afa79f696cf8fb859fd92f49c3` |

## PS39 vendor AXI128 production island full control and mapped resources

11507callbacks/11621IPC;55fresh HRC/54HRE/53AXM/51normal plus1error/52FCS. Full ISQ1 bank returns via32fresh HRC/HRA frames; owner API remains observable beyond256fake trace events. Partial agent stop retained; buffered-model successor uses unchanged DUT/C/600s scope. OOC9493LUT21828FF47.5BRAM; raw positive slack is not closure:10bus-skew3003ns fallback/17CDC warnings/1197in380out without IO delay. Original P3/board/RF untouched. [Details](PS_CONTROL_ISLAND.md).

| Evidence | Status | Bytes | SHA-256 |
|---|---|---:|---|
| [PS39 production island full control execution](../results/ps_island_integrated_002/RECEIPT.json) | PASS | 175984 | `5d2f75d2d620d064ea99d37838264e1b80f09994773e1cfef44d37bf60c63fb3` |
| [Actual11507callbacks51normal1error52FCS](../results/ps_island_integrated_002/PS_ISLAND_INTEGRATED_QA.json) | PASS_SAME_RUN_PS39_THREE_TARGET_ISLAND_HDS_HWE_MAC | 3173317 | `9e58a9698cb4bae63776233bf9e1806833c99d6b786bcc81fa231c0a0071acfe` |
| [Retained C fresh HRC HRE owner state and complete ISQ bank](../results/ps_island_integrated_002/TRANSACTION_OBSERVED_NATIVE_QA.json) | PASS_FRESH_RX_HRE_HDS_REAL_AXM_HWE_MAC_RETIRE_ACK | 14063058 | `bcd803cc801bc627103c89718a1bccb1e87977ca62d5114e4d7c767adbdd22f5` |
| [Exact PS39 adapter explicit USER policy](../results/ps_island_integrated_002/PS_HPM1_ADAPTER_CONTRACT.json) | PASS_PS39_PORT_ADAPTATION_WITH_EXPLICIT_USER_DROP_NOT_SECURITY | 1403 | `73d495ef9e6948424a95de7d43a8b4974bc5fb83da8483de3c2dc7499d5efab7` |
| [Production PS island mount OOC resource mapping](../results/ps_island_mount_synth_001/RECEIPT.json) | PASS | 2186 | `3db0a1d723801ec9eb7efcc764f2b1e4c43e4c31694036d9301d3667319e489b` |
| [Model clock fallback and missing IO timing gap](../results/ps_island_integrated_validation_001/MODEL_CONSTRAINT_GAP.json) | RESOURCE_MAPPING_PASS_MODEL_CDC_TIMING_NOT_CLOSED | 2446 | `84b6363ba7a2a5c22bfaad20b6670e99dfae1855f7aff7e9f134b35f951c0c8d` |
| [Host117769of769 current724source prepost](../results/HOST_NETWORK_TESTS_117.json) | PASS | 252 | `5e3fd180e83a3a68a579814030e93a46b8b0b59d54e8ccf3b8172071cb3d31e8` |
| [Current724source integrated PS island archive](../results/ps_island_integrated_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 549883 | `b06277e0db3f789b4c180a54fe7f45829a08c0fed19dfbe10dc0195dbc1740bd` |
| [PS island control resource mapping and timing scope audit](../results/PS_ISLAND_INTEGRATED_FINAL_AUDIT_001.json) | PASS_FULL_CONTROL_RESOURCE_MAPPING_MODEL_PHYSICAL_TIMING_PENDING | 115339 | `c9f484035d80526c8933264f678615cfc9ff9a1e48ae3e2beb9b1e35e40cf414` |
| [Partial first attempt agent stop classification retained](../results/ps_island_integrated_validation_001/STOPPED_ATTEMPT.json) | RETAINED_PARTIAL_AGENT_STOP_FOR_TRANSPORT_REVISION | 851 | `99bc7766c66845f0470ee61df3344c7a9db294ec27c8e389ffaf15c2d0c57c30` |

Generated-path correction: postcommit recovery found9 copied-FCG outputs under child/fft_cfg_ip.gen. Files preserved and SHA-archived; narrow ignore added,23post hashes verified,preimages incomplete. No RTL/test/synthesis rerun; source724/Host769 unchanged. Output containment remains pending.

| Evidence | Status | Bytes | SHA-256 |
|---|---|---:|---|
| [Generated outputs23post hashes and9new archives](../results/ps_island_integrated_validation_001/GENERATED_PATH_DEVIATION_ROLLUP.json) | POST_HASHES_VERIFIED_PREIMAGES_NOT_FULLY_AVAILABLE | 16990 | `de2ae177d1a2ddd27f961d0ebd44a09aadae88a7c3a9ed8b7a171cde32eec6c2` |
| [Corrected audit preserves generated path and timing gaps](../results/PS_ISLAND_INTEGRATED_FINAL_AUDIT_002.json) | PASS_CONTROL_RESOURCE_MAPPING_OUTPUT_PATH_AND_TIMING_GAPS_RECORDED | 116640 | `feefa5c1532c154c8fb9f763dde337e396a225cabc87d88c4e7f4a4e30ded5f1` |

Production-mount scoped CDC and copied-IP containment: new model constraints16x6.4ns,2932paths/747constants,13warnings retained; saved-analysis correction does not rewrite original FAILED. Actual3copied converters/34products stay in fresh results; no resynthesis, original P3 open, FFT/CRC or board/RF. Host118 new-test assumption failure retained; Host119779/779 current731source PASS.

| Evidence | Status | Bytes | SHA-256 |
|---|---|---:|---|
| [Saved model bundle and FIFO warning analysis, original FAILED retained](../results/ps_mount_cdc_analysis_002/RECEIPT.json) | PASS_SAVED_MODEL_ANALYSIS_PHYSICAL_UNQUALIFIED | 103967 | `008d5e02b4ea0801eed3d7d46d368d9897ba6c85b82ebf680ecfc26d99b7a67c` |
| [Three copied converters actual generation contained](../results/copied_converter_generation_001/RECEIPT.json) | PASS | 34014 | `4ece71527a648a1aa872b4a078ac8781c2aabe2711ab04885e568eda2a0c9568` |
| [Host118779cases retained new alias evidence test failure](../results/HOST_NETWORK_TESTS_118.json) | FAIL | 374 | `430478795e8c09c0e4727c195cf6a3c83e59c26109e275888ff8356c25095bbb` |
| [Host119779of779 current731source prepost](../results/HOST_NETWORK_TESTS_119.json) | PASS | 252 | `f217a19116da6f800e606a2fcedaca0d8a45143e4d904c283f1d4bc96fa7842d` |
| [Current731source mount review and generation archive](../results/ps_mount_cdc_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 549474 | `5fbbc5ed02d19dbfe7446841d8149125c912615807631ecadefc7ee596fe798c` |
| [Scoped model CDC and IP containment final audit](../results/PS_MOUNT_CDC_FINAL_AUDIT_001.json) | PASS_SCOPED_MODEL_REVIEW_AND_COPIED_IP_CONTAINMENT_PHYSICAL_PENDING | 117208 | `570648ebd00b914b80c71c08b643770f6768b2156a3b3c1cd2d42a1770318eda` |

Same-top PS39/fullFFT/RXR/HWE/three-owner/oneMAC model:2849PS/139AXM/12180FFTwords/97440B/17FCS; completion1/4/12,STOP12,HWE1. SV BFM and constructed HRT; actual C/legacy engines/physical pending. Original method/setup failures preserved; saved corrections do not rerun passed RTL. Host120787/787 current738source.

| Evidence | Status | Bytes | SHA-256 |
|---|---|---:|---|
| [Preimport syntax failure without admission or tool](../results/ps_data_mac_validation_001/PREIMPORT_FAILURE_001.json) | PREIMPORT_SYNTAX_FAILED_NO_ADMISSION | 174 | `3c30ef22d42255a9d2f60e60b370c8824ce89d061b5f6a3509fd386e58a2619b` |
| [Three owner RTL pass original analysis failed retained](../results/three_stream_owner_001/RECEIPT.json) | FAILED | 7985 | `6e38f29b35738ec84283828b47080a2296651c59ae3f72afec3e125e680915af` |
| [Three owner saved ten-case analysis](../results/three_stream_owner_analysis_001/RECEIPT.json) | PASS_SAVED_UNIT_ANALYSIS_ORIGINAL_FAILED_RETAINED | 1093 | `f68b1b36697061dcd52a7a7fbeec316fab3e8401369b87ac8ce1ea3fb33d26e8` |
| [Unified model001 fixture compile failure no simulation](../results/ps_data_mac_model_001/RECEIPT.json) | FAILED | 162917 | `858faa258106fa5a1b0554a9e6f98dd2a35e17aa2efafaeb5f0f84d05f65657c` |
| [Unified model002 tool PASS Event field analysis FAILED retained](../results/ps_data_mac_model_002/RECEIPT.json) | FAILED | 163795 | `b1e3eaea9397658e14c27a223e3832718186bffe1007db64b715f68d8ee343d2` |
| [Same-top PS39 full FFT RXR HWE one MAC saved analysis](../results/ps_data_mac_analysis_001/RECEIPT.json) | PASS_SAVED_FULL_MODEL_ANALYSIS_ORIGINAL_FAILED_RETAINED | 4865 | `6d3db5b87b821cf10cd9abf0706d8948741205332c00712e1963de85522b9916` |
| [PS and FCG precompiled libraries closure](../results/ps_data_mac_validation_001/LIBRARY_CLOSURE.json) | RETAINED_PS_AND_FCG_LIBRARIES_MATCH_CURRENT | 1002 | `5920450fa6ccd70c7f32893ef76831b36848ed7cc90a0ba59213c72c904bc2c6` |
| [Host120787of787 current738source prepost](../results/HOST_NETWORK_TESTS_120.json) | PASS | 252 | `8903edb0c93185776f04928a80249c62c13c1cd8fcabc66244ee8f39cf7b9d65` |
| [Current738source same-top integration archive](../results/ps_data_mac_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 554068 | `70162aab692d6af25c0e4cea98077207ea01c805f8e33344418c70d43661895a` |
| [Same-top data control final scope audit](../results/PS_DATA_MAC_FINAL_AUDIT_001.json) | PASS_SAME_TOP_DIGITAL_DATA_CONTROL_C_NATIVE_AND_PHYSICAL_PENDING | 117888 | `7a21ae16c533312337e25e5af260d1f519cc811686cc1d47ca5f922ae5e1cd6a` |

Retained-C/fullFFT/sameMAC:8fresh HRC/HRE/C/HRT,11437PS/11457IPC/137targets,24FCS/owners8,4,12,97440B same-run grid. Native742/probe743/current744 distinct; Host121795/795. Probe001 mixed-language wildcard elab failure and audit001 binary-role method failure retained; no passed model rerun. Legacy engines/SoC/BSP/physical/continuous pending.

| Evidence | Status | Bytes | SHA-256 |
|---|---|---:|---|
| [Retained C actual HRC HRE HRT and full FFT same top](../results/ps_data_native_001/RECEIPT.json) | PASS | 236501 | `73cf6aafeaca64ebf412b5cf5c1c4705fe681d6bded145e85a84fd6108a45a3d` |
| [Same-transaction C identities wire owner and complete received grid](../results/ps_data_native_001/QA.json) | PASS_SAME_TRANSACTION_RETAINED_C_FULL_FFT_RXR_HWE_ONE_MAC | 11571 | `c249f11125d37ab93bd07453b174ac28370491da52501d4ef6a810a96fee4ea6` |
| [Probe001 mixed-language wildcard elaboration failure retained](../results/ps_data_native_probe_001/RECEIPT.json) | FAILED | 8190 | `3beade6fcba1964fba4610a037d4a5a51bcca494e81af81eaa1994cb69afc873` |
| [Probe002 no-clock stop with pending request not completed](../results/ps_data_native_probe_002/RECEIPT.json) | PASS | 9706 | `e305bb76bf0f138a37e209eb06668c97f1159ff2b3f42899ad5d4277146fbde2` |
| [Host121795of795 current744source prepost](../results/HOST_NETWORK_TESTS_121.json) | PASS | 252 | `19ca9e42ef5e85715325a615ad52f03ea9c41aa48b01359635703e449d207a0f` |
| [Audit001 capture versus control binary role correction retained](../results/ps_data_native_validation_001/AUDIT_FAILURE_001.json) | AUDIT_METHOD_BINARY_ROLE_CONFUSION | 515 | `b72ca32007dee0533b4bd71653b1c093055ddd273d6eba021e20b9ab8b0d8459` |
| [Current744source native full FFT integration archive](../results/ps_data_native_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 560766 | `9a01c2213a4cef019b40c89d2d56defd408e087a7bf3cb1ee40910bdbfae2de5` |
| [Retained C full FFT same-top final scope audit](../results/PS_DATA_NATIVE_FINAL_AUDIT_001.json) | PASS_RETAINED_C_FULL_FFT_SAME_TOP_LEGACY_PLATFORM_PENDING | 119147 | `59ad9c2424443501664c8b08544ad5cc28eaadbee3ec104e4465c358b038c6f3` |

Full legacy engines / retained C / full FFT / one MAC: fresh ARP1, PS1 from actual C parser, SM return2, upload/return32words; owner8,4,12 / 24FCS / 97440B. Native748/current749/Host122800of800. PS device is Host stub, SM AXI BFM; reset fault matrix/aggregate IRQ/physical pending. No new RF/deployment.

| Evidence | Status | Bytes | SHA-256 |
|---|---|---:|---|
| [Full legacy ARP PS SM plus retained C full FFT one MAC](../results/ps_legacy_stream_004/RECEIPT.json) | PASS | 360398 | `5df6a97e51e51384b9302ea2310e73e66144d59fd19571e291a7d9ad5c3ea2cc` |
| [Same-run ARP PS RF payloads and distinct wire completion prefixes](../results/ps_legacy_stream_004/QA.json) | PASS_FULL_LEGACY_ENGINES_RETAINED_C_FULL_FFT_ONE_MAC | 12741 | `74f3bdbefd7162ca90f05722ee6650226f724dcdcbd9b02dafa3ee3436a478f7` |
| [Actual received ASCII bytes original C parser and same MAC reply](../results/ps_legacy_stream_004/LEGACY_C_QA.json) | PASS_FRESH_PS_BYTES_TO_ORIGINAL_C_PARSER | 770 | `3ac478c744332526e9c7ab60bc23184f01fa1c0f44d371f40d990384e767ddf4` |
| [Legacy001 fixture removal ordering failure no simulation](../results/ps_legacy_stream_001/RECEIPT.json) | FAILED | 300455 | `d35acd293efb79fc7f78ef97d68db8317afd3e4cf824e73b4f54cd1fda364a6a` |
| [Legacy002 wire declaration compile failure no simulation](../results/ps_legacy_stream_002/RECEIPT.json) | FAILED | 357505 | `bfbd38205343b9af45eb89b433e885cc880055f1aef0b111ca72dc1f6194565e` |
| [Legacy003 forward declaration compile failure no simulation](../results/ps_legacy_stream_003/RECEIPT.json) | FAILED | 357505 | `748d730e6e21a8e76bf6bd06f580694ca8843ad87c535ae786b104fbc16814cf` |
| [Host122800of800 current749source prepost](../results/HOST_NETWORK_TESTS_122.json) | PASS | 252 | `df5228bd1c8e718fe4e23d1e1fe5cfb8cc88f7a95db43383e30340f02c3e74d3` |
| [Audit001 mutable checkpoint pointer correction via exact frozen generation](../results/ps_legacy_stream_validation_001/AUDIT_FAILURE_001.json) | FAILED_AUDIT_METHOD_MUTABLE_CHECKPOINT_POINTER | 502 | `c942f3e1738fca8801a4dc90570627381cc0200012ebb30ebbbe55336ed2a075` |
| [Current749source full legacy stream integration archive](../results/ps_legacy_stream_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 566164 | `9d29ac191c73919232f23e074c991e940eba251e71c3b4929cb9775aa1c69849` |
| [Full legacy retained C full FFT same MAC final scope audit](../results/PS_LEGACY_STREAM_FINAL_AUDIT_001.json) | PASS_FULL_LEGACY_ENGINES_RETAINED_C_FULL_FFT_PLATFORM_PENDING | 120246 | `6b2de841245545355dcb1d845b4868ab65391174d5f00111368b8486ef96e184` |

Platform fault:10guard units +7 full-top reset/stopped-clock lifetimes,14normal C completions+7pending HRT failures; HWE fault/pending retained. Case0 same-run normal prefix fullFFT/97440B/24FCS owner8,4,12. IRQ before bank with UDP stopped; PS-domain448bit bank is sideband, no physical CSR/GIC/RF_STOP. Fulltop755/unit753/current756/Host123806of806. PS/control/protocol matrix/SoC/BSP/physical pending.

| Evidence | Status | Bytes | SHA-256 |
|---|---|---:|---|
| [Ten platform fault fence category reset and clock units](../results/platform_fault_units_002/RECEIPT.json) | PASS | 9870 | `17b39c546b4a9ac323db57993b980a2fbd56b744753c95e07aed681ec57e2c34` |
| [Fault units IRQ before bank immutable snapshot and two edge RF release](../results/platform_fault_units_002/QA.json) | PASS_TEN_PLATFORM_FAULT_FENCE_UNITS | 2047 | `aa1fd0cad8a3c6efa059e24336fe89b8b3d91af30edb636535976f25000288a5` |
| [Fault unit001 glbl elaboration failure no simulation retained](../results/platform_fault_units_001/RECEIPT.json) | FAILED | 7873 | `aa4293f97f1756bd9fc0040797b6f4390bc98825d6a62ef7b3a02e5b02721644` |
| [New entry admission rejection before registry registration retained](../results/ps_fault_validation_001/ADMISSION_FAILURE_001.json) | REJECTED_UNREGISTERED_ENTRY | 217 | `06c2be378256022197b46d723b99035b79974be167dc17148ed71b15a0cf75d2` |
| [Full top pending C fault case0](../results/platform_fault_case0_001/RECEIPT.json) | PASS | 363185 | `8be0d802b04f8c712156c038bcaede735316e0f2b55059b3b34ea0908f6b65fc` |
| [Full top pending C fault case1](../results/platform_fault_case1_001/RECEIPT.json) | PASS | 363185 | `2fb9aa6b7efad46de2aecb1c577cd2af3aa55a4a189fd7f9ac62794e41fc4a80` |
| [Full top pending C fault case2](../results/platform_fault_case2_001/RECEIPT.json) | PASS | 363185 | `21503364da4d2d675788d30f86a18a92184f51d04fd3f86653992b5fd6873951` |
| [Full top pending C fault case3](../results/platform_fault_case3_001/RECEIPT.json) | PASS | 363185 | `a03112236ea47583c2bf15074c9e3750433b4f3d887dd1c2a31423c04dbba50a` |
| [Full top pending C fault case4](../results/platform_fault_case4_001/RECEIPT.json) | PASS | 363185 | `53ebab0e573d1235160beacb19b3e0e814fb9dd8436b61dd03dfe26e9fc32cd5` |
| [Full top pending C fault case5](../results/platform_fault_case5_001/RECEIPT.json) | PASS | 363185 | `a5ec2e5cf1f5fe102b373403a45d666108295334c672f17ca9d780e4e798f698` |
| [Full top pending C fault case6](../results/platform_fault_case6_001/RECEIPT.json) | PASS | 363185 | `e49466aeb7c5b12ddab7972efa83384d596a67d5bbd56d35329db01f70981dff` |
| [Same-run frozen normal prefix full FFT legacy and 24 MAC FCS](../results/platform_fault_case0_001/normal_review/QA.json) | PASS_FULL_LEGACY_ENGINES_RETAINED_C_FULL_FFT_ONE_MAC | 13245 | `ca30028044a060b8480a3d720b1f12f1194db8f352a8d6d5c5a6fc845bccfa74` |
| [Sequential fresh lifetime matrix no passed case rerun](../results/ps_fault_validation_001/MATRIX_RECEIPT.json) | PASS_SIX_ADDITIONAL_LIFETIMES | 1339 | `9a8a7f1d1308e561dd260299ed30e2b66303c9b8d105f96b3801a0f838e6bcf7` |
| [Host123806of806 current756source prepost](../results/HOST_NETWORK_TESTS_123.json) | PASS | 252 | `dac73bd3ce0df363ab17a653c4b863a5ec57d940cbf02fa2f40abe466432033d` |
| [Current756source platform fault integration archive](../results/ps_fault_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 565516 | `54227e91314917f1c0f57afef4043fceaf0aff5c632e06de2ff9a9f62f6b1d31` |
| [Bounded full top fault reset deferred C final scope audit](../results/PS_FAULT_FINAL_AUDIT_001.json) | PASS_BOUNDED_FULL_TOP_FAULT_RESET_DEFERRED_C_PLATFORM_PENDING | 133190 | `1ff29b201e76a2b80c6771153ebd43b1888619ba736c84a8bd047426384e059a` |

Real parser ports / header drop recovery / PS-control reset:7 new fulltop cases,21header drops+7badFCS+7fresh ASCII C replies; four resets and three payload errors fence pending HRT. Case13 fullFFT97440B/normal24FCS8,4,12 then recoveredPS25FCS8,5,12. Partial bad PS words observed before fence; not rollback or realBSP qualification. Reference BD25targets/SM M03 B000A000 only; B0020000 not allocated/BOOT. Native762/current763/Host124812of812.

| Evidence | Status | Bytes | SHA-256 |
|---|---|---:|---|
| [Observed parser and PS control reset fulltop case7](../results/platform_protocol_case7_001/RECEIPT.json) | PASS | 370100 | `3443c4e135c9ef8b919b4f4863c3f351aa660e93514e3c8a50c928f7845f5946` |
| [Observed parser and PS control reset fulltop case8](../results/platform_protocol_case8_001/RECEIPT.json) | PASS | 370100 | `7e774ce6548dd152b3dbda0de6bf305ceaa86559d334bfb66e2b257798c2bc57` |
| [Observed parser and PS control reset fulltop case9](../results/platform_protocol_case9_001/RECEIPT.json) | PASS | 370100 | `79322c0e1ddc354ddef98c201bba18c63e844ab06babf4f28fb40c5493ed0234` |
| [Observed parser and PS control reset fulltop case10](../results/platform_protocol_case10_001/RECEIPT.json) | PASS | 370356 | `384b95c686f77d6666f8ce933f0e9b9224d915b7bff9d3bd41524bea500b53c5` |
| [Observed parser and PS control reset fulltop case11](../results/platform_protocol_case11_003/RECEIPT.json) | PASS | 370356 | `0f4e624a272168f0f4b8940746dad859a204fd6a50faddb27d68b81eed2bce29` |
| [Observed parser and PS control reset fulltop case12](../results/platform_protocol_case12_001/RECEIPT.json) | PASS | 370356 | `22624530d1a4a172f7c8cc262b0aa7a0f3a9bbfc86a9eda79190ea1063ca2100` |
| [Observed parser and PS control reset fulltop case13](../results/platform_protocol_case13_001/RECEIPT.json) | PASS | 370356 | `780c64472f5b70a55e0b8894affae16fe4909ecc1f3d5b66924a1d8b99727114` |
| [Protocol001 forward declaration compile failure retained](../results/platform_protocol_case11_001/RECEIPT.json) | FAILED | 367334 | `6bb69bf672fa002284de8650223ee4ec78c9edf3452344c45af093c4fc92c7fe` |
| [Protocol002 normal-only assertion and secondary C timeout retained](../results/platform_protocol_case11_002/RECEIPT.json) | FAILED | 370165 | `69af5e981a0be0a47bab0c9e772a14072d754532090634b60a2a87b8b57c9c20` |
| [Exact port observation derivations and unchanged original graph](../results/platform_protocol_validation_001/RTL_DERIVATIONS.json) | PASS_UNCHANGED_ORIGINAL_PROTOCOL_LOGIC_WITH_ERROR_PORT_OBSERVATION | 3630 | `75bb1a40114979fa8bc267e57b9e5b7f1ab7da6a529fbb735c0af55b0b1d6f14` |
| [Reference BD25targets SM M03 map not current BOOT](../results/platform_protocol_validation_001/REFERENCE_SOC_AUDIT.json) | READ_ONLY_REFERENCE_BD_CONTEXT_NOT_DEPLOYMENT | 13118 | `ddbdbe4800fc616856e3c224bf6bfbc9b4f0eee22e962fae4efb3ed6e76f3a8b` |
| [Same-run new protocol top full FFT normal prefix](../results/platform_protocol_case13_001/normal_review/QA.json) | PASS_FULL_LEGACY_ENGINES_RETAINED_C_FULL_FFT_ONE_MAC | 13357 | `43be70be3290697c19ff201ec90a3b7ba68abe7165cb55eccf0c5af835db461f` |
| [Sequential additional six protocol and reset lifetimes](../results/platform_protocol_validation_001/MATRIX_RECEIPT.json) | PASS_SIX_ADDITIONAL_LIFETIMES | 1372 | `c1efc545735d84c1123fe43b53609b4f27a2d1d1a99e6ad15ad6453ae3211463` |
| [Host124812of812 current763source prepost](../results/HOST_NETWORK_TESTS_124.json) | PASS | 252 | `fa74dd08ccb3a52567f2c8b7840a316eb526945117782842dde27f912e681e49` |
| [Current763source parser observation integration archive](../results/platform_protocol_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 577890 | `32ed7a75f3a6c69878dd04fe1dacfe594171357192ec29b51ed6283e7ad84b16` |
| [Protocol recovery and PS control reset final scope audit](../results/PLATFORM_PROTOCOL_FINAL_AUDIT_001.json) | PASS_REAL_PROTOCOL_RECOVERY_AND_PS_CONTROL_RESET_MATRIX_PLATFORM_PENDING | 133393 | `e901c9415ba965a145200d4177d55a18444faf25e841c328631ce70f7d912fe5` |

Whole-frame PS/RF admission:16units/6fulltop lifetimes; goodPS19/127 actual C, PS128 reject; RF8192 same bytes at SM/RF, short/9byte/8200 reject with SM credit available. Bad PS/SM/RF0. Case19 fullFFT97440B/24normal FCS8,4,12 then25FCS8,5,12. RealBSP DMA actual length/dispatch ownership/partial-frame abort and physical pending. Units765/top770/current771/Host125818of818.

| Evidence | Status | Bytes | SHA-256 |
|---|---|---:|---|
| [Sixteen whole-frame admission units](../results/frame_admission_units_001/RECEIPT.json) | PASS | 8314 | `7e19ec8ed01342185fc1d6772033e5a59ae74fa0e51153299f9eb5875949724c` |
| [Whole-frame admission actual MAC C SM case14](../results/frame_admission_case14_002/RECEIPT.json) | PASS | 375568 | `5e332eb35b73ddf0eebcf283394d167b764e4d42927a8d0b34624f2031bf2132` |
| [Whole-frame admission actual MAC C SM case15](../results/frame_admission_case15_001/RECEIPT.json) | PASS | 375568 | `21fbe4243f0b6598f2b5397f59ac364fd9c8c9c6f8b869362c30cb5bde66add7` |
| [Whole-frame admission actual MAC C SM case16](../results/frame_admission_case16_001/RECEIPT.json) | PASS | 375569 | `0cdc5d528ae2c7161fd56c10333f2cd8de2dbfbf5f69372ca8ef29003dd4c52b` |
| [Whole-frame admission actual MAC C SM case17](../results/frame_admission_case17_001/RECEIPT.json) | PASS | 375568 | `9e9152dc7428d879584701cddccca239b60744290983c764aaceeda6d4ee93d2` |
| [Whole-frame admission actual MAC C SM case18](../results/frame_admission_case18_001/RECEIPT.json) | PASS | 375568 | `5e286a3b984116d83d4777f519ef056c0f9d479279e6afc0167683c2397c084b` |
| [Whole-frame admission actual MAC C SM case19](../results/frame_admission_case19_001/RECEIPT.json) | PASS | 375568 | `106a215c59a27fc9d9f2c2cd20ff5db5e94240ae65f7352c54cfd8e7c512ee24` |
| [First admission fixture missing metadata flush retained](../results/frame_admission_case14_001/RECEIPT.json) | FAILED | 375386 | `9da689a3f821c0b4f17e86199ff9b00c3743674e869180d71092bceb7b4eff05` |
| [Whole-frame admission original-engine derivations](../results/frame_admission_validation_001/RTL_DERIVATIONS.json) | PASS_ORIGINAL_ENGINES_WITH_TWO_PACKET_ADMISSION_GATES | 2959 | `d0dcddcfc9eef2435893a0f4d44d8803f519ebccd9decc5118b0c7b1c044ee2f` |
| [PS127 and RF8192 existing format source contracts](../results/frame_admission_validation_001/ADMISSION_CONTRACT_AUDIT.json) | SOURCE_CONTRACTS_MATCH | 1350 | `4735ca5b6412963364ebdfa404643b180e35692a3193fcf9055eede8c26941ba` |
| [Same-run admitted top full FFT normal prefix](../results/frame_admission_case19_001/normal_review/QA.json) | PASS_FULL_LEGACY_ENGINES_RETAINED_C_FULL_FFT_ONE_MAC | 13301 | `1cfbd5c6b954e3686ce233e9744ba315488f2d880034b4d60fe9a03d9a57cddc` |
| [Five additional whole-frame admission lifetimes](../results/frame_admission_validation_001/MATRIX_RECEIPT.json) | PASS_FIVE_ADDITIONAL_ADMISSION_LIFETIMES | 1206 | `40f16a363f4d391b9c98b0cd23af76eccfbc5b1b559bd7fda56cd6dcb3b82867` |
| [Host125818of818 current771source prepost](../results/HOST_NETWORK_TESTS_125.json) | PASS | 252 | `76c1eaf1fd3b86888e98fb14b907cc21c22ac9cfd4df4f0f3c6030996b4da1af` |
| [Current771source whole-frame admission archive](../results/frame_admission_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 582666 | `3435ad601f3034b2ac97e5b0af97558fce727e5bbebc50da8c6a1fdbc976bb27` |
| [Whole-frame admission bounded matrix final scope audit](../results/FRAME_ADMISSION_FINAL_AUDIT_001.json) | PASS_WHOLE_FRAME_ADMISSION_BOUNDED_MATRIX_PLATFORM_PENDING | 131035 | `99410f99d751de8d245d0b13865b015e48830dd02568aab18eb412a60b83bd86` |

Single PS RX owner HRE/ASCII C dispatch:5actual transfers19/96/127/15/96→reply4/96/4/0/4, independent HRE sequence, leased callback/reply ownership; short residual-tail and failed completion protected. Native10/current12tests, A53new2+retained11/9undefined partial-not-firmware, Host126830of830/current776. PL merge/TX route/CDC and HDS/BSP/physical pending; newFFT/XSim/RF0.

| Evidence | Status | Bytes | SHA-256 |
|---|---|---:|---|
| [Single RX HRE ASCII native10 and A53 partial13 objects](../results/ps_rx_dispatch_003/RECEIPT.json) | PASS_SINGLE_RX_HRE_ASCII_DISPATCH_A53_PARTIAL_NOT_FIRMWARE | 149363 | `6fa10768c427221157dae88a7a97a4f3e2975de8eb4bcabd43c3529a69d29581` |
| [Dispatcher001 missing optional compiler real file preflight failure retained](../results/ps_rx_dispatch_001/RECEIPT.json) | FAILED | 2406 | `69075152d1299c560ceb236780a71b5fc8327d56b68de53e55d7e7015ea4c2a3` |
| [Dispatcher002 duplicate original and fault HCT link failure retained](../results/ps_rx_dispatch_002/RECEIPT.json) | FAILED | 36733 | `3b5bb935c243315ec027f0fa3af89291c2ba50a334ba194022792710e6add5ee` |
| [Single S2MM and separate RTL HRE ASCII ports source audit](../results/ps_rx_dispatch_validation_001/RECEIVE_CONTRACT_AUDIT.json) | SOURCE_CONTRACTS_AND_MISSING_SOC_BINDING_OBSERVED | 1844 | `46666408b8fb7a3a69a279bccd4f47743612aa4c28cb85902859b79dab97840e` |
| [Same RX owner five mixed actual-length C transfers](../results/ps_rx_dispatch_validation_001/full/MIXED_RX_QA.json) | PASS_SINGLE_OWNER_MIXED_FIVE_TRANSFERS | 3313 | `32d123e1d62440f658907cb90364f6c9a1607903160a110d7533fb76720a52e1` |
| [Host126830of830 current776source prepost](../results/HOST_NETWORK_TESTS_126.json) | PASS | 252 | `1542235063c9bcf2f800b32b84bc76430153c14cd073c8bd7bd8891ba572322c` |
| [Host126 matching gated process terminal and source identity](../results/ps_rx_dispatch_validation_001/full/RECEIPT.json) | PASS | 1434 | `6761dcea1364ddcdb4872ee49a8e5ee29b0b18d7523cd6004bcbd99c7e7b46c6` |
| [Current776source single RX dispatcher archive](../results/ps_rx_dispatch_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 585784 | `604eb6b137b778f3aa389261f719f9315bc8f74777ee9ef3f3fedccd70c51780` |
| [Single RX dispatcher final scope audit](../results/PS_RX_DISPATCH_FINAL_AUDIT_001.json) | PASS_SINGLE_RX_DISPATCH_HOST_A53_PARTIAL_SOC_PENDING | 123964 | `62365c49412ee29ccb65b15d3e31d1812f37c1c49fc016d3d603dc77bdda2a6a` |

Reference common-clock single ETH DMA/C/fullFFT/MAC:24current sync/async units;9mixed RX/TX frames/8HRT/1ASCII, same-run97440B tap match/24FCS/8,4,12. ETH DMA stream=UDP phy_tx_clk, AXI-Lite=pl_clk0; no added reference data CDC. All failures and prior constructed async saved-data scope retained. Four fulltop invocations/receipt FFT flags4, two complete model grids (one common-clock PASS, one async outerFAILED); early two zero inputs. Host127835of835/current785/execution784; formal supervisor/BSP/physical pending.

| Evidence | Status | Bytes | SHA-256 |
|---|---|---:|---|
| [Twentyfour common and asynchronous DMA stream unit scenarios](../results/ps_dma_units_006/RECEIPT.json) | PASS | 10249 | `85cf9b6caca7802c3be58198bd6c576a2c7dcaab3bb345b8b22b133e3e3d9b32` |
| [Reference common stream clock single DMA C full FFT one MAC](../results/ps_dma_full_004/RECEIPT.json) | PASS | 376760 | `2d5628f9ee272bdb8ffdbd8f4d6998bde65e200cff60b2699ddab196658fb92e` |
| [Reference ETH DMA stream UDP clock AXI Lite clock separation](../results/ps_dma_bridge_validation_001/REFERENCE_DMA_CLOCK_AUDIT.json) | REFERENCE_ETH_DMA_STREAM_UDP_COMMON_CLOCK_AXI_LITE_SEPARATE | 3239 | `b925f1436abc052cbbea9ad48ce1b8f3fdf8a6edababc6f8435891871a9be541` |
| [All failed and earlier execution scope receipts retained](../results/ps_dma_bridge_validation_001/EXECUTION_HISTORY_INDEX.json) | RETAINED_ALL_PRIOR_SCOPE_AND_TERMINAL_RESULTS | 3316 | `86e3720b6a90771a7374442f3a007cdd6719b412b42d92a04df82bc375995e65` |
| [Twenty completed RTL units outer marker failure analysis no rerun](../results/ps_dma_bridge_validation_001/UNIT_ANALYSIS_004.json) | PASS_TWENTY_COMPLETED_RTL_UNITS_OUTER_MARKER_FAILURE_RETAINED | 13015 | `4befe5115e9e3c5bf74a21a732ef85fe31b67fc8101bda08de64020688b79fb4` |
| [Saved constructed asynchronous DMA full grid review outer FAILED retained](../results/ps_dma_bridge_validation_001/ASYNC_REVIEW_RECEIPT_002.json) | PASS_SAVED_ASYNC_DATA_OUTER_FAILED_RETAINED | 1334 | `cf112b56255d8ca93c614c04462cb7fbede67c466012a99c133c6774491ec5c0` |
| [Same run single HPR RX owner nine fresh DMA transfers and HWE](../results/ps_dma_full_004/DMA_C_QA.json) | PASS_SINGLE_RX_C_AND_REAL_HWE_MAC_EVENTS | 9101 | `14b7a03ae8563e2ff3e3b9b29a9c58219f8f91992b07b7e89781855e67034f4b` |
| [Host127835of835 current785source prepost](../results/HOST_NETWORK_TESTS_127.json) | PASS | 252 | `7293a885b95cdc36bdaf6a804a36f7783b90d2ff4996c7160d0e787b29c4c3c5` |
| [Host127 gated process and matching terminal source evidence](../results/ps_dma_bridge_validation_001/full/RECEIPT.json) | PASS | 1429 | `826fbac6abf1d15ea2a3a02e18926b83c319271e338b0a5699fe57847e181f9b` |
| [Current785source single DMA bridge archive](../results/ps_dma_bridge_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 591972 | `4dfa83a15d9ca91f65880625dc15ce4289fcf372870f179fb0434783751e6069` |
| [Single DMA common clock C FFT MAC final scope audit](../results/PS_DMA_BRIDGE_FINAL_AUDIT_001.json) | PASS_REFERENCE_COMMON_CLOCK_SINGLE_DMA_C_FFT_MAC_PLATFORM_PENDING | 127678 | `c1788daca5d06dc8817290ea3c58edca74ed5f23ada0fc8914dafa89c5b7a834` |

Legacy origin-specific MAC completion:16RTL scenarios/8C tests, one A53 object; fulltop same-run LWE CSR bank/RX6/TX6/valuecafe0005, lane1 four frames but one PS completion. Same one-DMA HPR/HWE/full81VHDL FFT97440B tap match/24FCS8,4,12. Two fulltop attempts, one compile failure/no actor or FFT, one simulation complete. Host128848/848/current798/execution unit793/native795/full797. Formal mixed supervisor/base/GIC/BSP/firmware/physical pending.

| Evidence | Status | Bytes | SHA-256 |
|---|---|---:|---|
| [Sixteen current legacy origin queue and LWE RTL scenarios](../results/legacy_event_units_003/RECEIPT.json) | PASS | 8555 | `c3285708a990818ec49af52c0c63589af59a03a994a07c3cc06943ea90ed52e7` |
| [Legacy C consumer eight saved RTL bank cases and one A53 object](../results/legacy_wire_native_001/RECEIPT.json) | PASS_LWE_C_CONSUMER_SAVED_RTL_BANKS_A53_OBJECT_ONLY | 22128 | `f4cbec0c67fac0bc426d77cc7d28038cec73c33035f5216ec38d1ab267d94043` |
| [Fresh LWE CSR C single DMA full FFT one MAC](../results/legacy_event_full_002/RECEIPT.json) | PASS | 382068 | `b7e6fc3be28a7308d7b86b9ac3b3f15ef99701af0dfd64eac46169326af0f572` |
| [Same transaction legacy ticket bank immutable readback and C ACK](../results/legacy_event_full_002/LEGACY_WIRE_C_QA.json) | PASS_FRESH_LWE_ORIGIN_TICKET_BANK_BEFORE_HPR_ACK | 119844 | `fe31e16f52ba978ea4bfeb3f7bb7d1c63cf06c10bba22f486d06001a881b1a5d` |
| [LWE compile failures earlier PASS and current execution scopes preserved](../results/legacy_completion_validation_001/EXECUTION_HISTORY_INDEX.json) | ORIGINAL_FAILURES_AND_EARLIER_PASS_RETAINED | 1821 | `e93c89c153286707506704704d77e3940add7460ae2ab67fc3e634d40b48b2be` |
| [Host128848of848 current798source](../results/HOST_NETWORK_TESTS_128.json) | PASS | 252 | `17ab84c84a82319abebf980dfc02a8defd4b0a6baf85651c15b93410908d6ca3` |
| [Host128 gated process matching terminal source evidence](../results/legacy_completion_validation_001/full/RECEIPT.json) | PASS | 1449 | `242fc62309dbccf8250c8fb6763bf74f0b2b6206c918df641dd1e265162349b7` |
| [Current798source LWE completion archive](../results/legacy_completion_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 605411 | `e2a7d322772d7b993b7aa252804afc5f50dbef9bb5a607acb9a3e4f5cb609346` |
| [LWE origin queue C full FFT MAC final scope audit](../results/LEGACY_COMPLETION_FINAL_AUDIT_001.json) | PASS_ORIGIN_SPECIFIC_LWE_C_FULL_DMA_FFT_MAC_PLATFORM_PENDING | 129521 | `a8225458c91f4a35992c7edf76ce3a810a01d0e677f0688d58e892d63b637438` |

Mixed supervisor HMS/HPR/HDTX/HMW/HWE/LWE:22native cases/2A53 objects;9fresh same-top replies, retire9/HWE8/LWE1, RX/control/globalTX distinct. Immutable reads whileTX FILL, ACK after HPR/HDTX retirement. Same81VHDL FFT97440B tap match/24FCS8,4,12. Native saved CSR component tapes use independent clocks; full model has fresh CSR/MAC. Host129875/875/current808/native805/full807. Hardware quiescence/platform fault source/fulltop fault matrix/handler/BSP/firmware/physical pending.

| Evidence | Status | Bytes | SHA-256 |
|---|---|---:|---|
| [Mixed supervisor22 native cases and two A53 objects](../results/mixed_supervisor_native_001/RECEIPT.json) | PASS_MIXED_SUPERVISOR_HOST_FAKES_SAVED_CSR_ADAPTER_A53_OBJECTS_ONLY | 86038 | `321a47021cd787789920a2dfc61c9697ba182c085c28c4ee71d9b9f7970f7ae9` |
| [Mixed RX no reply and distinct global TX control sequences](../results/mixed_supervisor_native_001/MIXED_OWNER_QA.json) | PASS_MIXED_OWNER_THREE_DISTINCT_SEQUENCES_HOST_FAKES | 754 | `22ae078d52e06425a8baf3087638d3dba2c2f9f8338cd98b1490ee336ecc6800` |
| [Nine saved CSR tuple translations independent clocks component scope](../results/mixed_supervisor_native_001/MIXED_WIRE_REPLAY_QA.json) | PASS_NINE_SAVED_CSR_TUPLE_TRANSLATIONS_NOT_FRESH_EXECUTION | 830 | `0c24f5f4c201e800f44fb5f13971f9638e48cc7f21a5fd8bae4255615da3b792` |
| [Fresh mixed supervisor one DMA full FFT one MAC](../results/mixed_supervisor_full_001/RECEIPT.json) | PASS | 384841 | `87af0954c2a56063e0f7c13dba1af8dc0961edde7db2fb3bcb39d2afeaca62bb` |
| [Same actor HMS HPR HDTX HMW HWE LWE exact retirement prefixes](../results/mixed_supervisor_full_001/MIXED_C_QA.json) | PASS_FRESH_MIXED_HMS_HPR_HDTX_HMW_HWE_LWE_FULL_TOP | 2192 | `2f625f00adabd29ad597c46fb121e730f61cc4a1647664a53a218b189741ed25` |
| [Host129875of875 current808source](../results/HOST_NETWORK_TESTS_129.json) | PASS | 252 | `bba9b3088aa8991fd5b1c53d18b90d425ad16ae02ab976865368c23e74851e3c` |
| [Host129 gated process matching terminal source evidence](../results/mixed_supervisor_validation_001/full/RECEIPT.json) | PASS | 1444 | `a633c76fc717003bc2128a698b5f6cd13c84eef8eb950ef2ff68ca1185373b02` |
| [Current808source mixed supervisor archive](../results/mixed_supervisor_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 612430 | `8d17728fece480216b68ed060232cf4421670f30f7a6e306ed167e1a3348cf04` |
| [Mixed supervisor fresh DMA CSR FFT MAC scope audit](../results/MIXED_SUPERVISOR_FINAL_AUDIT_001.json) | PASS_FRESH_MIXED_OWNER_DMA_CSR_FFT_MAC_PLATFORM_PENDING | 131813 | `dcb88b28a957f4cfcae9082912ae5874a660cae9ffc2291d685f4913f9579a89` |

PFS1 / IRQ-first mixed guard:12RTL/12C/1A53, ten fresh PASS tops(9fault+1full grid), one preserved fixed-window payload FAIL. UDP stopped:PS status IRQ1/bank0 causes C stop first, late14word bank never credits pending reply. Normal97440B tap match/24FCS8,4,12/9HMS. Payload latency20PSedges versus old16, currentbounded1024; codegen two SHAs and all earlier PASS/FAIL retained. Host130892/892/current818/unit813/native815/full817. Hardware quiescence/handler/base/GIC/BSP/firmware/physical pending.

| Evidence | Status | Bytes | SHA-256 |
|---|---|---:|---|
| [PFS1 twelve RTL scenarios](../results/platform_status_units_001/RECEIPT.json) | PASS | 8318 | `02e688a3235c5ba9f96fbae788b36790532f62b4589023b4f6a14ff33f39197e` |
| [IRQ first guard twelve C cases and one A53 object](../results/platform_guard_native_002/RECEIPT.json) | PASS_PLATFORM_GUARD_IRQ_FIRST_SAVED_RTL_BANK_HOST_FAKES_A53_OBJECT_ONLY | 31686 | `eb5186eebea9c33222621aee852ca4fdee4b90d13c797e6992fca8d4391a64df` |
| [Ten PASS fulltops and original failures retained](../results/platform_guard_validation_001/MATRIX_INDEX.json) | TEN_PASS_FULLTOPS_WITH_ORIGINAL_FAILURES_PRESERVED | 4000 | `35ed8221935e425fb5397029239fe8c189f97671d9dae69d6d5836e6dedced41` |
| [PFS normal fresh mixed DMA FFT MAC](../results/platform_guard_case00_001/RECEIPT.json) | PASS | 388079 | `e773b34d31a6d5d759b56a121df31c4ca7590f900a9456552187f72fdba82a8f` |
| [UDP stopped PS IRQ first C stop before bank](../results/platform_guard_case04_001/RECEIPT.json) | PASS | 388079 | `c9e79b4c3320f4f8b310ad749f390c1ecc88ae744ad4d730403ae425f6d99335` |
| [Host130892of892 current818source](../results/HOST_NETWORK_TESTS_130.json) | PASS | 252 | `cfc8858c6502dc8b9fcb817c04efbc8fe2abee75e6fd6a11011e10c2a0f73e33` |
| [Host130 gated matching terminal](../results/platform_guard_validation_001/full/RECEIPT.json) | PASS | 1435 | `7926905a3dc116b040417d14cc8418b425a104479230d96ada8635ed152624c8` |
| [Current818source platform guard archive](../results/platform_guard_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 618685 | `7a37dc0abfad5a16aad5942d9acee8f02c287714bfedf3bf913fec4093ee825c` |
| [PFS guard fresh fault matrix scope audit](../results/PLATFORM_GUARD_FINAL_AUDIT_001.json) | PASS_PS_IRQ_FIRST_GUARD_FRESH_MIXED_FAULT_MATRIX_PLATFORM_PENDING | 143972 | `2106f0e00e06ca55cf153f001797286751f4540a7ad51c7e973ce2cf3ded3206` |

Shared DMA isolation:19C real retained HMS/gates with constructed CR/SR; twoA53 objects+partial, Host132915/915/current826. Prefix1 preserved/pending0; both RS0/Halted1 twice still keep buffers quarantined. Native001 path error,00217C/00319C and QA publishing deviation retained; corrected004/Host132 preserve both QA hashes. No new FFT/CRC/synth/P3/board/RF; guard scheduler/real backend model/handler/SoC/firmware/physical pending.

| Evidence | Status | Bytes | SHA-256 |
|---|---|---:|---|
| [Original sendUDPcmd bulk ACK and shared reset audit](../results/dma_quarantine_validation_001/REFERENCE_AUDIT.json) | AUDITED_NOT_EXECUTED | 2418 | `159d23bc3ddb0bae26ee35f95d5598d78fd6a75247bc37860d70352fb17c279d` |
| [Shared DMA gates19C twoA53 partial native004](../results/dma_quarantine_native_004/RECEIPT.json) | PASS_DMA_QUARANTINE_RETAINED_HMS_FAKE_REGISTERS_A53_PARTIAL_ONLY | 90437 | `fda613ce95dfab182165822437d5ce78ed4c99aad1022e020885c9b00a3a82d0` |
| [Both channels two sweeps halt keeps buffers isolated](../results/dma_quarantine_native_004/HALT_QA.json) | PASS_CONSTRUCTED_BOTH_CHANNEL_HALT_GATES_REMAIN_CLOSED | 4096 | `af3b2bebc8d39ba285979d81cc5c400bb23b3a41f5d03567da605f53db7251df` |
| [Actual HMS completed prefix preserved pending not credited](../results/dma_quarantine_native_004/PREFIX_QUARANTINE_QA.json) | PASS_ACTUAL_RETAINED_HMS_PREFIX_NOT_PENDING | 1880 | `14213641dc638c80464db5eb7eee6d23a09e7da5d45102298baffc5dde944511` |
| [QA publishing scope deviation retained and corrected](../results/dma_quarantine_validation_001/QA_SCOPE_CORRECTION.json) | DETECTED_QA_REWRITE_BY_GENERAL_HOST_REGRESSION | 1864 | `2c50805510ef2e8cc57e32f3046343e13e620377fd2f3f69f17e227f8573d9ab` |
| [Host132915of915 current826source](../results/HOST_NETWORK_TESTS_132.json) | PASS | 252 | `9e1af2a3ce96b4317d9e919f1d15a36d4c0903ff163d778c39ba6591fc5dc97c` |
| [Current826source DMA isolation archive](../results/dma_quarantine_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 624972 | `def940a1853d5dcd6ac799b28fd0cac1c61698ea07375a5f43624e71bbc46e8b` |
| [Shared DMA isolation scope audit](../results/DMA_QUARANTINE_FINAL_AUDIT_001.json) | PASS_DMA_ISOLATION_GATES_AND_HALT_OBSERVATION_HOST_FAKE_A53_PARTIAL | 159768 | `dd775020d1558a2d813026ad78519e557e64eddffff92e4849612a6d13af8fbc` |

IRQ/DMA same-actor scheduler:16C/1A53, real stop backend C with redirected Xil_IO + genuine headers. Two fresh PASS fulltops:normal9 replies/97440B tap/24FCS8,4,12; UDP stopped:PS IRQ then two CR stop writes before nonce/bank, prefix1/pending0, two dual Halted sweeps. DMA CSR is test model, normal DMA/cache/device and context bridge remain fakes. Native832/full834/current835; four libraries mapped in3 live actors. Host133935/935; QA hashes unchanged, no new CRC/synth/P3/board/RF. Handler/SSB/firmware/SoC/physical pending.

| Evidence | Status | Bytes | SHA-256 |
|---|---|---:|---|
| [IRQ DMA scheduler16C oneA53 and actual redirected backend](../results/fault_scheduler_native_001/RECEIPT.json) | PASS_IRQ_DMA_FAULT_SCHEDULER_REAL_BACKEND_REDIRECTED_IO_A53_OBJECT_ONLY | 52428 | `25adb5972af1284d9db9cf34371c81ea809d3f205c1033ed1b5ee57670b78321` |
| [Both stop CR requests before nonce and bank C order](../results/fault_scheduler_native_001/IRQ_DMA_ORDER_QA.json) | PASS_REAL_STOP_BACKEND_BEFORE_NONCE_BANK_FAKE_IO | 6801 | `663d2d70c3b6b969947be662ec543571417fcbdc8f956ec52700d47fdbe0d0b6` |
| [Fresh scheduler normal97440B24FCS9replies](../results/fault_scheduler_case00_001/RECEIPT.json) | PASS | 391814 | `2538f5527f5a8943dd564ca56828bcafe11fa50a7b472c229e82a6571eff4225` |
| [Fresh scheduler UDP stopped PS both CR stops then late bank](../results/fault_scheduler_case04_001/RECEIPT.json) | PASS | 391814 | `7a6bf562c8b3e9474ffc6d142527d71f9341af1b3fad899029c288caf416e99a` |
| [Host133935of935 current835source](../results/HOST_NETWORK_TESTS_133.json) | PASS | 252 | `1f295b1a656ceeb2080383df90dbfe111ec0a66874f95cf38ce17b275921077f` |
| [Host133 matching process terminal and retained QA hashes](../results/fault_scheduler_validation_001/full/RECEIPT.json) | PASS | 1440 | `90ce3ca620c4250c0a0fdf9c53f5bba8ac774629261cc28b1d3a8376030f1766` |
| [Current835source scheduler archive](../results/fault_scheduler_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 632781 | `77fd9a1cebb04739a64485bff8a05f577d961f436c8ea733d16c605cb80d1b9c` |
| [IRQ DMA scheduler scope audit](../results/FAULT_SCHEDULER_FINAL_AUDIT_001.json) | PASS_IRQ_BEFORE_BANK_DUAL_DMA_STOP_FRESH_RTL_MODEL | 146444 | `f105eec5bba696c063aee70906622280ee72a67c03174bd4c3be81cf26f64910` |

SSB staged candidate:18C/2A53, original Host4032 canonical and16400 synthetic loopback, exact received SHA/8192 segmentation/ACK barrier/next read queued until loader READY. Four C++client invocations(native+general), no extra success ACK. Current PS127 and frame FIFO512 cannot carry canonical4032; bulk mode/capacity/raw route/actual loader remain pending. Mode/ACK wire/loader are fakes, no new RTL/FFT/CRC/synth/P3/board/RF. Host134957/957/native840/current841, original QA unchanged.

| Evidence | Status | Bytes | SHA-256 |
|---|---|---:|---|
| [Original Host SSB ACK datagram and firmware contract audit](../results/ssb_upload_validation_001/CONTRACT_AUDIT.json) | AUDITED_UNRESOLVED_BULK_PATH_MISMATCH | 4172 | `9349c065c5857ed6f8919934e9c3aec33d758c321f2d9e47925f82e753234978` |
| [PS127 and FIFO512 cannot carry canonical4032 capacity audit](../results/ssb_upload_validation_001/PS_TRANSPORT_CAPACITY_AUDIT.json) | CURRENT_PS_PATH_CANNOT_CARRY_CANONICAL_SSB | 2087 | `931505e0aac1d9a1da0898edd709e4dc1d56e5fc41479323992ceadffd5f6006` |
| [Staged canonical SSB18C twoA53 objects](../results/ssb_upload_native_001/RECEIPT.json) | PASS_SSB_STAGED_CANONICAL_ORIGINAL_HOST_LOOPBACK_A53_OBJECTS_ONLY | 97713 | `90b09615c5bc4ce40ee29b3ae9e78fdfecc7d907d7def22cd5fa0ff19b5ed041` |
| [Original Host4032 and16400 loopback exact buffer queued next command](../results/ssb_upload_native_001/ORIGINAL_HOST_QA.json) | PASS_ORIGINAL_HOST_SSB_ACK_AND_QUEUED_COMMAND_LOOPBACK | 743 | `c5a3bf64bb890f4d21246e8e73f7b4445a0f604f6a70de556bc3e86ca4b30718` |
| [Host134957of957 current841source](../results/HOST_NETWORK_TESTS_134.json) | PASS | 252 | `c746a43da2579812260ef55c69b8237795bb77038fd0a681c9bd159b87cbf395` |
| [Host134 matching terminal and retained QA](../results/ssb_upload_validation_001/full/RECEIPT.json) | PASS | 1415 | `30722005ae2579e7151a8c6473c7f31db273a91b61c2059b26d02f93c7f8b0e9` |
| [Current841source SSB archive](../results/ssb_upload_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 633179 | `878efc04208b9b047f6968aff1e807bb9df26005d812ee4337eff69d3c956243` |
| [Staged SSB original Host and platform pending scope audit](../results/SSB_UPLOAD_FINAL_AUDIT_001.json) | PASS_STAGED_CANONICAL_SSB_ORIGINAL_HOST_LOOPBACK_PLATFORM_PENDING | 161491 | `75d3cf8b9c2bd7cb5690937e964d3daa8eb27c65eb06cd832a5c50530aa98ab0` |

PBM1 bulk RX component:ASCII127/bulk8192/FIFO32768/drained commit/readback/deferred next header;16RTL PASS,4032 wait507cycles and large-flow2859 stalledcycles. New single-read admission preserves all16streams, OOC1265LUT1211FF4BRAM2URAM,7namedINIT0. Two compile FAILs/one early-observation FAIL/two unit PASS versions and two OOCs retained; first Vivado0/resource postcheckFAIL, final worker0 mapped-review/CLI1 convention. Four saved RTL→HSU C replay cases exact SHA, still fake mode/ACK/loader, no concurrent firmware. Host135961/961/current849/unit005-ooc002848, no full legacy/FFT top or physical qualification. No new IPgen/FFT/CRC/P3/board/RF.

| Evidence | Status | Bytes | SHA-256 |
|---|---|---:|---|
| [PBM1 final16 RTL units current RAM variant](../results/ps_bulk_units_005/RECEIPT.json) | PASS | 11539 | `8fed5e21090138de3fc0a1bbb95dbeff1c304f467e7d35ae3023e0697e98d717` |
| [4032 and8192 mode deferred header error and reset scenarios](../results/ps_bulk_units_005/QA.json) | PASS_PBM1_LARGE_FIFO_SIXTEEN_RTL_SCENARIOS_SAVED_C_REPLAY | 28441 | `d94f548d50f96de9989233981566a17399ba79771b63b0e8ce0c1a8871e4926c` |
| [Saved actual RTL frames to retained HSU C two profiles](../results/ps_bulk_units_005/BULK_HSU_REPLAY.json) | PASS_SAVED_RTL_FRAMES_TO_RETAINED_C_HSU | 1182 | `a1358a3bb578549fc4f3cdb1cc5a35a0587494ae15140419e428b9ecab4175f9` |
| [New bulk RX OOC worker completed review required](../results/ps_bulk_ooc_002/RECEIPT.json) | MAPPED_REVIEW_REQUIRED | 5746 | `fc4c779956b0fb2d1d177e6940da77d89a460cc68f4d0909e6d06ca5a7411898` |
| [Bulk RX1265LUT1211FF4BRAM2URAM mapping](../results/ps_bulk_ooc_002/QA.json) | MAPPED_BULK_RX_OOC_RESOURCES_PHYSICAL_PENDING | 2874 | `650a0fa9536c4dd5f43dbd9ed5c834f3b97a974e6225681fdaacc44eaf9c421f` |
| [Seven mapped mode and valid INIT zero review](../results/ps_bulk_validation_001/VALID_INIT_REVIEW.json) | SEVEN_MAPPED_MODE_AND_VALID_INITS_ZERO | 950 | `da011a9e8058d00397ec1e1f252c117f122afebfab329f4adfd4639da082f6f3` |
| [Host135961of961 current849source](../results/HOST_NETWORK_TESTS_135.json) | PASS | 252 | `60871b66c011234b93c6eb1d82fb4d6e9a2817404b7b695c79b318288aee17fb` |
| [Current849source bulk RX archive](../results/ps_bulk_validation_001/CURRENT_SOURCE_ARCHIVE.json) | PINNED | 636843 | `2dd161b3aadaf499d414679a03c5bbd9ba86b25c7ead2b22e9a3cef9f50ad81e` |
| [PBM1 bulk component scope and all earlier failures audit](../results/PS_BULK_FINAL_AUDIT_001.json) | PASS_PBM1_CAPACITY_MODE_RESOURCE_MAPPING_FULLTOP_PENDING | 142959 | `882427737213f960518045d0e34fc53f325fda96d2e7ca21098b38076cfa7410` |

## PBM1 full-top bulk / PFS integration 001

正常完整grid＋三bulk：`results/ps_bulk_full_006/RECEIPT.json`、`QA.json`、`BULK_FULL_C_QA.json`。
停鐘故障：`results/ps_bulk_full_007/RECEIPT.json`、`QA.json`；沒有bulk in-flight。
前五次FAILED與來源／工具／C收據原位保留；`results/ps_bulk_full_validation_001/RUN_INDEX.json` 索引七次結果。
Host136965/965：`results/HOST_NETWORK_TESTS_136.json`；`results/PS_BULK_FULL_FINAL_AUDIT_001.json`核對856source與所有邊界。
本輪4XSim/3FFT models，無新synthesis/IPgen/CRC/P3/板卡/RF；正式owner/DDR/backend/firmware/physical仍待。[整合文件](PS_BULK_FULL_TOP.md)。

## HSC/PBM1 C same-owner SSB session 001

Native32/A53 objects2：`results/ssb_session_native_001/RECEIPT.json`、MODE/SESSION QA。
正式full003 canonical4032、004 constructed16400：各RECEIPT/QA/SESSION_FULL_C_QA；fresh LWE ACK16、同HDRX/one-packet permits，仍paced/model IOC/cache/loader。
Full001 pin gate、002 Host arena UAF/0FFT input FAILED原位；`results/ssb_session_validation_001/RUN_INDEX.json`索引。3XSim attempts/2完整grids，無新synth/LDPC-CRC/P3/板卡/RF。
Host1371000/1000與`results/SSB_SESSION_FINAL_AUDIT_001.json`核對866source；[控制器文件](SSB_SESSION_CONTROLLER.md)。

## Original Host burst with same HSC C and full RTL 001

原Host client：`results/ssb_burst_client_001/RECEIPT.json`；10份reference body identity見 `results/ssb_burst_validation_001/HOST_REFERENCE_REVIEW.json`。
Burst001 archive runtime path FAILED保留、Host未啟動；002 multipart16400與004 canonical4032通；003 inactive KEEP X checker failure保留，見各RECEIPT/QA/HOST_BURST_QA，全部input先進RTL再CPU arm。
Host1381004與 `results/SSB_BURST_FINAL_AUDIT_001.json`；模型IOC/cache/loader、loopback payload重建Ethernet，未保留實體Host-NIC timing。
[範圍與限制](SSB_HOST_BURST.md)。

## Same HSC bounded bulk faults and archive stop 001

七案例case0..6對應roots003/002/004/005/007/008/009；各RECEIPT/QA/BULK_FAULT_C_QA/RTL final。9XSim/0新FFT data，001 enum與006早poll兩FAILED保留。
Compile archive stop002 before-fix FAILED、003 after-fix STOPPED_BY_REQUEST與partial；001 missed-window PASS及selector provenance另存。
`results/ssb_fault_validation_001/RUN_INDEX.json`、`FRAME_WAIT_SOURCE_REVIEW.json`、`ARCHIVE_STOP_REVIEW.json`；Host1391008與 `results/SSB_BULK_FAULT_FINAL_AUDIT_001.json`。
[測試範圍與限制](SSB_BULK_FAULTS.md)。

## DMA0 same-driver binding and HSC SDK model 001

Native00312tests/18init拒絕，原backends＋SDK subset/HSC，尚非freshRTL/physical。004 retain003 Native/A53、只重做data-only layout；001/002/003 FAILED歷史保留。
`results/dma0_binding_validation_001/RUN_INDEX.json`、SDK_BODY_REVIEW、FAILED_HEADER_PREIMAGE_REVIEW；Host1401020與 `results/DMA0_BINDING_FINAL_AUDIT_001.json`。
[契約與限制](DMA0_BINDING.md)。

## DMA0 SDK fresh RTL integration 001

Single SDK library Native12；fresh canonical4032、multipart16400、UDP-stop三例，FFT input0／無physical資格。首輪malformed read FAILED保留。
`results/dma0_rtl_validation_001/RUN_INDEX.json`、`MALFORMED_CONTROL_REVIEW.json`、`NEXT_LOADER_REVIEW.json`；Host1411020與 `results/DMA0_RTL_FINAL_AUDIT_001.json`。
[契約與限制](DMA0_RTL_INTEGRATION.md)。

## DMA1 LBM nonblocking loader 001

Current003 Native18/18 invalid-init子案例、HSC direct loader／SDK DMA1分段到262144與bounded stop；一current A53 object/partial閉合，001/002 source PASS保留。
`results/lbm_loader_validation_001/RUN_INDEX.json`、`REFERENCE_REVIEW.json`；Host1421038與 `results/LBM_LOADER_FINAL_AUDIT_001.json`。
[契約與限制](LBM_NONBLOCKING_LOADER.md)。

## HSC SDK0 SDK1 candidate LBM raw RTL 001

IP003獨立3cores與262144byte store；RTL003/004/005/006 canonical4032/16400/full262144/cancel四例，raw loop bytes與KEEP/TLAST，無modulator/physical/RF資格。IP001/002與RTL001/002 FAILED保持。
`results/lbm_rtl_validation_001/RUN_INDEX.json`、`COPY_SOURCE_REVIEW.json`、`WIRE_FCS_AUDIT.json`；Host1431038與 `results/LBM_RTL_FINAL_AUDIT_001.json`。
[契約與限制](LBM_RTL_LOAD_PATH.md)。

## LBM I/Q element formatter and same-SDK integration 001

Formatter units002十positive/九negative正式PASS；units001 marker錯誤FAILED保留。Integration001 HRT封套analyzer FAILED、002/003/004對應canonical1008/partial1004/padded4100三例PASS，各兩logical frame逐byte、SDK/HSC/loader/next reply同次核對。002原收據C actor分類false-negative保留，actual actor command/terminal/mappings與metadata-only AST修正另記。
`results/lbm_samples_validation_001/RUN_INDEX.json`、`SOURCE_CONTRACT.json`、`DISPATCHER_METADATA_REVIEW.json`、`NEXT_TX_SOURCE_INDEX.json`；Host1441047與 `results/LBM_SAMPLES_FINAL_AUDIT_001.json`。
[格式、契約與限制](LBM_SAMPLE_PATH.md)。尚未完整grid/OFDM/upsample/physical/RF。

## TX canonical grid, original IFFT and P3 FIR model 001

`results/tx_chain_validation_001`：固定profile frontend009兩不同canonical grids、018不同synthetic tails/unused X通，010～015/017七fault通。019完整總數齊但P3 status正式FAILED保持；獨立admission六unit與完整020兩框正式PASS，`tx_chain_analysis_001` IFFT57344個樣本RMS約4.724e-5、其餘各stage exact至FIR/DAC495104樣本。框內連續、框間22410模型cycles；原HLS尾X、SSB差異、CP probe及P3契約衝突均保留。Saved019兩credit ledger僅Python可行性證據。
Host1451047/1047與 `results/TX_CHAIN_FINAL_AUDIT_001.json` 正式PASS，來源908／owned0；`RUN_INDEX.json` 保留8FAILED／2STOPPED及其執行身份。[來源、分母與限制](TX_REFERENCE_CHAIN.md)。下一主線優先TX7.2x完整grid的同次SDK/HSC/MAC整合，再完成continuous owner／physical／RF。

## TX72 real handlers, same SDK MAC ingress, and current source requalification

見 [TX72_SDK_INGRESS.md](TX72_SDK_INGRESS.md)。Native00421checks、ingress005兩不同完整grids24360words與24UDP精確核對；六個fresh legacy contexts補新版reserved-status RTL資格。Host146六失敗保持，Host1471060/1060與source915一致。完整同SDK到P3/IFFT/FIR仍未合流，無continuous/physical/RF資格。

| Evidence | Status | Bytes | SHA256 |
| --- | --- | ---: | --- |
| [TX72 local final audit](../results/TX72_SDK_FINAL_AUDIT_001.json) | PASS_REAL_HANDLER_SDK_MAC_TWO_GRID_INGRESS_AND_SIX_CURRENT_CONTEXTS_MODEL_ONLY | 145304 | `8034533d3a6aac57f479029d95f7de546377f55cb71e14dc681aaa6e10ffec36` |
| [All native/ingress attempts](../results/tx72_sdk_validation_001/RUN_INDEX.json) | PINNED | 4272 | `789c869a3db81947528a02b3ff4eb13c1d93a2efb7d28b245e58e291692220da` |
| [Actual native handlers21](../results/tx72_native_004/RECEIPT.json) | PASS_NATIVE_SDK_DMA0_WITH_WIRE_SOURCES_MODEL | 73785 | `c29152f56ae9b5b39a72a758d4477f3dd811edb6a8c8c7c60d982d009c779452` |
| [Same SDK MAC ingress005](../results/tx72_ingress_005/RECEIPT.json) | PASS | 470650 | `b8879efabcaf62785daedb6a1944985a619ca64fcdf8eeb83b297e03ea1084df` |
| [Two-grid ingress output QA](../results/tx72_ingress_005/QA.json) | PASS_SAME_SDK_HSC_REAL_HANDLERS_MAC_TX72_TWO_FULL_GRIDS_MODEL | 1277 | `8f7b3155a188cc86d9c0eeeff662e564bd4dbd12d3dc53e7402b1bad22af24cb` |
| [Same-run loaded C and grid provenance](../results/tx72_sdk_validation_001/INGRESS_PROVENANCE_001.json) | PASS_SAME_RUN_HANDLER_SDK_GPIO_MAC_SM_AND_TWO_GRIDS_PROVENANCE_MODEL_ONLY | 27887 | `79a7aed2c2591a150e11a52d42046b3fef464d325378588e1a831f0b32dd5757` |
| [Six fresh current-source contexts](../results/legacy_sm_requalification_001/QUALIFICATION_MATRIX_001.json) | PASS_SIX_FRESH_EXECUTION_CONTEXTS_CURRENT_RESERVED_STATUS_FIX | 211597 | `a74748b0af186da5d89ce34869326648b8450a71bbc6a8ed0cffa9436e846ec2` |
| [Original Host146 failure retained](../results/HOST_NETWORK_TESTS_146.json) | FAIL | 1028 | `cf217e6d93682ed4eddeccf63476e6ea844a46bf82952cd9106a93ed22f38949` |
| [Current Host1471060](../results/HOST_NETWORK_TESTS_147.json) | PASS | 253 | `98dc6516aba9fd1500b607288ad9b233e50d008f0673e5f3966f21dd29dd6884` |
| [Two failed preflight pins exact preimages](../results/tx72_sdk_validation_001/CONFIG_BINDING_FAILURE_002.json) | EXACT_PREIMAGES_VERIFIED_FOR_TWO_FAILED_PREFLIGHT_INPUT_PINS | 2535 | `e4a9bc01f3d42dd45bdbceb10a4e6b35a0b9843ab6acb746d809eba30a191bfa` |
# 2026-11-15 同 SDK 完整 TX7.2x DSP

`tx72_dsp_005`：同 SDK／HSC／MAC → 原 P3／IFFT／CP／FIR 有限兩框模型 PASS，24360 grid words／247552 DAC words，原 handler 讀回 `0xd3011111`／`0xd3012222`。同批 saved numeric 與 Host148 1060／1060 PASS；source918。四個先前 FAILED roots 保留。框間 77699 模型 cycles 無 DAC valid，未取得無間隙 continuous 或實板資格。

方法、失敗原因與範圍見 [TX72_SDK_DSP.md](TX72_SDK_DSP.md)；[模型](../results/tx72_dsp_005/RECEIPT.json)、[數值](../results/tx72_dsp_numeric_001/RECEIPT.json)、[Host148](../results/HOST_NETWORK_TESTS_148.json)、[cadence](../results/tx72_dsp_validation_001/SAVED_CADENCE_005.json)、[狀態稽核](../results/tx72_dsp_validation_001/CURRENT_STATUS_AUDIT_001.json)。沒有新 board／RF／deployment／P3 open。

2026-11-15 TCC1：[units003](../results/tx_continuous_units_003/RECEIPT.json) 35cases PASS；[saved004](../results/tx_continuous_saved_004/RECEIPT.json) 七個保存原DSP模型刺激情境 PASS；[OOC001](../results/tx_continuous_ooc_001/RECEIPT.json) mapping完成，4.069ns synthesis WNS−3.478ns（timing未通）。[方法與限制](TX_CONTINUOUS_OWNER.md)。saved001的32-bit delay timeout FAILED及原PASS/兩項diagnostic修正歷史均保留，非Saved RF、新fullSDK/DSP或實板qualification。

2026-11-15 TCC1 timing：[units004](../results/tx_continuous_units_004/RECEIPT.json)、[saved005](../results/tx_continuous_saved_005/RECEIPT.json)、[unit lockstep002](../results/tx_continuous_lockstep_units_002/RECEIPT.json)、[saved lockstep001](../results/tx_continuous_lockstep_saved_001/RECEIPT.json)通過；31ports共644與724899個rising edges一致。[OOC002](../results/tx_continuous_ooc_002/RECEIPT.json)同4.069ns WNS+0.307ns、[Host1501068/1068](../results/HOST_NETWORK_TESTS_150.json)、[final audit](../results/TX_CONTINUOUS_TIMING_FINAL_AUDIT_001.json)通。比較fixture001 compile FAILED／0simulation保持。詳見[方法與限制](TX_CONTINUOUS_TIMING.md)，無PNR/physical/RF claim。

2026-11-15 TCC1 CDC：[cdc004](../results/tx_continuous_cdc_004/RECEIPT.json)／[29banks QA](../results/tx_continuous_cdc_004/QA.json)通，實際owner＋原廠XPM共20instances；[wrapper OOC002](../results/tx_continuous_cdc_ooc_002/QA.json)RF內部+.014ns、CTRL+8.439ns、raw all-clock−.281ns／1768CDC warnings待審。cdc001/002 FAILED、003 scalar binding比較與OOC001負RF timing保留；[方法與限制](TX_CONTINUOUS_CDC.md)、[preHost151封存](../results/tx_continuous_cdc_validation_001/QA_BEFORE_GENERAL_REGRESSION_151.json)。無新原P3開檔／板卡／RF。

2026-11-15 TCC1 scoped review：[inventory001](../results/tx_continuous_cdc_inventory_001/QA.json)1776端點；[review001 FAILED](../results/tx_continuous_cdc_review_001/RECEIPT.json)與[review002 tool0/parser FAILED](../results/tx_continuous_cdc_review_002/RECEIPT.json)保持。[analysis001 PASS](../results/tx_continuous_cdc_analysis_001/QA.json)重驗封存輸出，1768資料bit／8first-stage例外／14級間、模型WNS+.014ns；0新Vivado。[方法學限制](../results/tx_continuous_cdc_constraints_001/METHODOLOGY_FINDINGS_001.json)保留LUTAR-1與I/O缺約束；[方法](TX_CONTINUOUS_CDC_REVIEW.md)、[preHost152](../results/tx_continuous_cdc_constraints_001/QA_BEFORE_GENERAL_REGRESSION_152.json)。無synthesis／P3 open／板卡／RF。

[Host1521091/1091](../results/HOST_NETWORK_TESTS_152.json)與[scoped final audit](../results/TX_CONTINUOUS_CDC_SCOPED_FINAL_AUDIT_001.json)通：source935、5198pins／2481terminal／owned0；12個current validator units在完整回歸內，初版focused10的來源差異保留。

2026-11-15 TCC1 reset：[cdc005](../results/tx_continuous_cdc_005/QA.json)26instances／35banks／16probes、[舊29banks比較](../results/tx_continuous_reset_validation_001/LEGACY_BANK_COMPARISON_001.json)byte一致；[OOC003](../results/tx_continuous_cdc_ooc_003/QA.json)與[review003](../results/tx_continuous_cdc_review_003/QA.json)通，新mapped PRE為LUT1直接反相ctrl_resetn，LUTAR-1消失，scoped模型WNS+.014ns。詳[方法與限制](TX_CONTINUOUS_RESET.md)／[preset前後比較](../results/tx_continuous_reset_validation_001/RESET_PRESET_COMPARISON_001.json)。無原P3重開／板卡／RF，實體reset/PNR資格未完成。

[Host1531097/1097](../results/HOST_NETWORK_TESTS_153.json)及[reset final audit](../results/TX_CONTINUOUS_RESET_FINAL_AUDIT_001.json)通：source935、4572pins／2492terminal／owned0，current publications改放reset validation root；舊CDC publication與原收據保持。

2026-11-15 TGP1：[component001](../results/tx_profile_001/RECEIPT.json)與[product002](../results/tx_profile_002/RECEIPT.json)均PASS，後者執行可重用profiled owner＋原TX兩slaves／vendor converter／TCC1，16cases／14banks、28原writes／53reads；[比較](../results/tx_profile_validation_001/COMPOSITION_COMPARISON_002.json)byte一致。詳[來源與限制](TX_PROFILE_BINDING.md)／[preHost154](../results/tx_profile_validation_001/QA_BEFORE_GENERAL_REGRESSION_154.json)；沒有新FFT／synthesis／P3 open／板卡／RF。

[Host1541105/1105](../results/HOST_NETWORK_TESTS_154.json)及[TGP1 final audit](../results/TX_PROFILE_FINAL_AUDIT_001.json)通：source941、3932pins／2506terminal／owned0。前一版component939／focused940保留，新product與完整Host皆941；尚無新composition OOC/timing資格。

2026-11-15 TCR1：[current008](../results/tx_register_008/RECEIPT.json)與[QA](../results/tx_register_008/QA.json)通，27instances=16profile/10frontend/1Host；14profile/5Host banks、410 Host交易、原slaves36W77R。原子可見的暫存IPC訊息與durable owner/bank barriers分開；產品25ms不變且未驗。[run index](../results/tx_register_validation_001/RUN_INDEX.json)保留001/002編譯FAILED、003/006 PASS、004工具中斷STOPPED，以及005/007 budget FAILED；後兩者分別保存24/44word prefix與單次cancel。

[Host1551123/1123](../results/HOST_NETWORK_TESTS_155.json)、[preHost155](../results/tx_register_validation_001/QA_BEFORE_GENERAL_REGRESSION_155.json)與[final audit](../results/TX_REGISTER_FINAL_AUDIT_001.json)綁source948；vh fixture也入source identity。詳[協定](TX_REGISTER_CONTROL.md)及[下一階段來源核對](../results/tx_register_validation_001/NEXT_CONTINUOUS_INTEGRATION.md)。新composition無OOC/CDC/timing/physical或完整SDK continuous資格，無新FFT/synthesis/P3開檔/板卡/RF/部署。

2026-11-15 continuous DSP006：[OPEN milestone](../results/tx_continuous_journal_validation_001/MILESTONE_OPEN_006_001.json)完整44word身份、44個MAC/FCS回應、owner176bytes及100IO/release一致，模型RF epoch1/cookie1/計數器0；目前ARM進行中，numeric/cadence/physical仍未qualified。原journal第76命令故障已越過；951-source固定，無板卡/RF。

2026-11-15 連續TX006等待期間：[RX Context保存草稿](../results/rx_context_retention_preparation_001/PREPARATION.json)兩檔diff未套用/未測；[TX/RX時間契約核對](../results/continuity_timing_source_audit_001/TX_RX_INPUT_TIME_CONTRACT_003.json)保存RX8phases/368632個adjacent pairs皆8 model cycles、TX首CP400與RX176（其餘144）及獨立fixture差異。不是joint/physical qualification；來源951保持，原exec93673仍live。

2026-11-15 continuous DSP006：[ARM milestone](../results/tx_continuous_journal_validation_001/MILESTONE_ARM_006_001.json)完整44word、44個實際MAC/FCS回應、owner176bytes及73IO/release一致；cookie2、frontend nonce、模型RF epoch1、profile/零計數器/fault0核對。僅模型ARM，兩框numeric/cadence與physical仍待；同一原exec93673繼續。

2026-11-15 [006第二框等待失敗](../results/tx_continuous_dsp_validation_001/RUN006_GRID_WAIT_TIMEOUT_001.json)：operation123/serial24017等待24360words，180秒wall逾時；保存22312grid、15472CP、78086DAC，78085個DAC adjacent pairs皆step1。無END/TCC fault收據，剩2048words不能當packet loss；journal364/4096、device6228/65536無exhaustion。三WAIT_RETURNED齊、owned0；原收據FAILED不重寫，完整numeric未執行。

2026-11-15 [直接控制DSP診斷002](../results/tx_continuous_dsp_validation_001/DIRECT_PROBE_ADMISSION_002.json)compile/elab通且執行中：唯讀重用006 compiled libraries、相同兩canonical grids、直接AXI、ready-respecting輸入，新增buffer狀態觀測；無SDK/MAC/UDP資格。001因診斷model-time常數32bit警告合作式停止，原helper/template/receipt保留；[64bit修正diff](../results/tx_continuous_dsp_validation_001/DIRECT_PROBE_CORRECTION_002.diff)只供002。source951固定，原exec93062。

2026-11-15 [direct完整DSP audit002](../results/tx_continuous_dsp_validation_001/DIRECT_FULL_DSP_FINAL_AUDIT_002.json)通：24360grid/30944CP/247552DAC、247551相鄰cycles皆1、最終四banks核對；[numeric002](../results/tx_continuous_direct_numeric_002/RECEIPT.json)28symbol IFFT相對RMS4.7237e-5，其餘7stage exact，原數值body4877bytes未改。numeric001因缺repo import path未做算術，原收據保留；002只修入口path，無新XSim。[006發送綁定](../results/tx_continuous_dsp_validation_001/RUN006_RF_INPUT_BINDING_001.json)驗24frames/FCS/194880bytes/Native注入回應，但不證MAC接收，006仍FAILED/2048words UNKNOWN。來源951，direct/numeric皆WAIT_RETURNED/owned0；無板卡/RF。

2026-11-15 [MAC ingress診斷002](../results/tx_continuous_dsp_validation_001/MAC_INGRESS_ADMISSION_002.json)compile/elab通、runner/sim/C actor live：唯讀重用原compiled graph，TCC控制direct AXI，保留SDK/HSC/SM/MAC資料路徑與原刺激，新增MAC RX overflow/bad-FCS/admission queue/RF ready被動紀錄。001在工具啟動前因誤複製歷史STOP marker停止；[輸入複製修正](../results/tx_continuous_dsp_validation_001/MAC_INGRESS_PREPARATION_STOP_001.json)保留原收據，002只複製INPUT/BINARIES。未修改原951 source/FIFO/ready，原exec67869；本輪無板卡/RF。

2026-11-15 [MAC ingress002失敗定位](../results/tx_continuous_dsp_validation_001/MAC_INGRESS_FAILURE_ANALYSIS_002.json)：24個正確canonical frames只有22送達，RX FIFO overflow2、bad FCS/frame0、後段reject0/queue空。枚舉276個整包刪除組合，僅indices16/17（每包8192B）吻合全部22312words；與006接收bytes完全相同。第一框123776DAC後F_HOLE32，stages2/1/1/1/1/1，END未開始；不是先前END延遲預測。五WAIT_RETURNED/owned0、source951及原libraries不變。下一步雙bank候選；未修復或實板資格。

- 2026-11-15 雙bank buffer：`results/tx_grid_buffer_units_003/RECEIPT.json` / `QA.json`，16項XSim單元PASS；001模式準備失敗、002測試reset注入旗標失敗均保留。滿容量12180×2，六框73080words及30460同時收送cycles，不含MAC/CDC/實板資格。
- 相同24包MAC A/B：`results/tx_continuous_mac_grid_001/DIAGNOSTIC_INPUT.json`，啟動時953 sources，尚在執行、TCC1直接AXI；`results/tx_grid_buffer_validation_001/MAC_GRID_ADMISSION_001.json`保存三個實際.so mappings與新buffer編譯身份，`MAC_GRID_WAIT_001.json`保存本次live核對。數值方法綁定`MAC_SAVED_NUMERIC_METHOD_BINDING_001.json`，4877-byte計算本文完全保留，尚未執行新numeric。

- MAC A/B001已完成：`results/tx_grid_buffer_validation_001/MAC_GRID_FINAL_AUDIT_001.json`，五個WAIT_RETURNED/owned0/source953；24/24、24360grid/30944CP/247552DAC、overflow0/F_HOLE0/stall0，與舊22/22312/overflow2/F_HOLE32比較。`results/tx_continuous_mac_numeric_001/RECEIPT.json`已PASS，IFFT RMS4.7237e-5與7stage exact；TCC1仍direct AXI，完整SDK與physical未qualified。

- 最新Host158：`results/HOST_NETWORK_TESTS_158.json` 1127/1127、無skip/error/failure，受控收據`results/tx_grid_buffer_validation_001/full158/RECEIPT.json`。僅full SDK binding dictionary更新；`METADATA_SCOPED_QUALIFICATION_001.json`保存unit/MAC RTL輸入SHA不變。
- 已啟動完整SDK/MAC控制與DSP：`results/tx_continuous_dsp_007`，啟動綁定`results/tx_grid_buffer_validation_001/FULL_SDK_007_PREPARATION_001.json`；尚未完成，不能當PASS。

- 完整SDK007 live核對：`results/tx_grid_buffer_validation_001/FULL_SDK_007_LIVE_ADMISSION_001.json`記錄封存import鏈、三個實際.so mappings、新buffer展開；`FULL_SDK_007_WAIT_001.json`核對同一kernel身分與CPU ticks增加，執行中、非PASS。
- RX Context候選準備002：`results/rx_context_retention_preparation_002/PREPARATION.json`；原兩worker diff未套用，新增4項actual sink/controller ACK單元及1項完整worker的23-grid localhost測試程式，僅AST檢查，new_tests_run=0，須待唯一SDK007終止且owned0才執行。

- SDK007 CONFIGURE窄門檻：`results/tx_grid_buffer_validation_001/FULL_SDK_007_CONFIGURE_MILESTONE_001.json`，22筆17R/5W，incoming send serial/native op62/實際TGP MMIO/17回覆FCS逐筆閉合。`FULL_SDK_007_INITIAL_READS_002.json`保留前5讀；初版因後續重讀health地址而無法唯一配對，唯讀分析fail-closed紀錄在`FULL_SDK_007_INITIAL_READ_AUDIT_FAILURE_001.json`，非設計或模型失敗。
- RX Context準備003：`results/rx_context_retention_preparation_003/PREPARATION.json`，承接002並保留每輪socket接收資料與ACK收據，已備妥single-job/PID-gated受控runner與特定缺Context負控制；new_tests_run=0、未套用，須待SDK007終止才執行。

- SDK007 OPEN INFO prefix：`results/tx_grid_buffer_validation_001/FULL_SDK_007_OPEN_INFO_MILESTONE_001.json`，16 words/64B、24筆23R/1W、mask65535，完整incoming/native TCR128/129/outgoing MAC核對。屬介面lifetime資訊；44-word bank/release與整輪仍待。
- RX input-time準備：`results/rx_input_time_preparation_001/PREPARATION.json`保存original/candidate/diff及exact reverse（原core/wrapper未改）；新增兩個被動輸出但未編譯。`INPUT_TO_CONTEXT_MAP.json`定義從accepted trigger/first valid input、全部source SOF、selected producer Context到Host ACK的缺口，無假設固定pipeline延遲、clock或phase資格。

- OPEN INFO欄位更正：`results/tx_grid_buffer_validation_001/FULL_SDK_007_OPEN_INFO_CORRECTED_001.json`保留原收據，將誤標摘要鍵actual_native_tgp_mmio_checked改為actual_native_tcr_mmio_checked；逐筆actual_tcr_mmio/128/129證據與資格範圍不變，未重跑。
- SDK007持續等待：`FULL_SDK_007_WAIT_004.json`記錄OPEN完整staging、唯一SUBMIT native前端回覆0、同一kernel身分/CPU增量與C actor/sim/runner live；尚未44-word bank/release或整輪完成。

- SDK007 OPEN bank前綴被動觀測：`results/tx_grid_buffer_validation_001/FULL_SDK_007_OPEN_BANK_PREFIX_001.json` 的10 words已保存；`.../FULL_SDK_007_OPEN_BANK_PREFIX_002.json`增至18/44，原前綴byte相同。以唯一BANK0命令/actor send serial/native TCR128/完整MAC回覆FCS綁定；無填零、未嘗試完整Bank decode、未發新model access，OPEN/release仍待。

- SDK007 OPEN前綴增量：`results/tx_grid_buffer_validation_001/FULL_SDK_007_OPEN_BANK_PREFIX_003.json`已保存24/44 words，先前18-word prefix byte不變；`FULL_SDK_007_WAIT_006.json`核對同一kernel CPU增量、runner/sim/C actor live與持續前進的native request。沒有完整Bank decode/release/OPEN PASS或新model access。

- SDK007完整OPEN：`results/tx_grid_buffer_validation_001/FULL_SDK_007_OPEN_MILESTONE_001.json` PASS_OPEN_ONLY，100筆80R/20W、source953，44-word fresh bootstrap cookie1/epoch1/nonce0、stages全0/fault0/bridge0、profile正確，release後mask0；同批incoming/native TCR/outgoing MAC全部核對。44-word原始讀回與獨立bank檢查另保存在OPEN_BANK_WORDS_001/OPEN_BANK_VALIDATION_001；目前轉ARM，整輪與physical未qualified。

- SDK007 ARM前綴：`results/tx_grid_buffer_validation_001/FULL_SDK_007_ARM_BANK_PREFIX_001.json`保存5/44 words，依當次SUBMIT來源序號144與BANK0來源序號147隔離OPEN重複地址，逐字native TCR/MAC/FCS核對，未做完整Bank解碼。`audit_sdk007_arm_complete_001.py`已備妥mixed TGP/TCR完整ARM與release核對，尚未執行；主source953不變。

- SDK007完整ARM與終止分析：`results/tx_grid_buffer_validation_001/FULL_SDK_007_ARM_MILESTONE_001.json`核對73筆57R/16W、44-word ARM_APPLIED與release/mask0。`FULL_SDK_007_GRID_MILESTONE_001.json`及`...VERIFICATION_002.json`保存兩grid共194880B exact；重查001因兩筆相同descriptor誤判失敗，原紀錄/修正diff保留。
- SDK007整輪FAILED：`results/tx_continuous_dsp_007/RECEIPT.json`、`RUNNER_RECEIPT.json`均FAILED，8個origin WAIT_RETURNED、owned0。`results/tx_grid_buffer_validation_001/FULL_SDK_007_TERMINAL_FACTS_001.json`與`FULL_SDK_007_END_FAILURE_ANALYSIS_001.json`證明247552 DAC/247551間隔全部step1、六級2後F_HOLE32；END12-word staging及native MASK4095已完成，但Host MASK callback未完成且無END SUBMIT。僅模型觀測；未執行PASS-only numeric，未修正/重跑/上板/RF。下一步是保留deadline與身分的準備式END及Host/AXI驗證。

- 準備式END候選：`results/tx_prepared_end_preparation_001/CANDIDATE_001.json`保存相對SDK007的5檔Python diff/封存，HDL與F_HOLE/clock未改。`HOST_AXI_ACCEPTANCE_001.json`核對Host26/26、`tx_register_010`的27instances/410transactions/5banks/7terminal、完整Host1138/1138（零failure/error/skip），所有origin wait/owned0與同一953-map。只具Host/AXI資格，完整SDK successor、long-stream與physical仍待。

- RX Context保存：current units/socket只接受指定缺context負控制；候選單元001的[]/()預期錯誤保留，`rx_context_retention_preparation_004`只修正測試。`rx_context_candidate_units_002` 4/4、`rx_context_candidate_socket_001`的23 grids/276 datagrams raw/Context/ACK通過，兩worker與4單元/1 socket已納入主程式回歸。
- 整合955-map：`results/tx_prepared_end_rx_context_integration_001/INTEGRATED_ACCEPTANCE_001.json`核對`end_rx_context_host_full_001` 1143/1143、零failure/error/skip與AXI010不變輸入的scoped reuse；物理/time/phase資格false。SDK008在新root執行中；`FULL_SDK_008_LIVE_ADMISSION_002.json`核對5個compile/elab waits、封存entry/PYTHONPATH、3.so mappings與實際unwrapped xsim身分，初版xsimk名稱選取失敗原件保留。`FULL_SDK_008_WAIT_001.json`保存同一活程序與CPU增量；尚非完整SDK PASS。

- SDK008 CONFIGURE：`results/tx_prepared_end_rx_context_integration_001/FULL_SDK_008_CONFIGURE_MILESTONE_001.json`核對22筆17R/5W的當次native TGP、來源C命令與MAC/FCS，僅CONFIGURE資格。跨run唯讀工具`audit_saved_sdk_operation_001.py`以native暫存器序列與ingress emission區間綁定；`ORDERED_AUDITOR_REFERENCE_CHECK_001.json`證明007 CONFIGURE/OPEN/ARM共195筆身分逐項等於舊收據，007整輪FAILED不變。`ORDERED_AUDITOR_SCOPE_001.json`標明PREPARE_END/END/SNAPSHOT尚未用實際交易驗證；SDK008 OPEN持續同一exec33702，source955不變。

- SDK008 OPEN INFO：`results/tx_prepared_end_rx_context_integration_001/FULL_SDK_008_OPEN_INFO_MILESTONE_002.json`核對16words/64B與24筆23R/1W，generation1/bus_epoch1僅interface lifetime；bank/release仍待。`ORDERED_AUDITOR_INFO_REFERENCE_CHECK_002.json`確認新prefix方法的007歷史24筆等於完整OPEN舊核對前綴，007仍FAILED。
- RX input probe準備002：`results/rx_input_time_probe_preparation_002/PREPARATION.json`保存4個完整grid/48720words原版-候選雙路bench、全部wrapper port比對與fresh compile recipe；`SOURCE_CONTRACT_AUDIT_001.json`確認無valid trigger會先接受但不前進sample count，wrapper忽略Q valid且input ready恒1，現有10項time/phase metadata仍0。只做source/結構檢查，runner/Tcl/compile/simulation尚待，new_tests_run=0；原始VHDL與當前955-map不改。

### 2026-11-15 RX input probe runner 準備與 SDK008 同批分析入口

- `results/rx_input_time_probe_preparation_002/RUNNER_PREPARATION_002.json`：168 input pins／9 個 mocked Tcl 流程／4 個 Python 停止 predicate；`ADMISSION_GUARD_CHECK_002.json` 保存 SDK008 存活時的唯讀拒絕結果。沒有啟動 compiler／XSim，positive worker lifecycle 尚未驗證。
- `results/rx_input_time_probe_preparation_002/RUNNER_CORRECTION_002.json`：保留001，002修正 tool-stage STOP 被 Python 誤分類為 FAILED 的缺口；未執行的準備程式問題，不是模型失敗。
- `results/tx_prepared_end_rx_context_integration_001/SDK008_NUMERIC_PREPARATION_001.json`：新 SDK008 saved-numeric 入口，不改原 oracle 方程式／門檻；必須完整 parent PASS、origin waits=0、owned0、同一source及6項完整operation audit，現在未執行。
- `results/tx_prepared_end_rx_context_integration_001/FULL_SDK_008_WAIT_004.json`：同一 exec33702／三個 identity 存活，native request 至14016、90個READ frame；計數不是 bank／OPEN／END 資格。source955不變，無新板卡／RF／部署。

- SDK008 OPEN完整門檻：`results/tx_prepared_end_rx_context_integration_001/FULL_SDK_008_OPEN_MILESTONE_001.json`，100IO（80R20W）、native ingress/MMIO/MAC/FCS逐筆閉合，44-word bank與MASK0 release驗證；僅OPEN，ARM／END／numeric仍待。

### 2026-11-15 All-source input Context queue 候選（未編譯）

`results/rx_input_context_queue_preparation_001/PREPARATION.json`：新RTL／12個宣告情境的bench／COMMAND_PLAN；512-bit opaque metadata、預設深度4，所有來源SOF retire而非只退列selected grids。候選禁止空queue同edge bypass，full exchange允許；overflow/underflow/counter/abort/upstream/order同edge fence，reset用count遮罩舊RAM。沒有測試PASS或真RF時間聲明。

`RUNNER_PREPARATION_001.json`：owned0/fresh root/identity-gated runner備妥，當前SDK008存在時唯讀admission拒絕，未啟動compiler/XSim。`RUNNER_SCOPE_CORRECTION_002.json`更正stop helpers整份byte-equal的過廣文字；predicate相同，只有錯誤訊息更名。正向生命週期未驗證。

`CONTRACT.md`明載queue不能單獨偵測pending tokens時整個FFT SOF消失；core一對一、input lane fence、pipeline flush、epoch/timeout來源及完整RXM1綁定仍待。未修改正式VHDL／RX wrapper／955-source map。

### 2026-11-15 RX reset 邊界來源審查與被動觀測準備

`results/rx_input_reset_probe_preparation_001/RESET_CONTRACT_SOURCE_AUDIT_001.json`：現有core的GlobalStart只重設CP/座標state，fifo/FFT reset接`not rstn or b0_force_rst`；b0 reset分支未指派FIFO read。這是來源觀察，尚無動態資料損壞或RF根因證據。原4-grid probe的16／80-input-pair abort未覆蓋counter1068起的FIFO read階段。

`EXPORT_PREPARATION.json`保存6個被動埠的exact-reverse候選；`PREPARATION.json`保存4個reset characterization情境與原版／候選逐edge比較bench。`RUNNER_PREPARATION_001.json`為173 input pins／同源停止predicate／唯讀admission拒絕，正向生命週期與compile/sim皆未驗證。raw FFT input-present不當成FFT acceptance，完整grid、恢復、clock/phase及實板資格false。

待SDK008 terminal/owned0後，先完成原4-grid被動觀測驗證，再以`run_reset_probe_validation_001.py`在fresh root觀察GS-low、RF reset、釋放首edge與已清read後reset；以實際trace決定後續control/reset候選及all-source token整合。

- RX來源enable/reset核對：`results/rx_generated_reset_wiring_audit_001/SOURCE_WIRING_AUDIT_001.json`，current BD/.gen的GlobalStart常數1、真正reset經soft_reset與Stream Manager；saved routed reset265／clock9484 segments含對應alias。routed GS值／BD↔DCP完整等價／BOOT未知。唯讀方法001狀態selector失敗與002修正保留，無新DCP開檔或Vivado。

- SDK008 ARM完整門檻：`results/tx_prepared_end_rx_context_integration_001/FULL_SDK_008_ARM_MILESTONE_001.json`，73IO（57R16W）、ARM_APPLIED、44-word bank healthy、fault/bridge0及release MASK0；native/MMIO／輸入命令／MAC回覆逐筆閉合。僅ARM；新prepared-END與實際資料、END/FINAL仍待。

- SDK008 PREPARE_END完整staging門檻：`results/tx_prepared_end_rx_context_integration_001/FULL_SDK_008_PREPARE_END_MILESTONE_001.json`，16IO（4R12W）、12words／MASK4095，END_STAGED_NOT_SUBMITTED，無SUBMIT或END效果；original deadline=50010 model-us，不是實板deadline資格。原auditor的PREPARE_END分支首次以本批actual native/wire執行核對；END／SNAPSHOT分支仍待actual terminal PASS。

- SDK008兩grid admission：`results/tx_prepared_end_rx_context_integration_001/FULL_SDK_008_GRID_ADMISSION_001.json`，actual native123兩回覆12180/24360、sealed `SDK008_GRID_UPLOAD_001.tsv`共24360words/194880B、LAST12179/24359、逐byte等於canonical；不含DAC cadence／numeric／END或packet-error-counter資格。
- SDK008 END首筆提交：`FULL_SDK_008_END_SUBMIT_OBSERVATION_001.json`（同上目錄），final actual admission native24909→END首筆129/64/1 native24933，staged request與deadline50010相同；輸入命令／FCS／XGMII injection／native回覆閉合，不做timestamp pairing。僅前綴觀察，非END_APPLIED、bank/release或FINAL資格。

- SDK008 END完整門檻：`results/tx_prepared_end_rx_context_integration_001/FULL_SDK_008_END_MILESTONE_001.json`，55IO（51R4W）、END_APPLIED／44-word bank healthy／fault與bridge0／release MASK0；final admission→首筆SUBMIT與原deadline皆核對。bank捕捉stages[2,2,2,0,1,0]是套用當下中途狀態，不能取代FINAL全2。新END分支已以actual本批native/wire執行，SNAPSHOT與同批numeric仍待。

- SDK008有限drain/cadence：`results/tx_prepared_end_rx_context_integration_001/FULL_SDK_008_DRAIN_CADENCE_001.json`，actual native126/1/247552與回覆、core.finished assertion及flush、其後SNAPSHOT intent皆閉合；封存grid24360／CP30944／DAC247552，247551個相鄰RF-model cycle間隔全1。`SDK008_DRAIN_SNAPSHOT_001/`保留完整原bytes，沒有missing-word fill。僅有限兩frame，不涵蓋FINAL／整輪SDK／numeric／MAC error probes／長時或實板。

### 2026-11-16 RX window Context與完整FCG1／MAC整合

- `results/rx_context_integration_preparation_001/INTEGRATED_ACCEPTANCE_001.json`：source960，20-case guard、24來源／23選取grid／276RTL封包／23Host Context，以及5項capture fault皆PASS；錯誤情境0封包，共17個origin WAIT_RETURNED0。舊的prepared/pending索引保留當時範圍，當前以此驗收及CURRENT_STATUS為準。
- `results/rx_context_mac_preparation_001/DERIVATION.json`：新增4個隔離MAC RTL candidates及2個fixtures，configured Host worker補保存Context／received mask；source960→966，除該worker外原960個hash不變。
- `results/rx_context_mac_validation_001/TERMINAL_AUDIT_001.json`：source966完整FCG1／guarded FFT／Context／serializer／owner／原始MAC／Host PASS。兩健康grid、24RX封包、26實際FCS、兩筆Host Context、9banks及兩次STOP TERM fence；第三grid於1044selected words因post-SEAL設定fault中止，封包數維持24。9個origin WAIT_RETURNED0、owned0，時間為TB assertion，無新RF／板卡／原P3開檔。
- `results/recovery_commit_preparation_003/COMMIT_RECEIPT.json`：14個白名單路徑已本機commit，source966前後相同、index/commit blobs等於已審查bytes、foreign3不改，remote operations0。Git tree不代替runtime／BOOT身份。

### 2026-11-16 完整Context／MAC的OOC、CDC與held資料候選

- `rx_context_mac_synthesis_001`／`rx_context_mac_cdc_review_001`：source966資源／371MAC／1025Context接點與1951／2374 CDC witnesses通過，Critical0；setup WNS−1.665ns／2839違例，`TIMING_FINDING_001.json`保留實際22level metadata-mask→meta_ok→RAM CE路徑。
- `rx_context_held_units_001`／`rx_context_held_mac_validation_001`／`rx_context_held_mac_fault_validation_001`：source968 held-Context變體，20unit／完整健康24RX packets、26FCS、2Host Context／5個完整FCG1-FFT-MAC capture faults皆PASS，19個origin WAIT_RETURNED0、owned0。每個fault finite case結束後的trace寫入警告另存`TRACE_LIFETIME_FINAL_CLASSIFICATION_001.json`，不納入延伸時間資格；沒有重跑完成情境。
- `rx_context_held_mac_synthesis_001`／`rx_context_held_mac_cdc_review_001`：source968新資源與scoped CDC覆蓋PASS，各2origin WAIT_RETURNED0；setup改善到−1.172ns但仍2794違例，18levels／4.823ns，修正未完成timing closure。時脈未放寬，沒有false-cut該RF路徑。
- `recovery_commit_preparation_004/COMMIT_RECEIPT.json`：4個白名單路徑本機commit f30bf724e，source968及foreign3不變，remote0。新版本仍未建立physical clock／phase、PNR、長時串流或live RF資格。

### 2026-11-16 standalone routed 基準與 admission cofactor 候選

- `rx_context_model_clock_001`／`rx_context_model_pnr_001`：source968 保留35,043個clock leaf sinks與原logic/type/INIT，完成opt/place/phys-opt/route。`SAVED_RESULT_AUDIT_002.json` 核對43,867/43,867 routable nets、routing errors0、hold0違例；final RF setup WNS−0.265ns／TNS−15.838ns／148違例。兩個vendor FIFO LUT與一項no-routable-loads DRC warning保留，非DRC clean或平台驗收。
- `rx_context_model_route_witness_001/TERMINAL_AUDIT_001.json`：source968 routed實際1,951來源／2,208目的端；1,965條直接timed paths及243常數目的端、14 aliases；166個裁切FF皆INIT0/GND（RF160、AXI-lite AW/AR各3）。兩個origin WAIT_RETURNED0、owned0，原P3零新增開檔。準備001因漏計額外6個常零FF而在Vivado前中止，方法002補完整裁切證據並更正預期計數。
- `rx_context_admission_preparation_001/DERIVATION.json`：新增六個隔離admission模組、完整Context/MAC top改用event=true cofactor，原診斷與狀態更新保留，latency新增0cycle、clock constraints不改。`docs/RX_EVENT_ADMISSION.md` 記錄成立條件、證據與限制。
- `rx_context_admission_units_001`：source975 fixture declaration-order編譯失敗，未模擬。`rx_context_admission_preparation_002` 只修測試宣告與埠初始化，保留失敗輸入；`rx_context_admission_units_002/TERMINAL_AUDIT_001.json` 核對23cases PASS，原20情境／31retirements保留，guard/fence/producer各4,096狀態矩陣，四個origin WAIT_RETURNED0、owned0。非完整FFT/MAC或timing資格。
- `rx_context_admission_mac_preparation_001`：source975完整FCG1／guarded FFT／Context／MAC／Host新回歸，沿用原packet/FCS/Host QA，另加actual event前提與接收資格斷言。執行root為 `rx_context_admission_mac_validation_001`；終態結果以收據及 CURRENT_STATUS 為準。
- `rx_context_admission_preparation_002/INTEGRATED_ACCEPTANCE_001.json`：source975相同SHA map的23-case單元／完整健康MAC-Host／五項完整fault模型皆PASS，共19個origin WAIT_RETURNED0。健康24RX packets／26FCS／2Host Context／9banks／兩次STOP TERM；五fault皆零輸出、最後word capture12179／abort seq1。健康fixture的11482 request輪詢及344關檔後trace warnings另分類；新fault fixture有11個trace寫入gate、五個關檔marker、invalid descriptor warnings0。不是timing、長時、physical或RF驗收。新OOC root為 `rx_context_admission_mac_synthesis_001`，後續終態以收據與CURRENT_STATUS為準。
- `rx_context_admission_preparation_002/PROFILE_WORD_SAMPLE_AUDIT_001.json`：固定原任務1740 active subcarriers與實際SSR2 packing；870 words/symbol ×2 complex samples/word=1740，14 symbols/grid=12180 words=24360 complex samples=97440 bytes。兩筆本次Host raw大小／SHA核對，模型名義RF245.76MHz／valid1-of-8／NFFT2048關係為30kHz；未新增physical sample clock／RF或numeric decode資格。
- `rx_context_admission_mac_synthesis_001`／`rx_context_admission_mac_cdc_review_001`：source975新OOC及scoped CDC各2個origin WAIT_RETURNED0／owned0，0blackboxes／371MAC／1025Context／680Context FF／77RAM，26單bit/10bus、1951來源及1965 paths+409 constants涵蓋2374 pre-opt目的端，Critical0。新 `TIMING_FINDING_001.json` 為未佈局RF WNS−0.570ns／TNS−906.102ns／2681違例，hold0.033ns／0違例；與同階段968的−1.172ns相比改善0.602ns，constraint bytes相同。最差cfg fault→fence prepared共18levels／4.621ns，非新routed結果或closure。
- `rx_context_admission_model_clock_001`／`rx_context_admission_model_pnr_001`：975-source clock model保留35047原sinks（RF24589／UDP6932／CTRL3526）與logic/type/INIT，新增3個CE固定1 BUFGCE＋VCC。完整opt/place/phys-opt/route保存四組DCP/reports；`SAVED_RESULT_AUDIT_001.json` 核對43891/43891 nets routed/errors0、setup WNS+0.009ns/TNS0/0違例、hold WHS+0.010ns/0違例、pulse0違例，內部unconstrained endpoints等檢查0。兩項vendor FIFO LUT與一項no-routable-loads DRC warning仍保留；928 inputs/871 outputs未設I/O delay，不當整板資格。
- `rx_context_admission_model_route_witness_001`：975-source routed query只開新DCP副本，1951來源／1965 direct paths＋243 constants覆蓋2208目的端、14aliases；166個裁切FF以本版INIT0/GND證明。`rx_context_admission_model_route_witness_preparation_001/STANDALONE_MODEL_ACCEPTANCE_001.json` 彙整相同source bundle `ecdc2f8e44c3…` 的功能／映射／內部timing／scoped CDC門檻，共29 origin WAIT_RETURNED0，owned0。原P3零新增開檔，無新板卡／RF／部署；實際clock/reset/I-O、physical CDC、長時與live video/RD仍待。
- `recovery_commit_preparation_005/COMMIT_RECEIPT.json`：十個白名單RTL／bench／docs路徑本機commit `55986566a1a10bcdd167a4c09c017062978c5842`，來源975／bundle及foreign3不變，index與commit blobs等於審查bytes，remote0。Git tree不當runtime／BOOT identity。
- `platform_mac_binding_audit_001/SOURCE_BOUNDARY_AUDIT_001.json`：核對pinned source與保存P3 input SHA。P3 MAC TX/logic434 FF、RX455 FF分屬兩個net sets；reference source `clk/rst=phy_tx_clk/phy_tx_rst`，RX用`phy_rx_clk/rst`，沒有額外TX/logic CDC需求。原MAC已將bad-frame/FCS及RX FIFO status帶到logic domain，但reference stack五個RX status留空、TX underflow未接；目前xgmii模型RX亦綁udp_clk，健康Host控制仍為file→AXI BFM。已看.gen metadata/.xci，不當HDL等價或BOOT；兩個routed handshake aliases維持UNKNOWN。此審查沒有新RTL／Vivado／原P3開檔／板卡／RF操作，下一步為隔離實際MAC與原生控制入口整合。

- 2026-11-16 RX ADC／phase source audit：19來源、22連線／22段行號，source991與共存003凍結；[來源審查](../results/rx_input_provenance_audit_001/SUMMARY.md)、[machine record](../results/rx_input_provenance_audit_001/SOURCE_PROVENANCE_AUDIT_001.json)、[共存scope勘誤](../results/rx_input_provenance_audit_001/SCOPE_ERRATUM_001.json)。SOURCE ONLY，非功能／實體資格；無新模型、DCP、板卡或RF。

- 2026-11-16 RFDC applied-event source research：官方2022.2 commit5330a64c、4個Git blob／6種EventSource／.gen12個停用ADC2 NCO ports；[來源研究](../results/rfdc_applied_event_research_001/SUMMARY.md)、[machine record](../results/rfdc_applied_event_research_001/RFDC_APPLIED_EVENT_SOURCE_001.json)。SOURCE ONLY，非linked BSP／applied-sample資格；無新測試、DCP、板卡或RF。

- 2026-11-16 actual saved TX→原RX FFT元件程式準備：[目前入口002](../results/tx_rx_saved_baseband_preparation_001/README.md)、[準備收據](../results/tx_rx_saved_baseband_preparation_001/PREPARATION_002.json)、[實際admission拒絕](../results/tx_rx_saved_baseband_preparation_001/ADMISSION_CHECK_001.json)。尚未compile／執行；先等共存003與同批numeric PASS。source991凍結，constructed sync，無板卡／RF。

- 2026-11-16 共存003控制交易進展：[CONFIGURE／OPEN actor終態與ARM intent](../results/rx_context_combined_phase_observation_001/PHASE_OBSERVATION_001.json)。原3actors仍live、source991凍結；非parent terminal／最終MAC binding／whole functional／numeric或實板資格。

- 2026-11-16 共存003 ARM actor模型交易通過：[同一執行的控制交易觀察002](../results/rx_context_combined_phase_observation_002/PHASE_OBSERVATION_002.json)。source991未變、原3程序仍live；整體functional／同批numeric／實板資格未完成。

- 2026-11-16 共存003實際終止：[XSim exception失敗審查](../results/rx_context_combined_failure_audit_003/FAILURE_AUDIT_003.json)，[同來源診斷004準備](../results/rx_context_combined_execution_preparation_004/PREPARATION.json)。003來源991不變、owned0、資料未開始；004全新root執行中，根因未解。[先前快照trace路徑勘誤](../results/rx_context_combined_phase_observation_002/TRACE_PATH_CORRECTION_001.json)。

- 2026-11-16 RFDC宣告域釐清：[來源／choice／clock／rate審查](../results/rfdc_sample_rate_declaration_audit_001/DECLARED_RATE_AUDIT_001.json)，[說明](../results/rfdc_sample_rate_declaration_audit_001/SUMMARY.md)。僅來源與算術，未驗證physical sample anchor或clock lock；原004仍執行、無新增模型。

- 2026-11-16 saved TX→RX準備003：[嚴格綁定004的準備](../results/tx_rx_saved_baseband_preparation_001/PREPARATION_003.json)，[變更與限制](../results/tx_rx_saved_baseband_preparation_001/README_003.md)。僅準備／唯讀admission，未編譯或啟動新模型；原004仍執行，functional與numeric門檻不變。

- 2026-11-16 完整RX前端依賴盤點：[90 HDL／11 XCI與產物身分](../results/rx_frontend_compile_closure_audit_001/FRONTEND_CLOSURE_001.json)，[範圍與缺口](../results/rx_frontend_compile_closure_audit_001/SUMMARY.md)。僅來源審查，未生成／編譯／模擬此路徑；原004繼續執行，未推論其失敗原因或實板功能。

- 2026-11-16 完整RX前端IP生成準備：[準備003](../results/rx_frontend_ip_generation_preparation_001/PREPARATION_003.json)，[入口與限制](../results/rx_frontend_ip_generation_preparation_001/README_003.md)，[原唯讀admission tool return](../results/rx_frontend_ip_generation_preparation_001/ADMISSION_CHECK_002_TOOL_RETURN.json)。11配置／7係數、8份zu28dr→目標zu48dr差異已記錄；未生成／編譯／模擬，原004仍執行。

- 2026-11-16 共存004 RX控制進展：[PREPARE／START保存banks與TCC intent](../results/rx_context_combined_rx_start_observation_004/RX_START_OBSERVATION_005.json)。原session63527／3程序持續，91 HRT、source991未變；資料未開始，最終binding／functional／numeric仍待。

- 2026-11-16 P3保存表格alias補充掃描：[全部36430 rows／81 cells](../results/p3_saved_alias_scan_001/SAVED_ALIAS_SCAN_001.json)。兩原始alias均無命中，promoted pins未證等價，仍UNKNOWN；未讀／開啟DCP、無新Vivado或模型。

- 2026-11-16 共存004 TCC控制進展：[CONFIGURE actor終態與OPEN intent](../results/rx_context_combined_control_phase_observation_004/CONTROL_PHASE_004.json)。22 IO／同一nonce、source991未變、原session63527持續；未提升為最終binding／整體functional／numeric或實板資格。

- 2026-11-16 完整RX前端串流／控制與RAM語意：[15來源／51行號與原RTL空拍反例](../results/rx_frontend_stream_semantics_audit_001/SUMMARY.md)。來源反例待真正RTL重現；三節拍probe僅準備，source991與原共存004持續，未啟動新模型或板卡操作。

- 2026-11-16 共存004真正FAILED／owned0：[XSim第一失敗點、8來源WAIT與舊鏈不准入](../results/rx_context_combined_failure_audit_004/SUMMARY.md)。run5us／131340us／serial32765、OPEN、來源991未變，非期限；根因UNKNOWN，未重跑或做numeric。

- 2026-11-16 最小原native_file_probe診斷：[traced001啟動segfault與untraced002執行中](../results/xsim_file_probe_reproduction_preparation_001/SUMMARY.md)。原probe逐byte相同、source991凍結；原session72615，尚無70000筆終態或完整共存根因結論。

- 2026-11-16 [原probe70000／5真WAIT0終態](../results/xsim_file_probe_reproduction_preparation_001/TERMINAL_SUMMARY_002.md)；[同004 kernel前綴診斷執行中](../results/xsim_full_prefix_replay_preparation_001/SUMMARY.md)。32765原請求／267刺激／8snapshot、原reply另有啟動前SHA；時序不同且無即時SDK，未解完整根因。

- 2026-11-16 [獨立前端IP生成準備004](../results/rx_frontend_ip_generation_preparation_001/README_004.md)：11XCI／7COE與validator不變，輸入有效但owned2拒絕；未啟動Vivado。只分開無資料依賴的工作排序，舊SDK／numeric與003入口門檻不變，source991及原session5751持續。

- 2026-11-16 [原packet_sync unit產品准入002](../results/rx_frontend_stream_semantics_audit_001/UNIT_READINESS_002.md)：原RTL／RAM配置／bench不變，改綁standalone生成receipt與2真WAIT0；產品尚缺、無compile plan／模型。原source991及session5751持續，完整SDK／numeric門檻不變。

- 2026-11-16 [完整kernel前綴終態／151資料差異](../results/xsim_full_prefix_replay_preparation_001/TERMINAL_SUMMARY_001.md)；[standalone IP生成001 part-lock失敗](../results/rx_frontend_ip_generation_preparation_001/GENERATION_FAILURE_AUDIT_001.json)。前者2WAIT0非完整資格；後者2WAIT1／owned0，原zu28dr→目標zu48dr，原來源未改，無RF／板卡。

- 2026-11-16 [11IP產物003配置身分真PASS／2WAIT0](../results/rx_frontend_ip_generation_preparation_001/TERMINAL_SUMMARY_003.md)；[原packet_sync單元實際產品已綁](../results/rx_frontend_stream_semantics_audit_001/UNIT_READINESS_003.md)。7COE引用SHA／所有ports及參數相同，未編譯／未證數值或實板；前兩個生成FAILED與原SDK未知例外保留。

- 2026-11-16 [packet_sync原始FAILED與隔離lock-hold三節拍PASS](../results/rx_frontend_stream_semantics_audit_001/PACKET_SYNC_AB_SUMMARY_001.md)：要求各10，原[10,1,1]、候選[10,10,10]；同RAM／bench，候選6真WAIT0。[原完整前端編譯PASS](../results/rx_frontend_compilation_preparation_001/TERMINAL_SUMMARY_001.md)：90entries／88unique、11配置IP wrapper、18真WAIT0，owned0。僅單元／compile資格，未完整elab／動態／數值或實板。

- 2026-11-16 [四區塊BD候選elaboration完成／3真WAIT0](../results/rx_frontend_link_preparation_001/TERMINAL_SUMMARY_002.md)：25generic／221ports、原packet_sync及7FIR／divider／RAM，source991／owned0。AGC64→CFO32等價、divisor17→24 warning與VHDL unisim事前pin缺口保留；未動態／數值／實板。唯讀sealer001錯誤16-bit斷言保留，002核對17bits，未重跑模型。

- 2026-11-16 [前端真AXI／連續合成輸入補零A/B](../results/rx_frontend_control_stream_preparation_001/DYNAMIC_AB_SUMMARY_001.md)：原001因divisor高位Z保留FAILED；候選003兩傳輸補零、5真WAIT0／owned0，11對AXI／8192時計輸入／51觀察。三輪trace逐byte相同。ADC ready未知、PSS／payload0，僅旁通有限模型；SDK未知例外與CRC／RF門檻保留。

- 2026-11-16 [單次run all三取消情境／15真WAIT0](../results/xsim_runall_cancel_preparation_001/SUMMARY_001.md)；[100s watchdog之1us短測試／4WAIT0](../results/xsim_model_time_guard_preparation_001/GUARD_ACCEPTANCE_001.json)。[完整005新變體](../results/rx_context_combined_execution_preparation_005/README.md)已啟動、5compile WAIT0／3真live，未完整驗收；原FAILED與RF門檻保留。

- 2026-11-16 [005專屬functional／numeric／saved RX入口](../results/rx_context_combined_execution_preparation_005/CONTINUATION_005.md)：綁本輪INPUT／source991／9真WAIT0／functional證書；數學與HDL規則不變。[實際准入檢查](../results/rx_context_combined_execution_preparation_005/CONTINUATION_ADMISSION_AUDIT_005.json)於父程序live3時全拒絕，沒有新分析或RX模型。

- 2026-11-16 [005 DAC→完整RX前端來源邊界](../results/tx_dac_frontend_boundary_audit_001/SUMMARY.md)：綁實際compile plan／INPUT／kernel；valid-only DAC trace缺invalid/startup/drain見證，候選I/Q重排64-bit basis可逆。saved OFDM元件的構造marker不授予PSS／連續ADC資格；source991不變，原005繼續執行，未讀live traces或新增模型。

- 2026-11-16 [005 canonical TX的PSS輸入來源](../results/tx_pss_input_authority_audit_001/SUMMARY.md)：兩份Camera→encoder DONE／ACK／grid provenance重核，未比較PSS樣本；[保存輸入語意入口](../results/tx_pss_input_authority_audit_001/CONTINUATION_001.md)尚未執行，實際准入因父005未終態／owned3拒絕。MATLAB方法未驗，無新模型／MATLAB／RF。

- 2026-11-16 [逐clock DAC見證器候選](../results/dac_all_clock_witness_preparation_001/SUMMARY.md)：176-bit完整4-state／pre-edge取樣／RLE與固定3案單元刺激；尚未編譯、執行或接入005。實際准入因原005 live3／未終態拒絕，受追蹤runner待owned0後建立；負向原模型必須保留FAILED。

- 2026-11-16 [005控制階段追蹤](../results/rx_context_combined_control_progress_005_001/SUMMARY.md)與[資料啟動觀察](../results/rx_context_combined_control_progress_005_001/DATA_PHASE_001.md)：原owner四子操作terminal PASS、ARM bank44 words；構造RX input開始，DSP僅stat。原005仍live3／未終態，未新增完整functional／numeric／RF資格。

- 2026-11-16 [005有限RX分母與END前綴](../results/rx_context_combined_wait_audit_005_002/SUMMARY.md)：構造RX15360／selected12180／owner12到位；END仍在同nonce／epoch／cookie的bank讀取。原005仍live3，未新增完整functional／numeric／RF資格，DSP內容未讀。

- 2026-11-16 [005 END子操作與最終snapshot前綴](../results/rx_context_combined_control_progress_005_002/SUMMARY.md)：END原owner terminal PASS／bank44 words一致；最終snapshot同nonce／epoch／cookie持續讀取。原005仍live3／未終態，未新增完整functional／numeric／RF資格。

- 2026-11-16 [005真正FAILED／owned0及最後Context驗收矛盾](../results/rx_context_combined_failure_audit_005/SUMMARY.md)：原8來源WAIT為6零／2非零；交接當拍ordinal與終態!pending條件矛盾，尚未修正重驗。原失敗保留，成功後續鏈實際拒絕，沒有新模型／numeric／板卡／RF／DCP操作。

- 2026-11-16 [Context事件觀察器五案](../results/rx_context_event_witness_preparation_001/SUMMARY.md)：原錯條件重現，正向PASS，ordinal／payload／X負向原樣FAILED；20真WAIT為12零／8非零。[新完整006準備](../results/rx_context_combined_execution_preparation_006/SUMMARY.md)綁定source993、尚未執行，005不改標。

- 2026-11-16 [完整006原session61523已啟動](../results/rx_context_combined_execution_preparation_006/SUMMARY.md)：source993、5編譯／展開真WAIT0、3實際程序。[成功後續入口](../results/rx_context_combined_execution_preparation_006/CONTINUATION_006.md)已綁同INPUT／kernel並實際拒絕live親代；無新functional／numeric資格。

- 2026-11-16 [006保存RX／PSS後續準備](../results/rx_context_combined_execution_preparation_006/RX_PSS_CONTINUATION_006.md)：同006 source993／INPUT／functional與numeric綁定，RX固定crop／HDL／analyzer不變，PSS僅身份標籤更新；兩入口實際拒絕live親代，無新模型／MATLAB或結果root。原session61523 verified wait持續，非完整通過。

- 2026-11-16 [逐clock DAC source993受追蹤單元準備](../results/dac_all_clock_witness_execution_preparation_002/SUMMARY.md)：原observer／bench／刺激／checker逐byte不變，runner與meta已備、三案入口實際拒絕live006，沒有編譯或接入。[原006等待窗](../results/rx_context_combined_execution_preparation_006/VERIFIED_WAIT_WINDOW_006_002.json)同handle61523完成回呼7436→9690、HRT26→35；RX輸入0，非完整功能通過。

- 2026-11-16 [006 CONFIGURE子操作與17筆直接讀回綁定](../results/rx_context_combined_control_progress_006_001/SUMMARY.md)：原owner terminal PASS，ordinal3..19／命令offset/value／completed_native_serial一致。OPEN僅同nonce intent，原006仍live3、RX輸入0，不新增完整functional／numeric資格。

- 2026-11-16 [006 OPEN bootstrap前綴與觀察器契約修正](../results/rx_context_combined_control_progress_006_002/SUMMARY.md)：core nonce0與word38/39 request echo分開；observer001失敗與原方法保留，002依pinned契約修正。原006仍live3、OPEN未完成，無模型重啟或新functional／numeric資格。

- 2026-11-16 [006 OPEN原owner子操作完成](../results/rx_context_combined_control_progress_006_003/SUMMARY.md)：44-word bank／80筆C readReg逐筆綁定ordinal20..99與同serial；matching release後STATE33／MASKS0／LIFETIME0有實際C讀回。原006仍live3、ARM僅intent、RX輸入0，不新增完整functional／numeric資格。

- 2026-11-16 [006 ARM原owner子操作完成](../results/rx_context_combined_control_progress_006_004/SUMMARY.md)：bank44／57筆C讀回ordinal100..156與同serial直接綁定；matching release後STATE33／MASKS0／LIFETIME0一致。原006仍live3、後續PREPARE_END只屬暫存，不新增完整functional／numeric或RF資格。

- 2026-11-16 [006構造RX有限計數到位](../results/rx_context_combined_data_progress_006_001/FINITE_RX_COUNTS_001.json)：input15360／selected12180／RX owner12／done1，fault／unknown0；TX trace只stat、不讀內容或當word驗收。原006仍live3，TX drain／END／snapshot／STOP與整輪分析待，不新增functional／numeric或RF資格。

- 2026-11-16 [006 END與模型DAC drain](../results/rx_context_combined_control_progress_006_005/END_AND_DRAIN_AUDIT_001.json)：END bank44／51筆實際C讀回一致；native55094後原呼叫55095確認247552 DAC words。END frozen bank較早且未finished，不回填為排空；final SNAPSHOT／STOP／整輪分析仍待，無新增完整驗收或RF資格。

- 2026-11-16 [006 final SNAPSHOT與有限epoch結束](../results/rx_context_combined_control_progress_006_006/SNAPSHOT_AND_EPOCH_CLOSE_AUDIT_001.json)：bank44／55實際C讀回／cookie4 release逐筆綁定，六stage皆2；下一native63079／op134確認RX有限計數與TX/RX同拍重疊。parent仍live3，RX STOP／整輪分析／functional／numeric待，不新增完整或RF驗收。

- 2026-11-16 [source993第006輪與同批資料驗收](../results/combined_chain_acceptance_006_001/SUMMARY.md)：原006正常PASS／9WAIT0／owned0；同批TX numeric及SSB/PSS輸入PASS，137 native／271 ASCII／420 MAC TX／12RXM1。
- 同批保存TX CP→裸RX FFT：[新分析終態資格](../results/combined_chain_acceptance_006_001/SAVED_RX_COMPONENT_ANALYSIS_ACCEPTANCE_001.json)；[輸出埠契約差異稽核](../results/tx_rx_saved_baseband_reanalysis_preparation_001/EXPORT_CONTRACT_AUDIT_001.json)。原import與錯套wrapper marker的FAILED均保留；原數學門檻／crop112／scale8192不變，未重跑模型。
- [逐clock DAC記錄器三案meta](../results/dac_all_clock_witness_execution_preparation_002/THREE_UNIT_ACCEPTANCE_002.json)：13真WAIT為9零／4非零，兩負向模型維持FAILED；176-bit四態／valid0／gap／覆寫前取樣及prefix核對，尚未接入SDK/DSP。

- 2026-11-16 [source995第007輪逐clock DAC量測準備](../results/rx_context_combined_execution_preparation_007/SUMMARY.md)：同SDK/DSP top被動接入、reader保存literal12及五拒絕案通過；實際compile argv封存DSP與ready常數1已核對。新模型未執行；完整capture分析待正常9WAIT0／owned0。原006與所有FAILED不改，無板卡／RF／DCP。

- 2026-11-16 [007保存DAC全clock分析入口](../results/dac_clock_capture_analysis_preparation_007/SUMMARY.md)：只綁同007 input／kernel／source995，要求正常9WAIT0／owned0才讀取閉合RLE；實際拒絕live3／無終態，尚未執行完整checker。原session29638 verified wait回呼6899→7361，原kernel存活、fault／unknown0；未重啟模型，無板卡／RF／DCP。

- 2026-11-16 [007強化後續入口](../results/rx_context_combined_execution_preparation_007/CONTINUATION_007.md)：同parent9WAIT0＋獨立capture1WAIT0才准functional，再同批numeric004；數學bytes不變。三實際CLI拒絕live，repr彙整錯誤保留並核對原回覆。
- [RFDC DAC邊界稽核](../results/rfdc_dac_boundary_audit_001/SUMMARY.md)：既有P3匯出64 data bits同index／ready連線，valid net空保留未觀察；reference BD與PG269 v2.6不提升為P3版本或實板波形。核心不用TVALID的文件規則要求保留逐clock資料；無新DCP／板卡／RF。

- 2026-11-16 [保存P3 AGC→CFO及ADC低32-bit映射](../results/rx_agc_cfo_saved_mapping_audit_001/SUMMARY.md)：64對完整net set／兩端alias／跨lane唯一對應，m20/m21→AGC另64同index alias；補齊候選低32選取的routed接線證據，不提升為generic、完整BD/BOOT或啟用數值資格。原007仍live／OPEN prefix，無新DCP或模型。

- 2026-11-16 [FILTER已編譯來源的clock使用](../results/rx_frontend_clock_usage_audit_001/SUMMARY.md)：資料用s00_axis_aclk；m00等10個clock/reset ports僅宣告，P3空查詢保留，非實體clock資格。同root保存原007 OPEN44與owner terminal PASS；parent仍執行。
- 2026-11-16 [啟用AGC符號邊界預測與三案fixture](../results/rx_enabled_agc_gain_preparation_001/README.md)：signed12 clamp0x800→-2048來源預測；真AXI/divider診斷未編譯、未執行，無已確認動態根因。

- 2026-11-16 [啟用AGC診斷執行入口](../results/rx_enabled_agc_gain_preparation_001/EXECUTION_001.md)：430封存library seeds／1579pins，真AXI/divider/gain三案與被動握手版fixture002；5工具＋worker預期6真WAIT，未編譯／未模擬。實際check-admission因原007 live3與驗收未終態而拒絕；原007維持同session，保存callback進展與C-bound bank前綴。

- 2026-11-16 [同批逐clock DAC→ADC digital replay adapter](../results/dac_adc_replay_preparation_001/README.md)：新Host單元PASS：封存literal12edges／5rows、64basis及4拒絕；保留X/Z、valid0及model gaps，未重跑HDL。原007實際compile來源已綁，saved轉換入口因live3拒絕，尚未讀007成長trace或驗收完整前端。

- 2026-11-16 [完整前端LOW來源配置](../results/rx_full_frontend_replay_preparation_001/README.md)：BW1、AGC0x80000320、CFO1、filter1、SSB10447/30945；RX CP400與舊bare CP176/crop112分開。source契約，不是實際套用資格。
- 2026-11-16 [逐clock driver literal HDL單元入口](../results/rx_full_frontend_replay_preparation_001/DRIVER_UNIT_EXECUTION_001.md)：driver002＋原observer重捕要求12edge/5row/last69ps與原capture逐byte相同；5真WAIT待，實際admission因原007 live3拒絕，未編譯新HDL。

- 2026-11-16 [保存P3的SSB→router→FFT與receive gate](../results/rx_ssb_fft_boundary_audit_001/ROUTED_PATH_EXPLANATION_001.md)：兩段data各64精確net/alias，GPIO6→sync有證據；gate3/5、FFT valid1/2嚴格alias，其餘空/optimized查詢保留，不推斷斷線。原直接比較0/64的原因是中間有router，非RTL FAIL。
- 2026-11-16 [vendor route控制與marker整合契約](../results/rx_ssb_fft_boundary_audit_001/VENDOR_ROUTE_INTEGRATION_001.md)：SPLIT7.2x十個MI words、CTRL RMW、89 active source properties已綁，未執行；需實際vendor router與paired-valid新整合，不能以直連/static cut取代。SSB與FFT export皆改寫兩個I最低位，數值契約分開。

- 2026-11-16 [原007同批功能／全clock DAC／TX numeric驗收](../results/combined_chain_acceptance_007_001/ACCEPTANCE_001.json)：9原WAIT0＋capture1＋numeric1，source995不變／owned0；137原生與271 ASCII、1 grid分12包／97440B。13265318拍／247552 valid words逐值cycle exact，IFFT EVM4.7237e-5／其餘7stage exact；保留gap/XZ，非完整前端／RF。
- 2026-11-16 [隔離vendor router生成準備](../results/rx_vendor_router_generation_preparation_001/README.md)：89來源屬性、24 clock/reset角色與48dr part已綁；尚未啟動Vivado，需新root實際生成／驗證。

- 2026-11-16 [前端四項實際執行稽核](../results/rx_frontend_component_execution_audit_001/EXECUTION_AUDIT_001.json)：007 digital replay與driver literal重捕通過；原AGC低振幅啟用的signed clamp反號已實測，原FAILED及非零WAIT保留。vendor router生成完成／Vivado WAIT0，但wrapper介面驗證失敗，待保存產品重析；無DCP／板卡／RF。

- 2026-11-16 [AGC候選與vendor router元件驗收](../results/rx_frontend_component_acceptance_002/ACCEPTANCE_002.json)：AGC八案／1024列、6WAIT0；router003含384入／出、48W／38R、220握手、回壓／半包reset，4WAIT0。原AGC／生成介面／router001與002 FAILED均保留；source995／owned0，尚非GPIO enable／完整前端／RF。

- 2026-11-16 [同007完整ADC／PSS／router／CP400前端重播](../results/rx_full_frontend_integration_preparation_001/README.md)：三私有libraries完整compile／link；原001 time0 delay溢位、002 RF gap內router B timeout均FAILED保留。003僅有界BFM等待修正，source328真配置已完成，原CLI9762／actual kernel持續，未取得完整功能／數值／RF資格。

- 2026-11-16 [同full003觀察FFT輸入→選取匯出之數值方法](../results/rx_full_frontend_numeric_preparation_001/README.md)：5 literal與8拒絕Host單元PASS；實際FFT輸入含SSB量化、固定slice/fftshift/marker，EVM0.01事前門檻，不fit/crop。未觀察raw27bit core，沒有core bit-exact／FIFO exact宣稱；native NumPy2 engines另綁，原模型live1令sealer拒絕，未讀成長trace／未建分析root。

- 2026-11-17 [CP400／保存P3 config-RF clock-reset邊界](../results/cp400_sdk_boundary_audit_001/README.md)：四組三端完整net sets相等；FFT config100MHz／data RF與兩reset nets分離，只用保存匯出、DCP opens0。CP400與原Host/guard CP176不一致。 [Host隔離候選](../results/cp400_host_owner_preparation_001/README.md) 26項／49子案例PASS，CLI73263原exit0；保留25ms、readback、durable barrier及poison，無source改動。原full003仍live；新native config crossing／RTL guard未執行，非實板控制資格。

- 2026-11-17 [CP400 native config RTL／13情境準備](../results/cp400_native_config_preparation_001/README_FIXTURE_002.md)：原guard FSM／release保留，新增CP400參數、native reset retained observer及第二個實際vendor converter；45 guard／每converter42 named ports完整靜態核對。2 control/native clock alias基準＋11獨立停鐘fault壓力案例，ID12刻意中止seal不算完成；cold build共5真工具待執行。CLI admission實際拒絕owned1／原full003仍live，無PLAN／result root，source995不變；未compile／simulate／physical qualification。

- 2026-11-17 [CP400五層控制island／Host composition](../results/cp400_stack_integration_preparation_001/README.md)：CP_WORD與native clock/reset明確傳過五層，修正內嵌FFT config的RF clock/reset別名；AXIS data仍RF，原event bridge不改。所有RTL僅候選、未compile。重用原CP400 owner的configured controller通過12原合約＋10新案＝22項／8子案例，CLI17441原exit0；含late seal、journal failure、舊readback／fault、one-shot cancel與quiet不重寫，全部synthetic callbacks/socket。source995不變，原full003仍live，不授予SDK/AXI／RF資格。

- 2026-11-17 [同full003 payload／canonical decode準備](../results/rx_full_frontend_payload_preparation_001/README_DECODE_002.md)：保存007的24360 accepted TX words與凍結encoder jobs0/1完全一致，frame1/11及兩不同TB已核對。post-CRC identity方法14項Host測試PASS，但CRC flags均synthetic、實際CB/TB評估0。新入口僅讓MATLAB讀本輪觀察raw及public PHY/PTRS，再由Python做CRC後完整TB／同grid JPEG bytes核對，不按ordinal／近時配對、不冒用saved RF或synthetic UDP來源。CLI admission因原full003 live／numeric未完成而拒絕，無解碼PLAN／result root，source995不變。

- 2026-11-17 [LOW空拍／原packet_sync來源風險與新恢復入口](../results/rx_full_frontend_low_stream_audit_001/RESUME_GATE_002.md)：LOW ping-pong無連續valid，原packet空拍回鎖；3 filter／6 packet抽象states預測continuation／LAST不可達，compiled原版VDB001→003相同，尚非本輪動態故障觀測。FFT不使用輸入LAST，舊functional未獨立驗SSB slot；新增補充stream方法12 literal Host PASS，保留legacy15474 words而非crop2。原full003保持live，終態先驗2個SSB完整slots，才用numeric sealer003／payload sealer002；三入口實際拒絕live／缺stream收據，無新HDL／Matlab／CRC。

- 2026-11-17 [full004單一packet_sync lock-hold候選](../results/rx_full_frontend_lock_hold_preparation_001/README.md)：沿用全部13265318拍／時間／X-Z、AGC/CFO/FILTER/SSB PSS/router/FFT/control/reset及AXI持續clock；只替換既有qualified短slot候選，加被動lock／valid／slotCounter與完整15474-word slot驗收。5工具／590 closed library seeds／7345 pins僅準備，原003 PSS_EVENTS與CONTROL需同批逐byte不變。准入要求原003真終態且實際marker機會下first-word-only無LAST；若無PSS需先查偵測。CLI實際拒絕live／缺原輪與stream收據，004 watch為NOT_STARTED，source995不變。

- 2026-11-17 [full003模擬時間預算觀測](../results/rx_full_frontend_performance_audit_001/PERFORMANCE_AUDIT_001.json)：只讀已封存STATE與mtime；六小時估約529萬拍，第一筆valid DAC在838萬拍、估9.5小時，全源估15小時。屬Host預算不足的實測推估，尚非RTL或CRC失敗。原輪仍live、未改執行中plan／timeout、未停止重啟；CRC評估0、無新模型／DCP／板卡／RF。

- 2026-11-17 [Host模擬預算收尾與同前綴效能比較](../results/rx_full_frontend_runtime_preparation_001/ORIGINAL_CLOSURE_001.json)：原full003由既有runner SIGTERM、3真WAIT／owned0、未到有效DAC、CRC0，原FAILED保存且補充非RTL失敗分類；未flush的0B CONTROL為不可用證據。兩版本使用同100k拍／原時鐘／assertions與被動各級資料觀測。首次-O參數解析FAILED保存；本機help要求--O2/--O3，新roots002依序比較，尚無全源或CRC資格。

- 2026-11-17 [前綴compiler比較實際PASS](../results/rx_full_frontend_prefix_runtime_comparison_001/QA.json)：A/B各4真WAIT0＋比較1真WAIT0，100k RF／1388461 AXI／38控制與8輸出逐byte一致；typical406.753s、O3/off394.044s，僅Host觀測、無valid DAC或CRC資格。[full005原packet_sync reference](../results/rx_full_frontend_reference_preparation_005/PLAN_005.json)採optimized與事前24h預算，完整13M原clock／時間／X-Z、被動SSB lock/slot觀測；fixture／elab實際WAIT0，CLI11723／kernel2927855 live。原003未完成／004未啟動，source995不變，無DCP／板卡／RF。

- 2026-11-17 [CP400實際Host UDP／C-service觀察](../results/cp400_rpc_composition_preparation_001/README.md)：組合首輪真WAIT1／FAILED保存，正常READY0/1；5–12ms durable callbacks使原25ms在CP寫入前拒絕，2案嘗試／0目標注入／4未啟動。16交錯primitive中位atomic4.99ms／append2.27ms，非新sink資格。新獨立raw RPC取消判別3案真WAIT0：AXI2／ACKlost後CANCEL0；健康RPC retained-fault後CANCEL1但RF stop UNKNOWN。沒有重跑正常案或放寬deadline，source995／同full005保持，無新HDL／編譯／DCP／板卡RF。

- 2026-11-17 [有界不可覆寫收據／Host恢復與原25ms組合](../results/cp400_durable_pool_preparation_001/README.md)：空白檔名冷同步，實際record＋blob bytes於deadline內fdatasync；8項unit真WAIT0、4 worker exit31/32/33/0保存。新同UDP/C-service六案全執行、五fault達預期、46 canonical收據／view閉檔恢復核對。正常仍READY0/1，已CP400/bins/SEAL三寫、STATE讀逾時；同25ms視窗durable14.038ms／已完成IO10.113ms，無proof／release／RX bootstrap。原atomic FAILED保留，非power-loss／SDK／RF資格，source995／同full005 live不變。

- 2026-11-17 [原生C Host endpoint／CP400成本](../results/cp400_native_rpc_preparation_001/README.md)：Host compiler真WAIT0，同pinned handler的5 literal golden＋5 endpoint WAIT0；新6組合案＋6 endpoint WAIT0、5fault與50收據核對。相同17筆config prefix IO10.113ms→0.464ms；正常仍READY0/1，接受config proof後RX INFO1/16／mask1逾時，25ms內durable22.882ms。release改為明確proof-derived synthetic callback，非獨立data reset／guard；RF stop UNKNOWN。所有原FAILED／未完成結果保留，source995／同full005仍live，無HDL／DCP／板卡RF。

- 2026-11-17 [原收據同步profiling](../results/cp400_durable_profile_preparation_001/README.md)：50 callback以pin身份核對，fdatasync約84.6%；16個opaque Host byte影像分檔／arena各一sync、比值0.963未達門檻，無arena重寫、非RF四態。[journal當前proof綁定候選](../results/cp400_proof_binding_preparation_001/README.md)：實際舊ready/release/failure仍None的缺口已保存；新28callback＋6nativeHost真WAIT0，9journal（5非空／4正確None）精確綁當前proof，其餘方法AST不變。正常仍0/1，最新OPEN INFO0/mask0；只results候選，source995與full005保持，未改25ms／barriers／原plans，無HDL／DCP／板卡RF。

- 2026-11-17 [CP400明示兩階段啟動候選](../results/cp400_staged_startup_preparation_001/README.md)：原單次25ms結果保留；新API兩個各25ms／正常總50ms，同actor／sequence／lifetime、phase1保持reset、phase2重驗。36 callback真WAIT0；實際本機UDP/C正常僅一次，phase1成功，phase2 VERIFY與OPEN16/16完成但terminal journal晚8µs而拒絕，READY0/1。另5故障觀察完成，6endpoint真WAIT0、57收據恢復；擬定PASS／stale state_after READY不等於owner接受。原始收據不改，無重試，source995／full005保持，無HDL／DCP／板卡RF。

- 2026-11-17 [terminal接受狀態候選](../results/cp400_terminal_acceptance_preparation_001/README.md)：42 callback真WAIT0，只修_run的pending／最後檢查後accepted／FAILED state_after；未重跑native正常、不承接別candidate時限。[容量比較](../results/cp400_receipt_capacity_preparation_001/README.md)：57筆最大JSON5434B；16對128KiB/16KiB同record/blob、各一sync，耗時比1.202未達門檻，不採用縮槽。[MAC兩alias後續](../results/mac_boundary_alias_followup_001/README.md)：完整保存36430列、MAC332pins兩alias仍0hit；source鏈已追到，.gen50頂層ports未含內部訊號、RX parser hierarchy存在但boundary未選入，不猜替代pin。原P3不重開，995/full005保持，無HDL／板卡RF。

- 2026-11-17 [full005同批封閉後分析接續](../results/rx_full_frontend_postprocess_preparation_005/README.md)：將原003方法以string context重綁005，oracle／matcher bytes不變、三adapter正規化string後AST一致。26個closure/linkage units真WAIT0，實際live下parent／numeric／payload均拒絕且不讀成長trace。真終態完整EOF才能stream診斷；functional＋兩完整SSB slots PASS後才numeric，同批numeric PASS才public-only canonical decode／CRC／TB與JPEG身份。每次一stage，已用root／FAILED不重跑；003原未完成gate保持，實際numeric／CRC仍0。source995/full005保持，無新HDL／MATLAB／DCP／板卡RF。

- 2026-11-17 [data hold獨立讀回缺口與候選](../results/data_hold_readback_preparation_001/README.md)：檢查stack的release仍外部port，FCG1無release_sync[2]讀回；提出未實作於RTL／韌體的DHC1。25 Host protocol cases含16 partial位置＋3現有controller組合模型真WAIT0：ready proof不能覆蓋未釋放reset；ACK lost只保存snapshot／unconfirmed hold。另實際呼叫未改C policy64次，全部拒新offset，無backend bus。所有snapshot／寄存器仍models、無native正常新嘗試，舊／staged各0/1保持；source995/full005不改，無HDL／compile／DCP／板卡RF。

- 2026-11-17 [DHC明確opt-in的C policy候選](../results/dhc_rpc_profile_preparation_001/README.md)：GCC strict/UBSan compile與checks兩真WAIT0，13項通過；122880直接C policy calls，24576位置legacy精確同原版、opt-in僅新增31accesses。157 HRC／146 modeled register callbacks；ACK effect後status6/effects1，下一hold status8/effects0、backend0，無RF stop確認。原handler／HCT未切換、無新native正常init。[full005 idle事件成本](../results/rx_full005_event_runtime_audit_001/README.md)：25closed intervals，密集100k中位371.886s；原RLE時間逐checkpoint吻合，model-time比例非wall完成率，active DSP未量測，24h／原plan保持。分析001誤設首筆0，實際328；失敗與002修正保留，無HDL重跑。source995/full005不改，無DCP／板卡RF。

- 2026-11-17 [DHC快照核心／AXI-Lite leaf靜態候選](../results/dhc_snapshot_core_preparation_001/README.md)：原廠XPM request129／response512，RF實際輸入快照、ACK前不可變CTRL bank、logical CSR24 reads／7 writes。核心／leaf／十案例TB三次static parse/type/elaboration真WAIT0，候選零diagnostics，XPM兩警告逐run保留；十個動態案例執行0。未接CTRL router／真guard／獨立fencing／HCT／韌體；HRC poison後hold backend0與RF stop UNKNOWN保持。source995/full005同kernel保持，無新HDL simulation／Vivado／DCP／板卡RF。

- 2026-11-17 [DHC CTRL router／native guard003靜態候選](../results/dhc_fcg_router_preparation_001/README.md)：window1在CTRL分流FCG與DHC，50-port router靜態通過。實際HDL decoder常數求值與16384次固定C policy呼叫全offset相同；legacy7讀3寫／DHC24讀7寫。native guard改direct-preset／qualified warm flags，003明訂4bit FSM IDs，45ports／12值／CP400不變；正式static真WAIT為[0,0,1,0]，002零errors但各版29 signedness warnings導致資格失敗，003 candidate diagnostics0，baseline警告保留。preparation v1替換歧義失敗另存v2，未啟新static child。動態0、原十三案plan不授003資格，須新plan與cold-release停鐘案例；真guard／HCT／獨立fencing仍待接。source995/full005同kernel保持，無HDL simulation／Vivado／DCP／板卡RF。

- 2026-11-17 [HRC first-fault獨立hook候選](../results/hrc_first_fault_fence_preparation_001/README.md)：GCC strict／UBSan compile與十五項Host checks兩真WAIT0，166實際C HRC calls（新152／舊比較14）、118 register／20 independent fence callbacks均模型。ACK effect後reply loss保存raw64B，transaction87觸發獨立callback1；第88筆shared HOLD仍status8/effects0、backend0，RF stop UNKNOWN。先鎖first cause才呼叫callback，重入／失敗不重試，原wire/policy/init保留。HCT來源核對顯示legacy init會清新hook/profile，HRE與TX completion fault未傳hook；需明確constructor與跨層ownership。獨立GPIO／watchdog／bounded MMIO未接，C不能preempt掛住的backend／callback／停止CPU。source995/full005同kernel不改，無HDL／Vivado／DCP／板卡RF。

- 2026-11-17 [HCT explicit fenced owner與跨層first-fault](../results/hct_fenced_owner_preparation_001/README.md)：六個實際C units strict／UBSan compile與十八項Host checks兩真WAIT0，40 HCT／20 TX completion／10 direct HRC；1991 mailbox callbacks／17 targets／27 fence callbacks為模型。新constructor一次選DHC profile／HRC hook，沿用原HCT FSM、HRE/HRT與AXM/AXP；外層先保存canonical cause再local poison HRC，跨層driver只觸發一次，保持pending/no-replay。release reply loss保留C raw24 words；backend external fault不捏造HRE/HRC身份，callback重入不換第一原因。預設legacy wire與原binary一致；used AXM不採用／不reset。原source995未切換，獨立driver／watchdog／PS/PL emergency／實體25ms與RF stop未qualified。full005同kernel／plan／24h保持，無HDL／Vivado／DCP／板卡RF。

- 2026-11-17 [PS/PL sideband來源稽核、watchdog靜態與GPIO Host候選](../results/ps_pl_sideband_preparation_001/README.md)：BD／XCI／.gen XML／selector VHDL及本機gpiops3.10已追查；bits0–6既有使用、7–94只在來源未見消費者，實體分配0。現有PS fault依賴UDP edges，PFS1非stop command，clk_out3=614.4MHz／獨立clock未綁。watchdog static001參數inventory誤判由002嚴格完整比對修正，HDL未改、零診斷、一真WAIT0，原FAILED保留。GPIO adapter沿用原廠WritePin／headers／assert與byte-exact平台選擇body；平台值是編譯目標，非板卡身分。final fixture002四真WAIT0、11 Host checks／88個可見0→1、191 modeled reads／91 masked writes，處理重入／重綁拒絕與posted write loss，僅返回UNCONFIRMED、不retry。fixture001 PASS保留但初始pattern較弱。watchdog動態0、GPIO／bounded MMIO／HCT binding／PL emergency／RF_STOP未qualified；source995及full005同kernel／plan／24h不變，無HDL／Vivado／DCP／板卡RF。

- 2026-11-17 [Watchdog／DHC／native003實際vendor靜態接線](../results/watchdog_dhc_native_preparation_001/README.md)：68ports／109 named逐一semantic核對；2 actual clock converters／10 AXI-Lite channels／12 XPM handshake，候選0診斷、11原廠warnings與獨立元件baseline完全一致且未抑制。未armed只inhibit，真fault才emergency；DHC接actual bridge data_resetn/profile/config_faults，watchdog不重設configuration AXI。static001–004為SourceManager生命週期／output Assignment AST／net initializer查核腳本失敗，完整保留；同一HDL/vendor bytes之005通過，5真WAIT[1,1,1,1,0]。原VHDL slave仍明確external native boundary，動態0。新mixed-language gate保留原13 native＋10 watchdog及DHC assertions；PS arm／heartbeat owner與fresh monitor-lifetime readback未實作，GPIO／獨立clock／bounded MMIO／實體emergency／RF mute未qualified。source995及full005同kernel／plan／24h保持，無HDL模擬／Vivado／DCP／板卡RF。

- 2026-11-17 [WDS1 coherent monitor status與public decoder候選](../results/watchdog_status_preparation_001/README.md)：新增20words／80B獨立狀態協定，actual watchdog同instance之permit／emergency／armed／low_seen／age／HB count，nonce／tag／sequence／monitor counter及retained fault notice。33ports／44 named／128+640-bit兩實際XPM靜態核對，候選0診斷、2 vendor warnings同baseline；實際monitor formatter函式4筆constant格式逐byte吻合，3筆經public decoder且layout-only sentinel拒絕，均獨立synthetic vectors而非實際trajectory。18 Host checks／80 partial lengths通過，兩真WAIT0，GPIO／MMIO／ACK0。保留frozen bank與matching ACK語意，snapshot transport fault回接retained request設計；動態0。未配置logical CSR offsets／physical base，AXI leaf／opt-in HRC／PS arm heartbeat owner未實作，也未接native island；source995／full005同kernel／plan／24h不變，無HDL模擬／Vivado／DCP／板卡RF。

- 2026-11-17 [WDS1 logical AXI／native routing與explicit HRC-HCT](../results/wds1_axi_rpc_preparation_001/README.md)：新window1 map30R／6W、stage matching-tag ACK，三路router＋status＋native003，72ports／150 named／2實際CC／14 XPM靜態PASS，候選0診斷／11 vendor warnings同baseline。六個實際C strict／UBSan、原18方法AST不變＋6 WDS＝24 Host checks PASS；131072 C policy calls對RTL全4096 offsets與previous binary一致，legacy／DHC不變，新profile只能constructor啟用。82 HCT／61 TX completion／10 direct HRC實際C calls；5115 mailbox／55 target／31 fence均models，ACK effect lost-return保留C raw24 words、無retry。3真WAIT0；shared router不能繞過pending交易，fence仍須獨立。PS arm heartbeat owner／HDL動態／原VHDL／實體25ms／GPIO／clock／RF_STOP未qualified。source995／full005同kernel／plan／24h不變，無HDL模擬／Vivado／DCP／板卡RF。

- 2026-11-17 [WDS ready CSR v2／單一owner參考協定](../results/ps_watchdog_owner_preparation_001/README.md)：來源查核發現bound／no-bank不代表CDC idle；新候選公開actual bind／request／ACK ready，CSR升0x20014、raw bank仍0x10014，logical policy與C binary不變。2實際converter／14 XPM靜態PASS，0候選診斷、11 vendor warnings同baseline。Python reference owner24 tests／57案PASS，4725 actual C HCT calls；114 GPIO writes／52 independent driver calls及watchdog／clock均models。20個partial位置與完整late80B不ACK，ACK effect lost-return保留C raw24，first-fault先停heartbeat且driver一次。2真WAIT0；非PS firmware／真25ms／實體GPIO／RF_STOP資格。source995與full005同kernel／原24h不變，無新C編譯／HDL模擬／Vivado／DCP／板卡RF。

- 2026-11-17 [可攜C watchdog owner／AArch64目標物件](../results/ps_watchdog_c_owner_preparation_001/README.md)：原六C＋owner strict／UBSan，27 tests／60案，加C解碼與actual received關聯7 tests／51案，共34 tests／111案、7939 actual C HCT／TX completion、105 direct C fence callbacks；217 GPIO／105 driver及clock為models。首錯先停HB、20partial／late80B不ACK、ACK effect lost-return保留raw24；Host fsync後由C byte-compare並ACK前再核對。fixture002修正requested→received kind轉送，舊27 PASS保留範圍，C binary未重編。Vitis GCC11.2.0將原六C＋owner＋ABI probe交叉編譯Cortex-A53 REL成功，實際ELF／14symbols核對，僅memcmp／memcpy／memset待runtime。6真WAIT0；非BSP/event-loop link、firmware image、實體GPIO／25ms／RF_STOP資格。source995／full005同kernel／24h不變，無HDL／Vivado／DCP／板卡RF。

- 2026-11-17 [PS counter／GPIO／BSP binding候選](../results/ps_watchdog_bsp_binding_preparation_001/README.md)：查核實際FreeRTOS app、SD helper傳NULL bytes-written／不核f_write、XTime_GetTime在EL3可啟動counter等來源缺口；未操作SD或改舊app。新C counter直接MRS／ISB與overflow-safe換算，實際vendor GPIO masked write接arm／HB／獨立fault，原C owner不變。13 Host checks PASS：88映射／49換算／26 owner模型，1365 GPIO reads／439 writes／11922 counter reads／2444 CSR／88 store／24 poison／26 ACK均models，本輪actual HCT0，非durable或MMIO時限資格。首次cross缺BSP header FAILED保留，僅補既有歷史生成header後新root重試target，未重跑Host或改C；14單元AArch64 REL／19symbols／actual counter MRS/ISB核對，五runtime symbols待BSP link。8真WAIT[0,0,0,0,1,0,0,0]。source995／full005同kernel／24h不變；PS exchange／durable sink／event loop、原VHDL動態／實體clock／GPIO／RF_STOP未qualified，無HDL／Vivado／DCP／板卡RF。

- 2026-11-17 [實際FatFS raw record store／readback候選](../results/ps_watchdog_fatfs_store_preparation_001/README.md)：原C owner／BSP與未改xilffs4.6，17 checks／27案＋1模型scope gate PASS。FA_CREATE_NEW、exact35568B／sync／close／external acknowledgment／讀回／EOF／fresh stat；所有正常步驟同原deadline，無retry／overwrite／隱藏cleanup。實際RAM FAT volume滿時f_write FR_OK但2048B，拒publication／ACK；實際檔案變更、I/O／sync／close／read錯誤、late、reentry／operator stop均核對。terminal晚到未ACTIVE；late80B在C狀態，expired failure檔UNAVAILABLE。1949 disk reads／1902 writes／125 sync及media／CSR／GPIO／clock為models，SD0／本輪HCT0。目標16單元AArch64 REL／21symbols、model確認關閉／無f_mkfs，11runtime symbols待實綁；9真WAIT0。SD CTRL_SYNC僅成功返回、LP64 DWORD8與原32bit註解差異記錄，實體media／BSP ABI／25ms未qualified。source995／full005同kernel／24h不變，無HDL／Vivado／DCP／板卡RF。

- 2026-11-17 [PS本地／網路共用C actor與absolute HRC](../results/ps_control_actor_preparation_001/README.md)：local typed WDS直actual HRC→AXM，不造HRE／HRT completion；network原HCT／HRE／HRT共享HRC序號，pending須另外exact completion，錯completion不retry。新local absolute scope截實際backend deadline，開始到期前即拒backend；移除新增branch／fields／API可逐byte恢復原default，原24方法AST不變且131072 policy核對mismatch0。24回歸＋15 actor方法／22案＝39 checks驗收；7 local HRC／8 network HCT／5 completion、18 fence forwards，target13及AXM／clock／completion輸入為models。三method失敗保留：39/24准入、case目錄碰撞、session/transaction索引；binary不變，只補單一失敗case，24＋14 PASS不重跑。AArch64 REL18單元／32symbols、候選0診斷，FatFS物件重用、model確認關閉；9真WAIT[0,1,0,1,1,0,0,0,0]。HWO／BSP／FatFS僅target link，runtime join／FreeRTOS／實體MMIO／media／25ms未qualified。source995／full005同kernel／24h不變，無HDL／Vivado／DCP／板卡RF。

- 2026-11-17 [共同PS C runtime同counter整合](../results/ps_runtime_join_preparation_001/README.md)：actual HWO／shared actor／absolute HRC／HCT／AXM／BSP／FatFS接成新caller-owned runtime，17檢查／39案PASS；3181 local HRC／8 network HCT／8明確completion、35首錯fence，239898 mailbox模型IO逐筆原deadline核對。pending未准入不消耗ordinal／tag／HB，晚completion只釋放metadata；20種partial、ACK失回應raw20＋AXT24、同clock第20字到期僅收到19字、倒退prefix5、write／sync／read錯誤、disk內stop／重入／terminal晚均保留首錯。獨立FAT12抽13個35568B檔，5份ACK前raw與4份terminal pending核對；diskio／GPIO／counter／target／media／TX completion仍為models。AArch64 REL20單元／41symbols，重用18單元物件；實測常駐138432B／align64，Host138304B分開。vendor FIL／FATFS AArch64 align64、Host32；原xTaskCreate1024是StackType_t項數而非byte。Host夾具macro與target probe Host-size兩method FAILED保留，7真WAIT[1,0,0,0,1,0,0]，runtime C不改／PASS案不重跑。FreeRTOS／11實際runtime symbols／MMIO／media／25ms仍待綁；source995／full005同kernel／24h不變，無HDL／Vivado／DCP／板卡RF。

- 2026-11-17 [FreeRTOS單一控制任務候選](../results/ps_freertos_owner_task_preparation_001/README.md)：實際C task使用SDK10.4.6 headers／靜態task與兩個容量8值擁有queues，單owner接共同runtime。Host原19方法／24案＋STOP理由0新1／1＝選取20／25，兩binary身分分開、原案不重跑；002僅移除理由0代填錯誤碼，反向可byte-exact還原非零分支。2959 local HRC／8 network HCT／5 exact completion、223019 mailbox模型IO；健康租約下自動HB、idle原deadline、pending未准入、metadata-only晚completion、queue full／health replay／clock倒退／foreign task／ISR stop／部分bank保留首錯。未呼叫native為NOT_CALLED，ISR只交付事件；停HB於owner服務邊界，非搶占callback保證。AArch64 actual ARM_CA53 headers REL22／49symbols，owner176000B align64含32768B stack，Host175808B分開；.su僅候選frame，完整stack／實體待驗。actual kernel／scheduler／ISR未link或執行，7 RTOS API＋11 BSP／diskio／libc仍待綁；10真WAIT全0。source995／full005同kernel／24h不變，無新HDL／Vivado／DCP／板卡SD／RF。

- 2026-11-17 [實際FreeRTOS kernel與stack指標修正](../results/ps_freertos_kernel_preparation_001/README.md)：actual SDK10.4.6 tasks／queue／list綁7個RTOS APIs，AArch64 REL26／63symbols、typed owner176000B align64＋idle stack2048B／TCB136B，三者BSS178184B非總RAM。header-only FPU0不適用CA53 port，隔離新profile1；真kernel tasks.c缺省pointer32會截高位址，Target001三warning及unsafe物件保留。Host實際xTaskCreateStatic將高stack交capture-only port hook：old32實見截位，new uintptr完整保留；兩process各1task＋16筆160B queue值／full-empty-wrap，scheduler／ISR／context switch未執行。Target002 pointer8 static assert／ABI、vendor／candidate診斷0；owner PP逐byte相同／task ABI不變，原Host20/25不重跑。26真WAIT全0，舊PP重用。actual port／panic＋11 BSP／diskio／libc仍18 imports；GIC／TTC／EL／vectors／完整stack／callback／media／25ms未qualified，地址及driver版本不猜。full005首次active已有PSS／SSB prefix，完整slot／FFT／CRC未驗；只讀closed STATE／SYNC，source995／同kernel／24h不改。無新HDL／Vivado／DCP／板卡SD／RF。

- 2026-11-17 [full005封閉prefix因果與fresh006准入準備](../results/rx_full_frontend_prefix_causality_audit_001/SUMMARY.md)：核對source995 plan／actual kernel／original packet ce3313與compiled seed b6f901、checked copy／elaboration鏈及LOW applied條件。來源推導repack valid1後必0，原packet_sync遇空拍else lock=1；同run passive counter已見gap relock2、marker2僅2字／LAST0，與既有三節拍unit A/B相符，未重跑。封閉aborted prefix已1，凍結64-bit累積counter只有初始化0及兩處+1，13M拍不會wrap，原終端要求0已不可逆矛盾；run仍live不提前造terminal FAILED，保留全13265318拍EOF基準，未形成grid故CRC NOT_EVALUATED。fresh006非執行spec／fixture／analyzers／strict admission已備；實際live refusal核對，無PLAN006／root／新model。必須005真EOF、原來源重捕exact及獨立closed stream cause review才可seal；舊004與其full003 gate保留。006只用既有lock-hold，保留15474／15472差異未qualified、PSS／CONTROL exact與原完整門檻，不crop／fit／壓時間。source995／同kernel／24h不改；只讀closed STATE／SYNC，成長trace未讀／hash。無新HDL／Vivado／DCP／板卡SD／RF。

- 2026-11-17 [實際 ARM_CA53 port core／P3來源／GIC ABI](../results/ps_arm_port_core_preparation_001/README.md)：原真kernel REL26加未修改port C／ASM／vectors、同次generated GIC table與probe為REL31，6 port API與IRQ／context restore已定義。P3 XSA 57600c6b與舊HSI收據／MSS／HWH／headers同版SHA核對；GIC5.0／TTC3.16／EL3僅歷史來源，tick未選，不視作current BOOT或新候選map。首次缺task-return macro／vendor GNU asm嚴格C11失敗保留；新profile owned C11／vendor GNU11及明確unbound noreturn hook。第二次5 compiles＋link成功，checker錯讀GIC u32為UINTPTR失敗保留；新compiler offsetof證[3136,0,4,8,16,4,4]，review003重用封閉物件，port與舊Host PASS不重跑。12真WAIT含2方法FAILED、來源995／原full005同kernel／24h不變。owner body只移除3明列prototype後byte-exact，task／kernel ABI／pointer8／FPU1保留。27 imports包括真tick／GIC／IRQ／boot／例外／panic／media待綁；向量相對offset4096但最終alignment／stack含ASM context／25ms未驗。無scheduler／ISR／target執行、新HDL／Vivado／DCP／板卡SD／RF；RX numeric／CRC仍0。

- 2026-11-17 [真GIC REL35與第二instance整合阻礙](../results/ps_gic_shared_owner_preparation_001/README.md)：同版GIC5.0四份未改C逐SHA對SDK，原REL31加為35，6 GIC imports已綁、21待綁、port ABI不變。原main source為scheduler後task init_drivers→UDP→第二static Intc CFG；非現行BOOT證據。真vendor C＋Host IO/IAR/EOI模型與ASan／UBSan，4 cases／7 dispatch／538 IO確認handler保留但callback無條件被改；稀疏case tick enable1 target0，dense case enable0 target0／priority重設，DMA reconnect不恢復tick。單owner只register控制保留tick、same-ready-instance CFG零MMIO。TTC0 irq68僅來源刺激不分配timer；直接dispatch觀察callback不冒充可送達IRQ，未將callback當真tick唯一失效條件。首次exception shim漏xparameters編譯FAILED保留；fresh002修正後14真WAIT0，合計15含1方法FAIL，所有diagnostics空，舊Host PASS不重跑。shared-owner新入口adapter尚待實作／驗收；legacy第二CFG與standalone例外初始化不可直接混入。source995／full005原kernel／24h不變、closed STATE／SYNC only、CRC0；無新HDL／Vivado／DCP／板卡SD／RF。

- 2026-11-17 [共享GIC owner候選／Host26／REL36](../results/ps_gic_owner_adapter_preparation_001/README.md)：新真C不呼叫CFG／standalone例外初始化，只接受已running的指定owner及既有GIC／tick。value-own deadline與最多4 routes，所有ownership／disabled／target先核對，再逐步Connect／priority／Enable及tick tuple／route讀回；首錯sticky、ISR／foreign task只latch並延後owner cleanup、僅一次fence並保存實際回傳，不假稱物理fenced。Host重用5 closed真vendor objects，新26 cases／2 vendor IRQ dispatch／2587模型IO／ASan／UBSan通過，舊4 case不重跑。新profile僅加INCLUDE_xTaskGetSchedulerState，真tasks重編；15 closed target components重用、REL36／288B align8，原ABI sections及owner PP逐byte一致、pointer8／FPU1保留。9真WAIT0、診斷空。尚未接application／實體clock／quiescence／fence，21平台imports與timer ownership／EL／boot／panic／media／含ASM stack／25ms待綁，bind後才發布state且來源持續quiescent。source995／原full005 kernel／24h保留、closed only、fresh006未啟動、RX numeric／CRC0。無新HDL／Vivado／DCP／板卡SD／RF。

- 2026-11-17 [真vendor tick／IRQ／TTC REL42來源候選](../results/ps_tick_port_preparation_001/README.md)：原REL36加未改portZynqUltrascale／同次generated TTC3.16 C／config／probe，4 imports及真GIC／timer instance已綁，18待綁。新離線profile明列TTC0 ch0／device0／FF110000／100MHz／IRQ68／nominal1k，非current BOOT／external ownership／實測頻率；deadline counter不改。software timers／runtime stats0，weak unused timer depth依generator false=0，strong idle provider保留。Host真TTC8 cases／43模型IO驗lookup、stopped init、interval100000／prescale16、options/start/IRQ、active拒CFG且零寫入、invalid sentinel、status callback與stop；非ARM tick執行。首次harness const callback ABI錯誤FAILED保留，fresh002只改qualifier並重用4 closed vendor objects；合17真WAIT含1方法FAIL，原ABI sections／owner PP byte exact，舊Host26不重跑。vendor Setup active時會Stop／retry，尚未有guard；下一步須exclusive ownership／持續quiescence／stopped fresh gate拒絕active／UNKNOWN，不以單點snapshot當ownership。原full005／source995／24h與closed only保留，fresh006／RX numeric／CRC未執行；無新HDL／Vivado／DCP／板卡SD／RF。

- 2026-11-17 [外層port／tick／CFG guard Host29／REL43](../results/ps_tick_startup_guard_preparation_001/README.md)：真port在tick前先init GIC、prestart critical也碰GIC mask，故新bind須在task／queue建立前持有exclusive lease，getter只讀例外已核對。新C外層public xPortStartScheduler包真vendor alias，tick／CFG／assert分別以編譯期接點guard，SDK source未修改；actual kernel relocation及三個object邊界核對。CFG error直接nonreturn，不把失敗交回vendor Stop／retry。29 fresh Host images、真9個driver objects與byte-exact2174B setup body（aa410d66），CPU／RTOS／port prelude／restore／lease／fence為模型；1141 IO／39真WAIT0／ASan／UBSan，含active／UNKNOWN／adopted、lease變動、deadline／CFG error／race／post mismatch／unexpected return／assert／ISR。首因sticky與一次fence原回傳，unavailable為INT32_MIN不造成功；無reset後門或自動release。REL43／guard136B，原ABI／owner PP byte-exact；保留1 vendor unused return warning，19 imports含必填ISR-safe nonreturn fatal待綁，新app與實體ownership／clock／fence／boot／stack／25ms未驗。source995／full005原kernel／24h／closed only及fresh006／RX numeric／CRC門檻保留；無新HDL／Vivado／DCP／板卡SD／RF。

- 2026-11-17 [nonreturn fatal／typed fence Host18＋guard7／REL45](../results/ps_nonreturn_fatal_preparation_001/README.md)：真C＋A53 mask／CPU／WFE halt已綁5 hooks，14 platform imports待綁。64-bit首成功atomic claim不覆寫，詳細資料另release發布、unpublished維持unknown；file ptr不解參考，reason0／driver signed line保留，直接hot callgraph無OS／owner／HRC／FatFS／lib，observer memcpy在外。guard002只換typed fatal metadata，其餘flow reverse-byte exact；attempt0／實際return INT32_MIN／pending／legacy UNKNOWN／矛盾metadata明分，upstream fence不重做。Host18 fresh cases含真GIC／TTC NULL assert、重入callback留ATTEMPTING、第二fatal首因不變；另7新guard真fatal整合／214模型IO，舊完整Host方法不重跑。37真WAIT0／ASan／UBSan，target23 components與9 Host objects重用，REL45／state96B／claim56B，原ABI保留；反組譯halt無RET，ARM未執行。新app順序與實際emergency／lease／boot／exception／stack／media／25ms待驗，不以CPU halt或callback0宣稱PL/RF stopped。source995／full005原kernel／24h／closed only保留，fresh006與RX numeric／CRC未啟動；無新HDL／Vivado／DCP／板卡SD／RF。

- 2026-11-17 [真SDK exception分派／首claim暫存器capture Host20／REL49](../results/ps_exception_services_preparation_002/README.md)：同P3歷史BSP standalone8.0 vectors／registration與同版SDK byte exact，重用真FreeRTOS vectors。固定ID1／4的checked install要求CPU0 EL3／DAIF masked／無ISR-task-scheduler／fatal bound／fresh default slots，IRQ／FIQ保留，泛用SDK registration仍unchecked且runtime ownership未qualified。首claim winner才擷取48B raw CurrentEL／ESR／ELR／FAR／SPSR並release發布，非EL3只CurrentEL，read-mask非FAR／SError PC有效性；capture前或callback重入不覆寫首因、不重做fence。Host20 ASan／UBSan含真SDK C分派、wrong context／foreign handler-data／二次安裝／先錯／兩種重入／IRQ-FIQ保留與tamper observation；CPU／RTOS getters／halt／fence皆模型，ARM未執行。root001 header遮蔽編譯FAILED原位保留；root002 exact SDK overlay且重用已閉Host fatal，33真WAIT0，合計35／1失敗。A53 capture實際反組譯無MSR；REL49三imports已綁、餘11，原ABI與舊fatal flow保留；C最大frame160非完整stack資格。新app DAIF→fatal→exception→guard→task／queue順序、boot／VBAR／memory／真lease-clock-fence／media／25ms待綁，CPU halt非PL／RF stop。source995／full005原kernel24h／closed only，fresh006與RX numeric／CRC未啟動；無新HDL／Vivado／DCP／板卡SD／RF。

- 2026-11-17 [EL3 boot／CRT／early vectors binary82／REL53排版](../results/ps_boot_handoff_preparation_002/README.md)：真SDK初始table多為spin，runtime restore才切VBAR；原boot提早unmask SError／CRT skip-BSS缺口已查。新private entry遮罩DAIF、CPU0全affinity／EL3檢查、SP_EL3及phase0後進SDK；derived boot換early VBAR而RVBAR reset表保留，EL3不提早開SError；CRT拒絕原skip-BSS分支且clear完才phase1。16×128B early slots在phase1前只park、之後直入同fatal，不讀寫未初始化fatal state；phase RAM／DDR／stack仍須有效，非RAM-error安全或實體fence。18 entry＋64 phase-slot模型讀actual machine words／relocs，不執行SDK boot／MMU／cache／CRT loop／C；real assembly／link／disassembly與原ABI exact，runtime VBAR-before-ERET來源核對。REL53／14imports含真main／libc init-fini／exit缺口，非可部署ELF；historical DDR排版跨度398336B／64KiB startup stack僅預算，typed task／idle stack保持，非最終image／memory ownership／capacity資格。root001 inactive-Xen undefined且無reloc的artifact FAILED保持；002明確console0、CRT active text byte exact、3objects重用，5真WAIT0／合計17且1方法失敗。app／真lease-clock-fence／CRT-libc-media／loader-BOOT-memory／完整ASM stack／25ms待驗，PWRCTL0非cold身分、CPU halt非PL／RF stop。source995／full005原24h與fresh006／CRC門檻保持，無新HDL／Vivado／DCP／板卡SD／RF。

- 2026-11-17 [實際LP64 libc／CRT與scalar newlib Host37818／REL60](../results/ps_libc_crt_preparation_001/README.md)：真GCC查詢／archive bytes核對，4個libc members＋compiler crti／crtn及未改body的官方newlib4.1 generic memset，5 imports已綁、餘9。archive memset實際含v0/q0及DC ZVA，為維持FPU1不選入；scalar target無SIMD／ZVA／helper，linked body exact，memcmp／memcpy GPR、原ABI保持。Host37818／30781404bytes含342 guard-page、unaligned／signed fill／zero return／176000B最大值，ASan／UBSan；非ARM執行。真init／fini與52B compiler prologue-epilogue保留，當前三arrays0callbacks，PAC／future ctor／exit cleanup／pollingUART未授予physical或25ms。初期空archive parser metadata問題保留；binding001 fortified宏衝突compile FAILED保持，002只在libc定義編譯關閉wrapper、上游unused-parameter warnings保留。002 PASS限Host／identity，其laid REL再留heap-stack導致476160B不可作single-layout資格；003重用raw53／scalar／Host結果，只重連與新check，heap8192／stack69632各一次、current398336B。26真WAIT含1compilerFAIL，另記layout資格更正，舊PASS不重跑。真main／signed exit／bounded truthful logging／lease-clock-fence／diskio-media／loader-BOOT-DDR／完整ASM stack／25ms待綁，CPU halt非PL／RF stop。source995／full005原24h／closed only及fresh006／CRC門檻保持；無新HDL／Vivado／DCP／板卡SD／RF。

- 2026-11-17 [真main bootstrap／signed exit Host29／REL63](../results/ps_application_boot_preparation_001/README.md)：CPU0全affinity／EL3／phase1／DAIF與fresh kernel檢查後，fatal→exception→guard→真image bind兩queues→owner task→vTaskStartScheduler；400B mandatory platform config保持undefined，非假profile。第一clock sample建原absolute deadline≤25ms不刷新，未涵蓋之前boot／ctor／fatal-bind時間。Source8 reason1/2/3的exit/_exit/_Exit保留signed status於claim.line，含0／INTMIN／MAX、first claim及pending fence，不做atexit／cleanup／重試，CPU halt非實體停止。Host29使用真tasks/queue/list、byte-exact owner bind-start fragments與真image wrappers／SDK exception／GIC-TTC/setup C；2queues／2kernel tasks／2stackinit、19非FOREIGN critical在模型lease後、278模型IO，owner task與context restore未執行。錯profile/context、clock倒退／overflow、各階段deadline、partial queue／task fail、scheduler return、reentry與signed exit均通。原first method漏include compilerFAILED保留，002只補路徑且重用Host fatal；47真WAIT含1失敗，ASan／UBSan，舊PASS不重跑。Target63／餘8含平台profile／logging／media，原ABI／scalar-FPU1／單次heap8192-stack69632／extent398784B保持；C frame96非完整stack容量。真profile／lease-clock-fence、owner runtime／logging-media／loader-BOOT-DDR／完整ASM stack／25ms待驗。source995／full005原24h／closed only及fresh006／CRC完整門檻保持，無新HDL／Vivado／DCP／板卡SD／RF。

- 2026-11-17 [RTOS canary／strong fatal hooks](../results/ps_kernel_fault_preparation_001/README.md)：真tasks.c四canary字分別破壞＋健康switch，Host19／compiled入口54，32真WAIT0；三weak SDK fallback body替換、CPU0EL3／DAIF先mask／16KiB emergency entry，首因與signed exit／typed fence保持。此Host屬舊FatFS width，非新profile task-runtime或ARM執行。
- 2026-11-17 [明確FatFS32／完整local-state users重編REL66](../results/ps_fatfs_integer_preparation_001/README.md)：DWORD／FSIZE32、SDK LONG64保留，FatFS no-LONG-use admission；17 checks／39 Host RAM情境，獨立13份35568B raw、5份ACK前、3 ioctl output guards，ASan/UBSan。26新units與其餘40重用，舊embedded-state objects排除；target runtime138368／image175936、heap8192／原stack69632各一次、emergency16384。001 LONG衝突與002 SDK u32/u64 namespace compilerFAILED保留，003重用成功ff object，合計16真WAIT含2fail，最新13全0。未變ABI保持，餘7 imports，非firmware。來源audit綁9個function ranges：stock4.6 card-stable無界poll、同歷史P3 BSP sdps4.0 transfer最多要求5M次1µs sleep，CTRL_SYNC status-only及固定2010 RTC不合格；未接實體driver。新profile真kernel／task／image及平台／media／ARM／loader-BOOT-DDR／完整stack／25ms待驗，CPU halt非PL／RF停。source995、full005原24h／closed-only／fresh006與CRC完整門檻保持，無HDL／Vivado／DCP／板卡SD／RF。

- 2026-11-17 [新FatFS32真kernel prestart Host19](../results/ps_fatfs32_kernel_prestart_preparation_001/README.md)：bootstrap／typed image／byte-exact owner-prestart／fixture四units重新編譯，21 closed objects重用，舊state objects排除。25真WAIT全0、ASan/UBSan；19案語意與原profile完全一致、762模型IO，四canary字／健康switch／unsigned assert／signed exit／首因fence保持。新Host image175936B及app ABI與既有REL66 target exact，4份dependencies含DWORD32 profile；未重跑原profile或54入口模型。真owner task body／context restore／完整scheduler-runtime仍未執行，不能與另一路RAM runtime39合併成實機資格。媒體nested deadline／RTC-durability／platform lease-clock-fence／logging、ARM／BOOT-DDR／完整stack／25ms待驗。source995／full005原24h／closed-only／fresh006及完整CRC門檻保持，無新HDL／Vivado／DCP／板卡SD／RF。

- 2026-11-17 [full005真EOF／literal與stream獨立診斷](../results/rx_full_frontend_eof_postmortem_preparation_001/README.md)：原kernel16:40:31退出、14:35:07，3真WAIT0但model FAILED。bench未定寬905762327645被VRFC10-8884截signed32 -475771811，於905762329680ps先於FINAL_COUNTS／final SYNC Fatal；兩final artifacts保持UNAVAILABLE。獨立單邊緣真driver確認legacy比較0／64-bit比較1／相同完成時刻；無RX DUT／RF。原重捕61182290B／13265318拍／283895 spans與來源SHA exact，ADC row／lane／四態與247552 valid皆核對。閉合router2words／2markers／0LAST／slot0、SSB12列gap relock2／hold0、PSS2與CONTROL exact，原同步問題有獨立數位證據；不是RF唯一根因或CRC fail。分析首版把36328跨span邊界誤當總gap FAILED保存，002另計span內1、總36329，重用3個成功HDL步驟；5真WAIT含1fail。004／006 gate保持、006仍拒絕，原model不改PASS；另開fresh007規格引用完整closed證據，維持單一packet功能變更、bench64-bit診斷修正及完整source／control-PSS／slot／numeric／CRC門檻。source995／owned0，無DCP／板卡SD／RF。

- 2026-11-17 [fresh007完整來源packet lock-hold＋EOF observer修正](../results/rx_full_frontend_lock_hold_preparation_007/README.md)：新規格引用005原FAILED與獨立完整重捕／closed geometry診斷，舊004／006 gate不改、006仍未seal／run。唯一DUT變更為已隔離candidate60a692ee的valid空拍lock hold；控制thread逐byte相同，來源13265318拍／原time四態／ADC全部edges／AGC-CFO-SSB-router-FFT及reset-clock保持。bench時間／分母明確64-bit，真EOF counters先寫再assert，宣告先於使用；新增compile warning gate攔VRFC10-8884。590 closed library seeds私有copy，只重編packet／SSB wrapper及fixture；4 prelaunch真WAIT0，O3 elaboration後實際kernel已綁定，原24h／1e12ps預算不改，未發新RF。PSS／CONTROL必須與005 byte exact，仍需2個完整15474 source slots、FFT15472配置／同grid numeric再CRC；不是功能PASS或RF資格。監看僅closed STATE／SYNC，不讀hash成長trace或mutable libs。PS REL66／bounded media／platform／task／ARM／25ms仍待，source995／DCP0／無板卡SD／RF。

- 2026-11-17 [media原deadline guard／真SDK3 waits／REL67部分候選](../results/ps_media_deadline_preparation_001/README.md)：單一caller deadline／epoch／phase貫穿checked MMIO/sleep，範圍／對齊／drive／value及有限clock/IO budgets；不得刷新、回假成功、重試或cleanup。新增Source12／80B首因snapshot，pending flags1與returned flags3／真INTMIN分開，global首因成立後不做media IO，首因與fence不重覆；原fatal移除增量後byte exact、舊ABI／FatFS32／image175936／heap-stack保持。實際xilffs4.6 disk_status／disk_initialize與同歷史P3 BSP sdps4.0 transfer-done三body逐byte相同，僅MMIO/sleep shim；Host32／706模型IO及AArch64 proof編譯通過，SDK proof未連入REL67、raw-store未接、餘7仍未綁。case03 fixture原期待DEADLINE卻於999us拒睡1us為DELAY_WINDOW，FAILED/-6保留；002僅改分類／加preassert記錄，重用3objects＋3passed cases，45真WAIT含1fail／最新36全0。模型clock/IO／fence非物理時限／durability，80B sidecar未含完整nonce-lifetime-epoch；須補原raw-store身分、全SDK cache-DMA-SMC／RTC及真platform／task／ARM／25ms。source995／full007原24h／closed-only保持，未新增HDL／Vivado／DCP／板卡SD／RF。

- 2026-11-17 [實際raw-store／FatFS原期限與身分guard](../results/ps_raw_store_media_integration_preparation_001/README.md)：actual before/after與attestation沿原deadline、nonce／lifetime／file-token epoch；獨立Host48 runtime＋SDK32通過。RAM disk在實際FatFS內poll；10個media fatal分開API pending與actual returned，首因112B／view128B，保留不確定FIL與獨立fence模型。獨立FAT解析13檔逐token身分核對、5raw-before-ACK／4terminal-pending、1650windows／225922模型mailbox events。AArch6427單元重編、所有內嵌消費者重建，REL67／raw1024／runtime138368／image175936與單份heap-stack；SDK proof仍獨立，餘7未綁。保留4個真失敗：fixture重複assert status、錯owner_ready預期、SDK include選到Host替身、target兩ABI orphan sections重疊；新layout明確配置後僅relink。140真WAIT含4fail／最新Host35與target2全0，17產品Host objects與48runtime案例重用。boot前media bind、全SDK cache-DMA-SMC／RTC-durability／真platform-fence／task／ARM／25ms未驗；source995／full007原程序保持、無新HDL／Vivado／DCP／板卡SD／RF。

- 2026-11-17 [full007真正EOF後stream→numeric→同grid CRC方法](../results/rx_full_frontend_postprocess_preparation_007/README.md)：新_007_002入口先ownership再metadata，live/unknown零parent trace讀取；真WAIT／原actual kernel-leader終止／原plan-input-source995／driver EOF／最後CLOSED STATE-SYNC與完整RLE exact才可獨立stream，原functional FAILED亦保存geometry原因。每個stage封存前另核對closed kernel SHA、input archives、實際argv/cwd/process-root與原runner verification_error。stream獨立保留15474來源slot、四態／全部時間與ADC permutation、route、空拍lock及原PSS/CONTROL；FFT15472不crop/fit，functional＋stream PASS才同observed input/export numeric，之後才actual grid CRC/TB/payload/JPEG。凍結FFT oracle／payload matching逐byte相同，MATLAB不收expected TB；ordinal不充作TX身分。74基本＋12身分方法cases／4真WAIT0，前74不重跑；真closed005之2-word prefix及2gap relock仍FAILED。actual CLI execute-one於full007live拒絕，未來3roots/plans均未建，無新stream/numeric/CRC／HDL／Vivado／DCP／板卡RF。完整原full007／24h及PS Host80／REL67部分候選保持。

- 2026-11-17 [actual boot／private owner image media guard binding](../results/ps_boot_media_binding_preparation_001/README.md)：新bridge以實際raw-store原now/context、self／active／D/N/L/E/phase及必填platform admission綁guard，checked I/O原D與實際結果轉送；bind不讀clock／I/O／RTOS／平台callback，無成功fallback。真app fatal→exceptions→tick guard→media→queues→task→scheduler；544B config v2／144B明確media schema、view48B保留bind結果，舊400B早拒、mandatory platform仍undefined。Host33真kernel前置＋61actual C-runtime/FatFS分兩執行檔共94case通過；15media fatal／6bind拒絕，actual f_write內model read/write、-7／returned INTMIN／postreturn晚保留原身分，13獨立FAT檔／5raw-before-ACK／4terminal-pending、1831windows／236924mailbox events。AArch64四單元重編→REL68，其餘ABI／image175936／單份heap-stack保持、新ABI明確配置；110真WAIT全0。完整SDK diskio-SDPS／cache-DMA-SMC／card-mount-dir／RTC-durability／真platform lease-clock-fence／同次boot-owner-task／ARM／BOOT-DDR-stack／25ms待驗，仍餘7。source995／full007原24h保持，無新HDL／Vivado／DCP／板卡SD／RF。

- 2026-11-17 [完整SDPS／diskio＋actual FatFS-owner暖機模型](../results/ps_full_diskio_preparation_001/README.md)：六個歷史SDPS4.0 C＋stock xilffs4.6 diskio本體保留，七prologues及public drive/count/buffer/LBA/SDSC/ioctl gates先於危險存取；MMIO/sleep/cache與新memory/RTC/sync沿原D/N/L/E，無固定時間或status-only sync成功。EL3／XCLOCKING-off分支，SMC/Versal未涵蓋。Host47真SDK polled/ADMA／64KiB／failure/late/reentry通過；另7個actual owner→raw-store→FatFS→完整SDK暖機模型通過，2379SD命令／11895memory／6238cache callbacks，13獨立FAT檔／5raw-before-ACK／4terminal-pending。共享counter為模型1us/64samples，非物理25ms。AArch64 REL75、其餘ABI／544B boot／單份heap-stack保持，餘5為boot config及memory/cache/RTC/sync providers未綁。85真WAIT含5fail，另runner檔名碰撞1／metadata newline checker1全部保留，已過SDK47／物件／blank image重用，未補造runner原整體receipt。cold reset只證25099us DELAY_WINDOW／1reset write，非cold init PASS。沙箱PID namespace切換後以host唯讀確認原kernel3277250仍live，未重啟；source995／原24h／86方法後處理gates保持。冷卡／mount-dir／實體providers／同次boot-owner-task／ARM-BOOT-DDR-stack／25ms待驗；無新HDL／Vivado／DCP／板卡SD／RF。

- 2026-11-17 [冷卡SDK／FatFS／owner Host34](../results/ps_cold_card_preparation_001/README.md)：SDK冷卡26＋actual owner cold join7／額度停止1，無warm seed；SDHC/SDSC、ADMA32/64、default19/25MHz／1-4bit及mount-dir/create-new/sync/remount模型通過，2獨立2048B檔；owner13個35568B檔保留5raw-before-ACK／4terminal-pending。原64samples/us模型在elapsed1061us耗盡65536，CLOCK_BUDGET／原deadline1025000／observed1001061，reset1／card command0／ACK-GPIO0；另4samples/us同counter模型完整通過，額度及原期限未變，非物理25ms。44真WAIT含2方法fail保存：POSIX forced-header順序/signed mask編譯、constructor owner_ready期待修正，SDK/guard/owner/FatFS物件不變。REL75與餘5providers保持；HS/UHS/eMMC/recovery／實體counter及memory-cache-RTC-sync／同次boot-owner-task／ARM-BOOT-DDR-stack／lease-clock-fence／25ms未驗。source995／原full007-24h保持，無新HDL/Vivado/DCP/板卡SD/RF。

- 2026-11-17 [實際memory/cache provider＋cold owner Host34／REL78](../results/ps_memory_cache_platform_preparation_001/README.md)：immutable ownership宣告／CPU0-EL3／N-L與第一錯誤／32bit-64KiB／完整64B cache-line footprint；無預設位址或成功stub。Host25＋actual cold owner7／錯pool-EL1拒絕2，13獨立raw檔保留5raw-before-ACK／4terminal-pending；Host linker wrap只記錄並forward actual provider，SDK cache指令仍模型。原BSP cache C＋CurrentEL實際編譯，反組譯CIVAC／DSB／DAIF／64B；REL78原ABI與單份heap-stack保持，餘boot config／RTC／sync三symbols。48真WAIT含1vendor GNU asm profile compile fail保存，strict provider已過物件重用；另runner生成syntax預檢1在target子程序前拒絕。actual ownership MMU-DDR pools／BOOT prestart bind尚未接入，counter64sample的1061us耗65536證據保留，物理ARM-cache-DMA／lease-clock-fence／同次boot-owner-task／25ms仍待驗；不以symbol下降宣稱平台合格。Source995／原full007-24h／EOF後15474-15472 numeric-CRC gate保持，無新HDL/Vivado/DCP/板卡SD/RF。

- 2026-11-17 [唯讀RTC＋原SDK getter／Host44／REL81](../results/ps_rtc_provider_preparation_001/README.md)：1371B selected getter body exact、3白名單reads、原D/N/L/E及subread pending/returned/INTMIN；epoch明定Unix1970或SDK2000-day1，Gregorian／1980-2107／2秒量化、禁止固定日期／auto-init／setter／calibration。Host35含14日期向量／82register reads／22返回timestamp，獨立UTC oracle；cold owner7＋zero/read-error拒絕2，13個35568B檔mtime及5raw-before-ACK／4terminal-pending獨立核對。拒絕在首INTENT FILE_OPEN／epoch1，file_may_be_open保留、ACK-GPIO0，不cleanup/retry。58真WAIT全0。AArch64新增3單元至REL81，actual read-only load反組譯、原ABI／單份heap-stack保持，餘boot config／SD sync；實際RTC instance/epoch-UTC校準／MMU-DDR pools／BOOT prestart／ARM-task／lease-clock-fence／25ms未驗。Callback內不遞迴checked MMIO，sync仍須獨立完成證據，非status-only。4samples/us及1us/RTC read僅模型，64sample耗額度與CP400晚8us FAILED保留。Source995／原full007-24h與EOF後15474-15472 gates保持，無新HDL/Vivado/DCP/板卡SD/RTC/RF。

- 2026-11-18 [SD sync／Host52／REL82](../results/ps_sd_sync_preparation_001/README.md)：private cold-init/data ledger＋原D/N/L/E/phase＋checked active copy op41；native CMD13/R1=0x0d1a、DAT0／controller／DSB與一次性純收據，callback內無MMIO。原stock CTRL_SYNC先disk_status，拔卡10ms等待會先耗guard額度，改由公開sync邊界直接受檢查；vendor與六SDK bodies不改。Host41＋cold owner11，13檔mtime／5raw-before-ACK／4terminal-pending；首INTENT FILE_SYNC/E1的R1錯誤及MMIO-7均保持file_may_be_open與ACK-GPIO0。117真WAIT，3編譯＋5分析失敗與41舊邊界案例保留；分析修正不重跑C。REL82僅餘boot config匯入，原ABI僅media版本3→4／新sync ABI，heap-stack不變。actual platform map／RTC epoch／prestart／ARM／cache flush耐久性／lease-clock-fence／25ms仍未驗。source995／原full007-24h與EOF後15474-15472 gates不變，無新HDL/Vivado/DCP/板卡SD/RTC/RF。

- 2026-11-18 [BOOT memory-RTC prestart／Host45／REL82](../results/ps_boot_platform_binding_preparation_001/README.md)：第一個callback前凍結整份設定，fatal→exception→guard→memory→RTC→media→真kernel queues-task；同一init deadline，0/1/3與actual INTMIN／返回值分離，成功但晚回仍停止。外層app ABI3／config864B／view64B，memory224B@544／RTC96B@768；舊544/400／未對齊／身分錯誤先拒絕。45案例含5個實際provider後續probe與獨立UTC calendar，重入pending／rebind拒絕／caller改寫／25000us邊界；binders本身無RTC-media-cache I/O。55真WAIT，1次Host include順序編譯失敗保留並以新root修正，app-entry物件沿用。AArch64替換2單元、總數仍82，其他ABI／heap-stack逐byte或尺寸保持，實際boot config仍唯一匯入。Host architecture restore／pool-RTC宣告不代表實體；同次owner task body-runtime尚未串接，MMU-DDR／epoch-UTC／ARM／cache flush-fence／25ms未驗。SD sync Host52／source995／原full007-24h與EOF gates保留；無新HDL/Vivado/DCP/板卡SD/RTC/RF。

- 2026-11-18 [統一BOOT64 ABI／cold owner11](../results/ps_unified_host_abi_preparation_001/README.md)：實際SDK ff.h對__aarch64__選FATFS.win／FIL.buf64B對齊，原Host32 runtime138272／store992不能與BOOT image175936／runtime138368混用。同probe經真AArch64與native64／32編譯，42Q資料含sizeof／align／offset逐byte匹配64版，32版與原stdout對上。重編15實際runtime單元＋FatFS，完整owner C亦編譯，native成功20／target資料probe1；11受影響cold案例通過，13檔mtime／5raw-before-ACK／4terminal-pending維持。35真WAIT含1次全域SDK u64型別注入與transport函式衝突，修正只注入fixture、舊root保留及7物件沿用。真link使用fresh fatfs64，舊parent fatfs_object明定未連結；可用29元件／完整owner物件身分保存。來源與SDK不改、REL82不變；未執行同次BOOT-owner-task scheduler，guard與counter需同時源／原deadline，實際config／MMU-DDR／RTC epoch／ARM／SD耐久性／fence／25ms仍未驗。source995／原full007-24h與EOF gates不變；無新HDL/Vivado/DCP/板卡SD/RTC/RF。

- 2026-11-18 [同次BOOT真owner／Host5＋context3](../results/ps_same_boot_owner_host_preparation_001/README.md)：實際app-private image-kernel task/queue/list/scheduler C-full owner-runtime-FatFS64-完整SDPS及providers在同一程序執行；ucontext/ASan fibers與1MiB Host執行stack／idle-boundary tick均明示模型。真TCB優先序／timeout／ISR API／self-delete後不再執行通過，內部idle handle未觀察時保留未知。READY／health／STOP77/0／錯序health3案例，再PREPARE及25ms full PREPARE-ACTIVATE-Host合成HRE/HRC-pending拒絕-模型TX completion-STOP2案例；兩RAM批次10檔35568B與UTC mtime獨立核對，4raw-before-ACK／3terminal。BOOT及counter共用1000000模型時間，原init1025000與各D/N/L/E/token保持；pending不消耗ordinal/transaction/I-O或取代原network D。32真WAIT含5失敗保留；20ms ACTIVATE原期限失敗及一次forensic SIGABRT保留，另25ms原定上限新請求通過，不叫程式根因修復。改選target-ABI1024/64 bridge，排除舊清單992/32較弱zero-check。實際ARM/IRQ工作期/idle cleanup/目標32KiB stack/MMU-RTC/SD耐久性/fence/25ms未驗，控制及completion僅Host模型。Source995／REL82／原full007-24h及EOF gates不變；無新HDL/Vivado/DCP/板卡SD/RTC/RF。

- 2026-11-18 [同次BOOT真owner故障Host12](../results/ps_same_boot_owner_fault_preparation_001/README.md)：同一app/private image/kernel/full owner/runtime/FatFS64/完整SDPS及providers C，新增health回呼拒絕、output full、input full競爭STOP、真FromISR API與模型ISR退出後切換、RAW write/SD CMD13 R1/RTC fatal、late/wrong/unobserved TX、expired health與closed-file attestation拒絕。9 stopped案例真self-delete，停止後三筆提交拒絕且snapshot/device probe逐byte不變；3 fatal未返回FatFS API、沒有owner stopped witness，保留file_may_be_open1。112B typed media獨立解析D/N/L/E/phase/returned actual -7/-10/-5，nonce11/lifetime123/epoch2與實際window相符，不做清理重試或宣稱關檔／實體fence。input-full第一原因未被STOP覆蓋，output-full不虛構未發佈結果，late TX只處理metadata release。22真WAIT含2次mask次數測試器assert失敗；BOOT/guard/fatal各mask一次之實際source及診斷已核對，舊失敗保留，4個先通過案例沿用。4次native編譯／target0；995與REL82、原full007-24h不變。工作期IRQ/tick/ARM-stack/真config/MMU/RTC epoch/SD耐久性/fence/25ms與完整Live video/連續RX/相干fan RD/13sensing未驗；沒有新HDL/Vivado/DCP/板卡SD-RTC/RF。

- 2026-11-18 [SDK工作期真kernel tick／Host3](../results/ps_working_irq_preparation_001/README.md)：同次BOOT/private image/真FreeRTOS/full owner/runtime/FatFS64/完整SDPS及providers C，高優先序probe等真空queue2tick timeout。模型timer edge推進counter，實際SDK callback內以模型ISR nesting呼叫真xTaskIncrementTick，再由真kernel選TCB；unmasked冷卡constructor、RAW write兩層critical只留一個pending masked edge，以及scheduler suspend/resume真pending-tick處理通過。probe均在原SDK callback返回前執行並真self-delete，owner接續完成PREPARE/ACTIVATE/Host合成HRE-HRC/模型TX completion/STOP；原init1025000與operation-health D/N/L/E不變。21個35568B檔案、UTC mtime/token/ordinal/deadline獨立解析，9raw-before-ACK/6terminal pending。8真WAIT全0，3 native編譯/target0；新context取代原idle-only物件，boot64 ABI同target。完整target IRQ assembly/GIC dispatch/TTC ack/mask-yield路徑未執行，fixture的FreeRTOS_Tick_Handler仍空stub；Host模型不授予ARM-stack/實體latency/coalescing/25ms資格。fault12的9 stopped/3 fatal及不確定檔案、20ms/64samples-us/CP400late失敗保留。995/REL82/原full007-24h不變，完整Live video/連續RX/相干fan RD/13sensing未完成；無新HDL/Vivado/DCP/板卡SD-RTC/RF。

- 2026-11-18 [實際BSP IRQ C／ISR fence缺口](../results/ps_bsp_irq_path_preparation_001/README.md)：真port.c tick、portZynqUltrascale TTC-clear／byte-exact vApplicationIRQHandler與owner在Host架構模型執行；原portASM路徑IAR→vApp→EOI→outermost yield，非standalone XScuGic_InterruptHandler。3正常完整流程21檔／9raw-before-ACK／6terminal核對；兩負向RPR／DAIF保留typed first fatal、TTC未清／tick0／EOI0。80B fatal獨立解析原deadline1025000與upstream_attempt0／actualINT32_MIN，guard因ISR nesting不fence，fatal因upstream標記也無emergency後援；安全fence門檻未過，修正尚未實作。17真WAIT含3失敗保留：Host巨集編譯、fatal ISR收尾、測試器錯估fence政策；5 native編譯／target0，3正常案例沿用。新Host fatal收尾明示abandon原nesting1，不假裝正常owner stop或EOI。995／REL82／原full007-24h不變，無新HDL/Vivado/DCP/板卡/RF。
- 2026-11-18 [full007封閉metadata零abort反證](../results/ps_bsp_irq_path_preparation_001/RX_EARLY_GATE_CONTRADICTION_002.json)：原kernel live；closed8700000／DAC247552／PSS triggers2／SSB29391／markers2／LAST0／slot0／aborted prefix1／gap relocks0。已封存observer只初始化abort一次、之後兩處僅遞增，原零abort gate已矛盾；run仍非terminal，根因UNKNOWN，最終EOF／COUNTS／stream／numeric／CRC未完成。未讀growing trace/library，不改15474 gate／FFT15472或crop-fit取PASS，不停止／重跑原run。metadata auditor001的regex誤含比較==，原草稿保留，修正版002只比對assignment。

- 2026-11-18 [fatal007一次性ISR後援候選](../results/ps_isr_fallback_preparation_001/README.md)：明確無上游或typed attempt0/actualINT32_MIN才至多一次configured ISR-safe emergency；returned/legacy-unknown/metadata不一致不重試。原56B claim與upstream收據保留，新48B view分存flags0/1/3及signed actual；returnedINT32_MIN與pending分開，callback重入不double fence或改first cause。Host9獨立＋同次BOOT4（nested-critical完整控制7檔，RPR/DAIF後援，callback重入）通過；原同次BSP/kernel/owner/runtime/FatFS/SDPS C及模型架構／裝置／control-completion。AArch64沿原Cortex-A53/general-regs/no-outline編譯，舊ABI exact、LL-SC無新atomic runtime helper，最大local static frame96B非總stack資格。fresh partial82只替換一C unit，所有舊ABI/global符號與heap8192/stack69632/non-overlap核對；唯一undefined仍真psapp_platform_boot_config_001。26真WAIT含1分析失敗保留：新ABI orphan放0導致重疊，新linker明確安排aligned72B section及ASSERT後fresh root重連通過；3native/1target編譯，原REL82/fatal006/失敗版面不覆寫。候選只修呼叫政策，實際fence尚未證；Host callback返回-77或重入pending不等於成功。source995凍結、未提升正式source tree／部署；ARM/IRQ/25ms/真config/MMU/RTC/SD耐久性/MAC未驗。原full007/24h與slot1/abort1門檻反證保留，完整Live video/連續RX/相干fan RD/13sensing未完成；無新HDL/Vivado/DCP/板卡/RF。

- 2026-11-18 [active-heartbeat owner／ISR／media](../results/ps_active_fence_preparation_001/README.md)：新增5個Host案例，fatal007原13＋5＝18，既有AArch64 partial82不重建、身份不變。實際FreeRTOS owner idle/TIMER_HB→runtime/HWO→FatFS/SDPS與BSP IRQ C，Host model counter到期前2ms健康更新、再queued HEALTH喚醒；非直接呼叫heartbeat或注入假timer事件。RAW write/sync/read三IRQ含後援重入、media backend-7共4故障通過；entry→halt138368B runtime與128B純裝置probe exact，正常ACK3／HB2不前進，不偽造軟體HB disabled或stopped。IRQ injection→halt exact；media原guard回傳後只counter reads+1，時間樣本合法相等，其他bytes不變。無故障對照真自動HB在原deadline前完成10檔／4ACK，再明確STOP與kernel self-delete。共43份已發布檔案實例獨立FAT解析，case7 token9零長度目錄未採用；callback returned-77或重入pending均非實體成功。25真WAIT含5失敗保留（本輪21／4）；NETWORK觸發誤設、sub-tick排程、media比較邊界、equal-counter、control未用變數均另root，已通過案例重用。能力稽核指出普通GPIO狀態／外部pointer／void write／UDP-clock-dependent PS cause不足以證獨立ISR-safe物理fence；真config／MAC／MMU／RTC／SD耐久性／ARM／25ms未驗。995凍結，無新target／HDL／Vivado／DCP／板卡／RF；full007原kernel/24h仍live、slot1/abort1門檻反證保留，完整Live video／連續RX／相干fan RD／13 sensing未完成。

- 2026-11-18 [獨立emergency GPIO provider002](../results/ps_emergency_gpio_preparation_001/README.md)：private96B value-owned metadata與原子first-claim，pure bind無MMIO／clock／OS，專用active-high pin與正常owner三pin分開；不假定fixture EMIO10／lease77／identity1,2,3是實板接點。request不讀owner／clock／HRC／FatFS／GPIO instance，只做預算address/mask的一次SDK primitive。001 Host25及target通過後，反組譯見request memcpy，002改逐欄volatile保存、重用未變unit/controller物件再驗25案例。原SDK WritePin12個bank/halfword邊界、invalid metadata/context/unbound/claim、caller修改／重入／24threads單次write共unit20；真同BOOT heartbeat RAW write/sync/read三IRQ、media backend-7、正常自動HB/STOP共5通過。返回只記-513 WRITE_RETURNED_UNCONFIRMED；primitive內fatal重入保留flags1/pending，第一cause／原期限與entry後正常I/O不前進。43發布檔案實例獨立FAT解析，零長度未發布token另列。兩版各25次不是50個現版獨立案例，原fatal007 Host18不同callback配置亦不混算。AArch64 general-regs／LL-SC／ABI exact；002 request無函式呼叫，bind/observe仍用memcpy/memset，max local frame48B非總stack。新partial83保留原63物件再加provider，共64 actual／83 logical，舊ABI/global exports／heap8192/stack69632／非重疊通過，新88B ABI明確配置；唯一undefined仍真platform boot-config factory，未提供或要求真factory選用provider。全71真WAIT0失敗、5native/2target編譯；原partial82及001皆保留。metadata數量標籤另以ACCEPTANCE_002更正、不覆寫原收據。真方向／lease／GPIO→PL route／lost-clock stop／bus/PL/RF／ARM／25ms未驗；LL/SC lock-free非時間上界，MMIO可停滯。source995凍結，無新HDL/Vivado/DCP/板卡/RF；full007原kernel/24h與slot1/abort1門檻反證保留，完整系統未完成。

- 2026-11-18 [PL緊急停止候選與P3接點](../results/ps_pl_emergency_route_preparation_001/README.md)。保存P3的PS block及instance共190個EMIO rows，bits0–6有net，7–94空白，含fixture bit10。DAC64 data bits逐位對到upsampler，READY／MTS clock／dac_domain reset有證據，VALID net未觀察，舊TX reset觀察到fragmenter側。隔離候選保留專用GPIO sticky事件並直達RF／UDP reset release，IRQ走PS同步，保留原PFS1資料。原XPM靜態0錯誤，兩條診斷與基準一致。XSim6通過停鐘短pulse、cold pulse、owner fault、heartbeat timeout及legacy fault/reset快照。首次展開缺glbl失敗收據保留，新root重用編譯物件並補原廠glbl。7真WAIT／1失敗，1次隔離仿真。實板接點／DAC排空／類比停止與25ms待驗。995及原full007程序身分一致，原abort1門檻反證保留。

- 2026-11-18 [Context緊急停止整合](../results/ps_context_emergency_preparation_001/README.md)。沿原Context MAC/VHDL/SM/CSR；header揀整包，RF需要第一heartbeat登錄並各域同步。前2RF封包排掉，原MAC控制HRE12 beats通過；第3包64B獨立payload入場，原TUSER實測Z，公開TUSER=0。已握手2×64bit，背壓時第三筆穩定。停UDP/RF/monitor脈衝，立即fence，PS先見IRQ，UDP復鐘PFS1 word13精確0x10000，raw0，隔離其他0x5578狀態，保留舊bank及原計數。後續0握手／完成。整合1＋相容6通過。24真WAIT／4模型失敗收據保留，實際6隔離仿真，底層封存library重用。active FFT、RFDC排空、實體GPIO/PL/DAC停止與25ms待驗；full007同一kernel仍live、abort1門檻反證保留。

- 2026-11-18 [Context active FFT 緊急停止](../results/ps_context_fft_emergency_preparation_001/README.md)。Context停鐘停止已涵蓋原MAC與active FFT。首grid完整輸出12180字／12 RXM1／12 MAC TERM；第2 grid已選129字時停止，PS先收到IRQ；復鐘PFS1保留12 enqueued／12 completed、cause bit16，持續送入無新增握手、context或完成。 5個獨立結果／19次真WAIT，歷史失敗收據保留。full007原kernel仍live，10500000拍、abort1。真板、RFDC與類比待驗。

- 2026-11-18 [BW_LOW DAC 停鐘及 READY 驗證](../results/tx_dac_emergency_preparation_001/README.md)。原MAC＋active FFT停鐘停止通過，PFS1保留12完成。TX原BW_LOW FIR遇READY低8拍仍前進；數位候選在READY缺口、停鐘GPIO及TX soft-reset均封閉，後兩案各有38原FIR殘留但新增握手0。 2個獨立結果／8次真WAIT，兩版回歸皆通過。full007原kernel仍live，10700000拍、abort1。真板、RFDC與類比待驗。

- 2026-11-18 [完整 TX owner 最後 DAC 字前停止](../results/tx_owner_dac_stop_preparation_001/README.md)。原MAC＋active FFT停止保留12完成；BW_LOW DAC缺READY及停鐘隔離通過。完整TX owner＋OFDM＋FIR在247551／247552握手時停，故障前TCC1完成1，復鐘只記grid2中止，Host拒舊epoch，0新增入場／DAC握手／完成。 4個獨立結果／12次真WAIT，先前測試台失敗收據保留。full007原kernel仍live，11000000拍、abort1。真板、RFDC與類比待驗。

- 2026-11-18 [Data-aided CFR 與合成RD](../results/data_aided_cfr_preparation_001/README.md)。995 TX numeric保留；封存TX frame1/11逐字核對，canonical data21867／DMRS580／PTRS905。合成CFR無雜訊NRMSE0.050%，固定symbol兩窗RD峰bin7／124.095Hz，混合symbol非等間隔拒絕。 MATLAB只啟動1次，原程序群收尾後續使用其已完成輸出。實體coherence／OTA與共用TX/RX故障待驗，joint原程序已記。

- 2026-11-18 [TX/RX共同停鐘故障](../results/siso_joint_stop_preparation_001/README.md)。單一GPIO停鐘同時隔離TX／RX。TX 138725字exact、完成1，DAC先復鐘TCC1只中止grid2；RX第2 grid已選129字，第1 grid的PFS1保留12完成，0新增資料握手或完成。 四個原工具WAIT0，TCC1及PFS1逐字驗證，Host拒舊epoch。原full007仍live；實板與RF未驗。

- 2026-11-18 [SSB完整長度與連續marker逐拍驗收](../results/rx_ssb_back_to_back_preparation_001/README.md)。封存full007已拆出首SSB15472字＋次15474字，RF reset不變／gap relock0。原lock-hold／BRAM三案：PSS123776／+8／+16拍得首段15472／15473／15474，LAST1／1／2，逐拍驗新marker優先。 005原逐拍仍判空拍回鎖，002缺欄位拒絕保留，15真WAIT。EOF reviewer實際拒絕live，原gate保留。

- 2026-11-18 [SSB 重疊樣本與 CP400 FFT 逐字比對](../results/rx_ssb_overlap_preparation_001/README.md)。保留001宣告編譯、002舊wrapper、003啟動重置未通過；004 guarded wrapper五次WAIT0。3個SSB各15474字與LAST，4筆重用來源精確，43008 FFT核心輸入與36540選出字按序完全相同。原full007不改、router／CRC待驗。

- 2026-11-18 [SSB雙lane／vendor router／CP400](../results/rx_ssb_router_preparation_001/README.md)。001宣告順序、002缺AXIS Switch庫均保留。003原廠route 165924入與165924出，3個完整SSB，FFT核心43008／網格36540字逐字同封存004。半筆保護／reset清32拍／8新字通過；Context／CRC待驗。

- 2026-11-18 [SSB路由／FCG1／Context／原MAC同拍中止](../results/rx_ssb_context_preparation_001/README.md)。001 FCG1 CP176拒CP400保留。005／006來源精確但FFT無效；008查到4096非同步reset。007共用VALID，grid2 LAST同拍拒收、abort seq2；seq1 11＋1真TERM，12 FCS／97440B逐字，route reset後256供給0新採認，故障bank被Host拒絕。

- 2026-11-18 [FFT去回程／Context／原MAC](../results/rx_fft_return_preparation_001/README.md)。001模擬完成而review命名遮蔽；002只對同次封存trace驗收。24360回程對、核心28672逐字，Q擋4拍、錯字拒收與64拍缺配對。grid2 LAST同拍中止，grid1 12 TERM／97440B，5真WAIT與1次XSim。

- 2026-11-18 [FFT去回程、PFS1排空及停鐘急停](../results/rx_route_pfs_preparation_001/README.md)。001 CSR讀早保留，002讀回14字：一般12/12 cause0400，停鐘11/11 cause10000／先IRQ。真RAM commit目標12；兩期限對照通過。實際native HFS各28讀／各停1／0應用完成，隔離callbacks。

- 2026-11-18 [PS EMIO 共用停止與 P3 接點](../results/ps_bd_stop_binding_preparation_001/README.md)。11 個 XSim 案例，4 個真 WAIT0。保存 pl_clk1 clock／reset 59／23 segments；PS IRQ0 兩線留給 DMA。[聯合001](../results/rx_tx_pfs_shared_stop_001/RECEIPT.json) 900 秒未達 fault window，[-15] 後無殘留。[聯合002 plan](../results/rx_tx_pfs_preparation_001/PREPARATION_002.json) 提前 TX、接候選 EMIO、使用新結果。

- 2026-11-18 [連續三格SSB／雙向router／FFT／原MAC](../results/rx_ssb_continuous_mac_preparation_001/README.md)。001漏列BRAM展開失敗，002五真WAIT0。三完整15474；43008 core、36540回程逐字，3×97440B／36個Ethernet FCS，STOP bank僅在第36 TERM後。Host擷取方法46422字／4拒絕。

- 2026-11-18 [full007真EOF／SSB與同格CRC](../results/rx_ssb_observed_replay_preparation_001/FULL007_RESULTS_001.md)。原13265318拍完成，缺首段SSB LAST維持FAILED；1136筆FIFO完整保留。獨立重放2×15474，28,672 core／24,360選頻逐字相同，24 FCS。獨立重放固定FFT EVM 0.0946%，marker錯0；同2格CRC皆失敗，6 CB／2 TB餘數皆非零，JPEG0。。聯合002 DAC133985／132496、RX 12／11 TERM。

- 2026-11-18 [full007取樣窗與固定相位補償](../results/full007_timing_diagnostic_preparation_001/README.md)。原CRC0/2，時域28 symbols早112–113，FFT短CP尾737字；112.5樣本相位對照CRC2/2及JPEG1/11逐字。原packet_sync BRAM tap 10391取得較新56對，5真WAIT0。已啟動實際ADC雙tap。

- 2026-11-18 [full007新 tap 下游驗收](../results/full007_late_tap_replay_preparation_001/README.md)。封存對照28672 FFT輸入、24360回程、24 FCS、兩格MAC重組逐byte；MATLAB封存判讀CRC2/2與0/2；新tap待雙tap終態。
- 2026-11-18 [PFS1與EMIO候選資源](../results/ps_bd_stop_resource_preparation_001/README.md)。EMIO跨bank與舊95-pin enable；B0030000/4KiB與既有25個PS windows及control probe無重疊，候選IRQ1。BD與韌體待整合。

- 2026-11-18 [PS EMIO啟動握手候選](../results/ps_emio_startup_handshake_preparation_001/README.md)。保存P3 95路輸入都接prog_empty；隔離PFS1 0x200，韌體Host14、A53 object、4次WAIT0。XSim plan已封存。

- 2026-11-18 [新 tap 無補償解碼](../results/full007_late_tap_replay_preparation_001/FULL007_LATE_TAP_RESULTS_001.md)。雙tap/FFT-MAC/MATLAB實際WAIT 4/4/2。窗峰0–1、24 FCS、CRC2/2與JPEG1/11逐bytes。
- 2026-11-18 [PS啟動回報與GPIO](../results/ps_emio_startup_handshake_preparation_001/README.md)。Host14+5、A53物件、實際0x200 AXI-Lite XSim2案，原95路GPIO_I保留。

- 2026-11-18 [Full007原R0與單次ADC到MAC](../results/full007_r0_continuous_preparation_001/README.md)。兩次xelab SIGSEGV、一次下游配置逾時已封存。004用原AXI R0 10391，已通過前置兩工具及328拍封存，EOF/FFT/MAC/CRC待驗。

- 2026-11-18 [PFS1 BD候選](../results/ps_pfs1_bd_mount_preparation_001/README.md)。19 AXI-Lite訊號、25舊地址、M25 B0030000/4KiB、IRQ1及EMIO_I；Host Tcl8案。新RTL XSim待執行。

- 2026-11-18 [PFS1韌體位址與IRQ交接](../results/ps_pfs1_owner_binding_preparation_001/README.md)。Host7用封存HFS與PSE，IRQ先雙DMA stop才讀CSR，A53 mailbox stlr。實體transport/GIC待驗。

- 2026-11-18 [Full007 原 R0 單次重放的第四輪封存](../results/full007_r0_continuous_preparation_001/DRAIN_DEADLINE_004.json)。463,094 個 ADC 邊緣、30,946 個 SSB 字及 28,672 個 FFT 輸入逐字相符。2,480 µs 測試期限只完成 16／24 個 MAC TERM，16 個 FCS 全通過，首格 97,440 B 與次格前 32,768 B 完全一致。[第五輪](../results/full007_r0_continuous_preparation_001/PLAN_005.json) 只延長 EOF 後時鐘與測試期限，同格 CRC 尚待第五輪合格終態。

- 2026-11-18 [PFS1 實際來源 BD 掛接](../results/ps_pfs1_bd_mount_model_005/README.md)。Vivado 驗證 25 個舊位址與新增 `0xB0030000`／4 KiB、32-bit AXI-Lite、level-high IRQ1、原 DMA／GPIO。原與候選各 19 項相同的 critical BD warnings。Owner 仍是外接端點，實際 BSP／GIC 與整板時序待驗。

- 2026-11-18 [PFS1 AXI 啟動與停止 XSim](../results/ps_pfs1_mount_axi_xsim_001/RECEIPT.json)。正常低 arm 啟動及停鐘 IRQ／snapshot、stale arm 拒絕、AXI SLVERR 鎖停三案通過。

- 2026-11-18 [來源 BD 的 LDPC 授權環境](../results/ps_pfs1_bd_baseline_006/RECEIPT.json)。受限程序顯示 IP license not found，明確指定授權檔的主機程序顯示 Purchased 且通過強制 BD 檢查。同一來源 BD，未開 P3 DCP。

- 2026-11-18 [PFS1 A53 BSP 與 raw reset](../results/ps_pfs1_bd_raw_reset_002/README.md)。Vivado XSA／Vitis A53 BSP 讀回 SPI136、DMA121／122 與 `0xB0030000`。隔離 BD 接入實際 UDP／MAC RX／ADC 三個 reset 根，加上標註低有效的 PHY reset 轉接。十個 owner 接點、完整 BSP firmware link、實際喚醒／有界 AXI 與整板時序待驗。

- 2026-11-18 [R0 第五輪庫路徑診斷](../results/full007_r0_continuous_preparation_001/STALE_WORK_BINDING_005.json)。編譯讀第五輪 RTL，elaboration 的 `work` 卻指回第四輪，模擬在原 2,480 µs 結束。五份輸出 SHA 相同，包含 SSB、FFT 和 MAC。第六輪改用獨立 work 路徑及唯一頂層，已在主機以 1 ps 執行核對 2,580 µs 參數標記。[啟動收據](../results/full007_r0_binding_smoke_006/RECEIPT.json)

- 2026-11-18 [PFS1 HRT／legacy／RXR1 三路 owner 聯合候選](../results/ps_pfs1_joint_owner_preparation_001/README.md)。沿用原 FFT、MAC 與連續 TX，使用真仲裁計數和既有 PFS1 AXI RTL。Vivado 分析與展開通過，聯合模擬已出現兩案的 HRT／legacy TERM 前綴，完整排空與急停驗收仍在執行。

- 2026-11-18 [PFS1 中斷接入既有 FreeRTOS owner（Host 5 案）](../results/ps_pfs1_task_irq_host_003/RECEIPT.json)。SPI 136 先遮罩再喚醒 owner。涵蓋空佇列、滿佇列、保留首故障、待處理 TX metadata，以及 IRQ 介入後不發布成功結果。Host 模擬 MMIO 和例外進入。

- 2026-11-18 [PFS1 A53 FreeRTOS kernel 與 IRQ 組合語言部分連結](../results/ps_pfs1_task_irq_target_001/RECEIPT.json)。以同一 XSA 的 BSP 編譯，確認 vendor IRQ dispatch、GIC 及既有 owner 符號。尚有向量表、例外與平台服務的未解析符號，實際 BOOT 的安裝與上板喚醒待驗。

- 2026-11-18 [PFS1 與既有 A53 啟動候選重新連結](../results/ps_pfs1_task_irq_boot_relink_001/RECEIPT.json)。保留 fatal007、原 FreeRTOS 向量表、同步／SError 分派、tick guard 與 25 個 ABI sections。唯一未解析符號是原平台設定入口。實際 BOOT 安裝 IRQ 路由仍待接入。[韌體候選](../results/ps_pfs1_task_irq_preparation_001/README.md)

- 2026-11-18 [三路 MAC／PFS1／連續 TX 與 RX 聯合 XSim](../results/ps_pfs1_joint_three_owner_xsim_001/RECEIPT.json)。正常排空與停鐘急停分別核對 12／11 筆 RXR1 TERM、14／13 個 FCS、134,053／132,562 筆 DAC 前綴，停止後新 DAC／TX grid／TX complete 皆為 0。兩案的 HRT 與 legacy 各一 frame 由模型注入。PFS1 快照與 TX 第 2 格 abort 通過；原始 ADC 到 payload CRC 仍由 R0 第六輪驗證。

- 2026-11-18 [PFS1 BOOT 安裝路由](../results/ps_pfs1_boot_irq_preparation_001/README.md)。正常入口以原 guard lease 與 deadline、從同一 owner 在 READY 前安裝 SPI 136。[Host 八案](../results/ps_pfs1_boot_irq_host_003/RECEIPT.json) 包含三種失敗 READY、各一次 fence 與 IRQ 保持停用。[A53 部分連結](../results/ps_pfs1_boot_irq_target_002/RECEIPT.json) 保留 24 個既有 ABI，應用設定升為 v4／888 bytes。實體平台設定與有界 AXI 仍待實作。

- 2026-11-18 [PFS1 停止後快照與 AXI 回應界線](../results/ps_pfs1_snapshot_preparation_001/README.md)。唯讀快照流程 Host9 與 A53 object 通過。原 CSR XSim 85 讀／4 寫，證明 AXI clock/reset 有效時的端點回應邊緣。XSA 核對 PS HPM1 FPD→S00→M25→PFS_AXI 與 `pl_clk0`。CPU 在互連或 clock 失效時的返回期限、有界 BSP transport 與同 BOOT 接入仍待驗。

- 2026-11-18 [PFS1 同 BOOT owner 的停止後快照](../results/ps_pfs1_snapshot_owner_preparation_001/README.md)。Host10 在原 HWO fence 返回後讀取診斷，五案逐字重放封存兩種 bank，含前次 STOP reason 77 保留。A53 核對同一份新物件的呼叫鏈與 ABI，平台設定 v5／928B。有界 AXI 的實體 backend 和真正的 IRQ／fence 送達仍待驗。

- 2026-11-18 [FPD ATB 到 PFS1 的獨立停止路徑](../results/ps_fpd_atb_fence_preparation_001/README.md)。隔離 BD／XSA 核對 PS level-high P2F 訊號至原 PFS1。XSim 注入時五個時鐘停住仍立即隔離，兩案在 DAC 先復鐘後新增樣本皆 0。真實暫存器設定、計時與 A53 例外尚待驗。

- 2026-11-18 [Full007 第六輪原 R0 ADC 到 MAC](../results/full007_r0_continuous_006/RECEIPT.json)。463,094 ADC 邊緣、R0 10,391、30,946 SSB 字、28,672 FFT 輸入，MAC 24／24 FCS，兩格各 97,440 bytes。第 24 筆 TERM 在 UDP cycle 395114，STOP bank 在 395434 回傳。同批 [MATLAB 解碼收據](../results/full007_r0_continuous_006_decode_001/RECEIPT.json) 確認 2／2 TB 與 6／6 CB CRC、JPEG frame 1／11 與原來源逐 byte 相同。沒有擬合或相位補償。

- 2026-11-18 [R0 ADC 模型重放 Dashboard 驗收](../results/full007_r0_dashboard_001/browser_002/RECEIPT.json)。桌面與 390 px Chrome 分別載入 frame 1／11，四次 onload 均核對同批 JPEG SHA。每格以原 RX grid 核對 580 個 DMRS CFR 值。Camera preview 上傳後保留原接收影格，CLI 正常停止。範圍為本機兩格重放，RF 操作 0 次。

- 2026-11-18 [FPD ATB BOOT 設定與 HPM1 快照守門](../results/ps_fpd_atb_boot_001/README.md)。Host 四案通過。正常保留兩遍 bank 逐字讀回。FPD HPM0／1 pending 或 PS-local ISR 讀取失敗時，停止後 HPM1 讀取為零，原 STOP 77 保留。BOOT 預先有 pending 時零寫入並走既有 fatal fence。A53 部分連結保留向量與 24 個 ABI sections，v6／976 bytes，待真實平台配置與實板逾時驗證。[收據](../results/ps_fpd_atb_boot_001/run_006/RECEIPT.json)

- 2026-11-18 [PS 本地 EMIO 64 故障隔離](../results/ps_emergency_gpio_boot_001/README.md)。v7 BOOT 與原 SDK 同步／SError 分派 Host 六案通過。例外模型只發出一次 PS GPIO masked high，無 HPM1 重試。A53 保留 24 個 ABI sections，EL3 Device 映射與生成 BSP 位址相符。XSim 驗證五時鐘停住時獨立 provider 保持隔離，DAC 先復鐘後新增字數為零。真實 PS 匯流排、例外交付及平台配置仍待驗證。

- 2026-11-18 [A53 v8 PFS1／HPM1 transport](../results/ps_hpm1_transport_001/README.md)。同 owner Host6、transport 邊界 Host9。正常 50／50 CPU 完成，快照 28 字逐字；例外模型保留 15 筆 admitted、14 筆 completed，最後位址 0xB0030008。QEMU EL3 直接執行候選物件的讀寫，另有真實模擬 CPU translation fault 與 FAR／ELR。FPD ATB 實際計時、AXI 回應與整板期限仍待實板。

- 2026-11-18 [原生 PS DMA HRT／legacy 接入三路 MAC](../results/ps_reply_pfs_integration_001/README.md)。兩案共四個原生回覆逐 bytes／IPv4／UDP checksum／FCS，HWE／LWE 各案各退休一筆。新 HRT payload mismatch 無額外 TERM，PFS1 首因 0x40。停三時鐘注入 ATB 時 IRQ 先於 bank，首因 0x00010000。兩份 bank 計數各 HRT 1、legacy 1、RXR1 0。active FFT／DAC 同跑、PS bridge cause 與實際 BD 接線待驗。

- 2026-11-18 [原生 PS DMA 與 FFT／DAC 聯合仿真](../results/ps_reply_joint_active_001/README.md)。第一輪未滿足三路重疊。第二輪完成正常排空與停鐘急停，兩案 FFT 各 24,360 筆、wire FCS 各 14／13、DAC 精確前綴 134,094／132,603，stop fence 後新增 DAC 接收均為 0。原 reviewer JSON 失敗已在新根目錄用封存 trace 複核通過。

- 2026-11-18 [HPM1 三個 CSR 頁候選](../results/ps_reply_joint_active_001/hpm1_bd/README.md)。AXM、HWE、LWE 實際 CSR 在 XSim 的 AW/W/AR 各九筆，保留頁 DECERR。停 UDP clock 的 PS 逾時確認復鐘後 PFS1 首因為 `0x00000800` 且無晚到 CSR 交易。隔離 XSA 保留 26 個既有區間，新第 27 區間為 `0xB0020000–0xB0023FFF`，PFS1／SPI 136／ATB 接點已核對。三個 CSR 資料路徑仍待掛接。

- 2026-11-18 [Legacy ARP、回傳與 PS 仲裁仿真](../results/ps_reply_legacy_origin_xsim_002/RECEIPT.json)。兩案共 8 個 wire FCS，兩筆其他來源 TERM 不會退休已啟動的 PS ticket。兩案的 PS ticket 各正確退休一次。ARP 與 RF 回傳使用 Ethernet 刺激。

- 2026-11-18 [HPM1 接入原 CP400 FCG1、RXS1、ISQ 與 PS 回覆](../results/ps_reply_joint_active_001/hpm1_datapath/README.md)。兩案各有 51 個 AXT1 完成 bank，共驗 8 個 Ethernet FCS。兩案均由 HPM1 啟動 FFT 配置、取回 RXS1 PREPARE 並完成 HWE／LWE 回覆退休。

- 2026-11-18 [同一 MAC 的原 ARP 與 stream manager 回傳](../results/ps_hpm1_native_legacy_xsim_001/RECEIPT.json)。兩案各收一筆 ARP、從四個 64-bit RF word 產生一個 32-byte UDP payload；4＋4 wire FCS。原 HRT／legacy PS 仍走 HPM1，LWE 只退休各自票號。

- 2026-11-18 [HPM1 啟停、完整一格與封存複核](../results/ps_hpm1_grid_stop_review_001/RECEIPT.json)。141 AXT1 bank，15,472 I/Q、12,180 FFT、12 RXR1、97,440 bytes、16 FCS。HRT 與 legacy PS 各在 FFT 輸出前進時完成。STOP 等第 12 個 RXR1 TERM 才回 bank。

- 2026-11-18 [XSA 三頁與 v8 共用 A53 控制 owner](../results/ps_hpm1_a53_controls_001/RECEIPT.json)。Host 49／49 完成、八個新邊界與原 PFS1 九案通過，含原 C HWE／LWE bind。A53 真實 load/store backend 與候選 callback 已交叉編譯並部分連結，config 009 待綁。

- 2026-11-18 [原 PHY/MAC 的 raw Ethernet AXI BD](../results/ps_mac_platform_mount_preparation_001/README.md)。隔離 `udp_stack_0` 1.1 接出原 MAC AXI、logic status 與 XGMII。第三版 Vivado wrapper、HWH、27 個 HPM1 區間和 PFS1 reset 通過。兩域各等四拍釋放 reset；[舊 UDP／raw MAC XSim](../results/ps_mac_raw_modes_xsim_002/QA.json) 各核對 1 筆 FCS，修正停鐘後多出的 RX good 脈衝。上層資料端待掛接。

- 2026-11-18 [PBM1、原 ETH DMA、UDP／ADC／DAC reset](../results/ps_dma_pbm1_mount_preparation_001/README.md)。`0xB0040000` 新增 4 KiB，原 27 個 HPM1 區間保留。MAC logic metadata 156.25 MHz；三域 reset 11 筆 mismatch 降至 0。生成 PBM1 wrapper XSim 的 S2MM 4,032／19／96 B 與 MM2S 100 B 逐 byte 通過。上層 Ethernet／HWE／LWE／FFT 與實體 DMA 待驗。

- 2026-11-18 [原 MAC、共用 RX router、UDP／ARP 與 PBM1](../results/ps_ethernet_router_mount_preparation_001/README.md)。生成 1.2 split mode 保留原 UDP CSR，10000 接 PBM1，10001 經整包接納，PFS1 讀實際三路 TERM 計數。生成 RTL 合併仿真 7 FCS、S2MM 19／96 B、RF 64 B，PS ticket 只在第 754 拍自身 TERM 後退休。原 0／1 模式回歸通過。正式 endpoint profile、HWE／LWE 與 FFT／RXR1 待掛接。

- 2026-11-18 [NET1、HRC/HRE、HWE/LWE 正式接線](../results/ps_network_profile_mount_preparation_001/README.md)。NET1 `0xB0050000` 與既有 HWE/LWE 綁同 nonce，HPM1 保留 28 區間。XSim 6 FCS，HWE/LWE 各等自身 TERM 後 DONE 並各退休一次。Host 設定 8 案與 A53 部分連結通過。生成 wrapper OOC 0 blackbox。AXM、FFT/RXR1 實際接點與 A53 config 009 待接續。

- 2026-11-18 [HPM1 AXM／FCG1 與原 OFDM 設定整合](../results/ps_fft_config_mount_preparation_001/README.md)。隔離 XSA 核對 29 個實體位址與四條 FFT 資料接線。生成 wrapper 與原 OFDM VHDL XSim 通過 9 筆 AXM、2 寫／83 讀、舊位址 3 次拒寫與 seal 後拒寫。六筆新 clock／reset 警告消除。RXS1／ISQ 實際端點、FFT/RXR1 資料流與整板時序待驗。

- 2026-11-18 [RXS1／RXR1 接入 NET1 與原 MAC](../results/ps_rxr_mount_preparation_001/README.md)。隔離 XSA 保留 29 個 PS 區間、原 NET1／HWE／LWE 接線。生成 XSim 重放完整封存 FFT grid：134 AXM、12 RXR1 封包、97,440 bytes 逐 byte、總計 17 Ethernet FCS。第 12 個 RXR TERM 後才讀得 STOP；原 local IP 失配後 RXR1 維持關閉。實際 FFT 輸入／視窗、ISQ1、PFS reset 警告與整板時序待驗。

- 2026-11-18 [原 OFDM 視窗與 CP400 原生時脈接入 RXR1](../results/ps_fft_event_mount_preparation_001/README.md)。CP176 與封存 LOW CP400 數值比對失敗保留。修正為 CP400 並接回原 PS 設定時脈後，生成 XSim 同次通過 140 AXM、實際原暫存器 2 寫／4 讀、15,474 對輸入／12,180 對 FFT 與 router 回程、97,440 bytes、17 FCS、最後 TERM 後 STOP。PS 短 reset 撤銷 seal。輸入為封存 SSB 介面樣本，ADC／packet_sync 整合及實板待驗。

- 2026-11-18 [ADC／packet_sync 接入原 RX 平台](../results/ps_adc_ssb_mount_preparation_001/README.md)。隔離 XSA 核對 29 個位址、8 條新 AXIS 介面及 40 條生成訊號；生成橋接單元驗證兩時槽 I/Q 與補送。完整 ADC 重放的 XSim 展開崩潰、成功的隔離探針與各次收據都見該項。

- 2026-11-18 [生成 RXR／PFS1 排空](../results/ps_rx_route_drain_mount_preparation_001/README.md)。隔離 XSA 與生成 HDL 通過，封存 SSB 介面重放驗證實際 MAC 最後 TERM 後才凍結 PFS。12 個 RXR1 封包、97,440 bytes、15 FCS、首因 `0x400`。

- 2026-11-18 [ADC START 卡住的 RF 域見證](../results/ps_packet_sync_reset_preparation_001/FIRST_UNKNOWN.json)。第 329 拍 SSB qualifiers 為 X 並進入 RXR 黏滯錯誤。 [packet_sync reset 單元驗收](../results/ps_packet_sync_reset_unit_001/RECEIPT.json)

- 2026-11-18 [生成 SSB 1.2 與 PFS 排空](../results/ps_packet_sync_reset_bd_review_002/QA.json)。活躍 `packet_sync.vhd` 為已驗證 reset 修正版，29 位址及 40 生成接點相符。`_010` 已越過第一拍與 RXR1 START，完整網格待最終收據。 [完整 ADC 進度](../results/ps_adc_ssb_mount_preparation_001/README.md)

- 2026-11-18 [連續 TX 隔離 AXM 視窗](../results/ps_tx_platform_mount_preparation_001/README.md)。封存雙格 DSP 證據確認 ISQ1 的單格完成契約。五窗候選以 AXI target models 核對 10 筆讀寫與越界拒絕，原三窗回歸 6 筆通過。

- 2026-11-18 [AXM v1.1 Host／A53 部分連結](../results/ps_tx_axm_v11_001/RECEIPT.json)。四組新舊版本配對經實際 mailbox RTL；合法配對共 10 筆目標交易，兩個交叉配對各零寫入。生成平台 config 009 尚未連結。

- 2026-11-18 [RX ADC 與 TX DSP 同時執行的數值前綴](../results/ps_tx_platform_mount_preparation_001/ACTIVE_PREFIX_WITNESSES_001.json)。RX SSB 3,483 筆與 FFT input 3,490 對；TX OFDM 15,595 筆與連續 DAC 59,474 筆逐字對上封存參考。整輪結果以各自的終止收據為準。

- 2026-11-18 [真 TGP1／TCC1 與原生 PS AXI 的 TX 雙格終止核對](../results/ps_tx_axm_dsp_002/QA.json)。數位模型通過 324 筆 AXM、PS 4 寫／12 讀、247,552 筆逐字相符且每拍連續的 DAC 握手，TCC1 六級終值全為 2。 [執行收據](../results/ps_tx_axm_dsp_002/RECEIPT.json)

- 2026-11-18 [生成 AXM v1.1 五窗 XSA](../results/ps_tx_axm_v11_bd_review_001/QA.json)。同份 XSA 以精確新增介面描述再核對，原 29 個 PS 位址與 38 條新增 AXI 訊號通過。實際 TX owner 在獨立展開驗收通過，仍待接入生成平台。 [TX owner 展開](../results/ps_tx_owner_mount_elab_001/RECEIPT.json) [來源接點盤點](../results/ps_tx_platform_mount_preparation_001/TX_PLATFORM_BINDINGS_001.json)

- 2026-11-18 [完整 ADC `_010` 第一格](../results/ps_packet_sync_reset_preparation_001/ACTIVE_RX_WIRE_GRIDS_010_001.json)。原 MAC 模型的 15 筆完整幀 FCS 通過，RXR1 第一格 12 包重組 97,440 B 與封存參考逐位元組相符。第二格與 STOP／PFS 終值待整輪收據。

- 2026-11-18 [完整 ADC `_010` 終止輸出的唯讀複核](../results/ps_adc_ssb_xsim_watchdog_review_001/RECEIPT.json)。兩格、24 個 RXR1 封包及 27 FCS 相符。最後 TERM 401953 早於 STOP bank ready 402355。watchdog 在 25/32 字時終止，完整 STOP bank 與 PFS 健康標記待重驗。 [原 2.7 ms 終止收據](../results/ps_adc_ssb_xsim_010/RECEIPT.json) [3.4 ms 主機計畫](../results/ps_packet_sync_reset_preparation_001/ps_adc_ssb_xsim_012/PLAN.json)

- 2026-11-18 [TX 原生 PS AXI 保護](../results/ps_tx_cfg_guard_xsim_002/RECEIPT.json)。實際 OFDM 與連續 UPS RTL 案共 4 筆合法寫、10 筆原生讀及 6 筆舊寫拒絕，涵蓋雙通道失序、讀背壓及 reset 清除。

- 2026-11-18 [活躍 stream manager 雙格 `TLAST`](../results/ps_tx_stream_grid_xsim_001/RECEIPT.json)。跨域 FIFO 前的模型觀察確認舊最大 MSS 只標最後一格，12180 字 MSS 在第 12180／24360 字標格尾。兩種背壓下資料完整、有序。

- 2026-11-18 [TX 原生設定保護 XSA](../results/ps_tx_cfg_guard_bd_001/QA.json)。兩個舊 PS 位址改指相應 guard，原 29 個實體區間值保留，實際 OFDM／UPS 的 34 條必要 AXI 線及共用 PS clock/reset 通過生成核對。兩個 owner 輸入為暫時的 PS-clock 頂層 AXI-Lite 介面。 [執行收據](../results/ps_tx_cfg_guard_bd_001/RECEIPT.json)

- 2026-11-18 [連續 TX owner、AXM、OFDM、連續 UPS 與 RFDC 隔離 XSA](../results/ps_tx_owner_bd_review_001/RECEIPT.json)。同一 XSA 釐清 PFS 兩個新連接的 pin metadata 後通過複核。PS 保留 29 個位址。生成 HDL 核對 38 條 AXM、110 條原生設定、7 條頂層資料握手及 DAC 共用 reset。整合版數值仿真與整板 timing／CDC 待驗。 [生成 HDL 複核](../results/ps_tx_owner_active_wires_001/RECEIPT.json)

- 2026-11-18 [活躍 stream manager 與實際跨域 FIFO 的雙格仿真](../results/ps_tx_real_ccd_xsim_002/RECEIPT.json)。AXI 設定讀回相符，封存兩格 24,360 字在 6,214 拍來源背壓下逐字跨入 DAC 時脈域，格尾位於 12,180／24,360。

- 2026-11-18 [完整 ADC `_012` 第一格](../results/ps_packet_sync_reset_preparation_001/ACTIVE_RX_WIRE_GRIDS_012_001.json)。主機 3.4 ms watchdog 重驗中，首格 97,440 B、15 個完整 FCS 相符，第一格最後 TERM 為 316245。

- 2026-11-18 [完整 ADC `_012` 已關閉收據](../results/ps_adc_ssb_xsim_012/QA.json)。463,094 ADC 邊緣、兩格各 97,440 B、24 個 RXR1 包及 29 個 MAC FCS 通過。最後 TERM 401953 之後 bank ready 402355，完整 STOP 凍結計數 24／24／24，原兩個控制回覆與 PFS 健康通過。 [執行收據](../results/ps_adc_ssb_xsim_012/RECEIPT.json)

- 2026-11-18 [連續 TX／RX XSA 的 A53 BSP 核對](../results/ps_config009_bsp_review_002/RECEIPT.json)。核對 HPM1 控制與 PFS1／PBM1／NET1 四個實體區間、AXM1／HWE1／LWE1 三頁、AXM v1.1 五窗、PS-local GPIO／FPD SLCR 與 IRQ 136。Cortex-A53 靜態宣告通過交叉編譯。XSCT 的主 HWH 與無實體記憶體區間的子 HWH 已逐一核對。

- 2026-11-18 [v8 A53 控制補入 AXM v1.1](../results/ps_config009_control_binding_review_001/RECEIPT.json)。依舊 runtime 的封存連結順序替換兩個 AXM 物件，並整合 NET1 守門與實際 `ps_config009_bind_axm`。保留 53 個 ELF section 的名稱及型別。Host 三案確認 v1.1 正常綁定、v1.0 錯配零寫入、closed owner 零存取，實板平台設定 `psapp_platform_boot_config_009` 仍為唯一未解析符號。 [A53 部分連結](../results/ps_config009_control_link_002/RECEIPT.json)

- 2026-11-18 [生成 TX AXM v1.1、跨域 FIFO、原生設定與 DAC 完整雙格](../results/ps_tx_axm_dsp_review_001/QA.json)。同一仿真 324 AXM、兩筆舊位址 `DECERR`、原生 PS 4 寫／12 讀、24,360 grid、30,944 CP、247,552 筆逐字相符的連續 DAC 握手，TCC1 六級終值皆 2。原仿真 reviewer 環境錯誤後以同輪輸出新根複核。 [複核收據](../results/ps_tx_axm_dsp_review_001/RECEIPT.json)

- 2026-11-18 [生成 TX／RX 同輪聯測 _004](../results/ps_generated_joint_xsim_004/INPUT.json)。共用 AXM v1.1、PFS1 與原 MAC。已編譯並建立 XSim 快照，ADC reset 首個週期 329 的 qualifier 相符。正常情境仿真執行中，完整驗收待收據。前三次 testbench 宣告順序失敗分別保存在 [`_001`](../results/ps_generated_joint_xsim_001/RECEIPT.json)、[`_002`](../results/ps_generated_joint_xsim_002/RECEIPT.json)、[`_003`](../results/ps_generated_joint_xsim_003/RECEIPT.json)。

- 2026-11-18 [同一生成切片的 FPD ATB 急停計畫](../results/ps_generated_joint_preparation_001/ps_generated_joint_atb_xsim_001/PLAN.json)。生成 ATB 路徑、PFS1 CSR 和五個資料／watchdog 時鐘停住後依序恢復。[獨立測試台語法收據](../results/ps_generated_joint_preparation_001/ps_generated_joint_atb_xsim_001/syntax_check_001/RECEIPT.json) 回傳 0。行為仿真尚未執行。

- 2026-11-18 [整板頂層與 ISQ1 盤點](../results/ps_generated_joint_preparation_001/BOARD_TOP_AUDIT_001.json)。生成 wrapper 有 21 個原 BD 實體候選訊號、59 個測試及觀測訊號。專案選舊 VHDL wrapper，4 個 XDC `get_ports` 名稱對不上新 wrapper。舊 ISQ1 要求單格未完成數至多 1，已驗 TX 的第 2 次 grid commit 早於第 1 格 DAC 完成。整板接線、實體管腳與時序仍待資格化。

- 2026-11-18 [正常聯測第一格 RX](../results/ps_generated_joint_preparation_001/NORMAL_004_RX_GRID1_PREFIX.json)。15 個 FCS、12 個 RXR1 分片及 97,440 bytes 與封存資料相符。最後 TERM 316245，XSim 仍在跑全輪。

- 2026-11-18 [隔離整板頂層複核](../results/ps_generated_joint_preparation_001/board_top_review_001/RECEIPT.json)。Vivado _004 通過 BD 驗證及 HDL 生成；同一閉合輸出依實際 XCI 路徑複核，保留 29 個 PS 位址，79 個生成介面皆綁定，外層 21 埠。TX owner 故障連至原 FPD ATB／PFS1 路徑。保留 BD 警告，整板合成、時序／CDC 及故障行為待驗。[GT 腳位](../results/ps_generated_joint_preparation_001/board_gt_sites_002/RECEIPT.json) · [舊 ISQ1 保留窗三案](../results/ps_generated_joint_preparation_001/reserved_isq_unit_002/RECEIPT.json)。

- 2026-11-18 [正常聯測 _004 終態複核](../results/ps_generated_joint_preparation_001/NORMAL_004_TERMINAL_REVIEW_001.json)。已驗 26 個 MAC FCS、23 個 RXR1 分片、140 個 TX 封包及 189,840 筆 DAC 連續樣本。STOP CSR `0x10` 表示 pending，bank 無效。[串行排程的實測時間](../results/ps_generated_joint_preparation_001/NORMAL_004_SCHEDULE_FINDING_001.json)顯示 TX 設定於 2.694 ms 完成，晚於 RX 排空時鐘約 2.587 ms。[正常聯測 _005 語法](../results/ps_generated_joint_preparation_001/ps_generated_joint_xsim_005/syntax_check_001/RECEIPT.json) · [FPD ATB _002 語法](../results/ps_generated_joint_preparation_001/ps_generated_joint_atb_xsim_002/syntax_check_001/RECEIPT.json)。

- 2026-11-18 [整板合成預檢 _002](../results/ps_generated_board_synth_preflight_002/RECEIPT.json)。封存的板級專案已在主機啟動 `synth_1`，結果根 `results/ps_generated_board_synth_002`。合成作業的 IP 狀態列顯示 LDPC 已購買，合成與各 IP 的完成狀態仍待此輪收據。

- 2026-11-18 [整板 LDPC OOC 合成問題](../results/ps_generated_joint_preparation_001/BOARD_LDPC_AXIL_WIDTH_FINDING_001.json)。IP 狀態為 Purchased。Vivado 於 AXI-Lite 地址切片 [6:2] 報索引 6 越界。生成 XCI 與參考 XCI 都綁 6 位址位元。RX6 快照涵蓋 0x30–0x54，正在隔離副本驗證 7 位與 29 個位址區間。

- 2026-11-18 [板級繞線報表解析](../results/ps_generated_joint_preparation_001/BOARD_ROUTE_REVIEW_FORMAT_CHECK_001.json) 已核對存檔報表的 nets、setup／hold／pulse 和未約束計數。整板繞線待合成閉合。[正常聯測與急停的封存佇列](../results/ps_generated_joint_preparation_001/normal_005_atb_002_queue_001/INPUT.json) 會在整板合成收據落盤後啟動正常 _005，通過後執行 FPD ATB _002。

- 2026-11-18 [7 位 LDPC AXI-Lite 單元合成](../results/ps_generated_joint_preparation_001/ldpc_axil_ooc_002/RECEIPT.json)通過。隔離版 generated XCI／VHDL 已綁 7 位，PS 的 29 個位址區間完全相同。主機 Vivado 合成及 DCP 寫入成功。[修正整板 _003 佇列](../results/ps_generated_joint_preparation_001/ps_generated_board_synth_003_queue/INPUT.json)等待正常／急停聯測佇列終態。整板合成及繞線待驗。

- 2026-11-18 [舊整板合成 _002 終態](../results/ps_generated_board_synth_002/RECEIPT.json)保留 FAILED。正常聯測 _005 接續啟動。[LDPC 7 位 XSim](../results/ps_generated_joint_preparation_001/ldpc_axil_register_xsim_002/RECEIPT.json)覆蓋 32 個對齊字位址、84 讀及 33 寫，高六個唯讀快照無位址 alias。隔離 [繞線輸入檢核](../results/ps_generated_joint_preparation_001/BOARD_ROUTE_SEED_ADMISSION_001.json)拒收失敗或未完成整板結果。

- 2026-11-18 [R0 ADC 模型重放的 data-aided CFR](../results/r0_data_aided_cfr_001/RECEIPT.json)。兩個已存 CRC PASS grid 以完整 TB bytes 對到 TX frame 1／11，並逐字核對各自 TX trace。Symbol 2 只比較有差異且被 DMRS 包住的 391 個 data RE。正確配對 CFR NRMSE 20.16%／0.441%，交換 TX 參考 142.59%／141.41%。[DMRS 保留組複核](../results/r0_data_aided_cfr_001/PILOT_HOLDOUT_REVIEW.json) 首格 18.95–19.14%，第二格 1.54–1.83%。單一複數增益不足以消除首格誤差。無跨格 phase qualification、Doppler、實板、RF 或新 CRC。

- 2026-11-18 [封存首格 CFR 的 FFT 定位](../results/r0_cfr_fft_localization_001/RECEIPT.json)逐字重建 57,344 個已觀測 FFT 輸入樣本。首格 symbol 2 的同符號殘差約 19.3%，浮點 FFT 與固定連續 post-CP 對照仍相同；MAC 與來源 FFT oracle 的本符號誤差小於 0.1%。[SSB 比對](../results/r0_cfr_fft_localization_001/SSB_SOURCE_MATCH.json)確認比較的兩個 symbol 2 I/Q 都逐字存在於原 SSB 輸出，與重疊復用的兩字無交集。SSB 之前的成因仍待驗。無新模型、CRC、板卡或 RF。

- 2026-11-18 [R0 AGC 元件重放](../results/r0_adc_agc_diagnostic_003/RECEIPT.json)。同模型 ADC valid 247,552 beat 與原 TX DAC 完全一致。名義 symbol 2 窗口首格 Q8 23–62、2,695 次變動，第二格固定 31。首格開頭 39 個 16-bit 截位超界，兩個 symbol 2 視窗零超界。已核對原 R0 CFO 設定為 DIV1 bypass。[正常 _005 RX 前綴](../results/r0_adc_agc_diagnostic_003/NORMAL_005_RX_RUNNING_OBSERVATION.json)見 RUNNING、首 token 與 FFT_OUT，聯測仍執行。

- 2026-11-18 [正常 _005 終態](../results/ps_generated_joint_preparation_001/NORMAL_005_TERMINAL_REVIEW_001.json) 的 32 字 START bank 有效，9,570 FFT/回程字與 3 FCS；舊測試提前停止。[_006 波形](../results/ps_generated_joint_preparation_001/ps_generated_joint_xsim_006/ADC_EDGE_IDENTITY_CHECK.json) 多 1.2ms 控制準備，沒有新增樣本。

- 2026-11-18 [整板 _004 子 IP](../results/ps_generated_joint_preparation_001/BOARD_SYNTH_003_004_SUBCORE_REVIEW_001.json) 補齊兩份 XCI 後已進入合成。[AGC A/B](../results/r0_frontend_gain_ab_004/STATE.json) 正在比較同一前端原增益與固定 Q8=31。

- 2026-11-18 [AGC 原增益基準首格](../results/r0_frontend_gain_ab_004/FIRST_BASELINE_SSB_IDENTITY.json) 的 symbol 2 有 1,096 筆 I/Q 逐字匹配 SSB 前寫入，原來源第 142772–151532 拍。第一次固定增益終態待驗。[_004 繞線種子檢核](../results/ps_generated_joint_preparation_001/BOARD_ROUTE_004_SEED_GATE_CHECK_001.json) 核對原 _003 失敗與 _004 未完成均不可進入繞線。[ATB _003 語法](../results/ps_generated_joint_preparation_001/ps_generated_joint_atb_xsim_003/syntax_check_001/RECEIPT.json)沿用正常 _006 排程。

- 2026-11-18 [完整 7 位 LDPC OOC](../results/ldpc_packaged_ooc_preflight_001/RECEIPT.json)保留四個子 IP 的 41 檔產物，0 blackbox。[_005 板級腳本／XDC 預檢](../results/ps_generated_board_synth_preflight_005/RECEIPT.json)在腳本生成後讀取三份 XDC 皆正常。整板 _005 等正常 _006。

- 2026-11-18 [混合 symbol 不等間隔 Doppler](../results/data_aided_nonuniform_rd_003/RECEIPT.json)。兩個合成窗恢復 range bins 7／23 及 +124.095／-248.190 Hz。重排後的共用 subcarrier 計算 p50 2.063ms、p95 3.160ms，合成 hop 4.029ms；範圍為本機純運算。

- 2026-11-18 [正常 _006 TX 前置](../results/ps_generated_joint_preparation_001/NORMAL_006_TX_PREPARATION_OBSERVATION_001.json)完成於 ADC edge 4096，較 4097 提前 134.234377 µs。[後續佇列](../results/ps_generated_joint_preparation_001/post_board_005_queue_001/INPUT.json)驗收正常聯測與整板收據後接 ATB／route。

- 2026-11-18 [合成感測滑動視窗](../results/streaming_doppler_window_001/RECEIPT.json)使用現有兩格佇列，丟格與 epoch 變更時停止出圖，重新收齊 16 格才恢復；兩個正常視窗逐點符合 batch。

- 2026-11-18 [正常 _006 RX START](../results/ps_generated_joint_preparation_001/NORMAL_006_RX_START_OBSERVATION_001.json) 在 RF 第 73947 拍回報運行中、零錯誤，第 117738 拍完成讀回並退役。後續重疊與 STOP 待驗。[AGC 原增益基準](../results/r0_frontend_gain_ab_004/BASELINE_REPRODUCTION_001.json) 的 PSS／SSB 與封存逐位元相同，固定組執行中。

- 2026-11-18 [固定增益首格同窗比較](../results/r0_frontend_gain_ab_004/FIXED_FRAME_01_WINDOW_OBSERVATION.json) 以 1,096 筆同一 ADC 拍與時戳比較 symbol index 2；CFR 殘差 19.29%→1.05%，兩組 DMRS 保留樣本同方向。[RXM1 時間來源核對](../results/streaming_doppler_window_001/MAINLINE_METADATA_ADMISSION_001.json) 解回 24 個 FCS／兩格並證明舊 tick 來自仿真計數，_005 計畫與 _006 均缺 RF timestamp／phase 來源。

- 2026-11-19 [正常 _006 首個 RX token／TX MAC](../results/ps_generated_joint_preparation_001/NORMAL_006_TX_INGRESS_OBSERVATION_001.json) 記錄 ADC 第 218855 拍後 5 ns 開始 TX，前 10/140 個完整封包逐位元核對。DAC／RX FFT 重疊、兩格及 STOP 待驗。

- 2026-11-19 [聯測 _006 重疊](../results/ps_generated_joint_preparation_001/NORMAL_006_OVERLAP_OBSERVATION_001.json) 已核對 631 個 FFT 事件及 13,745 筆連續 DAC 樣本。[packet-sync 時戳候選](../results/rf_window_provenance_001/WRITE_TIME_REPLAY_004.json) 重放 57,835 筆寫入和 28 個窗標記。[固定增益第二窗](../results/r0_frontend_gain_ab_004/FIXED_FRAME_11_WINDOW_OBSERVATION.json) 的 1,096 筆 I/Q 與基準逐位元相同。

- 2026-11-19 [聯測 _006 RX 首格](../results/ps_generated_joint_preparation_001/NORMAL_006_RX_GRID_1_OBSERVATION_001.json) 自實際 XGMII 12 片／97,440 B 逐位元重組。[BRAM 到 AXIS](../results/packet_sync_axis_write_time_001/RECEIPT.json) 核對 30,946 筆來源標記，[重疊修復](../results/ssb_overlap_write_tags_001/RECEIPT.json) 保留 30,948 筆含重送資料的時戳。[固定增益雙終態](../results/r0_frontend_gain_ab_004/RECEIPT.json) 封存[重新擷取實際 FFT 刺激](../results/r0_fixed_gain_fft_mac_preparation_001/INPUT.json)，首格 10,401 筆 I/Q 改變、第二格全同。

- 2026-11-19 [固定增益實際 MAC CFR／CRC 對照](../results/r0_fixed_gain_fft_mac_preparation_001/ACTUAL_MAC_GAIN_COMPARISON_001.json) 的首格殘差 19.29%→1.07%，兩組都獨立 CRC 2/2 且還原相同 TB／JPEG。[正常 _006 DAC 格間控制](../results/ps_generated_joint_preparation_001/NORMAL_006_DAC_FIRST_TRANSITION_001.json) 核對連續 137,188 拍，均吻合至首個 LAST／trigger 後。

- 2026-11-19 [FFT／MAC 時戳](../results/fft_window_write_tags_001/RECEIPT.json) 逐筆比對 30,948 個標記，並在[原版 Host 接收器](../results/fft_window_write_tags_001/HOST_TAG_REPLAY_001.json) 恢復兩個模型寫入時戳。[聯測兩格 RX](../results/ps_generated_joint_preparation_001/NORMAL_006_RX_GRID_2_OBSERVATION_001.json) 逐位元相同，[TX END](../results/ps_generated_joint_preparation_001/NORMAL_006_TX_END_OBSERVATION_001.json) 已確認 140 封包與兩格輸入。

- 2026-11-19 [正常 _006 完整聯測](../results/ps_generated_joint_xsim_006/RECEIPT.json) PASS。140 TX 封包、247,552 連續 DAC 樣本、16,538 重疊事件、兩格 RX 與最後 TERM 後 STOP 均核對。[整板 _005](../results/ps_generated_board_synth_005/SYNTH_PHASE.txt) 已進入 synth_1。

- 2026-11-19 [整板 _005 實際 LDPC 子 IP](../results/ps_generated_joint_preparation_001/BOARD_005_LDPC_CHILD_COMPLETED_001.json) 產出 DCP，零錯誤。[ADC／DAC 及 reset 線圖核對](../results/ps_generated_joint_preparation_001/BOARD_005_RX_TAG_CLOCK_BOUNDARY_001.json) 對應兩個時鐘輸出及三個 RX reset。[時戳暫存器間時序](../results/packet_sync_write_time_phys_003/RECEIPT.json) 在 4.069 ns 為 setup +1.178 ns、hold +0.047 ns，理想化輸入埠 hold −0.080 ns。

- 2026-11-19 [ADC 本地三 reset 世代](../results/rx_tag_lifetime_001/RECEIPT.json)、[停鐘恢復](../results/rx_tag_lifetime_clock_pause_001/RECEIPT.json) 及[無效時戳欄位](../results/rx_write_tag_context_002/RECEIPT.json) 均在隔離仿真通過。九個原版 FFT 視窗／SOF 關聯維持，板級 drain 和時脈待驗。

- 2026-11-19 [RX 排空定向驗證](../results/rx_pipeline_drain_witness_001/RECEIPT.json)及[原版 router／FFT 重放](../results/rx_pipeline_drain_full_replay_002/RECEIPT.json)通過。30,948 對輸入、2 次觸發／LAST、兩格位元組一致及 24 FCS。188,249 個無握手週期仍有未退役資料。[初次測試台編譯失敗](../results/rx_pipeline_drain_full_replay_001/RECEIPT.json)保留。

- 2026-11-19 [板級 RX 排空接線與新包裝](../results/rx_clock_drain_board_mount_005/RECEIPT.json)完成，六條接線、原 AXI Stream 與 PS 位址核對。[生成包裝 XSim](../results/rx_clock_drain_board_mount_005/generated_leaf_xsim/RECEIPT.json)通過 15,474 對 SSB、12,180 筆 FFT 回程及 reset。[舊包裝誤用](../results/rx_clock_drain_board_mount_004/RECEIPT.json)封存。時戳接入待做。

- 2026-11-19 [SSB BRAM 寫入標記](../results/rx_board_write_tag_source_001/RECEIPT.json) 57,835 寫入和 30,946 AXI 標記完全吻合。[時戳路由修正與定向 XSim](../results/rx_board_write_tag_mounts_002/RECEIPT.json) 四格通過，一格發布、三格抑制。[板級 SSB v1.3 與時戳接線](../results/rx_board_write_tag_board_001/RECEIPT.json) 已生成，資格閘預設 0。

- 2026-11-19 [同輪 BRAM→router→FFT→MAC 時戳](../results/rx_board_write_tag_full_replay_002/RECEIPT.json) 通過，兩格逐位元組吻合、24 FCS。[TX 緩衝逐拍等價](../results/tx_grid_bram_validation_001/RECEIPT.json)、[完整 TX owner BRAM 與零迴路](../results/tx_owner_bram_ooc_004/RECEIPT.json) 通過。[合併隔離板級來源](../results/rx_time_tx_bram_board_001/INPUT.json) 已備妥，整板待驗。

- 2026-11-19 [合併整板預檢](../results/ps_generated_board_synth_preflight_006/RECEIPT.json) PASS，合併整板與正常聯測已啟動。正常 _007 [XSim 路徑隔離失敗](../results/ps_generated_joint_xsim_007/RECEIPT.json)。[正常 _006 來源綁定恢復](../results/rx_time_tx_bram_preparation_001/NORMAL_007_LIBRARY_RECOVERY/AUDIT.json) 核對 110 個描述項目，保留原收據。正常 _008 使用新的 XSim 工作庫。

- 2026-11-19 [合併 ATB 編譯與接點](../results/rx_time_tx_bram_preparation_001/ATB_004/COMPILE_BINDING_RECEIPT.json)通過。正常 _008 已完成 TX 前置，ATB _004 進入波形模擬。[隔離繞線種子檢核](../results/rx_time_tx_bram_preparation_001/ROUTE_002_SEED_GATE_REVIEW.json)在合併整板未交付 DCP 時維持等待。

- 2026-11-19 [合併整板 _006 合成](../results/ps_generated_board_synth_006/RECEIPT.json)通過，已啟動[補參考時鐘的隔離實作](../results/rx_time_tx_bram_preparation_001/ROUTE_002_CLOCKS/PLAN.json)。[RX 診斷保留](../results/rx_time_tx_bram_preparation_001/RX_PROBE_RETENTION_DELTA_001.json)與[局部時序](../results/rx_time_tx_bram_preparation_001/RX_PROBE_ROUTE_REPORT_REVIEW_001.json)已複核，3120／3120 網路繞線。診斷 XSim _001 和佈局 _001 的失敗收據已保存，佈局 _002 的原報表以唯讀方式複核。

- 2026-11-19 [實作前參考時鐘傳播](../results/rx_time_tx_bram_preparation_001/BOARD_CLOCK_COVERAGE_002.json)：新副本 no_clock 52,167→8，餘 8 是 PS8 的 EMIO 時鐘腳位。已啟動 impl_1。

- 2026-11-19 [整板剩餘約束](../results/rx_time_tx_bram_preparation_001/BOARD_ROUTE_RESIDUAL_CONSTRAINTS_002.json)確認八個 PS8 EMIO 無 PL 負載，兩條 register slice scope 警告對應空 XDC。[最佳化查核](../results/rx_time_tx_bram_preparation_001/BOARD_OPTIMIZATION_AUDIT_002.json)固定時鐘與 TX BRAM WEA 邏輯。[正常前段](../results/rx_time_tx_bram_preparation_001/ps_generated_joint_xsim_008_TRACE_002/RECEIPT.json)與[ATB 前段](../results/rx_time_tx_bram_preparation_001/ps_generated_joint_atb_xsim_004_TRACE_002/RECEIPT.json)均保留逐資料比對。

- 2026-11-19 [整板實際繞線時序](../results/rx_time_tx_bram_preparation_001/BOARD_NATIVE_ROUTE_TIMING_002.json) WNS −7.255 ns。[正常首 RX 格](../results/rx_time_tx_bram_preparation_001/ps_generated_joint_xsim_008_RX_001/RECEIPT.json) 97,440 B 與同輪 FFT 及原參考相符。[ATB _004 終態複核](../results/rx_time_tx_bram_preparation_001/ATB_004/STOP_FAILURE_AUDIT.json)保留復鐘斷言失敗，[watchdog CDC 修正版](../results/rx_time_tx_bram_preparation_001/WATCHDOG_CDC_001/ACCEPTANCE.json)通過兩個隔離停鐘案例。

- 2026-11-19 [整板 _002 終態](../results/ps_generated_board_route_002/RECEIPT.json)全部可繞線網路完成，[bus skew](../results/ps_generated_board_route_002/BUS_SKEW_ROUTE.rpt) 101 條達標；[CDC](../results/ps_generated_board_route_002/CDC_ROUTE.rpt)有 908 條 Critical 報表項目，setup 仍為 −7.255 ns。

- 2026-11-19 [正常 _008 終態](../results/ps_generated_joint_xsim_008/RECEIPT.json) 通過兩格 RX、247,552 連續 DAC 樣本與 STOP。[PFS CDC 五案](../results/ps_pfs_startup_cdc_xsim_synth_001/RECEIPT.json) 和[MAC CDC 十三案](../results/ps_mac_rx_status_cdc_synth_002/RECEIPT.json) 隔離通過。[整板 _007 生成接點](../results/ps_generated_board_synth_preflight_007/RECEIPT.json)已核對。[整板合成計畫](../results/rx_time_tx_bram_preparation_001/CDC_BOARD_001/SYNTHESIS_PLAN.json)與[正常 _009 計畫](../results/rx_time_tx_bram_preparation_001/CDC_BOARD_001/JOINT_NORMAL_PLAN.json)已執行。

- 2026-11-19 [基線同域 setup 三組](../results/rx_time_tx_bram_preparation_001/BOARD_INTRA_CLOCK_TIMING_BASELINE_002.json) 合計 8,776。[PFS 8 ns 五條獨立繞線](../results/ps_pfs_startup_timing_001/QA.json)通過，[_003 掛鉤](../results/rx_time_tx_bram_preparation_001/ROUTE_003/HOOK_INPUTS.json)待 _007 合成。[HWE 暫存寫入](../results/ps_hwe_packet_stage_retime_003/QA.json)通過 16 案與 768 位元使能核對。[RX 序號比較](../results/ps_rx_ordinal_timing_002/QA.json)通過 8,867 次同拍比對，兩個邏輯各減少 8 個 CARRY8。

- 2026-11-19 [TX 首故障同拍驗證](../results/ps_tx_fault_sequence_timing_001/QA.json) 31 輸出／724,899 拍，[隔離 RF 對照](../results/rx_time_tx_bram_preparation_001/TX_FAULT_SEQUENCE_TIMING_001/INTRA_RF_DELTA.json) 295→1。[PFS 生成子網表](../results/ps_pfs_synth_child_007_review_002/RECEIPT.json)通過，[_007 整板合成](../results/ps_generated_board_synth_007/RECEIPT.json)通過、[_003 繞線](../results/rx_time_tx_bram_preparation_001/ROUTE_003/PLAN.json)已啟動。[ATB _005 供料複核](../results/rx_time_tx_bram_preparation_001/ATB_005/SAVED_ADC_OFFERS.json) 288 組 exact，[_006 修正版](../results/rx_time_tx_bram_preparation_001/ATB_006/PLAN.json)已啟動。[_008 七份修正](../results/rx_time_tx_bram_preparation_001/TIMING_BOARD_001/PREFLIGHT_ACCEPTANCE.json)生成查核通過並啟動合成。

- 2026-11-19 [七份 _008 合成與 _010 實際編譯](../results/rx_time_tx_bram_preparation_001/TIMING_JOINT_001/ACTUAL_COMPILE_AND_ELABORATION.json) SHA 一致，[_003 最佳化約束](../results/rx_time_tx_bram_preparation_001/BOARD_OPT_PFS_CONSTRAINTS_003.json)已從 DCP XDC 核對。[_009 前段](../results/rx_time_tx_bram_preparation_001/ps_generated_joint_xsim_009_TRACE_001/RECEIPT.json) 18,238 DAC／1,550 FFT 重疊，仍在模擬。

- 2026-11-19 [生成 MAC 子網表接收狀態 CDC](../results/ps_mac_synth_child_007_review_001/RECEIPT.json)、[整板 _003 最佳化 CDC 報表](../results/ps_board_003_opt_cdc_review_001/RECEIPT.json)、[整板 _003 佈局時脈域與最差接點](../results/ps_board_003_placed_review_001/RECEIPT.json)、[PFS 原始 reset 隔離接點與七個停鐘案例](../results/ps_pfs_raw_lifetime_cdc_001/RECEIPT.json)、[正常 _009 首格 RX 同輪 FFT 至 MAC 位元組驗證](../results/rx_time_tx_bram_preparation_001/ps_generated_joint_xsim_009_RX_001/RECEIPT.json)。_003 佈局 setup −4.785 ns，繞線與復鐘收據待確認。PFS 修正版七案屬隔離測試。_009 驗證首格，未涵蓋全程 STOP。

- 2026-11-19 [整板 _003 實際繞線與 PFS 五條首級路徑](../results/ps_generated_board_route_003/RECEIPT.json)、[整板 _003 繞線同時鐘域與 CDC 對照](../results/rx_time_tx_bram_preparation_001/BOARD_SAME_DOMAIN_AND_CDC_DELTA_003.json)、[整板 _003 七個剩餘時序接點](../results/rx_time_tx_bram_preparation_001/BOARD_ROUTED_BLOCKER_PATHS_003.json)、[RXR FIFO 與 TX READY 的實際佈局約束](../results/ps_board_rxr_tx_ready_bounds_001/RECEIPT.json)、[整板 _008 七份 RTL 合成](../results/ps_generated_board_synth_008/RECEIPT.json)、[整板 _009 PFS reset 來源預檢](../results/ps_generated_board_synth_preflight_009/RECEIPT.json)。已啟動 [_004 繞線](../results/rx_time_tx_bram_preparation_001/ROUTE_004/PLAN.json), [_009 合成](../results/rx_time_tx_bram_preparation_001/PFS_BOARD_RAW_LIFETIME_001/SYNTHESIS_PLAN.json)。整板仍有 setup 違例，持續收斂。

- 2026-11-19 [正常 _009 進行中 MAC 兩格及 FFT 前段](../results/rx_time_tx_bram_preparation_001/ps_generated_joint_xsim_009_WIRE_002/RECEIPT.json)。24 片完整，27 FCS，FFT 24,286／24,360 筆已保存。完整 FFT 及 STOP 等待終態。

- 2026-11-19 [整板 _003 PFS recovery 的實際來源下降緣](../results/rx_time_tx_bram_preparation_001/BOARD_003_OWNER_FAULT_RECOVERY_EDGE_001.json)、[整板 _004 佈局前已套用精確跨域約束](../results/rx_time_tx_bram_preparation_001/BOARD_RXR_TX_PREPLACE_004.json)、[正常 _009 兩格 MAC 與同輪 FFT 全數比對](../results/rx_time_tx_bram_preparation_001/ps_generated_joint_xsim_009_RX_002/RECEIPT.json)。_004 繞線收據及 _009 正常 STOP 仍待終態。

- 2026-11-19 [正常 _009 完整資料及 STOP 驗收](../results/ps_generated_joint_xsim_009/RECEIPT.json)、[ATB _006 復鐘後 288 組 ADC 樣本與凍結驗收](../results/ps_generated_joint_atb_xsim_006/RECEIPT.json)、[整板 _003 實際 RF fault LUT 回授](../results/rx_time_tx_bram_preparation_001/BOARD_003_RF_OWNER_STICKY_MAPPED.json)、[整板 _003 RF 下降緣 recovery 精確範圍](../results/ps_board_003_rf_owner_recovery_review_001/RECEIPT.json)、[RXS1 狀態 bank 六案同拍與子合成使能檢查](../results/rx_time_tx_bram_preparation_001/RXS1_STATUS_TIMING_004/ACCEPTANCE.json)、[正常 _010 首格同輪 FFT 與 MAC 位元組比對](../results/rx_time_tx_bram_preparation_001/ps_generated_joint_xsim_010_RX_001/RECEIPT.json)。CDC 路徑證據來自隔離網表。新合併實作與整板終態待驗。

- 2026-11-19 [整板 _010 RXS1 來源預檢](../results/ps_generated_board_synth_preflight_010/RECEIPT.json)通過八份 RTL 與六份生成腳本。[整板合成計畫](../results/rx_time_tx_bram_preparation_001/RXS1_BOARD_TIMING_001/SYNTHESIS_PLAN.json)已啟動。

- 2026-11-19 [整板 _004 最終繞線](../results/ps_generated_board_route_004/RECEIPT.json)、[整板 _004 同域、CDC 與兩組 bus skew](../results/rx_time_tx_bram_preparation_001/BOARD_SAME_DOMAIN_AND_BUS_SKEW_DELTA_004.json)、[整板 _004 五條剩餘 setup 路徑](../results/rx_time_tx_bram_preparation_001/BOARD_004_RESIDUAL_DOMAIN_PATHS.json)、[整板 _009 PFS reset 修正版合成](../results/ps_generated_board_synth_009/RECEIPT.json)、[_009 生成 PFS 非同步接點與 TX LUT 保持證據](../results/ps_board_009_tx_owner_cone_review_001/RECEIPT.json)、[整板 _005 佈局前八條 RF recovery 範圍](../results/rx_time_tx_bram_preparation_001/BOARD_RF_FALL_PREPLACE_005.json)、[正常 _010 完整聯測及 STOP](../results/ps_generated_joint_xsim_010/RECEIPT.json)、[TX 中止 256 位 D 路徑與逐拍比對](../results/ps_tx_abort_bank_timing_002/RECEIPT.json)、[FCG1 CP400 14 案及準備訊號映射](../results/ps_fcg1_ready_timing_002/RECEIPT.json)。_005 繞線與 _011 生成來源預檢持續。

- 2026-11-19 [整板 _011 FCG1 與 TX 中止來源預檢](../results/ps_generated_board_synth_preflight_011/RECEIPT.json)通過九份 RTL 與七份生成腳本。[合成計畫](../results/rx_time_tx_bram_preparation_001/FCG1_TX_ABORT_BOARD_001/SYNTHESIS_PLAN.json)已啟動。

- 2026-11-19 [整板 _010 合成與 top 報告](../results/ps_generated_board_synth_010/RECEIPT.json)、[_010 生成 RX 子模組 RXS1 使能與資料路徑](../results/ps_board_010_rxs1_child_review_001/RECEIPT.json)、[正常 _011 編譯／展開九份 RTL](../results/ps_generated_joint_xsim_011/BOARD_RTL_BINDING.json)、[ATB _007 編譯／展開九份 RTL](../results/ps_generated_joint_atb_xsim_007/BOARD_RTL_BINDING.json)。正常 _011／ATB _007 已進入模擬，_005 繞線及 _011 整板合成仍在進行。

- 2026-11-19 [整板 _005 最終繞線、重置、CDC 與 bus skew](../results/rx_time_tx_bram_preparation_001/BOARD_SAME_DOMAIN_BUS_SKEW_RECOVERY_DELTA_005.json)、[整板 _005 原生報告與剩餘最差路徑](../results/rx_time_tx_bram_preparation_001/BOARD_005_NATIVE_ROUTING_REPORT_AUDIT.json)、[Stream Manager RX init 五案與映射後兩級 CDC](../results/rx_time_tx_bram_preparation_001/STREAM_MANAGER_RX_INIT_MAPPING_001/ISOLATED_ACCEPTANCE.json)。保留各輪模擬與合成收據，最差 setup、hold 及 scoped CDC 依各自報告解讀。

- 2026-11-19 [FCG1 生成 profile_ready 依賴](../results/ps_board_011_fcg_child_review_001/RECEIPT.json)、[TX 生成中止資料暫存器 256 位](../results/ps_board_011_tx_child_review_001/RECEIPT.json)、[_011 整板合成與 top 報告](../results/ps_generated_board_synth_011/RECEIPT.json)、[_005 MAC lifetime recovery 與 removal 實際路徑](../results/rx_time_tx_bram_preparation_001/MAC_PFS_RETAINED_LIFETIME_001/ROUTED_LIFETIME_PATHS.json)、[MAC 沿用 PFS 保持失效訊號五案及隔離映射](../results/ps_mac_pfs_retained_lifetime_001/RECEIPT.json)。_006 使用 _011 seed、沿用 _005 時脈與約束並已啟動；MAC 尚待生成整板綁定。

- 2026-11-19 [_006 起繞前重置與 CDC 範圍](../results/rx_time_tx_bram_preparation_001/BOARD_006_SCOPE_BEFORE_ROUTE.json)、[_014 生成板圖、wrapper 與 Stream Manager 原生子輸入](../results/ps_board_014_generation_verification_001/RECEIPT.json)。已啟動 _014 合成。歷程保留 [_012 原收據](../results/ps_generated_board_synth_preflight_012/RECEIPT.json)、[_013 原收據](../results/ps_generated_board_synth_preflight_013/RECEIPT.json)、[_014 原收據](../results/ps_generated_board_synth_preflight_014/RECEIPT.json)。

- 2026-11-19 [_006 與 _005 相同約束的整板繞線比較](../results/rx_time_tx_bram_preparation_001/BOARD_006_FINAL_TIMING_COMPARISON.json)、[_006 三個主時脈剩餘同域 setup](../results/rx_time_tx_bram_preparation_001/BOARD_006_SAME_CLOCK_RESIDUAL_PATHS.json)、[_006 PFS 保持事件的兩條下降緣 recovery](../results/ps_board_006_provider_edge_review_001/RECEIPT.json)、[_011 板版 ATB _007 完整復鐘驗收](../results/ps_generated_joint_atb_xsim_007/RECEIPT.json)、[_011 正常與 ATB 的 DAC 前 70,308 筆比對](../results/rx_time_tx_bram_preparation_001/BOARD_011_JOINT_001/BOARD_011_DAC_PREFIX_MATCH.json)、[_014 正常 _012 編譯與展開](../results/ps_generated_joint_xsim_012/BOARD_RTL_BINDING.json)、[_014 ATB _008 編譯與展開](../results/ps_generated_joint_atb_xsim_008/BOARD_RTL_BINDING.json)、[RX producer 私有 BRAM 寫入暫存器隔離驗收](../results/ps_rx_producer_registered_bram_001/RECEIPT.json)。整板 _006 時序仍未達標。新版 _014 整板合成與行為聯測待終態。

- 2026-11-19 [_011 板版正常收發與 STOP 終態](../results/ps_generated_joint_xsim_011/RECEIPT.json)、[_014 實際整板合成與頂層報告](../results/ps_generated_board_synth_014/RECEIPT.json)、[_014 PFS 原生子網表 raw 與 retained 扇入](../results/ps_board_014_pfs_child_review_001/RECEIPT.json)、[_014 MAC 原生子網表 retained 扇入與三級同步](../results/ps_board_014_mac_child_review_001/RECEIPT.json)、[_014 Stream Manager 原生子網表 RX 兩級與 TX 解碼](../results/ps_board_014_stream_child_review_001/RECEIPT.json)、[_015 生成日期誤判及 _016 BRAM 掛載](../results/rx_time_tx_bram_preparation_001/BOARD_016_RX_BRAM_001/GENERATION_DATE_AUDIT.json)、[_016 正常 _013 編譯與展開](../results/ps_generated_joint_xsim_013/BOARD_RTL_BINDING.json)、[_016 ATB _009 編譯與展開](../results/ps_generated_joint_atb_xsim_009/BOARD_RTL_BINDING.json)、[UDP/MAC HWE 四控制暫存字 19 案與隔離映射](../results/ps_hwe_control_stage_retime_001/RECEIPT.json)。[同約束 _014 繞線計畫](../results/rx_time_tx_bram_preparation_001/BOARD_014_015_ROUTE_001/014/PLAN.json) 已啟動。_016 合成與兩版四輪行為驗收仍在執行。

- 2026-11-19 [_014 原生佈局前時脈與範圍](../results/rx_time_tx_bram_preparation_001/BOARD_014_015_ROUTE_001/014/PRE_PLACE_SCOPE.json)、[_014 DAC 與 _014／_016 ADC 模擬前段](../results/rx_time_tx_bram_preparation_001/BOARD_014_015_ROUTE_001/BOARD_014_016_EXECUTION_PREFIX_001.json)、[TX fault epoch 逐拍與隔離繞線](../results/ps_tx_fault_epoch_timing_001/RECEIPT.json)、[_006 MTS B8、BUFGCE 與 MMCM 實際繞線](../results/ps_board_006_mts_clock_review_002/RECEIPT.json)、[Range–Doppler 滑動窗與兩格模型拒絕](../results/rd_sliding_window_001/RECEIPT.json)。[_014 MTS 專用路由獨立佈局計畫](../results/rx_time_tx_bram_preparation_001/BOARD_014_MTS_DEDICATED_001/PLAN.json)已啟動。整板 _014 繞線與 _016 合成仍在執行。

- 2026-11-19 [_014 MTS 專用時鐘設定獨立佈局終態](../results/ps_board_014_mts_dedicated_place_001/RECEIPT.json)、[_014 停鐘復鐘 _008 終態](../results/ps_generated_joint_atb_xsim_008/RECEIPT.json)、[_014 ATB 全部 DAC 與同版正常及 _011 比對](../results/rx_time_tx_bram_preparation_001/BOARD_014_015_ROUTE_001/BOARD_014_DAC_ATB_TERMINAL_PREFIX.json)。MTS 測試到佈局；正常 _012 比對為已寫出的前段。

- 2026-11-19 [_014 最終繞線、CDC 差異及相同約束比較](../results/rx_time_tx_bram_preparation_001/BOARD_014_015_ROUTE_001/014/FINAL_TIMING_COMPARISON.json)、[_016 整板合成終態](../results/ps_generated_board_synth_016/RECEIPT.json)、[_016 原生 RX BRAM 使能與位址](../results/ps_board_016_rx_child_review_003/RECEIPT.json)、[_016 原生佈局前時脈與範圍](../results/rx_time_tx_bram_preparation_001/BOARD_014_015_ROUTE_001/016/PRE_PLACE_SCOPE.json)、[_006 MTS 兩條實際時鐘網路局部重繞](../results/ps_board_006_mts_dedicated_route_001/RECEIPT.json)、[_014 provider 兩條下降沿與獨立重置](../results/ps_board_014_provider_edge_review_001/RECEIPT.json)、[_014 watchdog 最差兩條下降沿與獨立重置](../results/ps_board_014_watchdog_fall_review_001/RECEIPT.json)、[_017 整板掛載僅變更 TX／UDP](../results/ps_generated_board_synth_017/TX_UDP_MOUNT.json)、[_017 正常聯測實際編譯與展開](../results/ps_generated_joint_xsim_014/BOARD_RTL_BINDING.json)、[_017 ATB 聯測實際編譯與展開](../results/ps_generated_joint_atb_xsim_010/BOARD_RTL_BINDING.json)。_016 同約束繞線與 _017 整板合成及聯測仍進行。

## _014／_016 聯測與 PS8 到 PFS 重置時序

| 證據 | 結果 | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [_014 正常 FCG1／FFT／MAC 聯測與生命週期](../results/ps_generated_joint_xsim_012/RECEIPT.json) | PASS_COMBINED_NORMAL_WITH_BOARD_014_LIFETIME_AND_STREAM | 27225 | `4ffe2215b0185d63d6d7879954c5df868873d2ac1f7e747c6a936ae04c840271` |
| [_016 RX 暫存寫入版 ATB 停機聯測](../results/ps_generated_joint_atb_xsim_009/RECEIPT.json) | PASS_COMBINED_ATB_WITH_BOARD_016_REGISTERED_RX_WRITE | 24891 | `d55d76e7e1dc1b16dac5ca27f7b7108e53607cf06e7e3c7079a570f06c8cdc41` |
| [PFS 重置候選與原 RTL 的獨立 XSim 10/10](../results/ps_pfs_raw_reset_cdc_001/RECEIPT.json) | PASS_ISOLATED_PFS_RAW_RESET_XSIM | 7435 | `bea4539f87c68ba8956e5f4b8c6797ec04350b101ba82589781070168a76ddad` |
| [_014 PS8 reset 上升緣至 PFS 的四條 recovery 路徑](../results/rx_time_tx_bram_preparation_001/PFS_RAW_RESET_CDC_001/RAW_RESET_RECOVERY_AUDIT.json) | VERIFIED_BOARD_014_PFS_RAW_RESET_RISING_RECOVERY_PATHS | 1425 | `81f9faf5d9f0b16cabe1308d73c0341aa1a3ad0736ada5f72ec1a4c60c52ca28` |

## PFS 原生重置邊界、_016 時序與 _017 合成

| 證據 | 結果 | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [PFS 獨立合成完成，首次網表檢查失敗並保留](../results/ps_pfs_raw_reset_cdc_ooc_001/RECEIPT.json) | FAILED | 4168 | `f55ab6ead222ae269bd2e9b2673dc62b97300eb74c9b0c223b1ae4fd759302f2` |
| [PFS 本機網表初次複核身分檢查失敗並保留](../results/ps_pfs_raw_reset_cdc_ooc_review_002/RECEIPT.json) | FAILED | 2622 | `2a303ac2934ccbb9fec02eae5f18f8fe92d664996eae63c38a4951698ac7af89` |
| [PFS 原生同步器三組與暖重置路徑的時序複核](../results/ps_pfs_raw_reset_cdc_ooc_review_003/RECEIPT.json) | PASS_PFS_RESET_RECOVERED_NATIVE_TOPOLOGY_AND_SCOPE | 4471 | `0294916236a72f28ba7caf28210efddc0216456b7448cfc19e08ac19c3209f3e` |
| [PFS FDPE 暖重置保持原型 XSim 與 opt_design](../results/ps_pfs_warm_fault_storage_001/RECEIPT.json) | PASS_WARM_RESET_CLOCKLESS_PRESET_FEASIBILITY | 9164 | `9a27ac0c7de4f40e89030207eaafe3a9d83401baed82003eb1b750fa003d5325` |
| [_016 與 _014 同約束原生繞線時序比較](../results/rx_time_tx_bram_preparation_001/BOARD_014_015_ROUTE_001/016/NATIVE_TIMING_COMPARISON.json) | VERIFIED_BOARD_016_NATIVE_TIMING_WITH_SAME_CONSTRAINTS | 7327 | `89814e72cc593c8bf7a372933f833bf897d40c12b0d1c8e0e0874a38c33f9073` |
| [_016 TX lifetime armed 上升緣兩個 removal 端點](../results/rx_time_tx_bram_preparation_001/BOARD_014_015_ROUTE_001/016/NATIVE_ARMED_REMOVAL_AUDIT.json) | VERIFIED_BOARD_016_NATIVE_ARMED_BOTH_REMOVAL_ENDPOINTS | 1392 | `c473667895ec1f0ed2d5caaf3f67855537d43e59ea2706a8222f6af574ad4f31` |
| [_017 RX BRAM、TX epoch 與 UDP 合成終態](../results/ps_generated_board_synth_017/RECEIPT.json) | PASS_BOARD_SYNTH_NETLIST_REPORTS | 11212 | `fc6c1db215e1f099482402fb51dc98185c660bcb6c9c1abfca87bbf0462a687d` |
| [_016 正式繞線終態與 CDC 比較](../results/rx_time_tx_bram_preparation_001/BOARD_014_015_ROUTE_001/016/FINAL_TIMING_COMPARISON.json) | VERIFIED_BOARD_016_FINAL_TIMING_WITH_SAME_CONSTRAINTS | 11428 | `dd5722c77d35fabc3a9481baa049c72ac6910687b56ea198e265d33c53403eec` |

## PFS 歸因、_018 冷啟動回歸與 _019 修正

| 證據 | 結果 | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [_016 watchdog 第 3 位兩條不可達下降緣](../results/ps_board_016_watchdog_fall_review_001/RECEIPT.json) | VERIFIED_BOARD_016_WATCHDOG_FALL_ONLY_RETAINS_LIVE_CHECKS | 4496 | `64ba98d5129a8e536006bc7a716f419d66f4bfe264bf9d1af8a6e0fe796d81b7` |
| [_016 正常聯測兩格逐位元組吻合](../results/ps_generated_joint_xsim_013/RECEIPT.json) | PASS_COMBINED_NORMAL_WITH_BOARD_016_REGISTERED_RX_WRITE | 27225 | `35b85689273df561cafa506e91535cae474f18a8aab23e294283eed13d4fa6ca` |
| [_017 放置前 MTS 與兩組時序範圍核對](../results/rx_time_tx_bram_preparation_001/BOARD_017_IMPLEMENTATION_001/PRE_PLACE_AUDIT.json) | VERIFIED_BOARD_017_PRE_PLACE_MTS_AND_EXACT_RECOVERY | 3002 | `a0c6d546c8ca1e2fd4e6d74177ba863ec75e859a854f464cefccbac1a0f1510d` |
| [_017 原生繞線時序與連通](../results/rx_time_tx_bram_preparation_001/BOARD_017_IMPLEMENTATION_001/NATIVE_TIMING_AUDIT.json) | VERIFIED_BOARD_017_NATIVE_ROUTE_TIMING | 5955 | `57b5fe191b6b258acf0fb324bfee6286ea60b643aa865689aa262a8a280c42f0` |
| [_017 ATB 聯測通過](../results/ps_generated_joint_atb_xsim_010/RECEIPT.json) | PASS_COMBINED_ATB_WITH_BOARD_017_TX_UDP_AND_REGISTERED_RX_WRITE | 24902 | `0e9e4e4fdf63677747fca8f1f627b77dbfd0397899246504f12bfa14614a53b8` |
| [舊監測器的 snapshot_valid 逐時比對失敗](../results/ps_pfs_reset_attribution_001/RECEIPT.json) | FAILED | 5747 | `31077337501230d74bca29f9a5b223bf00735bc67ec7877f3b42d6a3d66c87a8` |
| [PFS 暖重置同步歸因與凍結前綴 15 案例](../results/ps_pfs_reset_attribution_002/RECEIPT.json) | PASS_PFS_WARM_RESET_ATTRIBUTION_OFFLINE | 9117 | `7d94648c0d86a1b49b63696e305a84da280a35a08573b116a8bd2f140effa937` |
| [TX／FFT PS→RF 啟動同步 6 案例](../results/ps_native_arming_cdc_001/RECEIPT.json) | PASS_NATIVE_RF_ARMING_CDC_ISOLATED | 9006 | `29280a23fe3bce437cb20b506dd88eb3e83bdcd4f5a1e0b2a2d628643d26a681` |
| [PFS UDP→RF 釋放與獨立 emergency 18 案例](../results/ps_pfs_rf_release_cdc_001/RECEIPT.json) | PASS_PFS_RF_RELEASE_ISOLATED | 9028 | `866804b4ddb19b2b511b144a283dfcdc814e8cd86508f1c394a00610934fed28` |
| [_018 僅更動兩份重置 RTL](../results/ps_generated_board_synth_018/RESET_MOUNT.json) | VERIFIED_BOARD_018_RESET_RTL_MOUNT | 4471 | `2a0fa70e6959ca5e83f79d894ae9d1104d8653339eb8de070b00a3dd79c07fde` |
| [_018 正常首輪模型 library 稽核失敗](../results/ps_generated_joint_xsim_015/RECEIPT.json) | FAILED | 15830 | `5c2fae1e5e6c15bcdc1a0a944fff9ea97a8f01564bf3b89fb513fd8aa7f5be66` |
| [_018 ATB 首輪模型 library 稽核失敗](../results/ps_generated_joint_atb_xsim_011/RECEIPT.json) | FAILED | 16525 | `1c42f6442a77b4b63c776a78d10faf354cc6c8247bedd9c54e6ce92cdb6813e5` |
| [_018 正常在 31.337403 微秒啟動錯誤](../results/ps_generated_joint_xsim_016/RECEIPT.json) | FAILED | 19029 | `e1b73914c1b5f86f4cd12fcbd70843dc36033888d6315add237d9cc6ac5f55e3` |
| [_018 ATB 在 290 ns 啟動錯誤](../results/ps_generated_joint_atb_xsim_012/RECEIPT.json) | FAILED | 19764 | `371f53486550732be3a201e4dbb47ebdafef90249ecc4b698be1f280a6d35e39` |
| [GSR 啟動與暖重置對照模擬](../results/ps_reset_gsr_guard_001/RECEIPT.json) | PASS_POWERUP_GSR_GUARD_DIFFERENTIAL_XSIM | 7396 | `dbc51af6c79741309028d379b082621889e45b20b85677a8382cc6090fbf528e` |
| [修正後原 normal 聯測前 45 微秒健康](../results/ps_reset_gsr_joint_normal_001/RECEIPT.json) | PASS_GSR_REPAIR_NORMAL_STARTUP_PREFIX | 19319 | `0ea7618ce745b5efc019edae5d64305e54cb8a69e69bb77b340c3cccc2a8dd85` |
| [修正後原 atb 聯測前 45 微秒健康](../results/ps_reset_gsr_joint_atb_001/RECEIPT.json) | PASS_GSR_REPAIR_ATB_STARTUP_PREFIX | 19656 | `ed02f85929d043ed11335343cfae64d7c625063213777af6cb304c15223a0895` |
| [_019 全域重置守衛掛載與其餘來源一致性](../results/ps_generated_board_synth_019/RESET_MOUNT.json) | VERIFIED_BOARD_019_GSR_RESET_RTL_MOUNT | 4465 | `1c75a8e1b4d49da76f24b39a1359ba0cdc10ab05f367a243e68ecd2f2f93af89` |
| [_019 正常聯測編譯、展開與 UNISIM 綁定](../results/ps_generated_joint_xsim_017/BOARD_RTL_BINDING.json) | VERIFIED_BOARD_019_GSR_RESET_RTL_COMPILE_AND_ELABORATION | 13673 | `911da03ee74763ac99f928e9a4f01e425487f9ed2c58fa6c662a4fa92307cfee` |
| [_019 ATB聯測編譯、展開與 UNISIM 綁定](../results/ps_generated_joint_atb_xsim_013/BOARD_RTL_BINDING.json) | VERIFIED_BOARD_019_GSR_RESET_RTL_COMPILE_AND_ELABORATION | 13676 | `2dccef0dd74c41584f9b0ac2cfe51e56ec35082dc04dc406adcbff0f79cd72e1` |

## _017 正式終態、重置與 SSB 窗口局部驗證、P3 接點

| 證據 | 結果 | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [_017 完整繞線報表與 MTS／時序範圍終態](../results/rx_time_tx_bram_preparation_001/BOARD_017_IMPLEMENTATION_001/FINAL_TIMING_AUDIT.json) | VERIFIED_BOARD_017_FINAL_ROUTE_AND_RETAINED_SCOPES | 2746 | `55e87a95ddc5c4a42a395339619d2e12475ced65acbe2153f5689edc4d5b7844` |
| [_017 watchdog 第 1 位的兩條不可達下降緣](../results/ps_board_017_watchdog_fall_review_001/RECEIPT.json) | VERIFIED_BOARD_017_WATCHDOG_FALL_ONLY_RETAINS_LIVE_CHECKS | 4496 | `c47553b804af214c980632308a2c5aae2a8e7c7946863e2e2b81bc837d98b041` |
| [_017 正常 TX／RX／FFT／MAC 聯測終態](../results/ps_generated_joint_xsim_014/RECEIPT.json) | PASS_COMBINED_NORMAL_WITH_BOARD_017_TX_UDP_AND_REGISTERED_RX_WRITE | 27236 | `fee5d1aa206535c0976e3b40857a3043b5183a6ea218c1234f9e86fe82f3d943` |
| [watchdog 冷清除與暖重置停止獨立驗證](../results/ps_watchdog_warm_reset_001/RECEIPT.json) | PASS_WATCHDOG_WARM_RESET_CAPTURE_ISOLATED | 9068 | `6c7d1763566f95db53501e1a16be90b3db4197849af500cab3ba891a6173e650` |
| [SSB 重疊計數預解碼逐週期等價與網表扇入](../results/ps_ssb_overlap_count_predecode_001/RECEIPT.json) | PASS_SSB_PREDECODE_CYCLE_EQUIVALENT_AND_MAPPED | 9293 | `3636ad606e94be3625f1d0fea38a07585ad2c945016db76b824535d51386e16e` |
| [P3 MAC 相關的三組實際 net segments](../results/p3_mac_handshake_segments_001/QA.json) | VERIFIED_THREE_MAC_RELATED_NET_SETS_ORIGINAL_SCALARS_UNRESOLVED | 5703 | `efdb4393c0475fa18bb4d7da7415a64765417520c4fb86ec8b87be91559abd8c` |

## _019 reset 綜合來源與 PFS／DAC 故障聯測

| 證據 | 結果 | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [_018 合成後退件，TX 子模組重用 FFT 本機快取](../results/ps_generated_board_synth_018/RECEIPT.json) | FAILED | 11218 | `a8ded02b7081f7d47a7c4bdc1d3b06975cdcc9a0f344cdec438a99dcc91cfa87` |
| [_019 TX／FFT reset 子網表與本機快取來源核對](../results/rx_time_tx_bram_preparation_001/BOARD_019_IMPLEMENTATION_001/CACHE_PROVENANCE.json) | VERIFIED_BOARD_019_TX_FFT_LOCAL_CACHE_NETLIST_IDENTITY | 3330 | `42836185694718bf70c388064e05e43c24bf83b9b4d9ade88d19e9bfa410c625` |
| [watchdog 聯測首次展開使用舊 PFS 模組名](../results/ps_watchdog_warm_reset_pfs_001/RECEIPT.json) | FAILED | 4194 | `35c94a4e52e7146c25a4d38566e10b26b60398902dd60783c2a99ac7a39b791a` |
| [watchdog 候選接 _019 PFS／DAC 界線，四種停鐘停止事件](../results/ps_watchdog_warm_reset_pfs_002/RECEIPT.json) | PASS_WARM_WATCHDOG_WITH_BOARD_019_PFS_AND_DAC_STOP | 7591 | `8d806c773716e606d2c4298159ca373c372865fe57133eac6787ea61050c2403` |

## _019 綜合終態複核與離線實作

| 證據 | 結果 | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [_019 原綜合收據的快取日誌審查退件](../results/ps_generated_board_synth_019/RECEIPT.json) | FAILED | 11218 | `4a2dc381202b102a35c611edec2a7f72684f0827a08301353f932eb8c5aa8330` |
| [_019 整板綜合來源複核及三份實際載入 reset 子網表](../results/rx_time_tx_bram_preparation_001/BOARD_019_IMPLEMENTATION_001/SYNTHESIS_REVIEW.json) | VERIFIED_BOARD_019_SYNTHESIS_WITH_LOCAL_RESET_CACHE | 20487 | `a29990c9feebbab3636a3c99ce1991e99c9e95b0f45a34f2becc7aa960e28444` |
| [_020 watchdog 和 SSB 候選與 _019 BD／綜合子模組對應](../results/rx_time_tx_bram_preparation_001/BOARD_020_TIMING_001/DELTA_BINDING.json) | VERIFIED_BOARD_020_WATCHDOG_SSB_DELTA_INPUTS | 6805 | `e5637e58ad1bc7e50d308f0b50ed299f739fa5da29667c3c30e148eb6cd14763` |
| [_019 離線實作輸入複本與綜合種子](../results/ps_generated_board_route_019/IMPLEMENTATION_INPUT.json) | VERIFIED_LOCAL_SYNTH_NETLIST_SEED | 663 | `6e54cdc7f3d66b1c36d037f02b1705b9486c38f11f67adfe1aea665cd84a53e2` |

## _019 佈局前 reset、程序中止與合成 Range–Doppler 網頁

| 證據 | 結果 | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [_019 佈局前 40 項 reset timing 核對](../results/rx_time_tx_bram_preparation_001/BOARD_019_IMPLEMENTATION_001/PRE_PLACE_AUDIT.json) | VERIFIED_BOARD_019_PRE_PLACE_RESET_SCOPES | 2885 | `8bcf3261fff433812a6075d97e60c387c53460dcb9bc936fab95cd056e8e2d9a` |
| [_019 初次實作於 placement 遭 SIGTERM](../results/ps_generated_board_route_019/RECEIPT.json) | FAILED | 4324 | `e260e4a4424f477c9315016569070be5a3fe1e0925c9ec7cafb19bd69bad75ec` |
| [_019 初次正常聯測遭 SIGTERM](../results/ps_generated_joint_xsim_017/RECEIPT.json) | FAILED | 19062 | `6f55ba9e1b68f67442b33f6cfd14c8bc946deeb018ac3adda3cfe116f50723cb` |
| [_019 實作補跑目錄命名退件](../results/ps_generated_board_route_019_recovery_001/RECEIPT.json) | FAILED | 3043 | `85c452f9bf2610b73d26ceeb5004a62106462f4bf8fb4a51c029bd77acab142d` |
| [_019 實作補跑採用原綜合種子](../results/ps_generated_board_route_020/IMPLEMENTATION_INPUT.json) | VERIFIED_LOCAL_SYNTH_NETLIST_SEED | 663 | `ad55309eaf823bfbcb5f297532f28d0f31089f34f4295827b468b698cacfbff7` |
| [Range–Doppler 網頁候選補丁與 42 項回歸](../results/range_doppler_dashboard_preparation_001/PATCH_QA.json) | VERIFIED_ISOLATED_REVIEWED_CFR_DASHBOARD_PATCH | 5926 | `352cd889d397cf1fd0b1b78cee6d292ec045cd1accab1cb7530f94fb6f2ad54b` |
| [Chrome 合成 RD 峰值、過期與錯誤 raw 身分](../results/range_doppler_dashboard_preparation_001/candidate/results/QA_RUN_003/QA.json) | PASS_SYNTHETIC_REVIEWED_CFR_DASHBOARD | 2023 | `f97b25f28dbab2f4c73b6fbb1bc12de0ada4d61af34e9ac2e9f9effbded00b74` |

## _019 ATB 完整終態

| 證據 | 結果 | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [_019 ATB 聯測終態](../results/ps_generated_joint_atb_xsim_013/RECEIPT.json) | PASS_COMBINED_ATB_WITH_BOARD_019_GSR_RESET_CDC | 24885 | `bce576ef19a13dd77f8fbcc7909f47b13e761e14c4641fb7f987cf0a44d00cc5` |
| [_019 ATB 與 _017 六份資料 SHA 對比](../results/rx_time_tx_bram_preparation_001/BOARD_019_JOINT_001/ATB_FINAL_AUDIT.json) | VERIFIED_BOARD_019_ATB_AND_SIX_BYTE_IDENTICAL_ARTIFACTS | 5078 | `9702e7304d54d3e7818700eeadc96ffba7e4ffbd0b02d5fd713a83b63c63d53a` |

## _019 重現核對與 Range–Doppler 保存來源

| 證據 | 結果 | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [_019 補跑佈局前 14 份表格重現](../results/rx_time_tx_bram_preparation_001/BOARD_019_IMPLEMENTATION_RECOVERY_002/PRE_PLACE_REPEAT_QA.json) | VERIFIED_019_RECOVERY_PRE_PLACE_14_BYTE_IDENTICAL_REPORTS | 10035 | `b114a11668fcc66dc4b894649dc565cd815b26ca46ec955eb3049b9105e63456` |
| [P3 與 R0 保存來源的實際 Chrome JPEG／RD 回歸](../results/range_doppler_dashboard_preparation_001/candidate/results/QA_SAVED_REPLAY_001/QA.json) | PASS_RD_DASHBOARD_P3_AND_R0_SAVED_SOURCE_BOUNDARIES | 5962 | `4021d94f4f55655a0e359e067908aedd327f98c6cae80e4026cb6f039758f51c` |
| [P3／R0／板模 RXM1 時間與相位標記核對](../results/range_doppler_dashboard_preparation_001/SAVED_TIMING_QA.json) | VERIFIED_SAVED_REPLAY_WIRE_AND_RD_SOURCE_QUALIFICATION | 6238 | `89b2f618dc1e0b40254b535c97f5b593536ab16d2d81ed6ad5f72c1544076edf` |

## _020 隔離來源與下一版的時序選擇

| 證據 | 結果 | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [_020 來源複本與兩項精確 RTL 差異](../results/ps_generated_board_synth_preflight_020/RECEIPT.json) | VERIFIED_BOARD_020_ISOLATED_SOURCE_CLONE | 5130 | `3c053be9e56c6d279ff2df1d29b2806a14fd9620cacf57d7ff53b8c31107f036` |
| [_017 正式繞線報告解析，watchdog／SSB 對應違例](../results/rx_time_tx_bram_preparation_001/BOARD_020_TIMING_001/TIMING_REFERENCE_017.json) | VERIFIED_ROUTED_PATHS_FOR_BOARD_TIMING_DELTAS | 12647 | `7c5add28bc700d73c936e4124677bda34b50dd51dfe219e45dffb46ab00da6a6` |
| [_020 綜合腳本與 native reset 快取查證的參考驗證](../results/rx_time_tx_bram_preparation_001/BOARD_020_TIMING_001/REFERENCE_FORM_QA.json) | VERIFIED_BOARD_020_SYNTHESIS_FORM_ON_ROUTED_017_REFERENCE | 9520 | `a59b0ef62cbaed1efad2004128d1c6b3d1463e7804917872e052ab11ba0901d4` |

## A53 BSP 與 _019 靜態介面

| 證據 | 結果 | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [config009 A53 與 _019 的靜態介面](../results/ps_config009_preparation_001/BOARD019_STATIC_BINDING_QA.json) | VERIFIED_A53_CONFIG009_STATIC_BINDING_TO_BOARD_019 | 7336 | `30daf5c802bef48d5133cd27e55449614aa757b13f6092c561aebbaa87519ed1` |

## _019 整板繞線終態及修正選擇

| 證據 | 結果 | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [_019 route_020 整板繞線、post-route reset 與詳細報表](../results/ps_generated_board_route_020/RECEIPT.json) | PASS_BOARD_ROUTE_REPORTS | 8298 | `6650a818f65c628df3580903fe61a9372a30f7f353c077fc67116c9dfd315c3e` |
| [_019 正式時序的候選路徑初篩](../results/rx_time_tx_bram_preparation_001/BOARD_020_TIMING_001/TIMING_SELECTION_019.json) | VERIFIED_ROUTED_PATHS_FOR_BOARD_TIMING_DELTAS | 6609 | `5d20618fb49c617b0303d77cda72553a1da0a95f83a62603980a8f3bf7d2aa69` |

## _019 定向恢復檢查與 _020 綜合選擇

| 證據 | 結果 | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [_019 bit6／bit0 的確切下降緣與兩項 RTL 定向量測](../results/ps_board_019_sticky_fall_review_001/RECEIPT.json) | VERIFIED_019_BIT6_TX_AND_BIT0_PFS_MONOTONE_RECOVERY | 4463 | `1f4e1da7331709056eef1d28e7ebddc31220d21a4c061d9ea365cfb416ca4a7a` |
| [_020 依四條實測負裕量選定暖重置 RTL](../results/rx_time_tx_bram_preparation_001/BOARD_020_TIMING_001/SYNTHESIS_PLAN.json) | ARMED_ISOLATED_WARM_RESET_SYNTHESIS | 235086 | `aec08b33c7fa74b216afde31a8b7f3680e01968bac1af963d2de827884396007` |


## _019 剩餘 CDC 核對與 _020 實作準備

| 證據 | 結果 | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [_020 實作前後的四條 watchdog 下降緣核對](../results/rx_time_tx_bram_preparation_001/BOARD_020_IMPLEMENTATION_001/HOOK_INPUTS.json) | VERIFIED_020_HOOKS_AGAINST_ROUTED_019_SCOPE_TABLES | 98068 | `6ad233a44f604b0e396532d4d92cdf1a3c2e1ad94745aae92da3043b87a1150a` |
| [_019 剩餘 CDC 與側資訊相位模擬的封存驗收](../results/ps_board_019_cdc_cached_review_001/RECEIPT.json) | VERIFIED_BOARD_019_CDC_AND_PULSE_FROM_COMPLETED_TOOLS | 2975 | `ddce6d3f3a27d3ccffd7544ef014576322598424870caed1bd94b662d5fccd7f` |
| [_019 ctrl owner 與兩組同步器的繞線證據](../results/ps_board_019_cdc_cached_review_001/ROUTED_QA.json) | VERIFIED_019_RESIDUAL_CTRL_AND_STREAM_CDC_OBSERVATIONS | 14453 | `6276852679f318ae95366b702c45e100e85d111fa0b5660fbd0f213fe7df94d4` |
| [_019 側資訊原同步器的 128 筆相位測試](../results/ps_board_019_cdc_cached_review_001/PULSE_QA.json) | VERIFIED_019_SIDE_INFORMATION_PULSE_LOSS_XSIM | 1874 | `bf592b7bea69a05bfde0c195e28e4dc451bd3dad80cead1ff05fbba81525c88f` |
| [_019 側資訊 UDP 握手接點與標記核對](../results/rx_time_tx_bram_preparation_001/BOARD_019_SIDE_INFO_PULSE_001/UDP_ACCEPTANCE_BOUNDARY_QA.json) | VERIFIED_019_SIDE_INFORMATION_UDP_ACCEPTANCE_BOUNDARY | 4121 | `a7691c710399e59a84ebc0a63263a717cdf78cb162a6d4925d623d6ce0952b45` |

Vivado 與 XSim 先完成查詢和模擬，Python 驗收程序因模組搜尋路徑退出。已用封存的工具輸出補做驗收。兩筆原始收據保存在 `results/ps_board_019_residual_cdc_review_001` 和 `results/ps_board_019_side_info_pulse_001`。


## _019 正常聯測與側資訊消費驗證

| 證據 | 結果 | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [_019 正常整輪聯測終態](../results/ps_generated_joint_xsim_018/RECEIPT.json) | PASS_COMBINED_NORMAL_WITH_BOARD_019_GSR_RESET_CDC | 27481 | `ae940a2e4425d897edfe9633387e4b0d3e84ba7c164d5512f6e7432deb310b00` |
| [_019 與 _017 正常聯測的 14 份輸出](../results/rx_time_tx_bram_preparation_001/BOARD_019_JOINT_RECOVERY_001/NORMAL_FINAL_AUDIT.json) | VERIFIED_BOARD_019_NORMAL_AND_14_BYTE_IDENTICAL_ARTIFACTS | 9856 | `46bf9c9daad4f06c7ce00ce61bc3ce0a4029790ded3bb81bc23679abc6b8fcae` |
| [_019 側資訊逐筆完成事件與原分片器聯測](../results/ps_board_019_side_info_completion_001/RECEIPT.json) | VERIFIED_019_SIDE_INFO_SLOT_COMPLETION_WITH_ACTUAL_FRAGMENTER | 7783 | `296100a943ead0e538fcca257e7f48bc8b2cd70f6937459f718e85a1dbf3479c` |


## _020 綜合補驗與實作啟動

| 證據 | 結果 | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [_019 原 ADC Packetizer 背壓與 TLAST](../results/ps_board_019_side_info_producer_002/RECEIPT.json) | VERIFIED_019_ORIGINAL_SIDE_INFO_PACKETIZER_HANDSHAKE | 9388 | `c13b1c939775345365e4380977fb2dd5f7755263d8542fd65449039cebfdbd5a` |
| [_020 整板綜合的獨立快取補驗](../results/rx_time_tx_bram_preparation_001/BOARD_020_IMPLEMENTATION_002/SYNTHESIS_REVIEW.json) | VERIFIED_BOARD_020_SYNTHESIS_WITH_TIMESTAMP_NORMALIZED_CACHE | 21127 | `c22635738072666bbb5a680829ea17f79cd0410f5fc2abdd884fc57ef0ee81d3` |
| [_020 子網表暖重置事件的保留電路](../results/rx_time_tx_bram_preparation_001/BOARD_020_IMPLEMENTATION_002/WATCHDOG_MAPPED_QA.json) | VERIFIED_020_MAPPED_RETAINED_WARM_RESET_EVENTS | 2738 | `b0969aa4d496e89437f0c36bb0afa6732c32dd075dc1007a7f7de46765fee1a0` |
| [_020 實作計畫已用原綜合 DCP 啟動](../results/rx_time_tx_bram_preparation_001/BOARD_020_IMPLEMENTATION_002/PLAN.json) | ARMED_BOARD_020_OFFLINE_IMPLEMENTATION | 245640 | `05f729b5f6f99cf3d9b7a42a89a1605c3e1b72552a600b37071ce96188c944da` |

`_020` 原綜合收據保留，Python 快取比對只差 EDIF written 時間。補驗重用原 Vivado DCP 與報表。原 ADC Packetizer 第一次 elaboration 缺 AXI infrastructure 模擬庫，已在新目錄補齊並驗收。


## _020 放置及側資訊身分與仲裁驗證

| 證據 | 結果 | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [_020 放置前 watchdog 與 reset 檢查](../results/rx_time_tx_bram_preparation_001/BOARD_020_IMPLEMENTATION_002/PRE_PLACE_QA.json) | VERIFIED_020_PREPLACE_SCOPED_WATCHDOG_AND_RESETS | 2878 | `18236eb7959e9e08bc89710456d9bf926e846365f8f13e323fa69bdc4231334a` |
| [_019 側資訊來源身分與封包雙時脈搬運](../results/ps_board_019_side_info_tagged_002/RECEIPT.json) | VERIFIED_019_SIDE_INFO_TAGGED_PACKETIZER_DUAL_CLOCK_CDC | 9337 | `817800a5ce4e6c0acf932e16f06fc22ffa169495e416466007f2da3efed7af93` |
| [_020 原仲裁器、加寬仲裁器與 TLAST 鎖定對照](../results/ps_board_020_side_info_arbiter_compare_002/RECEIPT.json) | VERIFIED_020_ORIGINAL_AND_TAGGED_ARBITER_PACKET_ORDER_COMPARISON | 7905 | `73394c8adf08de292071eb1d8e7992d90980e5f65b3a0720a06b65ee547fef92` |

保留第一次 tagged 測試的 XPM S-4、S-6、S-7 斷言收據。第二輪以 wrapper 檢查重置清空、FIFO 忙碌、溢位和空讀。仲裁對照使用原 2-bit、87-bit 原設定與 87-bit TLAST 鎖定。先前提早換流的模擬收據也保留。


## _020 正式繞線、ADC 定向查詢與 UDP 有界封包

| 證據 | 結果 | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [_020 整板繞線與正式時序報表](../results/ps_generated_board_route_021/RECEIPT.json) | PASS_BOARD_ROUTE_REPORTS | 7768 | `56f1c2ef51071b14bed3cd295205b9712e177a07395ac0ae9e1ca2586579652f` |
| [_020 ADC 828 個端點與重置 cone](../results/ps_board_020_routed_adc_review_001/RECEIPT.json) | VERIFIED_020_ROUTED_ADC_ENDPOINTS_AND_RESET_CONES | 4449 | `c909b245eb91a2c4013c59b3d8f0ffd6432e7f77bfb2a525bf4a52f1fa0838e7` |
| [原 UDP 格式化 RTL 逐拍重放](../results/ps_board_020_udp_formatter_replay_001/RECEIPT.json) | VERIFIED_020_ACTUAL_UDP_DATAGRAM_CONTENT_FROM_ACCEPTED_ARBITER_REPLAY | 7796 | `bb6743a03af1de045e0141930daa1fd67149460cef4a16419e831af02b88c7eb` |
| [有界側資訊封包與原 UDP 串接](../results/ps_board_020_side_info_commit_001/RECEIPT.json) | VERIFIED_020_BOUNDED_SIDE_INFO_ADMISSION_WITH_GENERATED_UDP | 7694 | `e1f4bdeda64d52624a7fe3b0b411f39349f176d356f027d9f2906adb03dcdc4e` |
| [_020 drain 事先計數逐週期驗證](../results/ps_board_020_rx_drain_ahead_003/RECEIPT.json) | VERIFIED_020_DRAIN_COMMIT_LOOKAHEAD_CYCLE_EQUIVALENCE | 7640 | `4a15d1c2e135e15fb78f5c111179ce08972434bb20c1b135c7a17b78e9053ee6` |
| [_020 FFT 視窗上限旗標逐週期驗證](../results/ps_board_020_rx_window_full_001/RECEIPT.json) | VERIFIED_020_WINDOW_LIMIT_PREDICATES_CYCLE_EQUIVALENCE | 7639 | `5ae87ebff35e6fbd6d1f167c9de1b4e7d2f679a20f912129528219a292905cd6` |
| [_020 兩項候選的對照隔離綜合](../results/rx_time_tx_bram_preparation_001/BOARD_020_ADC_LOGIC_SPLIT_001/PLAN.json) | ARMED_ADC_LOGIC_SPLIT_OOC | 144692 | `65f0b48e456ac6046e90b013d33a4cdc27e8f040c4a81eca3f993ea02f623eb1` |

保留原仲裁器直接串接格式器時的背壓檢查失敗。穩定重放使用已接受序列，封包緩衝與 TLAST 鎖定則以原 UDP RTL 直接串接。drain 前兩筆 XSim elaboration 缺全域重置模型與預設 timescale，原收據保留。


## _020 ADC 隔離綜合與殘留順序檢查

| 證據 | 結果 | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [_020 隔離綜合層數與 F_ORDER 分支](../results/ps_board_020_adc_order_trace_001/RECEIPT.json) | VERIFIED_020_ADC_OOC_ORDER_PATH_AND_DRAIN_REDUCTION | 4431 | `1dfc662840e6f6ebd179579e6dda335f02c124557e34aecef54efddce5da45ec` |

首輪四次 Vivado 綜合均完成。收據解析器將 Tcl 回顯的錯誤處理分支判成未綁定模型，原收據保留。後續追查另證實 F_COUNT 改用鎖存旗標後，F_ORDER 仍直接讀到觀測視窗暫存器。


## _020 FFT 視窗順序旗標

| 證據 | 結果 | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [原 RTL 逐拍比較與隔離綜合補驗](../results/ps_board_020_rx_window_order_review_001/QA.json) | VERIFIED_020_WINDOW_ORDER_SAME_EDGE_AND_OOC_PATH_SPLIT | 4908 | `97c1521aabcd3927149e2d789ec2ad32d5d20dbe838c94675d24b315fe581840` |

保留[首輪收據](../results/ps_board_020_rx_window_order_001/RECEIPT.json)。前四個工具步驟結束碼為 0，末步因子程序使用相對 PYTHONPATH 而無法匯入。獨立補驗沿用原 XSim／Vivado 輸出與路徑報表。


## _021 ADC 掛載與 watchdog 精確 recovery

| 證據 | 結果 | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [_020 watchdog bit2 與 TX control 下降緣補驗](../results/ps_board_020_sticky_recheck_review_001/QA.json) | VERIFIED_020_BIT2_AND_TX_CTRL_FALL_ONLY_RETURNS_EIGHT_LIVE_CHECK_PAIRS | 36117 | `f665a1b3afd0a017cdb8780b6a1dfb4872a34a0cde4c4e997964370a2d45750d` |
| [_021 ADC 兩份 RTL 掛載與介面／約束比對](../results/ps_generated_board_synth_021/TIMING_DELTA_MOUNT.json) | VERIFIED_BOARD_020_GENERATED_BOARD_BINDINGS | 4842 | `64fd225ddd09ddbd599fe68f401a0abdba1a37830b7b245ce5d03a587a7d065d` |
| [_021 收發聯測編譯與展開身分](../results/ps_generated_joint_xsim_019/BOARD_RTL_BINDING.json) | VERIFIED_BOARD_019_GSR_RESET_RTL_COMPILE_AND_ELABORATION | 14186 | `0c19ead3c36867252d68190e20ce105701e77e50b186025109b89ff1aa6aeeb6` |

_020 精確例外僅在 routed 副本的記憶體設計中驗證。原始程式誤判 cone 欄位數，保留原收據且沿用原 Vivado 輸出補驗。掛載與聯測展開沿用既有驗收狀態名稱，精確輸入綁到 _021。


## TX RF 解除邊緣與側資訊停鐘重置

| 證據 | 結果 | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [_020 TX RF owner 精確下降緣與可達解除重置](../results/ps_board_020_tx_rf_fall_001/RECEIPT.json) | VERIFIED_020_RF_OWNER_TX_FALL_ONLY_PRESERVES_LIVE_RF_RELEASE | 4376 | `9a38921b423353fb82159b5205c66918d8f44bce52d9427f50c96516bc2675ae` |
| [_021 側資訊停鐘重置、健康 UDP 與協調重啟](../results/ps_board_021_side_source_lifetime_001/RECEIPT.json) | VERIFIED_021_SIDE_SOURCE_STOPPED_CLOCK_RESET_AND_UDP_CONTINUITY | 7795 | `9a2f365472821e9c1854bcfc6670e53a15a152f554bf7ea4a1477485d307c0ab` |

額外兩條 TX RF owner 下降緣加入 _021 離線繞線條件。原本八條的精確範圍與 removal 仍有副本證據，TX 端另保留實際可達的 RF release 上升緣。UDP 測試使用 4-beat 上限與兩個時脈的 XSim 模型。


## LOW 側資訊正式尺寸與 legacy 等待條件

| 證據 | 結果 | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [LOW 全長側資訊與七種合法旗標組合](../results/ps_board_021_side_profile_001/RECEIPT.json) | VERIFIED_021_LOW_SIDE_INFORMATION_ALL_FLAGS_EXACT_LENGTH | 9209 | `34a5133b7d69882963545a56f936f4ad43bb2d945616c6193b0e08ac12cc321d` |
| [原板級 slot_recv／side_info completion 多 MSS 依賴](../results/ps_board_021_side_legacy_trigger_001/RECEIPT.json) | VERIFIED_021_LEGACY_MULTI_MSS_COMPLETION_DEPENDENCY | 9397 | `9550d51e3dbecfe456b8271caec988c4df7d6471a15e7b41a2d59c695d9d76b4` |
| [LOW 側資訊全長封包緩衝與雙域 reset 隔離綜合](../results/ps_board_021_side_profile_ooc_001/RECEIPT.json) | VERIFIED_021_SIDE_PROFILE_MAPPED_FRAME_STORAGE_AND_RESET_GUARDS | 4486 | `d1ce3a75b225a25a91ad4b0b6691bc707ef07757f7d071e567617502c674c671` |

固定測試 n_re=145，CE 870 拍。健康流共 9 包，合法側資訊 7 包。錯長 CE 兩例均未到 UDP。原等待啟用時 97,440-byte 傳輸停在第一個 8,192-byte MSS；用原 firmware 設定的 wait-off 可走完 12 段。


## _021 整板綜合驗收與繞線啟動

| 證據 | 結果 | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [_021 ADC 修正整板綜合與實際掛載](../results/ps_generated_board_synth_021/RECEIPT.json) | PASS_BOARD_SYNTH_NETLIST_REPORTS | 11216 | `34bba84c18647a500ce7aff10c1058333f94e3bebc5bdc2d521288b847780f8b` |
| [_021 離線繞線已驗種子及啟動](../results/rx_time_tx_bram_preparation_001/BOARD_021_IMPLEMENTATION_001/PLAN.json) | STARTED_OFFLINE_ROUTE_FROM_VERIFIED_021_SEED | 266656 | `c489ef4b9c8ce3af49f6a51cd2a0121eb91052518f644855f80bc11881fc342e` |

已核對兩個 ADC 子網表與主網表連結，9,673 筆本機複本資料與綜合種子。開始執行放置前 clock 查核。


## _021 UDP 邊界與放置驗收

| 證據 | 結果 | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [_021 實際 S00 converter 與三路 UDP 完成事件](../results/ps_board_021_side_udp_boundary_002/RECEIPT.json) | VERIFIED_021_BOARD_UDP_BOUNDARY_ACCEPTED_TAGGED_COMPLETION | 9612 | `dc0f7b0a5d2091d7333f0ec7c82bccd2209251972b702e3157b259835d7c000a` |
| [_021 獨立 MAC reset、ADC 停鐘與新槽 rearm](../results/ps_board_021_side_udp_reset_001/RECEIPT.json) | VERIFIED_021_INDEPENDENT_MAC_RESET_PRESERVES_HEALTHY_UDP_AND_REARMS_NEW_SIDE_SLOT | 9289 | `b714d8a1406de6784a147946e4e8b4b045fe3cb76fc104f338290ea047e7e5ed` |
| [_021 協調重置後九項 UDP 回歸](../results/ps_board_021_side_udp_reset_regression_001/RECEIPT.json) | VERIFIED_021_BOARD_UDP_BOUNDARY_ACCEPTED_TAGGED_COMPLETION | 9576 | `abb3506154f290f13cf25756a140efb7912d2b2cc851ed011d7318d3ea060c30` |
| [_021 放置及十一族精確 recovery 複核](../results/ps_board_021_preplace_review_001/QA.json) | VERIFIED_021_PLACED_RECOVERY_SCOPES_AND_LIVE_PEERS | 4578 | `19c817d90650f41bf7dbb52d4f17ef7c57d9c684ce60e355b3324a2102e662b9` |

S00 第一次展開缺少 axis_subset_converter_v1_1_27，保留失敗收據；第二輪用既有庫通過。協調重置回歸的 side_wrapper 欄沿用前版，實際使用 coordinated_reset_rtl 與 rtl_compile/COMMAND.json 所列四份新 RTL。放置資料只驗證 exact scope 與保留路徑。


## _021 側資訊描述子與原 fragmenter 因果鏈

| 證據 | 結果 | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [_021 RX 描述子至真正 fragmenter 與 UDP 完成](../results/ps_board_021_side_transfer_bind_review_001/QA.json) | VERIFIED_021_RX_TRANSFER_DESCRIPTOR_TO_ACCEPTED_UDP_SIDE_COMPLETION | 3904 | `615df12635043e216fd9ea78f3e78ab32c640f770da48eeff27f426e3dd921b7` |
| [_021 未啟動、資料中止及側資訊取消](../results/ps_board_021_side_descriptor_failure_002/RECEIPT.json) | VERIFIED_021_DESCRIPTOR_START_TIMEOUT_RX_ABORT_AND_SIDE_CANCELLATION | 8135 | `b806306dc750c26adc6e40bf459151bd2015b4ece5c7792d6016f7848b78d83e` |

原聯測來源把 VALID 綁在 READY，導致實際仲裁停在第一拍。修正測試來源後，原輸出證明 12 個 full raw fragments、1 個 data-only packet、2 個側資訊。保留 XSim 縮寫展開名稱而讓第一版審核失敗的收據。中止案例的 raw sink 維持 ready，原 fragmenter 在同步 reset 取樣邊緣另接受一拍，沒有側資訊發送。


## _021 Stream Manager 描述子入口

| 證據 | 結果 | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [原 AXI slave 七個既有暫存器與描述子比較](../results/ps_board_021_side_descriptor_axi_002/RECEIPT.json) | VERIFIED_021_STREAM_MANAGER_DESCRIPTOR_MAILBOX_ATOMIC_AND_LEGACY_EQUIVALENT | 8039 | `64417ff4648ae5cc5a5646d0bee258d8391eea9f4aaeca8de5e95ed9e786d0f9` |

候選使用原 Stream Manager 內未使用的對齊本地 word 0x1c。兩份描述子由原 AXI 握手一次送出，三種拒絕條件有 SLVERR，reset 清除未完整表單。初次編譯宣告順序失敗後於新目錄修正。

## _021 route_022 原生整板報表

| 證據 | 結果 | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [_021 route_022 原生整板時序報表](../results/ps_generated_board_route_022/INPUT/HELIX/HELIX.runs/impl_1/design_1_board_timing_summary_routed.rpt) | TIMING_FAILED_POST_ROUTE | 6816316 | `63226042b6c8791cd7e868cd698a4bea932e7e0fe5b4cbb09011c3ccad4f74f7` |
| [_021 route_022 原生繞線狀態](../results/ps_generated_board_route_022/INPUT/HELIX/HELIX.runs/impl_1/design_1_board_route_status.rpt) | ALL_ROUTABLE_NETS_FULLY_ROUTED | 651 | `56e3096c0a237e5e5fab0fa2577d4d4b984ef7b0883e81bd7dfb761f9e42a4a1` |

原生時序報表已完成。專案額外的 ADC 全路徑、reset 與 CDC 審核另循各自收據。

[正式整板 QA](../results/ps_generated_board_route_022/QA.json)，`ROUTE_REPORTS_COMPLETE_TIMING_FAILED`，35304 bytes，SHA-256 `998b4933cfd055f1b451131e5bbbae2eef0f3f54184f110b13d15e233bb5da10`。

## _021 同版聯測、AXI 描述子與時序候選

| 證據 | 結果 | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [_021 同版 TX／RX 整合 XSim](../results/ps_generated_joint_xsim_019/QA.json) | PASS_COMBINED_NORMAL_WITH_BOARD_021_ADC_AND_WATCHDOG | 7078 | `22d69e1fca6da5ac826f5f5cab60b746e5ac129abcf302c8b8d49b83e5b288ec` |
| [_021 Stream Manager AXI 至 UDP 完成聯測](../results/ps_board_021_side_descriptor_joined_003/QA.json) | VERIFIED_021_STREAM_MANAGER_AXI_TO_ACCEPTED_UDP | 4067 | `afff0dbb431787028b92a3930b623c065e1f63be15dc8c1dcc8b667ff9f39565` |
| [_021 watchdog bit 5 繞線副本的限定下降沿](../results/ps_board_021_watchdog_bit5_review_001/QA.json) | VERIFIED_021_WATCHDOG_BIT5_FALL_ONLY_CUT_RETAINS_LIVE_TX_RESET_CHECKS | 2177 | `22d547929b4913125827971071bf24a1292eda8a30f12c04d27144eafdc33886` |
| [_021 ADC FFT event tap 飽和旗標逐拍比對](../results/ps_board_021_adc_tap_full_001/QA.json) | VERIFIED_021_ADC_TAP_SATURATION_FLAGS_PRESERVE_EXACT_EVENTS_AND_FAULTS | 1379 | `533f6a14fcc32f82599419646a494fdc800ba79425ea672816400812b01ad2d0` |

AXI 第一個治具在完成脈衝更新前取累計值，第二個治具等待較晚的 UDP 序列化輸出才核對第一筆即時計數。修正版以原同步脈衝核對兩個已接受 credit，再核對完整封包。
Watchdog 的初次 Python 審核預期舊三欄格式。以原 Vivado 四欄輸出重新驗證，沿用同一次開檔結果。

## _022 Stream Manager 原 FIFO 聯測與路由準備

| 證據 | 結果 | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [_022 legacy／描述子 RX owner 與真實 fragmenter TLAST](../results/ps_board_022_stream_manager_rx_owner_001/QA.json) | VERIFIED_022_RX_OWNER_LEGACY_EXCLUSION_AND_DESCRIPTOR_TLAST | 2996 | `cf7a97c26b260c1a7f6e8290bc564853e3e26834d3d6bbc47a97ff2b5e7c3b1d` |
| [_022 實際 Stream Manager 衍生頂層、原 FIFO CDC 到 UDP](../results/ps_board_022_stream_manager_full_001/QA.json) | VERIFIED_022_FULL_STREAM_MANAGER_AXI_CCD_TO_ACCEPTED_UDP | 2801 | `d84211b17c09cf89ce50ce501fb692bdc15c2fd0fe09cb90f1ef0e0c9c83099c` |
| [_022 route_023 預置 bit5 限定約束](../results/rx_time_tx_bram_preparation_001/BOARD_022_IMPLEMENTATION_001/WATCHDOG_HOOK_INPUTS.json) | VERIFIED_STATIC_WATCHDOG_BIT5_SCOPE_OVERLAY | 127154 | `5874ad09d33eea760da602b9b9cdeb1ffff3625b431d83073109ddff5ef9e8a8` |

整板原來的 M03 位址、UDP clock 和 legacy packetizer 位址均由 BD 與 HWH 交叉核對。描述子完成尚無 PS IRQ 分配。

## _022 SID1 完成回報、A53 與 IP 綜合

| 證據 | 結果 | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [_022 SID1 完成 slot 的 AXI 讀回與 ACK](../results/ps_board_022_stream_manager_completion_001/QA.json) | VERIFIED_022_STREAM_MANAGER_PS_READBACK_AND_MATCHING_SLOT_ACK | 3093 | `e49d3d878180094034a70ce1250be99b73dd76fe560f0876cf2f179eacfdc009` |
| [_022 SID1 CPU HPM1 guard 與 A53 部分連結](../results/ps_board_022_sid1_a53_001/QA.json) | VERIFIED_022_SID1_CPU_GUARD_COMPLETION_AND_A53_PARTIAL_LINK | 2693 | `df62a5ba079fe9f57f809b091fbc5d7efc90ab5cb0fa25b463e52892e15b344e` |
| [_022 SID1 IP catalog 與生成的 BD wrapper](../results/ps_board_022_sid1_ip_review_001/QA.json) | VERIFIED_022_SID1_IP_CATALOG_AND_GENERATED_BD_PORTS | 7238 | `216ac8fa1be434981edd59520a436b5b2cec4c84f2845ef06a66c152ee1aa8b4` |
| [_022 SID1 封裝的獨立綜合 netlist](../results/ps_board_022_sid1_ooc_review_001/QA.json) | VERIFIED_022_SID1_PACKAGED_OOC_NETLIST | 2881 | `61e7ae187c5a0e58a65e5b92da641f30e7634d4714f9a427a3dca6a64209eaf2` |

[SID1 ABI](../results/rx_time_tx_bram_preparation_001/BOARD_022_STREAM_MANAGER_COMPLETION_001/ABI.md)。第一次 catalog 未外接時脈，第二次 Vivado 已生成 wrapper，審核修正 .sv 路徑後以原輸出核對。OOC 審核另核對產出和發布 DCP 副本的 SHA，沿用同一次 Vivado 綜合。

## _022 整板綜合、SID1 M03 掛載與側資訊共用

| 證據 | 結果 | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [_022 整板綜合與 ADC tap 子 DCP](../results/ps_generated_board_synth_022/QA.json) | PASS_BOARD_SYNTH_NETLIST_REPORTS | 20795 | `a7e568aa69958dd95d191bbba8c31c9c548ac228f60d53b05e7c6ecb5affe1e1` |
| [_022 SID1 整板副本 M03 與原 PS／資料網路](../results/ps_board_022_sid1_bd_replace_006/QA.json) | VERIFIED_022_SID1_ON_EXISTING_BOARD_M03_WITH_PRESERVED_LEGACY_BD_NETS | 5900 | `472816f3aee3fb4e4e0b1fcf2fbc5563e536d14e6aaa812d401893d6880c8a11` |
| [_022 legacy UDP aggregate 與 SID1 completion credit 隔離](../results/ps_board_022_sid1_legacy_aggregate_001/QA.json) | VERIFIED_022_SID1_AND_LEGACY_UDP_AGGREGATE_CREDIT_ISOLATION | 1846 | `2eee53bb4db74fe6037d35a31daa9cfa0534bd6a442e56ce753e4b3ca350278c` |
| [_022 共用 metadata FIFO 的 legacy R0／SID1 封包器](../results/ps_board_022_shared_packetizer_001/QA.json) | VERIFIED_022_SHARED_METADATA_PACKETIZER_LEGACY_AND_TAGGED_SID1 | 1303 | `9fbd202970f7aba4d3aa837acb865df5c31d6e1215333bb673add7299b2b5030` |
| [_022 共用封包器七種 profile 與 CE 長度邊界](../results/ps_board_022_shared_packetizer_ce_001/QA.json) | VERIFIED_022_SHARED_PACKETIZER_ALL_TAGGED_PROFILES_AND_CE_BOUNDARIES | 2169 | `c516ef0cfafa732ae92fc1964a2a62c1630369fdf2d62807ed5ed9526c26f11e` |
| [_022 route_023 放置前 bit 5 範圍](../results/ps_generated_board_route_023/WATCHDOG_BIT5_TX_FALL_PATHS_PRE_PLACE.tsv) | OBSERVED_PREPLACE_SCOPE_WITH_REMOVAL_AND_PEER_RETAINED | 3229 | `1de9c5c4818d121e1b0d496a1e40793412446b980af10f29895b97f69c31bcbc` |

整板副本透過暫時 cell 名稱重建原端點，再還原 Stream Manager 例項名稱。保留先前各次 Vivado／Tcl 失敗收據。12 個新接點仍待接合。route_023 放置前報表保留 removal 和獨立 recovery，正式 routed slack 待出。

## 完整 SID1 整板與 route_023 時序報表

| 證據 | 結果 | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [_022 共用封包器、UDP 與 SID1 同輪完成](../results/ps_board_022_sid1_joined_shared_001/QA.json) | VERIFIED_022_SHARED_PACKETIZER_BOARD_AGGREGATE_AND_SID1_COMPLETION | 2152 | `4fc1c092420785138b9778caa21d6c264c5de1811563d5a0c59149702febcdc0` |
| [_022 SID1／共用封包器／UDP 完整整板 BD 接線](../results/ps_board_022_sid1_full_bd_005/QA.json) | VERIFIED_022_FULL_SID1_BOARD_BD_PACKETIZER_AND_UDP_ATTACH | 4099 | `38b75735754a41a11648760dbba4927cf61a947c7f00f0b3a8ed50de55c72fe5` |
| [_023 完整 SID1 整板綜合與三個子網表](../results/ps_generated_board_synth_023/QA.json) | PASS_BOARD_SYNTH_NETLIST_REPORTS | 7455 | `4892ea8ced13cecb11f38d4218b82826639b0e55093df071215390f56606e17b` |
| [_022 route_023 正式報表](../results/ps_generated_board_route_023/QA.json) | PASS_BOARD_ROUTE_REPORTS | 44794 | `f566a3a263f6f27854658c9f384ea48021600bdde23e871985513b99810916a1` |
| [_022 route_023 ADC 時序違例全數盤點](../results/ps_board_022_route_023_adc_residual_001/QA.json) | MEASURED_022_ADC_FFT_COUNTER_PATH_REMOVAL_AND_LOCAL_RESET_RESIDUAL | 2501 | `14d9cc16af3f7d466e87098a6498e00966dffe35de0aff3a03ebc4223b92add6` |
| [_022 watchdog bit 3 PFS reset 副本驗證](../results/ps_board_022_watchdog_bit3_pfs_001/QA.json) | VERIFIED_022_WATCHDOG_BIT3_PFS_FALL_ONLY_RETAINS_LIVE_RESET_CHECKS | 7351 | `478991b10f14ea1b43ad54076d0b2f11d0b48fdc6b520d1acf9e9cbf4e2c8c9c` |
| [_023 ADC reset 錯誤路徑簡化候選 XSim](../results/ps_board_023_adc_fault_cofactor_001/QA.json) | VERIFIED_023_ADC_RESET_SIMPLIFICATION_SAME_EDGE_WRAPPER_BEHAVIOR | 1697 | `59d5d401e0b662354412464353666cdf98ce36c6d14e97e763cc35bcf313c5be` |
| [_023 ADC soft_reset 候選 OOC 綜合與路徑量測](../results/ps_board_023_adc_fault_ooc_001/QA.json) | MEASURED_023_ADC_RESET_CANDIDATE_OOC_PATHS | 22952 | `a9c93ada68494b06ffa378314534d1c4c85c90dae02d4fdb95541800c74ba10d` |
| [route_024 SID1 來源複製缺漏與子網表 SHA 核對](../results/rx_time_tx_bram_preparation_001/BOARD_023_ROUTE_SEED_REPAIR_001/SOURCE_CLOSURE_QA.json) | VERIFIED_023_SID1_ROUTE_SEED_SOURCE_OMISSION_AND_REPAIR_PLAN | 4295 | `0056ee86b4ca1fde2ff4adde0248a3e8f1d7e75f487937819c582930a110e170` |
| [修正版 SID1 整板 clone 完整來源預檢](../results/ps_board_023_sid1_clone_preflight_001/QA.json) | VERIFIED_023_CORRECTED_SID1_ROUTE_CLONE_SOURCE_COMPLETE | 2256 | `58f2c0bb3b26e00e3e62b3090df277dd338d025902339fbdd14cb5460c33558f` |
| [_023 SID1 整板 route_024 正式時序與 CDC 審查](../results/ps_board_023_route_024_review_001/QA.json) | MEASURED_023_FULL_SID1_BOARD_ROUTE_024_REPORTS | 15533 | `63321130a3df9a03cf1241caf311e6f34c3f250cdf7ef08d490906eaa2ae90b2` |
| [_023 ADC queue abort 同拍 XSim 與 OOC](../results/ps_board_023_adc_queue_abort_001/QA.json) | MEASURED_023_ADC_QUEUE_ABORT_SAME_EDGE_AND_OOC | 23788 | `c5340b2576895b4bf41205523b316ff238aa550c6c80e6eab6630a8e1859308d` |
| [_023 ADC running ready／valid 同拍 XSim 與 OOC](../results/ps_board_023_adc_running_qualifiers_001/QA.json) | MEASURED_023_ADC_RUNNING_QUALIFIERS_SAME_EDGE_AND_OOC | 24499 | `06815506a4c3309d79574186789d1b7d897cc9d497c2d2f27186e1dc71cb193f` |
| [_023 ADC SSB counter 1,694 違例與預解碼來源身分](../results/ps_board_023_route_024_ssb_counter_001/QA.json) | VERIFIED_023_ROUTED_SSB_COUNTER_TARGET_AND_EXACT_PREDECODE_SOURCE_MATCH | 2829 | `9162cda9297c7ecc465dd191f32bab7cc87349b85f919bb8b831a330488ce258` |
| [_023 SID1 ADC→UDP 來源 reset 停鐘與重新啟用](../results/ps_board_023_sid1_source_reset_cdc_001/QA.json) | VERIFIED_023_SID1_REMOTE_RESET_LIFETIME_XSIM | 1734 | `8260c3500beb52c5730d13b076675b32a3ee1af3f45f2da6a18da5cb47963bca` |
| [_023 SID1 reset 候選共用封包器與 UDP 回歸](../results/ps_board_023_sid1_reset_joined_001/QA.json) | VERIFIED_023_SID1_REMOTE_RESET_SHARED_PACKETIZER_UDP_REGRESSION | 3483 | `e83176d7a257b6654836ac170d8ef6380c7f721e88b80cd9a0331b6232a434ab` |
| [_023 SID1 XPM reset 例外與本地 recovery／removal 封存覆核](../results/ps_board_023_sid1_source_reset_scope_review_001/QA.json) | VERIFIED_023_SID1_XPM_RESET_SCOPE_RETAINS_LOCAL_RECOVERY | 9498 | `0c3309c751f69f5a343dbb53eef25207ced4f46b5f6e5663e7badf24b63a63a8` |
| [_024 SSB 預解碼完整 wrapper 同拍與 OOC](../results/ps_board_024_ssb_predecode_wrapper_001/QA.json) | VERIFIED_024_SSB_PREDECODE_BOARD_WRAPPER_SAME_EDGE_AND_MAPPED | 2585 | `ef26f6e7c5a9e9d3f5781ff0b81e11563553196f9309a48a366cbd95083a66d5` |
| [_024 SID1 reset 與 SSB 預解碼整板綜合封存覆核](../results/ps_generated_board_synth_024_review_001/QA.json) | PASS_BOARD_SYNTH_NETLIST_REPORTS | 11370 | `5e2bd89d09cf5fdc691933ec1a9f7e82960d88d86275b102e617c180c7c63d96` |
| [route_026 來源完整的 SID1 clone](../results/ps_generated_board_route_026/SID1_CLONE_CLOSURE.json) | VERIFIED_026_COMPLETE_SID1_SOURCE_CLONE | 3259 | `fe1886ebf6af4b53b7d9c85dd4096aaffe083018260fba9f15d9cb7b2bec5d68` |
| [route_024 同版基線目標路徑與 46 組時脈 / path group](../results/rx_time_tx_bram_preparation_001/BOARD_024_ROUTE_026_ACCEPTANCE_001/BASELINE.json) | MEASURED_ROUTE_024_TARGET_ACCEPTANCE_BASELINE | 29109 | `8dc3e56e6a593e0d2bdb20bab0216c9116054793909116e07a05905e14acda1c` |
| [_024 AGC 一拍候選及 64-bit 既有 wrapper XSim](../results/ps_board_024_agc_preg_003/QA.json) | VERIFIED_024_AGC_PREG_CANDIDATE_ONE_CYCLE_REAL_DIVIDER_XSIM | 1707 | `d7ed500e38324657b8d85db5c2a1113009c80ecb19857858fd34a84bf778e6b4` |
| [_024 AGC DSP 綜合映射封存覆核，STA 待驗](../results/ps_board_024_agc_preg_mapping_review_001/QA.json) | VERIFIED_024_AGC_DSP_SYNTH_MAPPING_STA_INCOMPLETE | 5105 | `d1ab80464b9b93db224abf29d7c397097847c6874a391ef5c0f1ccdb8fee6531` |
| [route_026 正式整板繞線報表](../results/ps_generated_board_route_026/QA.json) | PASS_BOARD_ROUTE_REPORTS | 50321 | `a7254c3c9943bb5a6d069e34d36391b9ba532ddfa9ae5a4ed32cf1dfb2916650` |
| [route_024→026 的 115 份生成 IP checkpoint 輸入比對](../results/ps_board_024_route_026_input_delta_001/QA.json) | VERIFIED_026_TWO_CHILD_DCP_DELTAS_WITH_SAME_AGC_RFDC | 3638 | `a60ad9c518e7af5ed6372d2dd73aa0908bde423e748145d55ea8c6114c16638c` |
| [route_026 SSB 14→10,678 接點的精確 STA](../results/ps_board_024_route_026_exact_timing_001/QA.json) | MEASURED_024_ROUTE_026_EXACT_ADC_PATHS_READ_ONLY | 1222 | `2105a076b0e19a62ac88da9777058229dc8cfad39e9fcad8fed299bc9dedf47f` |
| [route_024→026 的 46 組時脈路徑與三項目標核對](../results/ps_board_024_route_026_acceptance_001/QA.json) | MEASURED_024_SID1_SSB_TARGETS_AND_BOARD_CLOCK_SCOPE | 64219 | `3b5fdfe1a40492ebfc61809bcc08e0c9fda4db556632778778172a4c7d4233a3` |
| [route_026 離線整板驗收報告](../results/ps_board_024_route_026_acceptance_001/REPORT.md) | REVIEWED_ROUTE_026_TARGETS_AND_REMAINING_TIMING | 3349 | `5ade3a71bf634186be96c9d4762bdcb92d91c51f14ebf6ccc95df91f10076ded` |
| [route_026 watchdog bit 4 副本工具與初次覆核收據](../results/ps_board_026_watchdog_bit4_001/RECEIPT.json) | VIVADO_QUERY_SUCCEEDED_ARCHIVED_REVIEW_SCHEMA_MISMATCH | 4161 | `af1856bc430be33d95ceacbdc53ba664ec1357393fb64cc484029c89d696bac9` |
| [route_026 watchdog bit 4 保存輸出重新覆核](../results/ps_board_026_watchdog_bit4_review_001/QA.json) | VERIFIED_026_WATCHDOG_BIT4_FALL_ONLY_CUT_RETAINS_LIVE_TX_RESET_CHECKS | 7838 | `a8484379e2743805e4a7b9f691dd721c8c0224f2ee7dbc11cf42f9ecdb255f4e` |
| [route_026 ADC 剩餘接點與 OFDM 邏輯／連線延遲](../results/ps_board_026_adc_residual_001/QA.json) | MEASURED_026_ADC_RESIDUAL_ENDPOINTS_AND_OFDM_DELAY | 5131 | `e9f682d6e61c31860242365061198b06b443d9c0e4ff67a3436de48ef1da57c6` |
| [route_024／026 ADC 同接點 STA、LDPC 扇出與分布](../results/ps_board_026_adc_reset_physical_001/QA.json) | MEASURED_MATCHED_ADC_TIMING_AND_LDPC_RESET_PLACEMENT | 12373 | `dfc6a7fcd03691ffc2b31d9df3505f2213e6443f41da3b9ad1b906b63bd91926` |
| [ADC 兩項最差路徑佈局與連線報告](../results/ps_board_026_adc_reset_physical_001/REPORT.md) | REVIEWED_MATCHED_ADC_PHYSICAL_REPORT | 1833 | `98cc679c41a140d7e6a9b71451cddc32e3c20bd6cc12d39b5107706236d39e1e` |
| [route_027 單一 watchdog bit 4 時序例外設定](../results/rx_time_tx_bram_preparation_001/BOARD_027_WATCHDOG_BIT4_IMPLEMENTATION_001/PLAN.json) | VERIFIED_STATIC_ROUTE_027_SAME_SYNTH_AND_BIT4_ONLY | 305270 | `95789125c047f47b4db81e53d0d8899ffa3b34a87ce4937c5642c63e00682e39` |
| [route_027 綜合種子與複製來源](../results/ps_generated_board_route_027/IMPLEMENTATION_INPUT.json) | VERIFIED_ROUTE_027_LOCAL_SYNTH_SEED | 663 | `d5e6fd41dfe84896c08392e9c43b0b6408127df5df7a308838358c0a6c528020` |
| [watchdog arm drop 首次 XSim 啟動錯誤收據](../results/ps_board_027_watchdog_arm_drop_001/RECEIPT.json) | XSim_STARTUP_TCL_EXCEPTION_FIRST_ATTEMPT | 5853 | `9109a98f2098a99de3c5b6b951139257685415e3dad9e9d230a4d5839d89337d` |
| [route_027 同版 RTL arm drop DAC 停鐘、隔離與 warm reset](../results/ps_board_027_watchdog_arm_drop_002/QA.json) | VERIFIED_ROUTE_027_ARM_DROP_ASYNC_DAC_RESET_BOUNDARY_XSIM | 1826 | `8e56dd5839a48551fb27fb4056acaf3e1cd1fb0eeb01e9b76d739b06737bb1a9` |
| [route_027 placement 前兩條 DAC reset 時序範圍](../results/ps_generated_board_route_027/WATCHDOG_BIT4_TX_FALL_PATHS_PRE_PLACE.tsv) | VERIFIED_PRE_PLACE_FALL_ONLY_RETAINS_REMOVAL_AND_PEER_RECOVERY | 3229 | `deb2090e59ad0f3a3dcbbeb445d5cfa4e6d26996c4710091273db6299ac05d5c` |
| [route_027 placement 前 watchdog bit 4 映射真值證據](../results/ps_generated_board_route_027/WATCHDOG_BIT4_TX_FALL_CONE_PRE_PLACE.tsv) | VERIFIED_PRE_PLACE_MONOTONIC_WATCHDOG_BIT4 | 4082 | `629aedadc4b3f56c5e51b7eb6f89eab5e1b1e5aa3ba4b814c903eabb92ec3f96` |
| [route_027 實際綜合網表及 115 份生成 IP checkpoint](../results/ps_board_route_026_027_input_identity_001/QA.json) | VERIFIED_027_SAME_115_CHILD_DCPS_AND_SINGLE_BIT4_SCOPE | 17752 | `d7a0917b135dbcbdb8bbf757f365372ae99628a403d1179b66e31cc9079e4cfe` |
| [route_024／026 ADC 兩條同接點 Data nets 與壅塞名單](../results/ps_board_026_adc_congestion_crosscheck_001/QA.json) | MEASURED_024_026_ADC_EXACT_NET_CONGESTION_LIST_HITS | 12884 | `9ae2dd69417ed1a8387c164d33bba489fa419a67890311326cf25a2ffe078a88` |
| [route_027 正式整板繞線報表](../results/ps_generated_board_route_027/QA.json) | PASS_BOARD_ROUTE_REPORTS | 61662 | `efe647e53089c60934c44d1e24f04f8c7d51d5c7d0b392ff1df9ed4a2198354d` |
| [route_026／027 scope、時脈群與 CDC 比較](../results/ps_board_route_026_027_timing_comparison_001/QA.json) | MEASURED_ROUTE_027_SCOPE_AND_FULL_BOARD_COMPARISON | 64845 | `780339cf894710584bbcf39bd3344e8df5ed835fca765c1adc7202971183d7c8` |
| [route_027 整板離線驗收報告](../results/ps_board_route_026_027_timing_comparison_001/REPORT.md) | REVIEWED_ROUTE_027_TARGETS_AND_REMAINING_TIMING | 1871 | `bd46f500a9e3490fc60238c371dc028fc4c49b4042ff7cb91d53ec9794b629cb` |
| [route_027 armed_reg 原映射與兩種 Q 邊沿的 DAC reset STA](../results/ps_board_027_armed_edge_scope_001/QA.json) | MEASURED_ROUTE_027_ARMED_MAPPED_STORAGE_AND_EDGE_SCOPE | 5616 | `ee16cabb69c052746714e95ea27bae62f1bd9d59820037fe2d8507d88120777b` |
| [route_027 armed_reg 唯讀副本工具收據](../results/ps_board_027_armed_edge_scope_001/RECEIPT.json) | MEASURED_ROUTE_027_ARMED_MAPPED_STORAGE_AND_EDGE_SCOPE | 4447 | `3509eb20cdfa2d7e604917f137f0fe5adbd876440489bcf2b5a7baa0e6f3a1de` |
| [DAC 跨域 permit／emergency reset 六案 XSim 與前後 OOC](../results/ps_board_028_dac_permit_release_001/QA.json) | VERIFIED_DAC_PERMIT_AND_EMERGENCY_RELEASE_XSIM_OOC_SCOPE | 19613 | `05a80367f776e2e586a49b263e1a70e1ef7c914e98f7637938916f0deb727afa` |
| [生成版 TX FIR 一整格比較的固定輸入](../results/rx_time_tx_bram_preparation_001/BOARD_028_DAC_PERMIT_FIR_001/PLAN.json) | BOUND_ROUTE_027_GENERATED_TX_DSP_AND_ARCHIVED_FULL_GRID | 4337075 | `0182315d9ba35c4380edf1945d6698983995332a8b13fc59558fdfd7c0519ea9` |
| [生成版 FIR 首次 360 秒上限收據](../results/ps_board_028_dac_permit_fir_001/RECEIPT.json) | FIR_SIMULATION_WALL_DEADLINE_WITHOUT_VERDICT | 5841 | `be7057c0bb9dce20fbec5403c7df905290896311e8810792194c10b5b87ef3c0` |
| [生成版 FIR 全量重放加上進度輸出的固定計畫](../results/rx_time_tx_bram_preparation_001/BOARD_028_DAC_PERMIT_FIR_002/PLAN.json) | BOUND_UNCHANGED_FIR_REPLAY_WITH_EXTENDED_TIMEOUT | 4337624 | `4e73b1cdf8e12883930f1380316eb5d3ab2d13f3d3d9f26fe563fab239aaca5a` |
| [整板 synth_025 DAC reset 來源掛載](../results/ps_generated_board_synth_025/RTL_MOUNT.json) | VERIFIED_CLONE_DAC_RELEASE_RTL_MOUNT | 1205 | `d6d795b4cf8af91d4cf41643ecae4e75bfba2e70c745d5106e7af55610abf4ee` |
| [整板 synth_025 TX owner 子綜合終態](../results/ps_generated_board_synth_025/CANDIDATE_TX_OWNER_RUN.tsv) | TX_OWNER_CHILD_SYNTH_COMPLETED | 64 | `3c681456b224041d45df6106181f9388deb0894eca6958d2a5c87f1194742fde` |
| [synth_025 TX owner 綜合成功與覆核路徑錯誤收據](../results/ps_generated_board_synth_025/RECEIPT.json) | SYNTHESIS_COMPLETE_REVIEW_GENERATED_DIRECTORY_MISMATCH | 5726 | `57f6830d7bdae9e209deade2e1bb7fdd060994ebd42ce018ef9c6343380ea25d` |
| [synth_025 保存網表完整覆核與 108 筆 DAC 接點](../results/ps_generated_board_synth_025_review_001/QA.json) | PASS_BOARD_SYNTH_NETLIST_REPORTS | 6500 | `f986fe3b3f672dd96af98e10da3eb02d88b0aad381b024eb940db38b373f1332` |
| [synth_024／025 同時脈設定 DAC CDC 與 52 筆原接點](../results/ps_board_028_dac_cdc_baseline_001/QA.json) | MEASURED_DAC_SYNTH_CDC_MATCHED_CLOCKS_AND_RESET_SCOPE | 4445 | `aedf402c6c114309c835ca066a2745fdb6909ac3155cac3c06f6184df8668188` |
| [FIR 第二次重放缺後續 CP，原版 triggerOut 差異](../results/ps_board_028_dac_permit_fir_002/RECEIPT.json) | FIR_TEST_WINDOW_MISSING_ARCHIVED_CONTINUATION_TRIGGER | 6065 | `6268262ce471ad4cb6aa41a857167280f0e6d4c4c9e7a4333545dad20894a55f` |
| [FIR 補齊第二格同窗 8,195 個 CP 的固定重放](../results/rx_time_tx_bram_preparation_001/BOARD_028_DAC_PERMIT_FIR_003/PLAN.json) | BOUND_PAIRED_FIR_FULL_OUTPUT_AND_REAL_CONTINUATION | 5583947 | `86b38bf390aa2fe162adffcaad8df196e2051b198ac3f9d3bb3a06d867e52718` |
| [生成版 DAC reset 後全量 123,776 筆的原／新版重放](../results/ps_board_028_dac_permit_fir_003/QA.json) | VERIFIED_GENERATED_FIR_FULL_GRID_AFTER_DAC_PERMIT_RELEASE | 1019 | `3542cb4a364af49a1499780c65ec8b4b29645771f6a3039571212f5474652f14` |
| [DAC reset 候選 XSim、綜合與同時脈 CDC 交接](../results/ps_generated_board_synth_025_review_001/REPORT.md) | REVIEWED_DAC_RESET_OFFLINE_ACCEPTANCE | 2127 | `26c36aa84655d11038c0a3aadf12f2e633193186a5c4c7f402f0046d8f55c7e8` |
| [route_028 DAC reset 移轉與原 PFS 檢查固定計畫](../results/rx_time_tx_bram_preparation_001/BOARD_028_DAC_PERMIT_IMPLEMENTATION_001/PLAN.json) | VERIFIED_ROUTE_028_OFFLINE_INPUTS_AND_SCOPED_DECK | 200786 | `5fb664c831b5c23ed1c1323ad2faeeb784a249ee617d456fd3449467b214085a` |
| [route_028 實作 clone 的綜合種子](../results/ps_generated_board_route_028/IMPLEMENTATION_INPUT.json) | VERIFIED_ROUTE_028_CLONE_SYNTH_SEED | 663 | `944ea3435ad621dc7ceccb48fdaa3465902dd940d388c4f1d7b83ce711255864` |
| [route_028 放置前 108 筆 DAC reset 精確範圍](../results/ps_generated_board_route_028/DAC_RELEASE_PRE_PLACE_SCOPE.tsv) | VERIFIED_ROUTE_028_PRE_PLACE_DAC_SCOPE | 20661 | `17bd4173b68293640881767ccd71e6b954ad1735db57f82ac1fd0ae913fc1514` |
| [route_028 放置前保留 PFS 檢查 WATCHDOG_BIT_0_PFS_FALL](../results/ps_generated_board_route_028/WATCHDOG_BIT_0_PFS_FALL_PATHS_PRE_PLACE.tsv) | VERIFIED_ROUTE_028_RETAINED_PFS_PRE_PLACE_SCOPE | 3225 | `26739d3106e6d869b9e7c7b81d8db4e287944d14e21fe1199ddb086cdab40eb1` |
| [route_028 放置前保留 PFS 檢查 WATCHDOG_BIT2_PFS_FALL](../results/ps_generated_board_route_028/WATCHDOG_BIT2_PFS_FALL_PATHS_PRE_PLACE.tsv) | VERIFIED_ROUTE_028_RETAINED_PFS_PRE_PLACE_SCOPE | 3225 | `149a56a433566beb7749541dae6560248ef1cbf4fd57914ecd750866ecdac9d9` |
| [route_028 放置前保留 PFS 檢查 TX_CTRL_OWNER_PFS_FALL](../results/ps_generated_board_route_028/TX_CTRL_OWNER_PFS_FALL_PATHS_PRE_PLACE.tsv) | VERIFIED_ROUTE_028_RETAINED_PFS_PRE_PLACE_SCOPE | 3117 | `d038a8c228185b79022e4c8f6390c7158e99509f70f5d066978a1df5d1256b58` |
| [route_028 放置前保留 PFS 檢查 WATCHDOG_BIT3_PFS_FALL](../results/ps_generated_board_route_028/WATCHDOG_BIT3_PFS_FALL_PATHS_PRE_PLACE.tsv) | VERIFIED_ROUTE_028_RETAINED_PFS_PRE_PLACE_SCOPE | 3225 | `0022be2b0a2a47ea97093160dbc633b8fa4bbb1b44cdc6c87c829beae30d7203` |
| [新版 DAC reset 的完整 TX owner 停鐘重放計畫](../results/rx_time_tx_bram_preparation_001/BOARD_028_DAC_OWNER_STOP_001/PLAN.json) | BOUND_ROUTE_028_BOUNDARY_TO_ARCHIVED_TWO_GRID_STOP | 304176 | `b2c48efb708d7468db74231ea29f16b44606e9f4ca6ea1421f9c39815dd578f4` |
| [新版 DAC reset 完整雙格 owner 停鐘回歸](../results/ps_board_028_dac_owner_stop_001/QA.json) | VERIFIED_ROUTE_028_BOUNDARY_IN_ARCHIVED_TX_OWNER_STOP | 2867 | `bf7a99bc2221f574db0b758052f51151c64b29569c969692a0cd6e86459c14c4` |
| [新版 DAC reset TCC1 bank 與 Host epoch 判定](../results/ps_board_028_dac_owner_stop_host_001/QA.json) | VERIFIED_STOP_BANKS_WITH_CURRENT_HOST_DECODER | 2044 | `74580164212dcde82e14bac12aea8c3ffed80ca0982553a42786e316b82a943f` |
| [route_028 正式整板繞線收據](../results/ps_generated_board_route_028/RECEIPT.json) | PASS_BOARD_ROUTE_REPORTS | 7760 | `d38dc9ad7792658d28b226a35377aac61c18eddd8dc88928d579607e5effcd45` |
| [route_028 正式整板時序與 108 筆 DAC 接點](../results/ps_generated_board_route_028/QA.json) | VERIFIED_ROUTE_028_REPORTS_SETUP_REMAINS_OPEN | 60501 | `def852609e7dd147b98452bda2f319b514cca7fafe01545f54bdec57ece791b4` |
| [route_027／028 時序、DAC、PFS 與 CDC 比較](../results/ps_board_route_027_028_review_001/QA.json) | MEASURED_ROUTE_027_028_DAC_AND_FULL_BOARD_COMPARISON | 98245 | `361ef79f6f03b79c02cd3f6fea252c77618f95d6d32e42321783e8cb0efd2974` |
| [route_028 整板離線驗收報告](../results/ps_board_route_027_028_review_001/REPORT.md) | REVIEWED_ROUTE_028_TARGETS_AND_REMAINING_TIMING | 5067 | `b5b486f9cbff6613926132df88ae490db364910f0b868707286e5cf2f952ede3` |
| [route_028 bit 1 兩個 CLR 及 64 個 RFDC→AGC 同接點](../results/ps_board_028_watchdog_bit1_pfs_001/QA.json) | MEASURED_ROUTE_028_WATCHDOG_BIT1_MAPPED_STORAGE_AND_EDGE_SCOPE | 7958 | `2635e0abf12aa0e6ed43f1f57c3abc49727fba1921db1aa0748b036ed6448d2e` |
| [route_028 唯讀副本接點覆核收據](../results/ps_board_028_watchdog_bit1_pfs_001/RECEIPT.json) | MEASURED_ROUTE_028_WATCHDOG_BIT1_MAPPED_STORAGE_AND_EDGE_SCOPE | 4468 | `29eafb7285b8132cab86982b0eb674f635b4f6176976480d3a184181633c2618` |
| [route_027／028 UDP、ADC→DAC 逐端點與 bit 1 例外範圍](../results/ps_board_route_027_028_clock_regressions_001/QA.json) | MEASURED_027_028_REGRESSION_ENDPOINT_DELTAS_AND_BIT1_SCOPE | 164295 | `b5553d00c0b49af55a6b6a5b46b49f06fd099ca00a0cf2ef5c3a3c06756690de` |
| [route_028 新增違例分析報告](../results/ps_board_route_027_028_clock_regressions_001/REPORT.md) | REVIEWED_CLOCK_ENDPOINT_REGRESSIONS_AND_BIT1_SCOPE | 2492 | `d9638c1c06674f64f922255f6b9cf1603409d1540d93e2a613baab2f8ff8ce09` |
| [兩次 Vivado 已結束後的輸出補驗](../results/ps_board_route_027_028_clock_regressions_001/RECEIPT.json) | MEASURED_027_028_REGRESSION_ENDPOINT_DELTAS_AND_BIT1_SCOPE | 3565 | `141d5e83bbdc47c9d070403731c4c15d1ce10c9165ef1215452393590a82701b` |
| [HWE 同拍 22 案與成對子模組綜合計畫](../results/rx_time_tx_bram_preparation_001/HWE_PACKET_RETIRE_CLEAR_001/PLAN.json) | BOUND_HWE_RETIRE_STORAGE_CANDIDATE | 147309 | `6522a39a3d4d4c4251bea8920b0a035c2e3df5cf4e53411935153035d5b20832` |
| [HWE 同拍 22 案 XSim 實際終態](../results/ps_hwe_packet_retire_clear_001/simulate/TOOL_RESULT.json) | PASS_HWE_PACKET_RETIRE_CLEAR_EQUIVALENCE_22 | 1452 | `7749459e27d214d5fdb5ca44d7886f033e12007d635381c7049562eef544e0a5` |
| [HWE 首次 XSim 通過與合成後暫存器假設失敗收據](../results/ps_hwe_packet_retire_clear_001/RECEIPT.json) | XSIM_PASS_SYNTH_POSTCHECK_EXPECTED_768_GOT_760 | 7406 | `351815eeba04b959b9b8bacfdf83632e11c7c382da3aff2e738c92e16ce3a4ed` |
| [HWE 退役清零成對綜合與 22 案 XSim](../results/ps_hwe_packet_retire_clear_synth_002/QA.json) | MEASURED_HWE_RETIRE_CLEAR_PAIRED_SYNTH_AFTER_STORAGE_CENSUS | 6032 | `16695be80828bb9d7e245e0832250fe13cc2f846717922522cdfe11b9f17b0d1` |
| [HWE 退役清零候選局部驗收報告](../results/ps_hwe_packet_retire_clear_synth_002/REPORT.md) | REVIEWED_HWE_RETIRE_R_REMOVED_CE_REMAINS | 1754 | `f7ec701c0c894f8cf6122bd3114b698a19009e6d825e274d1f197e5c44f7be13` |
| [HWE 成對綜合補測正式收據](../results/ps_hwe_packet_retire_clear_synth_002/RECEIPT.json) | MEASURED_HWE_RETIRE_CLEAR_PAIRED_SYNTH_AFTER_STORAGE_CENSUS | 6460 | `93cd03acb7b186bcb21ea78e66dcbb5f2a823394742a634ec5c835d20b8918b0` |
| [route_027 原始 Vivado 查詢與 Python 路徑錯誤收據](../results/ps_board_027_clock_regression_scope_001/RECEIPT.json) | VIVADO_QUERY_PASS_REVIEW_SCRIPT_RELATIVE_PATH | 4273 | `efcf0ac6dcd3527ffc522de6924aad4ca228038454edee06aa0272213e94ff1d` |
| [route_028 原始 Vivado 查詢與 Python 路徑錯誤收據](../results/ps_board_028_clock_regression_scope_001/RECEIPT.json) | VIVADO_QUERY_PASS_REVIEW_SCRIPT_RELATIVE_PATH | 4273 | `9f7c94988398c0d00b65c170b19a55ab469e53f0657f81e31b39ccd50e129b83` |
| [HWE 共用 bank 三版綜合與逐拍量測](../results/ps_hwe_shared_packet_bank_synth_003/QA.json) | MEASURED_HWE_SHARED_BANK_CYCLE_EQUIVALENCE_AND_SYNTH | 20254 | `4ccf6edd76d5f57c836504f624980f6503fa762fe37aee0ab08baf9612bf0baf` |
| [HWE 共用 bank staging CE Tcl 接點覆核](../results/ps_hwe_shared_packet_bank_synth_003/STAGED_CE_AUDIT.json) | VERIFIED_HWE_STAGED_CE_ACTUAL_TCL_LISTS | 2314 | `678b36e02c62a56963509ba1f05f60ba19f2dc26e514054ce26bc9da5f46255e` |
| [HWE 共用 bank 離線驗收報告](../results/ps_hwe_shared_packet_bank_synth_003/REPORT.md) | REVIEWED_HWE_SHARED_BANK_FUNCTION_AND_LOCAL_TIMING | 2312 | `8892e5019c509daa64122b375e7823fa9402c2676c2fa1cc2f3bc8541399c1d1` |
| [HWE 共用 bank 綜合比較正式收據](../results/ps_hwe_shared_packet_bank_synth_003/RECEIPT.json) | MEASURED_HWE_SHARED_BANK_CYCLE_EQUIVALENCE_AND_SYNTH | 8347 | `66a45278e50a7ae3dd4e7e5bb01c61e887236b74368ea8f49b39f9ec0f2ab59a` |
| [HWE 首次 28 案 XSim 通過、首次綜合名稱覆核失敗](../results/ps_hwe_shared_packet_bank_001/RECEIPT.json) | XSIM_PASS_SYNTH_SCOPE_NAMES_MISSING_PREFIX | 7384 | `2e8dafb8d52e40256c4c1f8c4d091897f0afcd89638416b3e4cfc2e49514327c` |
| [HWE 第二次綜合保存原版 DCP、staging 索引未匹配](../results/ps_hwe_shared_packet_bank_synth_002/RECEIPT.json) | ORIGINAL_DCP_SAVED_STAGING_NAMES_UNMATCHED | 2942 | `3812a4ba589575d90a5288087ee1f3eb53c598eea99c8984ffcc9eec5a93be29` |
| [synth_026 唯一 HWE 共用 bank 的 RTL 掛載](../results/ps_generated_board_synth_026/RTL_MOUNT.json) | VERIFIED_HWE_SHARED_BANK_CLONE_MOUNT | 1137 | `723b713235b2543b068eba6fc00507e061c6c4b5517927e84b6f9bb94eff8576` |
| [synth_026 整板綜合正式收據](../results/ps_generated_board_synth_026/RECEIPT.json) | PASS_BOARD_SYNTH_NETLIST_REPORTS | 5949 | `8d41d816acab59626e646e113a277ca20b40769110316ff8832d40087141f42d` |
| [synth_026 NET1 實際載入與 114 份其餘子網表核對](../results/ps_generated_board_synth_026/QA.json) | VERIFIED_HWE_ONLY_CHANGE_DAC_SCOPE_RETAINED | 6923 | `cb6c53827caf9c41bd20733bd850403fa63c8d2ad00a428ee8d307606b9632c6` |
| [route_029 同約束實作計畫](../results/rx_time_tx_bram_preparation_001/BOARD_029_HWE_SHARED_IMPLEMENTATION_001/PLAN.json) | BOUND_ROUTE_029_SAME_CONSTRAINTS_EXTRA_TIMING_REPORTS | 205701 | `179af14ac2949cc67caa68d83271dd4cf5ea1137a8b747e22cfd60298a970bf5` |
| [route_029 掛載合格綜合種子](../results/ps_generated_board_route_029/IMPLEMENTATION_INPUT.json) | VERIFIED_ROUTE_029_SYNTH_SEED | 663 | `b0b65479f7cbd126a1b4ef710974d3675c9eacdb477cde4fb7cb9d17ce286196` |
| [同 synth_026 HWE 的封存 NET1/MAC 重放](../results/ps_board_029_shared_hwe_net1_mac_001/QA.json) | VERIFIED_SHARED_HWE_IN_GENERATED_NET1_MAC_FIXTURE | 2872 | `5b392fda253ed31b58847170d3a28e7e05bc61119f4d6d26f740a8bd43246534` |
| [同版 HWE NET1/MAC 六個程序正式收據](../results/ps_board_029_shared_hwe_net1_mac_001/RECEIPT.json) | VERIFIED_SHARED_HWE_IN_GENERATED_NET1_MAC_FIXTURE | 11045 | `bcb499a088f0fa69269f37c7c9e12f7cd25609630b069f92833cc93bf07eadc6` |
| [route_029 放置前 DAC 108 筆與 PFS 四組](../results/ps_board_029_pre_place_acceptance_001/QA.json) | VERIFIED_029_PREPLACE_DAC_AND_PFS_SCOPE_WITH_SAME_OVERLAYS | 4540 | `c73eebfb341d4919842461d4a7f8e3f521dbd77e3de2594f8d81c49a92420a42` |
| [同版 HWE 與封存 FCG1／FFT／MAC 治具綁定](../results/ps_generated_joint_xsim_020/HWE_JOINT_BINDING.json) | VERIFIED_EXACT_SHARED_HWE_AND_FIXED_JOINT_FIXTURE_BINDINGS | 14061 | `1d011fa8956c2abeb736ff965029d2f19563e6af530cc9df5171dfac54b1b519` |
| [整輪聯測只替換 HWE 的固定計畫](../results/rx_time_tx_bram_preparation_001/BOARD_029_HWE_JOINT_001/PLAN.json) | BOUND_ARCHIVED_BOARD_021_JOINT_WITH_SYNTH_026_HWE | 1008008 | `dc60c1b6ba500dbec1fdacecbf40a7d4e93e0090946073c22b080666faaf9e19` |
| [HPM1 初次 XPM 在 PS 停鐘已解除的 FAIL](../results/ps_hpm1_startup_cdc_001/RECEIPT.json) | STOPPED_PS_XPM_INIT_RELEASE_MISMATCH | 5666 | `af6f478f066c6e7f19eb1b47a069773574ed291f22265d44c58afef9403b67dc` |
| [HPM1 INIT0 五案與實際網表輸入錐](../results/ps_hpm1_startup_cdc_002/QA.json) | VERIFIED_HPM1_STARTUP_CDC_CANDIDATE_XSIM_AND_SYNTH | 3437 | `fe2f05cf0ad0a794aa3cf24c6f3512c3cb564a389bc1fd0fa6a108cddcd73266` |
| [HPM1 原三頁 CSR／PFS 逾時回歸](../results/ps_hpm1_startup_cdc_aperture_001/QA.json) | VERIFIED_HPM1_LOCAL_STARTUP_IN_THREE_PAGE_AND_PFS_FIXTURE | 1645 | `2aaa2f5947ba423cf5e8ad529ade9fb0b61f81bb2cf3b22d909d115459db8e25` |
| [HPM1 啟動 CDC 獨立驗收](../results/ps_hpm1_startup_cdc_002/REPORT.md) | REVIEWED_HPM1_LOCAL_STARTUP_EVIDENCE | 1699 | `b0b68cfdcc3843c1af0f3341b1828340c1df4cac668d932b4696fea42455cc91` |
| [route_029 正式整板繞線收據](../results/ps_generated_board_route_029/RECEIPT.json) | PASS_BOARD_ROUTE_REPORTS | 7761 | `c945f515f0b3d53b5be53dd64c3cbc44d49d318654f8fd89651afdee66823b67` |
| [route_029 44 組時脈、HWE 與 reset 路徑正式比對](../results/ps_board_route_028_029_acceptance_001/QA.json) | MEASURED_028_029_HWE_TARGET_AND_BOARD_TIMING | 162801 | `c1204979beecfbf47144bcea63b18dbbcab66c8b3c599bc04dc4cb219e2b5847` |
| [route_029 正式整板驗收報告](../results/ps_board_route_028_029_acceptance_001/REPORT.md) | REVIEWED_HWE_GROUP_REMOVED_AND_BOARD_TRADEOFFS | 2800 | `0fad4496ba68698668b6b9660cf5da7da803ddf29ba106299cae436f34a4d32f` |
| [HPM1 啟動 reset 實際 FDCE INIT0](../results/ps_hpm1_startup_cdc_002/MAPPED_INIT_AUDIT.json) | VERIFIED_HPM1_LOCAL_RELEASE_FDCE_INIT0_AND_ASYNC_REG | 886 | `4d277298ecff108b5d02cedf0a06c10f01c30ae53a94ee16014010f0191ee744` |
| [route_029 bit 4 RF 與 AGC 原 64 個接點計畫](../results/rx_time_tx_bram_preparation_001/BOARD_029_BIT4_RF_AND_AGC_001/PLAN.json) | BOUND_LOCAL_BIT4_AND_MATCHED_AGC_MATRIX | 147385 | `ee9bf029d53eaae245abe77f4804efdd4f6389dbe709344350da3a8078399d9b` |
| [route_029 兩個 PFS bit 4 recovery 與 64 個 AGC 同接點](../results/ps_board_029_bit4_rf_scope_001/QA.json) | MEASURED_029_PFS_BIT4_RF_SCOPE_AND_MATCHED_RFDC_AGC | 13116 | `8625530f8baf7961b79829e8f05a94018be6d120e67d623c2f9bccb15478e092` |
| [route_029 bit 4 鎖定範圍與 AGC 離線報告](../results/ps_board_029_bit4_rf_scope_001/REPORT.md) | REVIEWED_029_BIT4_AND_MATCHED_AGC | 1213 | `d32341726bd6c3db01ece338e170597ad36e4e77c729dec25b2023cbd05cc073` |
| [route_029 ADC 同域 574 個 PS reset 同源違例](../results/ps_board_029_bit4_rf_scope_001/ADC_RESET_GROUP.json) | MEASURED_029_ADC_RESET_SOURCE_574_ENDPOINTS | 1496 | `fe86a853a9a31a51984363c0d3552f4a2225e1c9f8c6b4a493d3a90caa0a81b5` |
| [route_029 本機副本接點複查收據](../results/ps_board_029_bit4_rf_scope_001/RECEIPT.json) | MEASURED_029_PFS_BIT4_RF_SCOPE_AND_MATCHED_RFDC_AGC | 4408 | `fcc221f1aea506fd9fe19ce5cddc43ac6a1660a85d853145970e980eaf4fbb68` |

- 2026-11-19 [route_028／029 ADC reset 574 同接點與 PFS 本地 recovery](../results/ps_board_route_028_029_matched_adc_reset_pfs_001/REPORT.md)。RXR 154→493 負 slack，邏輯延遲中位增加 0.201 ns；AGC 0→81，連線延遲中位增加 1.701 ns。PFS 本地 recovery −0.106 ns／removal +0.901 ns。
- [RXR bank-context CE XSim／OOC](../results/ps_board_029_rxr_context_ce_001/REPORT.md)及[原 generated 子模組比較](../results/ps_board_029_rxr_context_parent_001/REPORT.md)。15 案同拍；同名 CE +0.297 ns，RAMB36 51→72。
- [PFS RF 冷啟動 guard 的 26 案與 D／CLR 核對](../results/ps_board_029_pfs_rf_clock_guard_001/REPORT.md)。[首次 generated 查詢](../results/ps_board_029_pfs_rf_guard_native_001/RECEIPT.json)有 Tcl 階層定位錯誤，已保存。
- [PFS 原 generated 子模組 guard→D 與 26 條來源／CLR 組合](../results/ps_board_029_pfs_rf_guard_native_003/REPORT.md)。原 armed→RF CLR 仍計時，不能把 OOC CDC 摘要變化當整板改善。
- [route_029 HWE 完整兩格聯測](../results/ps_generated_joint_xsim_020/REPORT.md)已 PASS。兩個 97,440 B RX 格、247,552 DAC、57,835 BRAM 與六份 MAC／owner／次序 trace 同封存。
- [synth_027 單一 PFS guard 的固定綜合計畫](../results/rx_time_tx_bram_preparation_001/BOARD_030_PFS_RF_GUARD_SYNTHESIS_001/PLAN.json)已啟動。綜合與放置前 STA 待終態。
- [synth_027 單一 PFS guard 綜合結果](../results/ps_generated_board_synth_027/REPORT.md)已通過，只改 PFS 子 DCP，其餘 114 個相同。
- [PFS 單一候選 opt 後放置前比較計畫](../results/rx_time_tx_bram_preparation_001/BOARD_030_PFS_RF_GUARD_PREPLACE_001/PLAN.json)已啟動。
- [放置前首次缺 RF recovery 清單收據](../results/ps_board_030_pfs_guard_pre_place_001/RECEIPT.json)已保存，[修正版固定清單計畫](../results/rx_time_tx_bram_preparation_001/BOARD_030_PFS_RF_GUARD_PREPLACE_002/PLAN.json)已重跑。
- [候選 opt 成功但狀態檢查誤停收據](../results/ps_board_030_pfs_guard_pre_place_002/RECEIPT.json)已保存，[候選 opt DCP 副本唯讀查詢](../results/rx_time_tx_bram_preparation_001/BOARD_030_PFS_RF_GUARD_PREPLACE_003/PLAN.json)沿用已完成基線。
- [PFS 單一候選整板放置前比較完成](../results/ps_board_030_pfs_guard_pre_place_003/REPORT.md)。guard→D +3.628／−0.058 ns，setup 仍 2,145；Critical CDC 少三個報表列，原相應路徑仍受查核。
- [PFS 單一候選放置後比較](../results/ps_board_030_pfs_guard_placed_001/REPORT.md)。guard→D hold +0.067 ns，armed→CLR 最差 −3.371 ns。
- [RD 主線掛入與瀏覽器回歸](../results/rd_mainline_mount_002/REPORT.md)。63 項、兩個合成視窗及 P3／R0 三張封存影像通過。
- [現行 RXM1 時間來源與 RD 核對](../results/rd_current_rxm1_metadata_001/REPORT.md)。synth_027 的資格線為 0，_020 的 24 個 RXM1 header flags 為 0，兩格 SHA 連到主線 R0 瀏覽器測試。
- [route_030 PFS 單一候選繞線後實測](../results/ps_generated_board_route_030/REPORT.md)。guard D hold +0.166 ns；ADC 同域 648→819，156 條 UDP reset→SID1 同路徑全數退步。
- [route_029／030 同起迄點 ADC 與 SID1 路徑](../results/ps_board_route_029_030_matched_adc_sid1_001/REPORT.md)。ADC FFT→RXR 0→654 負裕量，連線延遲中位增加 0.491 ns。SID1 同域 156 條仍違例，退步分散於 reset 後的取消與完成連線。
- [route_029 SID1 發行／完成條件候選計畫](../results/rx_time_tx_bram_preparation_001/BOARD_029_SID1_ISSUE_COMPLETION_001/PLAN.json)。保留現行 reset，使用原整合治具重放。同拍條件驗算覆蓋 1,024 組布林輸入。
- [候選首次受限環境 XSim 收據](../results/ps_board_029_sid1_issue_completion_001/RECEIPT.json)記錄模擬啟動 Tcl 例外。[相同 RTL 與治具的主機重試](../results/ps_board_029_sid1_issue_completion_002/REPORT.md)通過 16 個 datagram，12,272 筆選定 trace 逐行一致。
- [synth_028 單一 SID1 子網表綜合](../results/ps_generated_board_synth_028/QA.json)核對實際載入與生成 RTL 來源，其餘 114 個子 DCP 的 SHA 相同。[route_029 原 opt 查詢](../results/ps_board_029_sid1_opt_001/QA.json)量到原 156 個端點及完整 issue 到 consume 路徑。
- [候選首次 opt 停止的收據](../results/ps_board_031_sid1_opt_001/RECEIPT.json)記錄 XPR 相對路徑缺少 nominal_reference_clocks.xdc。[修正後計畫](../results/rx_time_tx_bram_preparation_001/BOARD_031_SID1_OPT_001/PLAN_candidate_002.json)使用同一份已封存約束檔。
- [候選 opt 寫出 DCP 後的外層報告誤停](../results/ps_board_031_sid1_opt_002/RECEIPT.json)。[同 DCP 副本唯讀計畫](../results/rx_time_tx_bram_preparation_001/BOARD_031_SID1_OPT_001/PLAN_candidate_003.json)沿用已生成候選與已完成的基線量測。
- [route_029 與 SID1 候選放置前配對](../results/ps_board_029_031_sid1_opt_compare_001/REPORT.md)。原 156 條全部少 3 級，裕量中位 +0.687 ns，原本地 recovery／removal 與 31 筆 Critical CDC 接點一致。
- [SID1 單一候選 ExtraTimingOpt 放置計畫](../results/rx_time_tx_bram_preparation_001/BOARD_031_SID1_PLACED_001/PLAN.json)。比較原 156 條、SID1 reset、64 筆 RFDC→AGC、ADC 違例來源與全板時脈／CDC。
- [候選 place 完成與基線 Tcl 中止收據](../results/ps_board_031_sid1_placed_001/RECEIPT.json)。補上 `rf_owner_cone::pin` 的來源後，[基線重查計畫](../results/rx_time_tx_bram_preparation_001/BOARD_031_SID1_PLACED_001/PLAN_BASELINE_002.json)沿用已完成的候選 placement 與報表。
- [隔離的 SID1 跨域 session reset 候選](../results/ps_board_029_sid1_session_release_scope_002/REPORT.md)。4,664 筆逐邊緣、原 16 個 datagram 與局部綜合通過。兩個跨域 CLR 改為首級 D，第一級 setup 仍有 −0.277 ns。
- [route_029 與 SID1 completion 候選放置配對](../results/ps_board_029_031_sid1_placed_compare_001/REPORT.md)。156 條維持正裕量，邏輯少 3 級，slack 中位 −0.093 ns。整板 setup／recovery 違例 160→50，ADC 73→36，RFDC→AGC 32→35。
- [route_031 單一 SID1 completion 候選繞線計畫](../results/rx_time_tx_bram_preparation_001/BOARD_031_SID1_ROUTE_001/PLAN.json)。使用同一份 placed DCP 與原 `NoTimingRelaxation` 策略，固定原 156 條及相鄰路徑。
- [synth_029 單一 SID1 session reset 整板綜合](../results/ps_generated_board_synth_029/QA.json)。114 個其餘子 DCP 的 SHA 一致。獨立於 route_031 的 [放置前同點查詢計畫](../results/rx_time_tx_bram_preparation_001/BOARD_032_SID1_SESSION_RESET_OPT_001/PLAN_candidate.json)維持同一批 XDC。
- [SID1 session reset 整板 opt 逐點比較](../results/ps_board_029_032_sid1_session_reset_opt_compare_001/REPORT.md)。Critical CDC 31→29，兩個首級 D setup 仍為 −1.083／−0.463 ns。原本地 CLR 有 STA，原 156 條裕量中位少 0.042 ns。
- [兩條 SID1 同步器首級 D 的資料延遲試驗](../results/ps_board_032_sid1_session_reset_data_bounds_001/REPORT.md)。4.069 ns 要求、兩條裕量 +3.832 ns，另 48 筆探測逐欄相同，本地 hold 仍待實際放置驗收。
- [route_031 繞線比較與離線工作基線](../results/ps_generated_board_route_031/REPORT.md)。156 條固定 SID1 全轉正，整板 WNS −3.055 ns／TNS −218.474 ns；ADC 同域 648→794、ADC→DAC 40→75。全板時序仍未閉合。
- [route_031 加單一 session reset 的整合 XSim](../results/ps_board_031_sid1_session_reset_rebase_joined_001/QA.json)。保留基線已用的 completion RTL，16 個 datagram、12,292 行 trace 一致。[綜合計畫](../results/rx_time_tx_bram_preparation_001/BOARD_032_SID1_SESSION_RESET_REBASE_001/PLAN_SYNTH.json)只掛入該 reset 檔。
- [route_029](../results/rx_time_tx_bram_preparation_001/BOARD_031_MATCHED_ADC_REGRESSION_001/PLAN_029.json) 與 [route_031](../results/rx_time_tx_bram_preparation_001/BOARD_031_MATCHED_ADC_REGRESSION_001/PLAN_031.json) 固定 882 條 ADC／ADC→DAC 同起迄點查詢計畫。對照兩版最差起點清單所見的變化。
- [882 條固定 ADC 路徑比較](../results/ps_board_029_031_adc_same_path_comparison_001/REPORT.md)。新 75 條 ADC→DAC 邏輯級數相同，連線中位 +1.115 ns；原 40 條同點全轉正。FFTC 和 RXR 序號群每個終點都換 region。
- [synth_030 單一 session reset 從 route_031 綜合成功](../results/ps_generated_board_synth_030/QA.json)。114 個其他子 DCP 的 SHA 一致，整合回歸已對同一批 completion RTL。
- [synth_030 同版 opt 與兩條資料延遲重驗計畫](../results/rx_time_tx_bram_preparation_001/BOARD_032_SID1_SESSION_RESET_REBASE_001/PLAN_OPT.json)。用同一份 DCP 量約束前後，逐欄核對其餘 48 筆及原 156 條 setup。
- [route_031 同版 SID1 session reset opt 驗證](../results/ps_board_031_session_reset_rebased_opt_001/REPORT.md)。兩條首級 D 裕量 +3.832 ns，另 48 筆及 156 條同版報表維持。較 route_031 原 opt，Critical CDC 31→29。
- [ADC→DAC 最後 25 條 net 的實體位置](../results/ps_board_029_031_adc_same_path_comparison_001/ADC_DAC_GEOMETRY.md)。兩版 752 個 leaf 身分相同，格距中位 67→157，原 75 條最後一段中位 +0.730 ns。[23 個 MUXF8 軟性放置](../results/rx_time_tx_bram_preparation_001/BOARD_031_ADC_DAC_MUX_PLACED_001/PLAN.json)已啟動。
- [單一 SID1 session reset 的整板放置](../results/ps_board_032_session_reset_placed_001/REPORT.md)。兩首級 D 最差 +3.553 ns，本地同步級間 hold 最差 +0.049 ns，原 156 條全改善。整板 setup／recovery 端點 50→821，保留為放置證據。
- [23 個 MUXF8 軟性放置實測](../results/ps_board_031_adc_dac_mux_placed_001/REPORT.md)。23 個最終在 X1Y4，75 條逐對裕量中位差 −0.029 ns，整板 setup／recovery 端點 50→2,225。保留原離線基線。
- [舊 side-info 完成同步器相位掃描](../results/ps_board_031_adc_udp_status_cdc_sim_002/REPORT.md)。4.069 ns 輸入在 6,398 個相位中有 2,330 個漏取，12.800 ns 對照全捕捉。既有整合 fixture 將該輸入固定為 0。[初次隔離收據](../results/ps_board_031_adc_udp_status_cdc_sim_001/RECEIPT.json)保留 XSim 初始化錯誤。
- [生成版 UDP 碎片化狀態機的 legacy 完成輸入](../results/ps_board_031_legacy_fragment_gate_sim_001/REPORT.md)。使用合成 TLAST 控制相位，漏取時停在 IDLE，捕捉與保持電平各讓兩個 grid 字完成一次。
- [實際生成 packetizer 與 UDP 碎片化握手](../results/ps_board_032_legacy_tlast_boundary_004/REPORT.md)。12 個單拍全在 ADC 接受、3 個 UDP 漏取。背壓時過早 50.5495 ns 繼續，相鄰兩末拍合併為一次；共同 reset 後完成新 grid。前三次工具與 fixture 修正有獨立收據。
- [由生成 S02→M00 資料握手產生完成](../results/ps_board_032_legacy_udp_completion_005/REPORT.md)。隔離候選通過 19 個 XSim 案例，12 單拍全結束、背壓等實際接收、相鄰末拍各取一次，S00／S01 四個 terminal 皆不觸發。共同 reset 已驗證。
- [S02 與碎片化器各自 reset](../results/ps_board_032_legacy_udp_split_reset_001/REPORT.md)。S02 被 reset 時既有半包失去 TLAST，S00 16 拍送出窗 0 握手。單獨碎片化器 reset 保留舊完成並被下一格取用。
- [SID1 frame FIFO 的未完成封包回退](../results/ps_board_032_legacy_frame_abort_001/REPORT.md)。以 8-beat 隔離 fixture 驗證局部 abort、已提交封包背壓、overflow 與共同 reset。
- [Sticky fault 首級 D 的獨立時序量測](../results/ps_board_032_sticky_fault_bound_001/REPORT.md)。route_031 副本套一條 datapath-only，首 D −2.585→+3.858 ns，本地 hold +0.066 ns。12 個周邊探測與所有 2,376 條 CDC 接點身分一致。
- [生成 S02 交界完整封包與完成生命期](../results/ps_board_032_legacy_s02_path_001/REPORT.md)。七種 legacy profile 最大案例 874 words，五種 reset／回饋／異常皆過。874-word M00 尾拍同原點比直通增加 5.6128 µs。OOC opt 2 RAMB36E2／1 RAMB18E2，UDP setup／hold +4.700／+0.060 ns。
- [實際 Stream Manager、S00、S02 與生成 soft_reset](../results/ps_board_032_s02_stream_manager_owner_001/REPORT.md)。descriptor owner 結束時保留 legacy 完成，取消前的完成使用數為 0。原 16 datagram 的 12,292 行 trace 一致。1.1 Vivado 封裝保留 61 scalar pin 與五介面，新增 side_info_take。
- [S02 隔離整板 BD 核對](../results/ps_board_033_legacy_s02_bd_review_001/QA.json)。Vivado 生成後逐項核對 S02 及 M00 的六個握手與資料訊號，54 個位址區段一致。ADC 域的 TLAST 送入原參數的跨時脈轉換器。UDP 域完成與 take 接上 Stream Manager 1.1。
- [S02 整板 BD 原始執行收據](../results/ps_board_033_legacy_s02_bd_004/RECEIPT.json)。Vivado 退出碼為 0。外層稽核因 TX M05 轉換器重新編號而中止，後續用已封存生成結果逐項核對 TX 的接腳、時脈、RTL 與參數。[S02 整板綜合計畫](../results/rx_time_tx_bram_preparation_001/BOARD_033_LEGACY_S02_SYNTH_001/PLAN.json)
- [synth_031 綜合與實際 S02 子 DCP](../results/ps_board_033_legacy_s02_synth_review_001/QA.json)。Vivado 綜合和報表階段均完成，S02 的 2 顆 RAMB36E2、1 顆 RAMB18E2 及 fault debug net 皆保留。外層審核在預設 100 筆連結訊息上限後缺少 TX M05 的直接讀取紀錄。25 個周邊 DCP 重生成，另 87 個的 SHA 一致。
- [S02 放置前量測第一次收據](../results/ps_board_033_legacy_s02_opt_001/RECEIPT.json)。隔離專案缺少 XPR 相對位置的時脈 XDC，停在連結前。[補入同 SHA 時脈 XDC 的量測計畫](../results/rx_time_tx_bram_preparation_001/BOARD_033_LEGACY_S02_OPT_002/PLAN.json)逐項綁定 112 個非目標基線子 DCP，保留候選 Stream Manager、S02 轉換器、儲存路徑與重新編號的 TX M05 轉換器。
- [S02 整板放置前報表](../results/ps_board_033_legacy_s02_opt_reports_001/QA.json)。使用已完成的 opt DCP 副本量測。實際連結核對 112 個基線子 DCP 與 4 個候選子 DCP。與基線同階段相比，整板 setup WNS −1.893 ns，違例端點 2,145→2,144。五組 S02 UDP 接點 setup／hold 探測最差為 +3.392／+0.072 ns。
- [S02 新 CDC-10 的驅動與本地時序](../results/ps_board_033_s02_reset_observer_001/QA.json)。舊 raw TLAST 的 CDC-10 消失。新 reset observer 的兩個 CLR 由兩個 ADC 域 FF 經 AND LUT 驅動。三段本地 UDP 暫存器路徑均在 STA 範圍，放置前 setup／hold +5.956／−0.055 ns。21 個時脈的定義一致（完整報表含 83 個非空白行），Critical CDC 總數 31，端點明細載於 QA。
- [分離 S02 reset 來源的隔離 XSim](../results/ps_board_033_s02_reset_split_xsim_001/QA.json)。256 組狀態轉換、32 次 4.069 ns 短脈衝與 cancel 後重啟驗證通過，原 guard 與候選共 4,682 個 UDP 邊緣一致。
- [分離 S02 reset 的局部綜合與 opt](../results/ps_board_033_s02_reset_split_ooc_001/QA.json)。四個 CLR 由各自 ADC FF 直接驅動，局部 CDC 報表無 CDC-10。八筆本地 setup／hold 探測皆有 STA。下一階段在整板副本確認兩個實際訊號的接線。
- [分離 S02 reset 的整板 BD 生成與接線核對](../results/ps_board_033_s02_split_reset_bd_003/QA.json)。用獨立 module reference 掛載 fabric reset 與 soft_reset 末級輸出。原 ADC 資料 reset、S02 AXI、M00 完成與位址圖逐項核對。先前的 [module reference 更新中止](../results/ps_board_033_s02_split_reset_bd_001/RECEIPT.json)和[同名重建使用舊腳位](../results/ps_board_033_s02_split_reset_bd_002/RECEIPT.json)均有封存。分離版尚待整板綜合與時序。

- [分離版整板生成的 S02 與 Stream Manager 數位聯測](../results/ps_board_033_s02_split_reset_manager_xsim_002/QA.json)。沿用 BD 生成的 converter、S02 路徑、交換器與 reset，兩案 10/10、8/8 個資料字到達 M00。取消前舊完成使用 0 次，新完成使用 1 次。回饋與重新開放各 17.4055、48.0000 ns。[第一次啟動例外](../results/ps_board_033_s02_split_reset_manager_xsim_001/RECEIPT.json)後從同 SHA 的 XSim 模型執行。

- [分離 S02 的整板綜合與生成接線聯測](../results/ps_board_033_s02_split_reset_synth_review_001/REPORT.md)。117 個子 DCP 各連結一個實例，包含 BD 目錄以外的 FFT converter。板頂腳位一致且黑盒 0。兩組 reset 在綜合時各經一個 LUT1，opt 後的直接驅動與 CDC 另行量測。

- [S02 分離 reset 整板 opt](../results/ps_board_033_s02_split_reset_opt_001/QA.json)。116 個其他子 DCP 固定。四個 CLR 的反相已吸收到 FDCE。原 CDC-10 消失，同一 fabric FF 同步至 PFS 與 S02 的兩支 ADC→UDP 路徑變成 CDC-11，Critical 31→32。44 個時序群與 21 個時脈納入比對。
- [分離 S02 的七種 profile 與超長 fault 的 AXI 讀回](../results/ps_board_033_s02_split_reset_profiles_002/QA.json)。ADC 與 M00 各比對 3,499 個 side words。1,026 字的超長包在 M00 送出 0 字，overflow 一次，取消後 fault 保留。四次數位 AXI 狀態讀回均為 0x53490000，整體 UDP reset 後正確收回兩字。[初次測試宣告順序錯誤](../results/ps_board_033_s02_split_reset_profiles_001/RECEIPT.json)。

- [共用 PFS 末級的冷啟與暖 reset 數位比較](../results/ps_board_033_s02_shared_fabric_xsim_001/QA.json)。模擬 GSR 的 8 次取樣，直接取末級提早開放 6 拍，加上既有冷啟條件後為 0。暖 reset 4,711 拍一致，含 32 個短脈衝與兩次停鐘。[局部原版與共用版 OOC](../results/ps_board_033_s02_shared_fabric_ooc_001/QA.json)重現兩筆 CDC-11，改為一筆 ADC→UDP CDC-9，本地六條路徑均在 STA 範圍。[同階段完整報告](../results/ps_board_033_s02_split_reset_opt_001/REPORT.md)。

- [共用版整板 BD](../results/ps_board_033_s02_shared_fabric_bd_001/QA.json) 核對 S02 與 PFS 新接點、原 ADC reset、全部 AXI 與 54 個位址區段。PFS 為 0x00B0030000/4K、watchdog 96 拍。[生成接線的七組 profile、兩組完成／reset XSim](../results/ps_board_033_s02_shared_board_xsim_001/QA.json) 在 ADC 與 M00 各比對 3,499 字，超長 1,026 字在 M00 送出 0 字。[synth_033 前置檢查](../results/ps_generated_board_synth_033/RECEIPT.json) 仍要求舊 PFS RTL 檔名，綜合尚未啟動。synth_034 改為逐一核對六個共用 RTL 輸入。

- [共用版整板 synth_034](../results/ps_generated_board_synth_034/QA.json) 共 117 個實際連結，兩個替換實例為 PFS 與 S02，黑盒 0、板頂一致。兩組 CLR 各經 LUT1 通往實際 ADC FF。分離版與共用版在 synthesis 階段都將 PFS 目的端列為 CDC-9；分離版的兩筆 CDC-11 出現在 opt 階段，需同階段比對。[Host 對 S02 fault 的可見性](../results/ps_board_033_s02_shared_board_xsim_001/REPORT.md)。

- [共用 reset 整板 opt](../results/ps_board_033_s02_shared_fabric_opt_001/REPORT.md) 在固定 115 個其他 DCP 後量得目標兩筆 CDC-11 變為單一 CDC-9，全板 Critical 32→30。21 個時脈、44 個時序群，setup WNS/TNS −1.893／−1474.740 ns。SSB 0、+3.095 ns，64 條 RFDC→AGC 0、+0.988 ns。frame reset 本地 recovery／removal +5.708／+0.075 ns，原生 SID1 ADC→UDP recovery −1.328 ns。

- [共用 reset 與 route_031 放置結果](../results/ps_board_033_s02_shared_fabric_placed_001/REPORT.md)。六條本地 setup／hold 最差 +4.838／+0.078 ns。整板 setup 違例 50→1,005，ADC 36→770，RFDC→AGC 35→64。735 個新增 ADC 違例的 666 個來自同一 reset FF。保留 placed DCP 並逐對查兩份封存 DCP。

- [666 對 ADC reset→RXR 放置時序](../results/ps_board_033_shared_adc_reset_diag_001/REPORT.md)。基線 0、新版 666 個違例。同一對的 slack 差中位 −0.281 ns、邏輯 +0.011 ns、估計資料連線 +0.124 ns、skew −0.125 ns。兩版 424 個直接 leaf load 的名稱完全相同。兩版各 666/666 對有完整報告。

- [同版 ADC 和 FFT fault 通過指定交界的 STA](../results/ps_board_033_shared_adc_fft_fault_scope_001/REPORT.md)。經 SSB input_fault 的 reset 路徑 650/666 超時，FFT counter 直達相同端點最差 +0.102 ns。ADC 時間資格接常數 0，FFT 時間 context 的來源與編譯 DCP 已核對。
- [保留預解碼的單一 reset 候選](../results/ps_board_033_predecode_reset_cofactor_001/REPORT.md)。8/15,474 字幀各比較 4,182／66,046 次。局部 opt 的 reset→input_fault 縮短 0.451 ns，FFT→write-tag fault 增加 0.210 ns，SSB counter 兩版同為 +3.256 ns。

- [整板工程原生 SSB 子 synthesis](../results/ps_board_033_predecode_reset_child_001/QA.json)。Vivado 實際讀取三份候選 RTL 與原 context queue，其他 116 個子 DCP 的 SHA-256 維持一致。

- [單一 SSB reset 整板 opt](../results/ps_board_033_predecode_reset_board_opt_001/REPORT.md)。同 666 對 reset 中位 +0.441 ns、FFT 中位 −0.039 ns。Setup 2,144→1,943 個端點，44 個時序群只變動 ADC 同域 setup，Critical CDC 的 30 個接點相同。

- [單一 SSB reset 整板放置](../results/ps_board_033_predecode_reset_placed_001/REPORT.md)。目標 reset 違例 650→645、FFT 0→6，全板 setup 1,005→2,153。SSB counter 0、+3.170 ns，FCG1 release 成為 1,347 個 ADC 端點的最差起點。

- [FCG1 release 的 1,347 對與放置資源比較](../results/ps_board_033_predecode_fcg_release_diag_001/REPORT.md)。同一對的估計連線、邏輯、skew 中位變化 +0.566／−0.027／−0.082 ns。原生 FCG1 網表與 12 個直接負載相同，最差分支改經 observed_window_source。

- [FCG1 固定兩個 FFT 分支的 1,347 對時序](../results/ps_board_033_fcg_window_branch_001/REPORT.md)。window 分支最差 +0.501→−0.221 ns，core +0.212→+0.032 ns；本版 1,347 個最差皆經 window→source_faults[28]。

- [Window-source 兩顆 LUT 的 12 個輸入](../results/ps_board_033_fcg_window_inputs_001/REPORT.md)。48 個整板／固定端點 setup、hold 查詢。第一顆六個輸入均負，第二顆僅與第一顆相接的 I5 為負。

- [單 LUT 查詢標籤修正](../results/rx_time_tx_bram_preparation_001/BOARD_033_WINDOW_LUT_LOCAL_PLACE_002/CORRECTION.diff)。[首次執行](../results/ps_board_033_window_lut_local_place_001/RECEIPT.json)在移動前停止，修正版已在新目錄啟動。

- [空 BEL 查詢修正](../results/rx_time_tx_bram_preparation_001/BOARD_033_WINDOW_LUT_LOCAL_PLACE_003/CORRECTION.diff)。[第二次執行](../results/ps_board_033_window_lut_local_place_002/RECEIPT.json)的 8,082 筆基準逐 byte 吻合，裝置佔用屬性回傳空值，移動尚未執行。

- [站內 C_O 佔用衝突](../results/ps_board_033_window_lut_local_place_003/trial/stderr)。303,650 個 primitive 的完整位置清冊中，幾何範圍內有 14 個全空座標。[以全空 site 試驗](../results/rx_time_tx_bram_preparation_001/BOARD_033_WINDOW_LUT_LOCAL_PLACE_004/CORRECTION.diff)。

- [單顆 window LUT 的移位與逐點量測](../results/ps_board_033_window_lut_local_place_004/work/MOVE.tsv)。FCG1 1,347 個端點全轉正。整板報告因 DAC 查詢缺共用函式中止，[新結果目錄](../results/ps_board_033_window_lut_local_place_report_001/INPUT.json)從該次已保存的 DCP 補報。

- [單 LUT 整板結果及端點配對](../results/ps_board_033_window_lut_local_place_report_001/REPORT.md)。FCG1 的 1,347 條固定路徑全轉正，但全部端點仍由 ADC reset 違例，另增加 420 個。[兩版固定 1,767 個端點的分支查詢](../results/ps_board_033_window_valid_reset_paths_001/INPUT.json)已啟動。

- [1,767 條 reset 路徑的競爭分支](../results/ps_board_033_window_valid_reset_paths_001/REPORT.md)。固定 SSB 分支的各端點前後裕量相同。valid 分支最差 −0.143→−0.549 ns，主因為 valid→I1 連線 0.071→0.710 ns。[共同下游的唯讀負載觀測](../results/ps_board_033_window_output_loads_001/INPUT.json)已在原放置啟動。

- [原位 window 的 43 個輸出負載](../results/ps_board_033_window_output_loads_001/REPORT.md)。5 個負 setup 穿過 FFT fault，另 38 個最少 +1.005 ns。五條最差路徑最後六段同名 RXR 資料連線合計 1.303 ns，全部 43 個 hold 皆為正。

- [現版 RXR 原生 bank CE 子綜合](../results/ps_board_033_rxr_context_ce_child_001/QA.json)。原 RXR DCP SHA 與 route_029 相同，17 個已編譯 RTL 僅換 producer。[本版 SSB 與 RXR 的兩格聯測](../results/ps_generated_joint_xsim_021/INPUT.json)已啟動。

- [兩格聯測 _021 展開中止](../results/ps_generated_joint_xsim_021/REPORT.md)。舊除錯觀測名稱已定位；[_022 來源與模組綁定](../results/ps_generated_joint_xsim_022/RXR_SSB_BINDING.json) 通過，已進入資料模擬。[RXR 原生子綜合與同拍契約](../results/ps_board_033_rxr_context_ce_child_001/REPORT.md)。[整板單一 RXR 替換及固定路徑比較](../results/ps_board_033_rxr_context_ce_board_opt_001/INPUT.json)。

- [RXR 原生 17 個來源的 SOF／fault／TLAST 比對](../results/ps_board_033_rxr_fault_sof_001/REPORT.md)。七種注入在原版和候選同值，兩格各寫入 12,180 words、兩次 commit；末拍 fault 只寫 12,179、commit 0。整板 opt 日誌 117 個實載子 DCP 已核對，僅 RXR 雜湊不同。

- [單一 RXR bank CE 的固定整板 opt](../results/ps_board_033_rxr_context_ce_board_opt_001/REPORT.md)。其餘 116 個子 DCP 同 SHA；FCG1 206→527、FFT 194→527 個違例，指定 bank CE 多一級，整板 setup 1,943→2,019。RXR RAMB36 均 51，候選停在 opt。

- [生成 SID1 IP 與九個原生 RTL 的封包回歸](../results/ps_board_033_sid1_reset_native_joined_001/REPORT.md)。16 個 datagram、12,292 筆 trace 和結束時間相同，tagged credits 2、legacy 0。[共用 reset 與 SSB 基線的單一 SID1 整板比較](../results/ps_board_033_sid1_reset_ssb_opt_001/INPUT.json)。

- [SID1 遠端 reset 與現版 SSB 的整板 opt](../results/ps_board_033_sid1_reset_ssb_opt_review_001/REPORT.md)。實載 116 個其他子 DCP 不變，Critical CDC 30→28，兩首級 D +3.832 ns，八個本地 CLR 最差 +3.433／+0.041 ns；同步級間 hold −0.055 ns。[原工具收據的字串誤判](../results/ps_board_033_sid1_reset_ssb_opt_001/RECEIPT.json) 已獨立核對。

- [SID1 遠端 reset／現版 SSB 的整板放置](../results/ps_board_033_sid1_reset_ssb_placed_001/REPORT.md)
- [ADC packetizer→SID1 UDP 的停鐘與錯誤握手](../results/ps_board_033_sid1_packetizer_fault_003/REPORT.md)

- [現版 SID1、SSB、原 RXR 的整板繞線與各時脈域](../results/ps_board_033_sid1_reset_ssb_routed_001/REPORT.md)

- [packetizer sticky fault 的首級與本地同步級](../results/ps_board_033_routed_packetizer_fault_bound_001/REPORT.md)

- [watchdog bit 5 邊緣與 PFS RF 本地 reset](../results/ps_board_033_routed_watchdog_bit5_pfs_001/REPORT.md)

- [同一 SSB TLAST 與 940 個 ADC 終點的三版對照](../results/ps_board_033_tlast_routed_scope_001/REPORT.md)

- [替代 RXR 的原 XSim trace 與兩格獨立驗收](../results/ps_generated_joint_xsim_022_report_review_001/REPORT.md)

- [SSB lane skew 的同拍行為與 OOC 時序](../results/ps_board_033_tlast_ssb_skew_ooc_001/REPORT.md)

- [14 個代表端點的 SSB、FFT、RXR 分段與實際雙 lane 同源接線](../results/ps_board_033_tlast_segments_001/REPORT.md)

- [FFT 同拍 association fault 的八份原生來源、四態行為與 OOC 時序](../results/ps_board_033_fft_fault28_ooc_003/REPORT.md)

- [在 940 個正式 routed 終點辨識到 932 個替代 SSB 起點](../results/ps_board_033_tlast_alternatives_001/REPORT.md)

- [SSB 共用 fault 段及兩個獨立 OFDM 違例](../results/ps_board_033_fft_shared_alternatives_001/REPORT.md)

- [單 LUT 的 FFT 快路徑、四態 XSim 與其他起點取捨](../results/ps_board_033_fft_fault28_lut_ooc_001/REPORT.md)

- [FFT 原生子 DCP 與八份編譯來源](../results/ps_board_033_fft_fault28_native_001/REPORT.md)

- [單一 FFT 上板級 opt：指定路徑修好，ADC 違例增加 201](../results/ps_board_033_fft_fault28_board_opt_001/REPORT.md)

- [所選 RXR／SSB 的兩格數位 FCG1、FFT、MAC 聯測](../results/ps_generated_joint_xsim_023/REPORT.md)

- [已繞線 SID1／SSB 基準、FFT 候選決策與兩格數位驗收](RX_SID1_SSB_BOARD_TIMING.md)

- [OFDM window 與兩個獨立 counter 的 940 點同版對照](../results/ps_board_033_fft_window_scope_review_001/REPORT.md)

- [FFT 同拍雙輸入分類、期限替換與 OOC 各路徑](../results/ps_board_033_fft_window_ooc_001/REPORT.md)

- [雙輸入 FFT 原生子 DCP 與實際編譯來源](../results/ps_board_033_fft_window_native_001/QA.json)

- [保存的兩格資料在三版 FFT 邊界及 64 位元計數到頂案例](../results/ps_board_033_fft_archived_grid_001/REPORT.md)

- [雙輸入 FFT 固定整板 opt 的 117 份實際連結與各時脈](../results/ps_board_033_fft_window_board_opt_001/QA.json)

- [三版 FFT 同 940 端點、邏輯、連線與扇出](../results/ps_board_033_fft_window_board_review_001/REPORT.md)

- [聯合 XSim 第一次庫名稱核對，未進入模擬](../results/ps_generated_joint_xsim_024/RECEIPT.json)

- [雙輸入 FFT 同條件 placement、固定 940 點與 64 個 RFDC 端點](../results/ps_board_033_fft_window_placed_001/REPORT.md)

- [RFDC 固定 64 點的 DSP 位置與第一段資料連線](../results/ps_board_033_fft_window_rfdc_placed_001/REPORT.md)

- [雙輸入 FFT 整板實際繞線與各時脈／接點](../results/ps_board_033_fft_window_routed_001/REPORT.md)

- [同一批 940 點在 opt、placed、routed 的雙版核對](../results/ps_board_033_fft_window_transition_001/REPORT.md)

- [實際繞線後 64 個 RFDC 端點、DSP 位置及資料延遲](../results/ps_board_033_fft_window_rfdc_routed_001/REPORT.md)

- [同一批 ADC→DAC、OFDM 起迄腳在六份整板網表的比較](../results/ps_board_033_fft_window_cross_001/REPORT.md)

- [原生 ADC combiner、DAC controlled buffer 及 FIFO 寫入接線](../results/ps_board_033_fft_window_cross_boundary_003/REPORT.md)

- [原生 RX combiner 與 controlled buffer 的滿載、TLAST 與重置](../results/ps_board_033_rx_buffer_native_review_001/REPORT.md)

- [固定整板原生 FFT 八份 RTL 的 FCG1／FFT／RXR／SSB／TX／MAC 兩格數位聯測](../results/ps_generated_joint_xsim_025/REPORT.md)

- [兩份 routed DCP 的 combiner／FIFO 寫入閘全部負載與 256 個共用違例終點](../results/ps_board_033_rx_buffer_placement_scope_001/REPORT.md)

- [單顆 combiner LUT 與原位置重繞的整板比較](../results/ps_board_033_rx_valid_local_review_001/REPORT.md)

- [固定 256 個 BRAM 腳的 decoder 5／0 起點切換](../results/ps_board_033_rx_valid_source_change_001/REPORT.md)

- [三份衍生 routed DCP 的 42 筆 decoder／BRAM 與本地 reset／寫入允許固定 min／max 路徑](../results/ps_board_033_rx_valid_fixed_pins_001/REPORT.md)

- [本地寫入允許 hold 修正與整板 43 個時序組別](../results/ps_board_033_rx_wr_en_hold_001/REPORT.md)

- [64 個 BRAM site 的 512 條兩來源路徑](../results/ps_board_033_rx_bram_suffix_001/REPORT.md)

- [八份原生 FFT RTL 聯測輸出的 Host CRC 與 JPEG](../results/ps_generated_joint_xsim_025_decode_001/REPORT.md)

- [兩格原生 FFT 聯測各 580 個 DMRS 與同批 JPEG](../results/ps_generated_joint_xsim_025_cfr_001/REPORT.md)

- [Vivado 4-265 與扇出 66 的實際負載清單](../results/ps_board_033_rx_we_fanout_001/physical/stderr)

- [32／34 寫入允許分流的單一未繞通實體連線](../results/ps_board_033_rx_we_fanout_002/physical/stdout)

- [30／36 分流 ECO 已完成繞線，Tcl 收尾報告中斷](../results/ps_board_033_rx_we_fanout_003/RECEIPT.json)

- [30／36 分流的繞線 DCP 唯讀回查與 66 負載真值核對](../results/ps_board_033_rx_we_fanout_readback_001/REPORT.md)

- [兩版 512 條 BRAM 路徑與 43 組整板時序比較](../results/ps_board_033_rx_we_partition_review_001/REPORT.md)

- [兩版衍生 DCP 的相同 RX／PS reset 與 watchdog 固定腳](../results/ps_board_033_rx_udp_fixed_001/REPORT.md)

- [BRAM 分流限定 34 腳繞線與整板驗收](../results/ps_board_033_rx_we_pin_route_001/REPORT.md)

- [三版 BRAM 路徑比較工具的相對路徑啟動失敗](../results/ps_board_033_rx_we_route_contrast_001/RECEIPT.json)

- [三版 512 條 BRAM 同腳配對、逐段延遲與 reset 欄位核對](../results/ps_board_033_rx_we_route_contrast_002/REPORT.md)

- [三份已繞線設計的 24 條 decoder／combiner 固定 setup 與 hold](../results/ps_board_033_rx_combiner_branch_001/REPORT.md)

- [只重繞 RX reset 單負載線的 235 個 setup、DAC hold 與全板對照](../results/ps_board_033_rx_merge_route_001/REPORT.md)

- [RX reset 單腳延遲範圍同時通過 UDP setup 與 DAC hold](../results/ps_board_033_rx_merge_bounds_001/REPORT.md)

- [PS reset 固定路徑重現 171 筆，首次腳位鎖定在繞線前中止](../results/ps_board_033_ps_merge_branch_001/REPORT.md)

- [PS reset 單負載繞線後 UDP 同域零 setup 違例，整板 352／0](../results/ps_board_033_ps_merge_branch_002/REPORT.md)

- [Watchdog bits 5、6 映射及兩個 RF CLR 的 recovery 與 removal](../results/ps_board_033_watchdog_windows_001/REPORT.md)

- [四版 43 個時序組別完整身分與固定 RFDC 延遲分解](../results/ps_board_033_routed_targets_001/REPORT.md)

- [同版 watchdog bits 6、5 的限定 recovery 對整板影響](../results/ps_board_033_watchdog_recovery_scope_001/REPORT.md)

- [UDP 位址與 gateway 全部 64 個整板違例及 256 個固定檢查](../results/ps_board_033_udp_address_cdc_002/REPORT.md)

- [UDP 設定跨域生效、ARP 下一跳與六個 XGMII 封包](../results/ps_board_033_udp_address_packets_002/REPORT.md)

- [UDP 兩個設定字的全部 64 個位元偏斜與原時序檢查](../results/ps_board_033_udp_word_skew_002/REPORT.md)

- [RFDC 至 DSP 單腳重繞後的 347／0 整板時序](../results/ps_board_033_rfdc_agc_branch_002/REPORT.md)
- [AGC 的 16 個成對裕量、逐筆 CDC 與四份 XDC](../results/ps_board_033_rfdc_agc_comparison_002/REPORT.md)

- [UDP gateway 更新與已在途 ARP 的 5 個封包案例](../results/ps_board_033_udp_arp_overlap_001/REPORT.md)

- [DSP P[22] 固定路徑與 1 至 215 ps 單腳重繞的整板結果](../results/ps_board_033_agc_output_002/REPORT.md)

- [UDP 位址候選在 AXI 背壓、逐 byte 更新及 warm reset 的順序](../results/ps_board_033_udp_word_axi_001/REPORT.md)
- [UDP 整字候選在 ARP 發布邊緣前後的六個封包案例](../results/ps_board_033_udp_coherent_packets_001/REPORT.md)

- [含 GT 的 UDP 子 DCP 與兩個 32 位元握手網表](../results/ps_board_033_udp_coherent_ooc_002/REPORT.md)

- [UDP 模式 0／1 的 64 筆寫入、68 筆讀回與原始模擬](../results/ps_board_033_udp_legacy_modes_review_001/REPORT.md)
- [較早 SID1 快照的 UDP 連結](../results/ps_board_033_udp_coherent_opt_001/REPORT.md) · [補齊其 pre-place 約束](../results/ps_board_033_udp_coherent_opt_scope_001/REPORT.md)
- [347／0 對應的雙輸入 FFT 頂層、117 個子 DCP 與 UDP 佈局前 STA](../results/ps_board_033_udp_coherent_opt_002/REPORT.md)
- [同版兩格聯測首次編譯與受限環境啟動記錄](../results/ps_generated_joint_xsim_026/RECEIPT.json)
- [BRAM 原有 66 個負載與預設增量門檻](../results/ps_board_033_udp_coherent_reuse_001/physical/stdout) · [明確指定 347／0 參考的 Vivado 匹配表](../results/ps_board_033_udp_coherent_reuse_002/work/REUSE.rpt)
- [完整繞線 347→191、hold／pulse 0 與實際 UDP bus skew](../results/ps_board_033_udp_coherent_impl_001/REPORT.md) · [43 個時脈組](../results/ps_board_033_udp_coherent_impl_001/ROUTED_GROUPS.json)

BD 重試已保存 FIFO 命名、RX 階層重複 endpoint、返回根階層及 Tcl 語法的實際失敗；成功版 _005 的圖拓撲與 HWH 一致。_023 子跑仍見舊 ILA XDC 對未實例化 debug module 的警告，_022 既存同款。route_023 之 PASS 是完整報表已產出；正式 timing FAIL。

### 2026-11-20 原生 UDP 同批解碼、RF CLR 與整板資料路徑

[本輪審查索引](RX_BOARD_TIMING_REVIEW.md) · [027 兩格聯測](../results/ps_generated_joint_xsim_027/RECEIPT.json) · [同批 CRC／JPEG](../results/ps_generated_joint_xsim_027_decode_001/REPORT.md) · [完整 CDC 與約束差異](../results/ps_board_033_191_acceptance_001/QA.json) · [30 個 RF 來源](../results/ps_board_033_191_rf_model_001/QA.json) · [8 項暫時 recovery 範圍](../results/ps_board_033_191_rf_scope_001/QA.json) · [兩版固定實體對](../results/ps_board_033_191_fixed_physical_001/QA.json) · [DAC post-place 分流](../results/ps_board_033_191_dac_postplace_001/QA.json) · [AGC 聯合重繞](../results/ps_board_033_191_agc_three_001/QA.json)

[184 個實際端點](../results/ps_board_033_191_agc_three_001_census_001/QA.json) · [DAC 分流退步所在群組](../results/ps_board_033_route_comparison_001/udp_dac/GROUPS.tsv) · [格首候選的 16 案與獨立網表](../results/ps_board_033_grid_head_001/QA.json)

[RF 重新連結與正式整板](../results/ps_board_033_rf_terminal_clean_001/QA.json) · [189 端點與物理停止路徑](../results/ps_board_033_rf_terminal_clean_001_census_001/QA.json) · [實際 owner epoch 與部分格／已發布格](../results/ps_board_033_rf_epoch_002/QA.json) · [SDF 停止路徑與脈寬](../results/ps_board_033_rf_terminal_sdf_001/QA.json) · [例外重排與既有優先關係](../results/ps_board_033_rf_constraint_review_001/QA.json) · [1036 腳 TX 原生候選](../results/ps_board_033_grid_native_review_001/QA.json)

[同版 RF／AGC 182／0／0](../results/ps_board_033_rf_agc_joint_001/QA.json) · [可攜審查包與 SHA](../results/ps_board_033_routed_review_pack_001/QA.json) · [只替換 TX 子 DCP 的後續整板方案](../results/rx_time_tx_bram_preparation_001/BOARD_033_GRID_OWNER_BOARD_001/PLAN.json)

### 2026-11-20 TX 格首整板與 ADC fault 的獨立 reset

[117 個子 DCP、83 個正式負端點](../results/ps_board_033_grid_owner_board_001/QA.json) · [83 個端點與 108 腳配對](../results/ps_board_033_grid_route_review_001/QA.json) · [原 027 兩格真實 TX owner 對照](../results/ps_board_033_grid_owner_trace_001/QA.json) · [格首與 RF 停鐘 epoch](../results/ps_board_033_grid_rf_epoch_001/QA.json) · [ADC／UDP 獨立 reset](../results/ps_board_033_packet_fault_reset_split_001/QA.json)

[選用 83 版的 AGC 三網 PIP、六個 A[13] 端點](../results/ps_board_033_grid_agc_compare_001/QA.json) · [ADC fault 首級 4.069 ns 的獨立試套](../results/ps_board_033_packet_fault_model_001/QA.json) · [最終審查包](../results/ps_board_033_routed_review_pack_002/HELIX_BOARD_TIMING_REVIEW.zip)

### 2026-11-20 原生 ARM 整板與 ADC 資料路徑

[32 案 ARM／reset 對照](../results/ps_board_083_arm_fields_003/QA.json) · [ARM、END、snapshot 與同批 027](../results/ps_board_083_arm_trace_002/QA.json) · [原生 TX 子 DCP 108 腳](../results/ps_board_083_arm_native_001/QA.json)

[四個 RX 負載 71／0／0](../results/ps_board_083_rx_branches_001/QA.json) · [兩個 AGC 負載 80／0／0](../results/ps_board_083_agc_a13_002/QA.json) · [合併版 68／0／0 全部端點](../results/ps_board_083_joint_review_001/QA.json) · [ARM 版 237／0／0 與擁塞網路](../results/ps_board_083_arm_board_review_001/QA.json)

[stream manager 兩來源到真實 FIFO reset](../results/ps_board_083_stream_reset_002/QA.json) · [AGC 的 OOC routed DSP 捕捉覆蓋](../results/ps_board_083_agc_dsp_routed_001/QA.json) · [最新選版與審查包](../results/ps_board_083_timing_decision_001/QA.json)

### 2026-11-20 序號上限與停鐘後新描述器

[原生三版完整繞線、110 份展開時脈與審查包](../results/ps_board_068_sequence_decision_001/QA.json) · [END／首字同拍的三個 mounted 案例](../results/ps_board_068_end_phase_003/QA.json) · [原 stream manager 的格身分反例](../results/ps_board_068_stream_descriptor_002/QA.json) · [修正後合成網表十二案](../results/ps_board_068_stream_mapped_001/QA.json) · [027 兩格實寫、讀回及 SHA](../results/ps_board_068_stream_grid_002/QA.json) · [獨立 117 子件整板 opt](../results/ps_board_068_stream_opt_001/QA.json)

### 2026-11-20 TX 交易與 stream manager 本地解除

[四個 routed 版本、逐腳差異與可攜審查包](../results/ps_board_068_transaction_portfolio_001/README.md) · [TX 其他 11 個來源的時序](../results/ps_board_164_profile_cone_002/QA.json) · [本地 guard 的 16 個再次 reset 案](../results/ps_board_068_stream_guard_retrigger_002/QA.json) · [五個實際 CLR 與 16,384 組映射核對](../results/ps_board_068_stream_guard_routed_proof_001/QA.json)

### 2026-11-21 TX 寫入、311 停鐘與同源 BRAM 支路

[局部聯合驗收與封存包](../results/ps_board_068_bank_joint_review_001/QA.json) · [兩格逐字、舊 epoch 與真實 TX FIFO／bank](../results/ps_board_068_bank_joint_boundary_005/QA.json) · [滿載退休與 END／故障同拍](../results/ps_board_068_bank_joint_coincidence_001/QA.json) · [12 個來源與 121 個 routed BRAM 腳](../results/ps_board_068_bank_joint_pair_001/QA.json) · [同腳分支](../results/ps_board_068_bank_joint_branch_001/QA.json)

### 2026-11-21 RXR 回覆暫存器與 PFS 停止繞線

[Quiet 整板 107](../results/ps_board_012_76_rxr_quiet_start_compare_routed_001/QA.json) · [本版延遲的 12 案復鐘取消](../results/ps_board_012_76_rxr_quiet_start_compare_routed_cancel_phase_001/QA.json) · [回覆暫存器七案](../results/ps_board_012_107_rxr_reply_bank_draft_xsim_001/QA.json) · [原生 max/min](../results/ps_board_012_107_rxr_reply_bank_draft_nominal_001/QA.json) · [同批 027 掛載](../results/ps_board_012_107_rxr_reply_bank_draft_mount_001/QA.json)

[PFS 正式 routed 37](../results/ps_board_012_38_pfs_udp_terminal_routed_001/QA.json) · [37 個違例逐腳分群](../results/ps_board_012_38_pfs_udp_terminal_routed_001/REMAINING.json) · [雙角 SDF 與保留來源](../results/ps_board_012_38_pfs_udp_terminal_routed_001/APERTURE_DELTA.json) · [兩個 PRE 與 64 個 AGC 腳](../results/ps_board_012_38_pfs_udp_terminal_routed_followup_001/QA.json)

[回覆暫存器 117 子件整板 post-opt 補驗](../results/ps_board_012_107_rxr_reply_bank_draft_board_opt_readback_001/QA.json) · [原 Vivado 執行及彙整失敗收據](../results/ps_board_012_107_rxr_reply_bank_draft_board_opt_001/RECEIPT.json)

[兩個 PFS PRE 完整扇入與 400 邊緣](../results/ps_board_012_37_pfs_surviving_pre_census_001/QA.json) · [只限縮 CTRL 兩條下降邊緣](../results/ps_board_012_37_pfs_surviving_pre_scope_trial_001/QA.json) · [PRE-only 20 案 XSim](../results/ps_board_012_37_pfs_surviving_pre_xsim_001/QA.json) · [原生補驗](../results/ps_board_012_37_pfs_surviving_pre_native_readback_001/QA.json) · [同批 027 真實交易](../results/ps_board_012_37_pfs_surviving_pre_session_001/QA.json)

[PFS PRE-only 整板啟動 8 ns 邊界](../results/ps_board_012_37_pfs_surviving_pre_board_opt_001/RECEIPT.json) · [AGC 兩版各 30 筆同路徑配對](../results/ps_board_012_37_agc_branch_pair_003/QA.json)

[RXR 68 個回覆 CE、68 個 D 及同 donor placed 驗收](../results/ps_board_012_107_rxr_reply_bank_draft_placed_001/QA.json)

[RXR routed 46](../results/ps_board_012_107_rxr_reply_bank_draft_routed_001/QA.json) · [剩餘 11 個新增端點分群](../results/ps_board_012_107_rxr_reply_bank_draft_routed_001/REMAINING.json) · [本版 12 案復鐘取消](../results/ps_board_012_107_rxr_reply_bank_draft_cancel_phase_001/QA.json) · [AGC A1 donor 與候選實體接腳](../results/ps_board_012_37_agc_a1_reference_restore_001/RECEIPT.json)

## 2026-11-24 ISAC 整板 timing：mailbox 順序、約束審查、HPM1 修正與 RTL 重建

以下皆無板卡存取、無新 RF、無 bitstream／BOOT。DCP 與 XSim 結果不代表實板資格。

### mailbox 本地 veto 與在途 grant 的順序

- `PASS_MAILBOX_LOCAL_VETO_ORDER_WITH_PFS_VALID`：mailbox_pfs_hold_001 的 campaign001／bounded001 各 816 案，本地 veto 後沒有 RAM 寫入或發布。[總收據](../results/ps_board_113_integrated_mailbox_pfs_hold_001/RECEIPT.json) · [campaign001](../results/ps_board_113_integrated_mailbox_pfs_hold_001/campaign001/QA.json) · [bounded001](../results/ps_board_113_integrated_mailbox_pfs_hold_001/bounded001/QA.json)
- `PASS_MAILBOX_LOCAL_VETO_ORDER_WITH_PFS_VALID`：regress_init0_001，HPM1 RTL 修改後重跑 816 案，RESULTS.tsv 與 campaign001 雜湊相同。[QA](../results/ps_board_113_integrated_mailbox_pfs_hold_001/regress_init0_001/QA.json)
- `PASS_MAILBOX_LOCAL_VETO_ORDER_WITH_PFS_VALID`：rebuild004_001，以 rtl_rebuild_004 實測的首級與 veto 飛行重跑 816 案全部通過。[QA](../results/ps_board_113_integrated_mailbox_pfs_hold_001/rebuild004_001/QA.json) · 說明：[MAILBOX_PFS_HOLD_ORDER_001.md](MAILBOX_PFS_HOLD_ORDER_001.md)

### 約束離線審查

- `MEASURED_REOPENED_TX_FIRST_HOP_FIXED_COHORTS`：tx_pair_readback_review_001，修正 Codex parser 命名空間後重審已存輸出，固定表與 CDC 端點相對 20656f34 沒有增減。[收據](../results/ps_board_113_integrated_tx_pair_readback_review_001/RECEIPT.json)
- `DRAFTED_FROM_SAVED_TEXT_NOT_APPLIED`：constraint_offline_review_001，26 筆違例逐筆分類並產出 A–E 段約束草案。[收據](../results/ps_board_113_integrated_constraint_offline_review_001/RECEIPT.json) · 說明：[CONSTRAINT_OFFLINE_REVIEW_001.md](CONSTRAINT_OFFLINE_REVIEW_001.md)

### HPM1 startup_armed 同步器

- `PASS_HPM1_INIT0_SRC_REGRESSION`：ps_hpm1_init0_regression_001，五案啟動與三頁 CSR／PFS 回歸逐行等於封存版。[收據](../results/ps_hpm1_init0_regression_001/RECEIPT.json)
- `PASS_SAME_HSC_HFS_HMS_FULL_SDK_TX_GUARDED_CONTEXT_RX_COEXISTENCE_MODEL`：ps_hpm1_init0_combined_001，ps_context_combined_tb 通過，只有兩個絕對週期隨 actor 啟動時間不同。[收據](../results/ps_hpm1_init0_combined_001/RECEIPT.json) · [比對註記](../results/ps_hpm1_init0_combined_001/COMPARISON_NOTE.json) · 說明：[HPM1_STARTUP_FIX_001.md](HPM1_STARTUP_FIX_001.md)

### ECO 換模組（全部 FAILED，僅保留為紀錄，不作參考）

說明與逐腳證據：[CDC_RESET_CLOSURE_ATTEMPTS_001.md](CDC_RESET_CLOSURE_ATTEMPTS_001.md)；參考版 SHA 每次前後相同。

- `FAILED` cdc_reset_closure_001：只換 bridge，IP 綜合跨邊界最佳化使介面缺 302 埠。[收據](../results/ps_board_113_integrated_cdc_reset_closure_001/RECEIPT.json)
- `FAILED` cdc_reset_closure_002：換整個 HPM1 IP，placer 插入的 3 個 BUFG 埠對不上。[收據](../results/ps_board_113_integrated_cdc_reset_closure_002/RECEIPT.json)
- `FAILED` cdc_reset_closure_003：腳本沿用 read_checkpoint 前的 Tcl 物件，Vivado segfault。[收據](../results/ps_board_113_integrated_cdc_reset_closure_003/RECEIPT.json)
- `FAILED` cdc_reset_closure_004：364 個負載跨子階層，connect_net 失敗。[收據](../results/ps_board_113_integrated_cdc_reset_closure_004/RECEIPT.json)
- `FAILED` cdc_reset_closure_005：15 個被 opt 拆掉的邊界輸入空接，保護檢查停止。[收據](../results/ps_board_113_integrated_cdc_reset_closure_005/RECEIPT.json)
- `FAILED` cdc_reset_closure_006：局部 place 時時脈放置器無法移動 LDPC BUFG。[收據](../results/ps_board_113_integrated_cdc_reset_closure_006/RECEIPT.json)
- `FAILED` cdc_reset_closure_007：參考 WNS −2.966 低於 incremental 門檻退回完整 place，手動停止。[收據](../results/ps_board_113_integrated_cdc_reset_closure_007/RECEIPT.json)
- `FAILED` cdc_reset_closure_008：`-force_incr` 後 incremental route 在 hold detour 處 segfault，依規則停止。[收據](../results/ps_board_113_integrated_cdc_reset_closure_008/RECEIPT.json)
- 證據 cdc_reset_closure_evidence_001：唯讀探查 20656f34 的 15 腳與 BUFG 埠來源，附 SHA256SUMS。[目錄](../results/ps_board_113_integrated_cdc_reset_closure_evidence_001/SHA256SUMS)

### 從 RTL 完整重建

> 註（2026-11-25）：「從 RTL 完整重建」實際上只重新綜合了 HPM1 子 DCP；其餘 116 個子 DCP 沿用 Codex 的既有產物（link／opt／BRAM match 照原流程重做），見 SUBDCP_PROVENANCE_001.md。

- `FAILED` rtl_rebuild_001：non-project 綜合的對照件 575 FF，與 Codex IP run 573 FF 不符，等效檢查停止。[收據](../results/ps_board_113_integrated_rtl_rebuild_001/RECEIPT.json)
- `FAILED` rtl_rebuild_002：place 前的失敗路徑統計超過我設的 1,000 條上限（腳本問題）。[收據](../results/ps_board_113_integrated_rtl_rebuild_002/RECEIPT.json)
- `FAILED` rtl_rebuild_003：參考版已帶入 ADC valid 固定繞線，Codex preserve 的前提檢查不成立。[收據](../results/ps_board_113_integrated_rtl_rebuild_003/RECEIPT.json)
- **現行參考版本（2026-11-24 升格）**；收據狀態 `FAILED`（implementation 完成）rtl_rebuild_004：final.dcp WNS +0.001 ns、setup／hold／recovery 違例 0；impl 步驟最後在 veto.tcl 的 `-unconstrained` 失敗，第 3 次後停止。final.dcp 為候選、尚未升格。[收據](../results/ps_board_113_integrated_rtl_rebuild_004/RECEIPT.json)
- `FAILED` rtl_rebuild_004_review_001：漏複製 sid1_setup.tcl，probe 未開 DCP。[收據](../results/ps_board_113_integrated_rtl_rebuild_004_review_001/RECEIPT.json)
- `COMPLETED_REVIEW_MEASUREMENTS` rtl_rebuild_004_review_002：final.dcp 只讀；probe 27／27 指令 OK，veto 兩角、核對與 guards readback 完成，固定表與 692 列身分和 20656f34 相同。[收據](../results/ps_board_113_integrated_rtl_rebuild_004_review_002/RECEIPT.json) · [審查](../results/ps_board_113_integrated_rtl_rebuild_004_review_002/REVIEW.json) · 說明：[RX_BOARD_TIMING_REVIEW.md](RX_BOARD_TIMING_REVIEW.md)
- `COMPLETED_WEA_AND_WAIVER_REVIEW` rtl_rebuild_004_wea_waiver_001：final.dcp 只讀；28 個 WEA 是超出寫入寬度的未用 byte-enable、與 ENARDEN 同一 LUT 受 veto 控制；CDC-7 waiver 只豁免目標端點，沒有新增 Critical。[收據](../results/ps_board_113_integrated_rtl_rebuild_004_wea_waiver_001/RECEIPT.json)
- `COMPLETED_CDC_CRITICAL_REVIEW_DCP` rtl_rebuild_004_cdc_review_001：final.dcp 只讀；套 CDC-7＋18 筆 waiver 後 Waived 19 筆，Critical 剩 3 筆 CDC-10（第 7 列兩起點觸發錐，以及第 2、3 列在 CDC-12 waive 後改報）；第 15 列 recovery +2.467 ns；第 16／19／20 列 LUT 單調、來源 sticky。[收據](../results/ps_board_113_integrated_rtl_rebuild_004_cdc_review_001/RECEIPT.json) · 說明：[CDC_CRITICAL_REVIEW_001.md](CDC_CRITICAL_REVIEW_001.md)
- `COMPLETED_REFERENCE_FREEZE_CHECK` rtl_rebuild_004_freeze_check_001：final.dcp 只讀；套 21 筆 waiver 後 Critical 只剩第 7 列；第 2／3 列推理核對成立；MTBF 1,676 個同步器（1,177 個 UNDEFINED）；methodology TIMING-7（rx／tx GT 時脈無共同節點）；check_timing 8 個 constant-clock PRE；自家例外全部命中。[收據](../results/ps_board_113_integrated_rtl_rebuild_004_freeze_check_001/RECEIPT.json) · 說明：[CDC_CRITICAL_REVIEW_001.md](CDC_CRITICAL_REVIEW_001.md)、[REFERENCE_FREEZE_5f290515.md](REFERENCE_FREEZE_5f290515.md)
- 溯源 rtl_rebuild_004_provenance_002：117 個子 DCP 逐件比對產生者與原始碼 git 追蹤；67 Xilinx IP、21 個自家子件原始碼全在 git、26 個部分原始碼只在 results/、3 個無 IP run 腳本。`_provenance_001` 為第一次執行（只搜尋 HELIX.runs），保留。[結果](../results/ps_board_113_integrated_rtl_rebuild_004_provenance_002/PROVENANCE.json) · 說明：[SUBDCP_PROVENANCE_001.md](SUBDCP_PROVENANCE_001.md)

- 原始碼納入 board/：29 個自家子件建置 final.dcp 時讀入的原始碼、BD、144 個 xci、XDC 與 TOP，共 750 個檔（MANIFEST 765 列，其中 422 列和 git 既有檔內容相同）；13 個和 src/ 同名但內容不同的檔，逐檔判斷見 SOURCE_IMPORT_001。[說明](SOURCE_IMPORT_001.md) · [清單](../board/MANIFEST.tsv)
- `FAILED` board_equiv_001／rx_blocks_helix_fcg1_0（第 1 次、attempt_001、attempt_002）：舊版工具截斷 IP run 腳本，造成 `missing close-brace`；連續 3 次後停止。[第 1 次收據](../results/ps_board_113_integrated_board_equiv_001/rx_blocks_helix_fcg1_0/RESULT.json)
- `FAILED` board_equiv_001／rx_blocks_helix_fcg1_0／attempt_003（修正版工具第 1 次）：synth_design 找不到 `design_1_helix_fcg1_0_0`，因為 IP wrapper 是 HELIX.gen 的生成檔、不在 board/。29 個子件共需要 643 個生成檔（440.6 MB，其中 390.2 MB 和 Vivado 安裝目錄逐 byte 相同）；屬計畫外情況，已停止，等使用者決定。[收據](../results/ps_board_113_integrated_board_equiv_001/rx_blocks_helix_fcg1_0/attempt_003/RESULT.json)
- `EQUIVALENT` board_equiv_001／rx_blocks_helix_fcg1_0／attempt_004：生成產物採 A 之後，utilization、439 cell、1,121 net、funcsim 4,852 行都相同。[收據](../results/ps_board_113_integrated_board_equiv_001/rx_blocks_helix_fcg1_0/attempt_004/RESULT.json)
- `FAILED` board_equiv_001／helix_pfs1_0／attempt_001：native.tcl source 的 rf_owner_cone.tcl、truth.tcl 沒有收進 board/；補檔後 attempt_002 EQUIVALENT。[收據](../results/ps_board_113_integrated_board_equiv_001/helix_pfs1_0/attempt_001/RESULT.json)
- `STOPPED` board_equiv_001 全部子件：13 EQUIVALENT、3 MISMATCH（AGC、OFDM_demod、SSB_TOP），13 個沒有執行。3 個 MISMATCH 都只有 funcsim 的加密 IP 密文不同；加密區塊以外的網表逐行相同，加密區塊的檔頭與長度也相同，utilization／cell／net 全部相同。依停止規則停下，等使用者決定。[摘要](../results/ps_board_113_integrated_board_equiv_001/SUMMARY.json) · [說明](SOURCE_IMPORT_001.md)
- `EQUIVALENT` board_equiv_001 recompare_001（AGC、OFDM_demod、SSB_TOP，另以 fcg1 先試跑）：只重做比對、不重新綜合，加入 leaf pin 連線比對；23,675／260,343／656,121 個 pin 的連線相同，加密區塊以外的 funcsim 逐行相同，加密結構相同。加密 IP 內部的 net 可以查詢。[AGC](../results/ps_board_113_integrated_board_equiv_001/rx_blocks_automatic_gain_contr_0/attempt_001/recompare_001/RESULT.json) · [OFDM](../results/ps_board_113_integrated_board_equiv_001/rx_blocks_OFDM_demod_TOP_v3_wr_0/attempt_001/recompare_001/RESULT.json) · [SSB](../results/ps_board_113_integrated_board_equiv_001/rx_blocks_SSB_TOP_v3_write_tag_0/attempt_001/recompare_001/RESULT.json)
- `STOPPED` board_equiv_001 剩下的 13 個（最多同時 2 個）：9 個 EQUIVALENT；helix_tx_native_lifetime_0 MISMATCH，只有名稱不同，原因是參考子 DCP 來自 IP cache（fft 網表的 cache 副本，cache-ID df2b6314a5baa8c2）；helix_tx_owner_0 FAILED，缺子 IP converter 的 DCP（子件之間的相依）；2 個沒有執行。29 個中共 25 個 EQUIVALENT。[摘要](../results/ps_board_113_integrated_board_equiv_001/SUMMARY.json) · [說明](SOURCE_IMPORT_001.md)
- `COMPLETED` board_equiv_001 全部 29 個子件：28 EQUIVALENT＋1 ACCEPTED_EQUIVALENT（tx_native_lifetime，使用者接受，紀錄在 ACCEPTANCE_001.json）。tx_owner 依相依順序，使用只靠 board/ 重跑的 converter DCP；udp_stack 補進漏收的 overlay 兩檔後通過。[摘要](../results/ps_board_113_integrated_board_equiv_001/SUMMARY.json)
- `FAILED` rtl_rebuild_004_dcp_survey_001：final.dcp 唯讀，SHA 前後相同。a03（rx↔tx 逐條時序清單）與 b02（658 條例外逐條求值）因工具錯誤失敗（屬性回傳空字串時 if 判斷出錯，已修正、未重跑）；其他步驟完成：rx↔tx 跨越都有同步，沒有 Unsafe 或 Critical；大範圍例外對回各 DSP IP 自帶的 vt_single_sync false path 與 XPM handshake；MTS 沒有啟用，pl_clk_122m88 上沒有任何暫存器。[收據](../results/ps_board_113_integrated_rtl_rebuild_004_dcp_survey_001/RECEIPT.json) · [說明](DCP_SURVEY_001.md)
- 重建 A 的 F2 整合（2026-11-25）：`rebuild_a_overlay.py --add-f2` 把 6 個 F2 檔加入 `board/rebuild_a/`（OVERLAY.tsv 共 9 項，含 W-a 3 項），orig/ 基準與 MANIFEST、rtl/ 與 SHA256SUMS 都核對相符。[覆蓋層](../board/rebuild_a/OVERLAY.tsv)
- `FAILED` rebuild_a_children_001：工具錯誤（`--root` 是相對路徑，Vivado 的 cwd 在鏡像樹裡，找不到 replay.tcl）。[收據](../results/ps_board_113_integrated_rebuild_a_children_001/RECEIPT.json)
- `FAILED` rebuild_a_children_002：PFS1 的 native.tcl 已完整跑完（`PASS_NATIVE_UDP_TERMINAL_AND_LOCAL_RELEASE`，舊網表斷言都沒有觸發），但 dump 的工作目錄和 run_step 的步驟目錄同名而衝突（工具錯誤）。[收據](../results/ps_board_113_integrated_rebuild_a_children_002/RECEIPT.json)
- `PASS_REBUILD_A_CHILDREN` rebuild_a_children_003：PFS1（W-a＋F2）2,941 FF、HPM1（F2）594 FF，等於預期值（+72／+19）；PFS1 的 native.tcl 完整跑完，斷言與 UDP 本地時序檢查都通過；兩個子件的 funcsim 網表已輸出。[收據](../results/ps_board_113_integrated_rebuild_a_children_003/RECEIPT.json)
- `FAILED` rebuild_a_regress_001：工具錯誤（擷取案例輸出時連 xsim.log 一起讀，每行重複一次）；所有步驟 rc 0。[收據](../results/ps_board_113_integrated_rebuild_a_regress_001/RECEIPT.json)
- `PASS_REBUILD_A_REGRESSIONS` rebuild_a_regress_002：沿用韌體對話移植到 shared_s02 的測試平台，換成正式覆蓋層的檔案（和交付檔逐 byte 相同；Q2 複本由覆蓋層產生，和韌體對話的 Q2 複本逐 byte 相同）重跑 startup、raw lifetime、arm_drop、udp terminal（含 FPD ATB fence 案例）、HPM1 startup5／three_page、arm_drop，7 項的案例輸出都和韌體對話的 F2 結果逐行相同。另加一項參考用的 udp terminal（換成 W-a wrapper）：case 11 只打 100 個 monitor 週期、預期 96 週期的 watchdog 逾時會觸發，W-a 之下不會逾時，所以 Fatal。這是 W-a 本來就會造成的結果，不是缺陷，該 TB 寫死了 96 週期的假設。[收據](../results/ps_board_113_integrated_rebuild_a_regress_002/RECEIPT.json)
- `FAILED` rebuild_a_netcheck_001：RTL 版跑完；網表版因 funcsim 路徑是相對路徑而找不到檔（工具錯誤）。另修正 W-a 週期換算：TB 的半週期 4000.04 ps 在 1 ps 解析度下取整為 4000 ps，所以模擬裡的週期是 8.000 ns。[收據](../results/ps_board_113_integrated_rebuild_a_netcheck_001/RECEIPT.json)
- `FAILED` rebuild_a_netcheck_002：RTL 與網表的 W-a 逾時時間只差 0.1 ns（12,500,003.8 個週期，在範圍內）。但網表版出現 X 讀值、HPM1 沒有回 ARREADY。原因是網表版 elaborate 時帶了 `-L xpm`，funcsim 網表中沿用原名的 xpm_* 實例被綁到 xpm 函式庫的參數化版本（預設寬度，448 對 1 的寬度警告），屬工具錯誤。修正為網表版不帶 xpm 函式庫；在 scratchpad 只做 elaborate 確認寬度警告消失後，再跑第 3 次。[收據](../results/ps_board_113_integrated_rebuild_a_netcheck_002/RECEIPT.json)
- `FAILED`（依規則停止）rebuild_a_netcheck_003：拿掉 xpm 函式庫後，網表與 RTL 在時脈邊緣取樣的量全部相同（HPM1 第一次 ARREADY 4,302,220.1 ns、0x200＝0x53470121／0x5347013b、0x00C＝0、watchdog_faults＝0x20、沒有其他 fault）。直接取自輸出埠的四個事件時間（run_udp、run_rf、permit、timeout），網表一律晚 100 ps，對應 UNISIM FDRE／FDCE 模型的 `assign #100 Q = Q_out`。W-a 間隔兩邊都是 12,500,003.8 個週期。判定失敗的原因是比對條件要求逐 ps 相同，沒有容許這個模型延遲。這是此步驟連續第 3 次失敗（前兩次都是工具錯誤），依規則停下回報，重建 A 未開始。[收據](../results/ps_board_113_integrated_rebuild_a_netcheck_003/RECEIPT.json)
- `PASS_REBUILD_A_NETLIST_CONSTANTS` rebuild_a_netcheck_003_judged_001：依使用者核定的判定條件，以 `_003` 既有輸出離線重新判定（不重跑）。條件：時脈邊緣取樣值完全相同；輸出埠事件容許固定 ≤ 100 ps 偏移；W-a 在範圍內。結果：時脈邊緣取樣值全部相同、四個輸出埠事件的偏移都是 0.1 ns、W-a 12,500,003.84 個週期。原本 3 份 FAILED 收據保留。[收據](../results/ps_board_113_integrated_rebuild_a_netcheck_003_judged_001/RECEIPT.json)
- `FAILED` rtl_rebuild_a_001：link_opt 完成（約 6.7 分鐘）；在 match 階段 `assert` 失敗（從 run.py 抄過來的字串打錯，`REUSE.rpt` 寫成 `REUSE_READ.rpt`），Vivado 沒有進 match。離線另外發現 eco.tcl 的切點字串已經改變（`# Item 1/A:`），一併修正。參考目錄與 final.dcp 的 SHA 前後相同。[收據](../results/ps_board_113_integrated_rtl_rebuild_a_001/RECEIPT.json)
- `FAILED`（關卡判定）rtl_rebuild_a_002：link_opt／match／impl 都完成（impl 約 43 分鐘），final.dcp 已產生；參考目錄與 5f290515 的 SHA 前後相同。(1) **veto B 關卡 FAIL**：44 個 ENARDEN／104 個 WEA 量測完整，其中 10 個超過 3,922 ps，最差 `ram_lane[0].bank0_reg_bram_4/ENARDEN` 4,015 ps（+93 ps）。(2) **timing**：WNS −0.679 ns、TNS −0.679 ns，1 個 setup 違例；WHS 0.000、hold 違例 0；WPWS +0.129。唯一的違例是 F2 新增的 CDC 端點 `fabric_fence/raw_lifetime/pre_qual_seen_reg` → `stop_boundary/pre_qual_sync0_reg[1]/D`（txoutclk_out[0] → clk_pl_0，requirement 0.400 ns）：這個 1 位元同步器第一級沒有任何時序例外，被當成相關時脈計時。重建後關卡（CDC、readback）沒有執行。[收據](../results/ps_board_113_integrated_rtl_rebuild_a_002/RECEIPT.json)
- `COMPLETED_REBUILD_A_IMPLEMENTATION` rtl_rebuild_a_003（加上 F2 同步器約束）：WNS +0.003 ns、TNS 0、setup／hold 違例 0、WHS 0.000、WPWS +0.129；veto 最差 3,912 ps（≤ 3,922，PASS）；新的 corners（PEER／FLIGHT 630／84、1259／243，VETO 1591／3912）都在既有 816 案涵蓋範圍內，不需要重跑；final.dcp、參考目錄與 5f290515 的 SHA 前後相同。[收據](../results/ps_board_113_integrated_rtl_rebuild_a_003/RECEIPT.json)
- `GATES_FAILED` rtl_rebuild_a_003_gates_001（唯讀開新 DCP，SHA 不變）：timing、veto、age_cycles（32）、第 2／3 列名稱、F2 端點、F2 約束都 PASS（F2 約束在 GATES_002 重新判定；第一次因為我把 Vivado 的 `MaxDelay Path` 寫成 `Max Delay` 而誤判）。FAIL 三項：(1) CDC 新增 1 筆 Critical：CDC-12 `watchdog/sticky_faults_reg[4]` → `pfs_release_to_dac/arststages_ff_reg[0]/CLR`（Exception＝False Path，結構和已 waive 的第 2／3 列相同）；(2) readback 的 4 張表「最差路徑的起終點」改變，但列數相同、worst slack 都相同或更好，BRAM66、ADC valid PIP、692 列 bank 全部相同；(3) watchdog_windows 和 `_001`（closure 約束之前的舊 DCP）比較，那 8 個邊緣現在已被 closure 的 false path 拿掉時序檢查，應改和 5f290515 比較。[GATES_002](../results/ps_board_113_integrated_rtl_rebuild_a_003_gates_001/GATES_002.json)
- `PASS_WD_WINDOWS_REF` rtl_rebuild_004_wd_windows_001：唯讀開 5f290515 一次，只量 watchdog_windows（bits 5／6 → 兩個 RF CLR 的 32 個邊緣）。結果全部沒有計時（timed 0、ignored 0），和 rtl_rebuild_a_003 的樣式相同；final.dcp 的 SHA 前後相同。[邊緣](../results/ps_board_113_integrated_rtl_rebuild_004_wd_windows_001/work/WD_EDGES.tsv)
- rtl_rebuild_a_003_gates_001 重新判定（GATES_003.json，用既有輸出，原 GATES／GATES_002 保留）：readback 改用使用者核定的條件（列數相同、最差 slack 不變差、BRAM66／ADC PIP／bank 完全相同）→ PASS；watchdog_windows 改以 5f290515 為基準 → PASS；剩 CDC 待新 waiver。[GATES_003](../results/ps_board_113_integrated_rtl_rebuild_a_003_gates_001/GATES_003.json)
- `PASS_REBUILD_A_GATES` rtl_rebuild_a_003_gates_002（加上 rebuild_a_cdc_waivers.xdc 的 2 筆 waiver，唯讀開新 DCP，SHA 不變）：9 項關卡全部 PASS。timing WNS +0.003、TNS 0、違例 0；CDC 的 Critical 只剩第 7 列，waived 數量和 5f290515 相同（CDC-12 2、CDC-10 13）；veto 3,912 ps；readback、watchdog_windows、F2 約束（8.000／6.400 ns，ps_qual_release CLR 為 False Path）、F2 端點（CDC-3 Info）、age_cycles 32 都 PASS。[GATES](../results/ps_board_113_integrated_rtl_rebuild_a_003_gates_002/GATES.json)
- `PASS_TXDAC_FINAL_ARMDROP` txdac_final_armdrop_001（韌體對話，RTL XSim）：final.dcp 的 tx_dac（4f7b842d…）× watchdog 武裝後掉落，搭配 MANIFEST 版與 F2 版 PFS1（W-a 12,500,000）都通過；final 版第 5 個 DAC 緣才放開。補上 HANDOFF_F2 8.4 的覆蓋缺口。[收據](../results/txdac_final_armdrop_001/RECEIPT.json) · [說明](../results/txdac_final_armdrop_001/README.md)

### 磁碟整理（不屬於實驗，記錄供追溯）

- results/ 去重：182,928 個 Vivado 生成檔副本改為唯讀 hardlink，約釋放 413 GB；DCP、bitstream、收據不處理。[結果](../results/_cleanup_audit_20261124/DEDUP_RESULT.md)
- 子專案以外減重：可重建檔、重複備份與已壓縮原檔搬到 `/home/lab609/.helix_trash/20261124/`（54.5 GB），另 30,095 個檔改唯讀 hardlink；預計 2026-12-08 清空。[結果](../../results/_cleanup_audit_20261124_project/RESULT_20261124.md)
- 還原 restore_tests_20261124：暫存區中被 Host 測試收據引用的 58 個檔（sd_fec_probe 9、axi_smc xci 35、ZCU111 FIFO 生成檔 14）已還原，SHA 全部相符；之後 Host 測試只剩 test_runner 2 項既有失敗。[還原紀錄](../../results/_cleanup_audit_20261124_project/restore_tests_20261124/RESTORE_RECORD.json)

- 2026-11-29：Stage 0b／Stage 1 Host 候選 001。實際 C parser、Host ARM/RX、合成頻譜/UART 與 CLI 四組 26/26、51/51、30/30、59/59；S1.10 實體 TX BLOCKED。[技術交接](LAB_HOST_READINESS_20261129.md) · [Host 原始結果](../results/lab_readiness_20261129_001/validation_002/RESULT.json)。
- 2026-11-30：第一次上板（nov30_physical_Jr85Dj2x，偏離 kit，操作者決定）。BOOT-A：DAC tile 0 reset 失敗，init 中止（DAC owner gate 死結），判為異常；B2（ELF 改為 DAC deferred）：B3 無回覆；B2d／B2d2 v2（唯讀 CSR 檢查點）：PFS1 emergency 在 app main 之前就已鎖住，排除 ATB、EMIO 63/64、app init；B3（FSBL' F1 拿掉 pl_resetn 高-低脈衝）：emergency 消失、ARP 通，但 UDP/10000 無回覆（NET1／LWE 未整合）；原版對照 read udp_ip PASS；原卡已還原。XSim 板上簽章重現（pfs1_f2_board_signature_20261130_001，S2）。[總結](../results/nov30_physical_Jr85Dj2x/SUMMARY.md) · [逐步紀錄](../results/nov30_physical_Jr85Dj2x/NOTES.txt)
- 2026-12-01：離線推進到「只能上板驗證」為止（沒有寫 SD、沒有上電、沒有連板）。[HW/SW 契約](HW_SW_CONTRACT.md)（C1–C17；第 4 缺口：沒有就緒指示＋ATB；第 5 缺口 C17：tap armed 後 link 掉線會永久 fatal）。`PASS_NET_CONTRACT_XSIM` net_contract_xsim_20261201_001：b4（NET1 bind＋LWE 回覆，以 pcap 原封包驗證）、nobind（重現 B3：ARP 通、readReg 被丟、MM2S 鎖 foreign_dma）、early（target 放開前存取會停住、不報錯；AXM 無回應 → ps_causes 0x800）、rx8（bind 後 legacy RF 送到 host:10001，與 LWE 回覆並行正常）、rx8stall（命令前送 RF → ARP 打向 .255，legacy TX 卡住約 29 s），共 77 項；`PASS_RF_SOFT_RESET_XSIM`（EMIO RX soft reset 不產生 cause）。[TB](../tests/rtl/net_contract_b4/README.md) · [結果](../results/net_contract_xsim_20261201_001/README.md)。B4 app（B2d2 v2＋NET1/LWE＋PFS1 預檢，ELF a4714870…）與 BOOT_B4（c806b2f7…，與 B3 只差 app 分區）已建置、未部署。[firmware/b4](../firmware/b4/README.md) · [上板補充](LAB_B4_KIT_SUPPLEMENT.md)
- 2026-12-01：Codex 審查（原樣收錄於 [docs/codex/](codex/README.md)）。F1 機制：整合 RTL 模型中，舊 FSBL 的短高脈衝讓 TX native 設定介面先啟用，低脈衝留下 TX profile F_RESET → watchdog F_REQUEST → emergency，逐值重現 B2d2 v2 與 B3（原板案例 8/8、55.5 ms 長窗 2/2、草稿 5/5）。RX native 也會被舊 FSBL 弄壞（11/11），所以 cold qual 要 TX＋RX 一起做；PFS1 ready CSR 0x204 草稿單元 XSim 34/34。重建 C 草稿在 [firmware/rebuild_c_drafts](../firmware/rebuild_c_drafts/README.md)，重建 B 的第 7 列草稿在 [firmware/rebuild_b_drafts](../firmware/rebuild_b_drafts/README.md)，都還沒套用。
- `COMPLETED_DCP_SURVEY_A` rebuild_a_003_dcp_survey_001（2026-12-01，使用者授權唯讀開 c213540a）：a03 TIMING-7 rx↔tx 37 條 timed 路徑全落在同步器或 release_pipe，沒有 Critical／Unsafe；txoutclkpcs 與 rx／tx 沒有跨越；b02 661 條例外中，DSP vt_single_sync false path 蓋掉 7,541 條同時脈路徑，其中 264 條 datapath 大於 4.069 ns；MTS port 時脈 0 負載、0 跨越。A 的 impl/work 64 檔前後相同。[收據](../results/ps_board_113_integrated_rtl_rebuild_a_003_dcp_survey_001/RECEIPT.json) · [重建 B 定稿](VIVADO_REBUILD_B_PLAN_001.md)
- 2026-12-01：B4 獨立審查發現原 HELIX 的兩個 DMA 指標落在指令區，原 B4 撤回。[審查副本](codex/B4_REVIEW_20261201.md) · [可跟隨證據連結的原始報告](../results/codex_b4_review_001/REVIEW.md)。B4.1 已打包 BOOT 97083f92，沿用 F1 與 A 的 PL；來源、分區與 map 已封存。離線 QEMU 在 6 個觀測窗合計完成兩方向各 48 筆 IOC、tick 推進 48。獨立 XSim 的第二筆由交付 parser 讀取 UDP RTL，兩幀均完成 retire。獨立審查決定「有條件可上板」，限冷啟及逐筆控制讀取。實板成效待現場。[parser XSim](../results/codex_b4_review_002/parser/release02/RECEIPT.json) · [BOOT manifest](../results/lab_20261130_001/boot/BOOT_B41_MANIFEST.json) · [QEMU 收據](../results/b41_codex_build_001/irq_model/attempt_001/RECEIPT.json) · [B4.1 獨立複審](../results/codex_b4_review_002/REVIEW.md)
- 2026-12-01：重建 B002 實作完成。117 個實際 link 子 DCP 中僅改 stream manager，第 7 列已轉 CDC-3 Info。DCP e4570322，WNS +0.003 ns，WHS 0.000 ns，veto 最慢 3912 ps。原九關全過，合併驗收 18/19 PASS。GPIO B1 已套到兩支靜態線，check_timing 的 no_output_delay 標題仍是 2，依定稿保留候選、未升格。正式參考沿用 A c213540a。[完整報告](../results/codex_rebuild_b_signoff_001/REPORT.md) · [19 關機讀判定](../results/codex_rebuild_b_signoff_001/GATES.json) · [子件差異](../results/codex_rebuild_b_signoff_001/LINK_A_B.tsv)
- 2026-12-01：B4.1（BOOT 97083f92、ELF a8644781）獨立複審（Claude；建置與首審皆為 Codex）：**有條件可上板**。由交付原始碼重建，可載入映像只差 20-byte GNU build-id；分區 0/1 與 B4 相同、分區 2 等於 ELF；DMA 緩衝區 [0x84400,0xc4480) 獨占 64-byte line、不與 bss/heap/stack 重疊；cache 為 `dc civac`＋`dsb sy`，送出前清理、接收完成後失效化；GIC 只由 FreeRTOS 初始化，121/122 機器碼為 level-high；錯誤一律 fail-stop。新增條件 K1：寫卡後卸載前以 O_DIRECT 讀回 BOOT SHA（b41_card.py 的讀回可能來自 page cache）。QEMU 的 cfg 讀回不具 level/edge 判別力。[複審](B41_REVIEW_CLAUDE_20261201.md) · [證據](../results/claude_b41_review_001/evidence/REVIEW_INPUTS.json)
- `B41_PHYSICAL_20261201` b41_physical_UbKjA2C5（2026-12-01 lab，BOOT 97083f92，操作者逐步授權）：寫卡 put＋K1 O_DIRECT 讀回 PASS；§2 冷開機全表 PASS（su 0x53470101、st/flt/atb=0、B41IRQ 121/122 cfg=1、NET1 3/0/7f、LWE 21/0）；§3 B3／B4／B5a／B5b **18/18 PASS**，四方一致，LWE n／IOC 1→18 連續，tick 100 Hz；DAC0 state 14（C6 佐證）。範圍外（操作者決定，只記錄）：B61 RX8 **FAIL**（ACK=16、0 bytes、控制面不受影響）；診斷 6 筆顯示 stream_manager RX fragmenter 未完成，legacy MSS／IFG 為 0（從未寫入），候選原因待 XSim。§4 原卡已還原（867e2b05，12/12）。[總結](LAB_20261201_B41_SUMMARY.md) · [NOTES](LAB_20261201_B41_NOTES.txt)
- `P3_CONTINUOUS_SESSION_P0_U1_20261202` P3 持續 session（只改 Host，P3 BOOT 867e2b05 不動）：沿用 11/11 P3 live 的 preflight／transmit／receive 與同一組連結物件，Guard 改 mod 16；離線以 LD_PRELOAD shim＋P3 模擬板跑同一個 binary（e6845af472cb…），test-p3-session 14/14 PASS（33 框跨 wrap、故障注入、實體模式拒絕 shim／缺授權）。無板卡、無 RF。[設計與結果](P3_CONTINUOUS_SESSION.md) · results/p3_session_test_002
- `P3_SAVED_RF_REPLAY_P0_U3_20261202` P3 session 輸出接既有 MATLAB decoder（新來源類型 P3_CONTINUOUS_SESSION）：模擬板 replay 11/12 _004 raw，3 框 CRC 全過、TB 2bcfa391…、frame 101 JPEG c440320f… 皆等於 11/12，重複框標為 stale；test-p3-replay 7/7 PASS。Host 測試 1131 項只剩既有 3 項（test_runner 2＋系統組譯器身分變動 1）。無板卡、無 RF。[說明](P3_CONTINUOUS_SESSION.md) · results/p3_replay_test_003
- `P3_LAB_TOOLS_P0_U4_20261202` P3 上板工具 scripts/p3-session（authorize／run／decode／metrics）與 runbooks/p3_p0/RUNBOOK.md（S1–S4 分段、RF stop、量測項目、已知風險）；實體 run 在 enp2s0 DOWN 時拒絕。未上板。[說明](P3_CONTINUOUS_SESSION.md)
- 2026-12-03 P3PDU。LOW-BW [定向握手](../results/p3pdu_directed_002/UPS.json)、[N=64 逐字 XSim](../results/p3pdu_tx64_001/RECEIPT.json)、[時序及資源](../results/p3pdu_build_001/ROUTED.json)、[BOOT 分區](../results/p3pdu_build_001/BOOT_MANIFEST.json)。DAC 7,921,664/7,921,664 beats、DONE32=64、無 protocol fault；整板 WNS +0.004 ns、WHS +0.009 ns。P3PDU 實板待驗。
- 同次 P3PDU Host 保留 P3P replay 和 P3PD drain／即時 RD。[版本與相容性收據](../results/p3pdu_build_001/REVIEW.json) 同列第一輪 GTK PARTIAL 案例的繪圖逾時，以及後續 GTK3Agg、Agg 和單次 N=16／64 的 localhost 結果。[下次實板順序](../runbooks/p3_p0/P3PDU.md)。

- 2026-12-07　P3PDUA demo Host V2.3，九場 localhost、每場 30 張 JPEG 與 30 張 RD。預設 encoder 與 SENSE 重疊的三場共 84 個暖態發布間隔，平均 1.718 s、線性 p95 1.914 s、最大 2.261 s、1 輪超過 2 s。七組實機存檔的 97 份 RD 陣列、65 張 JPEG 與 1,552 窗極性重播相符。V2.3 實板時間待驗。[Host 報告](../results/demo_prep_002d/REPORT.md) · [ILA 波形判讀](../results/ila_demod_busy_plan_001/PLAN.md) · [RX 設計提案](../results/rx_tracking_proposal_001/PLAN.md)

## 2026/12/03–12/07 P3 conducted 實驗與離線驗證

**12/07 全日摘要已更新至 BOOT04／V2.3。** 長場暖態平均 1.823 s、p95 2.053 s、最大 2.197 s，4/28 輪超過 2 s。當天四版合計 128 張 CRC 通過 JPEG、152 張 demo 原始 RD。前一條 V2.3 的 1.718 s 是 localhost 結果。[四版實機對照](../results/demo_onboard_20261207_v23/REPORT.md) · [逐場來源與計時](../results/demo_onboard_20261207_v23/DAY_SUMMARY.json)

### 實板場次

日期、冷開機時間採 UART 的臺北時間。12/03 晚場跨午夜，BOOT06–08 的 session 名稱保留 `20261203`。P3PD 為 `43c559a7…`，P3PDU 為 `4b759bd1…`，P3PDUA 為 `af817d3b…`。相同 BOOT 編號須連同日期和映像辨識。12/03–04 的品質 PASS／FAIL 取既有 S4 原始 IQ 的事後回算，12/07 四次則是各開機當場執行 boot_gate。[八輪品質回算與 UART 時間](../results/p3pdu_boot_sampling_001/REVIEW.json) · [P3PDUA 映像身分](../results/p3pduA_agc_fix_001/BOOT_MANIFEST.json)

| 日期、冷開機 | 映像／開機 | 主要結果 | 結果目錄／收據 |
|---|---|---|---|
| 12/03 19:08 | P3PDU BOOT01 | S4 DONE32=16，drain 送回 0，FIFO 空，品質 FAIL。 | [S4](../results/p3_lab_20261203_P3PDU_001/S4/p3_run/P3_SESSION_RECEIPT.json) |
| 12/03 19:20 | P3PD BOOT01 | 同接線 S4 16/16，pilot SNR 約 11 dB。LIVE_RD 開窗 40/48、交付 39 份 IQ，第三輪 8 窗／7 份後 FAULT。LIVE_RD2 交付 14、10、16 份。 | [S4 與兩場 live RD](../results/p3_lab_20261203_P3PD_001/) · [逐 burst](../results/p3_lab_20261203_P3PD_001/TONIGHT_RD_SUMMARY.tsv) |
| 12/03 22:15 | P3PD BOOT02 | Vref 800／512 六輪及舊 Host S4 均 16/16，舊 Host S4 回算 26.75 dB。首次 A1 有 6 個窗內反相，RDGUI 第三張原始峰值 +248.19 Hz。這是八輪採樣的跨映像對照。 | [A/B、S4、RDGUI](../results/p3pd_agc_ab_tM7BP9k0/) · [逐窗判讀](../results/p3pd_boot_variation_001/REPORT.md) |
| 12/03 23:04 | P3PDU BOOT03 | S4 16/16、S5 64/64。S4 穩態 SNR 12.31 dB、最大 EVM 36.48%，品質 FAIL。目錄名尾碼為 `002`。 | [S4、S5](../results/p3_lab_20261203_P3PDU_002/) · [品質](../results/p3pdu_boot_sampling_001/BOOT03.json) |
| 12/03 23:42、23:52 | P3PDU BOOT04、05 | S4 各 16/16，穩態 SNR 依序為 27.47、24.13 dB，兩次品質 PASS。 | [BOOT04](../results/p3_lab_20261203_P3PDU_boot4/) · [BOOT05](../results/p3_lab_20261203_P3PDU_boot5/) |
| 12/04 00:02 | P3PDU BOOT06 | 同一次開機的兩次 S4 都送回 0，品質 FAIL。另有 Vref A/B 設定檔，缺少完成的擷取收據。 | [首次、重測及 A/B 設定](../results/p3_lab_20261203_P3PDU_boot6/) · [重測回算](../results/p3pdu_boot_sampling_001/BOOT06_repeat.json) |
| 12/04 00:17 | P3PDU BOOT07 | S4 開 16 窗、drain 送 15 份，FIFO 留 seq 16，lost=0。FAULT，未發布逐窗配對。 | [S4 及殘留時戳](../results/p3_lab_20261203_P3PDU_boot7/) |
| 12/04 00:25 | P3PDU BOOT08 | S4 16/16，穩態 SNR 25.85 dB，最大 EVM 5.89%，品質 PASS。較長等待與風扇降溫同時發生，無獨立溫度效應量測。 | [S4](../results/p3_lab_20261203_P3PDU_boot8/) · [品質](../results/p3pdu_boot_sampling_001/BOOT08.json) |
| 12/05–12/06 | 無可核對的開機／映像 | 本機本次查閱的 lab 目錄、session 及實驗索引中，未找到可歸於這兩天的新實板場次。 | — |
| 12/07 17:42 | P3PDUA BOOT01／V2 | gate PASS 28.35 dB，S5 64/64，RDGUI 9 次 16/16。demo 三場 JPEG／RD 依序 2／2、6／30、24／24；第二場有限輸入，第三場達秒數上限。 | [開機、S5、RDGUI](../results/p3_lab_20261207_P3PDUA_boot1/) · [短場](../results/tdm2_20261207_175642/) · [有限輸入](../results/tdm2_30_20261207_180310/) · [持續輸入](../results/tdm2_30_20261207_180847/) |
| 12/07 20:09 | P3PDUA BOOT02／V2.1 | gate PASS 28.70 dB。第一次在 RF 授權前預覽逾時；短場 2／2、長場 30／30，暖態平均 3.397 s。 | [開機](../results/p3_lab_20261207_P3PDUA_boot2/) · [預覽逾時](../results/tdm21_20261207_201131/) · [短場](../results/tdm21_20261207_201640/) · [長場](../results/tdm21_20261207_202542/) |
| 12/07 21:29 | P3PDUA BOOT03／V2.2 | gate PASS 27.13 dB。第一次 SENSE 開 16 窗、sent=14，額外 stamp 觸發停場；後兩場 2／2、30／30。長場平均 2.085 s，17/28 輪逾 2 s。 | [開機](../results/p3_lab_20261207_P3PDUA_boot3/) · [故障短場](../results/tdm22_20261207_213053/) · [重開短場](../results/tdm22_20261207_213601/) · [長場](../results/tdm22_20261207_214051/) |
| 12/07 23:04 | P3PDUA BOOT04／V2.3 | 23:03 開始記錄，gate PASS 23.86 dB。短場 2／2、長場 30／30，皆零 PARTIAL、GRID_LIMIT；長場 0.549 JPEG fps、0.550 RD Hz。 | [開機](../results/p3_lab_20261207_P3PDUA_boot4/) · [短場](../results/tdm23_20261207_230634/) · [長場](../results/tdm23_20261207_230824/) · [全日摘要](../results/demo_onboard_20261207_v23/REPORT.md) |

### 同期離線實驗及設計

| 日期 | 層級／映像 | 主要結論 | 結果目錄／收據 |
|---|---|---|---|
| 12/03 | localhost、XSim、routed／P3PD → P3PDU | 有界 live RD Host；原 UPS 在 FIR 停收時遺失半字。修正 LOW-BW 握手後，N=64 DAC 逐字 7,921,664/7,921,664、DONE32=64，P3PDU WNS +0.004 ns。 | [Host 與原設計反例](../results/p3pd_rd_tx64_review_001/RECEIPT.json) · [P3PDU 建置與回歸](../results/p3pdu_build_001/REVIEW.json) |
| 12/03 | XSim、模型及 saved IQ／P3PD、P3PDU | 11 dB 白雜訊、指定輸入振幅下的定點 PSS 模型 256/256 次偵測。實際 AGC RTL 重現 signed Q8 增益反相，saved IQ 可觀察到整窗與窗內極性變化。 | [PSS 與 AGC](../results/p3pd_snr_pss_model_001/REPORT.md) · [實機存檔極性](../results/p3pd_boot_variation_001/REPORT.md) |
| 12/04 | saved IQ、XSim、整板建置／P3PDUA | 建立 S4 品質關卡。AGC 無號商截頂 0x7FF，弱訊號閉迴路原版 0/16、新版 16/16；N=16/64 回歸、WNS +0.004 ns、WHS +0.009 ns。A/B Host 映像身分與明確 run-id suffix 通過 localhost 驗證。 | [冷開機回算](../results/p3pdu_boot_sampling_001/REPORT.md) · [P3PDUA](../results/p3pduA_agc_fix_001/REPORT.md) · [A/B Host](../results/p3_session_ab_002/REPORT.md) |
| 12/04 | localhost、saved IQ／demo V1、V2 | 完成 TDM、dashboard、可選 RD 極性校正。V2 單場授權、單一 native session 完成 30 JPEG＋30 RD；SENSE／COMM 各注入額外 stamp 均停場。 | [V1](../results/demo_prep_001/REPORT.md) · [V2](../results/demo_prep_002/REPORT.md) · [多餘 stamp 負例](../results/demo_prep_002/extra_stamp_stop_001/VERIFIED.json) |
| 12/07 | localhost、saved IQ／demo V2.1、V2.2、V2.3 | 依序驗證 packed IQ／批次持久化、MATLAB 交接、native 預留與 COMM 合併同步；V2.3 七組實機存檔產品重播相符。 | [V2.1](../results/demo_prep_002b/REPORT.md) · [V2.2](../results/demo_prep_002c/REPORT.md) · [V2.3](../results/demo_prep_002d/REPORT.md) |

下一個決策點是用既有 ILA 觀察有效 marker 到達時的 demod 狀態與下游握手，再決定是否施工方案 A，等操作者通知。[12/07 短收分析](../results/demo_onboard_20261207_v22/REPORT.md) · [ILA 程序](../results/ila_demod_busy_plan_001/PLAN.md) · [RX 設計提案](../results/rx_tracking_proposal_001/PLAN.md)

- 12/07 BOOT05 零 RF 預演及後續 Host 離線驗證。BOOT05 在斷線／重連與 refresh 後從 WAIT 變 IDLE。診斷入口改用同一私有 Tcl 連線。普通與診斷授權交叉拒絕，localhost S4 收齊 16/16，Tcl 替身驗證 A 的時間界線、E 的觸發位置及 SHA；新流程的實板 A、E 與校準 S4 待進 lab。[原始現場結果](../results/p3_lab_20261207_P3PDUA_boot5/ILA/REHEARSAL_RESULT.txt) · [離線收據](../results/ila_diagnostic_host_001/REVIEW.json) · [現場步驟](../runbooks/p3_p0/ILA_DIAGNOSTIC.md)

- 12/08　V3 Host 離線驗收，沿用 V2.3 native 93ebb083… 的來源及 P3PDU／P3PDUA 現有介面。localhost 以完整 MATLAB encoder／decoder 驗證連續 TDM、終端續期、stamp 存在但缺 IQ 的降級與後續配對、停止、磁碟預留和相機斷線恢復。本次實體 RF 次數為零。[驗收數字](../results/demo_prep_003/REVIEW.json) · [逐輪計時](../results/demo_prep_003/soak_release/CYCLE_TIMING.json) · [操作流程](../results/demo_prep_003/RUNBOOK.md)

2026/12/08，V3 與 V2.3 在同一 localhost shim、相同 30 張 JPEG 與實際 MATLAB 上依序量測，記錄完整率、逐輪時間與同時段主機負載。V3 已完成 encoder 同步、目錄建立與滾動留存的分項對照及寫入失敗注入。此批僅有主機證據。[效能報告](../results/demo_v3_perf_001/REPORT.md) · [機器收據](../results/demo_v3_perf_001/REVIEW.json)

2026/12/08，V3 手機入口經 localhost HTTPS、Chrome 模擬相機及 MATLAB 解碼驗證。4/4 JPEG CRC 與來源 SHA 相符，產生 4 張 RD；配對碼重用、READY 前送圖與逾期 token 均有拒絕收據。現行 Tailscale Serve 設定前後相符。實體手機與 tailnet 待現場驗證。[手機測試報告](../results/v3_phone_https_001/REPORT.md) · [逐張收據](../results/v3_phone_https_001/rehearsal1/VERIFIED.json)

2026/12/08，離線比較 12/07 P3PDUA BOOT01 S4/S5、BOOT04 V2.3 短場與長場，共 656 個實收窗。34/34 個 SENSE 的 DMRS 與 full-grid 峰位相同，BOOT04 長場遠離主峰的 Doppler 背景下降 15.86 dB。32/32 對 COMM w0/w1 在同一 burst 有相同 range 峰位。跨 burst 的 RF tick 不連續。[報告與圖表](../results/fullgrid_rd_20261207_001/REPORT.md) · [逐窗來源](../results/fullgrid_rd_20261207_001/products/INPUTS.tsv)

2026/12/08，P3PDUA BOOT01 ILA `_04` 現場 A/E PASS、S4 已 WAIT，Vivado 的舊 libstdc++ 在 native 進入 main 前拒絕載入，診斷 S4 未發 RF。另以真正的 Vivado 2022.2 batch 重現三個 ABI 錯誤，改用啟動前的 Host 環境後，診斷 native 與 Python 在同步及管線入口皆通過離線自檢。[現場 log](../results/p3_lab_20261208_P3PDUA_boot1/ila04_log_NjCpweNX/vivado_04.log) · [離線收據](../results/ila_host_env_001/REVIEW.json)

<a id="p3pdua-20261208-boot01-evening"></a>

## 2026-12-08 晚場｜P3PDUA_20261208_BOOT01

同卡於 19:54:32 上電，22:11:35 斷電（臺北時間）。實機場共用此 boot 的連續 UART、pcap 與 K1。表中 commit 指可追溯的功能版本或事後修正。實機身分以當場收據為據，boot gate 固定的 BOOT SHA-256 為 `af817d3bc61ef75b37d3619ee2a5a03fe25e57a03d37dee6b33bc57b272ef4cb`。各 V3 場的 `TDM_CONFIG.json` 指向同一 native 建置收據（SHA-256 `556cdbb565ac4c834ca9d47f868b519cc9f70142e1d0a878fd5b3350528780ce`）。[開關機紀錄](../results/p3_lab_20261208_P3PDUA_boot1/BOOT_NOTES.txt)

### Boot gate 與 V3 場次

| 場次與原始收據 | 證據層級 | 終態與量測 | 對應 commit |
|---|---|---|---|
| [P3PDUA_20261208_BOOT01 · BOOT_GATE](../results/p3_lab_20261208_P3PDUA_boot1/BOOT_GATE/BOOT_GATE.json) | 實機 conducted | **PASS**，S4 配對 16/16。前四窗 pilot SNR 約 25.2–25.7 dB，全 16 窗 25.16–26.16 dB，穩態 15 窗中位數 25.60 dB。全窗 EVM 5.41–5.54%（平均 5.49%）。 | `193e2c05a` gate、`27ef24f40` P3PDUA 登錄 |
| [tdm3_20261208_195713](../results/tdm3_20261208_195713/TDM_RECEIPT.json) | 實機 conducted，檔案 producer | **STOPPED / SECONDS_LIMIT**，120 s，60 JPEG／60 RD，degraded 1。SENSE_0013 的 16 窗缺 4 份 IQ，跳過該次 RD。warm 平均 1.864 s、p95 2.162 s（58 間隔）。[缺窗事件](../results/tdm3_20261208_195713/events/0013.json) · [計時](../results/tdm3_20261208_195713/TIMING.json) | `9494cbbdd` encoder 留存、`0acde1be9` 角色排程 |
| [tdm3_phone_20261208_200356](../results/tdm3_phone_20261208_200356/TDM_RECEIPT.json) | 實機 conducted，手機入口 | **STOPPED / SECONDS_LIMIT**，180 s 無續期。依現場紀錄，手機未及時配對。入口 accepted 0，COMM 0、JPEG 0。SENSE 執行 180 次，174 RD、degraded 6。[入口收據](../results/tdm3_phone_20261208_200356/ingress/RECEIPT.json) | `eeb28ce77` 手機入口、`0acde1be9` 排程 |
| [tdm3_phone_20261208_201003](../results/tdm3_phone_20261208_201003/TDM_RECEIPT.json) | 實機 conducted，iPhone | **FAULT**。7 JPEG／11 RD、21 events、degraded 0 後，Host 開啟 `encoder/RELEASE_1.json` 得到 ENOENT。native 收到停止要求，收尾 `rx_enabled_after=false`。 | 場次用舊交接 `9494cbbdd`、排程 `0acde1be9`。事後修正 `bd5464dc1` |
| [tdm3_phone_release_20261208_214954](../results/tdm3_phone_release_20261208_214954/TDM_RECEIPT.json) | 實體 iPhone，OFFLINE_SHIM，零 RF | **STOPPED / SECONDS_LIMIT**，180 s，55 JPEG／163 RD、degraded 0、FAULT 0。generation 交接修正後的手機回歸。`rf_operations=0`。[模擬板收據](../results/tdm3_phone_release_20261208_214954/P3_EMULATOR_RECEIPT.json) | `bd5464dc1` |
| [tdm3_phone_20261208_215546](../results/tdm3_phone_20261208_215546/TDM_RECEIPT.json) | 實機入口，授權前，零 RF | **STOPPED**，`initial authorization declined or incomplete`。依現場紀錄，初始授權題未作答。0 events、0 JPEG、0 RD，無 native 收據，UART 與 pcap 在該場的計入增量均為 0 B。 | `92f014016` 初始授權、`bd5464dc1` 時期的 V3 |
| [tdm3_phone_20261208_215813](../results/tdm3_phone_20261208_215813/TDM_RECEIPT.json) | 實機 conducted，iPhone | **STOPPED / SECONDS_LIMIT**。初始 180 s，續期 yes 加 120 s，第二次 no，合計 300 s。165 JPEG／160 RD、degraded 5（均為 SENSE），warm 平均 1.781 s、p95 2.110 s（163 間隔），`rx_enabled_after=false`。[yes](../results/tdm3_phone_20261208_215813/authorizations/renew_1.json) · [no](../results/tdm3_phone_20261208_215813/authorizations/declined_2.json) · [計時](../results/tdm3_phone_20261208_215813/TIMING.json) | `0acde1be9` 角色排程、`bd5464dc1` generation 交接 |

秒數是 native 授權時段。warm 使用 `TIMING.json` 的 `cycle_s`，從第 2→3 次 COMM 發布起計算相鄰發布間隔。實機手機末場的 Host 全程含啟動與收尾為 444.49 s。

### ILA 現場紀錄

以下路徑均位於本次 [boot 目錄](../results/p3_lab_20261208_P3PDUA_boot1/)。A 是持續等待預演，E 是自然觸發並上傳的正例。兩者各自使用零 RF。

| Run 與現場證據 | 證據層級 | 終態與觀測 | 對應 commit |
|---|---|---|---|
| [ILA _01 · vivado.log](../results/p3_lab_20261208_P3PDUA_boot1/ila_log_qvWkj1Yz/vivado.log) | 真實 Vivado，零 RF | **discover 失敗**。Vivado 的 PYTHONHOME/PYTHONPATH 使 Host Python 缺少 `encodings`。 | `226ae8ec9` 原流程，`cbe815065` 修正 |
| [ILA _02 · vivado_02.log](../results/p3_lab_20261208_P3PDUA_boot1/ila_log_qvWkj1Yz/vivado_02.log) | 實機 ILA，零 RF | **discover PASS，rehearse 停止**。手動清除 Python 環境後，BASIC_ONLY 核拒寫唯讀 `CONTROL.CAPTURE_MODE`（44-156）。 | `226ae8ec9` 原流程，`cbe815065` 改為讀回核對 |
| [ILA _03 · vivado_03.log](../results/p3_lab_20261208_P3PDUA_boot1/ila_log_qvWkj1Yz/vivado_03.log) | 實機 ILA，零 RF | **A 未通過**，預期 WAIT，實為 FULL。session 後閒置 capture 的 ARESETN 在 131072/131072 拍都是 1。CSV 與同名 .ila 均已存下。[閒置 capture](../results/p3_lab_20261208_P3PDUA_boot1/P3PDUA_20261208_BOOT01_ILA_S4_03/rehearsal_wait_idle_after_sessions.csv) | `cbe815065` 乾跑，後續 `61c3738c4`、`da7c28ced` 修正預演觸發 |
| [ILA _04 · vivado_04.log](../results/p3_lab_20261208_P3PDUA_boot1/ila04_log_NjCpweNX/vivado_04.log) | 實機 ILA，零 RF | **A/E PASS，診斷 S4 中止**。ILA 已 WAIT，Vivado 的 LD_LIBRARY_PATH 令 native 載入舊 libstdc++，未進入 main。已產生授權，未消耗，無 native session 收據。[A](../results/p3_lab_20261208_P3PDUA_boot1/P3PDUA_20261208_BOOT01_ILA_S4_04/rehearsal_wait/WAIT.json) · [E](../results/p3_lab_20261208_P3PDUA_boot1/P3PDUA_20261208_BOOT01_ILA_S4_04/rehearsal_full/UPLOAD.json) | `da7c28ced` A/E，`6b77b35ca` 修正 loader |
| [ILA _05 · vivado_05.log](../results/p3_lab_20261208_P3PDUA_boot1/ila05_log_AbgaFjbp/vivado_05.log) | 實機 ILA，A/E 零 RF，診斷 S4 conducted | **A/E PASS，S4 COMPLETE 16/16，capture FULL，校準 CONFIRMED**。p6 IDLE=0、PROCESS=1，sym 13、count 1088..1095，marker 位於 capture sample 1024、124800。S4 收尾 RX 關閉。[S4](../results/p3_lab_20261208_P3PDUA_boot1/P3PDUA_20261208_BOOT01_ILA_S4_05/S4/p3_run/P3_SESSION_RECEIPT.json) · [上傳](../results/p3_lab_20261208_P3PDUA_boot1/P3PDUA_20261208_BOOT01_ILA_S4_05/s4_normal/UPLOAD.json) · [校準](../results/p3_lab_20261208_P3PDUA_boot1/P3PDUA_20261208_BOOT01_ILA_S4_05/CALIBRATION.json) | `226ae8ec9` 診斷 S4、`6b77b35ca` loader 自檢 |

**收工 SHA-256。** `uart.tsv`、`control.pcap`、`put_K1.json` 逐檔重算，與舊清單完全相同。`BOOT_NOTES.txt` 由 `274f552477af3a024d953b63bd42cbd14acc563e9847072c092f7bdc63938e11` 變為 `87cc5439398c692c204a2b1ea7c4db4bada881ad116d598302212b04b57e3a64`。僅取 22:11:35 斷電末行之前的位元組重算，恰為舊 SHA。[舊清單](../results/p3_lab_20261208_P3PDUA_boot1/SHA256SUMS_final.txt) · [斷電後四檔清單](../results/p3_lab_20261208_P3PDUA_boot1/SHA256SUMS_final2.txt)

### 2026-12-09　P3PDUA RX tracking（方案 A，設計審查）

重算 12/08 兩場 226 個 SENSE 的 3,616 筆 stamp，以每個 burst 首窗為基準，偏差全在 0 或 ±32 ticks。設計定義固定節拍、有限 replay 的尾窗邊界、同卡 300 個 SENSE 的驗收分母及 96 小時停損。狀態為待核准，沿用 12/08 既有收據。[設計與依據](../results/rx_tracking_design_001/PLAN.md)、[12/08 缺 IQ 配對](../../results/analysis_20261208_001/DEGRADED.json)

### 2026-12-09　RX tracking 第一關複驗（P3PDUA 基線，離線 XSim）

舊五組 admission 反例加入 32 拍資格後實讀 2、2、2、16、64 筆，全部 lost=0。展寬一拍且第一槽只有首拍候選時，N=16／64 的最後一筆落入靜默槽，第一關未通過。另有 frame101 雙框尾端逐字比對、漏首 PSS、SENSE↔COMM 與 RX reset 收據。[報告](../results/rx_tracking_boundary_002/REPORT.md) · [機器判定](../results/rx_tracking_boundary_002/REVIEW.json)

### 2026-12-09　RX tracking A1／A2 邊界對照（P3PDUA，離線 XSim）

P3PDUA BOOT `af817d3b…`。共同試驗 117 組，A1／保守 A2 在完整有限 burst 各讀 1,035／1,026 筆。A1 遇未通知的 TX 提前中止時有靜默 POP。A2 尾端細化後 130 組、1,048 筆皆對上真槽，另核對 N=64 的逐字槽身分、reset、角色切換和 PSS 確認區間右端的真正尾窗。結論為邊界測台選 A2。原 43d812709 的 FAIL 保留。[報告](../results/rx_tracking_boundary_003/REPORT.md) · [收據](../results/rx_tracking_boundary_003/REVIEW.json)

### 2026-12-09　A2 保守尾界、OFF 回歸與缺窗計數（離線 XSim）

P3PDUA 基線。130 組的實際 FIFO 讀出 1,039 筆，只有指定 9 個 E−16／E−4 尾窗被略過。OFF 的 frame101 SENSE 及相機 COMM 各兩窗，共 389,760 bytes，與原版逐 byte 相同。另以同一份前端 IQ 分別重現未開窗及已有 stamp 而缺 IQ 的 DEGRADED。完整鏈其餘條件與候選映像另依檢查點驗收。[邊界](../results/rx_tracking_a2_impl_001/BOUNDARY.md) · [OFF](../results/rx_tracking_a2_impl_001/OFF_REGRESSION.json) · [缺窗分母](../results/rx_tracking_a2_impl_001/gaps/RECEIPT.json)

### 2026-12-09　A2 檢查點 1 首窗增益反例（離線 XSim）

130 例中實讀 1,039 筆，15,982,591 拍配對 IQ 均相符。COMM 動態閉迴路的 OFF 與 ON 首窗出現增益變更，檢查點 1 FAIL。整板實作與映像階段依停損未啟動。[增益逐窗與 RF 拍](../results/rx_tracking_a2_impl_001/comm_gains/WINDOWS.tsv) · [報告](../results/rx_tracking_a2_impl_001/REPORT.md)

### 2026-12-09　A2 的 COMM 增益階躍追至 OFDM 輸入（離線 XSim）

每個模式核對完整兩窗 30,944 個 IQ 字及 310 個 RF 拍的註冊乘積。同一份 ADC 下，兩模式的階躍都落在第 10 個 OFDM symbol。w0 的 symbol 內字序由 416 移到 419，w1 由 414 移到 418。固定乘法增益後 COMM、SENSE 共 389,760 B 相同。前次獨立重播的增益歷史未能重現原 FIR，另存該反例。[逐字與增益資料](../results/rx_tracking_a2_impl_001/gain_data_words_002/RECEIPT.json) · [失敗重播](../results/rx_tracking_a2_impl_001/gain_data_words/RECEIPT.json) · [報告](../results/rx_tracking_a2_impl_001/REPORT.md)

### 2026-12-09　A2 獨立重現 RF 105,051 拍 FIR 差異

以同一個 XSim 的兩條 LOW FIR 和相同 ADC 並排重播。舊測台 104934 拍先取到 144，實際 OFF 仍取 143，117 拍後重現舊錯字。直接增益史還原原字，兩段各 245 個有效字全部對上。外部 start 輸入只提前一拍，OFF、ON 各 352,637 拍 gain 與完整鏈相同。資料端位置容許量未用於此判定。[FIR 逐字](../results/rx_tracking_a2_impl_001/filter_105051/RECEIPT.json) · [回授時序對照](../results/rx_tracking_a2_impl_001/feedback_phase/RECEIPT.json)

### 2026-12-09　A2 SENSE 16 窗與檢查點 1（離線 XSim）

在相同的 frame101 數位 TX／ADC 下，OFF／ON 各保存 16 份 raw、16 筆實讀 stamp。兩張 RD 均為 bin 5、0 Hz，ON Doppler 底較高 1.061 dB。每張的 27,840 個 dB 值與 Host 產品函式一致。保守邊界 130 例、1,039 筆 FIFO，以及三種 COMM 確認位置 6/6 CRC 同列入本次判定。[逐窗表](../results/rx_tracking_a2_impl_001/sense16_rd/SENSE_WINDOWS.tsv) · [檢查點 1](../results/rx_tracking_a2_impl_001/CHECKPOINT1_REVISED.json)

### 2026-12-09　A2 SSB OOC（Vivado 2022.2）

完整閉迴路通過後，SSB 子件以九份已核對功能來源合成，無未解析 black box。子 DCP SHA `3e16caa39570…`，整板從 P3PDU 的 pre-opt 父件與 P3PDUA 的 AGC 子 DCP 接續。[來源與 DCP 身分](../results/rx_tracking_a2_impl_001/board/OOC_RECEIPT.json) · [實際整合輸入](../results/rx_tracking_a2_impl_001/board/LINK_INPUTS.tsv)

### 2026-12-09　A2 整板背景實作交接

第一場 link 在子 DCP 替換後失去 net 物件，停在佈局之前。23:16 第二場改用名稱重新解析同一驅動端，交由獨立程序完成整板路由及 CDC 比對。時序判定、各輪報表路徑及待封裝的映像列在交接檔。[交接](../results/rx_tracking_a2_impl_001/HANDOFF.md) · [背景啟動](../results/rx_tracking_a2_impl_001/implementation_background_001/LAUNCH.json)

### 2026-12-10　A2 檢查點 1、檢查點 2、BOOT 與上板前準備（離線，未連板）

本節所有結果都是 XSim、Vivado 或 Host 離線結果。實板與 RF 行為仍是 UNKNOWN；沒有寫 SD、沒有開機、沒有發射 RF。

| 項目 | 結果 | 收據 | commit |
|---|---|---|---|
| 檢查點 1（修訂） | PASS。依資料端判準撤回 `54e8d520e` 的停損；SENSE 16 窗 OFF／ON 峰值同在 range bin 5、0 Hz | [CHECKPOINT1_REVISED.json](../results/rx_tracking_a2_impl_001/CHECKPOINT1_REVISED.json) | `afd8bcf96` |
| 檢查點 2：route_001 | route closed；後段報告完成 | [ROUTE.json](../results/rx_tracking_a2_impl_001/route_001/ROUTE.json) | `d0b0dea5a` |
| 檢查點 2：CDC post_002 | PASS（`xpm_bus_skew_20261210`）；bus skew 69/69 MET | [CDC_REVIEW.json](../results/rx_tracking_a2_impl_001/route_001/post_002/CDC_REVIEW.json) | `27c1c5b4f` |
| 檢查點 2：a2.bit | SHA-256 `137a9254…0e137c`；a2.ltx `53ba7301…53f2`；DRC 0 errors | [PACKAGE_PRECHECK.json](../results/rx_tracking_a2_impl_001/route_001/post_002/PACKAGE_PRECHECK.json) | `27c1c5b4f` |
| N=64（sense64_on_002） | PASS；64 個 stamp，間隔固定 123,776 | [RECEIPT.json](../results/rx_tracking_a2_impl_001/sense64_on_002/RECEIPT.json)、[REPLAY_LENGTHS.json](../results/rx_tracking_a2_impl_001/REPLAY_LENGTHS.json) | `e99767d61` |
| wrapper_sense_parent | PASS；原版與 A2 OFF 的 wrapper 在 SENSE N=16 下 1,559,040 byte 零差異 | [RECEIPT.json](../results/rx_tracking_a2_impl_001/wrapper_sense_parent/RECEIPT.json) | `e99767d61` |
| BOOT_P3PDUA_A2.bin | SHA-256 `9a90142c7508421fd3fbf2b5a42f2da285143cf96422ce1e0c4b382a0fdd9334`；FSBL／PMUFW／APP 與 `af817d3b…` 逐 byte 相同，只有 PL 不同 | [BOOT_MANIFEST.json](../results/rx_tracking_a2_impl_001/route_001/BOOT_MANIFEST.json) | `e99767d61` |
| a2_onboard_prep_001 | 追蹤 CLI 18 項 PASS；12/09 兩場判定乾跑（_002 依成因分類）；換卡鏈離線演練 PASS | [TRACK_CLI_TEST.json](../results/a2_onboard_prep_001/TRACK_CLI_TEST.json)、[JUDGE_DRYRUN_…_002.json](../results/a2_onboard_prep_001/JUDGE_DRYRUN_20261209_P3PDUA_002.json)、[CARD_CHAIN_OFFLINE.json](../results/a2_onboard_prep_001/CARD_CHAIN_OFFLINE.json) | `13bf4d739`、`74b7bbebd`，換卡鏈與本節同一個 commit |
| a2_host_001 | A2 用的 S4 native `8a8ddce0…` 與 TDM native `74912e4d…`，只有映像為 P3PDUA_A2 時選用；P3PDUA 的回歸 PASS；shim 乾跑 PASS（15 項）；judge 加入計數差的報告 | [A2_SHIM_DRYRUN.json](../results/a2_host_001/A2_SHIM_DRYRUN.json)、[host_tests/HOST.json](../results/a2_host_001/host_tests/HOST.json)、[JUDGE_TRACK_SHIM.json](../results/a2_host_001/JUDGE_TRACK_SHIM.json) | `74b7bbebd`，計數差與本節同一個 commit |

[上板 runbook](../runbooks/p3_p0/A2_ONBOARD.md) · [交接](../results/rx_tracking_a2_impl_001/HANDOFF.md)

### 2026-12-10 晚　A2 conducted 實板驗收、換卡鏈與 OTA 風扇（實板）

收據都在 `a824251da` 進 git，只收文字收據；raw IQ、pcap、UART log 與 sd_backup 只留在 results/。分析報告與腳本修正在本節之後的 docs commit。

| 項目 | 結果 | 收據 |
|---|---|---|
| A2 單次開機驗收（conducted，P3PDUA_A2_20261210_BOOT01） | **PASS**：SENSE 318／318、DEGRADED 0（PL_TRACKING 0／HOST_SHORT 0）、間隔 4,770／4,770 精確；計數差 early 11／late 22／miss 0／loss 0（只報告）；JPEG 313；852.8 s，DASHBOARD_STOP | [A2_JUDGE.json](../results/p3_lab_20261210_P3PDUA_A2_boot1/A2_JUDGE.json)、[SUMMARY.md](../results/p3_lab_20261210_P3PDUA_A2_boot1/SUMMARY.md)、`results/tdm3_phone_day_p3_lab_20261210_P3PDUA_A2_boot1_1796900310746324879` |
| 換卡鏈 | 從 12/07 還原 867e2b05 → 放入 A2 9a90142c → 還原 867e2b05 → 放入 P3PDUA af817d3b；K1 全部 PASS。卡片目前是 P3PDUA | `results/p3_lab_20261207_P3PDUA_boot1/restore_K1.json`、[p3_card_a2_20261210_001](../results/p3_card_a2_20261210_001/restore_K1.json)、[p3_card_p3pdua_20261210_001](../results/p3_card_p3pdua_20261210_001/put_K1.json) |
| OTA 風扇，16 窗（fan_off／fan_on／fan_off2，2 檔，20–40 cm） | 未偵測到：OFF→ON 全 range −0.08 dB、bin 6 +0.85 dB；漂移對照 +0.18／+0.41 dB | `results/P3PDUA_20261210_BOOT01_fan_rd`、`…_drift_rd`（標籤更正版在 ota_fan_20261210_001/drift_rd_relabeled） |
| OTA 風扇，64 窗（fan_on_g4_10cm_w64／fan_off_10cm_w64，4 檔，10 cm） | 未偵測到：bin 9 −7.87 dB 來自 OFF64 在 0 Hz 附近的漂移洩漏；全 range +0.27 dB | `results/P3PDUA_20261210_BOOT01_fan_g4_w64_rd` |
| OTA 分析整理 | 固定 bin 6／9 是同一段靜態平台（bin 4–9，差距 <1.5 dB）上的 argmax 跳動，與 N 無關；+840～+870 Hz 單邊 spur 與風扇無關；UART 在開機後才開始記錄；轉速未量測；ota-fan-rd 回歸 PASS | [REPORT.md](../results/ota_fan_20261210_001/REPORT.md)、[REGRESSION.json](../results/ota_fan_20261210_001/REGRESSION.json)、[STATIC_PROFILES.json](../results/ota_fan_20261210_001/STATIC_PROFILES.json) |

[交接](../results/rx_tracking_a2_impl_001/HANDOFF.md)

### 2026-12-10 晚　OTA 風扇 link budget 與漂移補償（離線，ota-fan-rd2）

輸入是上一節五場 OTA raw IQ（唯讀），沒有連板、沒有 RF。原 `scripts/ota-fan-rd` 未修改。

| 項目 | 結果 | 收據 |
|---|---|---|
| Link budget（4.9 GHz、d0 13 cm、VERT2450 3 dBi、σ 1e-4～1e-3） | 理論回波：10 cm 為 −23～−33 dBc，20–40 cm 為 −32～−53 dBc，理論上可偵測。原方法 ON−OFF 換算的帶內回波上限約 −54 dBc（64 窗，10 cm），比理論低 21–31 dB | [LINK_BUDGET.json](../results/ota_fan_rd2_20261210_001/LINK_BUDGET.json) |
| 要求的新方法（逐 slot 共同相位＋Hann＋中位數） | 相對原方法（tap 對齊），16 窗每格 +0.4～+2.9 dB、能量 +2.1～+2.6 dB；64 窗 −0.5～−0.7 dB。注入回波的「回波對底噪比」反而差 3.1／5.0 dB。ON−OFF 未超過漂移對照 | [REPORT.md](../results/ota_fan_rd2_20261210_001/REPORT.md)、[w16](../results/ota_fan_rd2_20261210_001/w16/ANALYSIS.json)、[w64](../results/ota_fan_rd2_20261210_001/w64/ANALYSIS.json) |
| 診斷方法 amp_slot（逐 slot 只扣振幅） | ON−OFF +3.3 dB（16 窗）、+4.8 dB（64 窗），超過對照；譜線在 ±124／±248 Hz 和 ±155～186 Hz。機制（扇葉回波，或振動／氣流造成的直達路徑相位調變）未定，不算偵測成立 | 同上 |
| spur | +868.7／+837.6 Hz 處理後仍在；跨 range 平坦、單邊、加性 | 同上 |
| 更正 | bin 4–9「平台」是每個 burst 的單一直達 tap 在 burst 間跳動（bin 2–10）後平均的結果；舊的固定 bin 數字（bin 9 −7.87 dB 等）受到混合影響 | REPORT「更正」一節；原收據不改 |

### 2026-12-10 晚　第二輪 OTA（P3PDUA_20261210_BOOT02）：人走動與風扇遮擋（實板收據＋離線分析）

- **實板範圍：** P3PDUA 卡、同一次開機（BOOT02），共 13 場 V3 OTA。
- **幾何與事件：** 見 [GEOMETRY_NOTE.md](../results/p3_lab_P3PDUA_20261210_BOOT02/GEOMETRY_NOTE.md)。走動與風扇場次都是 RX 天線直接接板，TX–RX 13 cm，0 dB，無放大器。
- **收據規則：** 同 12/10 第一輪，只收文字收據。
- **離線分析：** 只讀 raw IQ，沒有連板。

| 項目 | 結果 | 收據 |
|---|---|---|
| 場次 | 13 場，其中：<br>• 正常 7 場：SECONDS_LIMIT 6 場、diag OPERATOR_STOP 1 場；<br>• FAULT NO_IQ_OR_WINDOWS 5 場：延長線 1.56 m／0.5 m（直達路徑減弱、PSS 同步失敗，見更正）、鍋子太近各 0 burst，walk 第一次 26／46 完整，shield_r2 48／89 完整；<br>• fan_off_w64 在授權階段 Ctrl-C，未發射 RF。<br>正常場次有 36–48% 的 burst 為 PARTIAL | [REPORT §1](../results/ota_boot02_rd2_20261210_001/REPORT.md) |
| 人走動（OFF／WALK／OFF_b） | **偵測成立**。原方法下：<br>• 直達 tap ±31 Hz：+10.7 (+4.6, +13.6)／+10.5 (+4.8, +13.5) dB；<br>• 全 range：+2.9 (+1.0, +4.6)／+2.8 (+0.9, +4.5) dB；<br>• 對照 OFF→OFF_b：+1.1／+0.4 dB；OFF_b→WALK 與 FAULT 場次 WALK_r1 重現；<br>• 徑向速度在 1 bin 內（≤約 1.4 m/s，bin 中心 0.95 m/s）；<br>• new 方法 −1.4／−0.9 dB，被消去：中位數、同 tap 相位扣除、Hann 三者疊加 | [walk/ANALYSIS.json](../results/ota_boot02_rd2_20261210_001/walk/ANALYSIS.json) |
| 風扇遮擋（FAN_OFF／ON／BOOK／METAL） | **初步證據**。amp_slot ±155～186 Hz 四格合計：<br>• ON +8.6 (+7.3, +10.3)、BOOK +9.4 (+8.1, +11.0)、METAL +1.5 (−0.7, +3.1) dB；<br>• ON→METAL −7.2 dB；對照 −0.6～+0.9 dB；<br>• 全 range 不變，屬乘性調變；<br>• 原方法下 BOOK 比 ON 低 2.2 dB；<br>• 待驗證：轉速與 BPF = 5×RPM/60、換檔位 | [fan_block/ANALYSIS.json](../results/ota_boot02_rd2_20261210_001/fan_block/ANALYSIS.json)、[未截取版](../results/ota_boot02_rd2_20261210_001/fan_block_uncut/ANALYSIS.json) |
| shield_r2 截取 | 只用 burst 1–71（35 個）。依據：<br>• S_b 單一變點在 burst 72，+1.46 dB，p = 0.002，其他 9 場 p ≥ 0.08；<br>• burst 72 的全 range 非零能量為全場最高；<br>• 與紀錄「>60 s」相符 | REPORT §3 |
| ota-fan-rd2 V2 | 新增：<br>• `--allow-fault`（FAULT 預設拒收）；<br>• `--burst-range` 與理由；<br>• `--cells`／`--pairs` 逐格 bootstrap；<br>• 五種單步拆解方法；<br>• `per_burst` 與 `static_tap_changepoint`。<br>BOOT01 w64 與 lab V1 三份分析在共同場次逐值相同 | [scripts/ota-fan-rd2](../scripts/ota-fan-rd2) |
| 系統發現（改進項，未實作） | • 同步依賴直達路徑；<br>• 一個空 burst 即整場 FAULT（`window_census.inc:24`）在 OTA 下過嚴；<br>• ~~SMA 延長線疑似不導通（天線端是否 RP-SMA 待確認）~~（已被下方「12/10 更正」取代：延長線為標準 SMA、可導通）；<br>• 授權題「約 13 cm」寫死（`scripts/p3-session:80`），應改為參數 | REPORT §4 |

lab 當場產生的 `P3PDUA_20261210_BOOT02_{walk_rd,walk_drift_rd,walk_rd2,fan_rd2,fan_block_rd2}` 原樣保留。其中 walk_rd 與 walk_drift_rd 是固定 bin 9 的舊方法。[交接](../results/rx_tracking_a2_impl_001/HANDOFF.md)

**12/10 更正（BOOT02 延長線）**：使用者確認 BOOT02 的 SMA 延長線是標準 SMA（非 RP-SMA），其他人用它實驗可正常導通。off_w64（1.56 m）與 off_w64_r2（0.5 m）的 NO_IQ_OR_WINDOWS 改歸因於直達路徑減弱、PSS 同步失敗；0.5 m 就失敗表示 OTA 同步餘裕很小。「量導通／確認 RP-SMA」待辦刪除。REPORT.md 與 GEOMETRY_NOTE.md 已就地加註更正。

### 2026-12-10 晚　OTA 感測下一步：唯讀調查、小改動、A2 OTA Host build（全離線）

- **範圍：** 沒有連板、沒有寫 SD、沒有發射 RF，也沒有碰 UDP 10000–10002。只讀 BOOT01／BOOT02 收據與 raw IQ。
- **總報告：** [ota_next_20261210_001/REPORT.md](../results/ota_next_20261210_001/REPORT.md)

| 項目 | 結果 | 收據 |
|---|---|---|
| AGC 模式 | 沒有 Host 可設的固定增益或凍結模式。`0xB0016000`：bit31 使能（0＝直通 ×1）、bit[14:0] Vref；slv_reg1–3 未使用；套用的增益不可讀，收據也沒有記錄。以資料域逐 slot 振幅去除（amp_mean）替代，OFF 底降 6.7–8.2 dB，降到白雜訊底。逐 slot 振幅變動是緩慢的（相鄰 slot 相關 0.65–0.79），不像 AGC 每次重新鎖存造成的 | REPORT §2、[LEVELS_AND_GAPS.json](../results/ota_next_20261210_001/LEVELS_AND_GAPS.json) |
| OTA 缺窗 | 未開窗＝PSS 漏檢，占 1.3–2.8%（BOOK 5.2%）；92% 在 burst 內部，位置均勻；場內與 burst 位準無關。缺口兩側的窗只有靠近缺口的 symbol 被汙染（+8～+19 dB，約 330 個子載波、子載波 index 約 627），判斷是 0.7–2 ms 的外部窄頻干擾，來源未知。缺 IQ 的 burst（11–20%）全部同時有 ±32 tick 抖動 | [WINDOW_CENSUS.json](../results/ota_next_20261210_001/WINDOW_CENSUS.json)、REPORT §3 |
| A2 能否補窗 | 不能：candidate 就是原 PSS 偵測，沒有 candidate 就不發布窗。預期能消除 ±32／缺 IQ 這一類（OTA 未驗證）。OTA 預期缺窗率 1.3–2.8%（P3PDUA 現況 2.5–6.8%）。連續缺 3 窗在 K=2 會觸發 loss，可改用 K=4 | REPORT §3.4 |
| 同步餘裕 | OTA grid 位準比 conducted 低 13.9–14.1 dB。12/03 的 Vref A/B 顯示 conducted 下 AGC 有作用，推論 OTA 下增益頂在上限。PSS 入口約 141 codes，RTL 模型的低側失效在 90–100 codes，所以餘裕約 3–4 dB。BOOK −2.1 dB 時漏檢約 2.5 倍；0.5 m（−11.7 dB）全失敗。三者一致 | REPORT §4 |
| 改進分類 | 需改 PL 4 項（AGC 上限放寬最關鍵）、只需改 Host 4 項（另列 3 項無效）、只需離線分析 4 項，各附工作量估計，都沒有實作 | REPORT §5 |
| `--ota-geometry` | 新增於 p3-session 與 demo.py，寫進 RF_AUTH.json。不帶參數時題目與授權逐項不變 | [C6_AUTH_REGRESSION.json](../results/ota_next_20261210_001/C6_AUTH_REGRESSION.json) |
| ota-fan-rd2 V3 | amp_mean 列為正式方法（圖第三列、SUMMARY.tsv），適用於與直達路徑同 bin 的目標。BOOT02 三份分析重跑，ANALYSIS.json 數值 0 差異 | [REGRESSION.json](../results/ota_rd2_v3_regression_20261210_001/REGRESSION.json) |
| A2 OTA native | `results/a2_host_001/ota`，`decdd573…`。`--control` 與 `build.py --ota` 照原設定重建都等於 `native_ota`（`0cc781f7…`）。`demo.py --ota --image P3PDUA_A2` 選用這份 native。OTA shim 乾跑 PASS（001 因乾跑腳本缺欄位 FAIL，收據保留）。A2_ONBOARD.md 新增第 2B 節 | [A2_OTA_SHIM_DRYRUN.json](../results/a2_host_001/ota_dryrun_002/A2_OTA_SHIM_DRYRUN.json) |
| 風扇錄音 | 48 kHz、2 聲道，ON 31.47 s、OFF 30.53 s。只在 ON 出現的穩定峰值在 167.72 Hz（突出 24.7 dB、ON−OFF 33.0 dB），落在雷達 ±155–186 Hz 範圍內。若為 5 片葉的 BPF，約 2,013 RPM。結論：**相符** | [AUDIO_WELCH.json](../results/fan_audio_welch_20261210_001/AUDIO_WELCH.json) |

上一節「系統發現」裡的「授權題寫死約 13 cm」已由 `--ota-geometry` 處理。「一個空 burst 即整場 FAULT」仍未改，列在 REPORT §5 的 H-2。

### 2026-12-11　AGC／接收增益現況調查（唯讀）

- **範圍：** 沒有改 RTL、沒有開 Vivado、沒有連板、沒有發射 RF。只讀 RTL、XCI、app ELF（反組譯）、Host 原始碼，以及已提交的位準收據。
- **總報告：** [agc_gain_survey_20261211_001/REPORT.md](../results/agc_gain_survey_20261211_001/REPORT.md)

| 項目 | 結果 | 收據 |
|---|---|---|
| RTL | 增益為 Vref ÷（lane 0 最近 64 拍的 \|I\|+\|Q\|），Q8。上限 `0x7FF`（×7.996）寫死，下限 0。Vref 是 L1 的目標值，不是上限。輸出取乘積低 16 位、沒有飽和。I/Q 路徑只有 1 級（組合乘法進輸出暫存器），估計器約 30 拍（其中除法 25 拍）。slv_reg1–3 沒有接線 | REPORT §1 |
| OTA 是否頂到上限 | 幾乎確定（推論，未讀回）。conducted 所需約 8.0–8.9 倍，OTA 所需 39–45 倍，超出上限 13.9–15.0 dB；PSS 入口 126–144 codes，餘裕 2.0–4.1 dB。直接確認需鎖存 `agc_out`；不改 PL 可在 OTA 做 Vref 800→400→200 階梯，位準不變即代表頂到上限 | [ESTIMATE.json](../results/agc_gain_survey_20261211_001/ESTIMATE.json)、REPORT §2 |
| Vref／DSA／XM655 | 調 Vref 0 dB；DSA 實讀 0x1B，已是 0 dB 衰減（app 沒有呼叫 SetDSA）；XM655 HFB 路徑只有被動 balun，沒有可調增益 | REPORT §3、[SOURCES.json](../results/agc_gain_survey_20261211_001/SOURCES.json) |
| 新發現：QMC 增益 | 板上 app 已有 `setQMCsettings` 指令，Host 未使用。QMC 增益 ×[0, 2)，最多 +6.02 dB；13 cm 餘裕可由 2.0–4.1 dB 提高到 8.0–10.1 dB，0.5 m 仍失敗。只改 Host。app 傳入未初始化的 PhaseCorrectionFactor，上板需讀回驗證 | REPORT §3(d) |
| PL 最小改法（未實作） | 增益改 16 bit 無號 Q8；MAX_GAIN 放在 slv_reg1（寫 0 時等同 0x7FF）；16 bit 飽和；`agc_out` 鎖存讀回；DSP 內部加 3 級，延遲 +3 拍。預估 DSP +0、LUT +80–150、FF +150–250。全板 WNS 基線 +0.004 ns（最差在 ILA），能否收斂為 UNKNOWN | REPORT §4 |
| 建議順序 | DSA 讀回守門 → OTA Vref 階梯 → QMC ×2 → 外接 LNA（需授權）→ PL | REPORT §5 |

上一節「同步餘裕」與 [ota_next REPORT §5](../results/ota_next_20261210_001/REPORT.md) 的「DSA 已是 0 dB 下限」「改 Vref 無效」得到確認；「Host 可做的增益選項」多了 QMC 一項，前一份報告沒有列。

### 2026-12-11　AGC 回繞檢查、QMC ×2 安全條件、增益 CLI（離線）

- **範圍：** 不連板、不寫 SD、不發射 RF、沒有開 Vivado／XSim。只讀既有的 raw grid（12/09 conducted、12/10 BOOT01／BOOT02 OTA）。CLI 只在 loopback 模型上測試。
- **總報告：** [agc_wrap_qmc_20261211_001/REPORT.md](../results/agc_wrap_qmc_20261211_001/REPORT.md)

| 項目 | 結果 | 收據 |
|---|---|---|
| 回繞跡象 | 既有資料中沒有。conducted 368 窗、OTA 74,086 窗（3.61 G 個分量）：≥32000、≥16384、極性突變、類回繞全部為 0。grid 最大 \|v\| 為 3,424。OTA 的寬頻超量分成兩類：空窗 1,058 個；窄頻干擾符號 597 個，n90 ≤ 773、集中在子載波 610–630。單一回繞樣點的注入自測 3/3 被偵測到 | [WRAP_CHECK.json](../results/agc_wrap_qmc_20261211_001/WRAP_CHECK.json) |
| 峰值裕度 | 實測峰均比最大 4.67（PAPR 15.3 dB）。AGC 輸出端：OTA QMC ×2 為 25.9 dB、conducted 為 19.8 dB。增益頂在上限時，QMC ×2 下 ADC 分量到 −24.1 dBFS 就會回繞；OTA 現況離這個門檻 25.9 dB | 同上 `margins` |
| QMC ×2 結論 | 有條件安全：只限 OTA、映像為 P3PDUA／A2、DSA 讀回 raw 27、不外接 LNA、寫入後讀回、場後再讀回並 restore、事後 wrap_like = 0 | REPORT §0 |
| 增益 CLI | `runbooks/p3_p0/agc_gain.py` read／set／restore，每次寫入後讀回並寫收據。setQMCsettings 的未初始化相位參數處理：讀回找出變動的 block，明確寫 PHASE = 0，再讀回。conducted 拒絕 set。loopback 測試 23 項 PASS | [AGC_GAIN_CLI_TEST.json](../results/agc_wrap_qmc_20261211_001/AGC_GAIN_CLI_TEST.json) |
| 判讀工具 | `agc_gain_judge.py`（qmc／vref 兩種模式）：位準差、參考漂移、缺窗率、同步失敗、wrap 計數。用真實 run 的縮放副本測試，10 項 PASS | [AGC_GAIN_JUDGE_TEST.json](../results/agc_wrap_qmc_20261211_001/AGC_GAIN_JUDGE_TEST.json) |
| Runbook | OTA_FAN_FIRST.md 新增第 5 節 QMC ×2（QMC1 → QMC2 → QMC1）與第 6 節 Vref 階梯 | [OTA_FAN_FIRST.md](../runbooks/p3_p0/OTA_FAN_FIRST.md) |
| PL 設計備忘 | 未來工作（bistatic／MIMO 需要），不實作 | [AGC_PL_GAIN_FUTURE_MEMO.md](AGC_PL_GAIN_FUTURE_MEMO.md) |

**更正上一節：** 上一節「OTA 是否頂到上限」一列寫「不改 PL 可在 OTA 做 Vref 800→400→200 階梯」，這句**已被本節取代**。每場 session 的 preflight 都會把 AGC 字重寫成 `0x80000320`，所以用現有工具做不到；需要 OTA session 端支援在 preflight 之後覆寫 AGC 字，並重建 Host，這部分未實作、需授權。要判斷 AGC 是否頂到上限，改用 QMC ×1／×2／×1 的 A/B：頂到上限時位準約 +6 dB，在範圍內時約 0 dB。上一節「建議順序」中的 Vref 階梯，相應延到 QMC ×2 之後。

**追加（12/11）：時域注入自測。** 上表「回繞跡象」一列所說的注入自測，原本是在頻域 grid 上用解析式注入。現已補做時域注入：在 491.52 MS/s 注入回繞，經 8 倍降採樣（理想低通與 193 tap FIR 兩種替代）、去 CP、FFT 2048，再交給原封不動的 `check()`。閉環誤差 −60.7 dB（FIR）。
- FFT 視窗內的單點 −65536：conducted、OTA、OTA 加 QMC ×2 都是 108／108 判為類回繞，超量與頻域注入相差 ≤ 0.14 dB。
- 落在 CP 內（7.3%）：不進 grid。
- 最保守的孤立尖峰 −32768 在 OTA 加 QMC ×2 時：77／108 判為類回繞；其餘 31 點的超量為 6.0–6.4 dB，被計入干擾符號。因此 QMC2 那一場還應比較 `interference_symbols`。

詳見 [REPORT §6](../results/agc_wrap_qmc_20261211_001/REPORT.md)、[TIMEDOMAIN_INJECTION.json](../results/agc_wrap_qmc_20261211_001/TIMEDOMAIN_INJECTION.json)。

**追加（12/11）：判讀工具的干擾符號 WARN。** `agc_gain_judge.py` 的 qmc 模式新增一項比較：QMC2 那一場的 `interference_symbols`，對照兩場 QMC1 依窗數換算後的平均。超過 2 倍，或多 3 個以上，就判 WARN。
- WARN 寫進收據的 `warnings`／`interference`，並附上被標記符號的清單；
- 判定與結束碼都不受影響（使用者決定：不作 FAIL 閘門）；
- 測試 14 項 PASS：[AGC_GAIN_JUDGE_TEST_002.json](../results/agc_wrap_qmc_20261211_001/AGC_GAIN_JUDGE_TEST_002.json)；
- runbook 第 5 節補充了 WARN 出現時的判讀方式。

詳見 [REPORT §7](../results/agc_wrap_qmc_20261211_001/REPORT.md)。

## 2026-12-11 OTA live demo（Host 端）— results/ota_demo_001

目標：老師報告的 live demo 改在 OTA 下進行，同一條鏈路同時顯示解碼影像與感測結果。只改 Host；未連板、未發射 RF、未改 PL／BOOT。

- **入口**：`scripts/demo-day --mode ota --ota-geometry "…"`，離線預演用 `--mode ota-offline`。
  - 流程：記錄器 → conducted gate → 換線確認（`SWAP.json`）→ 獨立 V3 OTA demo（`demo.py --ota --ota-demo`，手機相機）→ Serve。
  - OTA 授權照舊在終端互動回答。
  - 手冊：[runbooks/p3_p0/OTA_DEMO.md](../runbooks/p3_p0/OTA_DEMO.md)。
- **空 burst**：只在 OTA demo 生效。
  - 一個零 stamp、零 IQ 的 burst 標 DEGRADED 並繼續；連續 N 個（預設 10）就以 `CONSECUTIVE_EMPTY_BURSTS` 正常結束。
  - 收據逐筆記錄（native 與 Host 各一份清單）。
  - 新 native 放在新目錄：`native_p3pdua` d551b068…、`native_a2` 0d2d9499…。控制組重建與原 native 逐 byte 相同；原 native 不改。
  - ota_run 與 conducted 注入空 burst，仍然 `FAULT NO_IQ_OR_WINDOWS`。
- **Dashboard**：OTA 場次主頁四格（影像、RD、Doppler 瀑布圖、星座），CFR 等收進「診斷」；conducted 版面不變。
  - RD 有三種模式：原始、MTI、MTI＋amp_mean，預設最後一種。
  - 處理直接呼叫 ota-fan-rd2 的同名方法。
- **數值比對**：與 ota-fan-rd2 V3 的 BOOT02 walk／off 結果，最大差 ≤ 1.4e-14 dB。
- **截圖**：
  - 走動時 ±31 Hz 在底噪以上 +45 dB；
  - 無人時（預設模式）+1 dB，瀑布圖 60 列中 4 列淡淡超過色階底；
  - 只用 MTI 時，無人也有約 +20 dB 的漂移洩漏。
- **時間**：dashboard 每個 burst 處理約 5 ms（16 窗）、21 ms（64 窗）。實板 SENSE burst 約 0.15 s（16 窗）、0.46 s（64 窗）。
  - 建議預設 64 窗：16 窗的 Doppler bin 為 124 Hz，±31 Hz 看不到。
  - 64 窗下影像間隔估計約 2.4 s，尚無實板量測。
- **乾跑與回歸**：demo-day ota-offline 乾跑（相機、2 個注入空 burst）16 項 PASS；conducted test-demo-day normal PASS。
- **既有問題**：demo_prep_003 的 test_dashboard 自 44c6adda 起就失敗（fixture 缺 TDM_CONFIG），不是本輪造成的。

詳見 [REPORT](../results/ota_demo_001/REPORT.md)。

### QMC ×2 跨 session 保留性（2026-12-11，靜態分析，離線）
- **結論**：`agc_gain.py` 設定的 QMC 會跨 session 保留，只有 app 重新開機才會被 `XRFdc_Reset` 清除。依據是 app 75bc63fc 的呼叫圖、BOOT02 pcap 中 13 次 session 開始都沒有寫 RFDC，以及 block design 的 reset 接線。這一點還沒有上板讀回，板上狀態仍是 UNKNOWN。
- **上板確認**：沿用 OTA_FAN_FIRST §5 QMC A/B 的 `after_qmc2_run.json`。
- **demo 改法**：OTA_DEMO.md 列出 A（只改 demo-day，`--qmc-gain` 限 OTA，寫入後讀回、收尾 restore）與 B（改 native，fail-closed）。兩者都還沒有實作，等 A/B 結果再決定。

詳見 [FINDINGS](../results/ota_demo_001/qmc_persistence_001/FINDINGS.md)。

## 2026-12-14 OTA demo CRC 失敗政策（Host 端）— results/ota_crc_policy_001

層級：離線 shim；以 12/14 OTA 場次 `…_1797250713199324403` 的 Burst 3 原始 IQ 注入，由正式解碼器判定。未連板、無 RF，不等於上板資格。

- 單筆失敗（COMM 1、4）：繼續到 SECONDS_LIMIT，28/30 張發布。
- 連續失敗：連 4 筆後通過，不停場；再連 5 筆，於第 5 筆停場，終因 CONSECUTIVE_CRC_FAILURES。
- conducted 與 ota_run：第一筆失敗即 FAULT CRC_FAILURE，行為不變。

詳見 [REPORT](../results/ota_crc_policy_001/REPORT.md)。

## 2026-12-14 OTA lab：QMC A/B、風扇換檔、A2 OTA、demo 兩場（實板收據＋離線分析）

層級：實板 OTA，四次開機（P3PDUA 三次、A2 一次），BOOT_GATE 全部 PASS。每種條件多為單場。總結與逐目錄清單：[LAB_20261214_SUMMARY](LAB_20261214_SUMMARY.md)；分析：[lab_20261214_analysis_001](../results/lab_20261214_analysis_001/REPORT.md)。

- QMC ×2：`CLAMP_CONFIRMED`，+5.97 dB，SNR 不變。30 cm（QMC ×2、RX 經約 2 m 延長線）FAULT `NO_IQ_OR_WINDOWS`。
- 風扇：1 檔雷達 88.3／錄音 89.4 Hz，4 檔 164.8／164.8 Hz。1 檔是把頻帶由 100–400 放寬到 60–400 Hz 之後才相符。
- 干擾：路由器 2.4 GHz ch6，推論經 ADC 交錯鏡像落到 4894.6 MHz；不是二次諧波。
- A2 OTA：缺 IQ 由 P3PDUA 的 15.0% burst 降到 0；人走動 +8.9 dB（7.3–10.4）。`_a2_off_w64_r2` 為 FAULT，不採用。
- demo BOOT01：第一筆 COMM CRC 失敗停場。demo BOOT02：300 秒跑滿，JPEG 101、RD 103、DEGRADED 43、CRC 失敗 0/101。
- 更正：BOOT02 天線實際為水平平放，不是收據寫的垂直（[GEOMETRY_NOTE](../results/p3_lab_20261214_P3PDUA_boot2/GEOMETRY_NOTE.md)）。

## 2026-12-15 OTA lab：天線 A/B、demo BOOT01–04 與同一次開機的 demo.py 備援場（實板收據＋離線分析）

層級：實板 OTA，P3PDUA `af817d3b`，沒有換卡。三次開機有發 RF（AB01、BOOT01、BOOT04），BOOT_GATE 都 PASS。總結：[LAB_20261215_SUMMARY](LAB_20261215_SUMMARY.md)；分析：[lab_20261215_analysis_001](../results/lab_20261215_analysis_001/REPORT.md)。

- 天線 A/B（同一次開機，垂直→水平→垂直）：水平時干擾強度低約 7 dB，比例（4.3–5.4%）與訊號不變。12/14 的「低約 21 dB」更正為約 7 dB。
- demo BOOT01：鏈路比 AB01 弱 5–8 dB，PSS 大量漏檢，FAULT `DRAIN_TERMINAL_COUNT_OR_TIMEOUT`（首窗晚於 25 ms，不是 Host 上傳延遲）。BOOT02、BOOT03 沒開到機；BOOT04 授權打錯字，沒有 RF。
- BOOT04 m1（同一次開機直接用 demo.py，偏離 demo-day 手冊）：300 秒，JPEG 110、RD 106、CRC 0/110、DEGRADED 7（只缺 IQ）、未開窗 0%、發布間隔 2.61／3.35 s。
- dashboard 重播：m1 最後 61 秒的 WebP 動畫；JPEG 只保留最後 8 張。

## 2026-12-15 demo-day A2 TRACK 自動化與 `--keep`（離線）

- [a2_track_demo_day_001](../results/a2_track_demo_day_001/REPORT.md)：`scripts/demo-day` 在 A2 OTA 下自動執行 TRACK 授權題與 read OFF、set ON、read ON，並新增 `--keep`／`--renewals` 磁碟預算。
- 離線結果：
  - A2：正常、拒答、UDP 占用三個情境都 PASS；
  - P3PDUA：`ota-offline` 回歸兩項 PASS。`DRYRUN_P3PDUA_DEFAULT` 的 FAIL 是 driver 的檢查寫錯，收據保留，以 `_r2` 取代；
  - conducted 的 offline：decline、udp-busy、normal 三項都 PASS。
- 沒有上板、沒有 RF。

## 2026-12-15 A2 BOOT02（無螢幕錄影）與三場比較（離線）

- 實板場次：[A2 BOOT02 SUMMARY](../results/p3_lab_20261215_P3PDUA_A2_boot2/SUMMARY.md)、`tdm3_ota_demo_p3_lab_20261215_P3PDUA_A2_boot2_1797343449987533520`。300 s，JPEG 115、RD 118、CRC 失敗 1/116（#209）、DEGRADED 6，TRACK Δ misses 6、losses 0、early 129、late 24，發布間隔 2.52 s。
- 離線分析：[lab_20261215_a2_boot2_analysis_001](../results/lab_20261215_a2_boot2_analysis_001/)；結論寫在 [LAB_20261215_SUMMARY §8.6](LAB_20261215_SUMMARY.md#86-a2-boot02無螢幕錄影)。
  - 三場用同一套 compare.py 比較（m1、A2 BOOT01 有錄影、A2 BOOT02 無錄影）。A2 本身不慢：BOOT01 多出的 0.9 s 是同步寫入等待，BOOT02 沒有出現；主機磁碟計數顯示 BOOT01 有來自程式以外的寫入負載。
  - DEGRADED 6 = 未開窗 5 個 burst（共 6 窗，等於 TRACK misses Δ）＋ CRC 1。#209 是干擾窗（第 2 窗 14 個符號全被蓋住，帶內高出約 21 dB）；CRC 容錯路徑行為正確。
- `secret_scan.py` 改為 fail-closed（NOT_SCANNED，exit 3），新增 `test_secret_scan.py`，11 項 PASS。
- 沒有上板、沒有 RF。

## 2026-12-16 demo-day 彩排：A2 BOOT01–03，續期 yes 路徑首次實板（實板收據）

層級：實板 OTA，P3PDUA_A2 `9a90142c`，沒有換卡、沒有寫 SD。總結：[LAB_20261216_SUMMARY](LAB_20261216_SUMMARY.md)。

- BOOT01：gate FAIL，導頻 SNR 中位數 12.50 dB、EVM 最大 29.37%，和 12/03 P3PDU BOOT03 同型。
- BOOT02：S4 授權被拒，`PROCEDURE_STOP`，pcap 0 封包，沒有 RF。
- BOOT03：gate PASS 25.48 dB，TRACK pre／set／post PASS。OTA demo 600 秒（300＋續期 300），JPEG 239、RD 240、CRC 0/239、DEGRADED 2（未開窗 2 窗，等於 TRACK misses Δ），發布間隔 2.474／3.120 s，`SECONDS_LIMIT`，Serve RESTORED，磁碟峰值 84.6%。[V3](../results/tdm3_ota_demo_p3_lab_20261216_P3PDUA_A2_boot3_1797429635156173760/) · [SUMMARY](../results/p3_lab_20261216_P3PDUA_A2_boot3/SUMMARY.md)
- 續期：第 1 次 `yes` 生效（`renew_1.json`、`accepted_1.json`，native 確認 53 ms），是 OTA demo-day 續期第一次在實板生效。第 2 次提示有出現，但沒有 `declined_2.json`，答 no 的路徑尚未驗證。

## 2026-12-16 P3PDUA_A2 實作與 XSim 證據盤點（離線）

- [HW_EVIDENCE_INVENTORY_20261216](HW_EVIDENCE_INVENTORY_20261216.md)（Codex 撰寫）：A2 routed DCP、bitstream、BOOT 封裝、資源、時序、CDC、DRC 與三組 XSim 的路徑、SHA 和可引用數字，供論文引用。
- 收錄前核對：文中 125 個路徑都存在；BOOT、bit、routed DCP、util.rpt、route_timing.rpt 與兩份封存測台的 SHA 相符；資源、WNS／WHS、DRC、CDC Critical、繞線數字與報告原行一致。功耗沒有報告；文末的 Vivado 補報告指令為未執行的草稿，執行前需另行授權。
- 沒有開 Vivado、沒有上板。

## 2026-12-17 評估「demo 當天只在場次結束時 fsync 一次」（loopback A/B，離線）

- 報告：[fsync_eval_20261216_001](../results/fsync_eval_20261216_001/REPORT.md)。只做評估，未改原始碼。
- 呼叫點盤點：native N1–N11、Python P1–P12，次數與時間取自 12/16 BOOT03 實板 trace。native fsync 每張 JPEG 合計 767 ms，全部是序列阻塞；其中 RF_RESERVATIONS（triggerTX 前）占 0.28 s。
- loopback A/B（A1、B1、A2、B2，A2 OTA native、64 窗、--keep 1000、sense-every 1、upload-period 1.0、jpeg-tbs 1）：
  - JPEG 發布間隔：嚴格模式 1.637 s，fsync 變成空操作後 0.484 s（−1.153 s）。
  - image age：3.816 s → 1.187 s。
  - 磁碟忙碌度：72% → 5%。
  - 四場 SHA256SUMS 與逐事件核對全部 PASS，CRC 0 次失敗。
- B 組的發布期只有 77 秒：150 秒的 SENSE／COMM 預算提前用完。
- 建議 12/23 照現有版本跑。實板生效需要重建 native，因為 physical 模式拒絕 LD_PRELOAD，改動範圍是 4 個檔加一次重建，超過決策規則的範圍。
- 沒有上板、沒有 RF、沒有 sudo，沒有動 tailscale serve。

## 2026-12-17 fsync 延後寫入：C、D 組補充量測（loopback，離線）

- 報告：[fsync_eval_20261217_001](../results/fsync_eval_20261217_001/REPORT.md)。未改原始碼，用外部 sitecustomize／LD_PRELOAD 選擇性攔截 fsync。
- 六場依 C1、A1、D1、A2、C2、D2 交錯，每場 300 秒，參數同 12/16：
  - 發布間隔平均：A 1.624 s，C（只有 Python 跳過，保留續期／STOP／授權）0.782 s（−0.842 s），D（另加 native，保留 RF 帳本／授權）0.580 s（−1.044 s）。
  - image age 平均：3.683 → 1.842（C）、1.357 s（D）。
  - 六場 SHA256SUMS 與逐事件核對全部 PASS，CRC 0 次失敗。
- 選出的最小改法：C 版本，只改 Python，不重建 native。檔案放法（新檔，或在原檔加參數）等使用者決定，之後才開始改程式。
- 續期 yes／no、STOP、授權消費的保留規則在 loopback 沒有觸發，只用測試檔驗證過。
- 前後核對：現有 native（`0d2d9499…`）、demo-day、demo_prep_003/demo.py 的 SHA 與 demo-day 參數定義都沒變。沒有上板、沒有 RF、沒有 sudo，沒有動 tailscale serve。

## 2026-12-17 延後寫入（C 版本）實作與 loopback 驗證（離線，12/23 demo 不使用）

- 報告：[deferred_sync_impl_20261217_001](../results/deferred_sync_impl_20261217_001/REPORT.md)；使用說明 [DEFERRED_SYNC_NOTES](../runbooks/p3_p0/DEFERRED_SYNC_NOTES.md)。
- 新增 `results/demo_prep_004/demo.py`、`scripts/demo-day-deferred`，參數 `--deferred-sync` 預設關閉。現有的 demo-day、demo_prep_003/demo.py、native 一行都不改，SHA 鎖在測試裡。單元測試 24 項全部通過。
- loopback ota-offline 300 秒，現有 demo-day（E2）對新模式（N3）：
  - 暖態發布間隔 1.628 → 0.725 s；image age 3.681 → 1.694 s。
  - CRC 0／180 對 0／300；demo-day 的 SHA256SUMS（27 檔）、量測端 SHA256SUMS、逐事件核對全部 PASS。
- 續期 yes、續期 no、STOP 在 loopback 觸發，`DURABILITY.json` 與 Telemetry 都確認是真的 fsync。授權消費只在實板由 native 執行，native 沒有改。
- 抓到並修正一個 bug（N2：V3 指令防護比對錯對象，V3 沒有啟動，也沒有 RF），已加回歸測試。中止的 E1 和失敗的 N2 都保留。
- 前後核對：native 目錄 17 檔、demo-day、demo_prep_003/demo.py 的 SHA 與 demo-day 參數定義都沒變。沒有上板、沒有 RF、沒有 sudo，沒有動 tailscale serve。

## 2026-12-17 註記：demo_day_shim_20261217_P3PDUA_A2_boot1–4 都是 ota-offline loopback（不是實板）

- 12/17 延後寫入驗證（[deferred_sync_impl_20261217_001](../results/deferred_sync_impl_20261217_001/REPORT.md)）期間，demo-day 和 demo-day-deferred 以 `--mode ota-offline` 產生了下列目錄。
  - 目錄名稱是 `demo_day_shim_20261217_P3PDUA_A2_boot1`–`boot4`。demo-day 離線時用 `demo_day_shim_` 前綴，實板時才用 `p3_lab_`；12/17 沒有任何 `p3_lab_20261217_*` 目錄。
  - 名稱裡的 `boot1`–`boot4`、SUMMARY 裡的 `SHIM_20261217_BOOT01`–`04`，只是 demo-day 的場次編號，不代表實板開機。
- **全部沒有 RF、沒有上板、不是實板開機，也不是實板 gate 結果。**
  - SUMMARY 的「gate PASS」是離線評分，對象是封存的 S4（`p3_lab_20261208_P3PDUA_boot1/BOOT_GATE/S4`），`rf_operations=0`。
  - native 是 OFFLINE_SHIM。
  - A2 TRACK 連的是 `test_a2_track.py` 的 loopback 模型。
- **對應的場次：**

| boot 目錄（results/） | 場次 | 入口 | V3 目錄（results/） | 結果 |
|---|---|---|---|---|
| `demo_day_shim_20261217_P3PDUA_A2_boot1` | E1 | 現有 `scripts/demo-day` | 沒有建立（`…boot1_1797492881542235385` 只是預定路徑） | 中止：驅動沒回答 S4 題目，送 SIGINT，S4: SIGINT |
| `demo_day_shim_20261217_P3PDUA_A2_boot2` | E2 | 現有 `scripts/demo-day` | `tdm3_ota_demo_demo_day_shim_20261217_P3PDUA_A2_boot2_1797492978451149636` | COMPLETE，SECONDS_LIMIT，JPEG 180 |
| `demo_day_shim_20261217_P3PDUA_A2_boot3` | N2 | `scripts/demo-day-deferred --deferred-sync` | 沒有建立（`…boot3_1797493312252453283` 只是預定路徑） | 失敗：V3 指令防護的 bug，V3 沒有啟動，已修正 |
| `demo_day_shim_20261217_P3PDUA_A2_boot4` | N3 | `scripts/demo-day-deferred --deferred-sync` | `tdm3_ota_demo_demo_day_shim_20261217_P3PDUA_A2_boot4_1797493362416656405` | COMPLETE，SECONDS_LIMIT，JPEG 300 |
| （沒有 boot 目錄） | S1 | 直接跑 `results/demo_prep_004/demo.py --deferred-sync`，沒有經過 demo-day | `deferred_sync_impl_20261217_001/runs/S1_renew_yes_no_stop/session` | 續期 yes／no、STOP 核對 PASS |

## 2026-12-21 延後寫入實板 A/B：A2 BOOT01–03，續期 no 路徑首次實板（實板收據）

層級：實板 OTA，P3PDUA_A2 `9a90142c`，沒有換卡、沒有寫 SD。

- **報告：**[deferred_sync_board_20261221_001](../results/deferred_sync_board_20261221_001/REPORT.md)。總結：[LAB_20261221_SUMMARY](LAB_20261221_SUMMARY.md)。
- **共同條件：**
  - K1：`p3_card_a2_ota_20261215_001/put_K1.json`。
  - 天線：雙 VERT2450 直接接板約 13 cm，水平平放。
  - 參數：`--seconds 300 --upload-period 1.0 --keep 1000 --renewals 1`。
- 三場的開機目錄 `sha256sum -c` 都 PASS。
- **場次：**
  - **BOOT01（嚴格，`scripts/demo-day`）：**gate PASS 26.52 dB，TRACK PASS。300 秒，JPEG 111、RD 118、CRC 1/112、DEGRADED 21/234。暖態發布間隔 2.612／3.426 s，fsync 1,681 ms/JPEG，`SECONDS_LIMIT`，Serve RESTORED。續期答 no，留下 `declined_1.json`。[V3](../results/tdm3_ota_demo_p3_lab_20261221_P3PDUA_A2_boot1_1797850074145473252/) · [SUMMARY](../results/p3_lab_20261221_P3PDUA_A2_boot1/SUMMARY.md)
  - **BOOT02（`scripts/demo-day-deferred --deferred-sync`）：**gate PASS 25.63 dB。**手機沒連上**，JPEG 0，RF 17.5 秒（SENSE 17、1,088 grids）後操作者按停止，**`DASHBOARD_STOP`，不納入比較**。收尾 syncfs PASS，STOP 的保留規則觸發一次。[V3](../results/tdm3_ota_demo_p3_lab_20261221_P3PDUA_A2_boot2_1797851847051438996/) · [SUMMARY](../results/p3_lab_20261221_P3PDUA_A2_boot2/SUMMARY.md)
  - **BOOT03（`scripts/demo-day-deferred --deferred-sync`）：**gate PASS 28.59 dB，TRACK PASS。300 秒，JPEG 182、RD 189、CRC 4/186、DEGRADED 42/376。暖態發布間隔 1.609／2.406 s，fsync 476 ms/JPEG，`SECONDS_LIMIT`，Serve RESTORED。DURABILITY syncfs PASS 0.053 s。續期答 no，留下 `declined_1.json`。[V3](../results/tdm3_ota_demo_p3_lab_20261221_P3PDUA_A2_boot3_1797852289800172034/) · [SUMMARY](../results/p3_lab_20261221_P3PDUA_A2_boot3/SUMMARY.md)
- **不能歸因：**各場只跑一次、OTA、通道不受控，差異不能歸因到延後寫入。
- 12/23 demo 仍然使用 `scripts/demo-day`。

## 2026-12-23 Joint V1 實作與 loopback 驗證（loopback，不是實板）

層級：離線與 loopback。native 是 OFFLINE_SHIM（`rx_source='identity'`），沒有 RF、沒有上板、沒有 sudo，PL 與韌體沒改。

- **報告：**[joint_v1_impl_20261223_001](../results/joint_v1_impl_20261223_001/REPORT.md)；雜湊 [SHA256SUMS.txt](../results/joint_v1_impl_20261223_001/SHA256SUMS.txt)。依據 [joint_grid_feasibility_20261223_001](../results/joint_grid_feasibility_20261223_001/REPORT.md)。
- **新檔：**
  - `results/demo_prep_005/`：native_joint（`ed0f0b9a82fcf252…`）、Host 與 viewer。
  - 入口 `scripts/demo-day-joint`：只接受 `--mode ota-offline`。
  - `scripts/demo-day`、demo_prep_003／004、`ota_demo_001/native_a2` 的 SHA 都沒變。
- **A/B（各 300 s，producer 1.0 s）：**暖態影像間隔中位／平均／p95。
  - T1 tdm：1.686／1.732／2.213 s，RD 0.573 Hz。
  - J1 joint：1.641／1.620／1.974 s，RD 0.621 Hz。
  - T2 tdm：1.704／1.749／2.156 s，RD 0.565 Hz。
  - J2 joint：1.637／1.621／1.984 s，RD 0.619 Hz。
  - 四場 CRC 失敗 0，DEGRADED 0。
- **其他場次：**
  - 負向案例 N1–N7 全部 PASS，都在扣 RF 額度前被擋下，其中 N7 是拿上一個 burst 的波形當 RD 參考。
  - INJ：rd_state 與 comm_state 分開記錄。
  - CRC5：連續 5 次 CRC 失敗後停止。
  - RENEW：續期 yes／no 與 SIGINT 都正常。
  - 測試 12／12 通過。
- **C（正式 MATLAB worker，只讀 12/14 A2 原資料）：**
  - OFF：w1 通過 118／120，和 crc.tsv 120／120 一致。
  - WALK：w1 通過 118／120，和 crc.tsv 119／120 一致；不一致的是 B38（正式 worker 判通過，參考判失敗）。
- **磁碟上限：**joint 300 s＋續期 1 次，每個 burst 保留 64 窗原始資料，上限 11,142 MiB。
- **DJ1 目錄：**`results/demo_day_shim_20261223_P3PDUA_A2_boot1` 與 `results/tdm3_ota_demo_demo_day_shim_20261223_P3PDUA_A2_boot1_1798020857464085074` 是 12/23 的 `demo-day-joint --mode ota-offline` loopback 場次（120 s，rc 0），不是實板開機。

## 2026-12-23 Joint V1 上板入口：RF_AUTH 記錄 joint、開放 conducted 與 OTA（loopback，不是實板）

層級：離線與 loopback（OFFLINE_SHIM），沒有 RF、沒有上板、沒有 sudo，PL 與韌體沒改。

- **報告：**[joint_v1_board_entry_20261223_001](../results/joint_v1_board_entry_20261223_001/REPORT.md)；雜湊 [SHA256SUMS.txt](../results/joint_v1_board_entry_20261223_001/SHA256SUMS.txt)。
- **改動：**
  - native_joint2（`aaa79f1e…`）在 authorize() 第一步核對 RF_AUTH 的 `joint`（P3_JOINT_V1、1 TB、64 次）與 config，不符時 `P3C_STOP_BEFORE_BOARD: JOINT_AUTH_MISMATCH`；另接受 PHYSICAL_CONDUCTED。
  - `demo_prep_005/joint_authorize.py`：joint 的授權問題用 BOARD_AUTH_DRAFT §2 文字；tdm 沿用 `scripts/p3-session`。
  - `scripts/demo-day-joint` 開放 `--mode conducted|ota`；viewer 的「SENSE burst」字樣依排程顯示。
- **測試 20／20 PASS：**
  - 授權不一致的四種組合都在預留前被擋下；writer 文字與草稿逐字相同。
  - SENSE 配額用完時正常結束（Q_SENSE、Q_JOINT）。
  - COMM 配額在 V3 上限（COMM = 秒數）下到不了：Q_COMM 30／40、Q_COMM2 37／40；改成 COMM 12 時被 native `V3_TIME_AND_ROLE_BOUNDS` 拒絕。這部分只有單元測試涵蓋。
  - demo-day-joint 四場（joint／tdm × ota-offline／offline）SHA256SUMS rc 0。
- **A/B（n=3，300 s）：**joint 對 tdm 的影像更新率為 +14.1%、+6.3%、+10.0%（T1 有負載干擾），RD 頻率為 +14.6%、+6.7%、+11.6%。六場 CRC 失敗都是 0。
- **分段分析定義已固定：**[segment_rd.py](../results/joint_v1_board_entry_20261223_001/scripts/segment_rd.py)（`985f01c2…`）。用 12/14 的 229 個 burst 重現 8.939 dB，PASS。
- **loopback 場次目錄（不是實板開機）：**
  - `results/demo_day_shim_20261223_P3PDUA_A2_boot2`～`boot6`，以及對應的 `results/tdm3_*_demo_day_shim_20261223_P3PDUA_A2_boot{2..6}_*`。
  - boot2 是 DJ1 那場 MATLAB encoder 崩潰（`malloc(): unaligned tcache chunk detected`），已保留；boot6 是重跑。

## 2026-12-22 實板 A2 OTA 兩次開機（實板收據；2026-12-23 補登）

- **總結：**[LAB_20261222_SUMMARY.md](LAB_20261222_SUMMARY.md)，只依收據寫成。入口是 `scripts/demo-day --mode ota --image P3PDUA_A2`，K1 `09b701de…`。
- **BOOT01：**品質關卡 FAIL（pilot SNR 13.68 dB、EVM max 23.55%），停在 S4，沒有進到 V3。
- **BOOT02：**品質關卡 PASS（26.57 dB、EVM 5.27%）；V3 300 s：
  - SENSE 121／COMM 118、JPEG 108、RD 121、CRC 失敗 3／111、DEGRADED 24／239。
  - 暖態發布間隔平均 2.549 s；續期在截止前 40.5 s 拒絕。
  - SHA 29 檔 OK，Serve RESTORED。

## 2026-12-22～23 離線分析目錄補登（只讀既有資料，不是新實板）

- [thesis_evidence_audit_20261222_001](../results/thesis_evidence_audit_20261222_001/REPORT.md)：碩論實驗證據現況稽核（rev5，實板資料至 12/21）。
- [delay_origin_offline_20261222_001](../results/delay_origin_offline_20261222_001/REPORT.md)：以每個 burst 的直達路徑為延遲原點；小數對齊沒有改善走動與靜止的 Doppler 對比（兩個 95% 區間都含零）。
- [delay_origin_offline_20261222_002](../results/delay_origin_offline_20261222_002/REPORT.md)：延遲原點的時脈格與距離偏側；1 拍最吻合，缺同時基的 TX 起點與 RX 開窗時間，不能逐筆確認。
- [joint_grid_feasibility_20261223_001](../results/joint_grid_feasibility_20261223_001/REPORT.md)：同一張 grid 兼作通訊與感測的可行性；12/14 frame101 窗 14,898／15,343 通過 CRC，全頻帶 WALK 對 OFF 為 8.94 dB。這份是 Joint V1 的依據。
- 只 commit 報告、腳本和小型表格；單檔超過 1 MB 的檔案與原始資料不加。

## 2026-12-24 demo-day-joint：開機門檻 profile（weak-atten）與同一次開機連續多場（loopback，不是實板）

層級：離線回算與 loopback（ota-offline），沒有 RF、沒有上板、沒有 sudo。

- **報告：**[gate_profile_weak_atten_20261224_001](../results/gate_profile_weak_atten_20261224_001/REPORT.md)。
- **`--gate-profile standard|weak-atten`：**
  - `demo_prep_005/boot_gate_profile.py` 原樣載入 `runbooks/p3_p0/boot_gate.py`（SHA 釘選），只換門檻並在收據記 profile。
  - 回算 30 個既有 gate：standard 與原程式完全相同，與舊收據相差 ≤ 1e-9。weak-atten 下：
    - 12/24 BOOT02、03、05 為 PASS；
    - 12/16 BOOT01、12/22 BOOT01 為 FAIL；
    - 其餘 25 個仍是 PASS。
  - 舊收據未改。
- **`--sequence joint,tdm,joint`（只限 ota／ota-offline）：**
  - 一次 gate、一次 TRACK ON、一次換線，接著每場是獨立的 V3。
  - 場間依序：確認 RX 已關、TRACK 讀回 ON K=2、問「準備第 N 場」。
  - 任何一場 FAULT、RX 沒關或 TRACK 讀回不符，就停止後續場次並提示斷電。
- **loopback 測試：**10／10 PASS；12/23 的 test_joint2 回歸 20／20。
  - 三場各 60 s 完整跑完。
  - 第 2 場前答 no 時正常收尾。
  - 第 2 場 FAULT 時第 3 場沒有開始。
  - 手機每場都經 8443 重新配對，前一場的 token 回 401。
- **loopback 開機目錄（不是實板）：**`results/demo_day_shim_20261224_P3PDUA_A2_boot1`～`boot9`，以及對應的 `results/tdm3_ota_demo_demo_day_shim_20261224_*`。

## 2026-12-24 九次開機（A2，conducted 與 OTA，joint V1 首次上板）

層級：實板。conducted 為 BOOT02–04；OTA 為 BOOT05–09（gate 在 conducted 下做完再換線）。總結：[LAB_20261224_SUMMARY.md](LAB_20261224_SUMMARY.md)。

- **BOOT01：**USB-UART 未接，recorders 階段失敗，gate 沒有執行。
- **BOOT02、03、05：**standard gate FAIL（21.76／22.42／21.70 dB）；weak-atten 回算為 PASS，收據維持 FAIL。
- **BOOT04：**conducted tdm 300 s，CRC 0／174。實際是無衰減器直連（授權題答 10 dB），見開機目錄的 OPERATOR_TOPOLOGY_CORRECTION.md；不和 10 dB 場次比較。
- **BOOT06：**weak-atten，`--sequence joint,tdm,joint`，三場完成。操作者隨意走動、開風扇、第 1 場轉過天線，不可用於走動／靜止比較。
- **BOOT07：**joint、tdm 兩場完成。B−(A∪C)：joint +13.0 dB、tdm +13.9 dB。
- **BOOT08：**tdm 完成（B−(A∪C) +2.3 dB）。第 2 場 joint 因 MATLAB 登入過期，在 RF 前失敗。
- **BOOT09：**tdm 完成（+3.6 dB [−1.0, 6.6]）。joint CRC 17／171，約 256 s 後惡化，連續 5 次失敗停場；B−(A∪C) +10.8 dB [5.1, 14.6]。兩場手機都用行動網路。
- **環境：**ZCU208 旁一直開著 ASUS Wi-Fi 路由器（實驗室網路靠它，不能關）。OTA 額外雜訊的首要懷疑為鄰近的 Wi-Fi 路由器，未做關閉對照，因此未證實。

## 2026-12-24 上板後的事後探索性分析（只讀既有資料，不是新實板）

- [joint_board_20261224_001](../results/joint_board_20261224_001/README.md)：使用者當晚的分析，含 crc_time_check.py、noise_hits.py、noise_hits.txt、TSV、SEGMENTS.json；其中 demo_day_shim 段落是零 RF 排練，不列入。
- [lab_20261224_review_001](../results/lab_20261224_review_001/REPORT.md)：獨立覆核。
  - OTA 15 場都有同一組頻帶的額外雜訊（r ≥ 0.979）；conducted BOOT04 只有 w0 固定位置的平坦現象。
  - 額外雜訊窗 ≥ 10% 的分鐘只有 12/22 BOOT02 0–60 s 與 12/24 BOOT09 joint 240–300 s，兩段 r = 0.949。
  - 12/24 OTA 全部 40 次 CRC 失敗時，w1 都被額外雜訊打到（≥ +6 dB）。
  - 8 場 OTA 的分段走動對靜止都重算並列出（BOOT06 三場不可用）。

## 2026-12-24 BOOT10、BOOT11（延後寫入，實板）與合併表

層級：實板，OTA。兩次開機都是 `demo-day-joint --deferred-sync --gate-profile weak-atten --sequence …`。總結見 [LAB_20261224_SUMMARY.md](LAB_20261224_SUMMARY.md) 第 7 節。

- **BOOT10：**joint、tdm 兩場完成。
  - 第 3 場在 RF 前停止：同一台主機的 Tailscale Serve 在 443 多了他人的路徑，不是板卡問題。
  - joint 約 250 s 後手機停止送圖，之後 50 個備援 SENSE，原因未確認。
- **BOOT11：**tdm、joint 兩場完成。
- **覆核：**[lab_20261224_review_002](../results/lab_20261224_review_002/REPORT.md)，含合併表（嚴格與延後分開）。
  - 12/24 全部 60 次 CRC 失敗時，w1 都被額外雜訊打到。
  - 不做 joint 與 tdm 的優劣結論。

## 2026-12-24 joint 換時窗重解的離線驗證（不是實板，未接進 demo）

- [joint_redecode_20261224_001](../results/joint_redecode_20261224_001/REPORT.md)：12/24 OTA joint 的 41 次 w1 CRC 失敗。
  - 以 DM-RS SNR 選同一 burst 的其他窗，最多 3 次，用正式 helix_host_backend 解碼：41／41 救回，TB SHA 全部正確，false pass 0。
  - BOOT09 joint 含重解後的連續失敗最大是 0，不會觸發停場（規則未改）。
  - 估計即時多花：中位數 252 ms、最大 437 ms（只在失敗的 burst）。
  - 「只用 w1」與「含重解」分開統計。

## 2026-12-24 capture 變慢的拆解（離線，只分析）

- [capture_timing_20261224_001](../results/capture_timing_20261224_001/REPORT.md)：boot6–11 共 12 場 OTA，capture 逐 burst 拆成觸發、收資料、寫檔、各次 native fsync。
  - 觸發、收資料、寫檔每場都約 33 ms；扣掉 native fsync 後的部分每場 186–213 ms。
  - 場次之間的差別在 native 自己的 fsync：BOOT10 joint 188 ms，BOOT11 joint 471 ms。延後寫入只延後 Python 的 fsync。
  - BOOT11 tdm 約 270 s 起，整顆硬碟的 flush 由每秒 7–10 次升到 22–26 次，一直延續到 BOOT11 joint；多出的部分不是本場 fsync，來源無法判定（只有整顆硬碟的計數）。
  - 缺 kernel 內的 fsync 分解、逐程序 I/O、Dirty/Writeback 取樣。程式未修改。

## 2026-12-24 BOOT11 joint 存檔重播 demo 影片（離線，不是實板）

- [replay_video_20261224_001](../results/replay_video_20261224_001/REPORT.md)：正式 dashboard 依原時間重播 BOOT11 joint 的 60–175 s（無人到走動），headless Chrome 錄成 1920×1080、115 s 的 mp4（不進 git）。
  - 畫面標示「Replay of recorded session, 2026-12-24」；配對區、授權列、停止鍵隱藏；頁面文字與接收影像都檢查過，沒有 QR、配對碼、tailnet 網址。
  - 原始場次只讀，前後逐檔比對相同。

## 2026-12-24 demo-day-joint 的 Serve 檢查只管 8443（離線與 loopback，不是實板）

- [serve_scope_20261224_001](../results/serve_scope_20261224_001/REPORT.md)：其他埠或路徑的變動只記錄、不停場；8443 仍照舊檢查與清理，不使用 serve reset。
  - 單元測試 16／16；demo_prep_006 18／18、demo_prep_004 24／24。
  - ota-offline：OTHER（joint,tdm 延後寫入，中途多兩條 443 路徑）兩場完成、RESTORED、別人的路徑保留；SINGLE 同樣通過；OURS（本場 8443 被改）第 2 場開始前停下、RESTORE_CONFLICT、未動 8443。

## 2026-12-25 joint 備案版 --tuned（demo_prep_007；離線與 loopback，不是實板）

- [joint_tuned_20261225_001](../results/joint_tuned_20261225_001/REPORT.md)：`scripts/demo-day-joint --tuned`；不加時仍是 12/24 的版本。
  - 四項改動：w1 失敗後換時窗重解；感測顯示；native 延後寫檔（native_tuned）；OPENBLAS_NUM_THREADS=1 加上 RD 與解碼並行。
  - 正確性：12/24 joint 存檔 678 個 burst，RD 陣列逐位元相同，解碼器的 w1 輸入相同；metadata 只有 evm_pct 差 ≤3e-15。
  - 故障測試（w1 損壞、全部時窗損壞、缺窗、STOP、syncfs 失敗、續期）與 demo-day-joint ota-offline 都通過。
  - 速度（loopback、producer 1.0 s，各 2 場）：
    - 影像間隔中位數：joint 2.01 → 1.11 s，tdm 2.16 → 1.09 s。
    - 手機到顯示中位數：joint 4.47 → 0.87 s，tdm 3.87 → 0.66 s。
    - 不做 joint 與 tdm 的優劣結論。
  - 12/25 版面調整（只改前端）：
    - 1920×1080 第一屏是狀態行加影像與 RD；感測細節收進「診斷」。
    - 截圖在 screenshots_layout/（boot11 joint t150／t290、tdm t150）。
    - 新舊前端交替 loopback：影像間隔中位數 joint 0.650 → 0.634 s、tdm 0.751 → 0.769 s，差異在同版本兩場的差距內。
    - 見 REPORT 第 10 節。
  - 12/25 更正：Doppler +27 格線是 837.6 Hz 固定 spur（12/10 已記錄），不是 Wi-Fi；見 REPORT 第 9 節。

## 2026-12-26 joint RD 參考網格對照（12/24 BOOT11 存檔，離線，不是實板）

- [joint_grid_reference_20261226_001](../results/joint_grid_reference_20261226_001/REPORT.md)：同一份 IQ 分別用三種參考網格算 RD：(a) 該 burst 自己的網格、(b) frame101、(c) 前一個 JOINT 網格。
  - live 的 158 個 JOINT RD 紀錄，參考網格 158／158 都是自己的網格。
  - 統計 139 個 64 窗收齊的 burst（中位數）：(b) 的直達路徑對遠距離底噪差距少 17.1 dB，(c) 少 10.6 dB。底噪不變，損失來自相干增益，只用網格預測的損失與實測相差 ≤1.9 dB。
  - 錯配誤差落在 0 Hz，所以 MTI 圖上看不到那條線，但整張圖離底噪近了 10–17 dB。burst 72（走動）的 q_b 幾乎不變。
  - burst 數重算：joint 有 JOINT 158（64 slot，CRC 154／158）與備援 SENSE 1；tdm 有 SENSE 168（64 slot）與 COMM 168（2 slot，CRC 160，失敗 6，未解碼 1，另有 1 個預留未完成）。

## 2026-12-28／29 USB webcam 影像來源（demo_prep_007 --webcam；loopback 與零 RF 預演，不是實板）

- [webcam_20261228_001](../results/webcam_20261228_001/REPORT.md)：本機沒有 webcam，用 GStreamer 測試圖樣走同一支程式；dashboard 以 headless 1920×1080 開著。
  - wc3：joint／tdm 各 60 s（upload 1.0 與 0.06）和拔除 90 s，共 6 場，都是 STOPPED SECONDS_LIMIT。擷取到顯示中位數 1.0–1.5 s，p95 1.4–2.6 s；每場最大值 6–7 s 都是第一張圖。
  - 拔除與恢復：
    - tdm 接回後 0.73 s 發布。
    - joint 的 wc3_JUNPLUG 在接回前就用完 SENSE 配額（既有規則：配額＝秒數），所以加跑 wc4_JUNPLUG2，接回後 0.92 s 發布、1.28 s 顯示。
  - wc5：與 007 檔案 producer 同時段交替。同為 0.06 s 週期時影像間隔相同（joint 0.49 vs 0.47 s，tdm 0.56 vs 0.57 s）；ingress→發布中位數 webcam 0.86–1.05 s，檔案 1.32–1.34 s。
  - analyze.py 第一版對循環 fixture 的 SHA join 有誤（12/25 abn 的 p95 被算成 21–26 s），已修正並重算為 2.6–2.9 s。
  - demo-day-joint `--mode ota-offline --sequence joint,tdm --tuned --webcam test-pattern`：兩場都完成，8443 從頭到尾沒有出現。
  - Ctrl-C：STOPPED CTRL_C，收據完整。
  - 失敗場次保留：
    - wc1：舊開機的 STOP_ALL。
    - wc2_J60：MATLAB encoder 啟動時崩潰。
    - wc2_T60／J60F：MTU 1500。
  - 開機後 MATLAB：encoder 20 次、decoder 19 次、非互動檢查 2 次，崩潰 1 次。
  - Host 測試多出 9 項系統執行檔釘選不符（12/08、12/13、12/15 的系統套件自動升級），與本次改動無關。

## 2026-12-28／29 OFDM 波形驗證（10/15 A02_RX8 線纜擷取，離線；不是空中傳輸，也不是獨立儀器）

- [ofdm_check_20261228_001](../results/ofdm_check_20261228_001/REPORT.md)：A02_RX8_FIRST_LIVE_001 的 Packet_0.bin（SHA 與 POSTRUN_REPORT 相符），由板子自己的 ADC 擷取；conducted，標稱 30 dB（依 ATTENUATION_CORRECTION_20261015，不是原紀錄的 20 dB）；BOOT 94f36a5a（不是 P3）。
  - 重跑 ~/ofdm_check/ofdm_check.py：自相關峰 2048 點、14 個 CP、盲估 EVM 13.1 %，重跑圖與原圖逐 byte 相同。
  - 自相關每 1.39 µs 的小峰來自 PT-RS（k mod 24＝0、每個符號同值）：小峰位置＝(N＋CP) − m·N/24；只把網格的 PT-RS 換成隨機，合成波形的小峰就消失。
  - 星座中心那團點是網格的 178 個空格（SSB 區塊內）：\|r\|<0.35 的 160 點中 159 點是空格。排除空格後盲估 EVM 10.8 %；資料輔助 11.6 %（17 個判錯全在 +15.2 MHz 單音附近）。
  - TX 網格檔是 I0 I1 Q0 Q1 每 4 個一組，誤當 I／Q 交錯會看不到 PT-RS。沒有 CRC／BER，不做 RF／ADC 全鏈資格認定。

## 2026-12-29 joint 先等新影像（`--joint-image-wait`，demo_prep_007；loopback，測試圖樣，不是實板）

- [webcam_20261228_001 第 12 節](../results/webcam_20261228_001/REPORT.md)：wc7，upload 1.0 s，三場都以 SECONDS_LIMIT 結束，rc 0。
  - wc7_J120（joint 120 s）：116 JOINT、備援 0；影像間隔中位數 0.997 s（p95 1.139 s）；擷取到顯示中位數 1.24 s（p95 1.66 s）；CRC 116/116；配額 116/120，最後一個 burst 在 119.5 s。
  - wc7_JUNPLUG3（joint 120 s，30–50 s 拔除）：96 JOINT、備援 11（全部在中斷期間，開始時間間隔中位數 1.805 s）；接回後 1.06 s 發布、1.17 s 顯示；CRC 96/96；配額 108/120。
  - wc7_T60（tdm 60 s，程式沒改）：影像間隔 0.991 s；SENSE 配額在 elapsed 40.1 s 用完（wc3_T60 為 39.2 s）。
  - 對照 wc3_J60：29 JOINT、31 備援，配額在 elapsed 38.9 s 用完。
  - wc7_J120 用的 demo.py SHA 是 cac5f306…；wc7_JUNPLUG3 與 wc7_T60 用的是 bbd97b04…。兩者只差 docstring。
  - 分析：analysis/WAIT_wc7.json、COMPARE_wc7.json、BOARD_IDLE_GAPS.json；截圖 screenshots/wc7_J120_joint_t060.png。

## 2026-12-29 更正：12/24 BOOT04 的排程是 joint，不是 tdm（只讀原始資料）

- 上方「2026-12-24」一節的「**BOOT04：**conducted tdm 300 s」應為 **conducted joint 300 s**，原句保留；CRC 0／174 與直連更正不變。
- 依據：V3 session `tdm3_phone_day_p3_lab_20261224_P3PDUA_A2_boot4_1798100646024780712`。
  - TDM_CONFIG.json 的 `schedule` 是 `joint`（`P3_JOINT_V1`）。
  - RF_RESERVATIONS.tsv 有 174 個 JOINT 和 1 個 SENSE，每個都是 64 窗；config_sha256 等於本場 P3_SESSION_CONFIG.json 的 SHA。
  - TDM_RECEIPT 記錄 174 個 JOINT、1 個備援。
  - review_001 的 bursts.tsv 同樣是 174 個 JOINT＋1 個 SENSE。
  - 目錄名的 `tdm3_` 是共用前綴，不代表排程。
- 同時以附加方式更正 [LAB_20261224_SUMMARY.md](LAB_20261224_SUMMARY.md) 第 1 節與第 3 節表格。
- [lab_20261224_review_001/REPORT.md](../results/lab_20261224_review_001/REPORT.md) 第 109 行 CRC 表的「BOOT04 conducted tdm」也應為 **joint**，表中數字不變。那份 REPORT.md 的 SHA 記錄在同目錄的 SHA256SUMS.txt（`42573984…`），所以不在原檔更正，記在這裡。
