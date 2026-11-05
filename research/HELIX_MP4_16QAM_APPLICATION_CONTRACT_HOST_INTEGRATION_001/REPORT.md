# HELIX_MP4_16QAM_APPLICATION_CONTRACT_HOST_INTEGRATION_001

2026-10-18，Asia/Taipei。**`MP4_16QAM_APPLICATION_CONTRACT_HOST_PASS`／`LIVE_NOT_EXECUTED`／`BW_LOW_TIMING_LIVE_UNVERIFIED`**。

已將16QAM隔離候選接成明確版本化profile、HLXAPPV1 framing、persistent fresh decode與正式MP4後處理。既有7,708-byte有聲片生成兩份新TB／waveform／synthetic raw；**CB12/12、TB2/2、chunk identity與decoded TB bytes／SHA全部通過**，重建SHA exact，新的原生影像與音軌解碼皆到EOS。這是frequency-grid synthetic application整合，不是LOW時間域、RF或即時串流資格。

## 1. 版本化profile與量化契約

新入口 [qam16_profile.py](../../scripts/helix_host/qam16_profile.py) 只接受明確ID **`HELIX_RX72X_16QAM_GRID_GAIN_V1`**。原legacy resolver／catalog保持原狀；沒有靜默將其16QAM gate改成PASS，也未改QPSK gain。正式 [PROFILE_CONTRACT](run_001/application_plan/profile/PROFILE_CONTRACT.json)／[plan](run_001/application_plan/plan.json) 均封存來源與產物hash，低階candidate重用先前已核對的encoder，外包一個只允許resolve／prepare的 [MATLAB入口](../../matlab/helix_qam16_profile_generate.m)。

| 項目 | 本輪契約／fresh核對 |
|---|---|
| 目標／PHY | exact4.900GHz宣告、BW_LOW／SCS30、n145、16QAM、490/1024、RV0、1 layer、TX7.2x→RX7.2x→Host |
| Grid／packing | 1740×14、97440 bytes、LE int16 `[I0,I1,Q0,Q1]` |
| TX量化 | components ×16384 ×sqrt(5)/3 → half-away-from-zero rounding → int16 saturation → 原packing |
| Gain範圍 | 整個frequency grid：PDSCH、DMRS、PTRS、固定RE均包含；獨立SSB text不變。不是所有QAM通用gain |
| Golden gate | 48720/48720 components與原pinned TX text exact，0容差；MAT／coded bits／symbols原gate仍執行 |
| Synthetic RX | 重用archive identity-grid模型：TX整數除16後原half-away rounding；RX以1024還原，沒有額外pilot或LLR調整 |
| TBS／rate matching | fresh nrTBS：43032 bits＝5379 bytes；nrPDSCHIndices：G87468、21867 PDSCH RE |
| LDPC | fresh nrDLSCHInfo：BG1、C6、K7744、Zc352、N23232、F544、TB CRC24A、CB CRC24 |
| Decoder | 未改production數值核心、兩條LDPC／CRC、Normalized min-sum、maximum10 iterations；每TB仍獨立新建decoder狀態 |
| 未資格 | HIGH/SCS240來源衍生LOW/SCS30的頻域契約；LOW時間域、ssb_sync10392、priming、live幅度／接收品質皆未驗證 |

Fresh推導見 [DERIVATION](run_001/application_plan/profile/DERIVATION.json)。SSB／DMRS／PTRS頻域相容性沿用 [先前核對](../HELIX_MP4_THREE_CHUNK_AV_HOST_INTEGRATION_001/qam16/REPORT.md) 與其pinned來源，本輪不重跑整套audit。Canonical decoder SHA仍 `7b717c8a8dc474398f18216d26f04e529a5fe3cb1d55cd7452d7c9278e014e30`。

## 2. Framing與兩塊fresh結果

原64-byte wire header、magic／version、header／payload CRC、file ID、wire index、LAST與padding語義保留；**沒有新增offset欄位**。`application.framing_for`核對sealed profile與plan，capacity＝實際TBS bytes−64；count、offset、有效長度與padding由此推導。低階p0 API新增明確 `tb_size` keyword，預設仍QPSK2688／payload2624；不從輸入raw長度猜profile。

| Wire index | Offset | 有效bytes | Padding | TB bytes | Fresh結果 |
|---|---:|---:|---:|---:|---|
| 0 | 0 | 5315 | 0 | 5379 | CB6/6、TB PASS、bytes／SHA／identity exact |
| 1 | 5315 | 2393 | 2922 | 5379 | CB6/6、TB PASS、bytes／SHA／identity exact |

