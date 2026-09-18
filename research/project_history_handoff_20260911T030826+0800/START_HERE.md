# HELIX / ZCU208 / XM655 全專案歷史交接

## 一頁導讀

本專案最初的目標，是在 ZCU208/XM655 上把 HELIX 由公開的 Host、10GbE 與 I/Q cable loopback 範例，推進到可由 RFSoC ADC/DAC 直接收發的 Direct-RF 系統，並能以可追溯的封包、CRC、BER 與中間觀測資料驗證 PHY。後來目標擴展到 arbitrary-byte P0、MP4 與 sensing；但多次「成功後同設定失敗」顯示 communication baseline 尚未穩定，因此 2026-08-06 起主線改為先建立可重現、可歸因的通信基準。2026-09-03 又把主線收斂為 **exact 4.900 GHz、BW_LOW、SCS 30 kHz、n_re=145、QPSK、490/1024、TX7.2x→RX7.2x→Host**；RX6 保留為 dormant、可重開的缺陷線，MP4 與 live sensing 暫停。[EV-005, EV-039, EV-040]

真正完成的能力包括：Host/10GbE 資料與控制流程、I/Q cable loopback、Direct-RF BOOT 產生及實際上板、2.4/4.95/5.25 GHz 與多 split/modulation/rate 的 conducted/OTA 實驗、完整 UDP fragment 計數與 `MSG_TRUNC` 邊界觀測、RX6/RX7.2x 解碼、P0 arbitrary-byte protocol 與一次 11,875-byte live exact reconstruction，以及多代候選 PL/BOOT 的 build、部署、拒絕與 rollback。這些完成項目各有適用條件；59/60、單次 5/5、20/20 或 1/1 都不等於已建立穩定 baseline。[EV-007, EV-013, EV-019, EV-020, EV-021]

擷取時正在處理的是 exact4900/BW_LOW 的 **0-byte host receive**。修正接線並冷開機後的代表性 run 仍為 0/97,440 bytes、0/12 datagrams，Host 在約 207 ms 的 data-socket wait 得到 `timeout_no_data`；這只把失敗界線放在 Host UDP 接收端，沒有證據可宣稱 ADC、BW_LOW downsampling、PSS、`packet_sync`、RX split export 或 PL reset 中哪一段首先失敗。候選 A/B/R 已完成離線功能驗證，但候選 001 lineage 污染、候選 002 timing coverage 不完整；後續 constraint-closure fresh013 在截止點只完成 synthesis 與 reset/CDC audit，狀態為 **IN_PROGRESS**，尚未 implementation、route、BIT/XSA、BOOT、部署或 live validation。[EV-041–EV-051]

本包的正式截止時間是 **2026-09-11T03:08:26+08:00**，repo 為 `/home/lab609/HELIX_Project_My_Develope`，branch `checkpoint/2026-09-04-helix-state`，HEAD `4439a768135ac33a480bd41ff81d130d798d99b2`。擷取時有 4 個 tracked modified files、165,013 個 untracked paths；完整 status 與 tracked diff 已封存於 `evidence/cutoff/`。package 目錄是在該 snapshot 之後建立，所以不屬於 cutoff status。[EV-001–EV-004]

可還原的時間範圍從 2025-12-23 的 Git 初始匯入，到 2026-09-11 01:04:26 +08:00 的 fresh013 checkpoint，再以 03:08:26 為資料截止點。原始證據主要來自 Git、repo 內 docs/research/results/experiments、可讀的 `/tmp` candidate manifests、Vivado reports/source receipts、run manifests/logs/raw packets/decode reports，以及一份目前可讀的 constraint-closure Codex session checkpoint。缺口包括：不可讀的舊 ChatGPT/Codex 對話、未匯出的使用者終端與部分截圖、已不存在或未納入包內的 `/home/tron-rd` 大型 build tree、過往 SD/板上 active BOOT 的 cryptographic attestation，以及若干 source→BIT/XSA→ELF/BOOT→deployment→run 斷鏈。使用者確認的換 SD 或冷開機保留為操作證據，不升格成 running-image hash 證明。

本包識別出 **8 個不同完整 BOOT SHA-256**，另有 **2 個只有 BIT/XSA、沒有 BOOT 的 exact4900 候選映像 lineage**；fresh011/fresh012/fresh013 等 source/synthesis-only 候選不列入這 10 個可程式化映像版本。採嚴格計數，本地記錄有 **9 次明示 SD deploy/restore** 與 **11 次明示 boot**，共 20 次 deployment/boot 操作；run manifest 中僅有 `boot_session_id` 的群組聲明不重複計為實體開機。這 20 次中有些是 manifest 或 operator attestation，並非每次都有 SD readback 或 running-core hash，可信度逐列記在 `BOOT_AND_DEPLOYMENT_HISTORY.csv`。

