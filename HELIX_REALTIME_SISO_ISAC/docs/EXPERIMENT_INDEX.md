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
