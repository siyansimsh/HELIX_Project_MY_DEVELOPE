# C caller 的外部 fault 通知

後續[同次MAC／C事件](LEGACY_CONTROL_EVENTS.md)已把router fault經model event IPC交給C確認，fault後2筆PS可續；不是實際firmware/IRQ delivery，也不追補本文件79-actor舊execution。

後續[legacy RX整合](LEGACY_RX_INTEGRATION.md)已接回RF/ARP路徑並產生實際router queue-fault trace；該次C actor未執行，尚未把事件送達本介面。此處79-actor保存回應重播證據保持原scope。 後續[ASCII consumer](LEGACY_ASCII_CONSUMER.md)只完成Host sanitizer與6筆保存PS重播；實際fault事件送達仍未接。

`control_transaction_fault.c/h` 提供隔離 candidate `hct_external_fault(state)`。它編譯時納入原 `control_transaction.c`，取代原 translation unit；兩者不能同時連結。原 HCT、HRD、HRC、AXM 與 HRT 檔案均保持原 bytes，既有 MAC/RTL 收據不變。

通知會設定 HCT sticky fault 並 poison HRD，不做 I/O，也不清除 busy、pending 或 capture sequence。後續 HRE 呼叫失敗且保留 caller output/sequence。若通知時已有 pending HRT，錯誤 sequence 不能退休它；唯一 matching TX completion 仍可記帳一次，fault 不會清除。這個完成回報不是 peer ACK。通知回傳 0 表示已 latch，重複通知亦為 0；NULL 或全零、未初始化的合法 storage 回傳 -1。Caller 負責有效指標與完整生命週期。

介面限同一 actor，在呼叫之間或自己的 I/O hook 內重入；沒有 atomic/ISR/thread 同步。它不會中斷阻塞中的 hook、不取消已送出 TX、不停止 RF，也不恢復或授權重設 backend。Firmware 必須先序列化事件、綁定實際 fault 來源，再交給該 actor；這條實際送達路徑尚未實作。

## 當次離線證據

`results/control_external_fault_001` 以 GCC C11 strict warnings 與 UBSan 編譯新 candidate，再執行 79 個獨立 C actors。輸入使用 `control_transaction_001` case 3 保存的同筆 HRE、HRT 及 26 筆 bootstrap／75 筆交易 mailbox callbacks；每份 request/reply 以 SHA 核對。移除舊 transcript 的 ingress fixture command，新的 C caller 直接取得保存的 HRE，沒有重新執行 RTL、原 target write 或 network request。

| 新 C 情境 | 核對結果 |
|---|---|
| Idle 通知 | bootstrap 後不再呼叫 backend；HRE 拒絕，output/sequence 保持 |
| Pending 通知 | sequence 1 與 pending 保持；stale completion 拒絕；matching completion 只退休一次，fault 保持 |
| 已完成後通知 | 拒絕後續 HRE，沒有新 backend I/O |
| Pending 且 TX 失敗 | matching failure 清 pending、保留 fault，不重執行寫入 |
| 全部 75 個交易 callbacks 各自注入一次 | callback 內通知成功，最外層 HCT 不發布 HRT；backend 完成紀錄保留，後續 HRE 與 used-backend reinit 均拒絕 |

79 actors 共重播 7,904 callbacks。三個成功 `hct_handle` 產生的 HRT 與原保存 bytes 完全相同；75 個重入情境的 caller output/sequence 均保持 sentinel。通知函式本身與後續拒絕均無額外 callbacks。

首次 Host086 575/575 通過後，review 補正 worker 的 archive 取消分類並增加真實 archive copy 的受控取消測試：第一份保存後停止，partial prefix 保留，compiler 不啟動，結果為 `STOPPED_BY_REQUEST`。補正後 Host087 576/576 通過，526 source pins pre/post 一致。79-actor execution 不重跑，其 native C 與 replay driver 仍逐 SHA 等於目前版本；當時 archive 中的 worker 與 evidence test 則保留補正前版本，不追補成已執行新 worker。Current source seal 另保存完整 526 pins。

重入通知不會 preempt 已執行中的 synchronous backend：即使在最早 callback 通知，本次 replay 仍走完同一筆交易，保留 tag 1／completion 1／完整 24-word bank。這不能解讀成 fault 前保證沒有 target effect，也不能因沒有 HRT/Host reply 就重送。上述 target completion 是保存回應的重播結果，本次新的實體或 RTL target writes 為 0。

本次沒有把真實 router fault 訊號送達 firmware、沒有測 ISR/cache/DMA buffer ownership，也未取得 physical CDC/reset/PNR、25ms 或 RF 資格。完整共享 MAC 回歸仍使用原 HCT；不能把這份 C-only 驗證追補為舊 MAC execution 已採用新介面。

入口僅接受 fresh results root，沿用 owned runner、persistent pause/source archive 與 matching wait。已完成結果不重跑：

```bash
HELIX_REALTIME_SISO_ISAC/scripts/test-control-external-fault \
  --root HELIX_REALTIME_SISO_ISAC/results/NEW_EXTERNAL_FAULT_ROOT
```

Resume 先讀 [CURRENT_STATUS.md](CURRENT_STATUS.md)；只有追查本項才讀本文件與[實驗索引](EXPERIMENT_INDEX.md)。下一步接回原 legacy consumers，並在新的同筆 MAC／C fixture 明確送達 router fault，再補實際 DMA／firmware／MMIO binding。P3 DCP 開檔額度為 0；本項不需要板卡或 RF 操作。
