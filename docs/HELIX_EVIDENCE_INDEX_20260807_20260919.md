# HELIX 研究進展證據索引

對應[研究進展總報告](HELIX_PROGRESS_REPORT_20260807_20260919.md)。期間：2026/08/07 00:00:00～**2026/09/19 15:33:56，Asia/Taipei**。期間前資料只用來重建起點，不計為本期新增成果。本文的數字都是既有紀錄或本輪唯讀檔案核對，未重跑 decoder、verifier、simulation 或測試。

## 資料地圖、日期與判讀方法

| 優先層 | 本輪使用的入口 | 用途與邊界 |
|---|---|---|
| A：上次報告 | server 桌面之 8/6 PDF，第 43～57 頁；8/3 P0 報告與 8/4 原始 run | 重建原目標；簡報更新落後於 run 時保留差異 |
| B：歷史整理 | `research/project_history_handoff_20260911T030826+0800/START_HERE.md`、同目錄 `DEVELOPMENT_TIMELINE.csv`、`EVIDENCE_INDEX.csv`、`BOOT_AND_DEPLOYMENT_HISTORY.csv`；`docs/HISTORICAL_EVIDENCE_INDEX.md` | 導航而非第二套實驗；9/11 cutoff 後以較晚原始來源更新 |
| C：主線近況 | `research/exact4900_candidate_fix/build_abr_cc_successor/CURRENT_STATE_FRESH015.md` 與其 `reports/`；`results/operator_campaigns/` | 逐層區分 build、部署、live、post-hoc decode 與 terminal verdict |
| C：Host／應用 | `scripts/helix_p0_protocol.py`、`scripts/helix_p0_rx7_adapter.py`、`matlab/`、`experiments/experiment_runner.cpp` | 核對介面，未執行程式 |
| C：觀測 | `tools/helix_live_monitor/docs/VALIDATION.md`、既有 `output/` | 分開記載測試、synthetic、replay 與尚缺 live A/B |

日期優先取 manifest 的 `started_local/finished_local`、JSON 的 `generated_utc` 或工具 log 的 session 起始時間；只有文件日期時標明為報告日期。不以目錄名或 mtime 單獨推定實驗日。所有時間換算至臺北時間；工具 log 未帶時區者依本機環境解讀，保留此限制。

同一 packet 在原結果、handoff 副本、重分析、Monitor replay 出現，只計一次 RF observation。各 code block、run、packet、TX reservation 及 test case 的分母分開，不相加製造成功率。本文未列完整大型產物 inventory；只選能支撐關鍵主張的來源。

## E01｜盤點邊界、Git 與既存工作樹

- **支持結論／日期：** 本輪 2026/09/19 15:33:56 開始；以當前 workspace 唯讀盤點，未切換版本。
- **來源：** 當次 `pwd`、`date --iso-8601=seconds`、`git status --porcelain=v1 -z`、`git branch --show-current`、`git rev-parse HEAD` 及有截止限制的 `git log` 輸出。
- **欄位／數值：** branch=`checkpoint/2026-09-04-helix-state`；HEAD=`ec2edd25b5d42cdd2946690abd781fa7fe6a1836`；tracked changes=0；untracked status entries=284。初始 porcelain-v1 NUL bytes SHA-256=`e49095b0cbb97c356a9a3c34b90f29a6c8e0061d1d623fa9cbf82d933363b676`。此數量有目錄折疊，非實際檔案數。
- **Git 時間：** `4439a7681`（9/4 04:22:16）checkpoint；`797eedb25`（9/18 17:38:11）來源／報告／monitor 整理；`ec2edd25b`（9/18 17:46:43）merge。author/committer timestamps 在這三筆相同。
- **層級／限制：** repository 身分及文獻盤點，非實驗。Git checkpoint 時間不能反推檔案內各 run 的日期。9/11 handoff 的 165,013 untracked paths 採不同展開方式，不能和 284 status entries 比較為資料增減。8/7～8/17 未找到可核對的實驗節點；不等於證明沒有任何討論或活動。

## E02｜8/6 舊簡報、原始目標與過度提升的舊說法

- **日期／artifact：** 2026/08/06；`/home/lab609/桌面/20260806_劉緯承_HELIX_DirectRF_Progress_Report.pptx.pdf`，57 頁、3,934,266 bytes。本輪讀取第 43～57 頁。
- **身分：** SHA-256=`9ee5ed8034eb29b2dd77647bfd47a37b227b1c851c53b02f3cbe1f3bb39c91a6`，本輪唯讀核對。
- **支持結論：** p44、55～56 是 P0→MP4→sensing；p47 是 2.4 GHz／BW_HIGH／SCS240k／QPSK／490／n145／TX7.2x→RX6／20 dB；p49 列三 run 20/20、20/20、19/20，卻稱 reproducible reference；p52 已有 UDP instrumentation，不能全算本期新功能；p55 仍寫 P0 live 未執行。
- **歷史比較：** p51 為既有 QPSK490、16QAM490/900、64QAM490/900、256QAM490/900 比較；p53 的 5.25 GHz 5/5 後又 0/5。不是本期新增 sweep，也不是 exact4900 evidence。舊 2.4 GHz/BW_LOW 失敗對照另見 `docs/BW_MODE_LOW_CAMPAIGN_DECISION_20260730.md`，不以 BW_HIGH 成功補足。
- **層級／限制：** 舊報告呈現。p49 用語被 E03 撤回；p55 與 8/4 實際 P0 成功紀錄 E04 不一致，應說簡報未更新，不能否認原始 run。未找到本次可讀、含未完成 8/21 章節的同系列簡報；不以標題推定成果。此 PDF 在 repo 外，移交報告時需保留可取得性。

## E03｜方向重設與 exact4900 政策

- **實際日期：** 8/6 會後決策；`docs/20260806_DIRECTION_PIVOT.md` 內文日期為 **8/18**，不可因檔名算成 8/6 實驗。頻率決策 8/31。
- **來源：** `docs/CODEX_HELIX_CONDUCTED_REPRODUCIBILITY_PIVOT_20260806.md`、`docs/20260806_DIRECTION_PIVOT.md`、`docs/HELIX_CARRIER_FREQUENCY_POLICY_20260831.md`。
- **支持結論：** 撤回 59/60 reproducible 及單次 5/5 baseline；近期改為 conducted reproducibility、RX observability、固定因子與失敗保留。exact4900 是目標收斂及 owner policy，4950／5250 不得代替。頻寬／SCS／RF path 變動仍要分別比較，不能證明「改頻率就治好」。
- **層級：** 決策及驗收定義，非 PHY 通過證據。
- **限制／矛盾：** 政策寫 8/31 起新 live 一律4900，但 E08 的9/1及9/2相關來源仍有2400 MHz live。現有盤點未建立逐 run 的政策例外決策鏈；按真實 manifest 保留，不改日、不改頻率、不判定授權性質。9/3 priority 更新見 E09，舊「全面暫停P0」不原封不動延用至9/19。

