# V3 連續 SISO ISAC demo

V3 從 V2.3 native `93ebb083…` 建置 Host。新的 native SHA-256 為 `103d0ded8e2b4ce5d20a07f13f35dc0d6da8174ec9ef8042c3ea1e7d36c23477`。一次啟動 camera HTTP、dashboard、MATLAB 和 native。在同一個 RFDC／PL 初始化週期內，SENSE 上傳固定 frame101 並 replay 16 或 64 次，COMM 上傳相機 TB 並 replay 2 次。沒有相機時只排 SENSE。現場入口見 [RUNBOOK.md](RUNBOOK.md)，建置與離線驗收身分見 [REVIEW.json](REVIEW.json)。

## 缺 IQ 的判定

每次 TX 先留下 reservation。native 核對 DONE32 的增量、drain 終態和實收完整 IQ，再關 RX，讀出這個 burst 其餘的 stamp，確認 lost、seq、tick、下一個 slot 與 FIFO 空。每份完整 IQ 都有 offset、長度與 SHA。每個有效 stamp 的 seq、64-bit tick、role 和 burst 留在 `WINDOWS.json`。以首個實際 stamp 作參考，容許相鄰 PSS 候選造成的 ±32 tick 差，兩端各有偏移時相對誤差可達 64 ticks。合法 slot 必須單調，且位於這次有限 aperture 內。[Native 修改](native.patch) · [FIFO 讀取與窗身分](window_census.inc)

| 觀察 | 處理與理由 |
|---|---|
| DONE32 增 N，sent = 完整 raw，raw < stamp ≤ N，timeout 合理，lost=0 | **DEGRADED，繼續**。因為 IQ 封包沒有窗序號，內部缺一份時，無法從兩條有序串流唯一指出哪個 seq 缺 IQ。保留全部候選 stamp 和 IQ SHA，每一列 IQ 標成 UNASSIGNED。該 SENSE 略過 RD；該 COMM 保留上張完整 JPEG。下一個 burst 從已核空的 FIFO 開始。 |
| 0 < raw = stamp < N，序號、取樣槽距、TX 終態正常 | **DEGRADED，繼續**。沿用既有 RD 的 slot mask，至少兩份可用樣本才試算。少送的 COMM 不交付新 JPEG。 |
| stamp > N、兩個 burst 之間出現窗、額外資料封包 | **停場**。這些觀測超出本次預留，無法歸屬到同一個 TX。已觀察到的超額 stamp 留在故障收據。 |
| lost > 0、序號跳號／重複、tick 倒退或超出 aperture、raw 找不到對應 stamp | **停場**。已無法驗明窗身分或 slow-time。 |
| drain 回覆缺失、sent 與實收不符、datagram 殘缺、NIC drop／overflow 改變 | **停場**。無法證明缺的是板端 IQ，也無法確認已收到的 grid 完整。整個 burst 同時零 IQ、零窗也停場。 |
| native fault、DONE32 或 P3_STATUS 不符、清理失敗 | **停場**。TX 交易或終態不能驗明，同一筆不重送。 |
| 來源或產品 SHA 錯、slot／ACK 身分錯、通訊 CRC 失敗 | **停場**。無法交付可追溯且內容正確的 JPEG／RD。留下已取得的證據。 |
| 磁碟預留不足、寫入／同步錯誤 | **停場**。後續證據沒有足夠容量或持久化保證。已產生的收據及授權繼續保留。 |

原始 IQ 不含 in-band seq，完整且數量吻合的 burst 仍標為 `ORDERED_CANDIDATE`。若某一個錯窗取代另一個窗且所有可見身分與計數均相同，現有介面無法辨識。localhost emulator 的獨立窗身分僅在驗收時用來驗算正式配對。

## 授權與操作者

初段預設 300 秒，上限 900 秒。續期每段至多 300 秒。每個授權秒配置一個 SENSE、一個 COMM 的計數額度，兩者共用總 grid 上限。舊段將到期的 60 秒內，終端和 dashboard 顯示提醒。唯有終端回答 `yes` 才產生綁定 run、設定 SHA、前一張收據 SHA、原 deadline 與新 deadline 的續期紀錄。native 獨立核對、寫下 accepted 後才增加額度。拒絕及未回答都沿用原期限。使用原有的 K1、當次 boot_gate、原 RF 確認、claim、板鎖和每筆預留。[授權入口](../../scripts/p3-session) · [終端與收據](lease.py) · [native 期限](lease.inc)

累計授權時間、操作者確認時間與已預留 grids 均可回查。每 grid 計 123,776／245,760,000 秒，乘已預留 grids 得到名義 RF 播放時間。localhost 的實體 RF 次數為零。Dashboard STOP 只會建立 `STOP_REQUEST.json`，Ctrl-C 走同一收尾入口。native 自行執行 RX disable 與 replay=0 讀回，即使 Python 不再派工也會在舊期限收尾。[瀏覽器驗證](browser_release/VERIFIED.json) · [native 獨立測試](native_lease_tests/VERIFIED.json)

