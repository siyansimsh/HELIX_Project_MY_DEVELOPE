# HELIX_MP4_THREE_CHUNK_AV_HOST_INTEGRATION_001

2026-10-16，Asia/Taipei。**`MP4_THREE_CHUNK_AV_HOST_READY`／`LIVE_NOT_EXECUTED`**。

三塊有聲素材已完成既有 generator → synthetic RX7.2x → 固定 MATLAB fresh decode → 正式獨立 postprocess → 原生影音自動解碼。這是短片功能驗證；人工看到影像、聽到聲音仍待 operator 回報，並未完成持續收發或即時串流。原兩塊 RF 成果直接沿用，沒有重跑。

**最終 MP4 Demo：30 秒／480p／有聲／TX7.2x→RX7.2x／逐步支援 16QAM、64QAM／最終即時串流。** 約30秒取代原約60秒。固定 exact4.900GHz、BW_LOW、SCS30、n_re=145、初期490/1024，從QPSK baseline推進；最終須在完整檔案尚未收到時開始播放並持續接收。

## 1. 三塊有聲影片與重建證據

原檔及 [recovered.mp4](postprocess/application/assembly_20261015T201549_720820/recovered.mp4) 都是 **7,708 bytes**，SHA-256：

`e92bb50c9ec11c912a33efde8b61b5332a52817f46b1fd6595c8f1c19348f7df`

素材為H.264 constrained-baseline、160×96、AAC-LC／16kHz／mono／660Hz提示音，container duration **1.164 s**。實際解碼12個不同畫面、19,456個非零audio samples，兩軌均到EOS。影片metadata宣告25fps，但12個frame的PTS間隔約100ms，觀察平均約9.967fps；不將metadata當實際cadence。音訊原始長度1.1s，解碼樣本含codec padding。這些規格僅屬smoke fixture，不能移作480p正式影片設定或影音同步驗收。

| Wire index | Offset | 有效application bytes | Header／padding bytes | TB bytes | Fresh CB／TB CRC／identity |
|---|---:|---:|---:|---:|---|
| 0 | 0 | 2,624 | 64／0 | 2,688 | 3/3／PASS／PASS |
| 1 | 2,624 | 2,624 | 64／0 | 2,688 | 3/3／PASS／PASS |
| 2 | 5,248 | 2,460 | 64／164 | 2,688 | 3/3／PASS／PASS |

實際fresh decode順序為 **[2,0,1]**；assembler依header wire index及與plan核對的offset重組為[0,1,2]，不依到達次序串接。Offset由wire index與capacity推導，並非額外的header欄位。三份decoded TB各自與對應prepared TB逐byte／SHA相同，reference只在解碼完成後比較，未作decoder輸入。

| Index | Decoded TB SHA-256 |
|---|---|
| 0 | `ac479fdec39650a72f8fdafe51adc7f88a6db411121edcbb2249b7576e4bb9b4` |
| 1 | `aec55227dfc789e11ef6618ff6913bf0bf954b81633bf0701796a6ffd4d54d13` |
| 2 | `aa58c8fe1694825e979032ea34c7ef77b3baecf927aa5650885f47dbb319734d` |

完整TB、waveform、RX raw、run context、fresh MATLAB exit與receipts關聯見 [application plan](application_plan/plan.json)、[各塊decode receipts](offline_run/CHUNK_RECEIPTS.json)、[正式postprocess receipt](postprocess_receipts/POSTPROCESS_RESULT.json)、[原生媒體receipt](postprocess/application/assembly_20261015T201549_720820/output_media.json)。每個waveform與raw皆97,440 bytes，三者身分各異。

## 2. 可重用排程、入口與fail-closed檢查

新增 [mp4_multichunk.py](../../scripts/helix_host/mp4_multichunk.py)，從合法sealed application plan取得有限N、每塊TB／waveform／有效長度與身分，產生獨立context；沒有將常數2改成3。保留每塊 **1 priming＋1 measured**、原completion barrier、cleanup要求、CB/TB CRC、身分stop gate與no-retry；提出的預算為N／2N／2N／N，**不構成live authorization**。

