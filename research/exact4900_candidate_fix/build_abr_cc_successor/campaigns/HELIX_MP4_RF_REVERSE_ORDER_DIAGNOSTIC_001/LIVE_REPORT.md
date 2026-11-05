# HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001 — 實際結果

**兩筆 live RF capture 與 fresh Host decode 均 PASS_ONCE；檔案 SHA／媒體在後續純 Host recovery 通過。原 operator batch exit 1 與 `STOP_FAILED_NO_RETRY` 保留，沒有改寫成一次無錯誤執行。** 實際次序是原 Chunk 1 → 原 Chunk 0，使用新授權與同一個操作者確認的 successor／標示 20 dB session；未重新上電、改 RFDC 或更換接線的資訊來自操作者確認，不是本輪重新量測 BOOT。

| 實際 process | 原 chunk | transport／PCAP | fresh CB／TB／chunk identity | raw SHA-256 |
|---|---:|---|---|---|
| 1 | 1 | 97,440 B／12 data datagrams；raw=PCAP、drop 0、額外 RX data 0 | 3/3、PASS、PASS | `2103bc8d374577b7175e62bb24f188c202cb29736403477a4d2eaa2242293919` |
| 2 | 0 | 97,440 B／12 data datagrams；raw=PCAP、drop 0、額外 RX data 0 | 3/3、PASS、PASS | `8c506acbd4478c9b97c86bc11d37f0fc34f89e0224945094b51c01a22cc01ae0` |

兩筆使用封存原 chunk waveform／plan 與固定 MATLAB Host backend，decoded TB SHA 各為 `3cfc0b4740fc81afcfb9ade43a0fe5644056478b78af31e5684a6cf6ef8a1c74`（Chunk 1）、`9d1bec41eb6a191d35e9eb625c554aefb835859745bf3be53df07dd61ad376b0`（Chunk 0）。[完整 per-chunk receipts](/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001) 包含 raw、全 UDP PCAP、MATLAB decode、CRC、channel product、claim 與用量；[本次 recovery receipt](POSTPROCESS_RECOVERY_RECEIPT.json) 逐項綁定來源。沒有以 TX reference 或 synthetic 資料補缺。

原 batch 在兩塊 decoded 後，Host application 處理報 `[Errno 9] Bad file descriptor`，留下 [原 batch result](/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001/BATCH_RESULT.json)、[Terminal exit 1](OPERATOR_COMMAND_RESULT.json) 與 [failed partial](/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001/received_application/application/assembly_20261015T115639_115685.partial/FAILED.json)。錯誤發生於 `recovered.mp4` 已寫出、media receipt 尚未保存的階段；未取得具體失敗 syscall，故根因標 UNKNOWN。原結果未覆寫。隨後**只使用本批已保存的 fresh decoded TB，零 RF／零板端命令**，在獨立 Host process 呼叫既有 HLXAPPV1 assembler／媒體驗證，得到 [recovered.mp4](/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001/received_application/application/assembly_20261015T115814_159014/recovered.mp4)：**4,193 bytes；SHA-256 `e49d34e7953c3408549fc6c6ce914048c2a6d558da47513d32ba78d2e09d33e4`，與封存輸入 MP4 完全一致**；Chrome 自動影片解碼至結尾 PASS（12 frames，音訊未測）。[FILE_RECEIPT](/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001/received_application/application/assembly_20261015T115814_159014/FILE_RECEIPT.json) 的 `OFFLINE_FILE_INTEGRITY_PASS` 是共用 assembler 的 Host 後處理標籤；本次 live 來源須合併上述 run／claim／raw／fresh decode 證據判讀。該 receipt 的 media input 路徑沿用 rename 前 `.partial` 名稱，最終檔案路徑與 SHA 已重新核對。

實際 live 用量：**2 processes／4 TX reservations／4 triggerTX／2 triggerRX；無 retry；板端命令 500**。兩筆 `enableRX 0` cleanup 命令均有紀錄，**沒有獨立 RX-disabled readback**；共享獨占鎖於原 batch scope 結束時釋放。播放 **PLAYBACK_NOT_RUN**。若 operator 要自行開啟已驗證檔案：

```bash
/usr/bin/xdg-open /home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001/received_application/application/assembly_20261015T115814_159014/recovered.mp4
```

診斷上，原 Chunk 1 這次作為第一筆通過，原 Chunk 0 作為第二筆也通過，因此先前 Chunk 1 內容失敗不是此批可重現的「固定 Chunk 1 必敗」或「第二筆必敗」。單一反序批次不能定位根因，也不宣稱問題已修復。原 0→1 批次 PASS／FAIL 歷史保持不變；本輪到此停止，不追加 RF。