閱讀順序：先讀本檔掌握轉折，再以 `DEVELOPMENT_TIMELINE.csv` 查事件，以 `BOOT_AND_DEPLOYMENT_HISTORY.csv` 查 source/build/image/deployment/run lineage，最後用 `EVIDENCE_INDEX.csv` 開啟原始證據。`EV-*`、`DEV-*`、`HW-*` 是三份表的穩定索引，不代表證據強度。

## 證據語意與使用限制

- **MEASUREMENT/PROVEN**：manifest、raw packet、decoder report、UART/register readback、Vivado report 或可重算 hash 直接支持所述範圍。
- **OPERATOR CONFIRMATION**：使用者確實確認換卡、接線、衰減或冷開機；它支持操作發生，不證明 active PL/BOOT 的內容 hash。
- **SOURCE/SIMULATION/BUILD**：只支持 code path、模擬或工具產物。除非有 deployment 與 run 證據，不得寫成上板成功。
- **INFERENCE/LIKELY**：符合多項證據的工作假設，仍欠可區分的 block-level evidence。
- **UNKNOWN**：本地證據無法連接。時間衝突、同檔名覆寫、image identity 斷鏈均保留 UNKNOWN，不由 mtime 或今天計算的 hash 補齊。

正 WNS/WHS 只有在 clock coverage 完整、沒有相關 no_clock/unconstrained 缺口時才可稱 closure。單次成功與成功/失敗混合結果完整保留。2.4、4.9、4.95、5.25 GHz，BW_HIGH/BW_LOW，RX6/RX7.2x，以及 P0/MP4/sensing 必須分開解讀。

## 歷史演進

### 0. 公開 HELIX 匯入與最早本地證據（2025-12-23 至 2026-06-18）

**問題。** 公開 HELIX 提供 Host/10GbE、ARM 控制與 PL PHY，但當時本地還沒有一條可證明 Direct-RF 上板的 lineage。Git 最早可見事件是 2025-12-23 的 public source import；這只證明 source 存在，無 build/deploy/run 證據。[DEV-001, HW-001, EV-004]

**嘗試與結果。** 2026-06-18 建立第一份可讀的 runner dry-run manifest，固定 2.4 GHz、BW_HIGH、TX7.3/RX6 和 DAC +400 MHz、ADC -400 MHz converter request，但 `dry_run=true`、0 TX、0 RX，硬體被明確跳過。因此它是 Host contract 證據，不是上板證據。[DEV-002, HW-002]

**當時決定與後來修正。** 先完成 Host command/run artifact 結構，再接實體 I/Q 路徑。repo 中 `sdimage/BOOT.bin` 在本次截止時可讀，SHA-256 為 `cc7f87e9…455c`；其 mtime 與今天的 hash 不能回答何時 build、是否上板或曾驅動哪次 run，所以只列為 reference artifact。[HW-002A, EV-055]

### 1. Host／10GbE／I/Q cable loopback 基準（2026-07-10）

**問題。** 在改 RFDC 與 BOOT 前，要先知道 Host command、10GbE transport、TX packetization、RX export 與解碼能否在原始 I/Q cable loopback 上閉合。

**嘗試。** 修正 Host MTU 與 socket buffer，分別用 TX7.3→RX6 與 TX7.2x→RX7.2x 跑 5-packet smoke。每個 RX6 payload 是 2,688 bytes；RX7.2x grid 是 97,440 bytes、12 個 UDP datagrams。[DEV-003–DEV-005, EV-005]

**結果與決定。** 兩條路徑都有 5/5 接收，解碼 BER 0/107,520；Host transport 與兩種 RX export 因而成為 Direct-RF 前置 reference。這是小樣本、特定線纜與設定的 baseline，不能外推成 RF、其他 carrier/BW 或長期 reproducibility。

### 2. Direct-RF 動機、RFDC／firmware 修改與首次上板（2026-07-05 至 2026-07-16）

**問題。** 原作者回覆指出公開 bitstream 不是 Direct-RF；只改 Host carrier 不會把 XM655 ADC/DAC data path 變成需要的 single-tile Direct-RF 架構。ARM 開機時的 `NCO_init()` 還會覆寫 Vivado RFDC NCO。

**嘗試。** 在 Vivado 2022.2 將 RFDC 設為 3.93216 GSPS：ADC20 real→IQ、decimation 8、NCO -0.4 GHz；DAC00 IQ→real、interpolation 8、NCO +0.4 GHz。ARM `main.c` 停用 `NCO_init()`；FreeRTOS A53 app 納入 xilffs，並處理 Vitis `libidn.so.11`/`use_strfunc2` 問題。BIF 由 FSBL、PMUFW、Direct-RF PL 與 HELIX FreeRTOS app 組成。[DEV-006–DEV-009, EV-006]

