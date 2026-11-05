# RX8 Host length／buffer／parser contract qualification

日期：2026-10-08（Asia/Taipei）。承接 [RX8 contract audit](../rx8_exact4900_time_domain_capture_contract_audit_001/REPORT.md)。

Terminal：**`RX8_HOST_CONTRACT_123776_OFFLINE_QUALIFIED`**。

標示：`ELIGIBLE_FOR_BOUNDED_RX8_LIVE_DIAGNOSTIC`、`LIVE_NOT_EXECUTED`。資格限於本successor、canonical fixed profile與下述Host長度契約；不表示已取得實板RX8、證明同步正確或定位先前RX7.2x失敗原因。

## Authoritative decision

一個完整successor RX8 window的application payload為 **123776 B＝15472 SSR2 beats＝30944 complex samples**。MSS8192時為 **16 datagrams：15×8192＋896**。

current `packet_sync`的實際分支為1 sync data beat＋15470 middle data beats＋1 terminal data beat；TLAST位於0-based beat15471。marker佔I bit0，沒有獨立header、trailer、marker-only、flush或padding beat。完整source／accepted-transfer前提與逐token對帳見 [RTL_PRODUCER_COUNT_TRACE](RTL_PRODUCER_COUNT_TRACE.md)。沒有把純symbolic算式或未執行的simulation冒充DUT測量。

舊123792 B的具體依據已找到：Git最早可見import `95a1e24c6`已有Host `15474*8`，同版本packet_sync使用 `< slotLength`／`= slotLength`，輸出1＋15472＋1＝15474 beats。current compiled RTL改為`slotLength-2`，Host常數則仍保留舊值。差異精確為 **2 beats／4 complex samples／16 B**，不是UDP/IP/Ethernet header。

packetizer忽略producer TLAST來決定UDP分片，改依Host指定transfer_size／MSS計數。UDP stack的8-byte header不屬於application payload；未找到current path額外2 beats producer。見 [RX8_PACKETIZER_CONTRACT](RX8_PACKETIZER_CONTRACT.md)、[AUTHORITATIVE_CONTRACT](AUTHORITATIVE_CONTRACT.json)。舊Host若仍指定123792，不能保證取得合法單一window；不能靠延長timeout、額外TX或padding補滿。

## Source與歷史交叉核對

- 沿用原successor BOOT／application／profile身分；前輪直接輸入重新SHA核對，沒有讀板或重新宣告當前session。原始source／evidence全部唯讀。
- 五個UDP exporter modules與successor generated compile inputs逐byte相符。fragmenter內slice actual generated XCI、synth wrapper、RX netlist均為bypass；封裝repo中殘留的另一個wrapper值沒有當成當前build input。詳見SOURCE_INPUTS與COMPILED_EXPORTER_MATCH。
- [HOST_LENGTH_ORIGIN_TRACE.tsv](HOST_LENGTH_ORIGIN_TRACE.tsv)列37個直接路徑／profile／test常數位置，另有1筆current RTL推導及6筆歷史raw觀測，合計44列，區分legacy constant、舊profile傳遞、current RTL推導與empirical capture；Git query原始輸出在evidence內。import之前的來源未臆測。
- [HISTORICAL_RX8_LENGTHS.tsv](HISTORICAL_RX8_LENGTHS.tsv)覆蓋31個RX8 manifests、34份transport receipts。找到6份保存raw：5份5.25GHz／BW_HIGH及1份2.4GHz／BW_HIGH，皆123792 B，receipt皆16包、尾包912 B。這些run目錄未找到獨立PCAP；source／BOOT缺乏直接部署身分的欄位保留UNKNOWN。
- 其餘receipts為27筆0-byte及1筆20-byte observed payload；20 B是失敗／不完整觀測，不是合法RX8 frame。未找到123776-byte successor歷史raw；**`NO_AUTHORITATIVE_HISTORICAL_CAPTURE_FOR_CURRENT_SUCCESSOR`**。沒有用舊capture覆蓋current RTL。

## 隔離candidate與最小差異

本任務 `candidate/` 內：

| 檔案 | 改動 |
|---|---|
| `lib/radio_control_10392.cpp` | 只改SPLIT8 byte count：15474×8 → 15472×8 |
| `analyze_rx8_visibility.py` | EXPECTED_BYTES→123776；新增exact file-byte guard，避免odd尾byte被int16讀取忽略 |
| `rx8_frame_contract.py` | 純length adapter：完整attempt datagram vector／sample count嚴格檢查，重用原I/Q解析 |
| `lib/udp_transport.cpp`與headers | 原封存source逐byte不變 |

原dynamic-buffer公式自動由50062變50064，未改公式或reset策略；Host allocation／receive completion依expected bytes參數運作。沒有改I/Q排列、Q15、marker interpretation、DSP、trigger、shared library或RTL。其他split／profile不取得新資格。

exact diff：[SOURCE_DIFF](SOURCE_DIFF)；來源／candidate身分：[SOURCE_IDENTITY.json](SOURCE_IDENTITY.json)；實際g++命令、object與測試binary hashes：[BUILD_RECEIPT](BUILD_RECEIPT)。此binary是無真實socket的offline contract probe，**不是live runner**；本輪沒有新增live launcher。

## 離線結果

固定11個synthetic cases全部達到預期判定：exact PASS；−8、−16、＋8、＋16、錯誤尾包、額外datagram8/16、odd＋1、missing tail及truncation全部reject。完整fixture產生30944個Q15 samples，與獨立預期逐值相同；首尾／SSR2 deinterleave／marker位置正確。接收buffer canary、copy exact及address/undefined sanitizer檢查通過。

一項重要分層結果：原receive core收到完整16包後會返回complete，即使mock queue還有第17包；新adapter對完整attempt shape明確reject。未來必須保留完整PCAP證據，不能將receiver返回complete等同無extra packet。

舊Host expectation收到本次exact fixture時，實際mock返回 `unexpected_datagram_size`，已拷貝122880 B；不是等待16 B、reshape error或成功補零。詳見 [RX8_PARSER_CONTRACT](RX8_PARSER_CONTRACT.md)、[OFFLINE_CONTRACT_TESTS.json](OFFLINE_CONTRACT_TESTS.json)。

首輪LeakSanitizer因環境ptrace限制失敗，原attempt保留；只關閉不支援的leak檢查，address／undefined檢查保留，再跑同一case list。未修改DUT功能，未調fixture求PASS；限制見HARNESS_CHANGELOG。

## 下一步與停止

唯一future proposal：**RX7.2x PRE → RX8 diagnostic → RX7.2x POST**；上限3 processes、6 TX reservations、6 triggerTX、3 triggerRX，無retry。當時仍須核對session／owner／專用route、launcher候選綁定及UART／passive observer；[完整proposal](RX8_LIVE_PROPOSAL.md)只提案，未執行。

本輪Actual TX=0、TX reservation=0、triggerTX=0、triggerRX=0、board commands=0、real sockets=0；沒有SD操作、FPGA build、BOOT修改、MP4操作或板卡ownership變更。完成資格化與文件後停止。