## 相機、滾動保存與量測

沿用既有 `POST /api/camera`、驗證欄位、ready、producer 與兩個 pending frame 的規則。編碼器在 SENSE 期間可準備下一張 JPEG。單一 MATLAB encoder 在兩個 request／release slot 間輪替。每個 frame 有獨立 generation 與不可混用的 config、SHA、ACK；已交付才可重用 slot。空閒時等待下一個 request，120 秒只適用於已派工的工作。decoder 沿用原 rolling slots、CRC 與 SHA 驗證。相機的輸入格式與連線位置詳見 [現場流程](RUNBOOK.md)。[Encoder](encoder.py) · [MATLAB worker](ring_worker.m)

完整保留最近 K 個 SENSE aperture 及 K 個相機 frame，各自獨立計數。預設 K=8。相機斷線期間保留最後可顯示的 JPEG 和有效 RD。舊 payload 在永久摘要和 SHA 成功寫盤後才退休，所有 `WINDOWS.json`、索引、授權、reservation、event 都保留；decoder proof 內的 JSON 也展開保留。N=16 的單份 SENSE 原始 IQ 就有 **1,559,040 B**，COMM 兩窗另有 **194,880 B**，尚有 decoder proof、RD 和 JPEG。配置空間時應按這些實際檔案大小計算。開機目錄 UART／pcap 的本場新增位元組可一併計費。現場 logger 的啟停由操作者掌控。[保存邏輯](storage.py) · [磁碟與授權界線測試](POLICY_TEST.json)

逐輪 SENSE、COMM、encoder、decoder、RD、發布與同步 span 保存在 HOST_TIMES／native_sync；`CYCLE_TIMING.json` 彙整各輪。暖態沿用 V2.3 audit 的第 2→3 次 COMM 起算，另列實際成功 JPEG 的間隔。相機刻意中斷的 130 秒包含在跨中斷的發表間隔。下方數值只涵蓋 CPU／磁碟共享的 localhost 驗收負載。[逐輪計時工具](audit_v3.py)

## 離線驗收結果

| 驗收 | 實際結果 |
|---|---|
| 長場 | 從第一個產品到最後一個產品 **610.360 秒**，同一個 native 初始化 1 次。預留 135 個 SENSE、84 次 COMM、2328 grids。發布 83 張完整 CRC／SHA JPEG、133 張 RD。到期限正常收尾，RX 已關閉。 |
| 三次缺 IQ | SENSE burst 1（shim 注入 seq 8）、COMM burst 2（shim 注入 seq 17）、SENSE burst 7（shim 注入 seq 62）。**3/3 DEGRADED** 後都有後續 COMPLETE。永久保存 burst、候選 seq、tick 與 raw SHA。獨立 shim 逐窗核對了 2,294 筆可配對 IQ 的 seq、tick、SHA。另測兩窗缺 IQ，16 stamp／14 raw 後仍有 2 張完整 JPEG。 |
| 授權 | 初段 315 秒，提前 59.66 秒收到 yes，續 300 秒，累計 615 秒。再次提示後拒絕。另測完全未答，以及停在單次派工後由 native 自行到期。 |
| 相機閒置與 slot | 相機暫停 130.100 秒，期間完成 50 個 SENSE，恢復輸入後繼續 COMM。兩個 encoder slot 成功釋放 85 個 generation。 |
| 滾動與磁碟 | K=3，核對 6 個完整保留 burst、213 個已摘要 burst、907 份已退休 payload。獨立 32 MiB 上限場在實際 12.86 MiB 收尾，留下授權及終態。 |
| 操作與故障 | 11/11 獨立短場達預期終態。Chrome 確實顯示續期提示，點 STOP 只新增該場 STOP_REQUEST.json。續期 SHA 鏈不符時 native 也拒絕新增用量。 |

暖態相鄰 COMM 為 **n=82，平均 7.171 秒，線性 p95 8.060 秒**，最大 133.942 秒，82 段超過 2 秒。僅取相機持續有圖、其間 SENSE／COMM 都 COMPLETE 的相鄰成功 JPEG，為 **n=79，平均 5.547 秒，線性 p95 8.003 秒**。這些數字包含測試主機同時執行其他 localhost 驗收的競爭。每一輪的原始 span、同一計時邊界的 V2.3 audit 對算和分母可由下方收據重算。[逐輪統計](soak_release/CYCLE_TIMING.json) · [長場驗收](soak_release/VERIFIED.json) · [留存核對](soak_release/RETENTION_VERIFY.json) · [短場矩陣](cases_release/RESULTS.json)

長場涵蓋最終 native、收包、兩個 MATLAB worker、缺 IQ 分流及續期。正常實機入口的初始問卷做了記憶體測試，額外 UART／pcap 增量計費與單指令檔案 producer 分別另做離線測試。P3PDUA 的 V3 實機更新率和實體少送情況仍待當場量測。
