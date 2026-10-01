# HELIX 通用人工操作與 P0／MP4 Host 整合驗證

## 1. 結果與界線

**HOST_ONLY_INTEGRATION_PASS_WITH_DOCUMENTED_CAPABILITY_LIMITS**。
所有 synthetic／replay／重組均標示 **OFFLINE_ONLY_NOT_RF_VALIDATED**。
本輪實際 TX reservations = **0**；沒有板卡存取、radio 初始化、live RX/TX、register read/write、reboot、reprogram、套件安裝、commit 或 push。
沒有建立 `RF_P0_PASS` 或 `LIVE_MP4_PASS`；沒有借用歷史 RF budget。

- Branch: `checkpoint/2026-09-04-helix-state`
- HEAD: `ec2edd25b5d42cdd2946690abd781fa7fe6a1836`
- 開始時已有2個 tracked modifications：`matlab/p0_prepare_sequence.m`、`scripts/helix_p0_rx7_adapter.py`，以及前一輪 P0 exporter／offline wrapper／tests／文件與大量未追蹤 evidence。全部保留。
- 本輪既有檔案只修改 `experiments/waveform_catalog.json`；新增16個 Host source/test/document files。見第8節。
- Source／implementation 一律以本 checkout 與本輪實測為準，沒有用早期 timeout_no_data 敘述抵銷既有進展。

主要手冊：[HELIX_OPERATOR_AND_APPLICATION_WORKFLOW.md](../../../docs/HELIX_OPERATOR_AND_APPLICATION_WORKFLOW.md)。
共用架構、reuse map、完整操作命令、支援矩陣與 authorization schema 集中在該文件。

## 2. 共同架構實作

`./scripts/helix` 共用 catalog resolution → MATLAB可信推導與Host模型核對 → sealed plan → acquisition/archive → rx_split dispatch → normalized results。
P0／MP4 使用同一 `run`、`decode`，再接 HLXAPPV1／receipt／assembler；沒有第二套 receiver、參數系統或 MP4 decoder。

- 配置保存 requested/resolved、grid/TBS/C、pilots/source hashes、split-specific formats/scales、expected transport shape、recipe/budget、backend identity。
- TX/RX splits 獨立。QPSK n100 真正使用1200×14／TBS1857／2CB，不是只接受flags仍解固定n145。
- 共用層不固定五塊；N個 measured 的 recipe 是N個各自1+1，planned2N。priming RX-disabled、沒有虛構 priming grid。
- 新 C++ adapter 薄包裝既有 Hardware/Mock/acquire；舊campaign main／budget不執行。新broker驗證獨立授權，exclusive消耗budget，不retry。
- receive channel estimate／MMSE／PTRS／PDSCH／LDPC數值序列與既有exporter byte-identical；encoder／quantizer helpers也byte-identical。見 `NUMERICAL_CORE_REUSE_CHECK.json`。
- V1/V2原契約不改，新application receipt叫 `HLXAPPV1_SHARED_RECEIPT_V3`，wire format仍HLXAPPV1。
- 新解碼產生revision，首份分析及raw不覆寫。四層status分開，CRC與BER分開；沒有可配對reference時BER=N/A。
- EVM採 **MMSE+PTRS 後 decision-directed RMS**，與歷史 known-TX EVM定義不同。CFO繼續N/A，physical calibrated SNR也不猜。

## 3. 最終離線 round-trip

下表全部使用目前最終 MATLAB backend，執行prepare → shared synthetic run → shared decode → assemble → verify。
每份baseline grid為97,440B、1740×14；每份decoded TB的CB=3/3 PASS、TB PASS、BER0。

| 案例 | 原始bytes | chunks | 有效payload長度 | decode／file結果 | planned TX / actual TX |
|---|---:|---:|---|---|---:|
| one | 251 | 1 | 251 | PASS / BER0 / SHA exact | 2 / **0** |
| p0 | 11,875 | 5 | 2624, 2624, 2624, 2624, 1379 | PASS / BER0 / SHA exact | 10 / **0** |
| seven | 16,061 | 7 | 2624, 2624, 2624, 2624, 2624, 2624, 317 | PASS / BER0 / SHA exact | 14 / **0** |
| boundary | 5,248 | 2 | 2624, 2624 | PASS / BER0 / SHA exact | 4 / **0** |
| mp4 | 4,193 | 2 | 2624, 1569 | PASS / BER0 / SHA exact | 4 / **0** |

