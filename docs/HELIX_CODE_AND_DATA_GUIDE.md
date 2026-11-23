# HELIX 程式與資料導讀

`HELIX_DEVELOPER_CODE_AND_DATA_ORIENTATION_001` · 2026-10-19（Asia/Taipei）唯讀核對快照。

這份導航從 MP4／TX7.2x→RX7.2x→Host 開始。目的是讓你從命令找到程式、從結果回到資料與版本。行號只代表本次快照；之後以 symbol 搜尋定位。本輪只新增三份導航文件及 README 入口，沒有執行實驗或修改來源、既有證據與授權。

## 先用十分鐘建立方向

1. **先選案例與版本（2 分鐘）。** [案例 A](HELIX_TRACE_WALKTHROUGH.md#case-a) 是歷史 QPSK 兩塊真實 RF；[案例 B](HELIX_TRACE_WALKTHROUGH.md#case-b) 是 16QAM saved synthetic raw 的動態 worker。兩者不是同一個 launcher，也不是同一次 run。
2. **先追控制，再看數值（3 分鐘）。** 命令選 plan／candidate；Python 啟動 C++ 收資料，或把已保存 raw 交給 MATLAB。`CB 6/6` 是解碼結果；`DATA_READY` 是本次資料發布；`ACK` 的 `ACCEPT` 是 Python 發布接受決定，worker 是否已接收還要看終態的 `accepted_count`。這幾層要分開看。
3. **看資料角色（2 分鐘）。** MP4／waveform／public MAT 是輸入；raw／PCAP 是擷取證據；decoded TB 是解碼輸出；claim／JOB／DATA_READY 是 run 控制狀態。原始 raw 可被新離線工作明確引用，控制狀態不能當新輸入照搬。
4. **打開一份 receipt（3 分鐘）。** 沿 `path`、`sha256`、run／attempt／wire index 回溯。用 [20 個以內的執行節點表](HELIX_RUNTIME_SOURCE_MAP.tsv) 找 symbol、呼叫者、輸出和失敗條件，再照 [逐站導讀](HELIX_TRACE_WALKTHROUGH.md) 開檔。

先記住一個例子：RX7.2x raw 的 **97,440 bytes** 是 1740×14 complex grid；QPSK 解碼後 TB 是 **2,688 bytes／3 CB**，新 16QAM 是 **5,379 bytes／6 CB**。TB 長度不是 UDP 擷取長度；同樣大小的 raw 也不表示相同 modulation 或相同實驗。契約見 [16QAM sealed plan][plan16] 與 [BW_LOW source 核對][bwlow]。

## 本次版本座標：只在這裡記一次

Working tree：branch `20261016_RX8_MP4_Host`，HEAD `9ea1f5043c05770784bd1a704b122d29473b2193`。開始時已有 6 個 tracked 修改：兩份 Roadmap／handoff，以及 `application.py`、`mp4_postprocess.py`、`profiles.py`、`helix_p0_protocol.py`；另有未追蹤的 persistent／16QAM Python、MATLAB generator 與大量 research／results。這些既有修改保留；HEAD 並不代表本次所有可見程式或實際 binary。

| 身分 | 從哪裡確認 | 本次解讀 |
|---|---|---|
| 可編輯 working tree | [Host Python](../scripts/helix_host/)、[MATLAB backend](../matlab/helix_host_backend.m)、[Host C++](../lib/) | 看現在實作；不能直接代替過去執行時的來源 |
| 歷史 QPSK 實際 candidate | 案例 A 的 RUN_BINDING、BUILD_RECEIPT、RUNTIME_PINS | RF 結果保留；封存 binary、`.inc`、linked objects 與共享 Python 必須分別定位 |
| 16QAM 準備完成的 candidate_003 | [SOURCE_IDENTITY][identity16] → [BINDING][binding16] → [BUILD_RECEIPT][build16] | binary SHA `707f1673c4b81b7a4b9936676e13b21ac3af200753a7a55abc3457184ebada1f`；Host 準備證據存在，未執行 RF acquisition |
| 16QAM Python 封存副本 | [candidate](../research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/candidate/) 與 [source_final](../research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/source_final/)，由 SOURCE_IDENTITY 逐檔配對 | 入口在 candidate；source_final 用於版本追溯，不因同名就推定可互換 |
| 舊 QPSK wrapper | [原 pins 稽核所在 BINDING][binding16] 的 `legacy_runtime_pin_audit` | 封存稽核為 140 項中 137 相符，p0／application／profiles 三個共享 source 漂移；舊 gate 會拒絕，歷史 PASS 不等於現在可直接執行 |

**最新狀態有一筆必要補充。** [原 smoke REPORT][smoke-report]／`synthetic_positive_006` 確實 numerical PASS，但舊 DATA_READY 碰撞、accepted_count=0。其後獨立 [recovery 補充][recovery-report] 及 [RECOVERY_RESULT][recovery-result] 已記錄一筆 fresh decode、CB6/6、DATA_READY、ACCEPT、worker COMPLETE／exit 0。原 attempt 不改成 PASS；最新是 **單筆 synthetic Host 交接 PASS、16QAM RF NOT_EXECUTED**，preview PENDING，沒有新兩塊 live 影片。Roadmap／handoff 仍敘述原碰撞，讀到該段請接此補充；本輪不改寫它們。

前輪 [16QAM application 整合](../research/HELIX_MP4_16QAM_APPLICATION_CONTRACT_HOST_INTEGRATION_001/REPORT.md) 的兩塊 synthetic 數值、7,708-byte SHA exact 重組與原生影音解碼成果也保留。那是獨立 application 證據，不能與本次單筆 recovery 混成兩塊 live 結果。

## 執行地圖：先辨認是哪條路

箭頭標示：**呼叫**＝同一 process 的函式；**啟動**＝新 process；**檔案**＝以 manifest／receipt 交接；**控制**＝可能接觸板卡。圖中的上下游不是全部直接 call。

```text
共用 ./scripts/helix →[呼叫] cli.main → application.prepare →[檔案] plan/profile/waveform
以下是各自獨立入口，讀取所綁定的 plan／proposal：
QPSK 有限 N：mp4_multichunk.schedule → SCHEDULE
  ├─ run_synthetic →[檔案] synthetic raw → analysis.decode
  └─ mp4_bridge_schedule → HOST_ONLY child build/layout（不是16QAM入口）
歷史 QPSK 兩塊：reverse launcher → mp4_bridge
  →[啟動] child Python → recorder shell → C++ →[控制] ARM／FPGA
  →[檔案] raw/PCAP/classifier →[啟動] 每塊一次 MATLAB → decoded TB
  →[檔案] CHUNK_RECEIPT → 獨立 postprocess → assembler → media
新16QAM：run_live_batch.execute／execute-live子命令（尚未執行RF）
  → 先[啟動] persistent MATLAB並初始化，再[啟動] candidate_003 child/C++
  →[檔案] validated capture → live_worker.consume →[檔案] COMMIT/JOB
  → persistent MATLAB →[檔案] DONE → Python CRC/identity → JOB_RECEIPT/DATA_READY
  →[檔案] ACK ACCEPT → 下一塊；全批完成後 LIVE_POSTPROCESS_HANDOFF
  →[同process呼叫] mp4_live_postprocess.execute_saved_live → application.assemble → native_media
```

案例 B 從 saved synthetic raw 直接進 `live_worker`；**不經上圖 C++／ARM／FPGA**。案例 A 用每塊新啟 MATLAB 的舊路徑，**沒有 persistent IPC 或 DATA_READY／ACCEPT**。

| 分支／真入口 | 做什麼 | 命令副作用與限制 |
|---|---|---|
| [scripts/helix](../scripts/helix) → [cli.main](../scripts/helix_host/cli.py) | `profiles list`；`app prepare`；`run`；`decode`；`app assemble/verify/play` | list 為唯讀；prepare／decode 會產檔及可能啟 MATLAB；`run --execute-live` 可連板；名稱叫 preflight 不自動保證唯讀 |
| [archive.run](../scripts/helix_host/archive.py)，L11–91 | `--synthetic` 從 TX grid 數位縮放出 raw；`--replay` 匯入保存 raw；`--mock`／`--dry-run` 無 capture | 全部非新 RF；synthetic 不含 RF 通道；replay 後的 decode 可是新的計算，但擷取不是新的 |
| [mp4_multichunk](../scripts/helix_host/mp4_multichunk.py)，`application_contract/schedule/run_synthetic` | plan 驗證、有限清單及順序、逐 chunk stop gate | 目前限定 QPSK baseline；[mp4_bridge_schedule](../scripts/helix_host/mp4_bridge_schedule.py) 的 build/layout 仍 HOST_ONLY，不解鎖 live |
| [mp4_capture_decode](../scripts/helix_host/mp4_capture_decode.py)，`execute_live` | 舊兩塊 Bridge 的 deferred-assembly dispatch | 可操作板卡；仍受舊 pins／授權限制，不是新16QAM入口；[舊 Demo 操作說明][demo] 只用來理解當時流程 |
| [run_live_batch](../research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/candidate/run_live_batch.py) | 新16QAM proposal、有限兩塊 acquisition／worker／handoff | `execute-live` 可連板；[PENDING_LIVE_COMMANDS][pending16] 是待授權提案，不是已執行命令 |
| [recovery_smoke](../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/recovery_001/recovery_smoke.py) | 一筆 saved synthetic raw 的完整動態交接 | Host 產檔／啟 MATLAB；既有 root 已完成且 no-overwrite，不應照抄重跑 |
| [mp4_postprocess](../scripts/helix_host/mp4_postprocess.py)／[mp4_live_postprocess](../research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/candidate/mp4_live_postprocess.py) | 前者有舊 `--source-batch` 與 synthetic `--source-run --source-plan`；後者接新 live handoff，batch 內直接呼叫 `execute_saved_live`，也有獨立 CLI | Host 產檔；輸入資格不同，不能用 saved synthetic TB 填新 live 缺塊。native media 是影音解碼，GUI 播放另列 |

### C++ 真正編進哪一份來源

以 candidate_003 為例，從 [BUILD_COMMANDS](../research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/acquisition_candidate_003/BUILD_COMMANDS.json)、[link.map](../research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/acquisition_candidate_003/build/link.map) 與 [RUNNER_SPEC](../research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/acquisition_candidate_003/RUNNER_SPEC.json) 追下去：

- translation unit 是本 candidate 的 `source/mp4_runner.cpp`；它 include 本地 `sealed_runner_base.inc`，再 include 封存 successor 的 [experiment_runner_10392.cpp](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/fresh015_tx_fragmentation_completion_barrier_reproducibility_5x_successor_001/source_overlay/experiment_runner_10392.cpp)。因此不能直接用頂層 experiments 同名檔解釋 binary。
- linker 使用 RX73 pre-priming candidate 的 `runtime_observer.o`、`rfdc_runtime_snapshot.o`、`helpers.o`，以及 A02 candidate 的 `radio_control_10392.o`、`udp_transport.o`。後兩者的 `.d`／A02 build receipt 指向 [RX8 qualification candidate/lib](../research/exact4900_candidate_fix/build_abr_cc_successor/reports/rx8_host_length_buffer_parser_contract_qualification_001/candidate/lib/)；目錄有 RX8 字樣，不表示本次選的是 RX8，實際 route 仍 RX7.2x。
- archive 是 retest build_001 的 `libHELIX.a`；link map 列出抽入 `cmd_manager.cpp.o`、`streamer.cpp.o`、`helix.cpp.o`、`ldpc_configuration.cpp.o`。跟讀 [封存 streamer](../research/exact4900_campaign_a_retest_01/builds/build_001/source_snapshot/lib/streamer.cpp) 與 [cmd_manager](../research/exact4900_campaign_a_retest_01/builds/build_001/source_snapshot/lib/cmd_manager.cpp)，其必要 source hash 已核對當時 spec。其餘 support objects 依現存 pinned spec／receipt 定位，本輪未補齊每個 object 最初的 compiler command 鏈。

`streamer`／`cmd_manager` 將 `triggerTX`、`triggerRX`、split／enable 命令送到 ARM parser，再由 TX/RX driver 設 switch。[udp_driver.c](../arm_baremetal_app/udp_driver.c) 的 `process_request` L98–112 接 [cmd_parser.c](../arm_baremetal_app/cmd_parser.c) `cmdParse` L126–180；[tx_driver.c](../arm_baremetal_app/tx_driver.c) `changeTXsplit` L17–73／`triggerTX` L179–193，以及 [rx_driver.c](../arm_baremetal_app/rx_driver.c) `changeRXsplit` L23–111／`triggerRX` L138–168 是下一層。Tcl 連線行號見 TSV；這是 source 邊界導航，本輪沒有將 working-tree firmware／RTL 認定為板上部署版本。

## 資料地圖：按用途讀，不按資料夾名稱猜

| 類別與實際位置 | 產生者 → 消費者／是否必要 | 能否重建與身分依賴 |
|---|---|---|
| 可編輯 source：[scripts/helix_host](../scripts/helix_host/)、[lib](../lib/)、[include](../include/)、[matlab](../matlab/)、[ARM](../arm_baremetal_app/)、[FPGA source](../fpga/src/) | 開發者 → Python/MATLAB runtime 或編譯工具；對應入口需要 | source 本身不是 build cache；修改共享檔可能破壞舊 backend SHA pins |
| 封存 source：[source_final](../research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/source_final/)、[candidate_003/source](../research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/acquisition_candidate_003/source/) | builder／封存程序 → 編譯與 provenance 核對 | 歷史來源依賴；`.inc`／overlay 不可用同名 lib source 替代；不是看到副本即可刪 |
| binary／object：[candidate_003/build](../research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/acquisition_candidate_003/build/)、[build](../build/) | compiler/linker → launcher | 理論可編譯不等於可 byte-exact 重建；須保存 commands、依賴 object、archive、工具鏈；binary hash 綁在 authority／receipt |
| MP4／TB／waveform／profile：[16QAM application_plan](../research/HELIX_MP4_16QAM_APPLICATION_CONTRACT_HOST_INTEGRATION_001/run_001/application_plan/) | application.prepare／generator → acquisition、decoder公共設定、事後reference核對 | 執行必要輸入；plan 固定 file ID、chunk index、TB／waveform SHA。能否重建取決於原素材、generator與工具版本，不能先宣稱可刪 |
| 執行控制：[proposal_001](../research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/proposal_001/)、[recovery WORKER](../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/recovery_001/run_001/WORKER/) | authority／launcher／Python／MATLAB → 每次 gate | authorization／claim／RUN_CONTEXT／COMMIT／JOB／DONE／ACK／DATA_READY 綁當次身分；不能複製成新 run 的有效狀態，重啟也不恢復額度 |
| 原始擷取：[案例 A 指定 batch][batch-a] 的 engine/raw、observers PCAP | C++／recorder → classifier／decode | 是歷史測量，不能由 TX reference 重建；manifest／transport／PCAP 身分要一併讀 |
| synthetic raw：[原16QAM JOB_000](../research/HELIX_MP4_16QAM_APPLICATION_CONTRACT_HOST_INTEGRATION_001/run_001/decode/jobs/JOB_000/) | 數位 fixture → saved-raw smoke | raw 可被新工作明確引用；同目錄還有舊 receipt、preview、DATA_READY，整包 copytree 會混入控制狀態 |
| 衍生輸出：analysis/channel、decoded_tbs、summary、application/assembly | decoder／assembler／media → postprocess／Monitor／人 | 給定 raw 與正確版本才可能重算；新計算是新結果，不能覆寫歷史結果或繼承歷史 PASS |
| vendor／generated／build：[fpga/IP_REPO](../fpga/IP_REPO/)、[HELIX](../HELIX/)、[HELIX_2022_license_run](../HELIX_2022_license_run/)、[sdimage](../sdimage/) | 手寫 IP、vendor IP、Vivado／封裝工具混合 → build／部署 | `fpga/IP_REPO` 含自訂模組，不是全 vendor；`HELIX/` 含 xpr/srcs/gen/cache。SD/BOOT 不是一般 cache；本輪未資格重建性，也未選全專案唯一 checkout |
| 文件與歷史報告：[docs](./)、[research](../research/)、[results](../results/) | 作者／測試 → 導讀、交接、結果判讀 | REPORT 是索引，receipt 才提供具體 run 關係；舊文件的「目前」有日期邊界。research 也包含正在用的 code，不是純報告區 |

沒有遞迴計算磁碟容量或對全專案重算 hash。本輪只核對必要入口與既有 source identity；同名、同大小、相同內容均不足以判定可刪，因路徑可能已寫入 manifest／pin。

## 證據地圖與錯誤分層

從 REPORT 開始，讀它連到的 RESULT／POSTPROCESS receipt，先固定 batch／attempt，再沿 manifest 的 raw descriptor、analysis 的 input／decoded descriptor、plan 的 profile 與 source identity。不要掃資料夾挑「最新 analysis」代替 receipt 指定的 revision。反方向則從 symbol 搜尋 caller，再找測試 source 與**該次**測試結果；實例在兩條 [trace](HELIX_TRACE_WALKTHROUGH.md)。

| 現象 | 先開哪一層 | 能說到哪裡 |
|---|---|---|
| `BACKEND_CHANGED`／pin mismatch | plan backend_identities、RUNTIME_PINS、candidate BINDING | 來源身分不符合；尚不能指向 RF／RTL |
| raw 缺少／timeout／長度錯 | child RUN_RESULT、engine transport、PCAP、budget | Host 擷取邊界與已消耗用量；no-data 根因仍需獨立證據 |
| CB／TB CRC fail | 該 raw 對應的 backend_summary／decoded TB／public PHY | 接收數值與 profile 邊界；不要拿另一 run 的 PASS 補 |
| `DATA_READY.json` FileExistsError | 當次 job root、JOB_RECEIPT、DONE、ACK、WORKER_EXIT | 可能已解碼但未交接；看 receipt 身分，不以檔案存在當新 PASS |
| 重組／媒體失敗 | SOURCE_VALIDATION、CHUNK_RECEIPT、FILE_RECEIPT／partial、media receipt | 可與先前 RF／decode 成功並存；檔案已寫不表示完整發布或播放 |

ARM／FPGA 先讀執行節點表中的控制介面和 split route；source 路由核對不證明此刻板上 image。再往 sensing 延伸時，先從同筆 analysis 的 `channel/*.mat`、raw SHA 與 packet index 讀 [Monitor 資料契約](../tools/helix_live_monitor/README.md)，後續方向見 [Roadmap](HELIX_CURRENT_ROADMAP.md)。保存 CFR 不自動具備跨筆相位、時間或 sensing 資格。

## 維護方式與待決策項目

方向看 [Roadmap](HELIX_CURRENT_ROADMAP.md)，實驗交接看 [handoff](HELIX_BATCH_A_CURRENT_HANDOFF.md)，通用 CLI 概念看 [操作流程](HELIX_OPERATOR_AND_APPLICATION_WORKFLOW.md)。這份導讀只保留導航，不複製完整歷史。新增版本時更新對應節點的 source／receipt／status，保留 symbol，並確認連結仍存在。

以下留待下一輪決策，本輪未實作：

- 是否將已有 recovery supplement 的導航補進 handoff／Roadmap，避免只讀摘要停在舊失敗。
- 是否為舊 QPSK wrapper 建立明確封存 runtime 或標記歷史入口；不能直接換 expected hashes 宣稱恢復資格。
- 是否將 fixture staging 的「輸入白名單／控制檔隔離」整理為共用契約；以本次 recovery 的實際經驗為起點。
- 是否統一有限 scheduler 與 16QAM batch 的入口，以及整理可重建 build；須先定義相依與回歸範圍，再決定搬檔／刪除。

[plan16]: ../research/HELIX_MP4_16QAM_APPLICATION_CONTRACT_HOST_INTEGRATION_001/run_001/application_plan/plan.json
[bwlow]: ../research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/bwlow_contract/REPORT.md
[identity16]: ../research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/SOURCE_IDENTITY.json
[binding16]: ../research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/acquisition_candidate_003/BINDING.json
[build16]: ../research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/acquisition_candidate_003/BUILD_RECEIPT.json
[smoke-report]: ../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/REPORT.md
[recovery-report]: ../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/recovery_001/REPORT_SUPPLEMENT.md
[recovery-result]: ../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/recovery_001/run_001/RECOVERY_RESULT.json
[pending16]: ../research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/PENDING_LIVE_COMMANDS.md
[demo]: ../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_POSTPROCESSING_AND_DEMO_CLOSEOUT_001/DEMO_OPERATION.md
[batch-a]: ../results/operator_campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001
