# HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001 — Live result supplement

本文件保存後續 recovery 與各次 live 結果；最新為下節2026-10-20原Chunk1對照的 `CONTROL_FAIL`。先前原Chunk0單次transport＋fresh decode PASS，以及原Chunk1完整收包／fresh CRC FAIL均保留。原始 `REPORT.md` 依 `SOURCE_IDENTITY.json` 還原至封存 bytes。

## 原 Chunk 1 單次對照：`HELIX16QAM_10DB_CHUNK1_RECHECK_005`（2026-10-20 00:44）

**本筆已實際執行，分類 `CONTROL_FAIL`；batch `STOP_FAILED_NO_RETRY`。未取得合法 raw，無法判定前八個 OFDM symbols 異常是否重現。** 不是 `LIVE_NOT_EXECUTED`，也不能把本筆稱為 0-byte `timeout_no_data` 或 fresh CRC FAIL。完整機器索引見 [CHUNK1_RECHECK_005_REVIEW.json](CHUNK1_RECHECK_005_REVIEW.json)。

操作者明確核准至2026-10-20 01:15台灣時間，確認未reboot、BOOT/session、10 dB接線與RFDC設定未變、板卡仍獨占且無已知硬體異常。沿用 session `HELIX_SUCCESSOR_OPERATOR_ATTESTED_20261019_CONTINUITY_10DB_003`；BOOT為operator attestation，非active SD／PL hash讀回。10 dB類比過載裕量仍為UNKNOWN，沒有新增安全量測。Codex原生入口先因PCAP sudo快取不足停於preflight、用量0；操作者後續在既有Terminal執行同一授權入口一次，才成立本筆實際用量。

candidate_007 binary SHA `e0d8885249bca4e8a100545be414fd7e6b1ea02fbbcbcf9f55cda49d4257d25d`，使用新Batch ID，沒有重新編譯。版本化16QAM profile、原Chunk1 waveform／reference、exact4.900GHz、BW_LOW／SCS30／n145／r490、ssb_sync10392、canonical priming及原1＋1順序保持不變。

| 分層 | 本筆證據 |
| --- | --- |
| Acquisition／控制 | runner實際進入acquisition；兩次triggerTX皆有ACK；原fragmentation barrier觀察0→1 PASS。`triggerRX` 回覆逾時或短回覆，runner exit2，child stop，未進入正常資料收集。 |
| PCAP RX端點流量 | 全UDP PCAP 471 packets，kernel drop0；RX端點**13筆／97,444 bytes**，形狀為`10×8192＋4012＋4184＋7328`，不符合`11×8192＋7328＝97,440 bytes／12筆`。這是既有PCAP inventory，不能當作合法grid。 |
| Raw／transport receipt | `engine/raw/`及`engine/transport/`均空；manifest received_packets=0。PCAP/raw一致性未成立。未刪除4 bytes、拼接或推測資料邊界。 |
| Fresh decoder／交付 | MATLAB啟動並初始化1次，**decode attempt0、accepted0**；沒有JOB_RECEIPT、DATA_READY或ACCEPT。CB/TB CRC、chunk identity、decoded TB SHA均N/A。 |
| 原符號問題 | **UNKNOWN／N/A**；沒有可驗證的1740×14 grid，未產生per-symbol幅度圖，未重算舊raw。 |
| 實際用量 | **1 acquisition、1 worker、249 board commands、2 TX reservations、2 triggerTX、1 triggerRX、0 retry**；application交付0 bytes。 |
| RFDC／PL既有觀察 | 原流程log記錄RFDC programming readback、28個PL設定、AFTER runtime／post-config核對PASS；不據此宣稱ADC不削波或類比裕量已確認。 |
| Cleanup | 原流程送出最後`enableRX 0`，ACK=false；`cleanup_ok=false`且無獨立RX-disabled readback，板端RX停用未確認。未追加板端cleanup命令。worker因stop gate接收ABORT後`STOP_FAILED`／exit1；PCAP完成、相關PID已退出，共享lock可取得並立即釋放。 |

