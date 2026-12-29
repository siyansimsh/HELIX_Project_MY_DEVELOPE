# 決策紀錄

- 2026-11-13：保留所有既有 dirty files，新開發隔離於 `HELIX_REALTIME_SISO_ISAC`；使用 `feature/20261113-realtime-siso-isac`，不 push。
- 優先重用 CanonicalReaders、HLXJPG01／HLXAPPV1 framing、deliver_packet、既有 MATLAB stream worker 與 canonical application encoder。共用程式沒有 source 修改。
- 新入口先提供純 Host Saved RF Replay，不暴露 RF start；Camera Preview 永不直接成為 RX JPEG。
- stdlib Python HTTP(S)＋buildless HTML/JS，避免新增 runtime server framework。依 Sites skill 的 local-only 路徑作本機開發，沒有註冊／發佈外部網站。
- 新結果只寫新 root；接收 JPEG 來自收到的 decoded TB，已知 TX fixture 只供事後核對，不能填補缺失。
- 實際 DMRS 是 Type-2 成對位置／差分 1、5，改用真實座標 sparse scatter，保留 mask PSF；無 RF sample time/phase epoch 時 RD N/A。
- 重複 replay 的同一 raw／frame 不重設 freshness，不計新實驗；browser display receipt 綁完整 frame identity。
- Checkpoint immutable generation 先落盤、CHECKPOINT.json 最後原子 replace；flock 防同時 checkpoint。若中途兩份 docs 不一致，resume-check 會拒絕，recover-docs 僅從最後完整 generation 恢復。
- 新 native session／多框 P3／RF metadata 是下一工程單元，不能從現行 vector API 推定合格。新 RF、部署、實體接線仍依使用者當次授權。
- 曾觀察 localhost socket 在 restricted executor 被拒絕；改在已允許的 native Host 執行 loopback 測試。未改防火牆、系統 trust store 或板卡網路設定。
- 2026-11-13：Saved RF／synthetic capture 共用 decoder controller 與 canonical frame assembler；來源 mode 從驗證過的 manifest 衍生，逐片段綁定 frame，不將 pending／duplicate 算成 CRC failure。
- Native capture ID 改綁 config descriptor；舊摘要 SHA ID 保留為 legacy，計數依 pinned config 正規化。同 raw 的不同 decode root 不能合併為同批次顯示證據；錯誤總索引另存更正，原檔保留。
- 2026-11-13：Camera frame job 與 native measured grid 分開計數；每個 canonical TB／waveform 都進交易清單，原 P0 chunk index 保留。以12個 flattened TB 為目前整合上限，超額在 network 前拒絕，不丟棄其餘 waveform。兩張3-TB合成 JPEG 的新鮮 decode／browser proof 完成；原單 TB receipts 保持相容。
- 2026-11-13：把Python decoder生命週期抽為FiniteDecoderSession，MATLAB/DSP不改；READY後逐筆stage/publish、窗口2且滿額不丟job。仍預先驗證完整capture sources；不能把此介面當成已完成online acquisition。既有worker的ABORT錯誤保留，controller另記STOPPED_BY_REQUEST，其他worker failure優先。
- 2026-11-13：以僅synthetic UDP的immutable stream plan預綁未來交易，實際raw仍需逐grid驗證且不可由model補入；native credits只在前框P3-complete後等待。用第一張JPEG先於未產生Grid4/5及credit因果順序證明有限pipeline交錯，不以跨clock timestamps作物理或DSP相干推論。最終PASS仍需native/peer/capture reconciliation；TX list固定與max12/14未解除。
- 2026-11-13：DashboardService 只接 validated observations 的 bounded fanout；HTTP／Chrome先就緒，browser onload不控制native credits。用實際時間Chrome與原頁面polling取得第一張onload先於最後capture，另以持續阻擋renderer的負向測試證明acquisition不依賴顯示。四張預編碼TX與另一路canvas Camera upload分開，不能宣稱Camera→runtime TX已接通。
- 2026-11-13：Chrome QA也登記owned PID identity與terminal witness，以STOP_REQUEST／Browser.close合作式停止；HTTP client斷線只結束原response，不再嘗試重送400。保留舊截圖caption與執行source archive，現行waterfall統一稱Host資料事件順序，不把Host時鐘當RF slow-time。
- 2026-11-13：runtime encoder／native／decoder只預綁profile與有限slot容量，Camera payload在所有owner READY後才admission；以immutable transaction chain、native ADMITTED／Grid、fresh CRC／P0／JPEG及完整final reconciliation綁來源。END_INPUT允許容量未填滿的正常收尾，未admission容量與未消費job分開，不塞dummy TB。
- 2026-11-13：共用MATLAB worker原檔不改；以SHA pin及精確transformation生成僅IPC／END overlay，canonical DSP本文逐byte不變，保留patch與來源。encoder wrapper維持V1且新增V2，真實MATLAB early-END／空END／V1 waveform identity回歸通過。
- 2026-11-13：runtime latest view的已解碼與onload分母分開。單TB run6 decoded／5 onload的frame16不宣稱已顯示，確切原因UNKNOWN；原all-frame verifier仍拒絕它。新增runtime verifier明列無onload IDs並核對所有received payload；另多TB run9 CRC／3 frame／3 onload也通過原嚴格驗證。browser不回壓acquisition。
- 2026-11-13：controller fault也先在synthetic peer仍存活時等待native cleanup，再關peer。四actor CLI stop與注入故障均有terminal／RX disabled證據；FAILED controller與正常stopped native分別保留，不改成CRC失敗。
- 2026-11-13：從QA driver抽出唯一RuntimeCoordinator，CLI獨立supervisor與HTTPS服務使用同一資料迴圈；synthetic peer原文移入套件、test module只re-export。未增加physical adapter，沒有native rebuild或共用DSP修改。
- 2026-11-13：stop只在短鎖內發佈請求，鎖外等待；supervisor／workers沿用操作起始epoch並在同鎖內核對，preflight／建置期間的stop不得變成晚啟動。startup pause與新root／新session恢復均有實際證據。
- 2026-11-13：服務可在有限資料完成後留MONITORING，preview upload明示TX INPUT CLOSED；正常空END是0 CRC evaluation且無REPLAY_MANIFEST，不冒充資料PASS。root resource status與processing result分開，cleanup不足保持UNKNOWN。
- 2026-11-13：HTTPS QA走正式getUserMedia／capture／upload UI，使用Chrome假裝置與單一leaf SPKI allowlist；另以Python SSL驗CA／SAN及未信任CA拒絕。沒有系統／手機trust安裝，Host連自身LAN IP不等於實體手機驗收。
- 2026-11-13：display receipts獨立有界ledger保留1024筆，每個HTTP request使用自己的accepted event，避免後續preview擠掉紀錄或並發callback錯綁。原frame16的未知未顯示原因不因此宣告修復。
- 2026-11-13：先量測Host stage／CPU與每個atomic write的file／directory fsync，不以未覆蓋DMRS的舊job timing推定DSP瓶頸；保留完整來源SHA核對與durability。狀態snapshot每5秒保存，phase transitions及source／IPC／交易證據仍立即保存。
- 2026-11-13：encoder END_INPUT與實際程序退出拆開，coordinator在drain期間繼續decoder及credits；最終成功仍要求worker accepted_count與OS terminal。serial finish介面相容，stop／deadline／失敗優先保留。
- 2026-11-13：以有界PayloadWriter並行同步獨立payload，保留逐檔fsync、不可覆寫link及由leaf到anchor的目錄barrier；原IPC標記仍在barrier後由caller發布。不採用取消fsync或metadata取代來源SHA的捷徑。
- 2026-11-13：稽核確認canonical MATLAB fclose／movefile沒有明確fsync；Host在產品SHA核對後、ACK之前補同步，正常WORKER_EXIT亦先同步再寫final receipt。舊產品不追溯升級power-loss資格，process-crash測試不等於拔電驗證。
- 2026-11-13：批次不承諾多檔原子rename；marker前的部分payload保持STAGED_UNADMITTED，不回滾、不補齊或自動重播。批次失敗後writer拒絕繼續，保留原root供稽核。
- 2026-11-13：建立獨立rolling decoder component，重用FiniteDecoderSession驗證／產品barrier而不複製DSP；設定不預列expected_jobs，global ordinal搭配2..4個owned slots。REQUEST／COMMIT／ACK／CONSUMED逐筆綁config及SHA，worker明示釋放generation後才可退休。
- 2026-11-13：rolling只清理本run有OWNER且完整inventory未變的暫存slot；陌生檔案或witness不符停止並保留，歷史資料不動。摘要／事件64筆、entries按slots、stdout tail64KiB；retired產品明示不可重放，不以同名路徑替代。
- 2026-11-13：72-job單process與四-slot16 jobs是Saved RF Host processing證據，仍只有一個historical acquisition。未將rolling接入native／Camera service，原12／14上限維持；未觀察RF counter wrap，不因reference RTL推導而放寬guard。
- 2026-11-13：source audit顯示四個4-bit counter的wrap零值可與permit恢復後reset零值alias；需要完整sequence及獨立reset epoch／RF sample metadata。D3 signature不是BOOT identity，Host logical ordinal不是RF slow-time。
- 2026-11-24：子專案改由 Claude Code 接手。根目錄與子專案各建 `CLAUDE.md`，記錄新對話的必讀順序、唯讀安全指令、不能碰的範圍與證據原則。Codex 的歷史規則留在 `~/.codex/memories/MEMORY.md`，需要時以 grep 查，不另行搬移。理由：接手後的每次對話都要能從 repo 內的固定入口恢復，不依賴口頭交代。
- 2026-11-24：主目標選定為 ISAC 整板 timing（PFS／mailbox 順序 → CDC 首級與 reset 跨時脈的約束收斂）。11-11 的 MP4 正式影片路線保留在根目錄 roadmap，不在這條主線上推進。理由：20656f34 的 16 setup／10 recovery 是上板前的硬性阻礙，其他驗證都建立在同一份 routed 設計上。
- 2026-11-24：git commit 一律白名單 `git add`，禁用 `git add -A`／`git add .`；每次 commit 前把檔案清單交使用者確認，不 push、不改寫歷史。自動產生的 CURRENT_STATUS／HANDOFF_CURRENT／PROGRESS 與 state/CHECKPOINT.json 照 Codex 慣例不 commit。理由：工作樹含 TB 級結果與他人產物，只有逐檔列舉才能避免誤收。
- 2026-11-24：results/ 去重改成唯讀 hardlink（182,928 個副本，約 413 GB），子專案以外另做減重：Vivado 可重建檔、與現行檔逐 byte 相同的 BOOT／bit 備份、已壓縮的原始 csv／tsv 原檔，搬到 `/home/lab609/.helix_trash/20261124/`（54.5 GB，唯讀，保留原路徑）。暫存區保留 14 天，預計 2026-12-08 清空，清空前先 dry-run 與 resume-check。理由：磁碟壓力來自重複的 IP 生成檔；收據與 DCP 不動，任何一步都能由 manifest 還原。
- 2026-11-24：HPM1 `startup_armed` 加入兩級 ASYNC_REG 同步器（`legacy_domain_reset_release`），不再直接取樣非同步的 `ctrl_resetn`。單頁與三頁 fabric 同步修改。理由：這是 CDC-1，只加約束會把缺口藏起來；Codex 已驗證的 INIT0 候選與本輪四項 XSim 回歸都通過。整板 report_cdc 已確認該 CDC-1 消失。
- 2026-11-24：放棄在 20656f34 拷貝上用 ECO 換 HPM1 模組，改成從 RTL 完整重建。理由：IP 綜合的跨邊界最佳化與 placer 插入的 BUFG 埠，使 bridge 與 IP 邊界都對不上，需要計畫外的網表修補（補 3 埠、15 腳接 GND），最後 incremental route 也崩潰；這種評估版本無法對應 src/ 的 RTL。完整重建（rtl_rebuild_004）只換 HPM1 子 DCP，其餘沿用 Codex 的 link／opt／BRAM match，incremental 參考 20656f34。
  - 註（2026-11-25）：「從 RTL 完整重建」實際上只重新綜合了 HPM1 子 DCP；其餘 116 個子 DCP 沿用 Codex 的既有產物（link／opt／BRAM match 照原流程重做），見 SUBDCP_PROVENANCE_001.md。
