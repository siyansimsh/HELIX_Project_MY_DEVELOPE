# Persistent native session：候選契約與剩餘邊界

## 已建立的隔離 Host guard 候選

`scripts/test-persistent-guard` 以 SHA 固定的原 P3 guard 為唯一來源，產生新 namespace 的候選 header。僅四個精確 transformation：namespace、有限 TX budget 成員、constructor 範圍檢查、`done>=2` 改為 `done>=max_tx_`。原檔、現有 binary、BOOT 與 RTL 均不修改；生成 diff、來源／binary／測試 SHA 留在 fresh result root。

預設仍為兩框。明確候選 budget 可取 2..15，對應一筆 priming＋最多 14 筆 measured，避免 4-bit counter wrap。這只放寬 Host 計數 gate，**不是已實作 persistent hardware session**。每框大小、profile、switch readback、disarm/arm baseline、25 ms deadline、first read failure、落盤失敗、fault、錯號／reset／跳號與 completion gate 全部沿用來源契約。

16/16 C++ synthetic control tests 已通過，包括預設兩框、15 框上限、16th reservation 拒絕、unsupported modulation、pending double reservation、counter skip/reset、starvation、read error、late response、deadline、save failure、first error retention、receive exception 仍檢查 output-complete，以及 fatal 優先於 DATA timeout。

測試只驅動假的 register boundary，不含 AXIS／FIFO／OFDM／RFDC／RTL timing／CDC，也沒有 control/data sockets；不得據此宣告 P3 多框硬體通過。

## 下一個 native implementation 單元

2026-11-13 更新：loopback-only native Session owner 與 10 個真實 Host UDP／synthetic peer 情境已實作並通過，見 [NATIVE_SOURCE_AUDIT.md](NATIVE_SOURCE_AUDIT.md)。以下硬體入口的 gate 尚未實作／合格，不能把 loopback owner 用作實板入口。

建立隔離 native Session owner，持有唯一 `helix`／control/data socket 與 board lease；只在 session entry 做 initPlatform／profile／SSB／NCO／reset。首先逐一 audit 封存 runner 的實際 preflight／cleanup 副作用，不能直接跳過它們。原 `lib/helix.cpp` constructor 會發送 initPlatform 並 reset TX/RX，所以僅把 Python process 常駐並不能消除重置。

Loopback 候選以 value-owned transport/command/stream/control Bundle 取代原 owning raw-pointer `helix` wrapper；不修改共享 library。正式硬體 owner 必須補足 Board Lease、NIC/MTU、BOOT/session/recovery、RF authorization 與封存 readback／E1 gates。

有限 session 順序候選：validate immutable plan/binary/BOOT/session/authorization → acquire lease → initialize once → disarmed/armed zero baseline → RX-disabled priming → fragmenter 0→1 → true P3 output-complete → enableRX → measured finite jobs → each output-complete + raw completeness + E1/fault classification → bounded stop and owned cleanup。須分別處理 requested stop、DATA timeout、partial transfer、CRC FAIL、control/P3 fatal 和保存錯誤。

physical方案尚未選定「每 grid triggerRX」或「單 transfer 多 grid」；目前loopback候選逐grid triggerRX。前者可能維持非相干 acquisition、不能假設 epoch 相同；後者需修正 `receive(vector)` 的 datagram/grid 邊界並補 packet/grid metadata，且尚無 P3 repeated-frame RTL 資格。任何方案都需確認 P3 preload 可重複 commit、沒有 FIFO 邊界殘留、輸出連續／間隔的精確語義，以及新 reset/NCO epoch。

後續runtime Host候選已用逐筆Camera admission／transaction chain／native credits取代啟動前固定TX內容；共用coordinator預設接rolling decoder，新資料9 CRC／3 frame／3 browser onload及HTTPS假鏡頭6 CRC／6 onload通過，保留有限compact proof以驗證slot退休後的同批次顯示。仍受12 TB session與14 measured static上限限制；正常END不等於counter wrap／長期運作合格。詳見 [RUNTIME_CAMERA_TX.md](RUNTIME_CAMERA_TX.md) 與 [ROLLING_DECODER.md](ROLLING_DECODER.md)，接續sequence／epoch ABI及有界長期資源；本節physical gates不因Host測試而解除。