檔案SHA-256：

- one: `ef67e0723230f6c535ff556e45ca2174e1e97deed306e9e87f1b65579076ec06`
- p0: `777e94044835cc9148f782c06ff64ba9cdaa95f0d3b6252b70db02e45b04aa7c`
- seven: `fd6feb291f3e59da371041fb16f8b8b9477806b0e0d6952a89284a8c3cb864e6`
- boundary: `3bb8687cbf54e9a17a0a335291c087af92c78d1d6c647a52b606b6c8152e5859`
- mp4: `e49d34e7953c3408549fc6c6ce914048c2a6d558da47513d32ba78d2e09d33e4`

`p0` 的五份application TB／waveform不同；重建原11,875-byte fixture，沒有拿五份固定abb6…payload冒充不同chunks。
N=7證明流程非固定五塊。5,248B案例兩塊皆滿容量；另 `CAPACITY_NEIGHBOR_TESTS.json` 測2623／2624／2625B framing（3/3，僅framing不是另外三次PHY decode）。
各 prepared canonical priming waveform SHA皆不變：
`b16cfc06ad881b0ca3d8a4b3dcbd8dbd6c8c3afc1950669bb4297bd0e443e29b`。

所有輸入、TB、waveform、grid、analysis、receipt均可在 `final_roundtrips/<case>/` 查核。
`commands.json`與`stdout.log`記錄實際CLI。mock/synthetic不填假datagrams、PCAP、UART或barrier證據。

### MP4 media validation

自製canvas MP4，4,193B、160×96、約1.136933秒、無音訊；未下載內容。
輸入與重組輸出均由已安裝Chrome150自動解碼至ended，記錄12 decoded/reported frames；各記錄1 dropped presentation frame。
這是自動video decode證據，沒有宣稱人工播放，也不把dropped presentation frame隱藏為0。

- SHA exact：PASS。
- 輸入／輸出自動video decode：PASS。
- ffprobe：SKIP（未安裝）。
- ffmpeg完整audio/video decode-to-null：SKIP（未安裝）。
- audio：NOT_TESTED（自製fixture無音訊）。
- 人工播放：NOT_RUN；`app play --dry-run`僅驗證player command，沒有開播放器。
- media input path記錄驗證當下atomic `.partial` staging位置；成功後recovered檔案的有效位置以sealed FILE_RECEIPT相對路徑為準。

不能將上述結果宣稱為完整MP4 live驗收。

## 4. 回歸與負向測試

| 測試 | 結果 | Evidence |
|---|---|---|
| Shared契約 | **27/27** | `final_contract_tests/TEST_RESULTS.json` |
| Live broker契約 | **8/8**；只驗證mock documents，未執行child | `live_gate_contract_tests/RESULTS.json` |
| 新 acquisition binary | 編譯PASS；六情境mock PASS；default no action | `acquisition_build_004/BACKEND.json`、`MOCK_TEST_RESULTS.json` |
| 舊P0 protocol | PASS | `helix_p0_protocol_tests.stdout` |
| 舊RX7 adapter V1／generic multiblock | PASS | `helix_p0_rx7_adapter_tests.stdout` |
| 舊P0 V2 | **21/21**，含19個negative拒絕 | `legacy_v2_contract_tests/TEST_RESULTS.json` |
| 舊BW_HIGH supplied-TB generation／golden gate | PASS | `legacy_bw_high_regression/canonical_tx_gate.json`、`sequence_manifest.json` |
| help／plan／decode無板卡 | PASS | `HELP_TESTS.json`、`revision_and_no_data/` |
| 重解碼revision／不覆寫 | PASS，raw及首份analysis hash不變 | `revision_and_no_data/RESULTS.json` |
| frozen Monitor artifact讀取 | raw1740×14／CFR／equalized PASS、parser errors=[] | `MONITOR_COMPATIBILITY_FINAL.json` |
| Python syntax／git diff --check | PASS | `FINAL_STATIC_CHECKS.json` |

Shared27 cases包含亂序、相同duplicate、BER=N/A但CRC成功、**移除測試副本TX references仍可重組**、17個negative，以及dry-run禁止socket/child、未授權live拒絕、不覆寫、unknown參數。
negative包括缺塊、conflicting duplicate、NR CB/TB CRC、header/payload CRC、padding、file identity、raw/TB hash、attempt/chunk mapping與profile association。失敗沒有正式成功receipt/檔案。
所有mutations只在受控copy，沒有移開或隱藏正式source／reference／historical evidence。

