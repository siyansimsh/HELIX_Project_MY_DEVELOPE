# HELIX conducted demo V2

第二版在同一個 native session 內交替傳送 frame101 與相機 TB，全場只作一次 RF 授權及一次 RFDC/PL 初始化。localhost 完整交付 **30 張不同 JPEG、30 張 RD**，30/30 通訊 CRC 與重組 JPEG SHA 相符，540 個接收窗逐一核對獨立 shim 的 seq、tick 與 raw SHA。1 TB + 1×16 感測的暖態週期為 **1.007 秒**，顯示約 **0.99 fps、0.99 RD Hz**。首次 JPEG 在啟動後 14.75 秒發布。這是能逐張在線更新的低幀率 demo。流暢視訊及混合排程的實板速率仍待驗證。[完整 session 驗收](mixed30_final/VERIFIED.json) · [計時收據](TIMING.json)

## 與第一版的差異

| 項目 | V1 已審基準 | V2 |
|---|---|---|
| RF 授權 | 每個 sensing／comm 段各問一次 | 一次七項確認、一次消耗。授權明列 sensing 次數、通訊 TB、RF grids、秒數和固定接線。Native 每次上傳前核對剩餘額度 |
| Native 交易 | 一個子段一個程序，各自設定與讀回 | 一個程序和控制 socket，按 job 上傳 97,440 B。切換 16／64 與 2 時，先核對舊 request／echo 與累積 DONE32，再確認新設定。每個 burst 保留原有完整 drain、stamp 和 guard |
| 排程與相機 | 最多 12 個 camera jobs，全場共用 12 TB，結尾再送一個感測 burst | 每個相機機會前安排指定數量的感測 burst，結束時按實際排程計費。支援較長且有界的 warm encoder、既有 rolling decoder、部分接收保留上一張 |
| 證據與觀看 | 隔離的子段收據，V1 網頁 | 每個 BURST 綁定本場 config 與 TX job，w1 綁定 encoded job／chunk，新增 LATEST 的實際發布時間。V1 網頁、相機、RF、RD、極性產品沿用，畫面只新增四項授權用量 |
| 退路 | `9e305f477`，Host `36e03ef1…` | 新 build `c2ed4d66…` 在獨立目錄。第一版的結果、程式入口、已編譯 Host 與原有參數保留。舊入口也完成一次新的 localhost JPEG 回歸 |

V1 先前唯一完整暖態對照週期為 2.56 秒，約 0.39 fps。V2 的 1.007 秒取自 28 個暖態發布間隔。兩組主機負載與樣本數不同。[V1 報告](../demo_prep_001/REPORT.md) · [V1 退路回歸](v1_fallback/TDM_RECEIPT.json) · [兩版差異的程式入口](demo.py)

## 同一 session 能換 grid 的依據