**結果。** 2026-07-05 已完成 build/package，golden `BOOT_directrf_with_pmufw.bin` 的保存 hash 為 `0da7ec42…793c`；當時報告清楚寫 runtime 尚未完成。2026-07-15 才有 SD replacement/boot 與第一次 Direct-RF live bring-up；接著修正實體端口與 radio TX 不應 fragment 的送法，在 2.4 GHz conducted、20 dB、BW_HIGH、TX7.3/RX6 得到 5-packet 成功。[HW-003–HW-006, EV-005, EV-006]

**當時決定與後來修正。** `0da7…` 成為後續所稱 golden Direct-RF lineage。後來可以 byte-identical 重建 archive BOOT，但沒有 running-core hash，所以每次 run 仍只可寫「operator/manifest linked to golden」，不能把 archived file identity 當成即時板上 attestation。

2026-07-16 的 5 RX splits × 4 TX splits matrix 有 20/20 transport cells；RX6 的四種 TX split 合計 BER 0/86,016，其他 intermediate splits 只完成 transport check。這證明單次 Direct-RF split matrix 可運作，不證明所有 split 都完成 strict decode，更不證明 reproducibility。[DEV-011, HW-007, EV-008]

### 3. n_re、split、carrier、conducted 與 OTA 擴展（2026-07-17 至 2026-07-31）

**問題。** Direct-RF 可通後，專案要找出可靠的 resource-grid、split、modulation/rate 與 RF 條件，並理解為何相同設定偶發 failure。

**嘗試與證據。** 2026-07-17 的 n_re A/B/A：145 得 5/5，改 73 得 1/5，再回 145 得 5/5；另一些 n73 alternate TX split 又可 5/5。當時懷疑 mapper/reset/initialization，但沒有內部訊號證明，工程上先凍結 n145。[DEV-012, EV-009]

2026-07-18 的 2.4 GHz OTA、無 attenuator 5×4 split matrix，transport 19/20 cells full，strict 11/20；選定的 TX7.2x→RX6 與 TX7.2x→RX7.2x 各有 5/5 BER0。這是一個 OTA snapshot，不能升格為穩定 OTA baseline。[DEV-013, EV-010]

P01 在 2026-07-22 三次 20 packets 得 20/20、20/20、19/20，aggregate 59/60。當時一度接近把它當 baseline，後來 evidence governance 明確撤回這個說法：最後一包有 3,531 wrong bits，59/60 就是反例，不是 reproducible。[DEV-014, EV-011, EV-012]

P02–P07 擴展 QPSK/16QAM/64QAM/256QAM、rate 490/900 與 RX6/RX7.2x。成功和失敗都存在。P02 一個失敗 packet 已完整收到 97,440 bytes/12 datagrams，沒有 truncation/drop；grid/EVM/decoding 仍偏離。這使該 packet 的 fault boundary 越過 Host UDP transport，卻仍不能把每個 RX failure 都歸因到 PHY，也不能把 exact4900 的 0-byte timeout歸入同一機制。[DEV-015–DEV-017, EV-013, EV-014]

2.4 GHz OTA 後續曾有 20/20，但前面已有 12/20、19/20；所以只是 transient pass。4.95 GHz BW_LOW OTA campaign 是 0/5/no-data，且 **4.95 不等於 exact 4.900 GHz**。5.25 GHz BW_HIGH conducted 的 G03 先 5/5，晚些同型 run 0/5；G11 prearm 仍 0/5。這一組證據讓「換 carrier/port/初始化順序就已修好」的判斷失去支持。[DEV-018–DEV-021, EV-007, EV-015, EV-016]

### 4. Host transport、decoder、資料格式與初始化除錯

**問題。** PHY CRC fail、host timeout、短封包與錯誤 grid 不能只靠最終 BER 區分；runner 本身、fragment shape、split decoder 與 reset/order 都可能造成假象。

**已做工作。** Host receiver 改用 `recvmsg(MSG_TRUNC)`，保存 expected/observed datagram count、fragment length、truncation、kernel drop 與每 packet raw bytes；RX7.2x 的 97,440-byte contract 可由 11×8,192 + 7,328 bytes驗證。runner 保存 exact command、manifest、run.log、transport JSON 與 fail-stop state。decoder 能分開 RX6 codeword 與 RX7.2x grid，已用 known-good captures/replay 驗證，不能把所有 failure 歸於 MATLAB/Host decoder。[EV-013, EV-014, EV-043]

**初始化方向。** 做過 prearm、rearm-per-packet、reinit-platform-per-packet、source-faithful order、GPIO hard reset 與 RX enable/readback 等路徑。這些實驗有些改變結果、有些無效，但沒有一個建立跨 session 穩定 baseline。register readback 只證明 command parser/AXI-visible configuration，不證明 ADC samples 穿過同步與 export pipeline。