六個acquisition mock：transition、stale_one、always_zero_timeout、partial_fragment、counter_drop、tx_fail_-1。
mock ledger中的reservations明確為simulated，actual TX仍0。`--execute-live`本身不構成authority；舊campaign metadata被拒絕。

## 5. 參數化／split／歷史 replay

- **QPSK n100 TX7.2x→RX7.2x**：1200×14、67,200B、TBS14,856bits/1,857B、2CB，synthetic CRC/TB PASS、BER0；見 `final_parameterized/n100_*`。LOW RF timing／SSB／priming未資格化，10392不會自動套用。
- **TX8→RX6 QPSK n145**：獨立split解析與2,904B／LE uint16 LSB-first contract、既有RX6 analyzer mock/NO DATA dispatch PASS；見 `final_parameterized/tx8_rx6_*`。沒有宣稱TX8 BW_LOW waveform或RX6 live PASS。
- **16QAM n145、64QAM n145**：catalog MAT與TX7.2x text於canonical量化下不一致，plan拒絕。16QAM在最終程式再測一次得到 `WAVEFORM_CONTRACT_CONFLICT`；見 `final_profile_rejections/`、`qam64_plan_001/FAILED.json`。未修改既有quantizer或默選其中一方。
- **Application n100**：明確 `APPLICATION_CONTRACT_UNSUPPORTED`，沒有將2624payload capacity套到1857B TB。
- **歷史RX7.2x**：immutable Fresh016 Run A經 `run --replay`複製到 `final_historical_replay/run` 再decode。CB3/3、TB PASS；BER=N/A（無獨立配對reference），decision-directed EVM約24.5967%，DMRS metric約0.0143719。此EVM不能直接與舊known-TX約26%比較。
- **歷史RX6**：既有failed capture重新dispatch原analyzer，normalized CRC FAIL／BER N/A，正確保留失敗；輸出位置見 `final_historical_rx6.stdout`，原始evidence未改。
- **RX8**：只有既有bounded visibility adapter，沒有本輪RX8 capture驗證／TB decoder；RX7.2／RX7.3缺可信general contract所以拒絕。

開發中有早期build/link/metadata path失敗（`acquisition_build_001..003`）、MATLAB媒體backend不可用與量化衝突；全部保留，未拿失敗版本當最終成果。
自動審查曾拒絕直接以歷史root呼叫decode，因擔心覆寫immutable evidence；最終RX7驗證改為**明確新plan＋新replay archive＋decode新archive**，已完成，沒有待批准動作。

## 6. Preservation與process cleanup

`PRESERVATION_CHECK.json`：開始記錄的32個source pins僅catalog為本輪授權變更，其餘不變。
之前2個tracked P0 modifications的git diff與開始快照完全相同；不是本輪改動。

- 前一輪P0封存SHA清單：**612/612一致**；原清單SHA `4fcfb008ef20ca5391ac3ec706d19811b407bb9b8cae1e9c3d20f3a0cd7dc19d`。
- Monitor Fresh016 A/B live evidence：**298/298一致**；原清單SHA `f4285b85bb87fd1b193d25c9a285f50cf557ef2ba6a25b8e7ead9be290ac8f7a`。
- frozen Monitor source、原始固定decoder／P0程式未改；只唯讀使用Monitor reader。
- RTL／BOOT／BIT／XSA／firmware／RFDC／Vivado、SDK acquisition core時序未改；本輪新薄adapter仍需自己的未來live review。
- 沒有新增HELIX UDP receiver；未啟動UART/tcpdump/live runner/Monitor。
- 本輪MATLAB batch／媒體Chrome／新acquisition測試process已結束。見 `PROCESS_CLEANUP.json`。
- 不動使用者既有desktop/browser/serial session，沒有commit/push/清除dirty檔案。

## 7. 仍需未來完成的範圍

原cold-boot/live eligibility未被取消或抵換。新的baseline live 1+1 adapter僅編譯/mock，需當輪新operator/session/BOOT/observer授權及有限budget；多塊live recipe尚未資格化，不會自動連跑多個1+1。
改modulation／n_re／split須各自補上缺少的waveform/packing/sync/hardware契約與有限RF驗證。
完整MP4 live須真正多payload RF後receipt、所有chunks、SHA、媒體驗證及人工播放。

