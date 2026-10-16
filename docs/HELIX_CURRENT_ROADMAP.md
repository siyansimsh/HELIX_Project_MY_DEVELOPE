# HELIX 現行目標與下一步

更新：2026-10-16（Asia/Taipei）。近期先推進 TX7.2x→RX7.2x→Host 的 MP4 應用，正式展示長度由約60秒更新為約30秒。階段性成功保留其實際範圍，完成比例與日期暫不推定。歷次實板狀態見 [目前交接](HELIX_BATCH_A_CURRENT_HANDOFF.md)，最新Host成果見 [三塊有聲整合 REPORT](../research/HELIX_MP4_THREE_CHUNK_AV_HOST_INTEGRATION_001/REPORT.md)。

## 四項交付目標

| 方向 | 已有起點與目前缺口 | 下一步與最終驗收 |
|---|---|---|
| MP4 demo 與即時串流 | 原兩塊RF及4,193-byte重建與人工影像確認保留。本輪7,708-byte有聲片三塊fresh Host decode／CRC／identity／SHA exact／原生影音解碼PASS，人工聽看待回報；三塊live未執行 | 約30秒／480p／有聲，固定TX7.2x→RX7.2x，QPSK→16QAM→64QAM；完整檔案尚未收完即播放，持續接收，以goodput、startup、buffer／underflow、stall、A/V sync與continuous duration驗收 |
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

## 本次完成與下一筆Host工作

`HELIX_MP4_THREE_CHUNK_AV_HOST_INTEGRATION_001`：**MP4_THREE_CHUNK_AV_HOST_READY／LIVE_NOT_EXECUTED**。可重用有限N排程從合法application plan取身分，本次[2,0,1]三塊各fresh decode通過，再以正式獨立postprocess按wire index重組7,708 bytes；缺塊／CRC／identity錯配均拒絕發布。原生影像與音訊到EOS，人工播放及A/V同步尚未驗收。舊兩塊 [正常操作說明](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_POSTPROCESSING_AND_DEMO_CLOSEOUT_001/DEMO_OPERATION.md) 的適用範圍保留，不能直接拿舊授權或兩塊runner執行新三塊plan。

隔離Bridge successor已將child plan／compiled Host runner的chunk數與身分綁到新schedule，實際offline-layout接受三塊（含chunk2），11/11介面與拒絕測試通過；原acquisition／cleanup不變。此候選明確硬關live，僅完成Host接入，尚須下一輪live交接資格與新授權。

用保存live raw量測同兩塊：逐塊新啟MATLAB **18.3014s**，一個process連續處理 **9.0928s**；第二塊packet-only **0.1996s**。4/4 CRC及bytes不變，尚非持續steady-state或RF throughput。新 [throughput budget](../research/HELIX_MP4_THREE_CHUNK_AV_HOST_INTEGRATION_001/THROUGHPUT_BUDGET.json) 提供30秒影音總碼率64／128／256／512kbps情境，各需92／183／366／732個QPSK chunks；情境不保證480p品質，最終碼率仍待選。

16QAM找到整grid gain=sqrt(5)/3的量化模型，48,720/48,720 components與pinned text exact；隔離候選fresh numerical round-trip **CB6/6、TB PASS、5,379-byte SHA exact**。正式resolver仍BLOCKED_UNCHANGED，5,315-byte候選application容量、LOW／10392同步及MP4接入未資格，見 [16QAM契約](../research/HELIX_MP4_THREE_CHUNK_AV_HOST_INTEGRATION_001/qam16/REPORT.md)。Native FPGA的QPSK-only限制不能直接套用Host demapping，亦不能據此宣稱高QAM已完整支援。

**下一筆優先Host任務：有限persistent MATLAB decoder候選**，重用保存raw及固定decoder，保留逐塊CRC／identity／receipts，量測長一點的warm序列與Python外圍成本。之後依序處理多塊連續acquisition、bounded queues、validated media segments、PTS／DTS與GStreamer buffer／播放。重傳設計另案授權；本輪完成後停止，不直接啟動下一實驗。

## 工作邊界

目前已資格的應用baseline固定 exact4.900GHz、BW_LOW／SCS30／QPSK／n145／490/1024／ssb_sync10392。新素材與高階QAM若未通過各自離線gates，不能用舊fixture的資格代填。共享no-data／內容錯誤保持各自未解狀態，成功不抹去失敗，也不因未解缺陷撤回已成立成果。

同時僅一個需要板卡的主任務，搭配可獨立進行的 Host 工作；source、build、output 隔離，ZCU208 owner 交接後才操作。Monitor、觀測與版本管理維持共用支援，不擴張為所有交付的前置工程。

本輪為Host-only實作及離線驗證，board commands／RF TX／live authorization皆0。未修改RTL、BOOT、ARM firmware，未安裝套件。RF須另案新授權，不啟用舊quota。需要重傳時，先定義整批上限與如實accounting，不做無限retry。已完成實驗不因新對話或換目錄重跑，不重編與新輸出路徑無關的binary。