**後來修正。** `timeout_no_data` 只證明 Host data socket 在 deadline 前沒有 datagram；它不是 RF、PSS、`packet_sync`、PL 或 firmware root-cause 證據。某個完整 packet 的 UDP clean 也不能泛化排除所有 run 的 Host loss。[EV-043]

### 5. P0 arbitrary-byte、MP4 與 sensing（2026-08-03 至 2026-08-06）

**已實作。** 2026-08-03 完成 HLXAPPV1 application framing、固定 fixture/chunk identity、sequence/CRC、assembly 與離線/no-TX gates；這時只有 implementation 和 offline validation，尚未 live。[DEV-022, EV-017]

**物理修正。** 2026-08-04 依 XM655/MFB 實際連接修正 port mapping，並重新跑 Host 測試。舊標籤不再被當成電氣真相。[DEV-023, EV-018]

**live 結果。** R1/R2 都把 transport 做完整，但第一個 measured chunk fail、其餘 packets exact。最後用 sacrificial transition sequence，7 packets 全部收到並通過 CRC，重建的 11,875 bytes 與 source fixture SHA-256 `777e…` 完全相同。這證明 arbitrary bytes 在一個限定 live sequence 可行；因依賴 sacrificial transition 且沒有 repeat campaign，它是 feasibility pass，不是通信 baseline。[DEV-024–DEV-026, EV-019, EV-020]

**MP4 與 sensing 的界線。** MP4 沒有 live 傳送。sensing 有規劃、離線 channel/資料產品與 observability 設計，但沒有完成 live slow-time micro-Doppler 或 range-Doppler validation。不得把 P0 fixture reconstruction 改寫成 MP4/sensing 已完成。[DEV-027]

**方向轉換。** 2026-08-06 起停止功能擴張，先解決 conducted reproducibility；P0/MP4/sensing 被凍結而非刪除。[DEV-028]

### 6. RX6 不穩定與 earliest-divergence 搜尋（2026-08-18 至 2026-08-21）

**症狀。** 2.4 GHz BW_HIGH TX7.2x→RX6 的三次 20-packet repeat 合計 54/60 CRC，transport 60/60；因此至少這批 RX6 failure 不是 Host 未收到資料。[DEV-029, EV-022, EV-023]

**RX7.2x 與 RX8。** RX7.2x exported grid 有 20/20 success；RX8 capture 與 A/B/A（RX7.2x→RX6→RX7.2x）得到 20/20→19/20→20/20。它把問題聚焦到 RX6/其鄰近 processing，但不是同一 packet 的完全同步 split，也沒有 active BOOT hash。[DEV-030, EV-024, EV-025]

**side information。** same-packet block2/CE 分析找到一個 all-codeblock failure 與 CE anomaly 同時出現，因此最早可見 divergence 不晚於 CE；但 RX6 還有 CB2-only phenotype，不能宣稱 CE 是唯一 root cause。[DEV-031, EV-026]

**pre-CE candidate v1–v4。** 為看到 LDPC 前資料，恢復 Vivado 2022.2/SD-FEC build context並建立 sidecar：

- v1 BOOT `7b9a…` 用到錯誤 RFDC handoff，no-TX readback為 F/F/F、TX 保持 0，部署後立即拒絕；沒有 Direct-RF live data。[HW-020–HW-024, EV-027]
- v2 BOOT `7460…` 恢復 Direct-RF RFDC；live 收到 RX6 2,904 bytes，metadata 0/104,432，raw 又被 cleanup 刪除，因此無 BER/CRC。後來發現 R0[9] export sequencing 問題。[HW-030–HW-035, EV-028]
- v3 BOOT `3f4e…` 收到 2,904 bytes、BER 2,362/21,504，metadata仍 0。[HW-040–HW-044, EV-029]
- v4 BOOT `3b324…` 收到 2,904 bytes、BER 10,720/21,504，metadata仍 0；STATUS0 顯示 12,180 input words與 TLAST、FIFO read 有活動，但 output TLAST 沒出現。離線 block evidence 指向 sidecar 自己把 104,432-byte frame送進 16,384-byte checksum FIFO，TLAST arbitration 因而卡住。這是 **觀測 sidecar 的 measurement-path root cause**，不等於 RX6 CRC root cause。[HW-050–HW-053, EV-030]

golden comparator 的 operator-only image中，CB0/CB1 exact、CB2 有 3,599/7,200 bits錯誤；它保留 CB2-localized phenotype，但 image identity 不足。C=3 LDPC packing 的 undefined behavior 已由 ASan/source證明並修正，卻沒有 historical register/readback 把它和任一 packet failure 因果連接。[DEV-037, EV-032]