正式 [mp4_postprocess.py](../../scripts/helix_host/mp4_postprocess.py) 新增 `--source-run`＋`--source-plan`，沿用原assembler及verify；以 [native_media.py](../../scripts/helix_host/native_media.py) 呼叫已安裝的GStreamer進行雙軌解碼，不啟動顯示或喇叭。舊 `--source-batch` 路徑及其三個核心函式原文保留，見 [legacy preservation](postprocess_tests/LEGACY_PRESERVATION.json)。目前新source-run入口明確限synthetic provenance，未將它冒充live接收入口。

驗證：排程及stop gates **16/16**；原生影音、CLI與路徑保護 **11/11**；缺塊、CB CRC fail、attempt identity錯配、合法header CRC但file ID錯配、合法payload CRC但內容錯配 **5/5拒絕**，均未發布成功檔案。證據：[scheduler](scheduler_tests_release/RESULT.json)、[media/path](postprocess_tests/validation_001/RESULT.json)、[negative](postprocess_tests/negative_001/RESULT.json)。

舊Bridge的Python child與C++ runner都固定原兩塊，因此另補 [mp4_bridge_schedule.py](../../scripts/helix_host/mp4_bridge_schedule.py)：由同一sealed schedule產生N份原child schema plans及RUNNER_SPEC，隔離編譯Host C++ successor，將chunk index／plan hash改由spec N驗證。**實際新binary按[2,0,1]接受三份plan並產生ACQUISITION_CONFIG，含chunk2**；source schedule、application plan、context、TB、waveform及有限budget都綁hash。原ApplicationHardware／acquire／cleanup、barrier core及base原文保留，舊140/140 runtime pins相符。只改Host plan接入，不是FPGA或ARM firmware build。

[Bridge tests](bridge_adapter/tests_001/RESULT.json) **11/11**通過：三塊實際compiled offline-layout、越界／budget／waveform竄改拒絕、live入口硬拒；另以明標mock callback檢查整批CRC／identity stop及no retry。Mock不替代第1節三次真實fresh decode。新候選 **HOST_ONLY、live mode硬關閉**，完成多塊來源與編譯介面的離線接入，尚未資格三塊live acquisition／live後處理。保留初版candidate_001及其Boost JSON數字字串解析失敗，修正adapter後的正式候選為 [candidate_002](bridge_adapter/candidate_002/BINDING.json)，沒有覆寫舊source／binary／失敗紀錄。詳細差異見 [C++ successor patch](bridge_adapter/candidate_002/SOURCE_DIFF.patch)。

來源差異見 [SOURCE_DIFF.patch](SOURCE_DIFF.patch) 與 [SOURCE_IDENTITY.json](SOURCE_IDENTITY.json)。正向三塊實驗使用原 [schedule](schedule/SCHEDULE.json)；review後僅增加schedule output不得落入sealed plan的保護，保存 [原source](source_before_guard_fix/mp4_multichunk.py) 與新 [release schedule](schedule_release/SCHEDULE.json)，16項release checks通過。未因這個路徑保護重跑既有numerical結果。首次sandbox MATLAB準備失敗留於 `failed_prepare_sandbox_001/`；後續原生Host執行成功，未將失敗紀錄覆寫成PASS。

操作入口如下，須從repository root執行。這些是可重用命令範本，輸出必須為新目錄；本輪結果已完成，不應照抄重跑既有結果。新素材prepare沿用原 `application.prepare`，本輪的 [prepare_application.py](prepare_application.py) 只重用已保存的input媒體receipt。

