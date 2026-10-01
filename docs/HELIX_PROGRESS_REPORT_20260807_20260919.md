# HELIX 研究進展與教授報告準備

**期間：2026/08/07 00:00:00～2026/09/19 15:33:56，Asia/Taipei（UTC+08:00）。**

資料截止時間固定為本輪盤點開始時間。Workspace：`/home/lab609/HELIX_Project_My_Develope`；branch：`checkpoint/2026-09-04-helix-state`；HEAD：`ec2edd25b5d42cdd2946690abd781fa7fe6a1836`。開始時已追蹤檔案修改為 0，另有 **284 筆既存未追蹤 status 項目**，包含目錄，不能解讀成 284 個檔案；均非本輪新增。[E01]

本報告僅盤點既有證據，沒有重新實驗、測試、建置或連板。重要結論以 [E01]～[E28] 回溯至[證據索引](HELIX_EVIDENCE_INDEX_20260807_20260919.md)。舊報告、離線驗證、上板、transport、解碼、檔案重組及跨 session 驗證分別判讀。

## 1. 一頁摘要

8/6 報告原本以 Direct-RF 通訊驗證為起點，接續「任意資料 P0 → MP4 → sensing」。當時已有 2.4 GHz 通訊成功與 framing／waveform 工具，但把 59/60 packets 稱為可重現參考過於寬鬆；同設定後續仍會失敗。因此本期先把重點改成固定條件、保存失敗、找最早可觀察差異，再回到應用展示。[E02][E03]

本期最重要的成果有五項：

1. **將失敗分型，而非統稱不穩定。** 8/18 三輪各 20 個 measured packets 全部收齊，CRC 卻只有 19/20、17/20、18/20；後續區分整包／多個 code block 異常與特定 code block 異常，縮小了 transport 與解碼邊界。[E05][E06][E08]
2. **建立 exact 4.900 GHz 的具體承載候選。** 9/3 改以 RX7.2x 輸出 OFDM grid、Host 完成接收解碼；RX6 修復改為平行支線。9/14 完成 Fresh015 建置與冷開機紀錄，9/15 由零資料推進到完整 grid，再以同步延遲 10392 取得 CRC／BER 正確結果。[E09][E15]～[E17]
3. **取得同一 boot session 的有限重複成功。** 9/17 五個獨立 Host process，各執行一次 priming、一次 measured TX；五個 measured TB 都收齊、三個 CB CRC 與 TB CRC 通過、BER=0、恢復 payload hash 一致。分母是五個 run／五個 measured TB，總 TX 為十次，且 payload 內容相同。[E21]
4. **把候選缺陷轉成可檢查的介面證據。** sparse-valid、TX ready、reset／CDC 與 timing 分別驗證；近期 RX6 又在三 CB 離線重播中重現雙輸入串流握手遺失，候選已通過七種停頓情境，但尚未完成新映像建置及 live 驗證。[E12]～[E15][E23]～[E25]
5. **形成可展示的觀測與應用前置工具。** Live RX Monitor 能重播 grid、星座、通道與 CRC／BER；P0 adapter 已有離線驗證，較晚固定解碼器已有實際 TB bytes 輸出。兩者之間仍缺主線可用的完整資料契約與多 payload 驗證。[E10][E26][E27]

截至截止時間，主線可稱為「**固定 profile、同一操作確認 boot session 的五輪端到端成功候選**」，還不是跨冷開機基準，也未完成 4.9 GHz arbitrary-file 或 MP4。下一個可展示里程碑是多個不同內容的短 P0 經 RF 後 exact reconstruction，接著才是小型 MP4 完整傳完後播放。

## 2. 上次報告與目前狀態對照

