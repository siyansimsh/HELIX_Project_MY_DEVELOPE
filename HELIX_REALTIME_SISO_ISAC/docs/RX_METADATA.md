# RX identity、封包完整性與RF時間契約

本單元先稽核目前repository路徑，再實作隔離的RXM1 Host codec／bounded assembler。沒有修改共用SDK／RTL／firmware、原native binary、12 TB／25ms閘或BOOT；沒有實板入口。本章Host候選另已有[隔離RTL producer](RXM1_RTL.md)模擬及resource synthesis；後續[reference RX72邊界](RX72_BOUNDARY.md)已有full FFT／wrapper／vendor FIFO的隔離模擬；實板來源／clock整合、socket adapter與現有Dashboard整合仍未完成。

## 實際來源觀察

`results/rx_metadata_source_001/RX_SOURCE_AUDIT.json` pin 14份完整source及精確line anchors，副本保存在該root的`source_archive/`。這是source觀察，不把`fpga/HELIX.tcl`或IP_REPO視為部署身份；當前板卡身份UNKNOWN。

| 路徑／符號 | 已觀察行為與限制 |
|---|---|
| `lib/udp_transport.cpp::recv_exact_datagrams` | 檢查來源IP／port、每包長度、MSG_TRUNC及已觀察的SO_RXQ_OVFL；`datagram.index=fragment_index`是Host receive order，時間為CLOCK_MONOTONIC，不是wire sequence或RF ticks |
| `lib/streamer.cpp::receive(vector)` | trigger一次total bytes，之後逐grid期待自己的MSS／tail；沒有wire grid identity來證明grid切分。新格式不能直接交給此函式 |
| `packet_fragmentation.v`／`stream_manager_top.v` | 64-bit資料送UDP，按MSS／transfer_size製造TLAST，完成回WAIT_TRIGGER；檢查的路徑沒有插入grid／packet header |
| `packetizer_top.vhd` | 有saveTime／timestamp訊號，但timestamp counter process與SEND_TIME branch被註解；active mux輸出channel／power／noise／CFO／terminal beat，不能因訊號名存在就宣稱可讀RF ticks |
| `streamer::unpack_metadata` | 按flags解析別條metadata socket；沒有共同wire grid key。CFO數值換算固定240 kHz，LOW／30 kHz尺度尚未在此合格；CFO數值不是CFO phase epoch |
| `packet_sync.vhd` | sync／valid gated輸出，不是free-running ADC；無輸出不等於RF能量為0 |
| `OFDM_demod_TOP_v3_wrp.vhd` | 12-bit subcarrier／5-bit symbol局部counter、trigger marker及TLAST，未在檢查的輸出路徑送單調RX grid sequence／sample ticks |
| `rx_driver.c`／`rfdc_driver.c` | enableRX(false)脈衝reset；triggerRX寫transfer_size；setNCOfreq會ResetNCOPhase。未在檢查的packetizer輸出建立reset／sync／CFO／CPE／NCO epoch |

