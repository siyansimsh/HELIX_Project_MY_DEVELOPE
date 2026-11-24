# HELIX 現行目標與下一步

## 2026-11-24 主線：ISAC 整板 timing 收斂（Claude Code 接手）

**目前主線是 `HELIX_REALTIME_SISO_ISAC` 的整板 timing；已收斂到候選版本，尚未升格、未上板。** 11-11 的 MP4 正式影片路線保留於下方，不在這條主線上推進。

- 參考版本仍是 routed `20656f34…`（16 setup／10 recovery，WNS／TNS −2.052／−28.177 ns）。
- 從 RTL 完整重建的候選 `rtl_rebuild_004` final.dcp：WNS +0.001 ns，setup／hold／recovery 違例 0。HPM1 `startup_armed` 加兩級同步器後 CDC-1 消失；約束 A–E 段與 post-route phys_opt 處理其餘違例。固定表、BRAM66、692 列 bank 紀錄與 20656f34 身分相同，mailbox／PFS 順序 XSim 816／816 通過。
  - 註（2026-11-25）：「從 RTL 完整重建」實際上只重新綜合了 HPM1 子 DCP；其餘 116 個子 DCP 沿用 Codex 的既有產物（link／opt／BRAM match 照原流程重做），見 SUBDCP_PROVENANCE_001.md。
- 新出現 CDC-7（HPM1 `ctrl_reset_event/PRE`），分析建議 waiver，等待決定。
- 下一步：CDC-7 決定 → final.dcp 升格審查（使用者確認）→ 之後才討論 bitstream 與上板；上板、部署、RF 仍須當次授權。

細節見 [ISAC 整板 timing 審查](../HELIX_REALTIME_SISO_ISAC/docs/RX_BOARD_TIMING_REVIEW.md) 文末「RTL 完整重建（rtl_rebuild_004）」與 [決策紀錄](../HELIX_REALTIME_SISO_ISAC/docs/DECISIONS.md)。

> 註（2026-11-25）：「從 RTL 完整重建」實際上只重新綜合了 HPM1 子 DCP；其餘 116 個子 DCP 沿用 Codex 的既有產物（link／opt／BRAM match 照原流程重做），見 SUBDCP_PROVENANCE_001.md。

## 2026-11-11 最新主目標與正式影片入口

**主目標已切換為正式 30 秒 MP4 端到端傳輸。固定順序：conducted 驗證 → 同一影片 OTA 穩定傳輸 → 教授 demo → sensing。**

使用者已選定既有 47 塊湖景：30.058 秒、854×480、12 fps、有聲、121,772 bytes；SHA-256 `1929b0f358fbd05362425c64b69316e543b1b7490201462683941558b54ae19b`。不換片、不剪輯、不轉碼。

正式入口為 [helix-p3-mp4](../research/HELIX_P3_MP4_30S_CONDUCTED_PREP_20261111_001/helix-p3-mp4)，狀態 **P3_FORMAL_30S_CONDUCTED_ENTRY_READY_NOT_RUN**。已完成 47 塊離線封裝／重組 SHA、47 個實際 native 設定路徑、17 項新入口測試；本輪無板卡存取／RF／新正式 campaign 或 RF claim。一次完整影片 47 acquisition／94 TX／47 RX；兩次 94／188／94，皆 0 retry／0 ILA。見[操作命令](../research/HELIX_P3_MP4_30S_CONDUCTED_PREP_20261111_001/OPERATOR_COMMANDS.md)及[最終收據](../research/HELIX_P3_MP4_30S_CONDUCTED_PREP_20261111_001/FINAL_RESULT.json)。

已完成的短片與控制診斷封存於 `results/p3_diagnostic_20261111_001`：P3 真實 session `P3_20261111_2005`，6/6 完整接收與 CRC／TB SHA 通過。此成果只代表 7,708-byte 短片，不代表正式長片 conducted／OTA 通過。短片與 25 ms 診斷不再追加測試。既有 P3 BOOT 與 timestamp adapter 不變；`results/p3_comparison_20261111_003/p3_campaign` 永久保持 STOP，不補跑。