| 面向 | 期間前已有／8/6 呈現 | 本期新增與截至截止時間的判定 |
|---|---|---|
| 研究目標 | P0 → MP4 → sensing | 先追求可解釋與可重複的通訊；9/3 再將應用主線與 RX6 除錯解耦。[E03][E09] |
| RF profile | 2.4 GHz／BW_HIGH／240 kHz；另有 4.95、5.25 GHz 歷史 | exact 4.900 GHz／BW_LOW／30 kHz；1,740 子載波的名義頻寬由 417.6 改為 52.2 MHz。不同頻率與 BW 結果不可互代。[E02][E03][E21] |
| RX 路徑 | 主要 TX7.2x→RX6，另有 RX7.2x／RX8 觀測 | TX7.2x→RX7.2x→Host 成為交付主線；RX6 近期重開但仍未修復。[E09][E22]～[E25] |
| 可重現性 | 59/60、單次 5/5；舊簡報曾過度提升 | 撤回全面 baseline 用語；新增同 boot 五個 1+1 run，尚缺跨 session qualification。[E03][E21] |
| 可觀測性 | 已有部分 grid、CFR、UDP 計數 | 增加同 packet side-info、CB 分型、PCAP／UART／runner 時序、離線 RTL replay、Monitor。[E06][E18][E23][E26] |
| P0／MP4 | 8/4 曾完成 11,875 bytes 重組，屬期間前 2.4 GHz RX6 特定診斷成功；8/6 簡報未反映 | RX7.2x receipt adapter 已存在；主線固定 TB bytes 已輸出，尚無 4.9 GHz 多 payload→檔案完整閉合。[E04][E10][E27] |

本期重點不是再做大規模 modulation／code-rate sweep。16／64／256QAM 與 490／900 rate 的多數比較屬於舊資料；本期關鍵對照收斂於 QPSK、490/1024，以減少同時改變的因素。[E02][E05][E21]

對通訊系統而言，這次改變的核心是把「無法解碼」拆成可以逐段回答的問題。Host 先產生頻域資料，FPGA 完成 OFDM 與射頻收發；接收端可以在不同處輸出資料。RX6 輸出較接近解碼後的位元，資料量小，但錯誤發生時很難看見中間過程。RX7.2x 則把頻域網格送回 Host，保留通道估計、等化與解碼的檢查機會。因此改走 Host 接收器是一個交付與觀測性的取捨，並不表示硬體解碼失去研究價值。[E06][E09]

同樣地，選定 exact 4.900 GHz 是讓後續工作對準同一個研究目標與實驗條件，並非已證明某頻段比較可靠。2.4 GHz／高頻寬的成功可作接收演算法與格式參考，卻無法驗證低頻寬的有效資料節奏、同步延遲及新的射頻路徑。報告將它保留為歷史對照，避免把不同條件的成功拼成一條不存在的連續進展。[E03][E12][E17]

## 3. 主要時間軸與方向轉折

| 日期 | 問題／目標、行動與結果 | 對研究的影響 |
|---|---|---|
| 8/6 決策；8/18 落實 | 撤回 59/60 baseline；8/18 固定條件三輪得到 transport 60/60、CRC 54/60。[E03][E05] | 成功率彙總改為可重現性與故障邊界問題。 |
| 8/19～8/21 | sequential RX7.2x／RX6／RX7.2x 為 20/20→19/20→20/20；新增 CE／RX8 觀測，pre-CE sidecar 又暴露自身 FIFO deadlock。[E06][E07] | 區分接收鏈缺陷與觀測工具缺陷。 |
| 8/31～9/2 | exact4900 政策建立；9/1 RX6 atomic-fork 單次 1/1 後，重複為 0/20、18/20、4/12（最後只收 12/20）。[E03][E08] | 單次 RTL 候選成功仍不足以宣告修復。 |
| 9/3～9/4 | RX6 正式凍結為未解支線；Host 主線、P0 adapter、輸入身分與負向檢查完成；另建立參考模型離線能力。[E09][E10][E28] | MP4 不再以修完 RX6 為前提。 |
| 9/7～9/8 | sparse-valid／slot alignment 逐級 replay；golden 接線修正後實測仍是 0 bytes、0 datagrams。[E11][E12] | 離線機制有證據，live 唯一根因仍未知。 |
| 9/9～9/11 | A/B/R 局部修正、reset／FIFO／CDC／clock review；早期 BIT 因來源污染或漏約束被拒。[E13][E14] | 從「有 BIT／正 slack」改為檢查來源及 timing coverage。 |
| 9/14～9/15 | Fresh015 route／BOOT／SD readback／cold boot 完成；首次 grid 可收但解碼錯，10392 delay 對照才 CRC／BER PASS。[E15]～[E17] | 主線首次跨過完整接收與 payload 正確性兩層。 |
| 9/15～9/17 | ACK 失敗促成 fragmentation completion barrier；單次通過後，另一 campaign 被 MATLAB syntax 擋下；修正隔離 harness，再以新 campaign 完成五輪。[E18]～[E21] | 控制流程、解碼工具與 RF 結果分開歸因，失敗不刪除。 |
| 9/17～9/19 | RX6 live 仍錯，shadow／三 CB replay 找到 input atomicity 缺陷；七情境 candidate 通過；Fresh016 被 HEAD gate 擋住，另完成內容 provenance review。[E22]～[E25] | RX6 已重開至離線修復候選階段，尚無新 RX6 BOOT 或 live PASS。 |

