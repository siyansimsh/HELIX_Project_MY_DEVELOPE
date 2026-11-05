# 2026-10-15 接線事後補註：MP4 Chunk 0

此為封存結果的**補充說明**，不是原始交易或 classifier 的改寫。操作者於當日事後確認：本筆原規劃 conducted 路徑衰減 **20 dB**，實際誤以 **30 dB 衰減器取代 20 dB**，標稱總衰減 **30 dB**。來源是操作者事後確認，沒有當時 RX 接點的功率實測。

原 Chunk 0 結果仍為 `TRANSPORT_FAIL — timeout_no_data`、**0 bytes／0 RX data datagrams**；Chunk 1 未啟動，CRC／BER／重組 N/A。這筆不再作為符合 **20 dB canonical fixture** 的失敗樣本。多出的標稱 10 dB 衰減可能影響接收／PSS，但沒有內部訊號證據可判定直接原因，shared no-data 根因仍 **UNKNOWN**。

原始 [REPORT](REPORT.md)、[RESULT](RESULT.json)、Chunk 0 manifest／ledger／PCAP／receipts 與 [checksums](CHECKSUMS.sha256) 均保持原樣；原授權已消耗，不重新啟用。本補註獨立新增，不追改封存檔內原先以 20 dB 為前提的欄位。