UDP不保證交付、去重或順序；應用層身份與缺失處理需明訂，見[RFC 768](https://www.rfc-editor.org/rfc/rfc768.html)、[RFC 8085 §3.3](https://www.rfc-editor.org/rfc/rfc8085.html#section-3.3)。SO_RXQ_OVFL只描述觀察到的Host socket queue事件；缺少overflow訊息不證明全路徑無掉包。現有length／source檢查仍有價值，但同長度swap或duplicate可保留所有長度，得到不同raw。

Library的pre-CE command bit與目前reference packetizer也不能只靠同名檔案認定共同部署；本稽核未證明其實體互通。既有成功raw／CRC／DMRS證據保持原身份，沒有以source能力反推歷史執行功能。

## RXM1 wire候選

每個UDP payload前置128-byte LE header，後接原始RX7.2x bytes；不與legacy自動猜格式。profile1固定本任務exact4.900GHz／BW_LOW／30kHz／1740×14個complex int16 grid，raw97440 bytes。domain1表示頻域grid，不是ADC IQ。profile欄位是producer宣告，需由整合的profile/readback／source identity核對。

| Byte offset | 型別 | 欄位 |
|---|---|---|
| 0 / 4 / 6 | bytes4／u16／u16 | magic `HRX1`／version1／header128 |
| 8 / 12 | u32／u32 | validity flags／data domain1 |
| 16 / 24 / 32 | u64×3 | RX instance nonce／RX reset epoch／grid sequence |
| 40 | u64 | tick：grid symbol0之FFT window第一個useful ADC sample的sample-clock counter；須由同一grid來源傳遞 |
| 48 / 56 / 64 / 72 | u64×4 | sync／CFO／CPE／NCO epochs |
| 80 | u64 | sample-clock epoch |
| 88 / 92 | u32×2 | tick rate numerator／denominator Hz |
| 96 / 100 | u32×2 | grid_bytes97440／payload_offset |
| 104 / 106 / 108 / 110 | u16×4 | payload_bytes／packet_index／packet_count12／profile1 |
| 112 / 116 / 120 | u32／u32／u64 | tick domain／producer fault mask／reserved0 |

payload最多8192 bytes，offset必須index×8192，尾包7328 bytes；每個grid共12包，含headers總98976 bytes。full UDP payload變為8320 bytes；實際UDP stack／MTU與fronthaul buffer大小需重新驗證，不能沿用舊8192-byte receiver。實體MTU／IP fragmentation尚未合格；message size原則見[RFC 8085 §3.2](https://www.rfc-editor.org/rfc/rfc8085.html#section-3.2)。

flags bits0..4為tick、sync、CFO、CPE、NCO欄位有效。未有效欄位必須0，Host API回None；有效epochs必須非零。有效tick可為0，但clock_epoch、rate numerator／denominator須非零且tick_domain=1；domain1明訂上表的ADC sample-clock anchor，不能把fabric cycles／valid beats或Host時間換名填入。未知flags／domain／profile／reserved／geometry皆拒絕。

所有封包須攜帶同一個frozen grid context，不能逐包讀live counters。nonce／epoch／sequence非零64-bit，不wrap；nonzero fault mask使assembler保留partial狀態並停止，隔離producer的fault mask定義見[RXM1_RTL](RXM1_RTL.md)，實體來源仍待整合。nonce不是BOOT identity、授權或TX transaction token；RX sequence本身不能把TX與RX配對。payload內容沒有新增CRC或驗證碼，這是framing／association契約；實體傳輸integrity與解碼CRC仍需獨立驗證。

tick與phase validity只是producer assertion，不是reviewed qualification。還需實際ADC／decimation／sync／FFT時間來源、reset tree、sample counter與grid的同一性、phase correction行為、CDC與routed timing。symbol0 tick推到DMRS symbol2觀測的offset／CP mapping亦須核對；不能直接當DMRS時刻或ADC全時域記錄。`Context.timing_assertions()`一律保留`physical_time_qualified=false`、`phase_coherence_qualified=false`，不解除現有RD gate。

## 有界重組與缺失語義

`transport/rxm1.py::Assembler`是單一actor的pure Host候選，無sockets、commands、reset或重發。constructor要求明確nonce、epoch、first_sequence；default window4（可1..4）、timeout100000us（可1..1000000）。first_sequence須由受治理的producer起點／handshake得知，不能猜最近Host ordinal；實體bootstrap／register transport仍未整合。本章早期QA的起點與header是Host model值；後續[RXS1](RXS1_SESSION_RECEIVER.md)另以真正producer／CDC component與frozen RTL banks驗證first sequence reservation，不能把兩個證據層級混用。

最多保留4×97440=389760 bytes的packet payload及固定上限metadata。完成但較晚的grid等待前方identity，再按sequence交付。`counts.datagrams`只計已解析且matching session、被接受／判為duplicate或stale的封包，不是全部wire arrivals的分母；錯誤保留first_error與snapshot。輸出events交給caller後不留完整history；caller亦須使用有界queue。組裝輸出的bytes可能暫時再占一個window，389760是**retained payload**峰值，不是process RSS／整機memory peak資格。

Caller在每次poll及feed以前先呼叫`expire(now_host_us)`，收集回傳events，再呼叫`feed(datagram,now_host_us)`；idle時亦需poll expire。這樣晚包到達前先保存gap，不會在後續解析失敗時丟掉已移除的gap。未expire且deadline已到的feed以`EXPIRE_REQUIRED_BEFORE_FEED`拒絕並保留buffer，視為caller contract錯誤。Host monotonic clock只決定assembly residence，從未填入RF tick；duplicate不延長first-observation deadline。

| Event／錯誤 | 語義 |
|---|---|
| COMPLETE | 12個不同wire packet indices、exact geometry、同一frozen context；raw SHA可核對。不是CRC PASS、TX pairing或RF continuous資格 |
| DUPLICATE | 尚保留的packet index與bytes相同，不多算grid；conflicting duplicate停止 |
| STALE_UNVERIFIED | sequence已退休，先前bytes不再保存；不能宣稱它與舊payload相同，也不解碼為新grid |
| PARTIAL_GRID_GAP | deadline／explicit close時的received mask、精確缺packet indices及已收partial packets；無補零完整raw、無CRC評估 |
| GRID_NOT_OBSERVED | 後方sequence使前方身份進入window，但前方無packet；不猜12個UDP packets已丟失、不指認掉包位置 |
| epoch／nonce改變、context衝突、window超額、fault、clock回退、invalid wire | poison owner，first error保留；snapshot仍能保存partial證據，不自動收養新session、evict或跨epoch拼資料 |

每個slot的timer從首次被觀察／由後方sequence證明需要等待時開始。`close()`只flush目前window，不憑空補造未觀察的未來grids；最後sequence MAX64之後拒絕續跑。這是有界Host重組，沒有新physical producer的soft-reset／session恢復資格。

## 已執行證據

```bash
HELIX_REALTIME_SISO_ISAC/scripts/audit-rx-metadata \
  --root HELIX_REALTIME_SISO_ISAC/results/my_rx_source_001
HELIX_REALTIME_SISO_ISAC/scripts/test-rxm1 \
  --root HELIX_REALTIME_SISO_ISAC/results/my_rxm1_001
```

第二個runner預設讀保存的`rx_metadata_source_001`。執行前封存本子專案sources，從archive啟動worker，保存Python binary／command／source／PID terminal身份與raw descriptors；root只用一次。有限worker目前只在admission檢查stop，完成當前bounded QA再返回，沒有新增live CLI stop資格。

`rxm1_host_002`的27個unit tests通過：schema／LE／geometry／unknown flags、tick／phase缺失、reorder／duplicate／conflict、reset／fault、partial／整grid gap、deadline／clock、close、64-bit carry／exhaustion及window bounds。1,000個synthetic grids／12,000個datagrams按四grid反序及封包反序輸入，完整交付且retained payload峰值389760 bytes、結束0。不是1,000次新acquisition或RF吞吐率。

另外以歷史`_004`的97440-byte RF raw作**保存bytes＋Host構造RXM1 header**，12包換序後恢復同一SHA `9a68cc4ff5c632035de25aabfe704262c460070a0e29090fbd4459d2e9100d72`。沒有當年的wire headers或phase／tick資料，沒有重跑RF／CRC；原raw／歷史收據原位不改。另兩份離線swap／duplicate bytes長度皆97440、legacy shape皆完整但SHA不同；這證明shape-only觀察限制，不證明歷史RF真的遇到該故障。

隔離RTL producer已完成24個SV情境、實際RTL headers／13grids／156包與Host核對及43 BRAM resource mapping；詳見[RXM1_RTL](RXM1_RTL.md)。後續[RX72_BOUNDARY](RX72_BOUNDARY.md)已核對reference accepted-grid／I-Q mapping並接隔離producer；下一步為metadata-preserving transport／clock-reset、C++/socket與RX status bootstrap、sample／phase lineage、整合CDC／timing。尚未提供實板base map／producer整合、RX enable控制或RF命令。

Host-only階段的完整回歸`HOST_NETWORK_TESTS_043.json`為272/272 PASS。`RXM1_FINAL_AUDIT_002.json`核對14份RX sources、所有201個prior source hashes未變、當時206 source hashes、293 registry rows皆terminal、1個matching QA child witness、80 shared hashes／6歷史descriptors與原native binary。收據SHA見[EXPERIMENT_INDEX](EXPERIMENT_INDEX.md)。

版本保留：`rxm1_host_001`有26 cases／`HOST_NETWORK_TESTS_042`271項；002有27 cases，新增constructed telemetry counter耗盡時整批退休的atomic precheck，避免同次返回的前段events被丟失。counter seed不是實際MAX64次流量；舊來源archive與收據不追補成新版。

新增transport進度：參見[RXM1_TRANSPORT](RXM1_TRANSPORT.md)。保存的reference RTL packets通過新frame CDC與原UDP/IP/Ethernet serializers，16情境／144 frames的checksum與bytes核對、5 RAM blocks／兩個INIT0 FDPE OOC mapping通過；實際SDK4個loopback cases確認連續多grid仍需新datagram owner。這尚未接完整producer／實際top、RX status bootstrap或實體socket；MTU／CDC／routed timing／RF時間及phase資格維持未完成。
