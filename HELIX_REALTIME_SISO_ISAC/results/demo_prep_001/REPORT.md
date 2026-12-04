# HELIX 相機與 Range–Doppler 展示｜離線審查

沿用既有 U2 Camera ingress、QPSK/LDPC 編碼、rolling decoder、CRC／JPEG 重組、P3PDUA Host 和既有授權。修改 rolling decoder 的來源綁定，讓每個相機 TB 對得回該段 TX waveform、RX raw、時戳和 encoder job。新增 Host 分時排程、唯讀單頁 dashboard、可選 RD 極性校正及其重播工具。PL、韌體與原上板 runbook 均沿用既有版本。[既有實作盤點](INVENTORY.md)

**結論：三項 Host 元件已通過離線驗證，可交付審查。** 圖表與 JPEG 可由保存的真實 RF 重播，TDM 端到端測試使用 localhost 模擬板。實板的混合 TDM 成功率、相機 fps、RD 更新率仍待量測。[驗證總表](REVIEW.json) · [瀏覽器截圖](verification_003/DASHBOARD.png) · [操作步驟](RUNBOOK.md)

## 相機與分時排程

每輪先用固定 frame101 grid 感測，再把新 JPEG 的不同分片逐一送出，最後再收一輪感測。97,440 B 是一份複數 resource grid，每個 TB 為 2,688 B，可承載 2,544 B JPEG。每個通訊分片有限 replay 兩次，保存 w0，使用 w1 解碼。N=16 或 64 的感測窗使用各自的原始時戳，間距 123,776 ticks；缺少的槽補零，時戳不能放入固定間距時只發布品質狀態。每輪相機及每段感測的 w0 均有獨立身分。[排程](tdm.py) · [來源綁定](../../src/helix_isac/capture/p3/tdm_grid.py)

採用**既有 native Host 每段一次初始化**，同張卡、同次開機，RF 硬體操作互斥，MATLAB encoder/decoder 在整場 demo 各初始化一次。每個感測或通訊分片沿用原 RF 問答。原生 multi-burst 只接受同一個固定 X，U2 則接收不同的 runtime jobs；第一版用獨立有限子段切換，代價是重複 RFDC 設定與讀回。每場仍受既有 12 個不同相機 TB、最多 12 張影格限制。

| 離線驗證 | 結果 |
|---|---|
| localhost N=16，三個相機週期 | 4 張 RD。第一張 JPEG 跨 2 TB，兩塊均通過 CRC 並重組。第二張刻意漏一窗，1/2、PARTIAL，保留上一張。第三張更新成功。共 3/3 已送入解碼的 TB 通過 CRC。[TDM 收據](tdm16_001/TDM_RECEIPT.json) |
| localhost N=64 與排程比例 | 64 窗感測 → 通訊回收一張 JPEG → 64 窗感測。另測 2:1 排程，順序為感測、感測、通訊、末輪感測。[N=64](tdm64_001/TDM_RECEIPT.json) · [2:1](ratio2_001/TDM_RECEIPT.json) |
| HTTP 相機與觀看程序分離 | 先關閉 viewer，再從 HTTP 提交測試 JPEG，接收端重組 SHA 相符；下一輪沒有相片時仍繼續產生 RD。既有 U2 路徑另行回歸 2 張、3 TB。[HTTP 收據](camera_http_001/VERIFIED.json) · [U2 回歸](legacy_camera_regression_001/RECEIPT.json) |
| 真實接收資料 | BOOT02 S4 的 w1 經 MATLAB 解碼，CRC 1/1，TB 與實際重組 JPEG 均與 frame101 相符。JPEG SHA-256 為 `c440320f9b610aa20030bb48ca14a9e4590556e34130b940f7268b5f33f3f1e8`。該影像是歷史已知測試圖。[收據](decode_boot02_002/VERIFIED.json) |

### 更新率與編碼