本輪兩份TB、waveform、raw均不同，沒有重標QPSK raw或重用舊decoded答案。來源與hash索引見 [CHUNK_EVIDENCE](CHUNK_EVIDENCE.json)、[SOURCES](run_001/inputs/SOURCES.json) 及各 [JOB_000](run_001/decode/jobs/JOB_000/JOB_RECEIPT.json)／[JOB_001](run_001/decode/jobs/JOB_001/JOB_RECEIPT.json)。

`persistent_decode.prepare_application_inputs`從新synthetic archive／sealed plan建立有限工作清單，無須先有decode答案。共用 [RUN_CONTEXT](run_001/inputs/RUN_CONTEXT.json) 綁定原source manifest、plan、profile與wire indices；SOURCES、WORKLOAD、BATCH_CONTEXT、每筆JOB_RECEIPT及正式handoff均核對同一descriptor。Reference只留在Python解碼後核對，MATLAB jobs只有raw／public PHY／固定配置，沒有reference或原片輸入。

一個MATLAB process、一次16QAM固定初始化、兩次真實decode。Cache鍵包含public／PTRS SHA、完整PHY hash及profile contract SHA；沒有套用QPSK的3-CB配置。兩筆數值／identity／receipt保存後各發布DATA_READY再ACCEPT，批次後產生兩張preview，均COMPLETE。完整程序／stage／stdout／stderr見 [decode batch](run_001/decode/BATCH_RESULT.json)；既有deferred模式的顯示失敗分層保留。

## 3. 正式重組與新的影音驗證

[mp4_postprocess.py](../../scripts/helix_host/mp4_postprocess.py) 新增小範圍persistent handoff：核對共用process退出、worker／adapter source身份、各job的DONE／ACK、DATA_READY／PENDING、CRC／TB SHA及同批context，再將已保存產品彙成原archive格式。後續仍走正式 `execute_run`、`application.assemble`及anti-copy assembler，依wire index重組；assembler只拿decoded TB與sanitized expected metadata，沒有原片路徑。

重建 **7708 bytes**，SHA-256：

`e92bb50c9ec11c912a33efde8b61b5332a52817f46b1fd6595c8f1c19348f7df`

[POSTPROCESS_RESULT](run_001/postprocess_receipts/POSTPROCESS_RESULT.json) 為PASS。新GStreamer1.20.3原生檢查：1.164秒、160×96 H.264、AAC-LC 16kHz mono；**12個distinct video frames、19456 audio samples，兩軌皆EOS**。完整媒體receipt由POSTPROCESS_RESULT指向；未自動播放／輸出到喇叭，人工聽看及A/V同步仍未資格。本片是既有短片功能素材，不是30秒480p展示或增量播放。

## 4. 順帶計時：只有首次與第二筆

| 實測ms | 首筆，5315 bytes | 第二筆，2393 bytes |
|---|---:|---:|
| MATLAB job總計 | 755.883 | 216.055 |
| CE／EQ／PTRS | 418.428 | 138.955 |
| 原nrDLSCHDecoder | 218.802 | 31.109 |
| 獨立LDPC／CRC cross-check | 20.826 | 12.307 |
| TB／channel保存 | 20.470 | 17.531 |
| Python analysis→DATA_READY | 798.847 | 254.019 |
| Deferred preview render | 707.529 | 324.975 |

兩筆有效資料共7708 bytes；首analysis→整批DATA_READY **1.053205s**，有限Host服務率 **58.549kbps**。Decoder批次起點→DATA_READY6.005810s；含啟動、退出與全部preview11.067211s。原生後處理的外層instrumented interval0.333338s，含handoff0.099370s、source validation0.057523s、copy0.001718s、assembly／SHA／native AV0.171467s、final verify0.001519s。上述外層從Python orchestration函式開始計時，不含Python process啟動／import；跨命令人工排程間隔不列入服務率。

[完整時間表](metrics/SUMMARY.md)／[原始時間與來源](metrics/SUMMARY.json) 保存unpack、demap、metrics、receipt、ready／ACCEPT與process觀測。MATLAB初始化0.390763s；純shutdown與未單獨probe項保持N/A。Python monotonic／Java nanoTime各自相減；job包住DSP stages、callback包住job、後處理子階段包在外層，不能重加。