PCAP SHA `90e4999f3b45085a3b57d4e883e842679885e5abc05a65bd8e8bda93b161d701`，332,580 bytes，與本批observer receipt一致。原始manifest、PCAP、ledger、traceback與授權消耗標記保留。Worker層的`board_commands=0/rf_tx=0`只代表Host decoder本身；實際RF用量以capture USAGE_RECEIPT為準。其preview COMPLETE配合空results代表沒有待繪圖jobs，不是產生了診斷圖。

既有monotonic計時：worker spawn→initialized ready **5.625 s**；MATLAB固定配置初始化 **0.323 s**；spawn→退出 **11.614 s**。未執行decode、DATA_READY或preview，相關耗時N/A。完整acquisition外圍monotonic時間N/A；manifest記錄00:44:48–00:44:49。不同時鐘未相減、包含階段未重複加總。

本批授權／claim已消耗，即使原期限尚未到也不可再執行。到此停止，未追加RF、其他split、調參或跨batch重組。此次資料只支持「控制回覆失敗且PCAP RX端點形狀異常」；不能確認或否定先前前段symbols結構性異常重現，亦未定位共享故障根因。

## recovery_001 有效 job 正向交接（2026-10-19）

前述首次 smoke 的舊 DATA_READY 碰撞由既有隔離 fixture recovery 修正；`recovery_001` 使用白名單新 job root，完成一筆 saved synthetic Chunk 0 的 MATLAB fresh decode、CB 6/6、TB CRC、identity、decoded TB SHA、正式 receipt、DATA_READY、ACCEPT，worker COMPLETE／exit 0。結果為 `MP4_16QAM_VALID_JOB_HANDOFF_PASS`／`LIVE_NOT_EXECUTED`，沒有 acquisition 或 RF。詳見[補充報告](recovery_001/REPORT_SUPPLEMENT.md)及[機器收據](recovery_001/run_001/RECOVERY_RESULT.json)。這只解除 Host job handoff 缺口，不是 live decode 或 RF PASS。

## candidate_003 兩塊 live batch 執行結果（2026-10-19）

正式入口以既有 operator Terminal 執行；proposal 為 `HELIX16QAM_TWO_CHUNK_001`，有效授權已依先前明確核准建立，固定上限為 2 acquisition processes、1 persistent MATLAB process、4 TX reservations、4 triggerTX、2 triggerRX、0 retry，session 為 `HELIX_SUCCESSOR_OPERATOR_ATTESTED_20261015_APPROX1537_MP4_FIRST_LIVE_001`。BOOT SHA `94f36a5a2841d911beb41ef7e97997624141bd61d2c8c33bcf7e1c4b3b44f906` 仍是 operator attestation，並非本次 active SD／PL 直接讀回。授權於 `2026-10-19T14:52:45Z` 到期，並已被此單次 batch 消耗。

實際使用 candidate_003 compiled runner SHA `707f1673c4b81b7a4b9936676e13b21ac3af200753a7a55abc3457184ebada1f`、16QAM profile `HELIX_RX72X_16QAM_GRID_GAIN_V1`、adapter identity SHA `ff3833ef7b6399d6768b90a8613452c54fe8430edf0130edb09743703833e4a3`。persistent MATLAB worker（R2025b Update 4）初始化 profile 一次，但沒有收到 decode job；`attempt_count=0`、`accepted_count=0`，worker 因 acquisition stop gate 收到 abort 後退出。沒有重跑先前 Host smoke 或 numerical qualification。

約 `2026-10-19 13:58 UTC`（21:58 Asia/Taipei），Chunk 0 的 acquisition process 先啟動全 UDP PCAP，隨後以既有分類 `CONTROL_FAIL` 停止，原因是 **`RX route MTU cannot carry configured UDP traffic`**。pinned C++ runner 在建立 radio/control 物件前要求 network interface MTU 至少 8220；此 run 的 error receipt 證實 gate 未通過。事後只讀 `/sys/class/net/enp2s0/mtu` 得到 1500；未調整網路設定。PCAP capture 完成，0 packets、0 kernel drops；無 RX datagram、raw、decoded TB 或 UART bytes。`RUN_RESULT` 將 LLR／CRC／BER 留為 N/A，`safe_to_continue_pre_uart=false`，因此 Chunk 1 為 `NOT_STARTED`，不進入 postprocess 或 media validation。

