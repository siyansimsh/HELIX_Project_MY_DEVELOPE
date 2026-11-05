# 2026-10-15 接線事後補註：canonical RX7.2x

此為封存結果的**補充說明**，不是原始交易或 classifier 的改寫。操作者於當日事後確認：本筆原規劃 conducted 路徑衰減 **20 dB**，實際誤以 **30 dB 衰減器取代 20 dB**，標稱總衰減 **30 dB**。來源是操作者事後確認，沒有當時 RX 接點的功率實測。

原結果仍為 `TRANSPORT_FAIL — timeout_no_data`、**0／97,440 bytes、0／12 RX data datagrams**；無 raw，CRC／BER N/A。這筆雖使用 canonical waveform 與純 RX7.2x 入口，**不再作為符合 20 dB canonical fixture 的失敗樣本**。多出的標稱 10 dB 衰減可能影響接收／PSS；不能憑 Host 0 bytes 判定 PSS miss，shared no-data 根因仍 **UNKNOWN**。

原始 [REPORT](REPORT.md)、[RUN_RESULT](RUN_RESULT.json)、manifest／ledger／[PCAP](observability/helix_all_udp.pcap)／receipts 與 [checksums](CHECKSUMS.sha256) 均保持原樣；原授權已消耗，不重新啟用。原 `SESSION.json` 中的 20 dB 為當時記錄的預定配置，本事後補註指出實際接線不同，並不改寫該封存 receipt。
