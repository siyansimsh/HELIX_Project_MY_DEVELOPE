# 同次返程故障、取消與 C owner

`legacy_return_faults_002` 已完成五個新離線案例，七個工具／C commands 均 return 0。原 MAC、protocol RTL、C transaction 實作與原 firmware 均未修改；只新增 fixture、C event driver、分析及 runner 入口。這輪共核對 **107 個數位 wire frames、430 個新 mailbox callbacks、4 次原 VHDL register writes**。不同 mailbox 檔案 ID 都接原 real-target ID0，C driver 不繼承舊 Bridge 依 case ID 注入的其他故障。

| 案例 | 實際觀察 | C 結果 |
|---|---|---|
| RX queue fault＋MAC stall | 79 stall cycles；33 frames；1553 upload／113 constructed return 完整；故障後兩筆 PS 與 reply 繼續 | 無 HRE／target write；fault1、pending0、seq0 |
| MAC bad 與 HRT TERM 同邊緣 | 實際 HRT wire 完成，但 owner 的健康完成計數為0；初始fault2，最後130 | 通知 fault 後，matching failed completion 回-1並退休 pending；不重執行已完成的 write |
| HRT START 時 MAC bad，稍後 raw TERM | owner 完成計數0；首次fault先於實際 raw TERM | failed closure後的 late-success callback probe 回-1，無 backend I/O |
| 第一個 HRT DMA beat 接受時取消 C | 已提交的 HRT 繼續送完；34 frames，legacy雙向資料完整 | pending保持到 matching TERM；只記帳一次，fault1保持，重複完成回-1 |
| HRT MAC input LAST 後、TERM 前取消 C | 取消在 enqueue之後、wire START之前；其餘完整 | 同上；不是應用成功、TX撤回或RF_STOP |

每個非stress案例只有一筆新 HRE／HRT及一次原VHDL write。HRE admission有獨立sticky關閉狀態，清理pending不會重新開門。每個故障／取消actor都用格式正確的下一個capture sequence和HRC transaction測試拒絕；非stress用2，stress用1，並核對輸出與backend I/O不變，避免只證明重播被拒絕。

MAC bad是對owner輸入的**人工feedback**，實際MAC自身的bad／overflow／underflow保持0；不能稱為實體MAC故障重現。Owner故障會鎖住兩個TX lane及wire狀態，後續可累積protocol bit0x80，所以首次fault2、最終130均保存。PS的C接收／Host stub處理仍能繼續，但MAC故障案例不保證其wire reply；RX queue fault與C-only取消案例才完整驗收PS wire回覆。

## 故障前綴與容量界線

兩個MAC故障案例各只有1536／1553 upload words接受並輸出，後17未接受，未rearm後續transfer。Constructed return各接受107／113 words，輸出88，**19仍在緩衝、6未接受**。MAC input另有8／56 bytes部分frame，RAW與legacy各有96 bytes部分frame。資料按明確來源與完整bytes逐前綴核對；未接受與部分資料不算CRC失敗，19 buffered words也不能說成遺失或未啟動。

最初execution內的PASS分析把return未輸出25 words都命名為unstarted；原分析檔保持。另存 `legacy_return_fault_saved_analysis_001` 修正分類，`_002`再增加RF input framing與input counter核對；只讀原資料，沒有重跑成功XSim。現行驗收以 `_002/LEGACY_RETURN_FAULT_QA.json` 為準，方法完整bytes另存SHA綁定。原execution仍是PASS，不改其歷史收據。

`legacy_return_faults_001` 為generated `endcase` 與 `$readmemh` 缺空白造成compile FAIL；未執行XSim或C。只修generator後建立002，001保持原樣。所有執行中的工具與worker均有matching wait witness。

這些是會在Host IPC期間暫停legacy clocks的離線模型。沒有實際DMA／BSP／MMIO／cache／IRQ／firmware build-link／PHY／peer ACK，未驗收實體clock/reset、25ms、長時段持續容量、全域legacy取消或RF_STOP；無新FFT／decoder／CB-TB CRC／synthesis／P3開檔／板卡／部署／RF。

後續[完整legacy assembly資源與邊界](LEGACY_ASSEMBLY_MAPPING.md)取得11148LUT／13368FF／26BRAM／0黑盒DCP，1043位元分開記錄實體共網、別名、常數與一個未使用LAST；新top行為、model CDC／時序與actual firmware仍待完成。新實板／RF需當次授權，P3原開檔額度為0。

新入口：`scripts/test-legacy-return-faults --root results/legacy_return_faults_NEW`。已完成的root不重跑；恢復先讀 [CURRENT_STATUS.md](CURRENT_STATUS.md)。