實際用量：1 acquisition process、0 board commands、0 RF TX、0 TX reservations、0 triggerTX、0 triggerRX、0 retry；1 個 MATLAB worker process 啟動／初始化、0 個 decode jobs。runner 在 MTU gate 前未建立 radio/control，也未送板端命令；PCAP 與 MATLAB worker 已結束。`cleanup_ok=false` 是此早期 gate 中止的 runner 欄位，不代表發過 RX/TX 後的 cleanup readback；本次沒有 board cleanup 命令或 disabled-RX readback。

既有計時：MATLAB process spawn→driver ready **4.772 s**、spawn→initialized ready **5.100 s**、spawn→exit **9.889 s**；MATLAB process-local `init.begin→init.end` **325.498 ms**。worker batch monotonic wall **9.891 s**。PCAP啟動時間約 `13:58:16.699Z`。獨立 acquisition duration、decode／DATA_READY、postprocess與media時間均為 **N/A**；沒有為本次新增計時器。

結果為 `CONTROL_FAIL`／`STOP_FAILED_NO_RETRY`，屬於 live runner 前置 Host network gate，**不是 RF、transport 或內容 decode 失敗，也不是 MP4 PASS**。Chunk 0 的 output root、batch claim、consumed authority 與失敗 receipts 均保留；本 batch 不重跑、不補 Chunk 1。PCAP、runner、usage、MATLAB worker 與 traceback 證據位於 `../../results/operator_campaigns/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/HELIX16QAM_TWO_CHUNK_001/` 及 `_C0/`；前述 `RESULT.json` 和 smoke receipts仍只描述 live 前 checkpoint。

下一個最小工作是先在不連板、不發 RF 的情況下處理／確認 `enp2s0` 對 configured UDP traffic 的 MTU（runner gate 至少 8220；本次未修改 MTU），再以新的 output／claim 身分及新的明確批次授權規劃後續試驗。不可重用本次 consumed claim、authorization 或 output root。本次仍未驗證 BW_LOW 動態同步、16QAM RF、兩塊影片重組、影音解碼或人工播放。


## candidate_004 / batch_002 preparation checkpoint (2026-10-19)

本節記錄operator實際執行前的狀態；後續結果見下方「actual live result」。

MTU 已由 operator 修正；Host 唯讀值為 `enp2s0=9000`，candidate_004 preflight 已通過前段 route／UDP-port／capture-process檢查，停在 Codex 執行 session 的 `sudo -n true` privilege-cache gate。沒有建立 claim／batch root，沒有消耗新授權；本次 Codex preflight 的精確狀態見 [PREFLIGHT_ATTEMPT_001](../HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/proposal_002/PREFLIGHT_ATTEMPT_001.json)。

使用者核准獨立 `HELIX16QAM_TWO_CHUNK_002` 與 candidate_004，deadline 沿用 `2026-10-19T14:52:45Z`。candidate_003 保持來源 hash 原樣；candidate_004 僅更換 batch ID 並把 readiness 改為 proposal-local 綁定。新 compiled runner SHA `30aa543bc456b149abc4c51de68feaeaedee97b633b3382fc1d481dd29204768`；兩塊 offline configuration layout 均 PASS，board commands／RF TX為0。原application plan、profile、waveforms、TB references與MATLAB worker身分沿用。新proposal、readiness及批次授權分別封存於 `proposal_002/`；授權未消耗。詳見 [candidate_004 source identity](../HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/acquisition_candidate_004/SOURCE_IDENTITY_004.json)及[operator command](../HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/proposal_002/PENDING_LIVE_COMMANDS.md)。

實際RF仍未開始：acquisition／board commands／RF TX／MATLAB jobs均為0，MP4尚未產生。需在既有Ubuntu operator終端先執行`sudo -v`，再依PENDING檔一次執行preflight與execute；runner不可整段以sudo執行。授權到期後不得重用或延長。

## candidate_004 / batch_002 actual live result (2026-10-19)