```bash
PYTHONPATH=scripts python3 -m helix_host.mp4_multichunk schedule \
  --plan "$APPLICATION_PLAN" --output "$NEW_SCHEDULE_ROOT" \
  --order 2,0,1 --max-chunks 3
PYTHONPATH=scripts python3 -m helix_host.mp4_multichunk synthetic \
  --schedule "$NEW_SCHEDULE_ROOT/SCHEDULE.json" --output "$NEW_SYNTHETIC_ROOT"
PYTHONPATH=scripts python3 -m helix_host.mp4_postprocess \
  --source-run "$NEW_SYNTHETIC_ROOT" --source-plan "$APPLICATION_PLAN" \
  --output "$NEW_POSTPROCESS_ROOT" --receipt-dir "$NEW_RECEIPT_ROOT"
```

`--order`可省略使用wire順序；`--max-chunks`是本次有限上限，N由plan取得。此處3僅是本輪實驗限制。原生播放器已確認為 `/usr/bin/totem`，operator可執行：

```bash
/usr/bin/totem research/HELIX_MP4_THREE_CHUNK_AV_HOST_INTEGRATION_001/postprocess/application/assembly_20261015T201549_720820/recovered.mp4
```

Bridge的Host-only接入命令範本（同樣要求新output；本輪已完成，不重建既有候選）：

```bash
PYTHONPATH=scripts python3 -m helix_host.mp4_bridge_schedule prepare \
  --schedule "$NEW_SCHEDULE_ROOT/SCHEDULE.json" --output "$NEW_BINDING_ROOT"
PYTHONPATH=scripts python3 -m helix_host.mp4_bridge_schedule build \
  --binding "$NEW_BINDING_ROOT/BINDING.json"
PYTHONPATH=scripts python3 -m helix_host.mp4_bridge_schedule offline-layout \
  --binding "$NEW_BINDING_ROOT/BINDING.json" --wire-index 2 \
  --output "$NEW_LAYOUT_ROOT" --run-id HOST_ONLY_C2_LAYOUT
```

本輪未自動播放；喇叭輸出、人工聽看、實際A/V skew皆NOT_RUN／N/A。原4,193-byte無聲片已有使用者人工影像確認，與新有聲片分別記錄。

## 3. Host decoder latency：固定品質的量測

使用既有兩份**實際live raw**，本輪只在Host重新decode。3個MATLAB processes、4次decode，**4/4 CB/TB CRC及decoded TB SHA exact**。MATLAB R2025b Update4／5G Toolbox；兩條LDPC驗證路徑、Normalized min-sum、maximum10 iterations均保留。隔離backend copy只有22個計時probes，移除probes後與原backend byte-exact，production decoder未改。完整 [PERFORMANCE_SUMMARY](performance/PERFORMANCE_SUMMARY.json)、[instrumentation diff](performance/INSTRUMENTATION.patch)。

下表單位ms。C0在cold與warm時是同一份raw；warm first C1為同process第一塊，warm C0是第二塊。

| 階段 | Cold C1 | Cold C0 | Warm first C1 | Warm second C0 |
|---|---:|---:|---:|---:|
| RX grid unpack／input | 4.340 | 4.576 | 4.271 | 1.806 |
| Channel estimation／EQ／PTRS | 376.982 | 388.426 | 371.222 | 125.900 |
| PDSCH demapping | 46.767 | 47.892 | 46.513 | 3.908 |
| nrDLSCHDecoder | 197.048 | 206.092 | 206.172 | 28.132 |
| 獨立LDPC／CRC cross-check | 19.985 | 20.224 | 19.705 | 15.263 |
| Metrics | 20.987 | 19.755 | 19.455 | 4.080 |
| Decoded TB／channel products保存 | 19.972 | 19.198 | 19.767 | 16.319 |
| 整個packet處理（含少量其餘流程） | 691.958 | 709.883 | 690.855 | 199.586 |