後續decoder元件已建立動態REQUEST／COMMIT／ACK／CONSUMED與可重用slots，單MATLAB process完成72個Saved RF jobs、退休70個generation並維持64筆摘要；亦已接新Runtime Camera／synthetic UDP並保留有限compact proof，見 [ROLLING_DECODER.md](ROLLING_DECODER.md)。不把歷史raw重解碼當成新acquisition。4-bit reference counter的wrap／reset word可能相同，不能只改Host modulo，詳見 [COUNTER_SEQUENCE_CONTRACT.md](COUNTER_SEQUENCE_CONTRACT.md)；原native limits維持。

隔離ISQ1候選已提供TX64-bit sequences、reset epoch、request-cookie凍結bank與last fault epoch，XSim使用原P3 sequential邏輯及真實vendor XPM model；20個monitor handshake frames跨四位元wrap通過，無I/Q datapath或RF。C++ reader／guard候選有74個callback-model cases、31-bank核對、cookie起點與真實candidate barriers；尚未接原native執行檔／實際register transport，沒有解除12 TB／25ms gate。RX grid／packet／phase metadata與整合CDC／timing仍待完成。新增[symbolic frontend／adapter](REGISTER_FRONTEND.md)已通過14個RTL情境／51個compiled cases，提供instance CDC與retained-cookie frozen context；尚無實板map／SDK transport。詳見 [SEQUENCE_ABI.md](SEQUENCE_ABI.md) 與 [SEQUENCE_NATIVE.md](SEQUENCE_NATIVE.md)。

## 最終 sensing 所需的新證據

需要 RX FFT pilot 的共同 RF sample counter、grid／slot sequence、drop/overflow、sync lock/relock 與 NCO/reset/CFO/CPE phase epoch。若 fronthaul 沒有這些欄位，不能在 Host 用 UDP arrival 或 command timestamp 補造。metadata RTL 必須是隔離候選，先 simulation、CDC、timing 與現有回歸，然後另行授權部署與有界測量。

正式連續 RF 提案尚未 ready，沒有可執行 RF 入口或 claim。本輪不以「完整本機權限」擴大 RF 授權。

2026-11-15：[TCC1 RF-domain continuous owner](TX_CONTINUOUS_OWNER.md) 已實作實際首 word 保留兩 credit、wide nonce／epoch／sequence、ordered grid／CP／DAC 與 burst valid-hole／cancel／reset 契約；35 個元件情境及七個保存原 DSP 模型刺激情境通過。這尚未接回同 SDK 全鏈或 coherent command/status CDC。首次 OOC mapping 成功但 4.069 ns synthesis timing 的 WNS −3.478 ns，仍須優化；未解除本文的 native／25ms／實板 gates。

[RX_METADATA.md](RX_METADATA.md)已保存14份來源pins與RXM1 pure Host候選：最多4-grid重組，packet／grid換序、duplicate、partial及未觀察grid分開，RF tick／phase assertions不自動授予qualification。1,000個synthetic grids僅驗Host bounded reassembly；[RXM1隔離producer](RXM1_RTL.md)已完成24個SV情境、13grids／156包與43 BRAM resource mapping；後續[reference RX72邊界](RX72_BOUNDARY.md)已核對原FFT／wrapper輸出與vendor FIFO models；下一步仍需實板clock-reset／metadata-preserving transport與整合CDC／timing，不能把synthetic-input reference模擬當成實板accepted-grid資格。