- 2026-11-24：從 implementation 流程拿掉「8 條首級無條件重繞」，改成只重繞 route 後仍為負的首級。理由：rtl_rebuild_004 的 route 已讓 8 條全部達標，無條件重繞反而讓 udp_fault_sync_outer、dff 兩條變成 −0.393／−0.331 ns，要靠 phys_opt 修回。
- 2026-11-24：已授權的 Vivado／XSim 執行中，只要需要計畫外的網表修改，或同一個步驟連續失敗 3 次，就先停下回報，不自行改流程後重試；工具崩潰（segfault）可原樣重試一次。理由：ECO 路線連續 8 次在不同點失敗，每次自行調整都擴大了與原計畫的距離。
- 2026-11-24：HPM1 `ctrl_reset_event/PRE` 的 CDC-7 採 waiver，不改 RTL；waiver 限定單一端點並保留 E 段 false_path，寫在 `tests/rtl/cdc_reset_closure/cdc7_waiver.xdc`，產生 closure.xdc 時自動附加。理由：拉起為非同步且立即，不影響事件捕捉；已 armed 時 D＝Q＝1，釋放不改變狀態；冷啟動時被 `startup_armed`（需經兩級 `ctrl_startup_release`）與 `target_resetn` 遮蔽；最壞只是暖重置指示晚一個 ps_clk 解除。改 RTL 同步釋放需要再一次完整重建，且會讓事件捕捉晚 2 拍。
  - 更正（2026-11-25）：「下一拍一定清除」「晚一拍解除」是確定性的說法，不準確。同步器只能降低 metastability 傳播的機率，不保證在特定拍內解除；解除時間是機率分布，『晚一拍』只是最可能的情形。數量級未量化：final.dcp 的 report_synchronizer_mtbf 只涵蓋 ASYNC_REG 資料同步鏈，`ctrl_reset_event` 這顆 PRE 捕捉 FF 與 `ctrl_startup_release` 這類 reset 型釋放鏈都不在報告中（freeze_check_001）。安全論證不受影響：不定值只出現在 startup_armed 置位之前，被遮蔽的範圍不依賴解除拍數。
- 2026-11-24：checkpoint CLI 新增 `--status-summary <JSON>`，可以替換 status_summary（headline、accepted_gates、blockers）與 unresolved；本次內容存於 `docs/status_summary/STATUS_SUMMARY_20261124.json`。理由：status_summary 是 CURRENT_STATUS／HANDOFF 的來源，原本只能沿用舊值，已過期且無正式更新方式。
- 2026-11-24：rtl_rebuild_004 的 final.dcp（sha256 `5f29051512e6…`）升格為現行參考版本，20656f34（`qualified.dcp`）保留為回退版本。通過的 6 道關卡：(1) 來源可追溯，原版對照件與 Codex IP run 同為 147 LUT／573 FF，無計畫外網表修補；(2) WNS +0.001 ns、setup／hold／recovery／removal 違例 0、DRC 0；(3) 10 張固定表、BRAM66、ADC valid PIP、692 列 bank 與 20656f34 身分相同，最差 slack 相同或更好；(4) mailbox／PFS XSim 816／816（本版實測飛行）；(5) 44 ENARDEN 全受 veto 控制，28 個 WEA 為未用 byte-enable；(6) HPM1 CDC-1 消失、CDC-7 waiver、無新增 Critical。剩下的風險：WNS 無餘裕；19 筆既有 CDC Critical 未審；只有 DCP／XSim 證據；新首級重繞流程未實跑；尚無 bitstream／BOOT。理由：所有門檻都已通過，而 20656f34 仍有 26 筆違例。
- 2026-11-24：減重暫存區誤搬了被 Host 測試收據引用的檔案，不等到 12-08，立即以 stage_restore.py 還原 58 個（記錄在 `results/_cleanup_audit_20261124_project/restore_tests_20261124/RESTORE_RECORD.json`，manifest 不改）。發現方法是動態追蹤 Host 測試實際載入的收據 JSON 與 checked 路徑，再加上對 1,540 個程式檔的靜態比對；還原後 Host 測試只剩 test_runner 2 項既有的 cli.py 釘選失敗。理由：清空後這些證據測試會永久失敗，且原檔不可重建出相同 SHA。
- 2026-11-24：現行參考 final.dcp 的 18 筆既有 CDC Critical 以 waiver 處理（`tests/rtl/cdc_reset_closure/cdc_critical_waivers.xdc`，由 closure.xdc 產生器附加），每筆限定單一來源／目的腳，理由寫明最壞後果與方向。理由：逐筆審查後，這些路徑的最壞結果都是多拉一次 reset、多報一次故障、晚一拍釋放或除錯快照不一致，屬停止或無害方向，不會造成錯誤資料、授權或 RF 發布；SD-FEC reset 保持 32 clk 週期，滿足 PG256 的 6 週期。第 7 列（SID1 packetizer legacy 觸發）因觸發錐有兩個暫存器起點，不 waiver，改提 RTL 方案（在 UDP 時脈域先暫存一拍），等待確認。
- 2026-11-24：查證發現 `packetizer_sid1`（BD instance `sid1_packetizer_swap`）與 Codex 修改的 stream manager 原始碼只存在 results/（例如 `BOARD_022_SHARED_PACKETIZER_001/packetizer_top_sid1.vhd`、CANDIDATE_REPO），git 沒有紀錄。來源可由 SHA 追溯，所以不列為 blocker，但在改 RTL 之前應先納入 git。理由：results/ 不在 git 備份範圍，修改這些 IP 時無法由 repo 重現。
- 2026-11-25：第 2、3 列（`pfs_release_to_dac` CLR）在 CDC-12 waive 後改報的 2 筆 CDC-10 也以 waiver 處理。理由比其他列多一層：`owner_permit && !emergency` 的 LUT 可能短暫輸出 1（短暫解除，方向錯誤），但兩級同步器共用同一個 CLR，短於一拍的解除會在 1 到達輸出前被清除，下游還有兩緣的本地 guard；已在 final.dcp 網表核對成立（freeze_check_001）。
- 2026-11-25：第 7 列的 RTL 修正方向同意，但不單獨執行；等原始碼納入 git 的計畫確認後，再與 veto 上界約束合併成一次重建。理由：stream manager 原始碼目前只在 results/，先改 RTL 會讓修改無法由 repo 重現。
- 2026-11-25：建立 `REFERENCE_FREEZE_5f290515.md` 凍結現行參考的 DCP、約束、子件、腳本與收據 SHA，並明載 DCP 本身不含 waiver，正式重建與 CDC 檢查必須套用 cdc7_waiver.xdc 與 cdc_critical_waivers.xdc。理由：waiver 是在建置之後才加上的，只看 DCP 會誤判 CDC 狀態。
- 2026-11-25：veto 上界採用 B（建置後關卡）：每次 route 後用 veto.tcl 量測，Slow／max 任一 ENARDEN 或 WEA 的資料延遲超過 3,922 ps 就判建置失敗；量測不完整（ENARDEN 不是 44、WEA 不是 104 個有路徑的端點）也判失敗。實作在 `tests/rtl/rtl_rebuild/veto_gate.py`，`run.py` 的 impl 之後呼叫，結果寫進收據的 `veto_gate`。理由：816 案 XSim 只涵蓋到 VETO_PS 3922；不開 preset／clear 弧，就不會影響全板分析。veto 越早到越安全，所以不設下界。A（set_max_delay）暫不採用。
- 2026-11-25：src/ 與 board/ 同名但內容不同的 13 個 RTL 檔，目前以 board/（建置 final.dcp 實際使用的版本）為準；src/ 不改。逐檔判斷見 SOURCE_IMPORT_001.md：13 個都是 board 版比較新，都含程式碼修改；其中 3 個只擴充介面或傳遞參數，1 個是時序重構，其餘 9 個有功能修改。最後以哪一版為準由使用者決定。
- 2026-11-25：board/ 先 commit，不等等效驗證。理由：先把建置 final.dcp 實際使用的原始碼保存進 git。等效驗證另有結論前，board/ 只代表「建置所用的原始碼」，不代表「只靠 git 就能重現子 DCP」：IP run 還依賴 HELIX.gen 的生成產物，等效驗證第 1 次因此失敗，是否收入生成產物待使用者決定。
- 2026-11-25：另一對話的 A53 韌體差距盤點原樣收為 `docs/FIRMWARE_GAP_AUDIT_001.md`。status_summary 的 blockers 新增「沒有可開機的 v8 韌體」；盤點中的 R1（PFS1 watchdog `WATCHDOG_TIMEOUT_CYCLES=96`，125 MHz 下約 768 ns，軟體心跳可能趕不上，而且 F_TIMEOUT 是黏滯的）列為待確認風險。另一對話正在調查 R1；如果結論是要改，會併進合併重建。
- 2026-11-25：等效驗證需要的 HELIX.gen 生成產物採 A：非函式庫的生成檔收進 `board/gen/`（依 results/ 下原路徑放置）；和 Vivado 2022.2 安裝目錄逐 byte 相同的 Xilinx 函式庫檔不進 git，只在 MANIFEST 以 `role=vivado_lib` 登記原路徑、SHA 與安裝來源路徑，重跑時從安裝目錄複製並核對 SHA，不符就停；MANIFEST 第一行註明需要 Vivado 2022.2。實際比對結果：函式庫檔 235 個、生成檔 408 個。原估 101／542 的差異來自比對規則：原估只算 `*_rfs.*`／xpm 檔；實際按檔名比對整個安裝目錄 data/ip，多找到 134 個（ila／xsdbm／ltlib 等的 .vh、fir_compiler 的 .xdc），也都是 Xilinx 函式庫檔。理由：生成檔是重跑 IP run 必要的輸入；函式庫檔可以由安裝目錄逐 byte 取得，不必放進 git。
- 2026-11-25：PFS1 watchdog `WATCHDOG_TIMEOUT_CYCLES` 由 96 改為 12,500,000（W-a，pl_clk1 124.998749 MHz 下約 100 ms），併入合併重建。理由（WATCHDOG_TIMEOUT_REVIEW_001.md）：96 是 XSim 與 Host 測試沿用下來的佔位值，從來沒有以實際時間審查過；768 ns 的期限軟體做不到。在單一 owner 架構下，心跳最壞間隔約 61 ms（週期 25 ms＋operation 25 ms＋lateness 1 ms＋tick 10 ms）。逾時之後 emergency 會拉低 `run_udp_resetn`／`run_rf_resetn`，Ethernet、控制、RF 一起停擺，而且黏滯位元只能靠重新載入 bitstream 清除。不武裝則 DAC 一直被擋，TX 永遠不能用。W-a 不必改軟體的週期設定；PS 當機後最多約 100 ms 才封鎖 DAC。目前沒有更嚴格的 RF 停止時間規格。參數經由 BD 產生的 PFS1 wrapper 傳入子件，RTL 原始碼不改。
- 2026-11-25：子 DCP 等效判定加入 leaf pin 連線比對，funcsim 分成「加密區塊以外逐行相同」與「加密區塊結構（檔頭、byte 數）相同」兩項。EQUIVALENT 必須 utilization、cell（NAME／REF／INIT）、net、連線、未加密 funcsim、加密結構六項全部相同。理由：Xilinx 加密 IP 每次寫出都重新加密，密文必然不同；實測 Vivado 可以查詢加密 IP 內部的 net，所以用連線清單比對來補上加密區塊內部的連線。AGC、OFDM_demod、SSB_TOP 依此判定 EQUIVALENT。
- 2026-11-25：S0-1（FSBL 的 PL reset 脈衝可能讓 PFS1 記下黏滯的 warm reset 與 F_PS_RESET，推論）列入 unresolved，並在合併重建計畫預留一節 PL 端修正。韌體對話以 XSim 確認後，由使用者決定是否併入。WATCHDOG_TIMEOUT_REVIEW_001.md 原文保留，另加更正註記。
- 2026-11-25：watchdog 定案採 W-a（12,500,000 cycles，約 100 ms）。理由：指導老師沒有規定 RF 停止時間的規格；W-a 不必改軟體的週期設定，心跳最壞間隔約 61 ms，在 2/3 門檻（約 66.7 ms）之內。
- 2026-11-25：Stage 0 預計 2026-11-30（一）晚上在 lab 進行。目標是在 11/27（五）前完成合併重建，Stage 0 改用重建後的 bitstream；趕不上就用現有的 Stage 0 BOOT（`results/stage0_bitstream_001/boot/BOOT.bin`，來自 5f290515），必要時再加上韌體對話提出的選項 C（FSBL 備案）。使用者原文寫「11/28（五）」，但 2026-11-28 是星期六，在使用者確認前先以 11/27（五）排程。
- 2026-11-25：helix_tx_native_lifetime_0 接受為相同（使用者決定）。理由：參考子 DCP 來自 IP cache（fft_native_lifetime 的已綜合網表，同一個 module_ref、參數相同），重跑的結果在 utilization、cell、net、連線上都相同，funcsim 只差名稱。接受紀錄另存，原 MISMATCH 收據不改。
- 2026-11-25：子件之間的相依記錄在 RECIPES.json 的 `depends_on`；相依產物一律使用只靠 board/ 重跑、而且已經 EQUIVALENT 的 DCP，不使用 results/ 裡的原檔。理由：整條鏈都只依賴 git。
- 2026-11-25：合併重建拆成重建 A（W-a＋S0-1 F2＋veto B，11/27 晚上前完成）與重建 B（第 7 列、TIMING-7、第 15 列、GPIO，回 lab 之後）。理由：WNS 只有 +0.001 ns，而且對 Stage 0 有影響的只有 S0-1。重建 A 有條件預先授權（條件見 VIVADO_REBUILD_A_PLAN_001.md），不自動升格。日期以 11/27（五）完成、11/28（六）緩衝、11/29（日）20:00 凍結 lab 產物為準。
- 2026-11-25：W-a 的 PFS1 wrapper 改用「兩處文字替換＋diff 只允許這兩行＋網表常數檢查」產生，不再寫「由 Vivado 依 BD 重新產生」。理由：module reference IP 不能脫離 BD 單獨 generate_target，而 board/ 沒有整個 BD 專案。重建 A 的 link 沿用舊的專案複本，所以從新 DCP 匯出的 hwh 可能仍顯示 96；韌體端必須用自己的常數，不能從 hwh 讀這個值。
- 2026-11-25：F2 併入 board/ 的前提與規則（使用者決定，依 HANDOFF_F2.md 第 6 節）：HANDOFF_F2.md 的「驗證對象版本核對」一節確認全部對上之後才併入；PFS1 的 native.tcl 完整執行，舊網表斷言觸發就停；W-a 與穩定期常數用 funcsim 網表或網表查詢證明，不依賴綜合 log（Vivado 2022.2 non-project 不會印 `Parameter … bound to:`）；FF 數的預期值改成 PFS1 +72、HPM1 +19；重建後在整板 report_cdc 確認 ps_qual_release 的分類。hwh 可能仍顯示 96 的附註，必須寫進重建 A 的凍結文件與 Stage 0b 的 lab 清單（實際值以網表為準）。主線先做的唯讀預核：orig/ 的 7 個基準檔都等於 final.dcp 的原始碼，F2 的 W-a wrapper 和主線覆蓋層逐 byte 相同。
- 2026-11-25：重建 A 的 final.dcp（c213540a…）升格為現行參考版本，5f29051512e6… 改為回退版本（使用者決定）。依據：子件綜合 FF 符合預期（2,941／594）、網表常數檢查（W-a 12,500,003.85 週期，主線與韌體對話一致）、回歸 7 項逐行相同、impl WNS +0.003 ns 違例 0、veto 3,912 ps（≤ 3,922）、CDC Critical 只剩第 7 列（第 2 列改報的 sticky_faults_reg[4] 經 RTL 確認後加 waiver）、readback 與 watchdog_windows 和 5f290515 相同。凍結清單 REFERENCE_FREEZE_c213540a.md；hwh 可能仍顯示 96，實際值以網表為準。
- 2026-11-25：readback 關卡的判定條件改為「列數相同、最差 slack 不變差、BRAM66／ADC PIP／bank 完全相同」（使用者決定）。理由：重新 place 後，各表「最差路徑的起終點」本來就會換，要求逐列相同不適用於新的布局。watchdog_windows 改以 5f290515 為比較基準。