8/7～8/17 未找到足以建立具體實驗節點的紀錄，不補寫活動。9/1 的 2.4 GHz 實測與 8/31 政策文字衝突，保留實際 manifest，例外決策待確認。[E01][E03][E08]

## 4. 各工作線的成果與目前進度

| 工作線／原始問題 | 本期完成項目、關鍵結果 | 已驗證範圍／目前階段 | 剩餘事項與完成判準 | 證據 |
|---|---|---|---|---|
| 通訊主線：成功不能重複 | exact4900、10392、barrier，五 run 各一 measured 全通過 | 同 boot、固定 waveform 的 transport＋CRC／BER＋payload identity | 跨 session 與多 payload；各次均保存完整失敗／成功紀錄 | [E17]～[E21] |
| Host／10GbE：收齊與處理完成混淆 | fragment／timeout／buffer 證據；PCAP、UART 與 Host 時序；事件式 barrier | 9/16 單次與 9/17 五輪 live 有實際改善；barrier 只表示 fragmenter 完成 | 多 TB 流程沿用可證明的完成條件，不能以 sendto 返回冒充 RF idle | [E06][E18]～[E21] |
| RX7.2x Host receiver：缺 PHY 中間證據 | 固定 packing、grid、DMRS、MMSE、PTRS、CB／TB CRC、TB bytes | 歷史 replay、exact4900 live 固定 TB 均有證據 | decoded TB 與 application receipt／reassembly 閉合；不同 TB 證明正確性 | [E10][E17][E21][E27] |
| RX6：多種 CB corruption | 舊資料分型；近期 live／shadow 對照；雙串流 atomic candidate | 9/17 live FAIL；9/18 七種 interface simulation PASS | Fresh016 先完成 recreate、timing、映像，再另作 live；不能拿離線替代 | [E08][E22]～[E25] |
| FPGA：valid、reset、CDC 與漏約束 | A/B/R、reset leaf、FIFO、clock topology；Fresh015 build／BOOT／上板 | Fresh015 已有 route 與主線 live；各局部修正因果仍分開 | 殘留 ready／MTS 範圍未全關閉；新修正需完整分層驗證 | [E12]～[E16] |
| 可觀測性：只看最終 CRC／BER | 中間圖、CB 表、三種時序與 Host Monitor | Monitor 離線 replay／synthetic／GUI 測試；不是 live 非侵入性實證 | 真實 live watch、OFF/ON 同條件比較另待證據 | [E06][E26] |
| P0／MP4：工具存在但未接成主線 | 重用 HLXAPPV1、RX7 adapter、固定解碼 bytes | 歷史 2.4 GHz P0；主線介面各段存在但未完整整合 | 多個不同 TB→檔案 SHA 一致→ffprobe／播放 | [E04][E10][E27] |
| 參考接收器：需要可比較的模型 | MathWorks HDL 生成、Cell Search／MIB testbench、固定 RX8 replay | 離線模型／testbench，非 HELIX 替換接收器 | 介面與 stimulus 等價後才可局部比較；不阻塞 MP4 | [E28] |

這些工作中，有些改善了實際收發，有些改善了判讀能力。10392 延遲對照與後續 completion barrier 已有 live 結果；Monitor、CB 分型和被動時序紀錄則主要讓失敗變得可解釋，不能因此宣稱提升成功率。被拒絕的建置也有具體意義：它們揭露缺時鐘約束、來源混入舊觀測邏輯等問題，使後續映像的身分與可部署條件更清楚；研究成果是消除這些不確定性，而不是增加版本數。[E14]～[E21][E26]