LDPC handshake discriminator BOOT `fb567…` 實際部署並跑一包：accepted=363、stalled=0，但三個 CB 全部近隨機失敗。因 Host 與 RTL 同時變更，這不是 clean A/B；只能反駁該包的簡單 downstream stall，不能解釋原始 CB2-only failure。[HW-070–HW-074, EV-031]

### 7. atomic fork、lineage 失真與 RX6 被降為 dormant（2026-09-01 至 2026-09-03）

**atomic candidate。** `BOOT_atomic_fork_v1.bin` hash `224b…` 在 build 時有 source/build receipt，明確標示當時未部署；後續 manifest/operator evidence 才把它連到 SD deploy/boot。第一個 1/1 CRC pass 之後，三個 repeat 分別為 0/20、18/20、以及 12/20 received 且 CRC4/12。它沒有建立 fix 或 baseline。[HW-080–HW-085, EV-033–EV-037]

**R1 lineage correction。** 2026-09-01 R1 得到 20/20 transport、CRC11/20，但 runner 已和歷史版本不同，且最後可證明的 active image 可能仍是 atomic，沒有 golden restore receipt。因此原先「hardware-identical golden repeat」被撤回，R1 只保留為 runtime-profile repeat。[HW-086, EV-032, EV-038]

**被拒絕的 RX6 observability RTL。** 2026-09-02 的 passive observability v1 新增直接 CDC，route WNS -3.944 ns；v2 兩級 synchronizer 消除新 CDC，卻仍有 inherited RFADC→AGC 25 endpoints、WNS -0.100 ns。兩版都沒有 timing-closed BOOT，也從未部署。[HW-090, EV-046]

**決定。** 由於 RX6 無法先建立 stable conducted gate，2026-09-03 將 RX6 改成 dormant/reopenable defect track；這不是宣稱 RX6 不可修或 root cause 已知。[DEV-042, EV-040]

### 8. 轉向 exact 4.900 GHz／BW_LOW／RX7.2x（2026-08-31 至 2026-09-08）

**原因。** 應用要求 exact 4.900 GHz。先前 4.95 GHz campaign 不能代替 exact4900；而 n145 的目標 grid 在此 profile 使用 BW_LOW、SCS30 kHz，會同時啟用 x8 TX interpolation、RX downsampling/filter 與稀疏 valid cadence。為避開未解的 RX6 decoder/LDPC nondeterminism，主線選 TX7.2x→RX7.2x→Host。[DEV-040–DEV-043, EV-039, EV-040]

**Host closure。** waveform profile、carrier invariant、RX7.2x analyzer replay、no-TX readback與 campaign fail-stop contract 已完成。這些證明 command/config/Host analysis path，不證明 live exact4900 RF 通信。[DEV-041, DEV-043–DEV-045]

**第一次 Campaign A。** 2026-09-08 owner-confirmed golden cold boot 後，live run 0/97,440 bytes；後來確認接線有誤，所以只保留 setup-confounded，不作故障樣本。[HW-101, HW-102]

**corrected retest。** 只修正接線並再 cold boot，固定 4,900 MHz、conducted 20 dB、BW_LOW/SCS30、n145、QPSK、490/1024、TX7.2x/RX7.2x、1 priming+1 measured、MSS8192、IFG819。結果仍是 0/97,440 bytes、0/12 datagrams，約 207 ms `timeout_no_data`，無 CRC/BER。command parser、RFDC/NCO/config route與 RX enable/trigger 有 readback；沒有 PSS、`packet_sync`、ADC/downsampling 或 RX export activity evidence。[DEV-047, HW-103, HW-104, EV-041–EV-043]

### 9. TX ingress、packet_sync、frame-length/retrigger、ACK 與 fragmenter lifecycle

**候選機制。** code-path audit顯示 RX7.2x 雖繞過 RX6 LDPC decoder，仍經共用 PSS/`packet_sync` 與 UDP export。BW_LOW 的稀疏 valid 可能使原 `packet_sync` frame counting/latch 行為錯失邊界；TX ingress selected-ready、frame-length/retrigger、ARM trigger ACK 與 fragmenter lifecycle 也各有獨立可疑處。[EV-043, EV-044]

**已完成的離線工作。** A（TX selected-ready）、B（sparse-valid `packet_sync`）、R（retrigger/frame length）均有 targeted simulation/code-path evidence；ACK/fragmenter 是另一路 firmware/runner lifecycle 分析。這些結果支持候選機制與修改正確性，沒有 live block-level evidence 把任何一項定為 0-byte root cause。

**lineage 問題。** candidate 001 產出 BIT `3fc470…`、XSA `735066…`，卻意外帶入已拒絕的 RX6 observability files；即使 reported WNS +0.016/WHS +0.009，也有 no_clock 11,574、unconstrained 28,751，故拒絕且未封裝/部署。[HW-110, EV-044, EV-052]