- 2026-11-29：使用者確定 Q1 暫定 HFB_DAC_02 → HFB_ADC_02，現場核實；Q2 TX 10 dB／RX 無額外衰減；Q3 新短單頻序列先做 Host 離線；Q4 期望頻點峰值較噪聲 ≥20 dB；Q5 沿用 DAC，不改 VOP，不接天線／放大器。Host 候選 001 保留供審查；目前 LBM 實體頻點與停止契約不足，S1.10 記 TX 未做。11/29 最終凍結、實板操作與正式 checkpoint 均待當次授權。[依據](LAB_HOST_READINESS_20261129.md)
- 2026-11-30：凍結 Host 候選 001（`results/lab_readiness_20261129_001`），11/30 lab 以 `runbooks/lab_nov30/` 與 kit 為準（使用者決定）。凍結前核對：READINESS.json、KIT.sha256 15 檔相符，validation_002 的 52 個來源釘選與工作樹一致。`results/lab_20261130_001` 的合併清單與 `a1_probe.py` 已被取代：`wd-arm` 送 `wdArm\n`，少了命令名稱後的空格，舊解析器不會執行；該目錄的 `BOOT_A1.bin` 仍有效。[說明](../results/lab_20261130_001/SUPERSEDED_BY_CODEX_KIT.md)
- 2026-11-30：11/30 lab 在 BOOT-A 判為異常後偏離 kit（使用者決定）：不進 B、暫緩 R，改以 B2 ELF（DAC reset 失敗不致命）、唯讀診斷 ELF（B2d、B2d2 v2）與 FSBL'（F1：只放開 pl_resetn0、不打高-低脈衝；F1d：唯讀計時與 GPIO）上板，授權範圍只到 read／RX；結束時還原原卡並以原版冷開機做對照。F1 只是實證用的繞過，尚未決定要正式化 F1 或改 HW 修 watchdog 開機期；kit B 段「舊 ELF＋B bitstream 會回覆」的前提已證實不成立，待修正。[總結](../results/nov30_physical_Jr85Dj2x/SUMMARY.md)
- 2026-12-01：第 4 個契約缺口（target_resetn 沒有 PS 可讀的就緒指示，加上 ATB 會讓提早存取變成永久 emergency）近期採 (a)＋(c)：LMK 後等一個可調常數（預設 20 ms）才做第一次 target_resetn 底下的存取；第一次 NET1 讀值正確之後才開 FPD ATB。(b) 非阻塞的就緒指示列為下一版 bitstream 的待辦（使用者決定）。
- 2026-12-01：B4 以 B2d2 v2 為基礎，加入 NET1 bind 與 LWE 逐筆登記；A1 暫時不動，A1 的修正待辦另列在 HW_SW_CONTRACT.md 第 2A 節。HW_SW_CONTRACT.md 等 B4 完成後，與 B4 一起以白名單 commit（使用者決定）。
- 2026-12-01：B4 接受 C17 唯讀預檢（第一次 NET1 存取前讀 PFS1 st／flt／su，fence 已 trip 就放棄網路初始化），ELF 以 a4714870… 為準；BOOT_B4 為 c806b2f7…。lab 現場依 LAB_B4_KIT_SUPPLEMENT.md 與 Codex 審查結論（docs/codex/）操作；補充兩條停止條件：NET1 bind 完成前禁止觸發任何 RF；session 期間不得拔插 SFP 或變動網卡。上板時間由使用者決定（使用者決定）。
- 2026-12-01：重建 B 範圍定為只做時序與 CDC：第 7 列（Codex ROW7.diff）、TIMING-7、第 15 列、GPIO；DSP vt_single_sync 例外與 MTS／SYSREF 依 Codex CONSTRAINTS.md 判斷，缺板外資料的項目列為 deferred。功能修改（TX＋RX native cold qual、PFS1 ready CSR 0x204）另開重建 C，等 B4 上板後再定。授權以唯讀方式開 c213540a final.dcp 補跑 a03／b02 調查（runner 改綁 A 的 SHA，輸出寫到新目錄，執行前用 ps 確認共用主機資源並限制執行緒數）；調查完成後 VIVADO_REBUILD_B_PLAN 定稿，經使用者看過才開跑 implementation（使用者決定）。
- 2026-12-01：DSP vt_single_sync 的 blanket false path 列為 deferred、另開工作項目，並標記為**進入 TX 階段前必須處理**；SSB_LBM 的 232 條（datapath 最長 5.249 ns，週期 4.069 ns）特別註明，可能與 Q3 的 LBM 異常有關（目前沒有交易或波形證據，因果 UNKNOWN）（使用者決定）。
- 2026-12-01：重建 B 的 GPIO 關卡判準改為「沒有被例外涵蓋的輸出為 0，且例外恰好只涵蓋 C11／B12 兩支」；原字面判準 no_output_delay=0 的 FAIL 紀錄（codex_rebuild_b_signoff_001 GATES.json）保留不改。B002（e45703227ee1…）保留為候選、不升格，正式參考仍為 A（c213540a）；重建 C 以 B002 為起點（使用者決定）。
- 2026-12-01：B4.1 lab 現場決定（操作者）：(1) K1 與 §4 的 `umount` 改用 `sudo umount`（卡由 sudo 掛載、fstab 無 /mnt/sd），收工後在 kit 追加更正；(2) 掛載時的 FAT dirty 訊息判為板上 app 掛載 SD、斷電不卸載所致，不做 fsck，由 put 檢查與 K1 把關（Claude 註：寫入旗標的確切層次未查證；19:11 正常卸載、板子開機斷電後 20:06 又出現，支持此判讀）；(3) 18 筆通過後，在同一次開機做一次 kit B61 RX8，以及 6 筆 stream_manager／PS GPIO 診斷讀取（新工具 b41_diag_read.py，sha256 7437fc37…）。兩者都在兩份獨立審查與 B4.1 kit 的範圍外，結果只記錄、不升格。[總結](LAB_20261201_B41_SUMMARY.md)
- 2026-12-02：路線改為選項 B（回 P3 基線加最小改動），B 線全部凍結、不刪不改（使用者決定）。P0 只改 Host：實體 P3 adapter、持續 session、camera→RF→decoder→Dashboard、saved RF replay 離線驗證、conducted runbook；P3 BOOT 867e2b05 與原卡不動、不寫 SD。範圍守則寫入子專案 CLAUDE.md。理由與比較見 results/rebaseline_eval_001/REPORT.md（B 線 19 天實板只有控制面、RX 0 bytes、TX 未發射；P3 有 47/47 與 JPEG CRC 實證；P3＋最小改動估 3–6 週 vs B 線 6–10 週）。
- 2026-12-03（使用者決定）：P3PDU 僅修改 LOW-BW UPS serializer；同意在 N=64 全鏈逐字 XSim 與整板 setup／hold 通過後登錄新 BOOT。已核對上述兩項及 P3PD 軟體分區，新增 P3PDU。原 P3P、P3PD 可獨立選用。下次 conducted 先 N=16，通過後另行授權 N=64。連續時槽方案 B 目前只完成[設計](B_CONTINUOUS_SLOT_DESIGN.md)。