## 5. 最值得向老師說明的技術發現

**（一）完整收到封包，仍可能在解碼鏈內出錯。** 8/18 的 60 個 measured RX6 封包都收齊，但只有 54 個 CRC PASS。8/19 改看同 packet CE 與 CB 分布，一類錯誤不晚於 CE 已可見，另一類則集中第三 CB。後續 140 包歷史分析中，十個 strict-third 案例連 filler 都保留，普通輸出掉 beat 模型無法吻合。這證明分類與中間觀測能排除特定假說；不同時間的 split 對照仍不能代替同 packet 內部量測。[E05][E06][E08]

**（二）低頻寬改變的是資料有效節奏。** BW_LOW 的 sparse-valid 讓既有同步 FSM 在合法空拍回到 idle；單變因 gap-hold 能恢復成框，卻又揭露 15,474／15,472 words 的計數與 retrigger 差異。修改各自以 accepted words、TLAST 與內容核對，避免把「有輸出」當成正確 OFDM slot。這是局部 deterministic 機制，不等於已證明全部歷史 no-data 原因。[E12][E13]

**（三）grid 收齊、symbol 對齊與 payload 正確是三個關卡。** Fresh015 首次收齊 97,440 bytes，固定 decoder 卻有 10,014/21,504 錯 bits。延遲由 10447 改為 10392 後，equalized DMRS correlation 約 0.086→0.987、EVM 約 124%→29.38%、三 CB／TB CRC 通過。先有固定 simulation 預測，再有 live 對照，支持 alignment 假說；兩次未明確證實同一不中斷 boot，因此不宣稱唯一因果。[E17]

**（四）Host 送完不等於 PL 用完。** 10392 首次成功後的重複 run 在 measured trigger ACK 失敗。PCAP 顯示 priming 最後 fragment 至 measured command 的間隔由 2.621 ms 縮短至 0.362 ms，且有未預期 RX export。以 `0xB000A000[0]` 的 0→1 作 fragmentation completion barrier 後得到單次及五輪成功；它改善了流程，但沒有證明下游 FIFO／DAC／RF 已 idle，也沒有唯一定位 ACK 遺失的位置。[E18][E19][E21]

**（五）候選缺陷與實板根因必須分開。** 近期 RX6 在 CB1 起出錯；用正常 grid 建立 shadow 後，三 CB 數學解碼都正確。實際 wrapper replay 在 CB1 第一筆、cycle 4662，因 DIN 接受而 DIN_WORDS 未接受，少了 16-byte 描述 token。candidate 讓兩支各接受一次才推進，七種停頓情境通過；live 未量到該 READY 分離，因此只證明介面缺陷及候選修正。另有 output 363→364 的 latent 問題，在目前 always-ready 路由未可達，未混入此次修正。[E22]～[E24]

## 6. 截至 9/19 的能力與限制

MP4 候選承載路徑已可具體固定為 **Fresh015、exact 4.900 GHz、BW_LOW／30 kHz、n_re=145、QPSK、490/1024、20 dB conducted、TX7.2x→RX7.2x→Host、runtime ssb_sync=10392，加 fragmentation completion barrier**。[E21] 這是現有紀錄支持的候選設定，不是本輪重新確認板上 active image。

目前可向老師展示既有五輪的完整 transport、CRC／BER／payload hash 表與 Monitor replay，以及 delay 對照、CB 分型和 RTL transaction 表。若現場不另外執行 RF，須清楚標為歷史實測重播。Monitor 的 folder-watch 能力不等於已做真實 live 使用；現存驗證報告記載 28/28 tests，但找到的兩份 console logs 分別是較早的 19／21 tests，完整 28-test console 待確認。[E26]

RX6 successor、MathWorks reference 與多數局部 RTL replay 屬離線成果。Fresh016 在 9/19 04:33 的 recreate 前置 gate 停止，之後內容審查證明 build inputs 未因 HEAD 變更而漂移；舊 verifier 仍 FAIL，沒有 project／synthesis／implementation／BOOT 成果。[E24][E25] Fresh015 則已有不同的 build→SD→live 證據鏈，不能因兩者名稱相近而合併。