下一步為正式影片的現場確認與另一次 RF 授權；本文件不構成 RF 授權。正式影片通過後才進入同片 OTA，不因準備完成而宣告穩定傳輸。

## 以下為較早的歷史交接／規劃（狀態以上方最新紀錄為準）

2026-11-11 目前入口：**[P3 雙版本 live entry `P3_LIVE_ENTRY_READY_NOT_RUN`](HELIX_P3_CURRENT_HANDOFF_20261111.md) 已完成離線準備；沒有 BOOT 重建、部署、板卡存取、RF、ILA 或 decoder 執行。** 11/10 整板候選為 `P3_INTEGRATED_BUILD_READY_NOT_DEPLOYED`，仍未部署；兩筆 E1 CRC FAIL 根因尚未由此候選確認。

2026-11-10 P3 離線固定回歸完成：原版 S3 重現已知缺陷，修正版 S0～S3 共 24/24、有限控制測試 9/9，狀態 `P3_OFFLINE_FIX_VALIDATED_NOT_DEPLOYED`。之後整板建置與 11/11 live-entry 準備狀態見[目前交接](HELIX_P3_CURRENT_HANDOFF_20261111.md)。

2026-11-10 先前中斷紀錄：P3 第一批主機模擬停止時沒有完成收據或可接續的 checkpoint，中止原因未確認。部分 trace 與機器收據仍留在本機研究目錄，未納入 Git 發布。使用者同意後，五組以相同刺激在新目錄重跑並完成；**目前狀態以上方最終紀錄為準**。

2026-11-09 目前工作入口：**E1 正式結案；P1 兩筆 CRC 故障離線分析完成，狀態 `E1_CLOSED／P1_OFFLINE_COMPLETE`。** E1 固定 18 acquisition／36 TX／18 RX 已完成，10→20→10 dB 完整接收為 6/6→0/6→6/6；10 dB 下 10 PASS、2 CRC FAIL。原始證據與候選身分以 SHA 清單封存，不再重跑 E1；摘要見[目前交接](HELIX_P3_CURRENT_HANDOFF_20261111.md)。

P1 已比對兩個 FAIL 與同 payload PASS，涵蓋全部 12 筆 10 dB capture：共同特徵為局部非中心功率下降，A′10 C1 後段功率恢復仍有內容錯誤；兩筆 FAIL 的 measured Host-PCAP 最大 gap 為 287／300 µs，十筆 PASS 為 5～208 µs。這是 Host 時序關聯，未宣告實板 TX FIFO 根因。下一個具體修補分支為 P3 隔離 TX 供料修補；B20 無資料另由 P2 唯讀邊界設計承接。**11/09 P1 輪只有保存資料分析，當時 P2／P3／E3／E4 尚未執行，沒有新增 RF 或板卡命令；後續 P3 狀態以上方 11/10 紀錄為準。**

2026-11-08 歷史候選交付紀錄：E1 隔離可執行候選當日完成，狀態 `E1_ENTRY_READY_LIVE_NOT_RUN`。同一 binary 支援 A10→B20→A′10、固定 18 acquisition／36 TX／18 RX／0 retry；前後 RFDC 首讀保存與停止機制及離線測試已交付。當日沒有 RF／板卡命令／BOOT 或 production RTL 修改；摘要與後續結案狀態見[目前交接](HELIX_P3_CURRENT_HANDOFF_20261111.md)。

**E2 已完成，不再列為待執行事項。**原四組結果保留：S0／S1／S2 通過，S3 的 400 µs 注入重現 upsample FIFO 空讀後重播樣本；未認領歷史實板 C2 根因。本輪不重跑 E2、不追加 gap 掃描，也不自動展開 E3／E4。摘要見[目前交接](HELIX_P3_CURRENT_HANDOFF_20261111.md)；以下較早規劃保留其原日期與歷史範圍。