- 2026-12-07　依使用者授權，V2.3 實作限於 Host。依 localhost A/B 保留 encoder 與 SENSE 同時開始，將每筆 RF 用量預留持久化後才觸發。原 V2.2 可獨立運行。demod busy 與下游排空待既有 ILA 在同一事件辨別；固定節拍追蹤、有界排隊、末符號 CP 重疊接納均為提案，PL 施工待使用者決定。[量測](../results/demo_prep_002d/PERFORMANCE.json) · [診斷](../results/ila_demod_busy_plan_001/PLAN.md) · [方案](../results/rx_tracking_proposal_001/PLAN.md)

- 2026-12-07　P3PDUA BOOT04 完成 V2.3 實機短場及 30 張長場。使用者決定先以既有 ILA 確認早到 marker 是否在 demod busy 時被忽略，取得同一事件波形後再決定是否採用方案 A 的 PL 追蹤修改。現場 ILA 與 PL 施工均待另行通知。[全天實機摘要](../results/demo_onboard_20261207_v23/REPORT.md) · [ILA 程序](../results/ila_demod_busy_plan_001/PLAN.md) · [方案 A](../results/rx_tracking_proposal_001/PLAN.md)

- 依 BOOT05 預演與使用者核准，P3PDUA 增設獨立的 ILA 診斷 S4。普通 boot_gate 在 HW Manager 斷線時執行；首場診斷 RF 前須完成同一私有 Tcl 連線的零 RF A（≥180 秒，觀測間隔 ≤30 秒）與 E（自然 FULL、position 與 SHA 相符）。主機記錄探針，native 綁定 arm 檔 SHA 與原 RF 上限。首場限 frame101、1×16、60 秒，長場窄觸發須有正常窗實測校準。現場 RF 仍須當次授權。[執行程序](../runbooks/p3_p0/ILA_DIAGNOSTIC.md)

- 2026-12-08　V3 連續 conducted demo 沿用 P3PDU／P3PDUA 與 V2.3 的單一 native session。使用者採納終端逐段續期及少送容忍。若本次有限 replay 內有合法 stamp 缺 IQ，保存整批 seq、tick、role、burst 與 raw SHA，無法唯一配對時略過該產品，FIFO 核空後繼續。多窗、lost／身分異常、CRC 或 native fault 仍停場。最近 K 個感測 aperture 與相機 frame 保留完整產品，摘要、授權和台帳永久保留。[Host 設計與收據](../results/demo_prep_003/REPORT.md) · [現場流程](../results/demo_prep_003/RUNBOOK.md)

2026/12/08，V3 encoder 以每一代為同步邊界。來源、SHA、CRC、授權預留、時戳 census 和永久收據均沿用現有格式。每批已開啟的證據檔案和目錄全部同步成功後才交給 COMM。以同一種 JPEG 發布計時邊界比較版本。[決策依據](../results/demo_v3_perf_001/REPORT.md)

2026/12/08，V3 手機相機預定使用獨立 HTTPS 8443 與 loopback 18765。操作者以一次性配對碼授予本場相機權限，READY 後才能上傳，encoder 取走後才接受下一張。管理者依前後完整快照單獨增減 8443。原有 443 的根路徑轉送至學弟的 8085。[操作步驟](../results/v3_phone_https_001/RUNBOOK.md)

2026/12/08，12/07 存檔的 full-grid 比較排除 X=0 的 RE，依載波做符號複數平均，兩種方法共用 Hann、Hamming 與單位通道峰值尺度。主徑 Doppler 底與遠離主峰的背景分別報告。方案 B 的連續 slow-time 僅用於設計對照。[離線分析定義](../results/fullgrid_rd_20261207_001/REPORT.md)

2026/12/08，ILA 診斷場由普通 Bash 保存 Vivado 啟動前的 Host 環境。discover 與 dryrun 透過現場相同的子程序入口驗證 Python 匯入與已登錄 native 的動態載入。BOOT01 `_04` 的授權尚未消耗、已過期，`_05` 使用新連線、同連線 A/E 和新授權。[現場程序](../runbooks/p3_p0/ILA_DIAGNOSTIC.md) · [驗證收據](../results/ila_host_env_001/REVIEW.json)

## 2026-12-08 收工決議｜P3PDUA_20261208_BOOT01

**V3 手機 demo 已在本次 conducted 接線跑通。** iPhone 實拍經 RF 到 dashboard，generation 交接修正後的實機長場發布 165 張 JPEG、160 張 RD。五次 SENSE 降級仍計入結果。該場完成一次續期、一次拒絕續期及期限收尾。此結論適用於這次 boot、接線與軟體組合。操作者於 22:11:35 斷電，該 boot 的實驗結束。[末場收據](../results/tdm3_phone_20261208_215813/TDM_RECEIPT.json) · [開關機紀錄](../results/p3_lab_20261208_P3PDUA_boot1/BOOT_NOTES.txt)

| 支持決議的場次與路徑 | 證據層級 | 終態與判讀 | 對應功能／修正 commit |
|---|---|---|---|
| [BOOT01 boot_gate](../results/p3_lab_20261208_P3PDUA_boot1/BOOT_GATE/BOOT_GATE.json) | 實機 conducted | PASS，16/16，pilot SNR 穩態中位 25.60 dB，16 窗 EVM 平均 5.49%。 | `193e2c05a`、`27ef24f40` |
| [tdm3_20261208_195713](../results/tdm3_20261208_195713/TDM_RECEIPT.json) | 實機 conducted，檔案 producer | 120 s 到期，60 JPEG／60 RD，SENSE_0013 缺 4 IQ，degraded 1。warm 平均／p95 為 1.864／2.162 s。 | `9494cbbdd`、`0acde1be9` |
| [tdm3_phone_20261208_200356](../results/tdm3_phone_20261208_200356/TDM_RECEIPT.json) | 實機 conducted，手機入口 | 未及時配對，無續期，180 s 到期。0 JPEG、174 RD。 | `eeb28ce77`、`0acde1be9` |
| [tdm3_phone_20261208_201003](../results/tdm3_phone_20261208_201003/TDM_RECEIPT.json) | 實機 conducted，iPhone | 修正前，7 JPEG／11 RD 後因 `encoder/RELEASE_1.json` 的 ENOENT 進入 FAULT。 | `9494cbbdd`、`0acde1be9`，事後修正 `bd5464dc1` |
| [tdm3_phone_release_20261208_214954](../results/tdm3_phone_release_20261208_214954/TDM_RECEIPT.json) | iPhone，OFFLINE_SHIM，零 RF | 修正後，180 s 到期，55 JPEG／163 RD，FAULT 0。 | `bd5464dc1` |
| [tdm3_phone_20261208_215546](../results/tdm3_phone_20261208_215546/TDM_RECEIPT.json) | 實機入口，零 RF | 初始授權未作答，STOPPED，0 events。 | `92f014016`、`bd5464dc1` |
| [tdm3_phone_20261208_215813](../results/tdm3_phone_20261208_215813/TDM_RECEIPT.json) | 實機 conducted，iPhone | 續期 yes／no，300 s 到期，165 JPEG／160 RD、degraded 5。warm 平均／p95 為 1.781／2.110 s。 | `0acde1be9`、`bd5464dc1` |
| [ILA _01](../results/p3_lab_20261208_P3PDUA_boot1/ila_log_qvWkj1Yz/vivado.log) | 真實 Vivado，零 RF | discover 因 Host Python 環境失敗。 | `226ae8ec9`，修正 `cbe815065` |
| [ILA _02](../results/p3_lab_20261208_P3PDUA_boot1/ila_log_qvWkj1Yz/vivado_02.log) | 實機 ILA，零 RF | discover PASS，rehearse 寫入唯讀 CAPTURE_MODE 時停止。 | `226ae8ec9`，修正 `cbe815065` |
| [ILA _03](../results/p3_lab_20261208_P3PDUA_boot1/ila_log_qvWkj1Yz/vivado_03.log) | 實機 ILA，零 RF | 閒置 ARESETN=1，A 提前 FULL，已保存閒置 capture。 | `cbe815065`，後續預演修正 `61c3738c4`、`da7c28ced` |
| [ILA _04](../results/p3_lab_20261208_P3PDUA_boot1/ila04_log_NjCpweNX/vivado_04.log) | 實機 ILA，零 RF | A/E PASS。LD_LIBRARY_PATH 導致 native 未啟動，S4 授權未消耗。 | `da7c28ced`，修正 `6b77b35ca` |
| [ILA _05](../results/p3_lab_20261208_P3PDUA_boot1/P3PDUA_20261208_BOOT01_ILA_S4_05/CALIBRATION.json) | 實機 ILA，A/E 零 RF、S4 conducted | A/E PASS，診斷 S4 COMPLETE 16/16、capture FULL。已確認 IDLE=0、PROCESS=1、sym 13、count 1088..1095、markers 1024/124800。 | `226ae8ec9`、`6b77b35ca` |