操作者在同一 Ubuntu terminal 執行 `sudo -v`、`preflight-live` 與 `execute-live`。preflight回報 `LIVE_PREFLIGHT_PASS_NO_BOARD_COMMANDS`／`actual_rf_tx=0`；execute隨後已進入 Chunk 0 acquisition。新 batch authorization已在實際板端存取前消耗，deadline仍為 `2026-10-19T14:52:45Z`，不延長、不重用。執行身分為 candidate_004 runner SHA `30aa543bc456b149abc4c51de68feaeaedee97b633b3382fc1d481dd29204768`、batch `HELIX16QAM_TWO_CHUNK_002`、session `HELIX_SUCCESSOR_OPERATOR_ATTESTED_20261015_APPROX1537_MP4_FIRST_LIVE_001`；BOOT SHA沿用 operator attestation `94f36a5a2841d911beb41ef7e97997624141bd61d2c8c33bcf7e1c4b3b44f906`。

Chunk 0在2026-10-19 14:20:54 UTC（22:20:54 Asia/Taipei）執行原有 1 priming＋1 measured acquisition。`RUN_RESULT.json`分類 **`TRANSPORT_FAIL`／`timeout_no_data`**：measured RX為0／12 datagrams、0／97,440 bytes，首包前timeout；LLR、CRC、BER、chunk identity為N/A，無raw。全UDP PCAP完整保存461 packets，Host→RFSoC為24 data datagrams／194,880 bytes（兩份97,440-byte waveform payload），RFSoC→Host data為0 packets／0 bytes；PCAP與NIC/socket已觀察drop均為0。child exit code 2；terminal traceback的`ACQUISITION_STOP: 0`是parent對wire index 0 stop gate的傳遞，底層分類以child stdout和`RUN_RESULT.json`為準。這僅證明本次收件端沒有data datagram，不證明RF輸出或更深層根因。

實際用量：1 acquisition process、250 board commands、2 TX reservations、2 triggerTX、1 triggerRX、0 retry；Chunk 1 **NOT_STARTED**。Host側有限 MATLAB R2025b Update 4 worker啟動並初始化16QAM固定配置一次，受acquisition stop gate後收到abort退出；`attempt_count=0`、`accepted_count=0`，沒有fresh decode、CRC／identity結果、DATA_READY、postprocess或recovered MP4。worker BATCH_RESULT內的board commands/RF TX為0是Host worker accounting，不是acquisition用量；實際板端用量取C0 `RUN_RESULT.json`及`USAGE_RECEIPT.json`。

既有 monotonic計時：worker spawn→driver ready **4.793 s**、spawn→initialized ready **5.122 s**、spawn→exit **10.832 s**；worker process-local init.begin→init.end **322.642 ms**。measured RX等待首datagram **205.205 ms**後timeout。完整acquisition外圍wall無較細粒度receipt（N/A）；decode、DATA_READY、postprocess與preview皆N/A。`RUN_RESULT`記錄`cleanup_ok=true`，但`independent_RX_disabled_readback=false`且最後`enableRX 0` ACK為false，因此沒有獨立RX-disabled硬體readback證據。

attempt引用的UART來源為原 `UART_LIVE_001.log`。acquisition child receipt保存其前4096 bytes（SHA `c375ebb98fc9c2646839762e13092b375caaec926e9aa135c26bae849386caae`）；目前來源檔6610 bytes（SHA `667f15b7d4c7b85a3bb77576b1a653815bfcc6c23e231f3546455882f99334a6`）。`UART_EVIDENCE.json`仍為`PENDING_OPERATOR_OBSERVATION`，故不以UART判定transport結果。

關鍵證據：[batch result](../../results/operator_campaigns/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/HELIX16QAM_TWO_CHUNK_002/BATCH_RESULT.json)、[Chunk 0 RUN_RESULT](../../results/operator_campaigns/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/HELIX16QAM_TWO_CHUNK_002_C0/RUN_RESULT.json)、[transport receipt](../../results/operator_campaigns/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/HELIX16QAM_TWO_CHUNK_002_C0/engine/transport/Packet_0_transport.json)、[all-UDP PCAP summary](../../results/operator_campaigns/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/HELIX16QAM_TWO_CHUNK_002_C0/observability/helix_udp.summary.txt)、[worker result](../../results/operator_campaigns/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/HELIX16QAM_TWO_CHUNK_002/worker/BATCH_RESULT.json)、[traceback](../../results/operator_campaigns/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/HELIX16QAM_TWO_CHUNK_002/python_traceback.txt)。candidate_003、sealed原始REPORT、recovery與candidate_004來源均未修改。