## E04｜期間前 P0：11,875-byte 歷史 exact reconstruction

- **日期／live run：** 2026/08/04 02:16:41～02:16:42；`results/p0_live_conducted_20260804/20260804_021641_p0_sacrificial_transition_chunk2_live_diagnostic_rf2400_rxSPLIT6_txSPLIT7_2x/manifest.json`。
- **decode／reassembly：** `results/p0_live_decode_20260804/20260804_021641_p0_sacrificial_transition_chunk2_decode/SUCCESS.json`、同目錄 `matlab_decode/decode_batch.json`、`isolated_assembly/received_manifest.json`、`isolated_assembly/recovered/fixture.bin`。
- **設定／分母：** 2.4 GHz／BW_HIGH／TX7.2x→RX6／QPSK490／n145／20 dB；1 priming＋1 sacrificial chunk2 transition＋5 measured，**共7 TX**。五 chunks 為2624、2624、2624、2624、1379 bytes；TB 各2688 bytes，RX6 wire 各2904 bytes。SSB settle10 ms、initial RX settle10000 us、inter-packet100 us，屬特定 diagnostic。
- **結果：** 五 measured transport、NR TB CRC、chunk identity 通過；priming／transition 排除於 assembler。恢復檔11875 bytes，SHA=`777e94044835cc9148f782c06ff64ba9cdaa95f0d3b6252b70db02e45b04aa7c`，本輪唯讀重算相符。
- **層級：** 歷史 live capture 經離線解碼／anti-copy assembly 的 file exact reconstruction。decode SUCCESS 的 `hardware_accessed=false`、`transmitted_waveforms=0` 描述分析階段，不否定對應 live run。
- **限制：** 非本期新成果、非 MP4、非4.9 GHz、非標準1+5穩定成功。較早失敗在同日 `.partial` 目錄保留。前置測試來源另見 `docs/HELIX_P0_IMPLEMENTATION_AND_PREFLIGHT_20260803.md`。

## E05｜8/18 固定條件 RX6 三輪：收齊不等於解碼通過

- **日期／來源根目錄：** `results/phase1_2_conducted_joint_sweep_20260718/`，實際日期由 manifest 證實為2026/08/18，不能依父目錄誤記為7/18。
- **run ID：**
  - `20260818_234820_phase1_2_joint-sweep_p01_QPSK-n145-r490-TX7_2x_full_rep1_rf2400_rxSPLIT6_txSPLIT7_2x`
  - `20260818_234946_phase1_2_joint-sweep_p01_QPSK-n145-r490-TX7_2x_full_rep2_rf2400_rxSPLIT6_txSPLIT7_2x`
  - `20260818_235007_phase1_2_joint-sweep_p01_QPSK-n145-r490-TX7_2x_full_rep3_rf2400_rxSPLIT6_txSPLIT7_2x`
- **實際欄位：** 各 run 的 `manifest.json:capture` 為requested20、received20、warmup1、transmitted21；`analysis/split6/summary.json:totals` CRC19/20、17/20、18/20，wrong bits3475、24360、14107，各分母430080 bits。合計60 measured／63 TX，CRC54/60，41942/1290240 bits。
- **設定／層級：** 2.4 GHz、BW_HIGH、20 dB、QPSK490、n145、TX7.2x→RX6；live transport及解碼。先前23:48:04 attempt為socket建立失敗，TX0，不列RF樣本。
- **限制：** `docs/HELIX_PROGRESS_REVIEW_20260817_20260821.md` 記錄 operator continuous-power 回憶與自動 fresh-boot IDs 衝突；同／跨實體boot未定。6個CRC fail不支持唯一根因。

## E06｜8/19 split 對照與同 packet 可觀測性

- **日期／根目錄：** 2026/08/19，`results/rx_observability_20260819/`。
- **sequential A/B/A run ID：** `20260819_021209_same_power_rx_boundary_A1_rx7_2x_rf2400_rxSPLIT7_2x_txSPLIT7_2x`、`20260819_021342_same_power_rx_boundary_B_rx6_rf2400_rxSPLIT6_txSPLIT7_2x`、`20260819_021423_same_power_rx_boundary_A2_rx7_2x_rf2400_rxSPLIT7_2x_txSPLIT7_2x`。各自 `manifest.json` 及 `analysis/split7_2x/summary.json` 或 `analysis/split6/summary.json`：CRC20/20→19/20→20/20；每run1 warmup＋20 measured。
- **同packet side-info：** `20260819_030959_rx6_same_packet_sideinfo_block2_20pkt_rf2400_rxSPLIT6_txSPLIT7_2x/analysis/rx6_sideinfo/summary.json` 與 `analysis/split6/summary.json`；CRC19/20，wrong bits10633/430080。進度報告對該all-CB packet指出CE已異常。
- **RX8：** `20260819_005041_p01_rx8_time_domain_visibility_rf2400_rxSPLIT8_txSPLIT7_2x` 提供123792-byte gated時域資料、波形／FFT／PSS相關圖；RX7.2x另有grid、CFR、星座、CPE圖。入口 `docs/RX_OBSERVABILITY_MATRIX.md`。
- **層級／限制：** live exported data及Host分析。完整2904-byte失敗RX6封包、無相應truncation/drop支持縮小Host少收假說，不能排除所有transport問題。A/B/A不是同一packet同步tap；RX8不是連續ADC；8/19 BOOT hash空白的provenance缺口保留。

## E07｜8/20～8/21：pre-CE sidecar 與 Host packing 調查

- **日期／來源：** `docs/HELIX_PROGRESS_REVIEW_20260817_20260821.md` §7～10、§13；歷史交接 `research/project_history_handoff_20260911T030826+0800/START_HERE.md` 的pre-CE階段。
- **支持結論：** pre-CE v1～v4曾build／deploy／診斷；104432-byte未分片metadata遇16384-byte checksum FIFO，尚未見TLAST就回壓，解釋sidecar交付deadlock。並非原RX6 CRC問題已解。
- **其他結果：** C=3 LDPC register packing越界有ASan重現；缺歷史register readback，不能連成live causal proof。8/21 known-good comparator的CB2為3599/7200 wrong；handshake discriminator有363個64-bit beats accepted、stall0，卻all-CB錯。
- **層級：** 既有進度報告／交接引述的source、simulation、build、live觀測，逐類保留。
- **限制：** 原報告多個來源在`/tmp`，本輪未逐項恢復大型build或所有原始資料；v2 raw曾被先前cleanup刪除。這些數字應標「既有報告記錄」，可信度低於本輪直接核對的E05/E21原始JSON。不能將sidecar成功定位等同RX6 root cause。