**ILA 閒置觸發需考慮 session 歷史。** 12/07 BOOT05 的閒置波形 131072 拍均為 ARESETN=0，12/08 BOOT01 跑過 session 後的閒置波形 131072 拍均為 1。現場預演沿用以輸入 TVALID 驗證等待與自然觸發的流程。這兩份 capture 足以推翻「閒置值固定」的假設，切換發生在哪個 session 或控制動作仍無逐拍證據。[12/07 觀測](../results/ila_demod_busy_plan_001/PLAN.md) · [12/08 閒置波形](../results/p3_lab_20261208_P3PDUA_boot1/P3PDUA_20261208_BOOT01_ILA_S4_03/rehearsal_wait_idle_after_sessions.csv)

**ILA 工具首次上板前必須在真實 Vivado 環境乾跑。** 先以實際版本、啟動包裝與子程序入口，在無板 batch 確認 Host Python 匯入、native loader/ABI 與無參數停止。現場 discover 後以同一 interpreter 執行唯讀 `p3ila::dryrun`，核對實際核的屬性權限、現值及預定值，再進入第一次 arm。這兩道檢查分別對應今晚的環境錯誤與唯讀屬性錯誤。[真實 Vivado 離線自檢](../results/ila_host_env_001/REVIEW.json) · [現場程序](../runbooks/p3_p0/ILA_DIAGNOSTIC.md)