結論：本次完成一筆實際live acquisition嘗試，結果為 **Chunk 0 transport no-data；整體 `STOP_FAILED_NO_RETRY`**。未取得16QAM RX raw，不能評估CRC、16QAM live decode、兩塊7708-byte重組或影音播放。Chunk 1未啟動，沒有retry；本batch到此停止。未來再做RF需新output／claim及新的明確authorization；本結果不提供根因已修復或完整MP4 Demo PASS的依據。

## 10 dB／原 Chunk 0：`HELIX16QAM_10DB_CHUNK0_003`（2026-10-19 23:17）

**本筆完成實際 RF 接收與 fresh Host decode，結果 `RX72_CAPTURE_CONTRACT_PASS`＋`LIVE_DATA_VALIDATED_HOST_WORKER_PASS`，單次 PASS。**原 wire Chunk 0／有效 application 5315 bytes；Chunk 1 未啟動，不重組／播放影片，不 retry。

操作者在本輪安全資料不足的[評估](ATTENUATION_10DB_SAFETY_REVIEW.md)後，明確要求直接做有限測試；確認 10 dB 已在 RF 輸出停止後取代 20 dB、未 reboot，授權截止台灣時間 23:45（15:45 UTC）。這項決策沒有把未量測功率改成安全量測 PASS。新紀錄使用 `HELIX_SUCCESSOR_OPERATOR_ATTESTED_20261019_CONTINUITY_10DB_003`，代表修正後的當前 session attestation／與 batch_002 的物理連續性，**不是新開機事件**；最後實際開機時間 UNKNOWN。BOOT SHA仍為 operator-attested `94f36a5a2841d911beb41ef7e97997624141bd61d2c8c33bcf7e1c4b3b44f906`，不是 active SD／PL hash讀回。

因原 candidate_004 固定20 dB／兩塊／已消耗 batch，隔離衍生 candidate_005，runner SHA `5c16f53a9883744f394298a62a5976c057462b1c1a4a973db3d193d631296db3`。修改限10 dB metadata／gate、單塊額度、新批次，以及讓 capture validator從已驗證的 binding載入對應 builder；單塊結束只核對 worker receipts，不啟動MP4 assembly。`ApplicationHardware`、base／barrier、既有庫、worker／decoder與原波形保持原樣；舊candidate_003／004未改。兩塊application plan與wire header仍保留total_chunks=2，schedule只選原index0。來源／diff／局部檢查見 [SOURCE_IDENTITY_005](../HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/acquisition_candidate_005/SOURCE_IDENTITY_005.json)；未重跑Host numerical／smoke或效能campaign。

Codex native preflight曾只因PCAP sudo快取缺失而停止，當時0 acquisition／0 worker／0 RF，未建立claim。操作者隨後在既有Ubuntu terminal執行 `sudo -v` 與[這筆命令](../HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/proposal_003/PENDING_LIVE_COMMANDS.md)，23:17:22–23:17:23進入唯一acquisition。新授權與claim已消耗，不能重用。

