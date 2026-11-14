# 分階段 SSB 上傳與初始化缺口

目標保持 exact 4.900 GHz / 30 kHz SCS continuous SISO ISAC。新增 `ssb_upload` 候選處理原 Host 的 ACK→raw datagrams→下一筆指令順序，保留既定 canonical SSB 及原 Host 分包格式。此階段沒有呼叫 RF、板卡、實際 DMA 或原同步 loader。

## 已確認的缺口

原 `streamer::load_SSB_data` 先送 `loadSSB <bytes>`，收到四個 bytes 的 ACK16 後，用原 `udp_socket::send` 每包最多8192 bytes傳送；送完即返回，不等第二個成功 ACK。原韌體 `loadSSB` 則直接 ACK、同步 recvUDP、loadLBM，錯誤時還可能送第二個 FAILED。`SendPacketsDMA` 的 Busy 等待逾時分支會 break，最後仍回傳 success，不能直接作為可靠載入完成證明。

既定 profile 的 `ssb.txt` 轉 little-endian int16 後是4032 bytes；固定4.900GHz／30kHz profile 與檔案 SHA 已保存。現有新頂層的 PS admission 與 DMA bridge 限127 bytes，無法傳送這個單包4032-byte SSB。

目前 `ps_dma_sync_transport` 使用原 `axis_fifo DEPTH=512, KEEP_WIDTH=8`；該版本的 `ADDR_WIDTH=$clog2(DEPTH/KEEP_WIDTH)`，因此記憶體是64個64-bit beats／512 bytes。4032-byte SSB需要504 beats，Host最大8192-byte packet需要1024 beats。不能只改 `MAX_BYTES`；RX frame FIFO、保留 DDR allocation、整個 admission／DMA 路徑與 mode 切換都須一起驗證。上述是來源推導，沒有新的 RAM mapping 或實體容量測量。

## 候選狀態與屏障

| 狀態 | 允許動作與必要證據 |
|---|---|
| IDLE | 僅接受一次、actual-length 解析的 loadSSB，長度必須等於固定 canonical profile；最多262144且16-byte aligned。 |
| ACK | 先由 mode callback 證明排空、peer／lifetime／upload 綁定與MAX8192 readback；之後才可發布 ACK16。ACK期限為min(25ms, upload budget)。 |
| RECEIVE | 只有同life／RX ticket／global TX sequence／ASCII4／ACK16 的 DMA＋MAC完成屏障通過後，才接受 bulk datagrams。每包長度須為min(8192, remaining)，先逐 byte比對canonical，再copy到獨立保留buffer。 |
| LOADING | 完整內容到齊才呼叫一次非阻塞 loader begin；後續poll確認完成，再退出bulk mode。未完成時下一筆命令必須排隊。 |
| READY | 不送第二個成功ACK；此時才處理排隊的下一筆指令。重複step不重新載入。 |
| FAULT | 格式／身分／內容／長度／時鐘／逾時／backend／重入／cancel失敗均sticky，abort只一次，不清除或回收不確定buffer。 |

整體配置 upload budget最多1秒，與應用P3交易的25ms分開。此處只有邏輯時鐘與有界單次呼叫，沒有實體時間、timer access／freeze或stalled-MMIO資格。Source、buffer、metadata分離；loader取得buffer後，不允許CPU再寫、清理或未經協調重用。

原 wire format沒有每包 nonce／sequence。此候選驗證 canonical內容與RX owner ticket；network peer、舊封包排空及mode epoch由外部mode契約負責，不能由Host timestamp推斷freshness。

## 本階段執行證據

入口：`results/ssb_upload_validation_001/ACCEPTED_NATIVE.json`。18個C情境涵蓋ACK屏障、canonical與多包、錯誤長度／ticket／內容／順序、遺失尾包、重入、cancel、loader失敗、不確定buffer及兩種deadline；新增SSB core與parser的2個A53 relocatable objects，沒有完整firmware link。

純loopback使用實際原 `streamer.cpp`／`cmd_manager.cpp`／`udp_transport.cpp`，function bodies逐byte不改。只在獨立header overlay增加測試constructor，用ephemeral local ports；目的IP固定127.0.0.1。4032-byte canonical與16400-byte合成資料分別實際收到 `[4032]`、`[8192,8192,16]`，接收buffer SHA與來源相同。ACK前無bulk資料，下一筆原Host readReg在loader未完成時已排隊，等READY才回覆；沒有額外成功ACK。

Native及一般回歸各執行上述兩個Host案例，共4個C++ client程序，個別argv／source／binary／process／terminal／stdout／stderr保存。完整Host134回歸957/957；專屬ORIGINAL_HOST_QA在一般回歸前後SHA不變。

mode／loader回呼與ACK wire completion在本階段都是明示測試替代。實際PS127／512-byte FIFO頂層尚未接此候選，不能把這份Host驗證當作完整初始化、DMA1／LBM、RF SSB或continuous RF資格。

## 下一步

建立可排空、一次提交並readback的PS bulk mode，保持非bulk時ASCII127上限，同步擴充RX frame FIFO／reserved buffer，接同actor hfs與HSU路由／ACK retirement。再完成受控readReg／writeReg／triggerTX／triggerRX順序、DMA1/LBM非阻塞完成與隔離、正式SoC/GIC/DDR/cache/firmware及newtop physical。新板卡／部署／接線／RF操作仍需當次明確授權；原P3開檔額度0。

後續[PS_BULK_RX](PS_BULK_RX.md)已新增32768-byte FIFO與PBM1模式候選，通16RTL情境/4032與8192容量、saved RTL→HSU C replay/OOC4BRAM2URAM/Host961。此處原PS127/512路徑仍保留未替換；完整UDP/FFT頂層、正式mode backend及同actor路由尚待整合，不能將元件驗證當作整份初始化已通。

後續 PBM1 full-top／concurrent HSU 模型已建立；見 [PS_BULK_FULL_TOP.md](PS_BULK_FULL_TOP.md)，ACK retirement／loader／reserved DDR 仍未接真實 backend。

後續 HSC／HBM C controller 已以同一 HDRX owner 與 fresh LWE ACK16 整合；[SSB_SESSION_CONTROLLER.md](SSB_SESSION_CONTROLLER.md) 記錄本批驗證與保留的實體限制。