## E08｜9/1～9/2 RX6 atomic-fork、歷史重複與錯誤分型

- **live日期／原始根：** `results/hardware_validation_20260901/`，四組各有`manifest.json`與`analysis/split6/summary.json`：
  - `20260901_201609_2p4_bw_high_rx6_atomic_fork_discriminator_live_1pkt_rf2400_rxSPLIT6_txSPLIT7_2x`：CRC1/1、BER0。
  - `20260901_210358_2p4_bw_high_rx6_atomic_fork_repeat1_20pkt_rf2400_rxSPLIT6_txSPLIT7_2x`：收20/20、CRC0/20。
  - `20260901_210513_2p4_bw_high_rx6_atomic_fork_repeat2_20pkt_rf2400_rxSPLIT6_txSPLIT7_2x`：CRC18/20。
  - `20260901_210610_2p4_bw_high_rx6_atomic_fork_repeat3_20pkt_rf2400_rxSPLIT6_txSPLIT7_2x`：只收12/20、CRC4/12；不能寫成4/20已解碼。
- **R1及offline：** `docs/R1_RUNNER_LDPC_BOOT_AUDIT_20260901.md` 撤回hardware-identical repeat；R1 transport20/20、CRC11/20，runner/BOOT lineage不等價。 `docs/RX6_C3_OFFLINE_ROOT_CAUSE_REVIEW_20260901.md` 的**內文日期9/2**：七組20包共140 packets，102 canonical、38非canonical；24 all-active-sections錯、10 strict-third、4 third-dominant伴少量section1錯。
- **機制證據：** 12995個one-drop lane模型0個重現strict-third fingerprint；35280個非零lane shift比較0 exact。 `docs/RX6_C3_JUMP_LLR_HANDOFF_AUDIT_20260902.md`、`docs/RX6_C3_LASTIN_TIMING_SWEEP_20260902.md` 為後續定位入口。
- **層級／限制：** live對照＋歷史離線模型；舊atomic fork是輸出／路由相關候選，不能與9/18 DIN/DIN_WORDS successor混為同次修正。140是分析corpus，包含E05，不能再加成新的140次本期RF實驗。carrier政策矛盾見E03。

## E09｜RX6 passive observability 被拒與9/3主線轉向

- **日期／來源：** 9/2～9/3；`docs/RX6_LDPC_PASSIVE_OBSERVABILITY_V1_20260902.md`、`results/host_validation_20260903/rx6_ldpc_observability_v2_cdc/BUILD_STATUS.md`；`docs/HELIX_SCOPE_PIVOT_DECISION_20260903.md`、`docs/HELIX_RX6_NONDET_001_DEFECT_RECORD.md`。
- **現象→修改→結果：** 需要SD-FEC accepted-byte／TLAST counters；v1跨clock直接送status造成32個新增setup failures、WNS−3.944 ns；v2加兩級synchronizer，定向CDC處理後仍有25個RFADC→AGC endpoints失敗，WNS−0.100 ns、TNS−1.193 ns。兩版拒絕package／deploy。
- **決策：** 9/3 RX6=`FROZEN_UNRESOLVED`且可重開；交付改exact4900／LOW／RX7.2x→Host→P0→MP4。formal reproducibility為3 independent sessions×20 measured；runbook B1為1+5，canonical promotion為三cold-boot/session各1+5，層級不同。
- **限制：** 舊凍結只代表當時；E22～E25更新為已重開離線修復。RX7.2x繞過後段FPGA解碼，不繞過ADC、PSS、同步與UDP共用路徑。日期不同的gate不能互相抵換。

## E10｜9/3～9/4 Host接收、profile與P0 adapter交付

- **日期／來源：** `docs/HELIX_A1_DELIVERY_AND_B1_RUNBOOK_20260903.md` §3～4；`results/host_validation_20260903/20260903_175453_229_exact4900_bw_low_rx7_2x_analyzer_replay/replay_summary.json`；`results/host_validation_20260903/20260903_140510_813_b1_metrics_v2_host_validation/validation_summary.json`；`results/host_validation_20260903/b1_host_gate_implementation_v2/evidence/B1_HOST_GATE_RECEIPT_v2.json`。
- **結果／分母：** canonical analyzer replay5 packets CRC全過／BER0，但raw來自2.4 GHz BW_HIGH，`exact_4900_rf_evidence=false`。metrics兩組歷史replay共40 packets、17 expected-negative cases。runbook記載9/4 checkpoint CTest48/48、V2 focused CTest1/1，皆為既有測試，非本輪重跑。
- **adapter：** `scripts/helix_p0_rx7_adapter.py`、`tests/helix_p0_rx7_adapter_tests.py`；receipt把97440-byte grid、2688-byte TB、NR CRC及source hash綁定，再重用HLXAPPV1。runbook記載priming／CRC／order／missing／duplicate／provenance／atomic output通過。
- **層級／限制：** Host-only，不能冒稱exact4900 live。當時canonical analyzer尚無decoded-TB輸出；這項舊限制要與E27較晚固定wrapper分開。測試數取既有報告與receipt，不計成RF成功次數。

## E11｜9/8正確接線後exact4900仍無資料

- **日期／來源：** 2026/09/08約20:36；`results/operator_campaigns/exact4900_campaign_a_retest_01/REPORT.md`、`manifest.json`、`transport/Packet_0_transport.json`。原次另在`results/operator_campaigns/exact4900_campaign_a_v1/REPORT.md`。
- **設定／分母：** golden lineage、exact4900、BW_LOW、TX7.2x→RX7.2x、owner確認修正接線／20 dB／cold boot。每個campaign只1 priming＋1 measured，後四筆未送；retest為0/97440 bytes、0/12 datagrams，`timeout_no_data`約207.327367 ms，CRC/BER unavailable。
- **支持結論：** control／register preflight PASS但Host未取得資料；不是0/5 CRC。原次接錯線屬setup-confounded，不計另一個正確接線failure replicate。
- **限制：** 不能從Host timeout指定ADC、PSS、packet_sync或FPGA export唯一故障。這是9/8狀態，已被E17/E21的較晚成功補充，不能當9/19唯一結論。

## E12｜9/7～9/8 sparse-valid、slot alignment與離線grid