| 分層項目 | 本批實際結果 |
| --- | --- |
| Transport | **97,440 bytes／12 datagrams**；11×8192＋7328；PCAP RX payload逐byte等於raw，full-attempt shape及checksum PASS；額外RX端點包0、truncation0、PCAP／socket／已觀察NIC drop均0。全UDP PCAP保存471 packets。 |
| Fresh decoder | 有限MATLAB初始化1次、decode attempt1次；**CB 6/6、兩條CRC核對、TB CRC PASS**；Normalized min-sum／最大10 iterations不變，實際各CB iterations `[2,4,4,3,3,3]`。 |
| TB／application identity | decoded TB **5379 bytes** 與原Chunk0 prepared TB逐byte相同；wire index0、offset0、valid5315、padding0、file ID與原7708-byte檔案身分PASS。reference只在decode後核對。 |
| 資料交付 | 正式JOB_RECEIPT→DATA_READY→ACCEPT；WORKER_EXIT `COMPLETE`／exit0、attempt_count=1、accepted_count=1；PROCESS_EXIT exit0、acknowledgements `[0]`。 |
| Preview | deferred，資料交付之後執行，COMPLETE；未重新decode。 |
| 品質觀察 | decision-directed、MMSE＋PTRS後PDSCH EVM **14.36465%**；raw全域DMRS correlation=0.130923，非equalized門檻。RX7.2x輸出48720個int16，min−1106／max1250，exact int16 rail count **0**。校準RF SNR／ADC pre-sync clipping／overrange／DSA仍UNKNOWN；以上數位觀察不能代替類比過載量測。backend BER欄N/A，另有decoded TB逐byte相符證據。 |
| RFDC | 本筆programming-register readback逐項等於20 dB batch_002；AFTER snapshot DAC0／ADC2 state15、power-up1、PLL-lock1；已列fabric FIFO asserted bits=0。未取得可判定ADC over_voltage／overrange的旗標，不能把FIFO=0解讀為類比不過載。 |
| 實際用量 | **1 acquisition、1 finite MATLAB worker、1 decode、249 board commands、2 TX reservations、2 triggerTX、1 triggerRX、0 retry**。 |
| Cleanup | 原cleanup path執行、cleanup_ok=true；最後enableRX0 ACK=false、獨立RX-disabled readback=false，按命令證據描述。PCAP已結束、worker exit0且PID已不存在、共享lock已可取得並立即釋放。未額外送cleanup／status／RF命令。 |

本批raw SHA `da886a46eea2cca9e46a5c4eadd1cd706cf13448104471c9142212a18e40f7fd`；decoded TB／reference SHA均為 `72b1b324707fe3f3183fa3b3fa80b730178e8925b93733f9d8f6cb45e2296e41`；PCAP SHA `a80399a22b5511c1051a6c59bd70b4622382b6adc4829838918eba52ec9a609b`。Profile沿用 `HELIX_RX72X_16QAM_GRID_GAIN_V1`／SHA `8790a260fcefe33d717b7ce7e744d506a10ab942c32a0501eb50a29af230a60a`，固定production backend SHA `7b717c8a8dc474398f18216d26f04e529a5fe3cb1d55cd7452d7c9278e014e30`。本次解碼輸入為新raw，不是synthetic／重播。

既有計時：worker spawn→initialized ready **6.099 s**；job提交→完成觀察 **776.314 ms**；MATLAB內job **741.419 ms**（CE/EQ/PTRS396.192、demapping45.340、LDPC220.302、獨立cross-check37.786 ms）；Python analysis入口→必要驗證完成 **787.464 ms**；worker batch開始→DATA_READY **8.495 s**；preview render **703.947 ms**；worker含退出與preview完整wall **13.430 s**。measured receive函式區段 **0.923 ms**；完整acquisition外圍monotonic時間N/A。各數字含括關係分開呈現，不相加，不跨Python／Java時鐘相減，也不宣稱steady-state或RF goodput。

注意：共用analysis summary仍保留其offline分析元件的歷史scope／network=N/A欄位與PENDING preview快照，未追改；**新RF來源與用量看本批capture／RUN_CONTEXT／JOB_RECEIPT，最終preview看獨立RESULT**。worker BATCH_CONTEXT的expected_serviced_bytes沿用整個來源檔7708；本筆實際application_bytes_serviced為5315，不能把7708記為本筆交付量。

本次支持「降低外部衰減至10 dB後，該次16QAM Chunk0取得與解碼成功」，而非PSS根因或類比安全的證明。物理未reboot由operator確認；Host候選有上述有限接入差異。原20 dB失敗、power-review及所有既有evidence保持原樣。兩塊MP4 live重組與30秒即時串流尚未完成。本批已停止，無後續自動RF。

主要證據：[BATCH_RESULT](../../results/operator_campaigns/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/HELIX16QAM_10DB_CHUNK0_003/BATCH_RESULT.json)、[C0 RUN_RESULT](../../results/operator_campaigns/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/HELIX16QAM_10DB_CHUNK0_003_C0/RUN_RESULT.json)、[JOB_RECEIPT](../../results/operator_campaigns/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/HELIX16QAM_10DB_CHUNK0_003/worker/jobs/JOB_000/JOB_RECEIPT.json)、[WORKER_EXIT](../../results/operator_campaigns/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/HELIX16QAM_10DB_CHUNK0_003/worker/WORKER_EXIT.json)、[single-chunk handoff](../../results/operator_campaigns/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/HELIX16QAM_10DB_CHUNK0_003/SINGLE_CHUNK_HANDOFF.json)。