- TX buffer 只在最後一字且 TLAST 成立時鎖存 `copies_rf`。尚有 replay 時旋轉同一框，最後 TLAST 後清除 `frame_committed`、收集長度及讀計數，重新接受輸入。板端 `drain(count)` 在每個命令返回終態後放回 idle，沒有鎖定前一份 waveform 的身分。Host 的 `triggerTX(bytes) → drain N → READY → upload_prepared_grid(data, bytes)` 每次接收呼叫者本次給的資料。[TX RTL，第 94–119 行](../../src/rtl/p3plus/tx_buffer_top.v#L94) · [韌體命令，第 50 行](../../firmware/p3pd/drain.c#L50) · [Host streamer](../../src/helix_isac/capture/p3/drain_streamer.inc)
- 12/02 的 P3P N=0 S2 實板收據是一個初始化、30 份完整 RX，30 個 Grid 收據中三個不同 TX SHA 各出現 10 次。BOOT02 的 live RD 另證實同 session 可多次有限 replay。V2 指定的 N=16／2 和 N=64／2 交替有本次 native＋localhost 的逐筆證據，實機仍待短場驗收。[P3P S2](../p3_lab_20261202_P3P_001/S2/p3_run/P3_SESSION_RECEIPT.json) · [BOOT02 RD](../p3pd_agc_ab_tM7BP9k0/RDGUI_20261203_224908/p3_run/P3_SESSION_RECEIPT.json)
- Native 依前次 DONE32、commit/release 低位及 replay echo 取基線，每次 commit 一張並等待累積 DONE32 增量符合本次 N。逐窗驗證 byte 數、FIFO seq／tick 順序、lost、pop 前 seq 穩定、終態無多餘窗。通訊另在上傳前比對 encoder 收據與 chunk waveform SHA，解碼時重驗本場 BURST、job、兩個窗及 w1 SHA。實板 raw 無內嵌 seq，配對證據仍是有序對應。[Native 排程](../../src/helix_isac/capture/p3/tdm_session.hpp) · [burst](../../src/helix_isac/capture/p3/burst.hpp) · [解碼綁定](../../src/helix_isac/capture/p3/tdm_grid.py)

## 整場授權及界線

沿用卡片 K1 O_DIRECT 12/12、獨占、UART、pcap、UDP 埠、現場可 STOP，以及有限 replay 確認。最後一題逐項列出四個數字與 conducted／10 dB／無天線／無放大器。當次 PASS boot_gate、映像、session ID、run ID、K1、Host preflight、獨占鎖及單次消耗仍有效。V2 的授權 schema 與 V1 分立。每個通訊 TB 計一次、播兩個 RF grids。一個感測 burst 計一次、播 16 或 64 個。預約在 trigger 前扣額。PARTIAL、漏窗或事後 fault 不會歸還額度。[授權程式](../../scripts/p3-session#L41) · [Native 授權與 STOP](../../src/helix_isac/capture/p3/p3_session_main.cpp)

總 grid 用完或兩個角色額度均用完時立即結束。如果下一個 job 會超過單項上限，整場在該 job 的 trigger 之前停止。秒數從當次同意及 Host 預檢後、native 開始前起算，包含 RFDC 初始化。使用單調時鐘，arm 與 upload 均檢查剩餘時間，並預留本次 N 的計算 airtime。操作者 STOP、Ctrl-C 或到期後，Host 停止新上傳並做 RX 關閉及 replay=0 讀回。已 commit 的 finite replay 由 PL 播至 N，Host 無逐樣本中途撤銷能力。已收資料處理與程序退出可以晚於 RF 截止。用量中的 grids 表示已預約 RF 次數，實收以各 burst 的 drain 另計。[八種停止測試與七個否決案例](bounds_final/VERIFIED.json) · [整個控制器 Ctrl-C](operator_final/VERIFIED.json)

## 12 個 TB 的來源與持續串流

既有 V1 排程把 cycles 限在 12，Python runtime encoder 同時限制 `max_frames`、`max_tbs` 各為 1–12，MATLAB worker 限定預列 job 數及累積 TB 數。故一張多 TB JPEG 會比 12 張影格更早耗盡。97,440 B 是傳到 PL 的 IQ grid 長度。此 profile 每 grid 承載一個 2,688 B TB，JPEG 淨載荷最多 2,544 B。檔名 `JOB_%03d` 的 3 是最小欄寬。現行 rolling decoder 的兩個 slot 會回收，逐次遞增的 job id、encoded job／chunk 和 raw SHA 負責身分對應。[V1 排程](../demo_prep_001/tdm.py) · [Python encoder](../../src/helix_isac/communication/encoder_session.py) · [MATLAB worker](../../src/helix_isac/communication/matlab/helix_realtime_encode_worker.m) · [rolling decoder](../../src/helix_isac/communication/rolling_decoder.py)

V2 只在本模式擴大有限 encoder pool。每場最多 256 個相機機會，通訊 TB 額度可設至 1,024，RF 仍受當次較低的授權限制。新鮮目錄和單調 frame id 防止覆蓋或錯配。現有相機 ingress 的兩格 pending queue、256 張已接收影像／64 MiB spool 上限仍適用。相機推送過快會先丟未送的舊畫面，256 包含這些已接收影格。MATLAB encoder 等待下一筆 admission 的既有逾時為 120 秒，長時間沒有相機輸入也須納入長場設計。更長時間持續串流需將 encoder 的預列清單改為可退休的重用 slots，訂定 raw 與 JPEG 的保留期限，控制生產／消費背壓，測試跨代 frame／chunk／SHA 及中斷復原。超過本場授權時必須結束，由操作者另行授權新場。[相機 ingress](../../src/helix_isac/communication/camera.py) · [30 個不同相機 TX SHA 的驗收](mixed30_final/VERIFIED.json)

## 速率與瓶頸

暖態以第二張完整 JPEG 的 LATEST 已發布時刻至最後一張為界，使用 CLOCK_MONOTONIC。下表各有 28、8、8 個完整間隔。實板估算以 BOOT03／04 的 `BEFORE_BURST → P3P_BURST_COMPLETE` 時間取代同邊界 shim 區間，其餘 Host 工作沿用這次量測。BOOT03、04 的 N=16 分別為 80.76、79.86 ms，BOOT03 N=64 為 274.71 ms。缺少兩次開機的 N=2 實測，以 BOOT03 的 16／64 斜率向下外推通訊段，分別估 24.19、23.30 ms。BOOT04 沒有 S5 N=64 收據。這些估值以完整接收、1 TB JPEG、相機已有新畫面為前提。[原始區間、來源與計算法](TIMING.json)

| 每張 1 TB JPEG 的感測配置 | shim 暖態週期／P95 | shim 相機 fps／RD Hz | 按實板子段推估 fps／RD Hz | 含暖機與收尾的整場 fps／RD Hz |
|---|---:|---:|---:|---:|
| 1 × 16 | 1.007／1.189 s | 0.993／0.993 | BOOT03 0.981／0.981，BOOT04 0.982／0.982 | 0.563／0.563（30 張，53.29 s） |
| 2 × 16 | 1.273／1.475 s | 0.786／1.571 | BOOT03 0.769／1.537，BOOT04 0.770／1.541 | 0.304／0.608（10 張，32.88 s） |
| 1 × 64 | 1.433／1.588 s | 0.698／0.698 | BOOT03 0.703／0.703 | 0.298／0.298（10 張，33.54 s） |

在 1×16 排程中，暖態中位每張相機編碼及來源驗證 184.5 ms，其中 MATLAB canonical encode 14.8 ms。相機接收資料綁定、MATLAB 解碼、CRC 與畫面發布前處理共 416.3 ms。最後兩個 rolling slots 保留的 MATLAB job 各為 131–132 ms，其中 CE／等化／PTRS 為 95–96 ms。感測 capture 132.1 ms、RD 產品處理 47.2 ms。raw 群組同步佔 45.4 ms。首次 MATLAB 工作、兩個常駐程序啟閉與磁碟同步另計。實板 S4 的 upload 約 0.06–0.08 ms、drain 約 49 ms、整段 stamp 配對及驗證約 28–29 ms。POP 命令時間已包含在 stamp 階段。上述分項有包含關係，亦有不同計時分母。[暖態計時](TIMING.json) · [MATLAB 最後保留的一個 slot](mixed30_final/session/decoder/jobs/SLOT_00/analysis/split7_2x/PERSISTENT_EVENTS.json)

同時讓三個階段在同一磁碟寫 durable 收據，先行 30 張對照得到約 2.21 s／週期。定稿讓寫入階段依序進行，兩個 MATLAB worker 保持暖機，網頁繼續獨立執行。每份 raw 到達即以完整檔發佈，該組檔案在 BURST 終態前同步。短期速度主要受 Host 的落盤、解碼與產品發布限制。若展示重視較高的 RD 更新率，2×16 有最高的實測 Hz。重視畫面則選 1×16。[重疊排程對照](mixed30_002/VERIFIED.json) · [群組落盤](../../src/helix_isac/capture/p3/tdm_files.hpp)

## 驗證與審查入口

- 1×16、2×16、1×64 各得到 30／10／10 張 CRC 及 JPEG SHA 相符的完整相機畫面，各一次初始化，獨立 shim 逐窗核對 540／340／660 筆。注入兩個漏窗後，感測留下 15/16 與正確 slot 遮罩。通訊留下 1/2、顯示上一張，下一張可再更新。這場計費 72 個 RF grids，保留 70 筆 raw／stamp、3 張完整 JPEG、4 張 RD。[1×16](mixed30_final/VERIFIED.json) · [2×16](ratio2_final/VERIFIED.json) · [1×64](aperture64_final/VERIFIED.json) · [漏窗](partial_final/VERIFIED.json)
- localhost HTTP 相機上傳經原 camera ingress 解碼並在缺下一張時保留畫面。實際 Ctrl-C 到 Python 入口後只發生第一個感測 upload，RX 關閉。另測 STOP 檔、原生 SIGINT、秒數、各角色上限、最後額度不足以容納下一整筆的情況，以及相機波形身分錯誤時零上傳。[控制器與相機](operator_final/VERIFIED.json) · [原生邊界](bounds_final/VERIFIED.json)
- BOOT02 S4 與三個 RDGUI burst、BOOT03 S4／S5 重播共六個事件。RD 陣列與第一版逐 byte 相符，BOOT02 保留已解碼 JPEG，BOOT03 保留原 gate FAIL。存檔顯示歷史用量 N/A。Chrome 在 30 張 shim 的終點實際顯示 30/30 感測、30/30 TB、540/540 grids 及 36.5/300 s。[網頁與歷史重播](archive_final/VERIFIED.json)

Host binary SHA-256 為 `c2ed4d66933a4912992733fc760320f679e6ea17cf379a65af658660fdc9ddb8`。本次只使用 localhost 或保存的實板資料。混合排程的實板相機 fps 與 RD Hz 留給同卡短場量測。[Build 收據](native_003/BUILD_RECEIPT.json) · [審查索引](REVIEW.json) · [上板步驟](RUNBOOK.md)