- **來源：** `research/helix_rx6_shadow_chain_20260904/REPORT.md`；其`packet_sync_gap_hold_ab/REPORT.md`、`packet_sync_gap_hold_ab/full_slot_alignment/REPORT.md`、`packet_sync_gap_hold_ab/full_slot_alignment/delay_10392/REPORT.md`、`packet_sync_gap_hold_ab/full_slot_alignment/ofdm_grid/REPORT.md`；Host decode receipt在`packet_sync_gap_hold_ab/full_slot_alignment/ofdm_grid/host_decode/runs/decode_002/receipt.json`。
- **支持結論／數值：** 原fixture的12 fresh XSim processes可重現同樣失敗：1 valid、0 TLAST，不是功能PASS。單變因gap-hold變15474 valid／1 TLAST；固定delay10447名義phase−111 samples，改10392為−1，完整short-CP越界indices1638→0。
- **後續：** actual FFT/crop產14×1740 complex、97440 bytes、1 TLAST，grid SHA=`c0a2f2fec16eb0f0db07a943f0bab9c47a338d914d31dd70abaa7da8935d35c0`；固定Host decode CRC1/1、BER0/21504。
- **層級／限制：** isolated research candidate／fixed fixture／single-PSS或指定pulse條件下simulation＋offline decode。PSS／CFO等沿用固定上游記錄的步驟不稱重跑整鏈；未建立deployed golden等價及live causal chain。delay與counter/TLAST是不同問題。

## E13｜9/9 A/B/R修正的各自契約

- **日期／來源：** 9/9（歷史timeline及各結果文件）；`research/exact4900_candidate_fix/tx_demux/STATUS.md`、`tx_demux/RESULTS.json`；`research/exact4900_candidate_fix/rx_packetsync/STATUS.md`；`research/exact4900_candidate_fix/retrigger_length/STATUS.md`、`retrigger_length/results.json`；`research/exact4900_candidate_fix/integration_matrix/matrix.json`。
- **A：** selected-port ready不正確時late arm丟66個64-bit words：96912而非97440 bytes、0 slot TLAST；candidate保持selected-port backpressure後收97440、TLAST1，RF／PS／unmatched動態cases各驗證。終點是TX buffer，不是DAC。
- **B：** reset清qualifiers、invalid cycle保持frame state；sparse1/8、continuous、reset與non-overlap second frame通過。B單獨仍遇15472 PSS週期早於15474-word frame完成。
- **R：** 只改terminal count/lock契約，exact四slots得到4×15472 words及4 TLAST；actual trace三完整＋右截尾第四。14 checks PASS，false in-frame PSS仍可觀察，未遮蔽。
- **層級／限制：** 局部simulation及composition；任意downstream backpressure仍非B/R已證範圍。R使RX8 wire size123792→123776 bytes，不能拿舊RX8 parser直接套新映像。A/B/R combined local PASS不等於serial RF或每項live因果。

## E14｜9/9～9/11 lineage、reset／FIFO／CDC與漏約束教訓

- **來源：** `research/exact4900_candidate_fix/build_ab/STATUS.md`、`research/exact4900_candidate_fix/build_abr_clean/STATUS.md`、`research/exact4900_candidate_fix/build_abr_cc_successor/CURRENT_STATE_FRESH013.md`；後者的`offline_tests/axis_async_fifo_frame_sync2_001/RESULT.md`與`offline_tests/axis_async_fifo_remote_reset_001/RESULT.md`。
- **build差異：** candidate001繼承被拒RX6觀測RTL，來源不合格；candidate002清理後covered WNS+0.050/WHS+0.009，但no-clock11573 pins、unconstrained28749 endpoints。GT156.25MHz clock診斷補上後WNS−6.307/WHS−2.046，不能部署。
- **reset／FIFO修改目的：** metadata reset pin未接leaf不能清state；successor以source/path及stale-state負對照驗證reset生效。FRAME_FIFO empty比較由第一級改第二級同步pointer；32 fresh XSim processes、16 baseline/candidate pairs資料／順序／TLAST相同，visibility多1 destination cycle。
- **後續建置：** fresh012 placement因dedicated-clock限制停止；fresh013到9/11 cutoff僅synthesis及reset/CDC review。後來Fresh015另見E15。
- **層級／限制：** source、simulation、build/timing audit；FIFO模擬不等同metastability或實板證明。多代修正併入映像後的live成功不能回推哪個單一修正治好所有問題。

## E15｜9/14 Fresh015 timing、CDC核對與映像產生

- **日期／來源：** implementation log session始於9/14 14:51:43：`research/exact4900_candidate_fix/build_abr_cc_successor/attempts/fresh_015_impl_route_native_001/vivado.log`；`research/exact4900_candidate_fix/build_abr_cc_successor/reports/fresh_015_route_constraint_audit_001_parsed.json`；`research/exact4900_candidate_fix/build_abr_cc_successor/reports/fresh_015_post_route_cdc_inventory_drift_review_001/REPORT.md`；`research/exact4900_candidate_fix/build_abr_cc_successor/reports/fresh_015_run_associated_bit_xsa_export_002/ARTIFACT_MANIFEST.json`；`research/exact4900_candidate_fix/build_abr_cc_successor/reports/fresh_015_boot_artifact_generation_001/BOOT_ARTIFACT_MANIFEST.json`。
- **結果：** WNS+0.037ns、TNS0、WHS+0.009ns、THS0；no_clock0、unconstrained_internal_endpoints0；no_output_delay2（GPIO endpoints）是明示reviewed exception，不寫全域零警告。保留vendor CDC／DRC warning與MTS runtime unknown。
- **原始FAIL與後續PASS：** route parsed JSON仍`status=FAIL`，初始closure因542→439、少103個max-delay endpoints而停止。9/14另行netlist review證明正好是64 UDP＋39 LDPC dead/unused branches，形成獨立closure PASS；不覆寫原FAIL marker。v13只相對v12在mts.xdc追加CMT BUFG DONT_TOUCH。
- **artifact identity：** canonical BIT SHA=`06444e703b45002877501a259c64888704c41913187c368c46a3adac88aa8de1`；XSA=`a7013da34a83385d4ab44da761074c42f69ca0e74f709ee7c6a52458f19f9e42`；BOOT35106632 bytes、SHA=`2d83915ced7ca5f9fcc8813cfbd55406d423661ec3e1a3a3496428207c761427`。canonical BIT header build time9/14 16:55:28。
- **層級／限制：** 已有recreate／synth／impl／timing reviewed closure與BIT/XSA/BOOT產生紀錄；本輪未重算所有大型映像。build PASS與MTS／live不同，部署見E16、通信見E17/E21。

## E16｜9/14 Fresh015 SD部署與冷開機／control-plane

- **來源：** `research/exact4900_candidate_fix/build_abr_cc_successor/reports/fresh_015_cold_boot_deployment_001/REPORT.md`、`DEPLOYMENT_MANIFEST.json`、`SD_DEPLOYMENT_RECEIPT.txt`、`FRESH015_COLD_BOOT_UART_20260914_233926.png`。
- **時間／run：** 同目錄`no_tx_preflight_results/20260914_234213_FRESH015_exact4900_bw_low_rx7_2x_no_tx_cold_boot_sanity_rf4900_rxSPLIT7_2x/manifest.json`。
- **結果：** golden備份後啟用Fresh015，sync/unmount後重新唯讀掛載驗hash及cmp；UART時鐘status1、FIFO asserted0、GPIO／SD初始化完成；Host10Gb/s、28 PL register comparisons、11 LDPC registers重讀通過。TX0，無waveform。
- **層級／限制：** SD內容讀回、operator冷開機連結、UART及control-plane；不是running PL cryptographic attestation，也不是RF、PSS、CRC或MTS runtime PASS。後續五run boot identity仍由operator確認。