## 原 Chunk 1 單筆準備：`HELIX16QAM_10DB_CHUNK1_004`（2026-10-19）

承接10 dB Chunk0 PASS，操作者本輪只要求原Chunk1。沿用原sealed application plan、profile、worker／decoder、priming與Chunk1波形／reference；不重跑Chunk0、smoke、synthetic decode或benchmark。既有candidate_005把批次ID／wire0寫入Python與C++ gate，不能直接改plan或重用已消耗身分；最小隔離candidate_006只將上述綁定改為新batch／wire1，保留job ordinal0與原header index1的區別。收發核心、base／barrier、cleanup及linked inputs逐項保持，shared runtime source未改。新runner SHA `288353f4d4ca4fe7143c80ccbe4a39ef9c38bbe5ebd213b02696a62445e841c4`。

原Chunk1：TB5379、CB6、offset5315、valid2393、padding2922；reference SHA `f83201bd1863463e5afcb466dd64389aa0aae958a2a3f8adce2087bb474748ca`。配置layout及局部wire／額度／inactive-authority拒絕檢查通過，準備階段沒有MATLAB啟動、board command、RF或claim。見 [SOURCE_IDENTITY_006](../HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/acquisition_candidate_006/SOURCE_IDENTITY_006.json)、[proposal](../HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/proposal_004/PROPOSAL.json)、[操作命令](../HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/proposal_004/PENDING_LIVE_COMMANDS.md)。其後已獲授權並執行，結果如下；上限1 acquisition、1 finite worker、2 TX reservations／2 triggerTX／1 triggerRX、0 retry。

Assembler唯讀結論：現行16QAM `candidate/mp4_live_postprocess.py:149–215` 的validate_handoff要求同一batch_id／RUN_CONTEXT含完整[0,1]、同一authority／claim與worker root，並要求各JOB_RECEIPT綁該相同context；`_worker`另核對同一worker的兩筆accepted jobs。新的單塊handoff是 `HELIX_16QAM_SINGLE_CHUNK_HANDOFF_V1`，也不符合其 `HELIX_16QAM_LIVE_MP4_HANDOFF_V1` 入口。一般mp4_postprocess的舊live模式另綁舊QPSK三CB／2688-byte TB與單一來源batch，synthetic模式也不能拿來處理live資料。因此**目前正式後處理不支援保留兩筆獨立run來源的跨batch重組**；即使本筆成功，本輪也不改context、不改receipt、不直接繞過validator呼叫低階assembler，不追加RF。

## 原 Chunk 1 實際結果：完整收包、CRC FAIL（2026-10-19 23:33:26）

**本批已實際執行並停止：acquisition `RX72_CAPTURE_CONTRACT_PASS`，fresh decoder `JOB_DECODE_FAILED`，parent `STOP_FAILED_NO_RETRY`。** 不是timeout，也不是未執行。操作者一次核准本批至23:45，確認自23:17 Chunk0成功後未reboot、10 dB接線未變且板卡獨占；沿用修正後session `HELIX_SUCCESSOR_OPERATOR_ATTESTED_20261019_CONTINUITY_10DB_003`、operator lab609及前節BOOT attestation。接線按operator紀錄為既有XM655 DAC01→ADC01、外接10 dB，未宣稱Host量到功率安全裕量。Codex preflight僅曾停於sudo PCAP快取；其後operator在既有Terminal執行一次正式命令。

