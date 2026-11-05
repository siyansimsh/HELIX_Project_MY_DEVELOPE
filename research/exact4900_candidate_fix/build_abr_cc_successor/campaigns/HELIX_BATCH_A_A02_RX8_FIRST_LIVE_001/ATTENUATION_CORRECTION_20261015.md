# 2026-10-15 接線事後補註：A02 RX8 first live

此為封存 A02 結果的**補充說明**，不改寫原始交易、parser、classifier 或 visibility。操作者事後明確確認：本筆原規劃 conducted 路徑衰減 **20 dB**，實際以 **30 dB 衰減器取代 20 dB**，標稱總衰減 **30 dB**。來源為操作者事後確認；沒有當時 RX 接點的功率實測。原 `POSTRUN_REPORT.md` 和 session／manifest 內的 20 dB 是執行時記錄的預定配置，實際接線依本補註解讀。

原 classifier `RX8_CAPTURE_CONTRACT_PASS` 與 **RX8 live capture contract PASS_ONCE** 均保持：123,776 bytes／16 RX data datagrams、30,944 complex samples、PCAP/raw 逐 byte 一致、marker／visibility 原值不變。這筆證明該次 **30 dB 接線下**完成 RX8 Host capture contract；**不再宣稱它在預定 20 dB fixture 下完成**，也不推論 RF/ADC 全鏈、TB CRC／BER 或 shared no-data 根因。A02 與後續 MP4／canonical timeout 是不同 boot session 和交易，不能由 A02 的 PASS 單獨證明 30 dB 不會影響後兩筆。

原 [POSTRUN_REPORT](POSTRUN_REPORT.md)、[RUN_RESULT](/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/HELIX_BATCH_A_A02_RX8_HOST_INTEGRATION_001/A02_RX8_FIRST_LIVE_001/RUN_RESULT.json)、manifest／claim／ledger／PCAP／raw／visibility receipts 與 [POSTRUN_CHECKSUMS](POSTRUN_CHECKSUMS.sha256) 全部維持原樣；舊額度不重新啟用。本補註獨立新增，不作新 live transaction。