## E17｜9/15從完整grid到10392 alignment／CRC PASS

- **時間／來源：** 初次live9/15 01:01:54～55，`research/exact4900_candidate_fix/build_abr_cc_successor/reports/fresh_015_exact4900_bw_low_1p1_live_001/REPORT.md`；固定offline decode `research/exact4900_candidate_fix/build_abr_cc_successor/reports/fresh_015_first_grid_offline_decode_001/REPORT.md`。delay-only live14:54:20～21：`research/exact4900_candidate_fix/build_abr_cc_successor/reports/fresh_015_10392_delay_only_live_terminal_001/REPORT.md`、`FIXED_10392_LIVE_INTEGRITY_RESULT.json`。
- **分母／設定：** 每次1 RX-disabled priming＋1 measured；exact4900／LOW30k／QPSK490／n145／RX7.2x／20dB。兩次都97440 bytes、12 datagrams=`11×8192+7328`；10447→10392為 runtime RX SSB delay。
- **對照數值：** equalized DMRS correlation0.0864688→0.9872891；EVM123.957%→29.3795%；CB CRC全FAIL→3/3 PASS，TB CRC FAIL→PASS；BER10014/21504→0/21504。恢復2688-byte payload SHA=`abb6c05f86e9dc5c8817f54997396c9ee68895d5f41e35ba34a5877f501c1e1b`。
- **層級：** live transport＋固定offline decoder；10392 simulation precursor另見`research/exact4900_candidate_fix/build_abr_cc_successor/reports/fresh_015_fixed_10392_sim_grid_decoder_reference_check_001/REPORT.md`。
- **限制：** 兩次未明確宣告不中斷同boot；故alignment是強支持解釋但非唯一因果。初次PCAP只保存1個RX fragment，10392只保存2個；runner已收12，observer尾端寫檔不完整不能誤判板只送1/2個。沒有內部PSS trace，不用來關閉所有歷史timeout。

## E18｜9/15重複失敗與priming→measured lifecycle時序

- **時間／來源：** 9/15 16:02:16～17，`results/operator_campaigns/fresh015_10392_reproducibility_5x_001/TERMINAL_RESULT.json`及`run_01/engine/manifest.json`；`research/exact4900_candidate_fix/build_abr_cc_successor/reports/fresh_015_priming_to_measured_lifecycle_offline_review_001/REPORT.md`、`EVENT_DIFF.tsv`。
- **結果：** 預計五Host processes但run01即fail-fast；priming有送，measured trigger沒有ACK、沒有measured waveform／triggerRX。不能把TX reservation直接當已完成的RF payload。
- **比較：** 10392 PASS-once priming wire span0.306ms、最後fragment→measured trigger2.621ms；失敗為2.398ms及0.362ms；第一個未預期RX datagram早於measured trigger約 1 us，13-datagram export 與等待ACK重疊。
- **機制／層級：** source＋既有PCAP／UART／runner比對。sendto完成僅表示Host接受資料；ARM ACK、RX export共用outbound路徑，supports lifecycle/control race。
- **限制：** 無法證明handler未執行或ACK在何處遺失；不是PSS或packet_sync唯一根因，也不推翻先前10392可解碼。

## E19｜9/16 fragmentation completion barrier單次live驗證

- **日期／run：** 9/16 00:11:41；`results/operator_campaigns/fresh015_tx_fragmentation_completion_barrier_1p1_live_001/run_01/SINGLE_LIVE_PASS.json`及`engine/manifest.json`。
- **來源：** `research/exact4900_candidate_fix/build_abr_cc_successor/reports/fresh_015_tx_fragmentation_completion_barrier_single_variable_live_terminal_001/REPORT.md`。
- **修改目的／結果：** priming前bit0=0；transmit返回後2022us仍0、2407us變1，於RX-enable/measured reservation前通過25ms deadline。97440B／12datagrams；PCAP24個Host TX fragments、12個RX fragments；3/3 CB CRC、TB CRC、BER0/21504、payload SHA相符；EVM25.01998%。
- **層級／限制：** 一process、1 priming＋1 measured的live單次PASS。`0xB000A000[0]`只表示TX fragmentation final transfer／WAIT_TRIGGER，非FIFO empty、DAC done或RF idle。無barrier曾有PASS，因此此對照不證明barrier是前一ACK failure唯一原因。

## E20｜9/16驗證harness失敗與保留grid的事後解碼

- **時間／原始來源：** 9/16 00:44:23；`results/operator_campaigns/fresh015_tx_fragmentation_completion_barrier_reproducibility_5x_001/CAMPAIGN_TERMINAL_RESULT.json`；`research/exact4900_candidate_fix/build_abr_cc_successor/reports/fresh_015_tx_fragmentation_completion_barrier_reproducibility_live_terminal_001/REPORT.md`。
- **結果／分母：** 原計畫5 processes／10TX；只用1process、2TX。barrier及97440B/12 fragments通過，但MATLAB wrapper unmatched bracket、decode未執行，runs02～05未啟動。
- **後續來源：** `research/exact4900_candidate_fix/build_abr_cc_successor/reports/fresh_015_repro_run01_fixed_decoder_harness_syntax_review_001/REPORT.md`及`FRESH015_REPRO_RUN01_FIXED_DECODER_HARNESS_SYNTAX_REVIEW_RESULT.json`。隔離修syntax後，既有grid CRC全過、BER0/21504、EVM21.1746%、payload exact；原campaign沒有補RUN_PASS。
- **層級／限制：** live transport＋事後offline decode；原terminal仍FAIL_FAST。這不是RF失敗或新增一次live成功，不能湊進E21的5/5。後續修正full-file parse gate，而不是僅查entrypoint可發現。

## E21｜9/17同boot五個獨立1+1 run的主線成果

