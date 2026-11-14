# 同一 HSC 的 bounded bulk in-flight 故障驗證

本階段沿用同一個實際 HSC／HBM／HFS／HMS／HDRX C actor，以及 fresh PBM1／LWE／PFS RTL。每個案例先以一筆真正 HRC 讀 FCG1 ID，再由普通 HMS／LWE 完成 `loadSSB` 的 ACK16（command RX2／ACK TX2），之後才 arm bulk RX3。完整 top 仍含原 FFT 與 MAC；FFT source 本輪沒有送入資料，`TAP.hex` 為空，不能計為新的 FFT grid 驗收。

## 七個已驗收案例

| case | root | 觸發點與證據範圍 |
|---:|---|---|
| 0 | `results/ssb_bulk_fault_003` | bulk RX 已 arm，XGMII 只送前32 words，未送 TERM／FCS 即 pulse MAC RX reset；沒有不完整 bulk publication。 |
| 1 | `results/ssb_bulk_fault_002` | bulk RX 已 arm，停止 UDP clock 後 pulse MAC RX reset；PS IRQ 先到，bank 尚未到。先停止，再恢復 clock 取得 bank。 |
| 2 | `results/ssb_bulk_fault_004` | bulk RX 已 arm，停止 RF clock 並 pulse RF reset；停止與 immutable bank 路徑成立。 |
| 3 | `results/ssb_bulk_fault_005` | bulk RX 已 arm，pulse RTL `ps_resetn`；Host C actor 持續存在，這不是實體 CPU reset／記憶體恢復證據。 |
| 4 | `results/ssb_bulk_fault_007` | 有效 Ethernet frame 的 decoded PS LAST 上，以 test fixture force USER。這是 post-MAC late USER 注入，不是 Ethernet bad-FCS 測試。 |
| 5 | `results/ssb_bulk_fault_008` | 有效 FCS、UDP bulk payload24，而目前預期4032；整包拒絕，不給 bulk consumer。 |
| 6 | `results/ssb_bulk_fault_009` | total16400 的第一包8192已驗證及 copy，RX4 已 arm；device completion callback 注入 ERROR。這不是 vendor DMA IP 的實體 bus／IOC error。 |

案例0–5：reserved SSB buffer 保持全 `0xa5`，HSU received=0。案例6：只保留已驗證的8192-byte prefix，未收到的8208 bytes 保持 `0xa5`。所有案例 loader begin 都沒有被呼叫，loader abort 恰好一次；abort callback 觀察到 RX owner=`HDRX_FAULT`、TX owner=`HDTX_FAULT`、HMS=`HMS_FAULT`，證明雙 gates 已先關閉。

所有案例使用真實 C stop backend，MMIO 讀寫重導到 PS-domain DMA CR／SR 模型。兩方向 RS 清除、兩次穩定 Halted、HDQ=`HDQ_HALTED`／isolated 成立；沒有回收或重新 arm 不確定 buffer。ENTER 只 commit 一次，fault 後沒有 LEAVE commit、retry 或自動 rearm。

## IRQ、時鐘與停止範圍

case1 的初次停止只出現 PS PFS CSR 與 DMA stop CSR 操作，沒有 PBM1（UDP domain）存取。故障後先關 RX／TX gates，再讀 nonce／bank；恢復 UDP clock 後取得 atomic bank。案例0–5另外驗證 PL gates 關閉、故障前 completion prefix 不變，warm reset 不改 bank／nonce777，不會採用新 lifetime。

case6只有軟體 device-error 通知，PFS IRQ／bank 都是0，PL run gates 仍為1；已驗的是 C gates 與 modeled DMA stop，不能把它升級為 PL fence 或 RF_STOP。所有案例都不涵蓋實體 GIC、cache、DDR、vendor DMA、CPU abort 或實體25ms。

## 保留的失敗與停止收據修正

首個 fault run `_001` 把 `HDQ_HALTED` 誤當成2；公開 header 的 enum 是 ZERO0／READY1／STOPPING2／HALTED3／FAILED4。原 C／RTL 沒有改動，修正檢查器後 `_002` 同案例通過，原 FAILED 保留。`_006` 的 late USER 在 IRQ 尚未到達時就先要求 C fault，原 FAILED 也保留；改以 bounded PS-clock wait 確認 rejection IRQ 後再 poll C，`_007` 通過。僅新增 frame-error case4／5 的等待，既有0–3不重跑；兩份 source差異及 AST／literal比對保存於 `FRAME_WAIT_SOURCE_REVIEW.json`。9次新 XSim invocation 中，7個 fault 全流程通過，新的 FFT data runs=0。

另一項獨立診斷重現 compile helper 在 source archive 途中停止時，`finally` 仍要求完整 `SOURCE_ARCHIVE.json`，導致 `RECEIPT.json` 寫入失敗。修正為完整 manifest 可為 null，另 pin partial manifest。`ssb_compile_archive_stop_002` 保留修正前 FAILED；`_003` 實際途中停止後，helper／runner 都是 STOPPED_BY_REQUEST、worker rc0、無 compiler 子程序，goal 未暫停。

第一次 `_001` 停止觀測錯過窗口，該次正常編譯完成而非 STOP。其 root 與成功收據保留；新的 client selector postimage 另存後，恢復原已驗收 client selector 的 exact preimage，避免把未做 joint RTL qualification 的新 binary 當成舊 binary。轉移見 `results/ssb_fault_validation_001/MISSED_STOP_WINDOW.json`。

## 證據與剩餘工作

入口：`results/ssb_fault_validation_001/ACCEPTED_CASE_0.json` 至 `ACCEPTED_CASE_6.json`。各 root 保存 RECEIPT、QA、BULK_FAULT_C_QA、BULK_FAULT_FINAL、stream／CSR trace，以及六個 C runtime libraries 的 PID／inode／maps／SHA。總核對為 `results/SSB_BULK_FAULT_FINAL_AUDIT_001.json`，Host139回歸1008／1008。

七個 bounded cases 不代表所有故障／reset phase 已覆蓋。後續 [DMA0 joint binding](DMA0_BINDING.md) 已完成 Native SDK/backend/HSC 與 A53/layout 契約，尚待 fresh RTL 聯跑及實體驗證；之後接 DMA1／LBM 非阻塞 loader 與副作用契約，再完成 PS AXI／CDC／base／GIC／CPU stalled-MMIO abort／MMU／startup／main／linker。Physical OOC／clock-reset-I/O／PNR／timing、長時間與262144-byte burst、實體25ms、continuous RF video／camera／相干RD仍待驗。原 P3 DCP 額度0，本階段沒有板卡、RF、部署或接線操作。

Resume 優先讀 [CURRENT_STATUS.md](CURRENT_STATUS.md)，只在追查此實驗時讀本文件與完整索引。
