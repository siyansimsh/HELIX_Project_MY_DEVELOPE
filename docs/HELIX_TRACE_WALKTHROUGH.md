# HELIX 逐站 trace 導讀

回到 [十分鐘總覽](HELIX_CODE_AND_DATA_GUIDE.md) · [執行節點與行號表](HELIX_RUNTIME_SOURCE_MAP.tsv)。日期：2026-10-19（Asia/Taipei）。

從 [A1 的真實歷史命令](#case-a) 開始；接著讀 [案例 B 的控制狀態碰撞](#case-b)。每站只打開列出的檔案與 symbol，先回答站末問題再往下。這是程式／既有證據閱讀路線，命令片段不是重跑指示；本輪沒有執行它們。

<a id="first-five"></a>
## 最先值得閱讀的五個實際檔案

| 順序／檔案 | 先讀的 symbol（快照行號） | 為什麼先讀 |
|---|---|---|
| 1．[mp4_bridge.py](../scripts/helix_host/mp4_bridge.py) | `execute_live` 182–229、`decode_classified_capture` 231–241 | 串起案例 A 的逐塊 acquisition、fresh decode、stop gate；歷史 pins 限制見 A 末段 |
| 2．[run_live_batch.py](../research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/candidate/run_live_batch.py) | `dispatch` 174–187、`execute` 190–263 | 看最新16QAM的獨立入口，以及 worker先初始化、capture後提交的次序；不是已執行RF證據 |
| 3．[live_worker.py](../research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/candidate/live_worker.py) | `CaptureClient.decode` 82–101、`LiveWorker.consume` 173–212 | 找到 COMMIT/JOB、CRC/identity、receipt、DATA_READY、ACK 的實際邊界；B的smoke另有小型driver |
| 4．[實際 generated MATLAB worker](../research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/worker_adapter_001/generated/helix_persistent_decode_worker.m) | 主迴圈 69–155、`decode_received_grid` 310–455 | 先讀封套，再選讀CE/EQ/PTRS/LDPC；實際process跑這份封存生成檔，canonical backend另以identity連回 |
| 5．[mp4_postprocess.py](../scripts/helix_host/mp4_postprocess.py) | `_source_chunks/execute` 40–173、`execute_run` 608–670 | 看同批資料如何核對後交 assembler；新16QAM live另走mp4_live_postprocess，不混用分支 |

<a id="case-a"></a>
## 路線 A：兩塊 QPSK MP4 的反序 live capture 與同批 Host 重組

這條路線讀的是 2026-10-15 的既有證據；以下歷史命令只供追程式，不執行。它是固定兩塊 Bridge，不是後來的 dynamic persistent worker：每塊曾另啟動一次 MATLAB `-batch`，本案例沒有 `DATA_READY`／`ACCEPT`。

先分清四個結果：C1→C0 兩次 RF capture／fresh decode 各 `PASS_ONCE`；原 batch 仍為 `STOP_FAILED_NO_RETRY`／exit 1；同批 decoded TB 在獨立 Host process 重組通過；原 recovery 檔案另有 Chrome 操作者目視確認。單批成功不代表可重現或 RF 根因已修復。

### A1．從曾執行的命令開始

- 打開 [MANUAL_LIVE_COMMAND.sh][a-launch]，L70–89；配讀 [OPERATOR_COMMAND_RESULT.json][a-exit]。真正 dispatch 是 L85 的 `PYTHONPATH="scripts:$task" python3 "$task/reverse_order_bridge.py" execute --batch-id "$batch" --authorization "$auth"`。
- shell 把 `task` 綁到自己的 campaign 目錄，`batch` 綁為 `HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001`；這條命令可能操作板卡。
- 輸入是該 campaign 的單次 authorization；輸出為 `operator.stdout`／`operator.stderr` 及 exit receipt；本次 exit 1 已保存。
- 下一站：同目錄 `reverse_order_bridge.py`；不是憑目前 `scripts/helix` 的選單推測當日入口。
- 讀完應能回答：`$task` 指哪裡？命令失敗能否代表前面兩次 RF 都沒執行？

### A2．把接收順序與 wire chunk 身分分開

- 打開 [reverse_order_bridge.py][a-adapter]，`reverse_context` L25–34、`check_authorization` L37–45、`main` L52–77；配讀 [RUN_CONTEXT.json][a-context]。
- `reverse_context` 僅把原兩塊排列成 `[1,0]`，保留原 `run_id`、plan、identity；L48–49 替換 Bridge 的兩個函式。
- 輸入 [application plan][a-plan]／`CHUNK_1_PLAN.json`、`CHUNK_0_PLAN.json`；輸出仍是兩個獨立 `_C1`／`_C0` context。
- 下一站：`bridge.execute_live(...)` 是同一 Python process 的函式呼叫；不是新 process。
- 讀完應能回答：先收到 C1，為何仍須叫它 C1？哪一份資料決定 waveform 與預期 TB？

### A3．Bridge 產生子行程與單次狀態

- 打開 [mp4_bridge.py][a-bridge]，`execute_live` L182–229；`child_entry` L29–33；`child_authority` L83–91；配讀 [CHUNK_1_COMMAND.json][a-child-command]。
- 鎖、`BATCH_CLAIM.json`、consumed marker 在板卡存取前建立；L206–210 用 `subprocess.run` 啟動封存 candidate `run_chunk.py execute-live`。
- 輸入是反序 context／authorization；輸出是每塊 authorization、command、log。每塊 acquisition 成功才呼叫 `decode_classified_capture`。
- 下一站：[candidate/run_chunk.py][a-run-chunk] 的 `main` L197–279、`command` L66–78，再到 shell capture wrapper。
- 讀完應能回答：哪一條邊是 process 啟動？為何 claim、authorization 和 log 不能複製成新的 run？

### A4．定位真正 C++ 與 linked helper

- 打開 [live_capture.sh][a-capture] L25–70：先啟動被動全 UDP PCAP，L56 執行 `candidate/build/mp4_runner --execute-reviewed`；再讀 [mp4_runner.cpp][a-runner] 的 `ApplicationHardware` L72–120、`main` L125 起。
- `mp4_runner.cpp` L2 include [sealed_runner_base.inc][a-inc]；其中 `Hardware::transmit` L180 起、`receive_and_preserve` L217–249；[barrier_repro_core.hpp][a-core] `acquire` L207–239 定義 priming→barrier→RX enable→measured TX/RX→cleanup。
- 輸入 plan 中的 priming／measured waveform；輸出 `engine/raw/Packet_0.bin`、transport、engine manifest 與 ledger。C1 和 C0 各自的本地 raw 都叫 `Packet_0.bin`，不能用檔名判 chunk。
- 下一站：用 [BUILD_RECEIPT.json][a-build]、[BUILD_CANDIDATE.sh][a-build-script] L10–15、[link.map][a-link] 查 binary 與 helper，再讀 capture receipts。
- 讀完應能回答：binary 的 SHA 為何是 `1b7bb41448c772178719aa1126bbfbea66d9f0eef104f84c5aab2769fb17fcd6`？為何不能拿頂層 `lib/` 同名檔當成當日 linked source？

### A5．把 raw、PCAP 和 transport 綁回同一 run

- 打開 [C1 RUN_BINDING.json][a-c1-binding]、[C1 RUN_RESULT.json][a-c1-result]，再對照 [C0 RUN_RESULT.json][a-c0-result]；producer 是 `run_chunk.py`／[classify_mp4.py][a-classifier]。
- `RUN_BINDING` 指向 plan、identity、runner SHA、raw 與 PCAP；`RUN_RESULT` 才提供已完成 transport 與 usage，不能把 binding 初始欄位當作最終判定。
- 兩塊各 97,440 B／12 data datagrams、PCAP=raw、drop 0、額外 RX endpoint data 0；只代表 transport gate，尚未代表 CRC。
- 下一站：`mp4_bridge.decode_classified_capture` L231–241 讀這些 receipt，再以 `make_archive` L93–122 建 `host_decode/manifest.json`。
- 讀完應能回答：本地 `Packet_0.bin` 如何變成 Host 的 `Packet_1.bin`／`Grid_1.bin`，同時保留 `_C1` run 身分？

### A6．fresh decode 的檔案交接與 MATLAB process

- 打開 [C1 host_decode manifest][a-c1-manifest]、[decode_job.json][a-decode-job]、[decode_command.json][a-decode-command]；配讀 [analysis.py][a-analysis] `decode` L14–80 與 [common.py][a-common] `matlab` L61–82。
- `analysis.decode` 只把收進來的 raw 和 public PHY／PTRS 複製到 receiver 工作區；`common.matlab` 寫 `HELIX_HOST_JOB_V1` 再 `Popen(matlab -batch ...)`。
- 輸入 `Grid_1.bin`、`public_phy.mat`、`ptrs.mat`；輸出 backend summary、decoded TB、channel MAT、log。原 MP4／TX reference 不傳給數值 decoder。
- 下一站：[helix_host_backend.m][a-backend] 的 `decode` L90–116；這是 MATLAB process 讀 job JSON 的檔案交接。
- 讀完應能回答：fresh 指的是哪一次解碼？為何此成功案例不能用來宣稱 persistent worker 已跑 live？

### A7．從數值結果到 chunk receipt

- 打開 [helix_host_backend.m][a-backend] 的 `build_decoder` L140–206、`decode_received_grid` L208–336；CE／MMSE／PTRS L244–275，demap L277，rate recovery／LDPC／CB／TB CRC L300–308。
- 再讀 [mp4_bridge.py][a-bridge] `validate_chunk` L124–139 與 [analysis.py][a-analysis] `validated_analysis` L93–113：先驗 actual CRC，再驗 wire chunk／file identity，reference 只作 decode 後的比對。
- 讀 [C1 CHUNK_RECEIPT.json][a-c1-chunk] 與 [C0 CHUNK_RECEIPT.json][a-c0-chunk]：各 `[0,0,0]` CB errors、TB CRC pass，TB 各 2,688 bytes，總計 6/6 CB；不是單塊 6 CB。
- 下一站：兩塊 validated TB 交給 `assemble_received`，並保留 [C1 analysis summary][a-c1-summary] 中的 raw SHA、backend SHA、attempt ID。
- 讀完應能回答：何時才知道這是 C1 的資料？查哪個欄位能證明 TB 對應此 raw／decoder？

### A8．保留原失敗，定位到後處理邊界

- 打開 [BATCH_RESULT.json][a-batch-result]、[原 FAILED.json][a-partial-failed] 與 [operator.stderr][a-stderr]；配讀 `mp4_bridge.execute_live` L214–228。
- 原 batch 在 `completed_chunks=2` 後 inline assembly 出現 `[Errno 9] Bad file descriptor`；exception 只保存 `str(e)`，沒有原始 syscall traceback。
- partial 中已寫出 `recovered.mp4`，尚無 `output_media.json`／`FILE_RECEIPT.json`：邊界是寫檔後、媒體 receipt 發布前；精確根因 UNKNOWN。
- 下一站：[POSTPROCESS_RECOVERY_RECEIPT.json][a-recovery] 記錄同批 TB 的獨立 Host recovery；原 batch 與 partial 不覆寫。
- 讀完應能回答：為什麼後處理失敗不會取消已執行 RF 的用量，也不能把原 exit 1 改為成功？

### A9．同批 TB 經獨立 postprocess 重組

- 打開 [FORMAL_VERIFIED_COMMAND.json][a-post-command]、[mp4_postprocess.py][a-post] `_source_chunks` L40–118／`execute` L121–173，以及 [正式 POSTPROCESS_RESULT.json][a-post-result]。
- 當日命令 `python3 -m helix_host.mp4_postprocess` 明確傳入原 `--source-batch`，另設新 output／receipt roots；驗兩個 run／raw／CRC／chunk identity 後呼叫 `bridge.assemble_received` L149–180。
- assembler 輸入只有 validated received TB 與不含原始檔路徑的 assembly profile；按 wire index 組 `[0,1]`，重建 4,193-byte MP4，SHA `e49d34e7953c3408549fc6c6ce914048c2a6d558da47513d32ba78d2e09d33e4`。
- 下一站：[正式 FILE_RECEIPT.json][a-file-receipt] 與 media receipt；本次 `new_rf_tx=0`、board commands=0、MATLAB decode=0。
- 讀完應能回答：為何可先收到 C1 仍重建？為何只能用同批 saved TB，不能拿 TX reference 補缺？

### A10．區分媒體檢查、啟動播放器與人工確認

- 打開 [正式 FILE_RECEIPT.json][a-file-receipt]：Chrome headless video decode-to-end PASS；這次 formal postprocess 自己的 `playback=NOT_RUN` 保留。
- 原 recovery 檔另有 [PLAYBACK_CONFIRMATION.json][a-playback]／[PLAYBACK_ADDENDUM.md][a-playback-note]：操作者在 Chrome 開啟同一 SHA 的 recovery 檔後回覆「有 看到了」，屬 operator-attested visible playback。
- [NATIVE_PLAYER_ADDENDUM.md][a-native-note] 的原生 GStreamer decode exit 0 與 Totem 開啟嘗試是別一層；尚無原生 GUI 人工播放確認。fixture 只有 video，audio 未測。
- 下一站：回到 [LIVE_REPORT.md][a-live-report]／[closeout REPORT.md][a-post-report]，用各 receipt 理解時間順序，勿用後來狀態改寫先前 receipt。
- 讀完應能回答：自動解碼 PASS、播放器 process 啟動、操作者目視確認，分別能證明什麼？

### 此路線的版本與 linked source 注意事項

本輪只核對必要入口的小型 source：`mp4_bridge.py`、`analysis.py`、`common.py`、`cli.py`、`helix_host_backend.m` 與 [舊 RUNTIME_PINS.json][a-pins] 相同；`application.py` 已不同。原 `application.py` SHA `351f85c016d26d6d4fb4c212ae33377bd0a5ba0166c10b1785f489b7d4428741` 與 `scripts/helix_p0_protocol.py` SHA `6941405d828cc72baf9e5517948eb43ceb20a662a89e85efc6ef07ed6a884a81` 都可由 commit `8e5484cf10682ca6e7c1dd707179974561ea43f7` 的 blob 取得，已對應舊 pins。以唯讀 `git show 8e5484cf1:scripts/helix_host/application.py` 閱讀原 `assemble` L78–118、`media_validate` L17–41、`verify` L121–130；原 protocol 的 `collect_data_chunks` L493 起、`assemble_anti_copy` L709 起。當前 [application.py][a-application] `assemble` L122–164 及 [helix_p0_protocol.py][a-protocol] 同名函式可供理解現行延伸，不能冒充當日 source。

`mp4_postprocess.py` 的舊版本可看 [SOURCE_DIFF.patch][a-post-diff] 與 [SOURCE_CHECK.json][a-post-source]（當日 SHA `2d4d1c42ce4a5ff73b9f2e5fe7fdf13b86bc77eb91776375499e2e92bba2fcba`）；當前檔已加入多塊／persistent 分支。本輪沒有執行 `verify_sources`：僅從 source 可知它會驗全組 pins，因此已發現的 shared-source mismatch 足以阻止舊入口，歷史 PASS 不代表目前可直接再跑。

C++ binary 的組成以 build receipt／link map 為準：本 campaign 的 `mp4_runner.o`；`HELIX_BATCH_A_A02_RX8_HOST_INTEGRATION_001/candidate/build` 的 `radio_control_10392.o`、`udp_transport.o`；`HELIX_RX73_PRE_PRIMING_STATUS_READ_ISOLATION_001/candidate/build` 的 `helpers.o`、`runtime_observer.o`、`rfdc_runtime_snapshot.o`；以及 `research/exact4900_campaign_a_retest_01/builds/build_001/cmake/libHELIX.a`。兩個 RX8 object 的 `.d` 明確指向 `research/exact4900_candidate_fix/build_abr_cc_successor/reports/rx8_host_length_buffer_parser_contract_qualification_001/candidate/lib/` 中的 source。`sealed_runner_base.inc` 也 include `fresh015_tx_fragmentation_completion_barrier_reproducibility_5x_successor_001/source_overlay/experiment_runner_10392.cpp`，不是當前 `experiments/` 同名 runner；其他 object 的 source association 應沿各自 build receipt 查，不能僅由同名推斷。

### 示範雙向查找

- REPORT → raw／decoder／版本：從 [LIVE_REPORT][a-live-report] → [recovery receipt][a-recovery] 的 `chunk_results` → [C1 RUN_BINDING][a-c1-binding]／[RUN_RESULT][a-c1-result] → [host_decode manifest][a-c1-manifest]／[summary][a-c1-summary] → [decode job][a-decode-job]／[command][a-decode-command]。`RUN_BINDING.runner_sha256` 接 [BUILD_RECEIPT][a-build]；summary 的 `backend.sha256` 接 [RUNTIME_PINS][a-pins]。
- 函式 → 測試 → 結果：`reverse_context` → [check_reverse_order_offline.py][a-reverse-test] L24–41、L56–100（失敗時不進 C0 的 mock）、L103–118（saved synthetic 反序重組）→ [offline_checks/RESULTS.json][a-reverse-test-result]。它是 offline/mock，live 證據仍是上述另一批 receipts。
- `_receipt_ok`／`_source_chunks`／`execute` → [OFFLINE_TESTS_FINAL.json][a-post-tests] 的 missing chunk、CRC、chunk identity、run ID、raw SHA 拒絕與 injected media EBADF → [closeout REPORT][a-post-report]。該目錄未找到獨立保存的測試 driver；可追 receipt 與結果，但不能憑此宣稱已定位可重跑測試入口。這些歷史測試本輪未重跑，注入 EBADF 不證明原錯誤根因。

[a-launch]: ../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001/MANUAL_LIVE_COMMAND.sh
[a-exit]: ../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001/OPERATOR_COMMAND_RESULT.json
[a-adapter]: ../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001/reverse_order_bridge.py
[a-context]: ../results/operator_campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001/RUN_CONTEXT.json
[a-plan]: ../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/application_plan/plan.json
[a-bridge]: ../scripts/helix_host/mp4_bridge.py
[a-child-command]: ../results/operator_campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001/CHUNK_1_COMMAND.json
[a-run-chunk]: ../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/candidate/run_chunk.py
[a-capture]: ../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/candidate/live_capture.sh
[a-runner]: ../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/candidate/mp4_runner.cpp
[a-inc]: ../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/candidate/sealed_runner_base.inc
[a-core]: ../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/candidate/barrier_repro_core.hpp
[a-build]: ../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/BUILD_RECEIPT.json
[a-build-script]: ../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/BUILD_CANDIDATE.sh
[a-link]: ../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/candidate/build/link.map
[a-c1-binding]: ../results/operator_campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001_C1/RUN_BINDING.json
[a-c1-result]: ../results/operator_campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001_C1/RUN_RESULT.json
[a-c0-result]: ../results/operator_campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001_C0/RUN_RESULT.json
[a-classifier]: ../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/candidate/classify_mp4.py
[a-c1-manifest]: ../results/operator_campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001_C1/host_decode/manifest.json
[a-decode-job]: ../results/operator_campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001_C1/host_decode/analysis/split7_2x/logs/decode_job.json
[a-decode-command]: ../results/operator_campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001_C1/host_decode/analysis/split7_2x/logs/decode_command.json
[a-analysis]: ../scripts/helix_host/analysis.py
[a-common]: ../scripts/helix_host/common.py
[a-backend]: ../matlab/helix_host_backend.m
[a-c1-chunk]: ../results/operator_campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001_C1/host_decode/CHUNK_RECEIPT.json
[a-c0-chunk]: ../results/operator_campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001_C0/host_decode/CHUNK_RECEIPT.json
[a-c1-summary]: ../results/operator_campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001_C1/host_decode/analysis/split7_2x/summary.json
[a-batch-result]: ../results/operator_campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001/BATCH_RESULT.json
[a-partial-failed]: ../results/operator_campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001/received_application/application/assembly_20261015T115639_115685.partial/FAILED.json
[a-stderr]: ../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001/operator.stderr
[a-recovery]: ../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001/POSTPROCESS_RECOVERY_RECEIPT.json
[a-post-command]: ../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_POSTPROCESSING_AND_DEMO_CLOSEOUT_001/FORMAL_VERIFIED_COMMAND.json
[a-post]: ../scripts/helix_host/mp4_postprocess.py
[a-post-result]: ../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_POSTPROCESSING_AND_DEMO_CLOSEOUT_001/FORMAL_VERIFIED_RECEIPTS/POSTPROCESS_RESULT.json
[a-file-receipt]: ../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_POSTPROCESSING_AND_DEMO_CLOSEOUT_001/FORMAL_VERIFIED_OUTPUT/application/assembly_20261015T124453_855660/FILE_RECEIPT.json
[a-playback]: ../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001/PLAYBACK_CONFIRMATION.json
[a-playback-note]: ../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001/PLAYBACK_ADDENDUM.md
[a-native-note]: ../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001/NATIVE_PLAYER_ADDENDUM.md
[a-live-report]: ../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001/LIVE_REPORT.md
[a-post-report]: ../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_POSTPROCESSING_AND_DEMO_CLOSEOUT_001/REPORT.md
[a-pins]: ../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/RUNTIME_PINS.json
[a-application]: ../scripts/helix_host/application.py
[a-protocol]: ../scripts/helix_p0_protocol.py
[a-post-diff]: ../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_POSTPROCESSING_AND_DEMO_CLOSEOUT_001/SOURCE_DIFF.patch
[a-post-source]: ../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_POSTPROCESSING_AND_DEMO_CLOSEOUT_001/SOURCE_CHECK.json
[a-reverse-test]: ../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001/check_reverse_order_offline.py
[a-reverse-test-result]: ../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001/offline_checks/RESULTS.json
[a-post-tests]: ../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_POSTPROCESSING_AND_DEMO_CLOSEOUT_001/OFFLINE_TESTS_FINAL.json

<a id="case-b"></a>
## 案例 B：16QAM synthetic smoke 的 DATA_READY 碰撞，以及獨立 recovery

先讀 [原 REPORT][b-report] 與 [recovery 補充][b-recovery-report]：`synthetic_positive_006` 仍是 fresh decode 通過、交接失敗；較新的 `recovery_001/run_001` 是 **`MP4_16QAM_VALID_JOB_HANDOFF_PASS` / `LIVE_NOT_EXECUTED`**。兩者是不同 attempt；不可用 recovery 改寫原失敗。以下只跟讀已存在的程式與收據，不執行命令。

本例的 raw 97,440 bytes、decoded TB 5,379 bytes、有效 application payload 5,315 bytes 是三種不同分母；CB CRC 為 6/6。兩個 attempt 都只處理 synthetic Chunk 0，沒有 acquisition binary、PCAP、板卡命令或 RF；不能讀成兩塊影片成功。

### B1．先定 run，再定命令

- 打開：[原結果][b-gate]、[原 source identity][b-identity]；入口 [run_dynamic_job_positive_smoke.py][b-smoke] 的 `run()`、`__main__`（17–29、120–122 行）。
- 作用：`--output` 指定唯一新 root，已存在即拒絕；原 shell 完整 argv 未見獨立外層 command receipt，不把 parser 形狀當已保存命令。
- 輸入→輸出：前輪 `run_001/decode/jobs/JOB_000` → `synthetic_positive_006/WORKER/jobs/JOB_000`；實際 MATLAB argv 另存在 [WORKER/COMMAND.json][b-command]。
- 下一站：B2 fixture；讀完應回答：我現在讀的是哪次 attempt，哪條命令會啟動 MATLAB？

### B2．複製 fixture 時，資料與控制狀態一起進來

- 打開：[smoke source][b-smoke] `run()` 21–35 行，關鍵為第 29 行 `shutil.copytree(..., ignore=shutil.ignore_patterns('analysis'))`。
- 作用：只排除 `analysis`，沒有排除來源 job 根層 `DATA_READY.json`、`JOB_RECEIPT.json` 或 `preview`。
- 輸入→輸出：synthetic raw 和 public/plan 可重用；舊 job 狀態也被複製。對照 [碰撞 root 的 DATA_READY][b-stale]，其 `receipt.path` 仍指前輪 application integration 的 JOB。
- 下一站：B3；讀完應回答：為什麼 raw 副本可當本次輸入，舊 DATA_READY 卻不能當本次交接成果？

### B3．run context、profile 與 worker config 綁定

- 打開：[smoke source][b-smoke] `run()` 36–62 行；實例 [WORKER_CONFIG.json][b-config]、[SYNTHETIC_RUN_CONTEXT.json][b-context]。
- 作用：以 plan 的 PHY/profile 契約設定 `PROFILE_0`，只接受 `JOB_000`、raw index 0、attempt `SYNTHETIC_0`、固定 output；`validate_adapter()` 核對封存 worker source pins。
- 輸入→輸出：plan/profile/raw descriptors → run context 與 config。reference 留在 Python context，稍後才比對；不是 MATLAB job 的輸入欄位。
- 下一站：B4；讀完應回答：job identity、raw hash、output path 分別在哪份檔案固定？

### B4．啟動一個 persistent MATLAB process

- 打開：[persistent_decode.py][b-pd] `MatlabClient.start()`（303–323 行），呼叫者是 [smoke source][b-smoke] 65 行；實例 [COMMAND][b-command] 與 [READY][b-ready]。
- 作用：`subprocess.Popen` 是 process 邊界；`-batch` 呼叫 `helix_persistent_decode_worker(WORKER_CONFIG.json)`，candidate MATLAB path 以 `-begin` 加入。
- 輸入→輸出：worker config → `READY_BEFORE_INIT.json`、`READY.json`；config/public/hash/初始化錯誤會停在這層，尚不是數值 decode。
- 下一站：B5；讀完應回答：為什麼 `READY` 只證明初始化，不能代表任何 TB 已解碼？

### B5．Python dispatcher 建立接收端工作副本

- 打開：[smoke source][b-smoke] 68–69 行與 [analysis.py][b-analysis] `decode()`（14–40 行）。
- 作用：smoke 把 `analysis.matlab` 接至 `client.decode`；`analysis.decode` 驗 manifest/backend identity，再複製 raw 成 `receiver/Grid_0.bin`，組成 decode job。這是函式呼叫，不是第二個 MATLAB process。
- 輸入→輸出：archive `raw/Packet_0.bin` → analysis 的 receiver 副本/public → `operation='decode'` job；參數只有 public/PHY/raw/output，沒有 reference。
- 下一站：B6；讀完應回答：檔名從 Packet 變 Grid 時，如何確保還是同一筆 raw？

### B6．動態 COMMIT → JOB 的檔案交接

- 打開：[live_worker.py][b-live-worker] `CaptureClient.decode()`（82–101 行）與 [persistent_decode.py][b-pd] `MatlabClient.decode()`（325–354 行）。
- 作用：檢查 raw index/attempt/output 與 capture evidence，先寫 `COMMIT_000.json`，再由父類發布 `JOB_000.json` 並等 DONE。`CaptureClient` 名稱與 `LIVE` contract 不會把 synthetic 證據變成 live。
- 輸入→輸出：Python job + raw descriptor + run-context hash → [COMMIT][b-commit]、[JOB][b-job]；COMMIT 綁 job hash 與 raw hash，這是檔案 IPC。
- 下一站：B7；讀完應回答：為什麼 persistent worker 能在啟動後接新 raw，仍不接受任意替換的 job？

### B7．MATLAB 封套先驗身分，再進 DSP

- 打開：[封存 generated worker][b-m-worker] `helix_persistent_decode_worker()`（69–110 行）；來源版本見 [worker SOURCE_IDENTITY][b-worker-identity]。
- 作用：檢查 COMMIT/run context/job hash、欄位白名單、profile、raw hash、允許的 receiver/output 路徑；全部通過才 `attempt_count += 1` 並呼叫 `decode_received_grid()`。
- 輸入→輸出：`JOB_000.json` + `COMMIT_000.json` + `Grid_0.bin` → 一次數值 decode；此 generated 檔含實際 DSP 函式，並非在此直接呼叫 `helix_host_backend('decode')`。
- 下一站：B8；讀完應回答：原始 backend、generated worker 與當次 MATLAB process 是什麼關係？

### B8．數值解碼與 6/6 CRC 的來源

- 打開：[generated worker][b-m-worker] `decode_received_grid()`（310–455 行）、主迴圈保存與 DONE（110–134 行）。
- 作用：raw unpack → CE/MMSE EQ/PTRS → `nrPDSCHDecode` → `nrDLSCHDecoder`；另以 `nrRateRecoverLDPC`/`nrLDPCDecode`/CB desegment/TB CRC 交叉核對。
- 輸入→輸出：97,440-byte Grid → 5,379-byte `decoded_tbs/Attempt_0.tb`、channel MAT、[backend_summary][b-backend]、[DONE_000.json][b-done]；後兩者給出 CB `[0,0,0,0,0,0]` 與 `JOB_DECODE_PASS`。
- 下一站：B9；讀完應回答：是哪六個 CB、哪份 raw、哪個 decoder 產生這個 PASS？

### B9．Python identity gate 與新的 JOB_RECEIPT

- 打開：[smoke source][b-smoke] 71–85 行與 [persistent_decode.py][b-pd] `validate_decoded()`（395–418 行）；成果為 [原 smoke 新 receipt][b-receipt]。
- 作用：把 analysis summary 綁回 raw hash/attempt/index；此時才將 decoded TB 與 reference 比對，再檢查 HLXAPP file ID/chunk index/total/size/payload length。
- 輸入→輸出：fresh decoded TB + context reference → `DECODED_JOB_PASS` receipt。reference 是解碼後比對，沒有補齊 payload；此 smoke 把 receipt 寫在 `analysis/split7_2x/`。
- 下一站：B10；讀完應回答：數值 CRC 與 application identity 各證明什麼，為何 receipt 存在還不等於 ACCEPT？

### B10．DATA_READY 碰撞，ACCEPT 因此未送出

- 打開：[smoke source][b-smoke] 86–93、111–118 行，[common.py][b-common] `put()`（27–30 行），以及 [FAILURE][b-failure]、[舊 DATA_READY][b-stale]、[WORKER_EXIT][b-exit]。
- 作用：`put()` 以 `path.open('x')` 拒絕覆寫；第 87 行因 B2 的舊檔丟 `FileExistsError`，因此第 90 行 `client.ack(...,'ACCEPT')` 沒有執行。
- 輸入→輸出：已有舊 DATA_READY 的新 root → failure/ABORT；MATLAB 等 ACK 時看到 ABORT，留下 `STOP_FAILED`、attempt 1、accepted 0、exit 1。舊 DATA_READY 的存在不可當本次發布成功。
- 下一站：B11；讀完應回答：這是 fixture/交接錯誤，哪項證據支持「數值已完成」且「RF 尚未開始」？

### B11．獨立 recovery 的白名單準備

- 打開：[recovery_smoke.py][b-recovery-source] `_verify_pinned_sources()`（52–101）、`_prepare()`（104–253）、`main()`（426–438 行），與 [PREFLIGHT][b-preflight]。
- 作用：建立全新 root，只複製 raw、plan、三個 public 檔，重建 manifest/seal/context/config；預檢新 archive 恰為 7 個輸入檔，控制/結果路徑必須不存在。原失敗 attempt 保留。
- 輸入→輸出：同份 source raw → `recovery_001/run_001/WORKER/jobs/JOB_000`，新 attempt `SYNTHETIC_RECOVERY_001_CHUNK_0`。補充報告保存真實 `recovery_smoke.py prepare` 及 `execute --root .../recovery_001/run_001` 命令；prepare 為 Host 產檔，execute 會啟動 MATLAB，這輪只讀。
- 下一站：B12；讀完應回答：哪個 launch marker 會阻止同一完成 root 再執行，為何不能整包複製舊 job 當 fixture？

### B12．讀最新收據，確認 recovery 的有限結論

- 打開：[recovery source][b-recovery-source] `_execute()`（256–368 行），[RECOVERY_RESULT][b-recovery-result]、[DATA_READY][b-recovery-ready]、[ACK][b-recovery-ack]、[WORKER_EXIT][b-recovery-exit]、[POSTCHECK][b-postcheck]。
- 作用：沿相同 CaptureClient/dispatcher/generated worker fresh decode；保存根層正式 receipt → 新 DATA_READY → ACK ACCEPT，檢查 ACK 綁本次 DONE hash，最後正常退出。
- 輸入→輸出：一筆 synthetic Chunk 0 → CB 6/6、TB CRC/identity PASS、accepted 1、exit 0。preview 仍 `PENDING`；數值 job/Matlab process 各 1，RF/acquisition/authorization 各 0。
- 讀完應回答：為何最新狀態可寫 Host valid-job handoff PASS，仍不能寫兩塊 16QAM RF PASS、assembly PASS 或 preview COMPLETE？

### 函式 → 測試 → 結果的最小例

從 [live_worker.py][b-live-worker] `prepare_adapter()`（25–68 行）出發，跟到 [test_live_worker.py][b-test] `test_adapter_changes_envelope_only_and_preserves_exact_dsp_tail()`（131–142 行），再讀 [LIVE_WORKER_MOCK_RESULT_003.json][b-test-result]：12 tests、0 failures/errors，但 `matlab_runs=0`，其範圍明載 `MOCK_CONTROL_AND_RECEIPT_GATES_ONLY_NO_NUMERICAL_REEXECUTION`。同檔 155–176 行的 `test_two_serial_jobs_validate_before_accept_and_defer_preview()` 測交接順序；數值 fresh decode 的證據則必須接回本例原 DONE 或 recovery DONE/receipt，不能由 mock tests 推定。

### 本例版本定位與分支

- `acquisition_candidate_003` 的 [BINDING][b-binding] 綁 binary SHA `707f1673c4b81b7a4b9936676e13b21ac3af200753a7a55abc3457184ebada1f`；兩個 smoke 都只驗身分，未執行 binary。
- [worker SOURCE_IDENTITY][b-worker-identity] 綁 generated worker SHA `5e9b387510c68cea0dbc410d8edd79d7b788027202606c216e8da5be209f2eee` 與 canonical backend SHA `7b717c8a8dc474398f18216d26f04e529a5fe3cb1d55cd7452d7c9278e014e30`。本輪必要入口核對：其六個 source pins 皆仍相符，recovery script 也與 PREFLIGHT descriptor 相符；不以 Git HEAD 代替這組 identity。
- synthetic：本例重用已保存 synthetic raw，重新執行數值 decoder；不是新 RF。replay：保存的 raw 重新解碼，原 capture provenance 另由 manifest 保留。mock：上述 tests 替換 numerical backend/捕捉邊界，不是 fresh decode。live 分支在 `live_worker.py` `capture_archive()`（104–130）、`LiveWorker.consume()`（173–212）；它另接真實 capture validator/evidence，本例沒有走到。
- `analysis.py` summary 的 `backend` 欄位指出 canonical backend；當次實際執行的 generated worker 必須由 COMMAND/config/source identity 補足追蹤，不能只看 summary 的單一 `backend.path`。

[b-report]: ../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/REPORT.md
[b-gate]: ../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/SMOKE_GATE_RESULT.json
[b-identity]: ../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/SOURCE_IDENTITY.json
[b-smoke]: ../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/tests/run_dynamic_job_positive_smoke.py
[b-command]: ../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/synthetic_positive_006/WORKER/COMMAND.json
[b-config]: ../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/synthetic_positive_006/WORKER/WORKER_CONFIG.json
[b-context]: ../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/synthetic_positive_006/SYNTHETIC_RUN_CONTEXT.json
[b-ready]: ../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/synthetic_positive_006/WORKER/READY.json
[b-commit]: ../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/synthetic_positive_006/WORKER/ipc/COMMIT_000.json
[b-job]: ../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/synthetic_positive_006/WORKER/ipc/JOB_000.json
[b-done]: ../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/synthetic_positive_006/WORKER/ipc/DONE_000.json
[b-backend]: ../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/synthetic_positive_006/WORKER/jobs/JOB_000/analysis/split7_2x/backend_summary.json
[b-receipt]: ../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/synthetic_positive_006/WORKER/jobs/JOB_000/analysis/split7_2x/JOB_RECEIPT.json
[b-stale]: ../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/synthetic_positive_006/WORKER/jobs/JOB_000/DATA_READY.json
[b-failure]: ../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/synthetic_positive_006/FAILURE.json
[b-exit]: ../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/synthetic_positive_006/WORKER/WORKER_EXIT.json
[b-pd]: ../scripts/helix_host/persistent_decode.py
[b-analysis]: ../scripts/helix_host/analysis.py
[b-common]: ../scripts/helix_host/common.py
[b-live-worker]: ../research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/candidate/live_worker.py
[b-m-worker]: ../research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/worker_adapter_001/generated/helix_persistent_decode_worker.m
[b-worker-identity]: ../research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/worker_adapter_001/SOURCE_IDENTITY.json
[b-binding]: ../research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/acquisition_candidate_003/BINDING.json
[b-recovery-source]: ../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/recovery_001/recovery_smoke.py
[b-recovery-report]: ../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/recovery_001/REPORT_SUPPLEMENT.md
[b-preflight]: ../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/recovery_001/run_001/PREFLIGHT.json
[b-recovery-result]: ../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/recovery_001/run_001/RECOVERY_RESULT.json
[b-recovery-ready]: ../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/recovery_001/run_001/WORKER/jobs/JOB_000/DATA_READY.json
[b-recovery-ack]: ../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/recovery_001/run_001/WORKER/ipc/ACK_000.json
[b-recovery-exit]: ../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/recovery_001/run_001/WORKER/WORKER_EXIT.json
[b-postcheck]: ../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/recovery_001/run_001/POSTCHECK.json
[b-test]: ../research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/tests/test_live_worker.py
[b-test-result]: ../research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/tests/LIVE_WORKER_MOCK_RESULT_003.json
