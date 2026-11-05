# HELIX_MP4_DEFERRED_PREVIEW_HOST_QUALIFICATION_001

2026-10-17開始，2026-10-18結案，Asia/Taipei。**`MP4_DEFERRED_PREVIEW_HOST_OFFLINE_PASS`／`LIVE_NOT_EXECUTED`**。

已把純preview移出逐chunk驗證與ACCEPT路徑，保留immediate相容選項。同一12-job序列完成12次fresh decode與數值驗證，之後完成12張preview。Warm資料可交付時間median **142.234ms**；整批資料在 **7.870s** 可用，包含退出與全部繪圖的wall **15.640s**。改善的是資料可用時間，總繪圖工作仍存在。

## 1. 最小修改與資料發布

只修改 [persistent_decode.py](../../scripts/helix_host/persistent_decode.py) 的Python調度、顯示狀態與錯誤分層，增加 `--preview-mode immediate|deferred`，預設仍為immediate。原production `analysis.py`、MATLAB adapter、backend、waveform與decoder settings均未修改；固定兩條LDPC／CRC、Normalized min-sum、maximum 10 iterations、每TB獨立decoder狀態保留。Reference仍只用於解碼後核對。

原preview只讀保存的raw／channel並計算繪圖陣列，不產生正式metrics、CRC或decoded bytes；[來源審查](tests/PREVIEW_SOURCE_AUDIT.json) 區分了必要分析與顯示運算。Deferred只替換這個繪圖callback，原analysis、summary、seal、ANALYSIS_RECEIPT、CRC／TB bytes／HLXAPPV1 identity／有效長度核對完整執行。

每筆順序：fresh decode → 原驗證 → JOB_RECEIPT → immutable `preview/PENDING.json` → atomic `DATA_READY.json` → ACCEPT。Binding保存job／ordinal、原packet／attempt、manifest、summary、raw、channel、TB與receipt身分、grid尺寸及scale。DATA_READY代表已驗證資料與保存產品的hash綁定；不把尚未執行的MAT顯示解析宣稱為完成。

最後ACCEPT後立即發布 [整批DATA_READY](positive_001/DATA_READY.json)，再等待MATLAB退出，最後以有限清單從各job的已保存檔案繪圖。**下游可在DATA_READY發布時讀取其正式receipt，不必等待BATCH_RESULT或PNG**；本輪沒有接入播放器或live consumer。

每筆 `preview/RESULT.json` 獨立記COMPLETE／FAILED及時間、輸入binding、PNG descriptor或完整traceback。COMPLETE要求實際PNG存在、hash／路徑／檔頭有效；原summary及PENDING保留發布當時的狀態，不回寫。Renderer exception、SKIP、結果寫入／讀取失敗都保留decode成果並明列顯示失敗；不重新decode或RF。真正CRC／raw／TB／identity錯誤仍停止後續jobs。無daemon、執行緒、網路服務或新receiver。

## 2. 相同有限序列與數值一致性

直接引用上一輪sealed [SOURCES](../HELIX_MP4_PERSISTENT_MATLAB_HOST_QUALIFICATION_001/inputs/SOURCES.json) 與 [WORKLOAD](../HELIX_MP4_PERSISTENT_MATLAB_HOST_QUALIFICATION_001/inputs/WORKLOAD.json)：

`S0 → L1 → S2 → L0 → S1 → S2 → L1 → S0 → L0 → S1 → S2 → L1`

S0／S1／S2是三份distinct synthetic raw，L0／L1是兩份已保存成功live raw；本輪全部只是Host離線重播。有效長度分別2624／2624／2460／2624／1569 bytes。合計 **27,831 serviced application bytes**，五份唯一來源容量11,901 bytes；不同file的chunks沒有重組，沒有新增RF樣本或新媒體交付。

**36/36 CB、12/12 TB CRC、12/12 decoded TB逐byte／SHA及chunk identity PASS**，與前輪逐筆相符；[WORKER_EXIT](positive_001/WORKER_EXIT.json) 為12 attempts、12 ACCEPT、1次初始化、正常退出。每筆確實執行原decoder，沒有答案cache。12張圖皆COMPLETE，重播及前輪對應PNG也byte-identical；PNG一致只是顯示檢查，不能取代raw／channel／receipt的身分綁定。