- **日期／run root：** `results/operator_campaigns/fresh015_tx_fragmentation_completion_barrier_reproducibility_5x_successor_001/`，9/17 14:37:29～14:38:07。每個`run_01`～`run_05`含`engine/manifest.json`、`engine/raw/Packet_0.bin`、`engine/transport/Packet_0_transport.json`、`RUN_PASS.json`、`decode/FIXED_10392_BARRIER_REPRO_RESULT.json`、`decode/decoded_payload_msb_first.bin`、`observability/helix_udp.summary.json`。
- **terminal：** 根目錄`FRESH015_TX_FRAGMENTATION_COMPLETION_BARRIER_REPRODUCIBILITY_SUCCESSOR_5_OF_5_PASS.json`，本輪SHA核對=`d7392c3060abee002089c813727adf179d73a0849397bdb7003232506e74793f`；說明見`research/exact4900_candidate_fix/build_abr_cc_successor/reports/fresh_015_tx_fragmentation_completion_barrier_reproducibility_successor_live_terminal_001/REPORT.md`。
- **設定：** Fresh015 BOOT `2d83915c…`，exact4900、LOW30k、n145、QPSK490、TX7.2x→RX7.2x、20dB、ssb_sync10392、fragmentation barrier。五份manifest的boot_session_id皆`FRESH015_20260917_APPLICATION_READY_OPERATOR_ATTESTED_01`，明示operator assertion。
- **分母：** **5 independent Host processes × (1 priming＋1 measured)，5 measured TB、10TX，不retry。** 每個TB21504 bits；皆恢復同一2688-byte payload，非五個不同payload。

| Run／started_local | RX bytes／datagrams | Barrier us | EVM% | CB CRC／TB CRC | BER | Grid SHA-256 |
|---|---:|---:|---:|---|---|---|
| 01／14:37:29 | 97440／12 | 343 | 16.592856 | 3/3／PASS | 0/21504 | `f2776457f654de2847a3a0fda17ae3d8d966136a0b21fd6a8ecb12648799ea54` |
| 02／14:37:40 | 97440／12 | 453 | 16.376960 | 3/3／PASS | 0/21504 | `a4fed839e9fe1cd9cf7830eba78757a82f019020cecc54a46ab014eadd73ea22` |
| 03／14:37:49 | 97440／12 | 921 | 16.855465 | 3/3／PASS | 0/21504 | `0cec196a586d35d012d3c5cc43dfb96a7e505f18f3ab1cc57654c834f5663c95` |
| 04／14:37:57 | 97440／12 | 1248 | 17.245929 | 3/3／PASS | 0/21504 | `16119ca5af86a964075a0f5608805d82505c6b06f19f1fa3bed0f8f9b8e64a18` |
| 05／14:38:06 | 97440／12 | 89 | 17.417172 | 3/3／PASS | 0/21504 | `5e5a30933b232003d76916f0c14b0de382e1169172c9012c1f9d2c29bd1e06be` |

- **本輪唯讀核對：** 五個grid檔size/hash逐一相符；五個decoded payload皆2688 bytes且SHA=`abb6c05f86e9dc5c8817f54997396c9ee68895d5f41e35ba34a5877f501c1e1b`。另逐一重算每run的manifest、transport、fixed decode共15份JSON，皆與RUN_PASS內`evidence_sha256`相符。相異grid而相同payload是正常的不同觀測，不需把raw強制相同。
- **觀測邊界：** PCAP summaries記錄每run24TX fragments／12RX fragments、4ACK；RUN_PASS仍有`pcap_rx_tail_inventory_authoritative=false`，summary scope亦是passive inventory not transport authority。報告應以runner作transport authority，不將「PCAP有12筆」擴張為其旗標已更新。UART無reset/error是觀測結果，不是全內部健康證明。
- **層級／限制：** 固定profile／同boot的transport、CRC／BER、payload identity重複成功；不是跨cold-boot、原B1單process1+5、arbitrary bytes或MP4。沒有將9/15及9/16結果合併成跨session qualification。

## E22｜9/17 RX6 live仍錯；正常grid shadow把數學鏈與硬體輸出分開

- **live時間／來源：** 9/17 15:45:02～03；`results/operator_campaigns/fresh015_exact4900_bw_low_tx7_2x_rx6_1p1_live_001/run_01/engine/manifest.json`、`decode/summary.json`。
- **結果：** exact4900／LOW／10392／barrier／20dB，1priming＋1measured，RX6收2904B／1datagram；TB CRC FAIL、5069/21504 wrong bits。transport完整不等於RX6修復。
- **shadow：** `research/exact4900_candidate_fix/build_abr_cc_successor/reports/fresh_015_rx6_multicodeblock_offline_shadow_chain_review_001/RESULT.json`，`generated_utc=2026-09-17T08:14:55.092Z`，即16:14:55；同目錄`REPORT.md`、`per_cb_summary.csv`。
- **數值：** 用E21 run01的正常grid重建demapper→rate recovery→LDPC→RX6 packing，CB0/1/2 demapper硬判錯7/5/9，解碼後CB CRC全過，shadow vs canonical XOR全0；與失敗live RX6輸出XOR為0/3828/1267。
- **層級／限制：** live失敗＋不同packet的offline reference；不是同一失敗packet的LLR內部tap。新fingerprint是[exact,wrong,wrong]，不能改稱早期strict-third[exact,exact,wrong]。shadow無fatal divergence不排除live upstream偶發問題。

## E23｜9/17 DIN／DIN_WORDS第一個transaction divergence與output負對照

- **日期／來源：** `research/exact4900_candidate_fix/build_abr_cc_successor/reports/fresh_015_rx6_three_cb_transaction_sim_replay_001/RESULT.json` generated UTC10:53:39，即9/17 18:53:39；同目錄`REPORT.md`、`per_cb_transaction_table.csv`。
- **DUT／機制：** SHA-pinned LLR fixture、Fresh015真實LDPC wrapper及vendor FIFO/register slices。no-stall／lockstep通過；獨立拉低DIN_WORDS READY時，CB1首筆cycle4662 DIN已接受但WORDS未接受。CB1 data23936B、words只描述23920B，少16B token。
- **output分支：** `research/exact4900_candidate_fix/build_abr_cc_successor/reports/fresh_015_rx6_output_ready_reachability_sim_review_001/REPORT.md`、`RESULT.json`：production-realistic path363 beats、active READY-low0；注入frame-start READY-low才364 beats。沒有把latent output問題混入input-fork修正。
- **層級／限制：** deterministic interface simulation；未用AMD SD-FEC algorithm model，未重新實例化demapper arithmetic。能證明RTL握手缺陷，不能證明live核心當時恰好產生同樣READY分離。output結論限定RX6路由穩定、always-ready sink。

## E24｜9/17～9/18 RX6 atomic successor的七情境離線通過