Frozen Monitor目前兼容raw/CFR/equalized artifact；本輪V3 CRC/BER/EVM在CLI/JSON，不新增fixed-decoder GUI scalar schema，更不把decision-directed EVM冒充known-TX EVM。
媒體依賴與人工播放SKIP如第3節。此軟體不是任意Host load、所有HELIX profiles、RX8或cold-boot reproducibility的證據。

## 8. 本輪檔案、diff與SHA

`CURRENT_TASK.diff` 包含catalog修改與所有16份新source/test/manual檔案；不把之前P0 dirty修改混入本輪diff。
`git_status_before.txt`／`git_status_after.txt`保留完整工作目錄狀態。

| 檔案 | 本輪動作 | SHA-256 |
|---|---|---|
| `experiments/waveform_catalog.json` | modified | `ef6b95b82f0c2ddb18f7f5193fcee04564bcba707336a4a6bffe01530443d892` |
| `scripts/helix` | new | `5f1737ea40e8f9452e88d344ad517c31217a10db46e067d5718f518eb70c4f9b` |
| `matlab/helix_host_backend.m` | new | `a7ff74336e95a191a830e062f6465d2085a9c751aa5578b6e46974efeb52955c` |
| `tests/helix_host_contract_tests.py` | new | `8ea93469f3f8910bd13430949bab6b800eb6b28f98c4bb972704cd29f77812f8` |
| `tests/helix_host_live_gate_tests.py` | new | `38f40bf1e403f338f00c2e3f81f3ff96be57724cfe415f46d8d4ee528c7b18fb` |
| `docs/HELIX_OPERATOR_AND_APPLICATION_WORKFLOW.md` | new | `50c11d9df3b47b27d41a6381fa80f65d4c3ac22f4e2f1482f2070a2fff358fbd` |
| `scripts/helix_host/__init__.py` | new | `846ca6f213ed9c7ebd0f87c271e4f9e9927120cc97dd3da4d11a5843ac74d97c` |
| `scripts/helix_host/analysis.py` | new | `1ab4ed6db9a4bcadc74fbfb6a67ab323a80b89d3ae39fb570e15b291c7986d05` |
| `scripts/helix_host/application.py` | new | `351f85c016d26d6d4fb4c212ae33377bd0a5ba0166c10b1785f489b7d4428741` |
| `scripts/helix_host/archive.py` | new | `6d85980c28c7a280b67afddba9c0f9d6015918ca8669d339653e18d8bcd47f82` |
| `scripts/helix_host/build_acquisition.py` | new | `d9509db2d5a2d7029415e3dba295999ac999e7f30599eadbcdb997949323bc80` |
| `scripts/helix_host/cli.py` | new | `84c64db5df2be097b30a45388829d8f93e5105ffcf77d8126b9018500fd41fb8` |
| `scripts/helix_host/common.py` | new | `7ff799f189b43d58b92511fc7b45ff3d48ce4a1577082172e1d27cef676ee071` |
| `scripts/helix_host/live.py` | new | `dafad21c26d2cc87f7c64cd3bdf308e10e72790a1e8145ff507b9abb357e8f2b` |
| `scripts/helix_host/media.py` | new | `83adc417d636ac437f9de862edc446b39294269e81077fa54553a6222c07eab9` |
| `scripts/helix_host/profiles.py` | new | `467ecf5568e01f029c2a3bbfe6839e88b70c96ff9bd64a4306e2e9c7fed63609` |
| `scripts/helix_host/acquisition/operator_adapter.cpp` | new | `a561995c6f66c74f4c762e2dd14bf651039cb0abd739e6b88446dc1755b2b208` |

重要產物：

- `HOST_ONLY_SHARED_OPERATOR_APP_INTEGRATION_PASS.json`：machine-readable acceptance與能力限制。
- `SOURCE_AFTER.json`：source identities。
- `final_roundtrips/`：五種檔案完整鏈；MP4輸出位置見各FILE_RECEIPT。
- `final_parameterized/`、`final_profile_rejections/`：不同參數／拒絕證據。
- `final_historical_replay/run/analysis/split7_2x/`：歷史RX7再分析。
- `final_roundtrips/p0/run/analysis/split7_2x/signal_preview.png`：raw grid／symbol mean／raw constellation／CFR magnitude+phase／equalized constellation。
- `SHA256SUMS`：本輪evidence封存後所有檔案雜湊（清單自身除外）。

**完成後停止。本輪actual TX reservations=0；沒有進live P0、live MP4或其他RF實驗。**