2026-11-05 展示目標更新：依操作者最新決定，畢業 MP4 展示固定 **QPSK、約 30 秒／480p／有聲、完整檔案收到並通過 CRC／SHA 後自動播放**；以原生終端機自行操作，不依賴 Codex。高階 QAM 與邊收邊播不列本階段畢業展示的必要條件。新湖景為 63 塊，已完成 Host 離線解碼／重組與入口設定驗證，長片 OTA 尚未執行；[操作指令與現況](../tools/helix_mp4_file_demo/README.md)。以下保留 10 月規劃與歷史階段成果，當中的高階 QAM／即時串流終點由本段最新決定取代。

同日補充等待時間目標：從操作開始到播放希望 **1～2 分鐘**。新增 47 塊壓縮湖景及省去逐塊 ILA 的展示候選，保留 QPSK 原生收發與完整 CRC／SHA；47 塊 Host fresh decode／重組通過，長片 OTA、無 ILA 的穩定性與 ≤120 秒均尚未實測。[精簡入口與操作指令](../tools/helix_mp4_file_demo/FAST_DEMO.md)。

更新：2026-10-19（Asia/Taipei）。近期先推進 TX7.2x→RX7.2x→Host 的 MP4 應用，正式展示長度由約60秒更新為約30秒。階段性成功保留其實際範圍，完成比例與日期暫不推定。歷次實板狀態見 [目前交接](HELIX_BATCH_A_CURRENT_HANDOFF.md)，最新16QAM live結果見 [RF補充報告](../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/LIVE_RESULT_SUPPLEMENT.md)，Host準備見 [16QAM BW_LOW live adapter REPORT](../research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/REPORT.md)，前輪數值成果見 [16QAM application整合 REPORT](../research/HELIX_MP4_16QAM_APPLICATION_CONTRACT_HOST_INTEGRATION_001/REPORT.md)，承接 [deferred preview](../research/HELIX_MP4_DEFERRED_PREVIEW_HOST_QUALIFICATION_001/REPORT.md)、[有限persistent MATLAB資格](../research/HELIX_MP4_PERSISTENT_MATLAB_HOST_QUALIFICATION_001/REPORT.md) 與 [三塊有聲整合](../research/HELIX_MP4_THREE_CHUNK_AV_HOST_INTEGRATION_001/REPORT.md)。

## 四項交付目標

| 方向 | 已有起點與目前缺口 | 下一步與最終驗收 |
|---|---|---|
| MP4 demo 與即時串流 | 原QPSK RF與三塊有聲Host成果保留；persistent／deferred preview已接入。新版16QAM profile完成同一7,708-byte有聲片兩塊Host-only fresh decode、SHA exact重建及原生AV解碼。10/19 23:17於10 dB完成原Chunk0單次實際RF接收＋persistent fresh CB6/6／TB CRC／identity／SHA PASS；20 dB no-data保留。23:33原Chunk1單筆完整收包但fresh CB0/6／TB CRC FAIL，已停止、0 retry；兩塊live重組／原生影音、人工聽看與穩定持續接收仍待完成 | 約30秒／480p／有聲，固定TX7.2x→RX7.2x，QPSK→16QAM→64QAM；完整檔案尚未收完即播放，持續接收，以goodput、startup、buffer／underflow、stall、A/V sync與continuous duration驗收 |
| Conducted 總 campaign | RX7.3 A01／RX8 A02 各有指定邊界 PASS_ONCE；RX8 A02 實際為 30 dB。完整矩陣與所有目標的最終版本回歸尚未完成 | 保留 RX6／RX7.2x／RX7.3／RX8 主要範圍，RX7.2 optional、RX7.1 不自行納入。固定有限目標矩陣與每個 split 的輸出驗收；能力、缺 fixture／parser、實測結果分欄。目標內未實作項保持待開發／整合，最終全部在定義條件下通過 |
| 穩定 OTA 通訊 | 歷史 2.4 GHz RX7.2x 有小樣本成功；不能移作目前 exact4.900GHz 版本的穩定性證據 | 從同一 RX7.2x PHY 建立天線、距離、方向與場景明確的有界基準，再做應用資料、影片及串流；使用 OTA 自己的接收分母、CRC、有效吞吐及中斷量測 |
| 基本 HELIX sensing | RX7.2x grid／Host CFR 有可重用資料路徑；多筆時間／相位對齊及場景感測未驗收 | CFR→CIR、必要的 LOS／CFO 對齊與多筆時序資格，接續靜態／動態場景對照。Doppler 須有 cadence、相位與掉包處理依據；UAV micro-Doppler 不自動列首版必要條件 |