- **日期／來源：** candidate `research/exact4900_candidate_fix/build_abr_cc_successor/reports/fresh_015_rx6_atomic_dual_stream_handshake_rtl_candidate_001/RESULT.json`；source successor `research/exact4900_candidate_fix/build_abr_cc_successor/reports/fresh_015_rx6_atomic_dual_stream_handshake_successor_source_review_001/REPORT.md`、`RESULT.json`、`SIMULATION_EVIDENCE_LINKAGE.json`、`SUCCESSOR_SOURCE_MANIFEST.json`。七個source-review XSim logs起始9/18 04:22:47～04:23:43。
- **修改目的：** B4保留data/words/TLAST，每branch獨立記accepted；兩邊完成才推進，不假設READY同步；no-stall新增latency0 cycle。
- **結果／分母：** 7 scenarios：no-stall、only-DIN、only-WORDS、independent-random、multi-cycle、CB-boundary、TLAST-near。每stream4495 accepted tokens；CB beats1497/1500/1498，各23936B；TLAST indices1496/2996/4494；35份CSV與sealed candidate byte-exact、無loss/duplicate/reordering。
- **身分：** production wrapper SHA=`46ff98f9b60671ffc0069b20938613edcccc66b3aa1dfda1ed0652c1a2a5dbf3`；successor=`62810e28c993911439994e360d2741428c6e549e4a149e6d1209e3a123239137`；patch=`b2c9b9ac0a4abafa9626b4e0ac3c2c2738fe10b78ecec774da32a9a7bad8b173`。
- **層級／限制：** source identity＋simulation，eligible for synthesis/implementation review；不是後續建置、SD-FEC演算法或live RX6 PASS。v13／v14 package檔案相同而wrapper單檔功能差異，仍需新build評估timing。

## E25｜9/19 Fresh016被HEAD gate擋住；新內容provenance審查通過

- **明確時間：** `research/exact4900_candidate_fix/build_abr_cc_successor/attempts/fresh_016_rx6_atomic_recreate_native_001/vivado.log`：9/19 04:33:07。 `research/exact4900_candidate_fix/build_abr_cc_successor/reports/fresh_016_rx6_atomic_synthesis_implementation_review_001/RESULT.json`、`REPORT.md`。
- **原始結果：** `repository or manifest HEAD drift`；fresh_project_created=false、synthesis/opt/implementation=false、BIT/XSA/BOOT=false。已啟動Vivado入口但未建立project，不是RTL synthesis或route失敗。
- **後續來源：** `research/exact4900_candidate_fix/build_abr_cc_successor/reports/fresh_016_rx6_atomic_recreate_provenance_gate_review_001/CONTENT_PROVENANCE_RECEIPT.json`、`REPORT.md`。receipt未帶生成timestamp；事件順序在上述attempt之後、本輪cutoff前，**精確review完成時間待確認**。
- **內容核對：** 41個sealed直接input及12個v11 predecessor chain檔一致；v13/v14各2049 regular files、唯一LDPC wrapper delta；`fpga_build_input=0`、`unknown=0`。170是兩HEAD間分類的**變動路徑數**；舊報告「170個commit差異」易誤讀，非170 commits。
- **層級／限制：** 新content-addressed provenance PASS，舊v8 verifier仍FAIL且只有HEAD drift。新receipt並未接入recreate recipe，`recreate_executed=false`、synthesis／implementation亦false。不可寫Fresh016建置完成、上板或RX6已修復。

## E26｜9/16～9/17 Host Live RX Monitor

- **來源／日期：** `tools/helix_live_monitor/docs/VALIDATION.md`（Phase1 9/16、Phase1.5 9/17）、`README.md`、`tools/helix_live_monitor/docs/OPERATION_MANUAL.md`、`ARCHITECTURE.md`。
- **已實作：** read-only replay／watch／follow-latest／synthetic；strict97440-byte、1740×14、little-endian int16 I0 I1 Q0 Q1 contract；stable exact-size及hash關聯後才顯示raw／canonical equalized／CFR；WAITING、NO DATA、PARTIAL、COMPLETE、RAW GRID、DECODED RESULT分開。late JSON／MAT有身分檢查，提供CRC／BER／EVM／DMRS／barrier／payload結果。
- **離線replay實證：** `tools/helix_live_monitor/output/20260917T090100_012634Z/summary.json`與`telemetry.jsonl`：E21五個existing runs、5snapshots、timeout0、malformed0，最後BER0／payload PASS。不是再做5次RF。
- **synthetic逐步發布：** `tools/helix_live_monitor/output/20260917T090315_138551Z/telemetry.jsonl`與`screenshot.png`；空目錄→NO DATA→16384B partial→完整raw→decoded，明示synthetic。
- **既有測試：** VALIDATION記28/28 Phase1.5、24 Phase1；現存`output/unit_tests.log`末尾為19 tests OK、`output/unit_tests_venv.log`為21 tests OK。本輪未找到28-test完整console，故28/28保留為**既有驗證報告記載**，不說本輪獨立重跑確認，也不把19＋21相加。
- **live／非侵入性：** 未找到真實RF進行中的watch session及Monitor OFF/ON配對結果。唯讀source、historical source hashes不變支持設計邊界，不能替代live CPU/I/O負載及收發A/B。
- **限制：** BW_LOW可靠CFO=N/A；SNR*為正規化估計，非校正RF SNR。檔案timestamp不是RF sample-time，watch刷新不代表連續取樣。文件曾記X11缺libxcb-cursor、offscreen有效；本輪未驗operator desktop狀態。

## E27｜9/19唯讀程式介面盤點：MP4最小缺口

- **日期／層級：** 本輪cutoff版本的source audit；不新增實作、不執行程式。實測輸出取E21。
- **framing／assembler：** `scripts/helix_p0_protocol.py` 的`pack_data_tb`、`collect_data_chunks`、`msb_bits_to_tb_bytes`；TB2688/header64/payload2624。檢查header/payload CRC、file ID、total_chunks、original length；exact duplicate計數、conflict拒絕、missing拒絕，依wire index排序。
- **TX端硬限制：** `matlab/p0_prepare_sequence.m`讀一priming＋五TB並生成六waveforms；`scripts/helix_p0_host_gates.py`亦多處固定五measured。 `experiments/experiment_runner.cpp`約1699～1715行的sequence guard要求`2p4-mfb`、RX6、BW_HIGH、5packets、2904RX bytes。不是4.9GHz主線現成的MP4 launcher；任意N檔案輸入與LOW profile整合待做。
- **TB輸出最新進度：** `matlab/analyze_runner_split7_2x.m`有channel MAT／summary，未找到decoded-TB binary export；較晚 `research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/fresh015_tx_fragmentation_completion_barrier_reproducibility_5x_successor_001/run_fixed_barrier_repro_decode.m` 在57～60、277～282、431～443行，將實際decoded bits MSB-first寫`decoded_payload_msb_first.bin`，另寫reference供比較。E21五份binary已核對2688 bytes/hash。
- **adapter實際要求：** `scripts/helix_p0_rx7_adapter.py`約289～390行要求`analyze_runner_split7_2x` schema及每packet raw hash；440～519行要求各attempt grid/TB/CRC；585～595行要求恰一個attempt0 priming，且也有decoded priming TB。成功主線的priming是RX-disabled，無priming capture；因此不能直接拼receipt或假造這一筆。
- **尚未介接：** 不同application TB→LOW waveform sequence→barrier lifecycle；每measured grid與實際TB binary／CB/TB CRC／source identity的可生成receipt；priming角色與bundle schema一致性；多TB重組與MP4驗收。固定reference TB的hash成功不等於有HLXAPPV1 header。
- **正確性限制：** 預期hash與已知pilot可用來驗證，不可由TX bytes補接收洞；本輪未找到主線ARQ，規劃以fail-stop為準。adapter／assembly接受亂序和exact duplicates的範圍是application TB，不表示原始UDP fragments已有任意亂序復原保證。
- **MP4計畫性質：** proposed N=ceil(file size/2624)、短P0及三次／兩sessions展示驗收都尚未執行；沒有可據此填寫的實測吞吐、完成日期或成功率。

