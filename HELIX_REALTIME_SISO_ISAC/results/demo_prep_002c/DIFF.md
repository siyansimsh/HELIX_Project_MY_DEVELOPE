# V2.1 → V2.2

| 項目 | V2.1 | V2.2 |
|---|---|---|
| 來源與 RF | 同場逐 burst SHA、DONE32、drain、stamp 驗證 | 相同 native binary、shim、授權函式與實板 preflight。Host 在下一個 COMM 入列前等該 encoder job 通過驗證及同步。 |
| 相機與順序 | SENSE 產品發布後才開始編碼 | 最多預備當輪一張。在已有正式影像時讓 encoder 與 SENSE 重疊。捕獲期間到達的影像仍可在 SENSE 結束後取走。單一執行緒仍獨占 native，RF 順序及上限相同。 |
| IPC 通知 | Python 每 20 ms 重讀、MATLAB 每 10 ms 輪詢 | Python 先設 inotify、再檢查 marker，避免遺失已到的通知。不支援時退回原輪詢。MATLAB 的同一批檢查和 10 ms 輪詢保留，另記等待起訖。 |
| 持久化 | 每個短命 IPC 檔及父目錄各自同步 | 原交易的暫檔、rename/link、SHA 與驗證邏輯沿用。encoder 在外層交接處去重 inode 並平行 fsync。已驗的 decoder slot 全份存入每 COMM 一個 ZIP_STORED，包含原始 worker 輸入、輸出、COMMIT、ACK 和 REQUEST。完成封存及其餘必要同步後才發布 COMM 事件。 |
| 崩潰後可查的證據 | 已退休的 rolling slot 只剩少量摘要 | 已發布的 COMM event 釘選獨立可重查的 proof ZIP。處理中的 scratch marker 可以早於同步而可見。中斷時未發布的 slot 只能視為未完成。原永續 raw、Grid index、輸入、JPEG 和已發布事件皆保留。每張需額外約 0.42 MB 的 proof，實測值見 REVIEW。 |
| RD | 每個 burst 在暫存目錄展成 16 份 Packet 與 Grid 檔 | 直接從已驗 SHA/長度/offset/順序的 IQ 容器讀取 I0/I1/Q0/Q1。共享科學運算與原始／校正 RD 分支。舊呼叫維持既有檔案讀法。 |
| 量測 | Python／native fsync、全機 CPU 和 diskstats | 加上 Python DONE 喚醒、MATLAB 各等待點、worker 程式身分、開場/收尾 CPU affinity、BLAS、swap I/O、可用記憶體。 |