**clean restoration。** candidate 002 由 canonical source 加 pinned clean atomic restorations 重建，只保留 A/B/R；BIT `34ed1f…`、XSA `40e14f…`，功能測試通過。原報告的 WNS +0.050/WHS +0.009 同樣不是完整 closure：缺 GT clock constraint 時 no_clock 11,573/unconstrained 28,749；加 diagnostic GT clock 後 coverage 歸零卻暴露 WNS -6.307、WHS -2.046。它沒有 BOOT，也沒有部署。[HW-111, EV-045, EV-053]

### 10. GT clock constraint coverage 與 cutoff 最新狀態（2026-09-10 至 2026-09-11）

fresh011 v10 修到實際 RF `axis_async_fifo` reset pin consumer，reset/CDC simulations通過；早先 v9 negative test其實碰的是 stale/non-leaf path。這只證明 reset topology/function，不證明 live timeout 的因果。[HW-112, EV-048]

fresh012 合成通過，但第一次 GT/MTS clock topology在 placement 因 Place 30-675/716 dedicated-clock rule 失敗，沒有 routed DCP、BIT、XSA 或 BOOT。[HW-113, EV-049]

fresh013 v11 改為 two-stage BUFG topology，明確沒有 `CLOCK_DEDICATED_ROUTE` override/waiver；截至 2026-09-11 01:04:26 +08:00，synthesis 0 errors/0 critical warnings，authoritative reset/CDC audit PASS，synth DCP已 seal。自然停止點是 `FRESH013_POST_SYNTH_POLICY_AND_IMPLEMENTATION`：**implementation/route 尚未執行，timing/CDC closure 未完成，任何 BIT/XSA/BOOT/deployment/live result 都不存在。** [DEV-055–DEV-058, HW-114, EV-047–EV-051]

## 已經做過，不應無理由要求使用者重做

### 已完成

- Host MTU/socket-buffer、10GbE fragment accounting、`recvmsg(MSG_TRUNC)`、exact command/manifest/log/raw/transport保存與 RX6/RX7.2x decoder plumbing。
- I/Q cable loopback的 TX7.3→RX6 與 TX7.2x→RX7.2x 小樣本零 BER reference。
- Direct-RF RFDC/firmware/BIF/BOOT build、首次 SD 上板、開機與多頻 live experiment；golden BOOT archive hash `0da7…` 已保存。
- n_re/split/modulation/rate、conducted/OTA、2.4/4.95/5.25 GHz 的既有 campaign；成功與反例都已歸檔。
- P0 protocol、offline gates、physical port correction與一次 11,875-byte live exact reconstruction。
- RX6 transport/CE/CB-level分析、preCE v1–v4、handshake與atomic candidate的 build/deploy/live/rejection歷史。
- exact4900 host profile、BW_LOW/SCS30 waveform validation、no-TX configuration/readback、corrected-cable retest與 read-only fault-boundary handoff。
- A/B/R 離線功能驗證、candidate001 lineage audit、candidate002 clean restoration及 GT clock coverage audit。
- fresh011 reset fix simulation、fresh012 placement fail-closed、fresh013 synthesis/reset/CDC seal。

### 已失敗；重跑同一版本與同一流程不會增加資訊

- 4.95 GHz BW_LOW OTA 既有 no-data/0-of-5 campaign；它不回答 exact4900。
- 5.25 G03 的 pass-once後同型 0/5，以及 G11 prearm 0/5。
- corrected exact4900 retest 的 0-byte结果；若無新增 block observation，原樣重跑只會增加相同 boundary 樣本。
- preCE v1 wrong-RFDC；v2/v3/v4 metadata delivery path；sidecar oversized-frame/TLAST deadlock已定位。
- handshake candidate 的 confounded single packet；atomic candidate 的 1/1→0/20→18/20→4/12 非重現結果。
- RX6 passive observability v1/v2 timing-open版本、candidate001 污染 lineage、candidate002 incomplete constraints、fresh012 placement topology。

### 已排除，但僅限有證據的範圍

- 對指定 P02/RX6完整 packet：Host UDP datagram loss/truncation不是該 packet失敗原因；不能套用到 exact 0-byte run。
- 對 sidecar：104,432-byte unfragmented frame與 TLAST arbitration足以解釋 metadata=0；不能解釋 RX6 payload CRC。
- 對 known-good/replay captures：不是 universal MATLAB/Host decoder failure；不能保證每個 split/profile都正確。
- 對 handshake single packet：accepted363/stalled0反駁簡單 downstream stall；不能解釋 original CB2-only phenotype。
- A/B/R simulations證明候選 RTL在 testbench 行為；不能證明板上 root cause或 RF end-to-end。

### 只在限定條件下成立