新增transport進度：參見[RXM1_TRANSPORT](RXM1_TRANSPORT.md)。保存的reference RTL packets通過新frame CDC與原UDP/IP/Ethernet serializers，16情境／144 frames的checksum與bytes核對、5 RAM blocks／兩個INIT0 FDPE OOC mapping通過；實際SDK4個loopback cases確認連續多grid仍需新datagram owner。這尚未接完整producer／實際top、RX status bootstrap或實體socket；MTU／CDC／routed timing／RF時間及phase資格維持未完成。

後續RXS1進度：見[RXS1_SESSION_RECEIVER](RXS1_SESSION_RECEIVER.md)。原producer／CDC已接fenced PREPARE／START／STOP、三clock frozen bank與out-of-band lifetime cancel；Host從實際banks建立first-sequence binding再接有界datagram owner。仍無實體register address／SDK control transport、完整FFT／serializer top、RF ticks／phase或integration CDC／routed timing資格；原native finite gates維持。

[RXR1_CONTROL](RXR1_CONTROL.md)提供symbolic AXI frontend、durable控制barriers、single control/data actor及failure partial/pending bytes保存；實際Host/XSim控制與兩視窗3grids／36包通過，並驗證cancel後復RF clock沒有新增admission。這仍只接保存reference bytes與direct AXI egress、localhost有界grid relay；未整合完整FFT／serializer top、physical SDK／BoardLease／RF。初版假設clock OOC曾有3個Critical；[registered CDC](REGISTERED_CDC.md)後續在code-only OOC已降為0並核對scoped rules。FIFO Gray／bundled warnings及physical CDC／routed timing資格仍未完成。

後續 [TCC1 timing優化](TX_CONTINUOUS_TIMING.md)已通同一4.069ns OOC synthesis timing（WNS+0.307ns），並以新舊31-port lockstep驗證35units及七保存DSP模型情境；Host1501068/1068。此項解除本RF core的synthesis timing缺口，尚未接coherent CDC或同SDK完整continuous，原native/25ms/BOOT/physical gates保持。

[TCC1 coherent control](TX_CONTINUOUS_CDC.md)後續已接實際owner，20instances／29banks通過；44-word RF frozen bank以兩704-bit XPM lanes完整回傳，ARM效果與profile確認後才准入，錯epoch／停鐘／reset與cancel保留錯誤。取消ACK時DAC model仍有valid的案例已保存。wrapper僅RF/CTRL內部synthesis timing為正，跨域scoped constraints／PNR與同SDK完整continuous仍待，不授予RF_STOP／25ms／實板資格。

[TCC1 mapped CDC review](TX_CONTINUOUS_CDC_REVIEW.md)補上1776個已映射跨域端點的精確模型規則，1768資料bit保持4.069ns上限、14級間路徑仍受檢，模型整體WNS+.014ns；1768警告保留。方法學另見reset_event的LUTAR-1警告，外部I/O與實體reset/clock/PNR未合格；下一步先修lifetime latch，原native/25ms/BOOT/RF_STOP gates不變。

後續[reset preset修正](TX_CONTINUOUS_RESET.md)已解除上述LUTAR-1結構警告，26instances／35banks／16reset probes與新OOC/review通、舊29bank bytes保持。事件可在CTRL停鐘時保留，fault level仍需CTRL edge才更新；不授予停鐘期間的立即RF_STOP、實體pulse-width或reset timing資格。Profile binding/fullSDK continuous與原physical gates保持待完成。

[TGP1 profile binding](TX_PROFILE_BINDING.md)已將實際TX OFDM／upsample readback及seal接進可重用TCC1組成，16情境／14banks通。Profile token只代表固定數位register內容，無carrier/BOOT/phase資格；原P3 ARM被拒絕。[TCR1 AXI/Host backend](TX_REGISTER_CONTROL.md)已由actual Host/file/AXI/原slaves/TCC1驗證27instances、14profile/5Host banks與410交易，Host1551123/1123；下一步同SDK完整continuous與正式control transport/supervisor；新composition不能沿用舊+.014ns或宣稱完整DSP/RF已合格。