**報告後再評估的待辦。** V3 畫質保留「一張 JPEG 拆多個 TB」的 `--jpeg-tbs` 選項提案，依既有大小上限與更新時間研究決定是否實作。感測的 matched-filter 估計列低優先，報告後再決定是否投入。[畫質研究 · 3c2fc83b6](../../results/v3_camera_quality_001/REPORT.md) · [今晚完整量測及收工 SHA](EXPERIMENT_INDEX.md#p3pdua-20261208-boot01-evening)

### 2026-12-09　RX tracking 方案 A 的核准邊界

本輪交付設計。建議預設 OFF、K=2，以首次 PSS 錨定 123,776 ticks，各 burst 獨立擷取。申請施工前須明列有限 replay 結束時如何阻止額外開窗。施工以操作者後續明確核准為起點，屆時開始計算四天停損。[方案 A 設計審查稿](../results/rx_tracking_design_001/PLAN.md)

### 2026-12-09　方案 A 第一關修訂與停損

操作者核准 ACQUIRE 要求同步後 TX-valid 已連續為高至少 32 個 RX 拍，首窗仍取實際 C。施工 T0 是 12/09 02:18:43，停損維持 12/13 02:18:43（台北）。離線逐筆核對在 N=16 與 64 仍有靜默尾窗，依核准條件停在第一關。傳遞 TX 已提交的有效槽數是待決提案。[第一關複驗](../results/rx_tracking_boundary_002/REPORT.md)

### 2026-12-09　RX tracking 兩案的邊界設計評估

離線測台推薦逐窗確認的 A2。每筆 timestamp 都須能對上真 TX 槽。RX 在 M+5 取樣同一段 TX-valid，在 M+32 收齊 PSS 確認與當期 RAM 的 IQ 才發布。K=2，漏確認就跳過該槽。此規格依賴可分辨的 burst 邊界與 CDC 下緣最多晚 5 拍。A1 在宣告 4 槽、實播 2 槽後獨立中止的反例多出一筆。此為設計建議，正式 RTL 施工待決，原 96 小時停損照舊。[設計與反例](../results/rx_tracking_boundary_003/REPORT.md)

### 2026-12-09　A2 正式 RTL 採保守尾界

操作者核准同一段同步 TX-valid 連續保持至 M+32 才發布，timestamp 保留物理 tick。130 例以 1,039 筆驗收，121 例全同、9 例各限略去指定真尾窗。M+5 的 1,048 筆保留為備案。OFF 繼續用 10,392 字 RAM 延遲。原定檢查點與停損時間沿用。[逐例口徑與下降沿上界](../results/rx_tracking_a2_impl_001/CHECKPOINT1_DECISION.md)

### 2026-12-09　A2 在有效增益窗內變更時停損

操作者規定每個已發布窗從首拍到 TLAST 的閉區間內，實際 IQ 乘法增益不能改變。動態 COMM 的 OFF 首窗 +1 拍為 143→144；ON 首拍與 +1 拍為 158→157→155。檢查點 1 判 FAIL，停在 XSim，保留 P3PDUA。後續反事實與 SENSE 統計屬失敗定位。[停損收據](../results/rx_tracking_a2_impl_001/CHECKPOINT1_STOP.json) · [報告](../results/rx_tracking_a2_impl_001/REPORT.md)

### 2026-12-09　A2 的增益判準改以 demod 接受的 IQ 為準

操作者指定保留基線原有的窗內增益階躍，改看階躍的資料端 symbol、雙樣點字序與幅度，並核對 COMM CRC 和 SENSE 未平移 range 峰值。先前的首 CP 與停損紀錄按原測試方法保存。完整 COMM 的直接探針追到兩個對應階躍都在 symbol 9，原始字差為 +3、+4，另列已知 32 拍後的殘差 −1、0 字。[逐字收據](../results/rx_tracking_a2_impl_001/gain_data_words_002/RECEIPT.json) · [判準歷程](../results/rx_tracking_a2_impl_001/CHECKPOINT1_DECISION.md)

### 2026-12-09　A2 四字位移及 FIR 原始差異分開驗收

操作者核准資料端階躍位於相同 symbol、扣除四字後殘差絕對值最多 1 字，幅度與 OFF 同一等級。RF 105,051 拍須獨立追到完整閉迴路的增益和 IQ，來源不明即未通過檢查點 1。兩項各自的 XSim 證據已通過，整體檢查點仍涵蓋 SENSE 16 窗的 RD。[位置與幅度](../results/rx_tracking_a2_impl_001/DATA_END_ASSESSMENT.json) · [FIR 原因](../results/rx_tracking_a2_impl_001/filter_105051/RECEIPT.json)

### 2026-12-09　A2 完整閉迴路通過檢查點 1

23:04 台北，依核准的資料端字序與幅度、獨立 FIR 定位及 SENSE 16 窗結果，撤回 `54e8d520e` 的停損，保留舊收據。開放原定的 SSB OOC 與整板增量實作，沿用 12/12 18:00 的檢查點 2。上板驗收另案。[檢查點 1](../results/rx_tracking_a2_impl_001/CHECKPOINT1_REVISED.json)

### 2026-12-09　V3 相機 JPEG 預設 1 TB

V3 與 `scripts/demo-day` 的 `--jpeg-tbs` 預設為 1：手機取景 160×90，每張 JPEG 至多 2,544 B，占 1 個 COMM TB／2 grids。`--jpeg-tbs 2`（224×126，至多 5,088 B）只在明確指定時使用。雙 TB 模式上板後的更新率與畫質尚未量測。[報告](../results/v3_jpeg_tbs_001/REPORT.md) · `68da79915`

### 2026-12-10　A2 的 CDC 判準改為 xpm_bus_skew_20261210

使用者在 12/10 01:10（台北）決定採選項 2，接受 XPM 慣例。理由：在 routed DCP 上執行 `report_exceptions -ignored`，結果顯示 `a2_route.tcl` 加的 max-delay 全被既有約束覆蓋：
- 第 743、745–765 項被 P3PDUA 原有的 false path 67／68（`*vt_single_sync*/dff*`）覆蓋；
- TX-valid 第 0 級（第 766 項）被 xpm_cdc_single 的 scoped false path 覆蓋。

基線的 31 條命令線原本就是 CDC-3 Info／False Path，所以原本的數值 slack 閘門不改約束就不可能達成。

被取代的三個閘門：`three_async_reg_stages`（第 0 級 setup slack）、`first_stages_covered`、`rf_consumers_normally_timed`。

新判準：
- TX-valid：三級都是 ASYNC_REG；第 0 級接受 XPM 的 False Path；第 1、2 級 setup／hold ≥ 0。
- 既有命令線：CDC 分類與例外都和基線相同，所有 bus skew 都 MET。
- 只新增 TX-valid，沒有新的 Critical，既有端點嚴重度沒有上升。

不改約束、不重跑 place/route。舊判準仍是 `a2_cdc_review.py` 的預設；新判準必須以 `--criteria xpm_bus_skew_20261210` 明確指定，收據的 `criteria_record` 記下決定者、時間、理由與被取代的閘門。[CDC_REVIEW（PASS）](../results/rx_tracking_a2_impl_001/route_001/post_002/CDC_REVIEW.json) · `27c1c5b4f`

### 2026-12-10　A2 上板驗收：DEGRADED 依成因分類、≥300 SENSE、單次開機

- **DEGRADED 分兩類**：
  - `PL_TRACKING`：burst 內至少一個間隔不是 123,776 tick，屬於 PL 追蹤問題；
  - `HOST_SHORT`：間隔全部是 123,776，但 Host 收到的少，屬於 Host 端少送。

  ON 閘門只要求 PL_TRACKING＝0，HOST_SHORT 只報告數量。12/09 兩場 P3PDUA 重跑的分類為 boot1 0／0、boot2 2／0。[判定腳本](../runbooks/p3_p0/a2_session_judge.py) · [重跑收據](../results/a2_onboard_prep_001/JUDGE_DRYRUN_20261209_P3PDUA_002.json)
- **≥300 SENSE**：指連續 300 個 SENSE burst。若 0 事件，95% 上限約為 3/N（three rule），N=300 時約 1%。12/08 兩場 P3PDUA 的基線是每個 SENSE 有 6/226＝2.65% 為 DEGRADED（[12/08 分析](../../results/analysis_20261208_001/REPORT.md)），所以 300 個 0 事件足以說明 A2 低於基線。
- **單次開機變體**：A2 冷開機 → 開機關卡（此時為上電預設的 OFF，視為實板 OFF 檢查）→ V3 作答前用 `a2_track.py` 設 ON 並讀回 → V3 `--seconds 900`。兩次開機的流程保留為完整版。[runbook 第 2A 節](../runbooks/p3_p0/A2_ONBOARD.md)
- **Session 前後的追蹤計數差**：misses／losses／early／late 只報告、不作閘門。計數器是 16-bit，差值按 2^16 取模。

### 2026-12-10　方案 A 上板停損原則

使用者在 12/10 上板前決定：
- **A2 的開機關卡 FAIL**：照 12/04 的規則斷電、稍候、重開。連續 3 次都 FAIL，就判定 A2 有問題，停止並還原卡片。
- **`a2_track.py` 的 set 或讀回 FAIL**：V3 拒答，停止本場，還原卡片。資料保留作事後分析。
- **跑的途中出現 PL_TRACKING DEGRADED**：不要中斷，跑滿後再評分。中途停掉會失去數據，而 PL_TRACKING 的次數本身就是結果。
- **時間不夠**：OTA 優先。A2 至少跑完 300 秒，結論註明實際的 N（例如「N≈145」），不當作 ≥300 的驗收。

原定的時間停損 12/13 02:18:43（台北）不變。

### 2026-12-10　方案 A 實板驗收通過

12/10 晚上用 conducted 單次開機驗收 A2（BOOT `9a90142c…`）。A2_JUDGE 的 ON 閘門判定 PASS：
- SENSE 318／318，達到 ≥300 的要求；
- PL_TRACKING DEGRADED 0，HOST_SHORT 0；
- 間隔 4,770／4,770 全部是 123,776 tick。

0／318 依 three rule 的 95% 上限約 0.94%，低於 12/08 P3PDUA 基線 2.65%。追蹤計數差 early 11、late 22、miss 0、loss 0，只報告、不作閘門。收據中沒有觸發停損的紀錄：開機目錄只有 boot1，開機關卡一次 PASS，a2_track 三份讀回都 PASS。

驗收範圍：conducted 10 dB、一次開機、一場 V3（852.8 s）。OFF 側的檢查是同次開機的開機關卡。A2 在 OTA 或多次開機下的行為沒有測。

結束後卡片已還原，並放回 P3PDUA（`af817d3b…`，K1 PASS）。本次沒有決定是否以 A2 取代 P3PDUA 作為 demo 預設。[A2_JUDGE.json](../results/p3_lab_20261210_P3PDUA_A2_boot1/A2_JUDGE.json) · 收據 `a824251da`

### 2026-12-10　OTA 感測鏈以人走動驗證通過

12/10 第二輪 OTA（P3PDUA_20261210_BOOT02，P3PDUA 卡，RX 直接接板，TX–RX 13 cm，0 dB）中，人在 1.2–1.5 m 走動：
- 原方法（ota-fan-rd2 `original`）直達 tap ±31 Hz 升高 +10.7 (+4.6, +13.6)／+10.5 (+4.8, +13.5) dB，全 range 升高 +2.9／+2.8 dB；
- 兩種對照（同場前後半、走動前後兩場 OFF）都在 ±1.3 dB 內，區間含 0；
- 換用走動後的 OFF 當基準，以及第一次走動的 FAULT 場次（26 個完整 burst），都重現同樣結果。

因此判定 OTA 感測鏈（TX → 空中 → RX → V3 收據 → 離線 range–Doppler）能看到同 range bin 內的人體運動，**OTA 感測鏈驗證通過**。

範圍與限制：
- 單次開機、單一走動者、每種條件一場；速度只到 1 個 Doppler bin 的解析度（0.95 m/s）；
- 即時 Dashboard 的 RD 圖沒有另外評估；
- 第一輪要求的逐 slot 相位扣除＋Hann＋中位數（new）會把同 bin 的短暫目標消掉，不作為預設。

風扇 ±155～186 Hz 譜線只算初步證據（書擋氣流不降、金屬鍋擋 RF 降回對照），不在這次判定之內。[REPORT](../results/ota_boot02_rd2_20261210_001/REPORT.md)

## 2026-12-14　OTA demo 的 COMM CRC 失敗改為保留影像並繼續（使用者同意）

只在 `--ota-demo`（`demo-day --mode ota`／`ota-offline`）生效：CRC 失敗標 DEGRADED、該 TB 不發布、保留上一張影像；連續 5 筆才以 `CONSECUTIVE_CRC_FAILURES` 停場。CRC 判定本身沒有改。conducted 與 ota_run 維持 2026-12-08 的規則，一次失敗就停場。

理由：12/14 首場 OTA demo 的第一筆 COMM 被外來脈衝干擾蓋住 DMRS 而失敗；離線重解當晚 QMC01 八場的 w1，46/960（4.8%）失敗，全都有干擾。照舊規則平均約 21 筆就會停場。[REPORT](../results/ota_crc_policy_001/REPORT.md)

## 2026-12-14　A2 OTA 的 DRAIN 逾時 FAULT 比照 NO_IQ_OR_WINDOWS 重跑（使用者同意）

`_a2_off_w64_r2` 因 Host 在 READY 後 25.36 ms 才上傳、超過韌體 25 ms 逾時而 FAULT。決定在同一次開機以 `_r3` 重跑；`_r2` 保留為 FAULT 收據，所有分析改用 `_r3`。規則已寫入 [A2_ONBOARD](../runbooks/p3_p0/A2_ONBOARD.md)。延遲的根本原因未確認。

## 2026-12-15　授權打錯字後，在同一次開機以 demo.py 跑 OTA demo（使用者當場決定）

BOOT04 gate PASS 後，OTA 授權題打成 `ues`，V3 在授權階段結束，沒有 RF、沒有啟動 native。使用者決定不重新冷開機，在同一次開機直接執行 `results/demo_prep_003/demo.py --boot-dir results/p3_lab_20261215_P3PDUA_boot4 --ota --ota-demo …`（`P3PDUA_20261215_BOOT04_ota_demo_m1`）。UART、tcpdump、Tailscale 8443 Serve 改為手動，Serve 以 `serve_check.py` 核對 `vacant`、`added`、`restored`。

理由：重接天線在 BOOT01 造成鏈路弱 5–8 dB；BOOT02、BOOT03 都沒開到機；同一次開機用 demo.py 跑 OTA 是 OTA_FAN_FIRST 的既有做法。這是對 OTA_DEMO.md／CHEATSHEET 的偏離，不是新的常規流程；要寫進 CHEATSHEET 當備援，需另行同意。[REPORT](../results/lab_20261215_analysis_001/REPORT.md)

## 2026-12-15　CHEATSHEET 收入同一次開機的 demo.py 備援與授權注意事項（使用者同意）

上一則的備援流程經使用者同意，寫入 [DEMO_DAY_CHEATSHEET](../runbooks/p3_p0/DEMO_DAY_CHEATSHEET.md) F 節「授權題打錯字」。適用條件：gate PASS、V3 只因授權未成立而結束、沒有發過 RF、沒斷電、天線沒動。仍屬偏離手冊，每一步都要當場授權。同時補上：授權題只接受小寫 `yes` 且沒有重答機制、可以提前完成 gate 停在換線提示、SMA 手鎖緊、12/15 A/B 結果（約 7 dB）、QMC ×1.0。demo-day 程式沒有改。

## 2026-12-15　已推送的 CREDENTIALS.json 不改寫歷史，改為取消追蹤並擋下（使用者決定）

`426856390d`（已推送）收進 27 個 `ingress/CREDENTIALS.json`，內容是各場 dashboard／相機／控制的 Bearer token。這些 token 只在場次期間有效，服務在場次結束時就關閉了。決定**不改寫歷史**，改為：
- 另開 commit，以 `git rm --cached` 取消追蹤這 27 個檔，磁碟上的檔案保留；
- `.gitignore` 加入 `**/CREDENTIALS.json`、`**/RF_AUTH.json`、`**/RF_AUTH.json.*`、`**/phone_serve/`。白名單是用 `git add -f` 加入的，會繞過 .gitignore，所以真正的防線是下一項的掃描；
- 新增 [secret_scan.py](../results/lab_20261215_analysis_001/scripts/secret_scan.py)，commit 與 push 前都要跑。它依檔名擋下以上幾類檔案，依內容擋下私鑰、Bearer、token 鍵值、各家金鑰與 email；另外也會比對磁碟上所有 CREDENTIALS.json 的 token 值，任何一個出現在待提交的檔案裡就擋下。以 `426856390d` 驗證時，抓到的正好是這 27 個檔。

## 2026-12-15　demo-day 在 A2 映像下自動設定 TRACK ON，並可傳 `--keep`（使用者批准 Host 修改）

- 只在 `--mode ota`／`ota-offline` 且 `--image P3PDUA_A2` 時生效：conducted gate PASS、RF 已停後，換線題之前，多一題「A2 TRACK 將設為 ON（寫 PL 暫存器、不發 RF）？(yes/no)」。
  - 答 `yes` 才依序執行：檢查 UDP 10000–10002 與 native → `a2_track read --expect off` → `set --mode on --k 2` → 確認讀回為 ON K=2。
  - 答錯或任一步失敗，就結束本場，不重試、不進 V3。
  - V3 結束後再 `read --expect on`；SUMMARY 加一行 TRACK 前後狀態與計數差值。
- `--keep` 採做法 A，原樣傳給 demo.py。新增 `--renewals`，demo.py 的 `--disk-mib` 依兩者計算；啟動前檢查磁碟空間。預設值的行為與以前相同。
- 修改前的預設上限 2048 MiB 估計只夠約 400 秒，所以續期一次會以 `DISK_LIMIT` 停場。CHEATSHEET 步驟 2 改為加上 `--keep 1000 --renewals 1`。
- [離線預演](../results/a2_track_demo_day_001/REPORT.md)後，A2 demo-day 使用 `ota_demo_001/native_a2` 於 **12/15 實板首次通過**（300 s，CRC 失敗 0/83，DEGRADED 0，TRACK pre/set/post PASS）。見 [實板收據](../results/p3_lab_20261215_P3PDUA_A2_boot1/SUMMARY.md)。

## 2026-12-15　secret_scan 改為 fail-closed（使用者指示）

- 起因：commit `00e70ba520` 之前，把 CLAUDE.md 直接傳給 `--list`。每一行都被當成不存在的路徑，結果是掃了 0 bytes 卻判定 CLEAN；之後改用 `--range` 重掃才確認無誤。
- 規則：以下任一情況，判定為 `NOT_SCANNED`（exit 3），不會判成 CLEAN，並在 stderr 列出原因。已看到的 findings 照樣寫進報告。
  - 掃描檔案數為 0；
  - 總 bytes 為 0；
  - `--list` 裡有不存在的路徑，或 `--range` 的路徑在 B 中沒有 blob；
  - `--token-root` 收不到任何已知 token。
- 測試：`results/lab_20261215_analysis_001/scripts/test_secret_scan.py`，在暫存 git repo 中跑 11 項。

## 2026-12-16　論文引用以兩份 lab 總結的勘誤節為準（使用者指示）

依 Codex 審查，在 [LAB_20261215_SUMMARY §9](LAB_20261215_SUMMARY.md) 與 [LAB_20261214_SUMMARY §11](LAB_20261214_SUMMARY.md) 附加「勘誤與口徑說明」，原文不改。要點：A2 BOOT02 的展示效能用 2.52 s（全部間隔）；12/15 A2 BOOT02 的 DEGRADED 6、12/14 BOOT02 的 DEGRADED 43 依勘誤分類；A2 寫成「觀察到缺 IQ 為 0；PSS 漏檢仍存在」；錄影寫成「與主機 I/O 負載相符，只有一組 A/B，不是確定因果」。子專案 README 第 147 行同步改為這個口徑。

## 2026-12-16　demo 當天用 DEMO_DAY_A2_OTA.md，舊一頁卡標為已取代（使用者決定）

新增 [DEMO_DAY_A2_OTA.md](../runbooks/p3_p0/DEMO_DAY_A2_OTA.md)，把 CHEATSHEET 依時間順序重排，指令逐字複製並標來源行號，不新增機制。原本命名為 DEMO_DAY_ONEPAGE.md，但和舊的 DEMO_DAY_ONE_PAGE.md 只差一個底線，容易開錯，所以改名。舊檔末尾附加「已被取代」一行，原文和其他文件裡的連結都不動。全部失敗時的備案（播投影片第 2 頁的影片，或 `xdg-open ~/下載/demo_ota_a2_20261215.mp4`）由使用者指定，不是 CHEATSHEET 的指令。

## 2026-12-17　延後寫入先實作 C 版本，放在新檔；12/23 demo 用現有版本（使用者決定）

依 [fsync_eval_20261217_001](../results/fsync_eval_20261217_001/REPORT.md) 選定 C 版本：只改 Python，不重建 native。使用者選擇放法甲：新增 `results/demo_prep_004/demo.py` 和 `scripts/demo-day-deferred`，現有的 `scripts/demo-day`、`demo_prep_003/demo.py`、`ota_demo_001/native_a2/` 一行都不改，12/23 照 DEMO_DAY_A2_OTA.md 用現有版本。規則：

- `--deferred-sync` 預設關閉；續期、STOP、授權維持嚴格 fsync；native 和 RF 帳本不動；CRC、SHA 檢查不動。
- P12 只放在新版本。
- `disk_budget` 用暫定上界，之後要用實板校正。
- RF 額度（300 SENSE／300 COMM／19,800 grids、300 秒）不改。
- DEMO_DAY_A2_OTA.md 和 CHEATSHEET 不改，使用說明另寫在 [DEFERRED_SYNC_NOTES.md](../runbooks/p3_p0/DEFERRED_SYNC_NOTES.md)。

實作與 loopback 驗證見 [deferred_sync_impl_20261217_001](../results/deferred_sync_impl_20261217_001/REPORT.md)。

## 2026-12-21　deferred-sync 已在板上驗證（n=1），12/23 demo 仍用 scripts/demo-day（使用者決定）

- **驗證結果：**`scripts/demo-day-deferred --deferred-sync` 已在實板 OTA 跑過一場有效場次（12/21 BOOT03）。
  - 收尾 syncfs PASS，保留的 fsync 0 次失敗，SHA256SUMS PASS。
  - 拒絕續期的收據 `declined_1.json` 正常寫出。
  - 結果見 [deferred_sync_board_20261221_001](../results/deferred_sync_board_20261221_001/REPORT.md)。
- **限制：**只有 n=1，OTA 通道不受控，差異不能歸因。
- **12/23 demo 仍然使用 `scripts/demo-day`**，照 DEMO_DAY_A2_OTA.md 執行，不加 `--deferred-sync`。
- **要不要改成預設，留到 demo 之後再決定。**

## 2026-12-23　Joint V1 只做離線，上板入口保持關閉（使用者決定）

joint 用新檔實作：`results/demo_prep_005/` 與 `scripts/demo-day-joint`，現有的 `scripts/demo-day`、demo_prep_003／004、`ota_demo_001/native_a2` 都不改。既有的授權、STOP、續期、CRC、SHA 檢查全部保留，tdm 排程也保留供比較。使用者的四個決定：

1. 沒有新 JPEG 時，改發 frame101 SENSE。這種 burst 標為備援，不計入 joint 統計，報告列出占比。
2. 有缺窗但 w1 在，照樣解碼。
3. 一個 JOINT 算 1 SENSE＋1 COMM＋64 grids。
4. 這一期只接受 `ota-offline`。上板授權文字先寫成草稿 [BOARD_AUTH_DRAFT.md](../results/joint_v1_impl_20261223_001/BOARD_AUTH_DRAFT.md)，內容如實寫「同一個 TB 在一個 burst 內重播 64 次」與每段 grids 上限。上板入口等使用者看過結果才開。

另外，RD 圖的距離軸以該 burst 的直達路徑為 0，標「相對直達路徑，cΔτ/2，每格 2.87 m，未做絕對校準」，對齊用整數格；這一項只改顯示與紀錄。

開入口前還有一件事要決定：RF_AUTH 要不要記錄 joint，並由 native 核對兩者一致。這屬於授權流程的修改，本期沒做。結果見 [joint_v1_impl_20261223_001](../results/joint_v1_impl_20261223_001/REPORT.md)。

## 2026-12-23 晚間　RF_AUTH 記錄 joint，開放 conducted 與 OTA 上板入口（使用者核准）

- **授權紀錄：**`--schedule joint` 的 RF_AUTH 記錄 `P3_JOINT_V1`（1 TB、64 次重播），native 核對授權與 config 一致。使用者表示這視為修正授權紀錄，不另加其他檢查。
- **入口：**`scripts/demo-day-joint` 開放 `--mode conducted` 與 `--mode ota`，支援 `--schedule joint|tdm`。
  - joint 的授權文字用 [BOARD_AUTH_DRAFT.md](../results/joint_v1_impl_20261223_001/BOARD_AUTH_DRAFT.md) §2。
  - tdm 沿用原文字。
- **每次上板仍需使用者當場授權：**問題在終端逐題回答，續期每次重問。
- **分段分析定義上板前固定，之後不改：**
  - 同一場 0–100 s 無人、100–200 s 走動、200–300 s 無人，轉換前後各排除 5 s。
  - 沿用 original 方法、直達 tap、±31 與 ±62 Hz 功率和、burst bootstrap 95% CI；備援 burst 不計入。
  - 定義寫在 [segment_rd.py](../results/joint_v1_board_entry_20261223_001/scripts/segment_rd.py)（SHA `985f01c2…`），要改就另開新檔。
- **更正上一期數字：**影像更新率依平均間隔約 +7%，RD 頻率約 +9%。

結果見 [joint_v1_board_entry_20261223_001](../results/joint_v1_board_entry_20261223_001/REPORT.md)。

## 2026-12-24　10 dB 衰減器劣化，開機門檻暫用 weak-atten（使用者決定，臨時措施）

- **觀察：**10 dB 衰減器今天比以往多約 4～5 dB 損耗（RMS 約 300，以往約 511～585）。12/24 BOOT02、03、05 依 standard 判定 FAIL（SNR 中位數 21.7～22.4 dB，其中兩場 EVM 最大 10.4～10.7%）。
- **決定：**門檻放寬由使用者決定，屬臨時措施。`scripts/demo-day-joint --gate-profile weak-atten`：SNR 中位數 ≥ 20 dB、每窗 EVM ≤ 14%，相位 ±20° 與其他檢查不變。
- **預設不變：**預設仍是 standard（SNR 中位數 ≥ 23 dB、每窗 EVM ≤ 10%），判定與改動前一致。
- **統計分開：**weak-atten 的結果不併入 standard 的開機統計；BOOT_GATE.json 記 `gate_statistics`。舊收據不改，舊的 FAIL 維持 FAIL。
- **換到正常衰減器後回到 standard。**

實作、回算與 loopback 見 [gate_profile_weak_atten_20261224_001](../results/gate_profile_weak_atten_20261224_001/REPORT.md)。

## 2026-12-24　Serve 檢查只管我們自己的 8443（使用者決定）

- **原因：**12/24 BOOT10 第 3 場在 RF 前停止，BOOT11 收尾記為 RESTORE_CONFLICT。兩次都是同主機的其他使用者改了 443 的路徑，我們的 8443 沒有變。
- **決定：**只在 `scripts/demo-day-joint` 這層改，demo-day 本體與 serve_check.py 不改。
  - 只檢查、只清理我們自己的 8443；
  - 其他埠或路徑有變動時只記錄（phone_serve/OTHER_CHANGES_*.json，主機名稱遮蔽），不停場、不擋收尾。
- **不變：**
  - 8443 開場前被占用仍是 8443_OCCUPIED；
  - 8443 與本場設定不符仍停場或記為 RESTORE_CONFLICT，而且不去動它；
  - 移除仍是 `tailscale serve --bg --https=8443 <backend> off`，絕不使用 serve reset。

實作與 ota-offline 測試見 [serve_scope_20261224_001](../results/serve_scope_20261224_001/REPORT.md)。

## 2026-12-25　joint 備案版 --tuned（demo_prep_007；使用者決定）

- **目的：**做一個 joint demo 備案版，老師想看現場 demo 時用。本則取代先前「重解不接進 demo、native 不改」；使用者同意修改 native 主機程式的寫檔方式。
- **切換：**`scripts/demo-day-joint --tuned` 才用 results/demo_prep_007；預設仍是 12/24 的版本（demo_prep_005，或加 --deferred-sync 時的 demo_prep_006）。003–006、現有 native、demo-day 都不修改。
- **不變：**CRC、SHA、RF 上限、授權問題、停場規則。
- **第 1 項：w1 CRC 失敗時換時窗重解。**
  - 只在 w1 CRC 失敗時觸發。依 DM-RS 估計的 SNR 選同一 burst 的其他時窗，最多再解 3 次，第一次通過就停。
  - 選窗只讀收到的格點與公開 DM-RS，不讀資料內容或正確答案。規則與 joint_redecode_20261224_001 的離線驗證相同；12/24 的 41 次失敗，live 選窗挑出的窗與離線完全相同（單元測試）。
  - 事件與 JOINT_SUMMARY.json 分開記 crc_w1（只用 w1）與 crc（含重解），並記錄採用第幾窗。
  - 連續失敗停場以重解後的最終結果計算，門檻 5 次不變。
- **第 2 項：感測顯示（demo_prep_007/sensing7.py、viewer7.py、tuned.js）。**
  - 原本的 RD 圖保留不動。另加「去除靜止背景」的 RD：每個 burst 先扣掉 64 窗的慢時間平均，再做與 segment_rd.py 相同的轉換。色階固定在 −80～−45 dB（相對直達 tap），不逐張正規化。
  - 「移動強度」曲線就是 segment_rd.py 的 q_b，以 dB 顯示（SHA 釘選 985f01c2…）。存檔驗證：boot11 joint 129／129 與 per_burst.tsv 逐位元相同。
  - 額外雜訊的標記方式：
    - 逐窗殘差 mean|y−ĥx|² 與「前面最多 30 個未標記 burst 的中位數」比較（只用過去的資料）。
    - 任一窗超過 4 倍就標 EXTRA_NOISE，曲線上畫成空心橘點，不連線。
    - 不完整的 burst（segment_rd 不收）畫灰色刻度。
  - 畫面只顯示數值，不寫「偵測到人」，也不標絕對距離或絕對速度。
  - 存檔驗證（joint_tuned_20261225_001/sensing_eval；離線，不是實板）。走動段減靜止段，取乾淨 burst 的中位數：
    - boot7 +4.1 dB，boot9 +2.0 dB，boot11 +3.7 dB；boot10 −0.5 dB，看不出差別。
    - 走動 burst 高於靜止段 p90 的比例：boot7 36%、boot9 31%、boot10 20%、boot11 60%。乾淨的靜止段本身約 10%。
  - 雜訊會讓曲線誤升：
    - boot10、boot11 靜止段中被標記的 burst，比乾淨的高 +5.2／+3.4 dB；boot7、boot9 沒有升高。
    - 所以被標記的點必須和乾淨的點分開畫。
    - 標記數：boot10 69／218、boot11 47／159、boot9 41／173、boot7 9／182。
  - 去除背景後的 RD 圖，每場都有一條固定在 Doppler +27 格的水平線，是固定干擾的痕跡，不是目標。
  - 速度：離線計算中位數 70–76 ms。loopback live（未設 OPENBLAS_NUM_THREADS）中位數 131 ms，44／44 個 burst 都產生 motion 檔。
- **第 3 項：native 延後寫檔（demo_prep_007/native_tuned；build_native_tuned.py，完整 diff 在 native_tuned/native_tuned.patch）。**
  - native_joint2 原始碼加上 native config 的 `durability.mode`。
    - 未設定或設為 STRICT 時，每一次 fsync 都與 native_joint2 相同。
    - 其他值一律拒絕（DURABILITY_MODE），此時還沒碰板卡。
    - `--tuned` 預設用 SESSION_END。007 加 `--native-durability STRICT` 可退回嚴格寫入。
  - SESSION_END 只延後 SENSE／JOINT burst 的三個資料檔：
    - raw/iq.bin 與 raw/ 目錄；
    - WINDOWS.json 與 Burst 目錄；
    - Grid.index.json 與 Burst 目錄。
  - 這三個檔案的內容、檔名、O_EXCL 建立方式與寫入順序都不變，只是不做 fsync。場次結束時，由既有的 syncfs 一次寫入；syncfs 失敗就是 FAULT SESSION_END_SYNC_FAILED。
  - 保留即時 fsync 的項目：
    - RF_RESERVATIONS.tsv（TX 前記帳）；
    - BURST.json（tmp、rename、目錄）；
    - USAGE；
    - AUTHORIZATION_CLAIM.json、RF_AUTH.json.consumed、續期的 accepted_N；
    - WINDOW_FAULT.json、Grid_N.json、PREPARE_AND_PRIMING.json、建立目錄；
    - TDM COMM burst 的 WINDOWS.json 與 COMM 群組（sync_unpublished_capture）；
    - P3_SESSION_RECEIPT.json。
    - Python 端 STOP／END／lease／授權沿用 006 的即時 fsync。
  - P3_SESSION_RECEIPT.json 多一個 durability 區塊（模式、延後次數）。DURABILITY.json 多一個 native 區塊（模式、延後次數，以及 native_sync.tsv 記錄的即時 fsync 依檔案分類的次數）。
  - RF 行為、計數、時序控制都沒有改。編譯指令與 native_joint2 相同，只換目錄；編譯 log 只差在行號；重編兩次 binary 都是 c828f69a。
  - loopback 結果（shim，不是實板）：
    - joint SESSION_END：每個 burst 即時 4 次、延後 6 次，syncfs PASS。
    - joint STRICT：每個 burst 10 次，與 native_joint2 相同。
    - tdm SESSION_END：COMM 的 WINDOWS.json 仍是即時 fsync。
  - 12/24 boot11 joint（實板）這 6 次 fsync 每個 burst 合計約 0.49 s；實際能省多少要上板才知道。
- **第 4 項：處理時間（demo_prep_007/demo.py、joint7.py；量測在 joint_tuned_20261225_001/rd_slowdown）。**
  - 變慢的原因：
    - V3 由 demo-day／demo-day-joint 啟動，環境變數照原樣傳下去，沒有設 OPENBLAS_NUM_THREADS。
    - 因此 numpy 使用 20 執行緒的 OpenBLAS。RD compute() 的時間大多花在 symbol_quality 的 256 次複數 norm。
    - 歷來的 loopback 與 benchmark 腳本都有設 OPENBLAS_NUM_THREADS=1，所以一直沒看到這個問題。
  - 同一批 18 個 12/24 存檔 burst、同一時段交替量測（主機 load average 8–10），compute() 中位數：
    - 預設：532 ms（53–1051）；
    - 單執行緒：56 ms（48–65）。
  - 12/24 實板：
    - 延後寫入的 boot10／11 四場：rd 中位數 380–505 ms，主機 CPU 忙碌 37–46%。
    - 嚴格寫入的 boot6–9：rd 105–216 ms，CPU 忙碌 14–15%。
    - 兩組差這麼多的機制未證實。今天主機負載高，嚴格寫入的 005 在 loopback 也有 694 ms；可見嚴格寫入一樣會受影響，只是負載不同而已。
  - 修正：
    - 007 demo.py 在 import numpy 之前設 OPENBLAS_NUM_THREADS=1，只影響 007 這個程序。
    - RD 陣列逐位元相同（第 5 項）；metadata 只有 windows[].evm_pct 差 ≤3e-15（相對）。
  - JOINT burst 的處理：
    - RD 與 sensing7 在單一 worker 執行緒上計算，同時主執行緒做解碼（含重解）。兩邊都完成後，才在同一個 event 發布。
    - 任一邊失敗時，會等另一邊停下再拋出錯誤。計時標籤沿用呼叫端的。
    - `--serial-products` 可退回 005 的順序。
- **第 5 項：驗證（joint_tuned_20261225_001/REPORT.md；離線與 loopback，不是實板）。**
  - 正確性：
    - 12/24 joint 存檔 678 個 burst，RD 陣列與 live 逐位元相同；解碼器 w1 輸入相同，也與 live 的 w1_cache 相同。
    - 沒有在 MATLAB 上重解存檔 burst，因為會寫入原 session 的 w1_cache。
  - 故障測試六種情境都符合預期，demo-day-joint ota-offline 也通過。
  - 速度：005 與 007 交替跑，joint 與 tdm 各 2 場；006 各 1 場當參考。
    - 007 的影像間隔約 1.1 s，已碰到 producer 的 1.0 s 上限；005 是 2.0–2.2 s。
    - 007 的 encode p95 比 006 高，原因未查。
  - demo-day-joint 的 TUNED_TEXT 與 docstring 已改為完整列出四項改動，預設行為不變。
- **12/25 dashboard 版面（demo_prep_007；只改前端顯示，joint_tuned_20261225_001/REPORT.md 第 10 節）。**
  - 版面：
    - 1920×1080 第一屏不捲動：一行狀態，下面是接收影像與原有 RD；
    - 第二排是移動強度（dB）與 Doppler 瀑布圖，第三排是星座；
    - 去除背景 RD、q_b 定義與細節列移入預設收起的「診斷」。
  - 狀態行的 RD burst 取 RD panel 實際畫的 burst（/api/ota rd.burst），不取事件的 rd_source，因為最新 burst 不完整時 panel 會沿用上一個完整的 burst。TDM 分開顯示兩個 burst 編號。
  - 新圖的 canvas 像素等於顯示尺寸 × DPR，字級 14 px。
  - 新舊前端交替 loopback（各 4 場、開著瀏覽器）：影像間隔沒有變慢。
  - 計算、CRC、SHA、RF、授權、停場都沒改。
- **12/25 更正：**去除背景 RD 的 Doppler +27 格水平線 = 27 × 31.024 ≈ 837.6 Hz，就是 12/10 已記錄的固定單邊 spur（ota_fan_20261210_001），不是 Wi-Fi 干擾。上面第 2 項與 REPORT 第 8 節的原句保留，以 REPORT 第 9 節為準。

## 2026-12-28／29　demo 影像來源改為接在 Host 的 USB webcam（指導教授要求；使用者指示）

- **入口**：`scripts/demo-day-joint --tuned --webcam /dev/videoN`，joint、tdm、`--sequence` 都能用。沒加時行為不變。
  - 不啟動手機頁面、配對、QR 與 Tailscale Serve 8443，也不檢查它們。`camera_source=USB_WEBCAM`。
  - 實作在 demo_prep_007（webcam.py、webcam.js、webcam_probe.py；demo.py 與 viewer7.py 只在 `--webcam` 時改變行為）。
  - PL、韌體、解碼、感測、CRC／SHA、RF 授權與停場邏輯都沒改。
- **擷取**：本機沒有 ffmpeg 與 OpenCV，用已安裝的 GStreamer（gst-launch-1.0）加 Pillow，沒有安裝套件。
  - 裁切、縮放、大小上限與手機相同（160×90、一個 TB）；只送最新一張，週期為 `--upload-period`。
- **擷取時間**：JPEG 最後一個 byte 從 GStreamer 管線讀出時的主機 CLOCK_MONOTONIC，與 dashboard 的 onload 時間同一個時鐘。不含曝光、USB 與 GStreamer 處理。
- **webcam 中斷**：既有規則照舊（joint 送 frame101 SENSE）；接回後自動恢復。在 loopback 中驗證過（joint 0.92 s 發布、tdm 0.73 s）。
- **STOP_ALL**：12/28 14:09 重開機後，11/18 舊開機的 `state/runtime/STOP_ALL.json` 讓 decoder 一啟動就停。
  - 使用者決定以 `mv -n` 改名另存為 `STOP_ALL.json.stale_boot_03274987`，內容不變。
  - demo-day-joint 開場前（任何授權問題之前）檢查它的 boot_id：與目前開機不同就停下、說明原因並印出改名指令，不自動改名。check_stop 與停場邏輯都沒改。
- **MTU**：重開機後 enp2s0 回到 1500，由使用者以 sudo 改回 9000。runbook DEMO_DAY_A2_OTA.md 追加第 7 節「主機重開機後」（MTU、STOP_ALL、開板前先跑 60 秒 loopback）。
- **MATLAB 崩潰**：12/28 encoder 啟動時崩潰 1 次（`malloc(): unaligned tcache chunk detected`）。依使用者指示只回報，不改啟動方式。
- 結果見 results/webcam_20261228_001/REPORT.md（OFFLINE_SHIM loopback，不是實板；真 webcam 尚未測試）。

## 2026-12-29　`--tuned --webcam` 的 joint 先等新影像，逾時才送備援 SENSE（使用者指示）

- **問題**：wc3_J60（upload 1.0 s）有 29 個 JOINT、31 個備援 SENSE。沒有新 JPEG 時 joint 會立刻送 frame101 SENSE，所以 joint 變得像 TDM；SENSE 配額在 elapsed 38.9 s 就用完（最後一個 burst 在 33.0 s，場次長 60 s）。
- **決定**：只在 `--webcam` 加 `--schedule joint` 時生效。joint 沒有新 JPEG 就先等，新圖一到就送 JOINT。等超過上限才照既有規則送一個備援 SENSE，之後重新計時。
  - 等待中每 5 ms 回到主迴圈，所以 STOP、Ctrl-C、到期與 FAULT 照舊可以立即反應。
  - 上限選項為 `--joint-image-wait`：預設 1.5 s，範圍 0–5，0 等於原本的立即備援。上限寫進 TDM_CONFIG 的 `joint.image_wait_s`，每次等待的長度與結束原因寫進收據的 `joint_image_wait`。
  - 不變的部分：沒加 `--webcam` 時、TDM、PL、韌體、native、解碼、感測、CRC／SHA、RF 授權額度與停場規則。
- **逾時檢查**：burst 之間多等最多 1.5 s，不會觸發任何逾時。依據：
  - native run_tdm 等 JOB 的迴圈沒有逾時，只看 STOP／END／deadline；await_job 與 await_credit 的逾時只在非 TDM 分支。
  - 每個 burst 的 guard 與 replay 計時從 job 被接受後才開始。
  - lease 在等待中照常續期。
  - 12/21–24 的 17 場有 burst 的實板 session 中，burst 間最長閒置 0.94–6.79 s，沒有任何一場因逾時結束。
  - 詳見 webcam REPORT 第 12.3 節與 analysis/BOARD_IDLE_GAPS.json。
- **loopback 結果**（測試圖樣，OFFLINE_SHIM，不是實板）：
  - joint 120 s：116 個 JOINT、0 個備援，配額 116/120，最後一個 burst 在 119.5 s。
  - 拔除 20 s 再接回：11 個備援，全部在中斷期間；兩個備援的開始時間相隔約 1.8 s（1.5 s 等待加上 burst 本身）。接回後 1.06 s 發布影像、1.17 s 顯示。
  - tdm 60 s：與 wc3 相同。
- 結果見 results/webcam_20261228_001/REPORT.md 第 12 節；上板指令已改為加上 `--joint-image-wait 1.5`。實板與真 webcam 仍是 UNKNOWN。