OTA 是獨立交付成果。總 campaign 不作 MP4、單一合格配置 OTA 與 sensing Host 準備的共同前置條件；即時串流也不作基礎 sensing 的前置條件。通訊／capture PASS、應用交付與平台總驗收分開計算。

## MP4最終要求

**最終 MP4 Demo：30 秒／480p／有聲／TX7.2x→RX7.2x／逐步支援 16QAM、64QAM／最終即時串流。**

| 項目 | 固定方向／待選條件 |
|---|---|
| RF／PHY baseline | exact4.900GHz、BW_LOW、SCS30、n_re=145、490/1024、TX7.2x→RX7.2x→Host |
| Modulation | QPSK baseline → 16QAM → 64QAM，按實際TBS推導容量，逐階段驗證 |
| 媒體 | 約30秒、480p、動態影像＋音訊；本輪1.164秒短片只驗功能 |
| Codec／fps／bitrate／封裝／buffer | 由實際持續吞吐與480p品質測試選擇，目前UNSELECTED；不可假定480p固定碼率 |
| 播放／驗收 | Ubuntu原生框架優先；邊收邊播，量測有效goodput、Host decode throughput、startup latency、buffer occupancy／underflow、stall、A/V同步、連續播放長度 |

## 本次完成與下一筆有界工作

既有 `HELIX_MP4_THREE_CHUNK_AV_HOST_INTEGRATION_001`：**MP4_THREE_CHUNK_AV_HOST_READY／LIVE_NOT_EXECUTED**。可重用有限N排程從合法application plan取身分，[2,0,1]三塊各fresh decode通過，再以正式獨立postprocess按wire index重組7,708 bytes；缺塊／CRC／identity錯配均拒絕發布。原生影像與音訊到EOS，人工播放及A/V同步尚未驗收。本輪直接沿用，未重做影音資格化。舊兩塊 [正常操作說明](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_POSTPROCESSING_AND_DEMO_CLOSEOUT_001/DEMO_OPERATION.md) 的適用範圍保留，不能直接拿舊授權或兩塊runner執行新三塊plan。

隔離Bridge successor已將child plan／compiled Host runner的chunk數與身分綁到新schedule，實際offline-layout接受三塊（含chunk2），11/11介面與拒絕測試通過；原acquisition／cleanup不變。此候選明確硬關live，僅完成Host接入，尚須下一輪live交接資格與新授權。

上一輪P1用保存live raw量測同兩塊：逐塊新啟MATLAB **18.3014s**，一個process連續處理 **9.0928s**；第二塊packet-only **0.1996s**。4/4 CRC及bytes不變，尚非持續steady-state或RF throughput。既有本機 throughput budget 提供30秒影音總碼率64／128／256／512kbps情境，各需92／183／366／732個QPSK chunks；情境不保證480p品質，最終碼率仍待選。

前輪 `HELIX_MP4_PERSISTENT_MATLAB_HOST_QUALIFICATION_001`：**MP4_PERSISTENT_DECODE_HOST_OFFLINE_PASS／LIVE_NOT_EXECUTED**。三份synthetic＋兩份live保存raw組成明列12-job清單，固定配置初始化一次、12次真實decode，36/36 CB、12/12 TB CRC／bytes／identity PASS，reference只作後驗證。原DSP、兩條LDPC／CRC路徑、maximum10 iterations及每TB新建decoder物件保留；正式Python分析／preview／receipt也納入計時。23項worker介面負測及一筆真實截短raw例外停止測試通過，沒有自動restart／retry。

