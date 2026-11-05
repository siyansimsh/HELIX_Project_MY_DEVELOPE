# HELIX_MP4_PERSISTENT_MATLAB_HOST_QUALIFICATION_001

2026-10-16，Asia/Taipei。**`MP4_PERSISTENT_DECODE_HOST_OFFLINE_PASS`／`LIVE_NOT_EXECUTED`**。

固定decoder已接成有限、可重用的常駐MATLAB候選：一個process、一次固定配置初始化、12筆實際decode、12筆CRC／decoded bytes／chunk identity PASS，逐筆經正式Python分析及receipt gate後才接受下一筆。沒有答案cache、RF、assembly或媒體重驗；三塊有聲素材的既有Host資格直接沿用。

## 1. 入口、來源與狀態隔離

新入口 [persistent_decode.py](../../scripts/helix_host/persistent_decode.py) 讀取sealed [SOURCES](inputs/SOURCES.json) 與有限 [WORKLOAD](inputs/WORKLOAD.json)，由原plan／job context推導每筆raw、profile、chunk、reference用途與獨立output。工作清單可為1–12筆，不是寫死三塊。每個job保留原file identity與有效payload length；reference只在Python完成decode後核對，不出現在MATLAB config或job中。

Python以單執行緒的有限作用域替換 `analysis.matlab` callback，重用**原 `analysis.decode`、`validated_analysis`、preview、summary、seal及ANALYSIS_RECEIPT**；不改pinned production source。這是獨立CLI工作流程，不供同process內其他並行analysis caller共用。各job接到新archive／receiver／output，沒有重用既有decoded output。

MATLAB [adapter](matlab_adapter/generated/helix_persistent_decode_worker.m) 從固定backend抽取原 `build_decoder`、`decode_received_grid` 及helpers，加入純計時probe與有限控制流程；剝除12個probes後canonical core **byte-exact**。原backend SHA：

`7b717c8a8dc474398f18216d26f04e529a5fe3cb1d55cd7452d7c9278e014e30`

兩條LDPC／CRC路徑、Normalized min-sum、maximum10 iterations、原LLR、PTRS及CRC判定完整保留。cached內容只有固定 `build_decoder` struct；原碼仍在**每一個TB內新建 `nrDLSCHDecoder`**，沒有跨job沿用其soft buffer、LLR或decoded答案。

S與L的public MAT／PTRS檔案hash不同。初始化實際核對兩組檔案hash，並對載入的public `simParameters`、PTRS symbols與PHY契約逐值比較，全部等價，才共用一次固定初始化。每筆job仍核對自己的profile及接收端copy hash，沒有直接將第一份MAT覆蓋其他來源。證據：[READY](positive_001/READY.json)、[adapter來源](matlab_adapter/SOURCE_IDENTITY.json)、[DSP diff](matlab_adapter/DSP_INSTRUMENTATION.patch)。

有限流程：process啟動 → public equivalence／固定初始化 → READY → Python提交一筆hash-bound job → 原decode及獨立輸出 → DONE → 原Python分析／CRC／TB SHA／header identity／receipt → ACCEPT → 下一筆 → 清單結尾退出。只有一個outstanding job；ACK綁定該DONE SHA。無效job、exception、CRC或identity錯誤停止後續工作，拒絕／ABORT及timeout均有界，沒有restart／retry。

## 2. 12筆數值結果與有限序列

來源S0／S1／S2為上一輪三份distinct synthetic raw；L0／L1為先前成功live raw的Host保存檔，已核對與原capture逐byte一致。來源檔案分別為7,708-byte有聲片與4,193-byte原片。完整raw／TB／public／source manifest SHA及file ID見 [輸入驗證](inputs/VALIDATION_RECEIPT.json)。

| Job | 來源 | 本序列重播自 | 有效bytes | MATLAB job，ms | 正式Host服務，ms | CB／TB／bytes／identity |
|---|---|---|---:|---:|---:|---|
| 000 | S0 | 首次 | 2,624 | 666.088 | 1,359.499 | 3/3／PASS／exact／PASS |
| 001 | L1 | 首次 | 1,569 | 217.767 | 541.782 | 3/3／PASS／exact／PASS |
| 002 | S2 | 首次 | 2,460 | 183.841 | 510.718 | 3/3／PASS／exact／PASS |
| 003 | L0 | 首次 | 2,624 | 138.099 | 476.186 | 3/3／PASS／exact／PASS |
| 004 | S1 | 首次 | 2,624 | 172.218 | 475.200 | 3/3／PASS／exact／PASS |
| 005 | S2 | 002 | 2,460 | 124.846 | 441.970 | 3/3／PASS／exact／PASS |
| 006 | L1 | 001 | 1,569 | 124.661 | 445.578 | 3/3／PASS／exact／PASS |
| 007 | S0 | 000 | 2,624 | 129.044 | 465.240 | 3/3／PASS／exact／PASS |
| 008 | L0 | 003 | 2,624 | 123.254 | 468.962 | 3/3／PASS／exact／PASS |
| 009 | S1 | 004 | 2,624 | 117.951 | 432.592 | 3/3／PASS／exact／PASS |
| 010 | S2 | 002 | 2,460 | 119.718 | 427.632 | 3/3／PASS／exact／PASS |
| 011 | L1 | 001 | 1,569 | 121.580 | 448.262 | 3/3／PASS／exact／PASS |