逐筆原始時點、CRC／SHA／identity及圖檔對照見 [SUMMARY.json](metrics/SUMMARY.json)、[PER_JOB.csv](metrics/PER_JOB.csv)。每筆DATA_READY與所有ACCEPT均早於第一張render。完整MATLAB stdout／stderr、Python stdout／stderr、stage events及receipts保留於本目錄，未重跑三塊影音或舊RF資格化。

## 3. 實測時間與比較邊界

| 實測項目 | 前輪immediate | 本輪deferred |
|---|---:|---:|
| 首筆analysis→JOB_RECEIPT | 1359.499ms | 757.318ms |
| Warm n=11，analysis→JOB_RECEIPT median | 465.240ms | 141.889ms |
| 首筆analysis→DATA_READY | N/A | 757.645ms |
| Warm analysis→DATA_READY min／median／P90／max | N/A | 123.061／142.234／201.822／250.494ms |
| Warm analysis→ACCEPT median | 見原事件 | 142.344ms |
| Warm MATLAB job median | 124.846ms | 121.548ms |
| 首analysis→全批有效資料邊界 | 6.495618s | 2.505968s |
| 後11筆analysis→全批有效資料邊界 | 5.135947s | 1.748207s |
| 後11筆Host服務率，25,207 bytes | 39.264kbps | 115.350kbps |
| 包含全部preview的整批wall | 15.617398s | 15.639951s |
| 全部preview render active總和 | 3.947776s | 3.922508s |

前輪有效資料邊界為inline preview後的最後JOB_RECEIPT；本輪為最後ACCEPT後的整批DATA_READY，並另提供相同receipt端點比較。所有數字來自原始interval，**沒有把階段中位數相減當實測改善**。新warm序列分母1.748207s含至整批ready發布；不是只累加MATLAB active時間。

本輪process啟動→driver ready觀測 **4.939048–4.944122s**；固定初始化 **0.384344s**；啟動→initialized ready觀測 **5.331761–5.336872s**。詳見 [STARTUP](metrics/STARTUP.json)。從輸入驗證開始→整批DATA_READY **7.870026s**，服務率28.291kbps；MATLAB process wall **11.670466s**。DATA_READY→process exit觀測3.827526s，包含ACK輪詢、收尾、runtime與Python wait，純shutdown **N/A**。其後才繪圖，全部diagnostics於15.639951s完成；最終BATCH_RESULT本身寫入不在此wall內，與舊輪相同。

後續11筆正式Python新增外圍median：receipt完成→pending／ready寫入前0.274ms、DATA_READY寫入0.038ms、DATA_READY→ACCEPT0.106ms。提交→DONE觀測median135.364ms；warm render median297.204ms。完整逐筆分布與unpack、CE/EQ/PTRS、demap、兩條LDPC、metrics、save、summary時間見 [時間表](metrics/SUMMARY.md)。Placeholder callback本身未單獨設probe，標N/A，仍包含於實測analysis總時間。

Python monotonic與Java nanoTime各自相減，不混clock起點；ready／DONE為有界輪詢觀測。DSP stages包含於MATLAB job，job包含於callback，validation／receipt包含於formal service，render包含於全批wall，不能重複相加。P90使用線性插值。

[基線核對](baseline/SOURCE_COMPARISON.json) 確認同一工作量、raw／reference／固定來源；CPU affinity同為0–19。兩輪不同日期與負載，舊輪未記numpy／matplotlib版本，不能宣稱完全受控的環境或保證加速倍數；[環境差異](baseline/ENVIRONMENT_COMPARISON.json) 保留此限制。未追加cold或immediate數值重跑。

## 4. 局部測試與source版本界線