12筆含重播共27,831有效bytes：整批15.6174s，服務速率14.256kbps；後續11筆MATLAB job median124.846ms、正式Host服務median465.240ms，後續序列39.264kbps。這是有限保存資料重播，非新RF／媒體傳輸或live goodput。正式路徑最大warm成本為每筆preview約299.821ms，MATLAB內CE／EQ／PTRS median86.957ms。詳細分母及分布見 [時間表](../research/HELIX_MP4_PERSISTENT_MATLAB_HOST_QUALIFICATION_001/metrics/SUMMARY.md)；舊cold baseline直接引用，沒有重跑大批baseline。

16QAM先前找到整grid gain=sqrt(5)/3的量化模型，48,720/48,720 components與pinned text exact，見 [隔離16QAM契約](../research/HELIX_MP4_THREE_CHUNK_AV_HOST_INTEGRATION_001/qam16/REPORT.md)。本輪已透過明確版本化profile完成application接入；原legacy resolver／catalog保持BLOCKED_UNCHANGED，沒有靜默替換QPSK或通用QAM gain。LOW／10392同步及live仍未資格。Native FPGA的QPSK-only限制不能直接套用Host demapping，亦不能據此宣稱高QAM已完整支援。

前輪 `HELIX_MP4_DEFERRED_PREVIEW_HOST_QUALIFICATION_001`：**MP4_DEFERRED_PREVIEW_HOST_OFFLINE_PASS／LIVE_NOT_EXECUTED**。沿用相同12-job順序，每筆fresh decode、CRC／TB bytes／chunk identity皆PASS。新增局部 `--preview-mode deferred`，必要結果與receipt保存後發布各筆DATA_READY並ACCEPT；整批DATA_READY在最後ACK後、MATLAB退出及有限批次繪圖前發布。12張圖皆COMPLETE，PENDING／COMPLETE／FAILED與數值結果分層；immediate預設相容模式保留，未改原analysis、MATLAB adapter或DSP。

後續11筆已驗證資料可交付時間median **142.234ms**，warm序列服務率 **115.350kbps**（25,207有效bytes，至整批DATA_READY）；前輪含inline preview的receipt端點median465.240ms／39.264kbps。整批資料於 **7.870s** 可用；含退出、全部preview的wall **15.640s**，前輪15.617s，總工作量並未因延後繪圖而消失。不同日期負載與舊環境紀錄有限，數據是實測端點比較，不是中位數相減或RF goodput；完整邊界見 [新時間表](../research/HELIX_MP4_DEFERRED_PREVIEW_HOST_QUALIFICATION_001/metrics/SUMMARY.md)。

前輪 `HELIX_MP4_16QAM_APPLICATION_CONTRACT_HOST_INTEGRATION_001`：**MP4_16QAM_APPLICATION_CONTRACT_HOST_PASS／LIVE_NOT_EXECUTED／BW_LOW_TIMING_LIVE_UNVERIFIED**。新 `HELIX_RX72X_16QAM_GRID_GAIN_V1` 明確封存整grid量化gain與來源、先乘16384及sqrt(5)/3再原rounding／saturation／packing；fresh nrTBS／nrDLSCHInfo確認43032 bits／5379 bytes、BG1／C6／K7744／Zc352、G87468。HLXAPPV1 header仍64 bytes，capacity由實際TBS推得5315；7,708-byte片生成兩塊5315／2393 bytes，offset0／5315、padding0／2922。

兩份新16QAM raw經一次固定初始化、兩次persistent fresh decode：12/12 CB、2/2 TB CRC／TB bytes／SHA／chunk identity PASS，DATA_READY在ACCEPT前發布，preview另行完成。正式postprocess依wire index重組7,708 bytes、SHA e92bb50c…48f7df，新的原生影像／音軌皆EOS；不自動播放、不宣稱人工同步。首筆／第二筆MATLAB job為755.883／216.055ms，analysis→DATA_READY為798.847／254.019ms，有限兩筆服務率58.549kbps；不是steady-state、RF goodput，也未將QPSK的115.350kbps乘二。詳細 [本輪時間表](../research/HELIX_MP4_16QAM_APPLICATION_CONTRACT_HOST_INTEGRATION_001/metrics/SUMMARY.md)。

