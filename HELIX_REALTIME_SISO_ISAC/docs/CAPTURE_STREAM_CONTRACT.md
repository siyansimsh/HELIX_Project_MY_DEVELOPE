# Capture → Decode → Browser 身分契約

本文件描述可執行的有限 Host 管線。支援來源只有 `SAVED_RF_REPLAY` 與 `SYNTHETIC_UDP_LOOPBACK`；沒有 LIVE／physical adapter。Camera queue 尚未自動接入 acquisition，瀏覽器測試以受控步進送出已保存的 observations，不能用測試時間計算 live fps。

## Native capture input

`scripts/import-native` 只讀 `NATIVE_SESSION_TESTS.json` 明確列出的成功情境。它核對 native／peer transaction counts、priming 與 measured TX reservation、P3 完成、12 個 UDP datagram、97,440 bytes raw、binary/build、profile，以及 canonical Camera TB。raw 必須逐 byte 等於該 TX waveform 的明確數位模型 `HELIX_TX16384_RX1024_HALF_AWAY_V1`。這是合成 peer 的驗證條件，不適用於未知實際 RF RX。

輸出 `HELIX_CAPTURE_INPUT_V1`：每個 input 保存 capture ID、raw/Grid receipt/TX waveform descriptor、事後核對用的預期 TB/JPEG/frame ID/P0 index。每個 descriptor 保存絕對路徑、長度、SHA-256；source_documents 綁 native config、測試、native result、peer、profile plan 與 encoder receipt。

新 capture ID 使用 `CONFIG_DESCRIPTOR_V1`，由 native config 完整 descriptor 的 canonical JSON SHA 加 grid ordinal 產生。早期 `native_capture_input_001.json` 使用 native result 摘要 SHA；兩個獨立 session 的摘要內容可能完全相同，因此舊 ID 不足以跨 session 唯一辨識。原檔保留，可讀為 `RESULT_DIGEST_LEGACY`；pipeline 依其 pinned config 正規化計數，不能把同 capture 的新舊匯入各算一次。新輸出不再產生舊 ID。

目前 native importer 要求每個 Camera job 只有一個 TB，最多 12 jobs；native owner 最多 14 measured grids。這個有限限制尚未擴為 continuous streaming。

## 共用 decoder 與影格重組

`communication/decoder_core.py` 是 Saved RF 與 synthetic capture 共用的 controller。沿用原 `matlab/helix_isac_stream_worker.m`，一次 MATLAB process／decoder 初始化，1..12 jobs，逐 job DONE → validated products → ACK，最後核對 WORKER_EXIT accepted_count 與 process terminal witness。MATLAB job 只有 raw 與 public PHY；預期 TB/JPEG 只在 CRC／delivery 後於 Python 核對。

新 decoded output 是 `HELIX_DECODED_STREAM_V1`；Saved RF 維持 `HELIX_REALTIME_REPLAY_V1`。所有 archive 必須指向同一個上游 capture input descriptor；來源種類不可互換。固定 PHY、raw/archive/analysis/TB/DMRS 數值關係均需通過。

`FrameDelivery` 重用原 `FrameAssembler` 的 parser 與重組流程，對每個實際接受的 fragment 記錄 acquisition、raw SHA、decoded TB SHA、P0 identity 與 source capture ID。完成影格含所有 fragment 的有序 `frame_sources` 與 `frame_binding_sha256`。重複片段不替換原來源；timeout／metadata 衝突留下 frame gap。

`CRC_GAP`、CRC PASS 但 `PENDING`、`FRAME_GAP`、`DUPLICATE_OR_STALE`、`COMPLETE` 分開。未完成 frame 不算 CRC failure，也不使用參考 JPEG 補圖。有限批次若已知預期 frame 未完成，結果為 `COMPLETE_WITH_FRAME_GAPS`；CRC failure 為 `COMPLETE_WITH_CRC_GAPS`。

## 同批次顯示核對與更正

`scripts/verify-display-trace` 要求 browser receipt 的 manifest descriptor 指向指定 decode root 的 `REPLAY_MANIFEST.json`。即使 raw／JPEG SHA 相同，不同 decode root 仍拒絕。它重新核對 jobs、CRC/TB/raw、全部完成 frame 的 browser onload／fragment binding、worker accepted_count、process exit identity 與 screenshot descriptor。

`results/NATIVE_CAPTURE_DECODE_BROWSER_001.json` 曾錯把 `native_decode_002` 與實際使用 `native_decode_001` 的 browser receipt 合併。原檔沒有覆寫；`NATIVE_CAPTURE_DECODE_BROWSER_CORRECTION_001.json` 標記 `SUPERSEDED_MIXED_DECODE_ROOTS`，替代為 `NATIVE_DISPLAY_TRACE_001.json`。後續正確同批次證據為 `NATIVE_DISPLAY_TRACE_002.json`（桌面）、`NATIVE_MOBILE_DISPLAY_TRACE_001.json`（390px viewport），兩者均使用 `native_decode_002`。390px viewport 不是實體手機／CA／getUserMedia 驗證。

最新 Saved RF 回歸 `persistent_decode_003` 對同一歷史 raw 解碼兩次：2 CRC PASS／1 unique historical acquisition／1 completed frame；第二筆為 duplicate。`SAVED_DISPLAY_TRACE_001.json` 核對這一批的實際 Chrome 顯示。所有本輪 RF operations、deployment、board commands 仍各 0。