| Process範圍 | Cold C1 | Cold C0 | 一個process連續C1→C0 |
|---|---:|---:|---:|
| 啟動至driver ready之觀測區間，s | 3.4499–3.4552 | 3.5277–3.5328 | 3.3895–3.3947 |
| Decoder初始化／參數載入，s | 0.3430 | 0.3084 | 0.2996（一次） |
| Backend總處理，s | 1.0366 | 1.0196 | 1.1917 |
| 整個MATLAB process wall，s | 9.0990 | 9.2024 | 9.0928 |

兩塊逐次啟動共 **18.3014 s**，同process共 **9.0928 s**，此樣本約2.01×改善。Packet包含其上列子階段，backend包含初始化及packets，不能再把各層總計相加。Backend summary保存約0.00066–0.00094s。Process外圍餘額包括啟動、driver、receipt與結束，**純shutdown時間N/A**，不能全歸給shutdown。正式Python analysis／plot／receipts與RF acquisition未在這個stage benchmark執行，分項N/A。Cold指新process／preferences，不代表冷OS cache；warm僅一個第二塊樣本，尚無持續steady-state分布。

P0獨立postprocess另量到：source gate6.009ms、archive copy6.602ms、assembly＋SHA＋native AV139.152ms、發布檔驗證1.554ms，active stages合計153.317ms。其中native discovery43.736ms、decode-to-EOS＋cleanup20.110ms已包含於assembly階段，**不可再次加總**。本次主要瓶頸是每塊process生命週期；warm演算法內最大的stage是CE／EQ／PTRS。最小改善優先為常駐或有限batch MATLAB，保留現有演算法及雙重CRC。

## 4. 30秒／480p／有聲影片的throughput budget

完整公式、分母與假設見 [THROUGHPUT_BUDGET.json](THROUGHPUT_BUDGET.json)。**最終fps、影像／音訊codec、碼率、封裝與buffer尚未選定**，須以480p品質與持續處理能力決定。以下是影音加封裝的總碼率情境，不表示某碼率已足夠呈現480p。

| 總碼率，decimal kbps | 30秒估計容量，bytes | QPSK chunks | 必要有效goodput，kbps | 示意25%餘裕，kbps |
|---:|---:|---:|---:|---:|
| 64 | 240,000 | 92 | 64 | 80 |
| 128 | 480,000 | 183 | 128 | 160 |
| 256 | 960,000 | 366 | 256 | 320 |
| 512 | 1,920,000 | 732 | 512 | 640 |

容量=`ceil(total_mux_bps×30/8)`；chunk數=`ceil(bytes/2624)`。25%是設計情境，未驗證為足夠餘裕；目前schedule預設上限256，未來若選較大檔案須明確設定有限上限，不能自動擴張RF額度。

實測可推的Host服務速率（均非PHY或live goodput）：

- 三塊7,708 bytes／(27.0274s fresh decode序列＋0.1533s後處理active time)：**2.269 kbps**，不含generator、命令間idle、RF或播放。
- 舊兩塊有效4,193 bytes／process wall：分別啟動 **1.833 kbps**，共用process **3.689 kbps**。
- warmed C0有效2,624 bytes／packet-only0.199586s：**105.18 kbps**，只是一個packet的服務速率，排除初始化、process外圍、Python、RF與media，不能宣稱持續goodput。

若暫用該warm packet時間線性外推，92／183／366／732塊的packet-only成本為18.36／36.52／73.05／146.10s；含已量到的一次process生命週期後約27.06／45.22／81.74／154.79s。這只是後續實驗預算，並非長序列實測；尚未加入RF、production Python analysis與媒體驗證，不能因64kbps情境低於30秒就判定即時可行。**真正effective application goodput N/A**，尚未取得新流程端到端成功交付時間。提高QAM每TB容量仍不能消除process啟動成本。

## 5. 16QAM實際能力與阻塞

完成一筆 **`16QAM_ISOLATED_GAIN_CANDIDATE_NUMERICAL_ROUNDTRIP_PASS`**。原MAT到TX text量化有48,110／48,720個components不符；整個grid在原rounding前乘 **sqrt(5)/3** 後與pinned text **48,720／48,720 exact**，保留golden gate。隔離generator候選產生新payload，送既有synthetic RX模型，再由**未修改的production decoder**解碼，5,379-byte TB **CB6/6、TB PASS、SHA exact**。原16個source hashes均未變。