合計 **36/36 CB、12/12 TB CRC、12/12 exact decoded TB及chunk identity**。MATLAB [WORKER_EXIT](positive_001/WORKER_EXIT.json) 明列attempt_count=12、accepted_count=12、decoder_initializations=1。每筆有獨立raw copy、backend summary、stage events、decoded TB／channel product及JOB_RECEIPT，索引見 [BATCH_RESULT](positive_001/BATCH_RESULT.json)。

本輪正向數值decode恰為12筆，沒有補跑cold baseline。服務量 **27,831 application bytes** 含明列重播；五份唯一來源合計 **11,901 bytes**，不是新增RF樣本或新影片傳輸。不同檔案的chunks沒有混合重組。交錯不同raw／相同chunk index但不同file ID後仍全部exact，支持**此有限序列**沒有觀察到跨job狀態污染，並非任意順序或長時間穩定性保證。

## 3. 可信時間邊界與效能

完整逐筆表：[PER_JOB.csv](metrics/PER_JOB.csv)；分布、公式與來源hash：[SUMMARY.json](metrics/SUMMARY.json)、[詳細時間表](metrics/SUMMARY.md)。外層使用Python `monotonic_ns`；內層沿用已核對stage邊界、Java `nanoTime`。兩種clock只各自相減，不混用起點。檔案ready／DONE採polling觀測區間，並保留原事件，不冒充精確的MATLAB內部時間。

| 邊界 | 實測 |
|---|---:|
| Process啟動至driver ready觀測 | 4.662124–4.667222 s |
| 固定配置初始化及兩組public語意核對 | 0.386016 s，一次 |
| 首次MATLAB job／正式Host服務 | 666.088／1,359.499 ms |
| 後續11筆MATLAB job min／median／P90／max | 117.951／124.846／183.841／217.767 ms |
| 後續11筆正式Host服務 min／median／P90／max | 427.632／465.240／510.718／541.782 ms |
| 整個MATLAB process wall | 15.587126 s |
| 整批含來源驗證、archive準備、process及outer events保存 | 15.617398 s，未含最後BATCH_RESULT寫檔 |
| 最後ACCEPT至process exit觀測 | 4.027141 s，為ACK／worker收尾／runtime結束／Python wait合計 |
| 純MATLAB VM啟動、純shutdown | N/A，無法由上述餘額獨立拆出 |

正式Host服務指該筆 `analysis.decode` 開始至JOB_RECEIPT保存，包含既有preview繪圖、summary／receipt與後驗證。首次與後續分開；warm n=11是混合保存來源的有限分布，P90用線性插值，不宣稱長時間steady state。

| 內層stage | 首次ms | 後續11筆median ms | 後續P90 ms |
|---|---:|---:|---:|
| Unpack／input | 2.684 | 1.114 | 1.529 |
| CE／EQ／PTRS | 370.788 | 86.957 | 124.467 |
| Demapping | 43.259 | 0.943 | 7.147 |
| nrDLSCHDecoder | 195.730 | 10.146 | 22.725 |
| 獨立LDPC／CRC cross-check | 14.439 | 8.662 | 11.321 |
| Metrics | 19.389 | 2.155 | 4.001 |
| TB／channel保存 | 17.280 | 15.520 | 16.371 |
| Backend summary | 1.140 | 0.629 | 0.858 |

後續Python外圍median：原archive準備1.474ms（process啟動前）、正式analysis前段1.139ms、包含IPC等待的callback145.332ms、**preview299.821ms**、preview後analysis tail0.396ms、post-decode CRC／identity gate1.069ms、JOB_RECEIPT寫入0.073ms。正式summary／ANALYSIS_RECEIPT寫入0.156／0.036ms已包含在analysis tail；seal及其餘尾段未獨立拆解。原始事件另記每筆提交、完成、receipt保存與ACK。

**包含關係不得重加**：MATLAB job包含DSP／save／summary，Python callback包含MATLAB job及IPC，正式Host服務又包含callback／preview／receipt；12筆Java job合計2.239070s已包含所有內層子項。Startup包含driver與來源核對；4.027141s尾段不能全稱shutdown。

| Host服務速率分母 | Serviced bytes | 實測kbps |
|---|---:|---:|
| 整批15.617398s | 27,831 | 14.256 |
| 第一筆analysis開始至最後receipt保存 | 27,831 | 34.277 |
| 後續11筆analysis開始至最後receipt保存，5.135947s | 25,207 | 39.264 |
| 後續11筆MATLAB job active time總和 | 25,207 | 128.200 |

這些皆為**有限重播工作之Host服務速率**，不含RF或媒體交付，也不是PHY速率／live goodput。分子使用每筆自身的有效長度；未拿raw bytes、TB bytes或滿塊2,624 bytes取代短塊分母。