P3PDU BOOT03 的實機 S4／S5 完整子段分別耗時 0.915／1.208 s。兩者上傳分別為 0.060／0.064 ms，drain、接收、存檔至終態為 48.6／137.4 ms。把實測子段時間和 shim 的 Host 編解碼與產品時間合併後，得到下表。每個 RF 子段的人工作答、相機等待、掉窗與冷啟動時間另計。[時間收據與公式](BUDGET.json) · [重算工具](budget.py)

| 每張 JPEG | 每張前的感測 | 相機 fps 估計 | RD Hz 估計 |
|---|---|---:|---:|
| 1 TB（≤2,544 B） | 1 × 16 | 0.40 | 0.40 |
| 1 TB | 2 × 16 | 0.29 | 0.57 |
| 2 TB（≤5,088 B） | 1 × 16 | 0.26 | 0.26 |
| 1 TB | 1 × 64 | 0.35 | 0.35 |

N=16 的最後一個健康、已暖機、1 TB shim 週期實際為 2.56 s，即約 0.39 fps／0.39 Hz，樣本一個週期。若把首次 encode 暖機和故意注入的漏窗一併計入，從第一張 RD 到最後一張的 14.19 s 內交付 2 張 JPEG、3 張新 RD，即 0.14 fps／0.21 Hz。這是低更新率的第一版；目前最大的時間成本是每段初始化及 Host 交易。操作員作答期間的實際展示速率會更低。

以接收的 frame101 產生 24 張平移的 160×90 測試畫面，在 lab 主機 Chrome 實測 JPEG quality 0.5 及 H.264 180 kb/s、10 fps、每 12 張一個 keyframe。JPEG 每張中位 2,499 B／0.20 ms；H.264 keyframe 中位 1,846 B／0.35 ms（2 張），預測張 593 B／0.10 ms（22 張）。這是小幅平移的測試圖，未匹配兩者畫質。第一版選 JPEG，具備既有 CRC 和獨立重組路徑，跳過一張即可繼續。H.264 的預測張省位元，但需新增串流 framing、解碼與丟失後的 keyframe 恢復。[瀏覽器逐張收據](verification_003/CODEC.json)

## Dashboard 與極性校正

本機單頁可在「最新一筆」「依序重播」「暫停顯示」間切換，檢視每窗星座、580 個 DMRS 的 CFR 振幅／相位、pilot SNR、全 grid EVM、影像、DONE32、配對窗數、lost 和 burst 耗時。RD 對峰值畫 ±36 bin（73 欄），顯示相對距離、峰值 bin 和 Doppler Hz。觀看程序只讀取已發布的產品，終止觀看時擷取繼續。STOP 仍走擷取目錄的 STOP_REQUEST.json。[觀看程式](dashboard.py) · [Chrome 驗證](verification_003/BROWSER.json)

極性校正預設關閉。conducted 逐 burst 用 w1 的直接路徑 bin 作參考；此次 BOOT02 三個 burst 的 bin 分別為 6、4、3。OTA 備案需獨立確認並指定靜態漏波 tap。保留原圖和 signed mask，符號內切換或無法可靠分類的窗補零。真實 Burst 3 排除 w2、3、4、7、15，另將 w5、6 反號，峰值由 +248.190 Hz 回到 0 Hz；Burst 2 原圖與校正圖逐 byte 相同。[遮罩與原圖](polarity_replay/conducted_3/POLARITY.json) · [實收與 shim 驗證](polarity_replay/VERIFIED.json)

BOOT03 的 S4、S5 在 dashboard 標為該次開機的 FAIL；BOOT02 的 gate、JPEG 與 RDGUI 分別綁定同次開機的不同來源，S4 影格在後續 RDGUI 明示保留。第一次 dashboard 回歸發現舊 S4 缺少 upload 時間；現在該欄回傳 null，完整回歸涵蓋舊收據與最新收據。[離線結果](verification_003/VERIFIED.json)

下次先由操作者審查，再依 boot_gate、P3PDUA 實機驗證、conducted demo 的順序進場。FAIL 開機的分類與 2–3 次獨立授權的 RDGUI 均列於執行步驟。[下週 runbook](RUNBOOK.md)