- 5/5、20/20、59/60、G03 5/5、P0 exact reconstruction、atomic 1/1與 RX7.2x 2.4 GHz 20/20 都是 snapshot/diagnostic evidence。
- Direct-RF golden lineage 曾實際工作；沒有證據說任何時刻板上一定仍是 archived `0da7…` bytes。
- RX7.2x 避開 RX6 LDPC/decoder；它沒有避開 ADC、BW_LOW downsampling、PSS、共用 `packet_sync`、export與 UDP stack。

## 曾經相信、後來被修正的結論

1. **「Vivado config/build PASS 就等於硬體已可用」**：後來嚴格分成 source、simulation、synthesis、route、BIT/XSA、BOOT package、SD/JTAG、boot、live validation。v1–v4、candidate001/002與fresh011–013都顯示這些階段不可合併。
2. **「正 WNS/WHS 就是 timing closure」**：candidate001/002仍有大批 no_clock/unconstrained；加 GT clock後才暴露 setup/hold failure。缺 coverage 的正 slack不算 closure。
3. **「5/5、20/20或59/60已建立 baseline」**：後續同設定 0/5、19/20、0/20與12/20反例推翻。這些成功保留為 pass-once。
4. **「4.95 GHz可以代表4.900 GHz」**：carrier policy明確修正。4.95结果只屬4.95，exact4900要獨立驗證。
5. **「RX7.2x bypass可避開同步問題」**：它只避開RX6後段decoder；PSS/`packet_sync`仍是共用入口。
6. **「metadata=0表示pre-CE資料未產生」**：v4 STATUS0顯示input/TLAST/FIFO read已發生；真正可證明的是sidecar delivery deadlock，pre-CE numeric content仍未知。
7. **「packet_sync simulation已證明live root cause」**：模擬只建立BW_LOW sparse-valid候選機制；exact retest沒有PSS/packet_sync觀測。
8. **「R1是golden hardware-identical repeat」**：audit發現runner不等價且active BOOT不明，改稱runtime-profile repeat。
9. **「restore source或複製golden檔就等於板上已restore」**：沒有SD readback、boot session與running-image attestation時，各段保持UNKNOWN。
10. **「使用者確認冷開機就等於BOOT hash已驗證」**：操作確認是有效證據，但不是cryptographic active-image attestation。
11. **「單一CE anomaly就是RX6 root cause」**：它只支持all-CB phenotype最遲在CE可見；CB2-only phenotype仍需另一個解釋或更早觀測。
12. **「C=3 packing UB就是歷史封包錯誤原因」**：UB在source/ASan層已證明並修正，但缺少historical register/readback與packet-level causal link。

## 版本與部署關係摘要

完整逐事件 lineage在 `BOOT_AND_DEPLOYMENT_HISTORY.csv`。下表只提供導航；同 hash 的多次部署、開機和 run仍保留為不同 `HW-*` rows。

| 版本 | 主要 identity | 可證明的最高階段 | 處置 |
|---|---|---|---|
| public repo `sdimage/BOOT.bin` | BOOT `cc7f…` | 截止時本地檔案 hash | reference；無部署證據 |
| Direct-RF golden | BOOT `0da7…` | package、歷史 SD/boot/live、數次 rollback | accepted historical lineage；active runtime常未attest |
| preCE v1 | BOOT `7b9a…` | deploy/boot/no-TX | wrong RFDC，rejected |
| preCE v2 | BOOT `7460…` | deploy/boot/no-TX/live | metadata path failed，rejected |
| preCE v3 | BOOT `3f4e…` | deploy/boot/live | payload fail、metadata0，rejected |
| preCE v4 | BOOT `3b324…` | deploy/boot/live/status | sidecar deadlock，rejected後rollback |
| handshake discriminator | BOOT `fb567…` | deploy/boot/no-TX/one live packet | confounded，rejected後restore |
| atomic fork v1 | BOOT `224b…` | build/package、operator deploy/boot、多次live | 非重現，未接受為fix |
| exact A+B+R candidate001 | BIT `3fc470…`, XSA `735066…` | route/build only | lineage污染、coverage缺口；never packaged/deployed |
| exact A+B+R clean candidate002 | BIT `34ed1f…`, XSA `40e14f…` | clean route/build only | GT constraint後timing fail；never packaged/deployed |
| fresh011 | source/simulation only | reset/CDC functional PASS | 未implementation/deploy |
| fresh012 | synthesis，placement fail | no routed DCP/BIT | rejected fail-closed |
| fresh013 | synth DCP seal | synthesis/reset/CDC PASS | **IN_PROGRESS at cutoff** |

大型 BIT/XSA/ELF/BOOT 未放入ZIP；其完整可得 hash、原始路徑、build状态和缺口保留在 `BOOT_AND_DEPLOYMENT_HISTORY.csv`、`EVIDENCE_INDEX.csv` 及相應 manifests/reports。相同檔名若 hash不同即視為不同版本。

