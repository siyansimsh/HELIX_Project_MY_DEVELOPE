# V3 encoder 交接與逐 burst 極性收據

12/08 傳導 iPhone 場的第 8 張影像已由 MATLAB 編碼，Host 在讀取 `encoder/RELEASE_1.json` 時收到 `ENOENT`，截至收尾只有前 7 張取得 COMM 預留。本次以 localhost native shim、實際 MATLAB encoder／decoder 和獨立的新目錄驗證修正。原場未擷取檔案系統 syscall，故障注入驗證的是檔名在 Host 開檔時消失的情形。[原場 TDM 收據](../tdm3_phone_20261208_201003/TDM_RECEIPT.json) · [逐案例收據與來源 SHA](VERIFIED.json)

## RELEASE 身分與等待

MATLAB 在該代的目錄獨占建立暫存名稱，寫完 JSON、核對長度並關閉，用 Linux 上的 Java NIO `ATOMIC_MOVE` 發布 `WORKER_RELEASE.json`。已存在的正式收據會保留。檔案系統不支援原子移動時程序報錯。每個 slot 的共用 `RELEASE_0/1.json` 仍提供給舊的檔案檢視工具。[MATLAB 發布](../demo_prep_003/ring_worker.m)

Host 每次直接開啟預期檔案，從同一個 fd 解 JSON。只有該次開檔收到相符路徑的 `ENOENT`，或讀到較舊 generation，才重新等待。輪詢間隔最多 10 ms，共用一個 120 秒單調時鐘上限，並觀察 STOP、已核准的場次期限與 worker 是否退出。Host 核對 generation、slot、config SHA、exit 的實際位元組 SHA、`COMPLETE` 以及 worker／release 兩份 `accepted_count=1`，才寫入 `RING_RELEASE.json`。既有群組 fsync 完成後才交付 COMM。[Host 等待與核對](../demo_prep_003/encoder.py) · [排程與群組同步](../demo_prep_003/demo.py)

每代 `RELEASE_WAIT.json` 保存預期與觀測代數、單調起訖時間、缺檔和舊代重試次數、errno，以及第一次缺檔的 traceback。失敗另留例外型別、failure_errno 與 traceback。背景工作傳回的 FAULT 在終態收據保留完整呼叫鏈。[generation 7 等待收據](evidence/fixed/RELEASE_WAIT.json)

## 零 RF 驗收

20/20 個 RELEASE 案例符合各自預期。另跑 native 在首個 SENSE 發布前終止及桌面 HTTPS 相機回歸。各場 emulator 的 RF 操作均為 0，native 收尾均已關閉 RX，cleanup_error 為空。

| 條件 | 觀察 |
|---|---|
| Git `3c2fc83b6` 的原版 Host encoder 與 MATLAB ring worker | 在 generation 7 的實際開檔處暫時移走正式檔，讓作業系統回傳 ENOENT，隨後恢復檔名。Host FAULT，第 8 張零 COMM，前 7 張 CRC／SHA 通過。場末 slot 收據確實是 generation 7。 |
| 新版，極性校正開／關各一場 | 第 8 張注入一次檔案消失，再從同 slot 傳回 generation 5 收據。兩場都以 generation 7 正確收據完成交接，第 8 張各只有一次 COMM，10/10 張的 CRC、來源 SHA 與解碼 JPEG SHA 相符。兩場均設定 `--keep 1`，跨兩個 slot 多輪重用並執行背景留存。 |
| 永久缺檔、STOP、場次到期、worker 退出 | 永久缺檔在 0.5002 s 達到測試用 0.5 s 上限。等待中 STOP 及真正場次到期分別保留 STOP 原因與 SECONDS_LIMIT。worker 結束而缺收據則 FAULT。該代均無 COMM。 |
| 超前代數、錯 slot、錯 config／exit SHA、release／exit 任一計數錯、JSON 破損 | 各自 FAULT。即使測試把錯誤 exit 的新 SHA 一併填回 release，仍因 exit 計數錯而攔下。 |
| 非預期路徑的 ENOENT、缺少 WORKER_EXIT、EIO、非操作員造成的 EINTR、發布屏障 fsync 失敗 | 各自保留例外，該代均無 COMM。重複發布測試另預置舊代收據，MATLAB 拒絕覆寫，舊檔 SHA 完整，第 3 張無 COMM。 |
| 桌面 Chrome 假相機、localhost HTTPS | READY 前 HTTP 409，4/4 張從 ingress、taken、COMM CRC 到解碼 SHA 通過，收場後 HTTP 410。 |

