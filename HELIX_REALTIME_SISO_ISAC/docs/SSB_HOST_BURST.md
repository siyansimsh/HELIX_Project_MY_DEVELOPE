# 原 Host tight burst 與同一 HSC C／完整 RTL

本階段驗證原 `streamer::load_SSB_data`、`cmd_manager` 與 `udp_socket::send` 的連續 UDP 傳送，可經同一 HSC／HBM／HDRX owner 接收，並隔離緊接的下一條命令。這是 **loopback Host＋完整 RTL 的聯合模型**；真實 DMA、cache、DDR、loader、PS firmware 與 RF 尚未完成。

## 已驗收範圍

| 案例 | 正式 root | 實際 Host bulk datagrams | bulk RX tickets | 下一命令 RX／TX |
|---|---|---|---|---|
| canonical4032 | `results/ssb_burst_full_004` | 4032 | 11 | 12／11 |
| constructed16400 | `results/ssb_burst_full_002` | 8192／8192／16 | 11–13 | 14／11 |

各案例先在同次完整 top 完成 15360 input beats／12180 selected words／97440 bytes grid，再以真正執行的 HSC C 接收 `loadSSB`（RX10），由 HMS／LWE 退休 ACK16（TX10）。只將同次 MAC 已送出的四個 payload bytes 轉交原 Host，不構造成功 ACK。

原 Host 接著無逐包 pacing 傳送 bulk 與 `readReg 6`。測試先收齊所有實際 UDP datagrams，再以一次連續 XGMII stimulus 送入 RTL；這段期間沒有 CPU bulk arm、逐包 C step 或 IOC。PBM1 實際 remaining_in=0、下一命令 header deferred 成立後，才讓同一 HDRX owner 逐包接收。HSU 最終 bytes 與實際 Host payload 完全一致；loader pending 時下一命令不被接收，READY 後才接收及回覆。

最終各 26 個有效 FCS frames，MAC lanes `[8,6,12]`，LWE retired=3。ACK16 與 `readReg` 回覆 `0xcafe0006` 均取自同次 MAC frame。兩個 Host child 都先登錄 PID／start／namespace／boot identity，再開 exec gate，最後由 parent 真正 wait 到 rc0。

## Host 原始碼與時間範圍

`results/ssb_burst_client_001` 保存 10 份原始 Host 參考檔、獨立 compile overlay、compiler receipts 與 binary。原 `.cpp` 函式內容逐 byte 相同；只額外提供 test constructor，使用 literal `127.0.0.1`／ephemeral ports，將 control receive timeout 設為 30 秒以容納檔案 IPC 模擬。正式預設 200ms 不變；此結果不驗證原 200ms 或實體 25ms。

真正執行的是原 Host UDP send loop；Ethernet／IP headers 則依 fixture profile 重建，XGMII 使用 fixture IFG。保留 payload bytes 與順序，**沒有重播 Host NIC／kernel 的實體時間或線速證據**。此資格限於上述兩個長度，不涵蓋 262144 bytes 或長時間 burst。

## 保留的失敗與修正

- `_001`：完整 FFT prefix 完成後，啟動 Host 前誤把 `source_archive` 當實際 runtime 目錄，lock lookup 失敗；Host 尚未建立。修正為由 input 明確綁定實際 project runtime。
- `_003`：canonical bulk 後的下一命令最後一拍為 `xxxxec0a20203630 1f 1`。舊測試先解析整個 64-bit word，因 inactive lanes 的 X 失敗。修正為只解碼 KEEP 選中的低五個 bytes；有效 lanes 的 X／Z 仍須拒絕，另驗證 KEEP 與 LAST。沒有填補未知的有效資料。

兩份 FAILED 收據與原資料均未改寫。4 次新 XSim invocation 都有完整 FFT prefix，其中 2 次完成並驗收 burst 全流程。不能把失敗 prefix 算成已驗收 burst。

`_002` 與 `_004` 的 source count 都是 871，但 hashes 不全相同：兩者只差 burst decoder helper 與其回歸測試。`MASKED_DMA_DECODE_REVIEW.json` 逐份核對 `_002` 已保存的 DMA words，在新／舊解碼規則下 bytes 完全一致；沒有重跑或改寫其 PASS。實際 C／RTL／Host binary 保持相同。`_004` 與 Host138 使用該階段 source871 identity；後續版本另存新的 source pins，歷史收據保持不變。

## 證據與下一步

正式入口為 `results/ssb_burst_validation_001/ACCEPTED_CLIENT.json`、`ACCEPTED_CASE_0.json`、`ACCEPTED_CASE_1.json`。各 root 保存 `RECEIPT.json`、`QA.json`、`HOST_BURST_QA.json`、`SESSION_FULL_C_QA.json`、stream words 與六個 runtime libraries 的 PID／inode／maps／SHA。總核對見 `results/SSB_BURST_FINAL_AUDIT_001.json`；Host138 回歸 1004／1004。

後續 [七個 bounded bulk fault cases](SSB_BULK_FAULTS.md) 已完成，下一步接真實 DMA0 IOC／cache／共享engine／reserved DDR、DMA1／LBM 非阻塞 loader 與完整 SoC firmware。新 full top 的實體 clock／reset／CDC／I/O／PNR／timing、持續 RF 影像與相干 RD 仍未驗收。原 P3 DCP 額度0；本階段沒有板卡、RF、部署或接線操作。

Resume 優先讀 [CURRENT_STATUS.md](CURRENT_STATUS.md)，追查本階段才讀本文件與實驗索引。