| 項目 | 本輪結論 |
|---|---|
| TBS／rate matching／LDPC | MATLAB推導43,032bits＝5,379bytes，G=87,468、BG1、C=6、K=7,744、Zc=352；保持490/1024、RV0、1layer |
| Application容量 | 若保持64-byte header，候選為5,315bytes，約2.02553×QPSK；現行HLXAPPV1仍固定2,688／2,624，尚未整合 |
| BW_LOW／同步 | 原catalog為HIGH／SCS240；SCS240→30的PDSCH、DMRS、PTRS indices／symbols相同，SSB來源一致；仍未驗證LOW時間域／ssb_sync10392／priming |
| Host demapping | RX7.2x輸出grid，由Host的參數化CE／MMSE／PTRS／nrPDSCHDecode／soft LLR解碼；native FPGA QPSK-only不直接限制此路徑 |
| 正式gate | **BLOCKED_UNCHANGED**；local candidate gate PASS只屬明列gain候選，並非production resolver／MP4／live已支援 |
| 品質與速度 | CB數3→6，decoder成本須實測；高階星座需額外接收品質。未量到16QAM application goodput、EVM門檻或RF增益 |

完整來源／量化模型／合約／hash／候選差異見 [16QAM REPORT](qam16/REPORT.md)、[FINAL_EVIDENCE](qam16/FINAL_EVIDENCE.json)。下一個16QAM任務應版本化profile gain並由實際TBS導出framing／padding／offset，完成MP4 synthetic與negative tests，之後才另案處理LOW同步及有界RF資格。64QAM留待16QAM路徑成立後，以其實際TBS與量化契約重新驗證，不以容量直接乘三代替驗證。

## 6. 真正串流的後續路徑與停止點

維持可靠QPSK file-transfer baseline，依序推進有限多塊連續收發、persistent decode、bounded TX/RX queues、validated media segments、媒體buffer，再接GStreamer原生播放。封裝需支援增量取得初始化資訊與後續片段（例如經驗證的fragmented MP4），保存audio/video PTS／DTS；完整檔案收完再啟動播放器不算即時串流。Bounded重傳及錯誤恢復留待另輪授權與設計，既有CRC、identity、stop gate與RF額度不得移除。

後續須統一monotonic時間量測：有效媒體bytes／端到端elapsed、Host decode throughput、第一筆acquisition enqueue至首次實際播放的startup latency、buffer bytes／可播duration、underflow次數與時間、stall次數與時間、audio-video播放時間差、連續不中斷播放長度。Buffer預算=`total_mux_bps×buffer_seconds/8`，秒數待實際到達抖動與延遲目標決定。

**下一筆優先Host實驗：固定decoder的有限persistent MATLAB候選**，使用本輪保存raw、逐塊獨立receipts與CRC／identity gate，比較相同輸入的每塊與整批耗時，補量Python外圍及較長warm序列，不降解碼品質。下一筆RF若選此有聲片，須先完成上述successor的live執行與postprocess交接資格、source／context／observer／session／finite-budget審查，再獲新授權；有限候選預算為3 processes／6 TX reservations／6 triggerTX／3 triggerRX、0 retry，不能直接執行本輪硬關live的binary。本輪沒有建立或消耗授權。

本輪board commands、RF TX、live acquisition、live authorization建立、retry皆 **0**；未連接ZCU208，未修改RTL／BOOT／ARM firmware，未安裝套件，未啟動XSim／全面campaign。最終收據見 [RESULT.json](RESULT.json)，artifact索引見 [CHECKSUMS.sha256](CHECKSUMS.sha256)；MATLAB preferences／cache不納入交付索引。完成後停止，等待下一輪工作或RF授權。