[舊版終態](evidence/legacy/TDM_RECEIPT.json) · [新版校正開啟終態](evidence/fixed/TDM_RECEIPT.json) · [新版預設關閉終態](evidence/fixed_off/TDM_RECEIPT.json) · [桌面相機收據](evidence/desktop/VERIFIED.json)

## 極性判定

`--polarity-correct` 控制額外的 SENSE 校正 RD。Dashboard 從本場 config 顯示開／關。每個已預留的 SENSE 與 COMM 都在 `TDM_RECEIPT.json.polarity_bursts` 留下 burst、角色、窗數、`positive`、`negative`、`undetermined`、參考序號與可用時的逐窗 `signed_mask`。正負號是相對本 burst 的 w1。未配對、參考無法使用或尚無產品就中止的窗，以無法判定計入分母。COMM 使用本 TB 的 TX grid 做判讀，解調與 CRC 沿用原流程。[逐窗演算法](../demo_prep_001/polarity.py) · [逐 burst 收據](../demo_prep_003/capture.py)

對完整 SENSE 的 w0 注入整窗反相、w2 注入單一 OFDM symbol 反相，兩種設定都得到 **14 正、1 負、1 無法判定**。COMM 的 w0 注入整窗反相，兩窗得到 **−1、+1**。另有一個 SENSE 刻意少一份 IQ，該 burst 的 16 窗全列無法判定。以逐窗 raw SHA、seq、tick 與 TX SHA 配對兩場，9/9 對原始 RD 陣列的 SHA 與逐窗符號一致。只有開啟校正的一場產生校正陣列。這些負號來自受控模擬。實機判讀看新場收據。[配對分母與證據](VERIFIED.json) · [iPhone 重測步驟](IPHONE_RETEST.md)

## 重現

在子專案根目錄執行。需本機 MATLAB、既有 native／shim、`demo_prep_002/mixed30_final/fixtures`、Python venv，以及 Git 中可讀的原版 commit。桌面回歸另外使用本機 Chrome 與 Node。每個案例使用各自的新目錄，僅對 localhost 發送資料。

```bash
export OPENBLAS_NUM_THREADS=1
PY=/home/lab609/.venv/bin/python3
D="$PWD/results/v3_release_handoff_001"
RUN=$(mktemp -d "$D/replay_XXXXXXXX")
for c in legacy fixed fixed_off timeout stop deadline worker_exit future slot config_sha exit_sha \
         accepted_count exit_count missing_exit malformed foreign_enoent eio eintr fsync duplicate; do
  "$PY" -B "$D/test_shim.py" "$RUN/$c" "$c" || break
done
"$PY" -B results/demo_prep_003/cases.py "$RUN/native" extra_sense
label="release_phone_$(date +%Y%m%d_%H%M%S)"
"$PY" -B results/v3_phone_https_001/rehearse.py "$label" &&
  "$PY" -B "$D/verify_phone.py" "results/v3_phone_https_001/$label/session" --minimum 4
```

每個成功執行的測試在該場產生 `TEST_VERIFIED.json`。負向案例的預期場次終態為 FAULT 或 STOPPED。初版的極性注入點落在 shim 已處理 IQ 之後，該次未觀察到預期負號。正式結果採用在產生 synthetic IQ 時注入的重測，有逐窗符號與 SHA 配對。