## 目前故障邊界與未完成事項

exact4900 corrected retest 的 pipeline 可寫成：

`Host command PASS → ARM parser PASS → AXI/config readback PASS → RX enable/trigger COMMAND PASS → ADC UNKNOWN → BW_LOW downsampling/filter UNKNOWN → PSS UNKNOWN → packet_sync UNKNOWN → OFDM/RX7.2x UNKNOWN → RX split export UNKNOWN → UDP/Host FAIL-OBSERVED (0 datagrams)`

最後一個可確定正常的 stage 是 **ARM command解析與可讀回的 control/config path**。第一個沒有 data-plane 正常證據的 stage 是 **RX enable之後的 ADC/data entry**；`RX enable/trigger` 本身只有 control-state evidence。`timeout_no_data` 是第一個可觀察的失敗點，不是第一個已證明失效的內部stage。[EV-043]

cutoff未完成事項只有歷史狀態，不是本包執行建議：fresh013 post-synth policy、implementation/route、完整 timing/CDC、產物生成、部署與live validation均尚未發生；exact4900 communication baseline、BW_LOW data path與`packet_sync` live boundary仍未閉合；RX6 defect仍 dormant；MP4與live sensing仍凍結。

## 重要程式與訊號導航

交接包內 `evidence/repo/source/current/` 保存截止時的少量關鍵 source副本；歷史 candidate以其 source manifest、diff/report為準，不能拿current source反推舊image。

- `experiments/experiment_runner.cpp`：campaign CLI、immutable profile、priming/measured sequence、per-packet reset/reinit選項、manifest/transport logging、fail-stop。關鍵區域約 1222–1228、3058–3210、5543–6040、6558。
- `lib/streamer.cpp`：UDP receive、deadline、fragment與`recvmsg(MSG_TRUNC)`實作。
- `lib/radio_control.cpp`：ARM命令與PL/RFDC配置；dynamic RX byte count/reset coupling約 line 424。
- `include/ldpc_configuration.h`：split與LDPC/codeblock資料格式、C=3 packing相關Host定義。
- `arm_baremetal_app/main.c`：Direct-RF firmware入口；`NCO_init()`停用約 line 42。
- `arm_baremetal_app/cmd_parser.c`：GPIO TX/RX hard reset與command parser；reset pulse約 lines 49–54。
- `fpga/HELIX.tcl`：canonical Vivado block design/rebuild入口與RFDC/clock/reset連接。歷史build必須配當次source receipt。
- `fpga/IP_REPO/5G_TESTBED/SSB_v3_5G_IP/src/packet_sync.vhd`：共用PSS後slot/frame同步，BW_LOW sparse-valid候選區約 lines 168–204。
- `fpga/IP_REPO/udp_stack_1_0/hdl/udp_stack_64b_top.v`：RX split/crossbar/UDP export整合，相關入口約 line 422。
- `research/exact4900_candidate_fix/build_abr_cc_successor/` 的 copied status/manifests/reports：fresh011–013 reset與GT clock constraint lineage。

## 資料缺口

- 沒有可讀的全部舊ChatGPT/Codex session；本包沒有聲稱看過不可取得的對話。只使用目前可讀的repo記錄與一個successor checkpoint。
- `/home/tron-rd` 原Direct-RF build tree與部分大型Vivado產物不在可攜包；能取得的身份由舊報告/hash記錄保留。
- 多數歷史run沒有active-board BOOT hash讀回機制。`boot_session_id`、owner cold-boot確認與archived BOOT hash是不同證據。
- golden Direct-RF的原始BIT/XSA/FSBL/PMUFW/app完整hash链不齊；部分候選只有HWH、BIT或BOOT，逐段UNKNOWN。
- v2 preCE live raw被既有cleanup刪除；無法重算其CRC/BER。
- 部分早期UART截圖與SD copy terminal transcript只在摘要/manifest中引用，原圖或完整終端未全部保存；沒有回收到可把某個hash連到板上programming的獨立JTAG事件。若曾做過JTAG programming，現有資料不足以識別其版本、時間與run。
- 沒有證據顯示candidate001/002或fresh011/012/013曾製成BOOT或上板；本包也沒有補做任何build/deploy/run。

## 交接包邊界

本包只複製與HELIX歷史直接相關的文字、manifest、代表性run與小型raw evidence。它不含 `.git`、完整Vivado build tree、完整工具安裝、大型BIT/XSA/ELF/DCP/BOOT或所有raw captures。`SHA256SUMS.txt` 在封包完成後列出包內每個檔案hash；ZIP integrity與CSV parse檢查不構成新的工程實驗。歷史文件中的command是證據，不是重新執行授權。