主線是應用資料沿 RX7.2x／Host 的整合與有限驗收；RX6、MTS runtime 深入研究與 Monitor live A/B 可平行。OTA、即時串流、連續 ADC 時軸及 sensing 為後續延伸，不是第一版檔案 demo 的必要條件。現有 9/3 runbook 的跨 session gate 尚未被五個同 boot 1+1 run 取代：三個 cold-boot/session 各 1+5 與正式 reproducibility 的 3×20 是不同層級。[E09][E21]

對外說明完成度時，建議依序回答三個問題：資料是否確實走過實體通道、接收內容是否正確、結果是否能在事先界定的重複條件下再現。五輪成果已回答特定同 boot 條件的前兩項與有限重複；更換 payload、增加檔案塊數、冷開機則是新的驗證維度。不能將「已有五次成功」直接換算為長檔案成功率，也不能從沒有量到內部異常推定所有同步與重設問題都已消失。[E21][E23]

## 7. MP4 demo 規劃

### 7.1 最低展示目標與資料流

真正 MP4 bytes 經上述 Direct-RF conducted 路徑，由接收資料重建完整檔案，原檔與輸出 SHA-256 一致，且 `ffprobe` 可解析、播放器可播放。先完整傳完再播放；不承諾吞吐量或即時串流。

```text
MP4 bytes → HLXAPPV1 framing／分塊 → 各塊 TB／TX7.2x waveform
  → Direct-RF → RX7.2x grid → Host 解碼／CRC → decoded TB bytes
  → 來源 receipt／去 framing／驗證／重組 → MP4
  → SHA-256 → ffprobe → 播放
```

### 7.2 可沿用與必須接上的介面

| 元件 | 已有能力與實證 | 必須補齊 |
|---|---|---|
| HLXAPPV1 framing／assembler | 64-byte header、2,688-byte TB、每塊最多 2,624 payload bytes；CRC、file ID、長度、chunk index、SHA；歷史離線及 2.4 GHz P0 成功 | 接真實 MP4 輸入，支援明確有限的 N 塊；沿用協定 |
| TX waveform／sequence | `p0_prepare_sequence.m` 可編碼 supplied TB，但固定 1+5；舊 runner sequence mode 限 2.4 GHz／HIGH／RX6 | 接 exact4900／LOW／RX7.2x 的不同 TB 序列、profile pins 與 barrier，不能直接執行舊 CLI |
| Host 解碼 bytes | canonical analyzer 有 metrics；9/17 固定 wrapper 另輸出 2,688 bytes MSB-first，已有 live hash | 每個不同 TB 的 byte export、CB/TB CRC、grid hash、attempt 身分綁定與 receipt 生成 |
| RX7 adapter | 已離線驗證，依 wire chunk index 重組，檢查 size／hash／CRC／provenance | 現有 adapter 要求一個可解碼 priming grid；目前成功 runner 的 priming 是 RX-disabled。須明確調整 receipt 的角色契約，不能捏造 priming capture |

以上程式核對顯示「各段存在」尚未等於「主線已串好」。固定 waveform 恢復的五份 TB 是相同內容，不能當成 HLXAPPV1 五個 chunks；收到 bytes 也不能直接餵入 schema 不相容的 receipt。[E04][E10][E27]

介接時應保留接收資料的來源鏈：每份 grid 對應一次 measured attempt，經固定解碼流程得到實際 TB，再把其 CRC、大小與 hash 交給 assembler。接收器可以知道公開的 PHY 設定、pilot 與預期檔案雜湊，但不能讀原檔內容來決定輸出的 bytes。先以不同內容、不同 chunk index 的短序列確認這條鏈，才能證明軟體沒有只反覆回傳固定參考資料。[E27]

每塊 waveform 與預期 payload 的對應也必須明確。目前固定解碼報告會和同一份參考內容計算 BER／EVM；傳送不同內容後，評估資料應隨 packet 身分選取，不能把全部 chunks 都和原固定 TB 比較。接收解碼本身、事後正確性比較與重組輸入應清楚分離；這項調整可在 Host 完成，完成前仍不能宣稱任意資料介面已通過。[E27]