[原候選8/8 focused tests](tests/mock_deferred_001/TEST_RESULT.json) 通過：ready／ACK先於render、PENDING不冒充COMPLETE、preview exception／SKIP／receipt寫入失敗保留資料、CRC／TB identity停止、跨job saved binding拒絕、immediate預設相容。使用既有fake backend／MatlabClient測試能力，mock產物明標，不計入數值解碼或實際繪圖。

正向量測後的最後審查補強兩個錯誤分支：RESULT讀取失敗也歸入preview FAILED；shutdown嘗試失敗且process仍存活時保留有界cleanup、不REJECT已接受job。[新增2/2 mocks](tests/mock_error_followup_001/TEST_RESULT.json) 通過，前筆核心證據與DATA_READY不變。舊23項suite未重跑。

唯一12-job數值量測使用 [封存實測版](source_executed/persistent_decode.py)，SHA `5108b400e1084f2ea61df37c3473cf05059cde9c06254dc1ed5766a75ad88b8b`，與BATCH_CONTEXT及原8項測試相符。最終入口SHA `b237d00b3eaa5bc2f553ac18cf8655a449e79b976119c19c3777cdc7c0f2e59c`；兩個錯誤分支差異見 [量測後diff](POST_MEASUREMENT_DIFF.patch)。未改數值運算／settings，**不把量測數字標成最終修正版再次實測**。最終版的錯誤處理驗證範圍見 [REVIEW](tests/REVIEW.json)。

## 5. 操作與交付

本輪實際命令見 [COMMAND.sh](COMMAND.sh)，其positive_001已存在，不再執行或覆寫。未來使用入口時須明確指定全新的output，沿用合法sealed工作清單：

```bash
PYTHONPATH=scripts PYTHONDONTWRITEBYTECODE=1 python3 -m helix_host.persistent_decode \
  --sources research/HELIX_MP4_PERSISTENT_MATLAB_HOST_QUALIFICATION_001/inputs/SOURCES.json \
  --workload research/HELIX_MP4_PERSISTENT_MATLAB_HOST_QUALIFICATION_001/inputs/WORKLOAD.json \
  --adapter-dir research/HELIX_MP4_PERSISTENT_MATLAB_HOST_QUALIFICATION_001/matlab_adapter/generated \
  --preview-mode deferred \
  --output /path/to/a-new-explicit-host-output
```

`--preview-mode immediate`沿用逐筆inline顯示。有限清單仍為1–12筆、單一outstanding job，所有來源／profile／reference用途與原stop gate保留。必要source／文件變更見 [SOURCE_DIFF.patch](SOURCE_DIFF.patch)，前輪、實測版與最終版身分見 [SOURCE_IDENTITY.json](SOURCE_IDENTITY.json)，結案見 [RESULT](RESULT.json)。

## 6. 下一步與停止

當前warm資料路徑最大已量到的內層成本仍是CE／EQ／PTRS，median82.930ms；本輪只記錄，不修改演算法或追加性能實驗。完整批次仍承擔startup、退出及3.923s繪圖成本，沒有證明RF goodput或即時串流。

下一個功能工作是**16QAM版本化profile、正式TBS／CB／framing與application契約接入**。既有isolated numerical PASS保留；5,315 application bytes及CB6只是候選，應在新worker量測，不能把QPSK速度乘二。順序固定：**deferred preview（完成）→16QAM application契約→多塊live與常駐解碼整合→原生增量播放**。

三塊有聲素材已完成Host-only數值與排程接入；新compiled candidate保持HOST_ONLY／live硬關閉、source-run postprocess仍限synthetic，persistent worker尚未取得live acquisition／postprocess資格。本輪不解除限制，也不實作16QAM、RF、ARQ或播放器串流。Live goodput、startup playback、buffer／underflow、stall、A/V同步及連續播放時間皆N/A。

**最終 MP4 Demo：30 秒／480p／有聲／TX7.2x→RX7.2x／逐步支援 16QAM、64QAM／最終即時串流。** 本輪board commands／RF／live authorization／retry皆0，未改RTL／BOOT／ARM或安裝套件、執行XSim。Roadmap與交接已更新，完成後停止。