| 驗收層 | 本批證據與結果 |
| --- | --- |
| RX7.2x transport | **97,440 bytes／12 datagrams**，11×8192＋7328；PCAP/raw逐byte一致，full-attempt shape／checksum PASS，額外RX端點包0、PCAP kernel drops0。全UDP PCAP共473 packets，正常結束。 |
| Fresh decode | MATLAB初始化一次、真正decode一次；packet_index=1。**CB CRC 0/6 PASS、TB CRC FAIL**；兩條既有解碼／CRC路徑保留，6個CB均跑到最大10 iterations，final parity errors=18,603。 |
| 原Chunk1與TB | job／輸入綁原wire1、offset5315、valid2393、padding2922；**解碼後chunk identity驗收未執行**，不能以輸入身分代替內容PASS。5379-byte失敗decoded TB SHA與原prepared TB不符。 |
| 資料交付 | 無正式JOB_RECEIPT或DATA_READY；ACK_000是 **REJECT**，不是ACCEPT。WORKER_EXIT `STOP_FAILED`／exit1、attempt_count1、accepted_count0；PROCESS_EXIT exit1、acknowledgements空、automatic_restart=false。實際已驗證application交付 **0 bytes**，不是預定2393 bytes。 |
| 已有品質數字 | decision-directed MMSE＋PTRS後PDSCH EVM **104.8207%**；raw全域DMRS correlation **0.042063**。說明本筆解調品質差，不能由此判定功率過強／過弱、PSS或decoder根因；BER欄N/A。 |
| RFDC既有證據 | programming-register readback與前筆Chunk0逐項相同；AFTER snapshot DAC0／ADC2 state15、power-up1、PLL-lock1，已列fabric FIFO asserted bits均0。ADC2 paired block1的clock-enable值0保留原樣，不以未映射的單一欄位宣稱硬體異常；ADC過載／overrange、類比削波及實際DSA／功率裕量仍UNKNOWN。 |
| 用量／cleanup | **1 acquisition、1 finite worker／1 decode、250 board commands、2 TX reservations／2 triggerTX／1 triggerRX、0 retry**。原cleanup_ok=true，最後enableRX0 ACK=false、無獨立RX-disabled readback；worker PID已退出、PCAP結束、共享lock可取得並釋放。沒有額外板端檢查。 |

Raw SHA `397c27e29e3750df95f48214a45fb029f06707bebaf9cdaaad7b81182fecc085`；失敗decoded TB SHA `f148c8649f0648afc99ea5d13d8682c8879ca93645c21932df6e29c7af225401`（預期 `f83201bd1863463e5afcb466dd64389aa0aae958a2a3f8adce2087bb474748ca`）；PCAP SHA `e4af09604975e58487c7247434869c3c4d417aa07baa83011d0d2d03be780f7e`。backend_summary、失敗TB、channel MAT、receiver grid、完整stdout／stderr與traceback均保留；未重解碼、未改gain／LLR／timeout／RFDC設定。Worker receipt的preview_status=COMPLETE對應空preview_results，表示沒有已接受job可繪圖，不能當成已產生preview。

沿用既有monotonic計時：spawn→initialized ready **5.718 s**，submit→job complete observed **945.721 ms**，MATLAB job **908.016 ms**，worker完整wall **12.481 s**。DATA_READY／ACCEPT、成功receipt保存與MP4後處理時間N/A；未新增instrumentation或效能測試。

本輪未重跑Chunk0。Chunk1未通過內容驗證，**不重組7708-byte影片、不執行影音驗證／播放**；前筆Chunk0 PASS保持獨立。正式assembler的跨run限制已在上一節唯讀記錄，沒有繞過或修改。授權／claim已消耗，本批到此停止，不因仍在期限內追加任何試驗。

證據：[BATCH_RESULT](../../results/operator_campaigns/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/HELIX16QAM_10DB_CHUNK1_004/BATCH_RESULT.json)、[C1 RUN_RESULT](../../results/operator_campaigns/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/HELIX16QAM_10DB_CHUNK1_004_C1/RUN_RESULT.json)、[fresh backend summary](../../results/operator_campaigns/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/HELIX16QAM_10DB_CHUNK1_004/worker/jobs/JOB_000/analysis/split7_2x/backend_summary.json)、[WORKER_EXIT](../../results/operator_campaigns/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/HELIX16QAM_10DB_CHUNK1_004/worker/WORKER_EXIT.json)、[RFDC snapshot](../../results/operator_campaigns/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/HELIX16QAM_10DB_CHUNK1_004_C1/snapshot_after/PILOT_SUCCESSOR_R1_AFTER.json)、[完整traceback](../../results/operator_campaigns/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/HELIX16QAM_10DB_CHUNK1_004/python_traceback.txt)。