最小實作應盡量維持目前已成功的 priming 與 barrier 行為，把 RX-disabled priming 明確記成控制流程事件，另在 Host receipt 中表示沒有接收資料；具體契約需要實作與離線驗證後才能使用。若改成可接收 priming，便同時改變實驗流程，必須重新驗證，不能只為滿足舊 adapter 格式而默默切換。這是 Host 整合問題，沒有證據要求第一版另改 FPGA。[E19][E27]

### 7.3 分階段里程碑（以下全部是規劃）

| 階段／前置條件 | 新增或接上工作、預期輸出 | 有限驗收與失敗處理 |
|---|---|---|
| 主線資格：固定現有 profile／BOOT／barrier | 按現有 runbook 補三個獨立 cold-boot/session 各 1 priming＋5 measured，或先有明確新版決策調整 gate；輸出逐 run receipts | 15 個 measured 都 transport、CRC、BER／payload 正確；不得把本次五個 1+1 抵換。任一失敗即停該 campaign，保留資料，不補跑到成功 |
| 短 P0：資格及 Host 介面已閉合 | 五個內容不同的 data TB（含非滿尾塊）；保留 RX-disabled priming／barrier，接 decoded-TB receipt 和隔離 assembler | RF 後五個 wire chunk identity 與長度正確、CRC 全過、輸出 SHA 一致；缺塊／錯 mapping／CRC 錯即 fail-stop，不拿 TX 補洞 |
| 小型 MP4：短 P0 通過 | 選定並封存小型可播放原檔，事先記大小 S、hash、N=ceil(S/2624) 及有限 TX 預算；輸出重建 MP4、receipt、ffprobe 與播放紀錄 | N 塊完整、檔案 SHA 完全一致、ffprobe 與播放皆通過。先驗證原檔；輸出錯誤依 transport／decode／framing／media 層分流，不改參數重試 |
| 重複展示：單檔成功 | 建議固定同一 MP4，預先安排三次完整傳輸，涵蓋至少兩個明確記錄的 boot sessions | 三次分別 exact reconstruction 與播放通過；這是展示驗收，不替代正式 baseline 的 3×20。失敗保留，完成分析後另訂有限後續 |
| 後續延伸 | OTA、即時串流、sensing／連續取樣 | 另訂丟包、時間軸、吞吐／延遲或相位一致性需求；不阻塞上述檔案 demo |

Host 介接與離線契約檢查可和主線資格準備平行。以上 live 階段是未執行的後續計畫，不是本報告發射授權，也不預設第一版需要新 RTL。

各階段失敗應留下可直接比較的輸出：transport 不完整時不解碼；CRC 失敗時保存原 grid 與中間指標；CRC 正確但 chunk 身分或檔案 hash 錯誤時，回查 bytes packing 與應用介面。只有檔案 hash 已一致但媒體解析失敗，才檢查原始 MP4 與播放器相容性。這樣可以把「通信失敗」與「展示流程失敗」分開，避免為了能播放而修改接收內容。有限驗收的目的在於得到可重複展示的證據，不是隱藏失敗或追求一次漂亮畫面。

### 7.4 正確性界線與最少剩餘工作

現有 assembler 會拒絕遺失或衝突 chunk；完全相同的 duplicate 可去重但必須計數，亂序依 wire index 排序，attempt／chunk 對應錯誤仍失敗。已讀程式未提供此主線的 ARQ；第一版應明訂 fail-stop，保留不完整結果並且不發布成功檔案。RX 資料夾只能用實際 decoded TB；TX reference 可用於 PHY 已知 pilot 與比較，但原始 MP4／TX payload 不可用來重建缺漏。播放器能開啟也不能取代 SHA 驗證。[E27]

**距離 MP4 最關鍵、最少還缺三件事：**（1）讓不同 application TB 的生成與傳送接上現有 4.9 GHz／barrier 路徑；（2）統一 decoded-TB bytes、CRC／來源 receipt、priming 角色與 P0 assembler；（3）完成有限的主線資格、短 P0、真實 MP4 exact reconstruction 與播放驗收。RX6／Fresh016、Monitor live A/B、OTA 與 sensing 都可平行或延後，無須先全面修完才接 application bytes。