歷史逐process baseline直接引用上一輪P1：相同L0／L1 raw的cold process為9.202352／9.099027s，packet為709.883／691.958ms。該baseline排除正式Python preview／receipt，不能與新formal service直接相除宣稱加速倍數；本輪沒有重新做成對cold實驗。

## 4. 錯誤處理與負測

[23項worker介面測試](tests/mock_negative_003/TEST_RESULT.json) 通過：來源／profile／reference關聯、job／response／過期ordinal、CRC fail、宣稱CRC PASS但TB SHA錯誤、例外、ACK拒絕及cleanup。使用真實Python分析、submission／DONE檢查與ACK介面，只有backend／wait／process及preview為**明標mock**，不計入數值decode。後筆失敗時前筆receipt與所有檔案hash不變，第三筆未派送。審查及修正依據見 [REVIEW](tests/REVIEW.json)。初版測試harness與新wait參數不合的紀錄保留，不冒充production失敗或重跑數值實驗。

另執行**一筆真實MATLAB worker負例**：[TEST_RESULT](negative_backend_exception_001/TEST_RESULT.json)。將既有raw的1024-byte前綴作為明列負例，保留正確該檔SHA；通過job identity後，原decoder在CE／LDPC之前因長度不是97,440 bytes而拋錯。完整getReport與Python traceback已保存，worker為STOP_FAILED、attempt_count=1、accepted_count=0，下一筆未提交／未解碼，沒有restart／retry。中斷stage缺end保持N/A，未填零。

本輪合計兩個MATLAB processes：一個正向12筆PASS、一個負例1筆長度例外（**0筆額外成功decode**）。原有成功資格化、RF實驗、媒體解碼與播放都未重跑。未發布新的成功影片。

## 5. 操作命令與必要source diff

以下為本輪從repository root實際執行成功的命令，結果保存在 `positive_001/`，**僅作操作紀錄，不重跑或覆寫該目錄**。未來Host工作須將 `--output` 改為從未存在的新目錄；更換工作清單時，由合法來源／明確有限jobs建立新的sealed manifest：

```bash
PYTHONPATH=scripts PYTHONDONTWRITEBYTECODE=1 python3 -m helix_host.persistent_decode \
  --sources research/HELIX_MP4_PERSISTENT_MATLAB_HOST_QUALIFICATION_001/inputs/SOURCES.json \
  --workload research/HELIX_MP4_PERSISTENT_MATLAB_HOST_QUALIFICATION_001/inputs/WORKLOAD.json \
  --adapter-dir research/HELIX_MP4_PERSISTENT_MATLAB_HOST_QUALIFICATION_001/matlab_adapter/generated \
  --output research/HELIX_MP4_PERSISTENT_MATLAB_HOST_QUALIFICATION_001/positive_001
```

SOURCES／WORKLOAD seal、raw／public／reference／原plan關聯、adapter source pins與decoder SHA在啟動前檢查；無效清單在process啟動前拒絕。完整IPC schema見 [INTERFACE](matlab_adapter/INTERFACE.json)。Source差異見 [SOURCE_DIFF.patch](SOURCE_DIFF.patch)，精確來源身分見 [SOURCE_IDENTITY.json](SOURCE_IDENTITY.json)；production backend／analysis／原三塊Bridge及postprocess均未修改。

## 6. 下一步、live缺口與停止

目前正式Host路徑最大的warm成本是**每筆preview繪圖，median約300ms**；下一個最小Host改善應評估將preview延後到批次完成或設明確render policy，保留原raw／channel／metrics／CRC／identity／receipts並做相同輸入比較。本輪沒有改動preview政策。

MATLAB內最大成本仍為CE／EQ／PTRS，median86.957ms；若後續處理此部分，先局部拆分DMRS估測、MMSE及PTRS CPE計時，僅依證據評估固定index／配置的重用，禁止沿用上一TB的channel／LLR／答案。本輪沒有重寫或近似數值演算法。

三塊有聲素材已完成**Host-only數值與多塊排程接入**；舊「尚無waveform／PHY decode」已不是現行結論。新compiled candidate依然HOST_ONLY、live mode硬關閉；source-run postprocess仍限synthetic。新worker尚未接入session／authority-bound live acquisition、capture／classifier、跨process stop／cleanup及live postprocess handoff；有限重播PASS不能解除這些限制。

16QAM isolated numerical PASS原樣保留，本輪未改其framing／profile／RF。最終目標仍為**30秒／480p／有聲／TX7.2x→RX7.2x／逐步支援16QAM、64QAM／最終即時串流**；播放startup、buffer／underflow、stall、A/V sync、continuous playback及真正live goodput皆N/A。

本輪board commands／RF TX／live authorization／retry皆0，無RTL／BOOT／ARM修改、套件安裝、XSim、ARQ、播放器串流或其他split。最終 [RESULT](RESULT.json) 與 [checksums](CHECKSUMS.sha256) 保存後停止，等待下一輪工作。