## E28｜9/4 MathWorks參考模型／HDL與固定輸入replay支線

- **來源：** `research/mathworks_nrhdl_rx6_20260904/report-source.md`、`claim-source-ledger.md`、`evidence/artifact-manifest.md`；本輪直接核對保存log。
- **完成證據：** `logs/makehdl_fr1_core_vhdl.log`第227行`MAKEHDL_RESULT=SUCCESS`；`logs/makehdl_makehdltb_fr1_harness_vhdl_retry.log`第354／411行、`logs/makehdl_makehdltb_mib_harness_vhdl_retry.log`第552／631行分別為HDL／TB SUCCESS。故不能只停留在較早「僅看見emission」的狀態。
- **simulation日期／結果：** `logs/xsim_run_escalated.log`9/4 06:07:28、`logs/xsim_run_escalated_repeat2.log`06:07:43、`logs/xsim_mib_run_escalated.log`06:35:04；三份第28行皆`TEST COMPLETED (PASSED)`。Cell Search兩次、MIB一次，是不同testbench scope，不是HELIX live。
- **固定輸入比較：** `evidence/rx8_mathworks_fr1fr2_replay/summary.json`：22個simulation variables全相同、diagnostics exact；兩次report_count皆0。輸入為8/19 RX8 PSS-gated capture，非free-running ADC，亦非HELIX RTL replay。
- **層級／限制：** MATLAB R2025b reference及generated RTL/testbench離線成果；已有terminal logs支持生成／模擬完成，不代表可替代HELIX完整RX6、PDSCH、BOOT或上板。無report但可重複，是input-conditioned determinism，不是同步檢出PASS。

## 重要紀錄差異與待確認事項

| 差異 | 本報告採用的判讀 |
|---|---|
| 8/6簡報59/60稱reproducible、P0尚未live | 前者按會後pivot撤回；後者由8/4原始run/assembly補正，並標為期間前 |
| 8/31政策與9/1之後2400MHz live | 保留manifest真實日期／頻率，政策例外鏈待確認 |
| 8/18～19 boot IDs、操作者持續上電回憶、空BOOT hash | 不推定同boot或跨boot驗證 |
| 9/11 handoff仍no-data／fresh013未完，舊runbook仍9/8停點 | 用9/14～19實際build/live及source-review更新；不修改舊證據 |
| Fresh015 route parsed FAIL、後續closure PASS | 新netlist內容證據解釋103條dead CDC branch；原FAIL保留 |
| 9/16 live harness FAIL、事後decode PASS | 兩者分層並存，原campaign不補PASS或重用配額 |
| Fresh016 HEAD FAIL、新provenance PASS | predecessor identity條件不同；內容PASS尚未推進recreate |
| E21 PCAP有12RX筆但authority旗標false | 以runner為transport authority，保留passive inventory語意 |
| Monitor 28/28報告、可見console19/21 | 28/28按報告記載；未找到完整console，不虛構本輪測試 |
| Fresh016 provenance receipt無生成timestamp | 只能確認在9/19 attempt後、盤點cutoff前；精確時間待確認 |

其他可攜性缺口：舊PDF在repo外；部分早期evidence仍為報告引述或`/tmp`來源；SD readback到operating boot之間有operator attestation而非板上hash；本輪未找到新的跨cold-boot qualification、4.9GHz多payload P0、MP4或Monitor live A/B。以上皆不以缺資料推論一定失敗。

## 可直接選入後續簡報的既有圖片／表格

| 素材位置 | 可說明重點 | 條件與限制 |
|---|---|---|
| `results/rx_observability_20260819/20260819_002401_p01_rx7_2x_stage_visibility_rf2400_rxSPLIT7_2x_txSPLIT7_2x/analysis/split7_2x/diagnostic_plots/Packet_0_diagnostics.png` | grid／CFR／星座等中間觀測 | 8/19、2.4GHz／HIGH；不能標4.9GHz |
| `results/rx_observability_20260819/20260819_030959_rx6_same_packet_sideinfo_block2_20pkt_rf2400_rxSPLIT6_txSPLIT7_2x/analysis/rx6_sideinfo/rx6_sideinfo_diagnostics.png` | 同packet CE異常與CRC關聯 | 支持不晚於CE可見，不唯一定位CE block |
| `results/rx_observability_20260819/20260819_005041_p01_rx8_time_domain_visibility_rf2400_rxSPLIT8_txSPLIT7_2x/analysis/rx8_visibility/Packet_0_raw_visibility.png` | gated時域I/Q、幅度／頻域 | 非連續ADC，不可跨packet拼成無gap時間軸 |
| `tools/helix_live_monitor/output/20260917T090315_138551Z/screenshot.png` | Monitor Phase1.5完整decoded畫面 | synthetic progressive producer＋既有canonical products；非真實live截圖 |
| `tools/helix_live_monitor/output/20260915T191015_417192Z/screenshot.png` | 歷史E03 replay操作畫面 | 2.4GHz／HIGH歷史OTA，非exact4900 |
| E21本索引表／`research/exact4900_candidate_fix/build_abr_cc_successor/reports/fresh_015_tx_fragmentation_completion_barrier_reproducibility_successor_live_terminal_001/REPORT.md` 結果表 | 同boot五run transport、CRC、BER與相同payload | 五個1+1固定TB，非一次連續五payload；不改表格分母 |
| `research/exact4900_candidate_fix/build_abr_cc_successor/reports/fresh_015_rx6_three_cb_transaction_sim_replay_001/per_cb_transaction_table.csv` | CB1 DIN／WORDS第一個16B token差異 | interface simulation，沒有live內部READY capture |
| `research/exact4900_candidate_fix/build_abr_cc_successor/reports/fresh_015_cold_boot_deployment_001/FRESH015_COLD_BOOT_UART_20260914_233926.png` | FSBL、RFDC／GPIO／SD初始化 | boot/control-plane，非RF或CRC證明 |

本輪未生成新圖或PPTX。兩份交付文件位於既有`docs/`，沒有另建handoff、verifier或操作規章。