**兩筆只作初步觀察，不稱warm steady-state，也不代表RF goodput或串流能力。** 沒有重跑12-job benchmark或cold baseline，未把QPSK115.350kbps乘二。未改算法／iterations／CRC以追求速度。

## 5. 局部回歸、拒絕與版本界線

- [19項framing／application測試](tests/framing_001/TEST_RESULT.json)：實際低階TB／header／padding／wire-order／anti-copy；QPSK既有三個TB預設pack byte-identical；application resolver／waveform／analysis seams明標mock。
- [10項真實sealed契約測試](tests/real_contract_001/TEST_RESULT.json)：本輪實際profile／inputs可用；錯profile、TBS、gain、重新sealed但錯gain、capacity、reference及profile binding皆拒絕，原產物hash不變。
- [11項handoff測試](tests/POSTPROCESS_CONTRACT_TEST_RESULT.json)：反序wire chunks、缺塊、第6個CB CRC錯誤、identity／profile／context／DATA_READY／worker source錯配拒絕；preview FAILED不抹去decode PASS。Fake資料明標，不計為fresh numerical decode或媒體成功。
- [1項舊QPSK pin guard](tests/QPSK_HISTORICAL_PIN_GUARD.json)：舊plan仍綁舊p0 source SHA，current validator如預期拒絕 `BACKEND_CHANGED`，沒有改寫舊pins或重新資格。QPSK codec相容不等於舊sealed plan已對新版source再次資格。

實際以先前最後修補worker `b237d00b…`為本輪起點，未用前輪量測版代替；新入口／framing／profile source在正式decode前封存於 [PRE_DECODE_SOURCE_IDENTITY](PRE_DECODE_SOURCE_IDENTITY.json)，本輪兩筆16QAM fresh decode直接驗證這份版本，之後無source修補。Canonical backend、production analysis、persistent MATLAB adapter、archive synthetic模型及原live支線均未改；無Host runner重編。必要差異見 [SOURCE_DIFF](SOURCE_DIFF.patch)、[SOURCE_IDENTITY](SOURCE_IDENTITY.json)。

## 6. 可重用操作與停止

本輪依序執行以下命令，所有stdout／stderr已保存；`run_001`已存在，不能重跑／覆寫。未來獲准的Host工作需改為新的明確output root，三階段沿用同一root：

```bash
PYTHONPATH=scripts PYTHONDONTWRITEBYTECODE=1 python3 research/HELIX_MP4_16QAM_APPLICATION_CONTRACT_HOST_INTEGRATION_001/run_integration.py --stage prepare --output-root research/HELIX_MP4_16QAM_APPLICATION_CONTRACT_HOST_INTEGRATION_001/run_001
PYTHONPATH=scripts PYTHONDONTWRITEBYTECODE=1 python3 research/HELIX_MP4_16QAM_APPLICATION_CONTRACT_HOST_INTEGRATION_001/run_integration.py --stage decode --output-root research/HELIX_MP4_16QAM_APPLICATION_CONTRACT_HOST_INTEGRATION_001/run_001
PYTHONPATH=scripts PYTHONDONTWRITEBYTECODE=1 python3 research/HELIX_MP4_16QAM_APPLICATION_CONTRACT_HOST_INTEGRATION_001/run_integration.py --stage postprocess --output-root research/HELIX_MP4_16QAM_APPLICATION_CONTRACT_HOST_INTEGRATION_001/run_001
```

Prepare重用既有輸入影音證據、生成新TB／waveform與synthetic raw；decode使用既有finite worker與deferred preview；postprocess不解碼MATLAB、不發RF。正式原生影音檢查只在新recovered檔執行。執行用量為 **2個generator processes＋1個persistent decode process／2個TB**，RF／board commands／live authorization／retry皆0。

本輪應用整合無未完成blocker。後續多塊live／常駐解碼交接仍須保留authority、capture、stop／cleanup與receipts；16QAM進RF前另需LOW時間域、10392、priming及幅度契約資格。Compiled候選保持HOST_ONLY／live硬關，source-run postprocess保持synthetic-only，本輪不解除限制。

**最終 MP4 Demo：30 秒／480p／有聲／TX7.2x→RX7.2x／逐步支援 16QAM、64QAM／最終即時串流。** 未修改RTL／BOOT／ARM，未整合native M-QAM demapper，未安裝套件或執行XSim、64QAM、ARQ、串流播放器、參數sweep。Roadmap／交接已更新；[RESULT](RESULT.json) 封存後停止。
