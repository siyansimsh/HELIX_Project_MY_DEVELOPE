# 決策紀錄

- 2026-11-13：保留所有既有 dirty files，新開發隔離於 `HELIX_REALTIME_SISO_ISAC`；使用 `feature/20261113-realtime-siso-isac`，不 push。
- 優先重用 CanonicalReaders、HLXJPG01／HLXAPPV1 framing、deliver_packet、既有 MATLAB stream worker 與 canonical application encoder。共用程式沒有 source 修改。
- 新入口先提供純 Host Saved RF Replay，不暴露 RF start；Camera Preview 永不直接成為 RX JPEG。
- stdlib Python HTTP(S)＋buildless HTML/JS，避免新增 runtime server framework。依 Sites skill 的 local-only 路徑作本機開發，沒有註冊／發佈外部網站。
- 新結果只寫新 root；接收 JPEG 來自收到的 decoded TB，已知 TX fixture 只供事後核對，不能填補缺失。
- 實際 DMRS 是 Type-2 成對位置／差分 1、5，改用真實座標 sparse scatter，保留 mask PSF；無 RF sample time/phase epoch 時 RD N/A。
- 重複 replay 的同一 raw／frame 不重設 freshness，不計新實驗；browser display receipt 綁完整 frame identity。
- Checkpoint immutable generation 先落盤、CHECKPOINT.json 最後原子 replace；flock 防同時 checkpoint。若中途兩份 docs 不一致，resume-check 會拒絕，recover-docs 僅從最後完整 generation 恢復。
- 新 native session／多框 P3／RF metadata 是下一工程單元，不能從現行 vector API 推定合格。新 RF、部署、實體接線仍依使用者當次授權。
- 曾觀察 localhost socket 在 restricted executor 被拒絕；改在已允許的 native Host 執行 loopback 測試。未改防火牆、系統 trust store 或板卡網路設定。
- 2026-11-13：Saved RF／synthetic capture 共用 decoder controller 與 canonical frame assembler；來源 mode 從驗證過的 manifest 衍生，逐片段綁定 frame，不將 pending／duplicate 算成 CRC failure。
- Native capture ID 改綁 config descriptor；舊摘要 SHA ID 保留為 legacy，計數依 pinned config 正規化。同 raw 的不同 decode root 不能合併為同批次顯示證據；錯誤總索引另存更正，原檔保留。
- 2026-11-13：Camera frame job 與 native measured grid 分開計數；每個 canonical TB／waveform 都進交易清單，原 P0 chunk index 保留。以12個 flattened TB 為目前整合上限，超額在 network 前拒絕，不丟棄其餘 waveform。兩張3-TB合成 JPEG 的新鮮 decode／browser proof 完成；原單 TB receipts 保持相容。
- 2026-11-13：把Python decoder生命週期抽為FiniteDecoderSession，MATLAB/DSP不改；READY後逐筆stage/publish、窗口2且滿額不丟job。仍預先驗證完整capture sources；不能把此介面當成已完成online acquisition。既有worker的ABORT錯誤保留，controller另記STOPPED_BY_REQUEST，其他worker failure優先。
- 2026-11-13：以僅synthetic UDP的immutable stream plan預綁未來交易，實際raw仍需逐grid驗證且不可由model補入；native credits只在前框P3-complete後等待。用第一張JPEG先於未產生Grid4/5及credit因果順序證明有限pipeline交錯，不以跨clock timestamps作物理或DSP相干推論。最終PASS仍需native/peer/capture reconciliation；TX list固定與max12/14未解除。
- 2026-11-13：DashboardService 只接 validated observations 的 bounded fanout；HTTP／Chrome先就緒，browser onload不控制native credits。用實際時間Chrome與原頁面polling取得第一張onload先於最後capture，另以持續阻擋renderer的負向測試證明acquisition不依賴顯示。四張預編碼TX與另一路canvas Camera upload分開，不能宣稱Camera→runtime TX已接通。
- 2026-11-13：Chrome QA也登記owned PID identity與terminal witness，以STOP_REQUEST／Browser.close合作式停止；HTTP client斷線只結束原response，不再嘗試重送400。保留舊截圖caption與執行source archive，現行waterfall統一稱Host資料事件順序，不把Host時鐘當RF slow-time。