QPSK codec預設仍TB2688／payload2624，既有三個TB逐byte回歸通過。因framing source正式擴充，舊sealed QPSK plan仍綁舊source SHA，current source驗證會按原gate拒絕BACKEND_CHANGED；沒有改寫舊pins或重新資格。新版16QAM明確profile不取得LOW時間域、10392、priming或live資格。

本輪 `HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001`：**MP4_16QAM_BWLOW_LIVE_ADAPTER_READY／LIVE_NOT_EXECUTED／BW_LOW_TIMING_LIVE_UNVERIFIED**。重用兩份16QAM waveform／TB，靜態BW_LOW／CP／10392／canonical priming契約無具體衝突；active TX7.2x／RX7.2x旁路native mapper／LDPC，保留QPSK native初始化與6CB Host設定各自身分。整grid gain影響SSB／pilots，實際同步與接收品質仍待RF。

隔離compiled候選003、有限capture-fed MATLAB封套與saved-live postprocess已接通；每筆完整raw／PCAP／manifest gate後fresh decode，CB6／TB／identity／receipt／DATA_READY通過才啟下一塊。每塊原1 priming＋1 measured、order A／barrier／timeout／cleanup及no retry保留；必要驗證不等preview。Acquisition26項、batch16項、worker12項、postprocess12項局部檢查通過；跨模組mock與1次MATLAB初始化後錯job拒絕通過（0個新TB decode），無RF。

`HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001` 已開始，但停止在RF之前：新MATLAB動態封套對一筆封存synthetic raw完成fresh decode、CB6/6、TB CRC與Chunk identity；隔離job root帶入前輪同名DATA_READY，no-overwrite gate拒絕發布新DATA_READY，故沒有ACCEPT。依任務stop gate未執行任何acquisition／RF，亦無新live授權、claim或兩塊影音結果。細節見 [本次結果](../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/REPORT.md)。

下一次16QAM live之前需先在新的Host工作中修正synthetic正向smoke的fixture staging，完整通過receipt→DATA_READY→ACCEPT，再另行啟動有界RF工作。先前已提案上限仍為2 acquisition processes＋1 persistent MATLAB、4 TX reservations／4 triggerTX／2 triggerRX、0 retry；未曾由此建議建立新的有效授權。READY只表示有界試驗Host條件備妥，實際LOW動態同步／16QAM RF仍未驗證。舊HOST_ONLY與synthetic-only入口不改，新live candidate獨立；完整 [待授權命令](../research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/PENDING_LIVE_COMMANDS.md)。舊QPSK sealed artifact／binary保留，原wrapper有前輪已存在的3個共享source pin drift（137/140），仍fail-closed，本輪不改舊expected hashes冒充可用。未開64QAM、ARQ或播放器串流；完成後停止。

## 工作邊界

目前已資格的應用baseline固定 exact4.900GHz、BW_LOW／SCS30／QPSK／n145／490/1024／ssb_sync10392。新素材與高階QAM若未通過各自離線gates，不能用舊fixture的資格代填。共享no-data／內容錯誤保持各自未解狀態，成功不抹去失敗，也不因未解缺陷撤回已成立成果。

同時僅一個需要板卡的主任務，搭配可獨立進行的 Host 工作；source、build、output 隔離，ZCU208 owner 交接後才操作。Monitor、觀測與版本管理維持共用支援，不擴張為所有交付的前置工程。

本輪為Host-only實作及離線驗證，board commands／RF TX／live authorization皆0。未修改RTL、BOOT、ARM firmware，未安裝套件。RF須另案新授權，不啟用舊quota。需要重傳時，先定義整批上限與如實accounting，不做無限retry。已完成實驗不因新對話或換目錄重跑，不重編與新輸出路徑無關的binary。
