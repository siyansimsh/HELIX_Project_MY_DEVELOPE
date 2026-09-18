# HELIX upstream 缺陷核對與 selected-port ready 單變因驗證

2026-09-09。全程離線：只在本隔離 research 目錄新增候選、simulation及研究證據。未修改 production RTL／Host／ARM、舊封存資料、golden BOOT；未上板、RF、synthesis、implementation、部署或切換 carrier／BW。

## Executive conclusion

**本輪指定驗證已成功：固定原 late-arm fixture，只改 demux payload-ready 一條式子，恢復97,440 bytes／1 slot TLAST，內容逐byte完全相同。** 同時 fresh 核對官方 main／dev，確認受測demux、packet_sync及fragmenter原始檔與本機相同。這些邏輯不是本機修改才引入；但仍不可把source-level缺陷及局部修正PASS，直接等同於歷史live根因或整條4.9GHz已恢復。

作者確實做過高頻實驗，且**有公開部分具體參數**；缺少的是足以逐run重現的source→BOOT→waveform→runtime時序證據。28／60GHz外接frontend的成功，不等於公開預設BOOT或本機direct-RF golden已經涵蓋exact4.900GHz／BW_LOW。

主線保持 exact4.900GHz／BW_LOW／SCS30kHz／n_re145／QPSK／490/1024／TX7.2x→RX7.2x→Host→P0/MP4。本輪是支援主線的隔離除錯，不建立live baseline。

## 1. 指定的單變因修正：已閉合局部因果

[完整simulation報告](demux_candidate/REPORT.md)、[summary](demux_candidate/runs/selected_ready_001/summary.json)、[精確patch](demux_candidate/runs/selected_ready_001/candidate_only.patch)。

固定原始TX payload SHA256：
`b16cfc06ad881b0ca3d8a4b3dcbd8dbd6c8c3afc1950669bb4297bd0e443e29b`。

同一actual-prefix fixture：input cycle500開始、arm564、reset0–63、UDP6400ps／RF4069ps，transfer12180words，MSS0xffffffff、IFG0、sink ready1。兩個獨立Vivado/XSim流程，各一個arm；不是同kernel兩個DUT，也不是跨多種lifecycle的資格矩陣。

只改payload-ready尾端：

```verilog
// 原始：另一個port的no-match會把上游ready強迫為1
... || no_match_reg_rf || no_match_reg_ps;
// 隔離candidate：僅當兩個port都不匹配時才直接接受／discard
... || (no_match_reg_rf && no_match_reg_ps);
```

RF10001被選中時，原式因PS不匹配而無條件ready，於下游未arm期間吞掉前66words。Candidate則傳回RF的ready，使合規上游保持資料直到actual fragmenter可收。

| 指標 | 原始DUT | 只改ready的candidate |
|---|---:|---:|
| 上游payload／UDP TLAST | 97440bytes／12 | 相同 |
| demux accepted bytes／UDP TLAST | 96912／12 | **97440／12** |
| fragmenter、CDC、TXbuffer各自bytes／slot TLAST | 96912／0 | **97440／1** |
| 遺失words／bytes | 66／528 | **0／0** |
| 五stage內容與原fixture | demux開始少前66words | **全相同** |
| demux stall-hold違規 | 64 | **0** |
| 最終fragmenter | SEND，count12114，completed=X | WAIT_TRIGGER，count0，completed1 |
| TXbuffer最大握手佔用 | 2words | 2words |

原DUT在cycle501–566丟word0–65；candidate在cycle501保持word0，直到567才接受。兩邊**source scheduler／payload不變，實際handshake cycle合理不同**；若強迫修正後仍照錯誤ready時序前進，就違反了backpressure測試契約。

不是FIFO overflow，也不是靠加delay、改arm、改PHY或改packet_sync救回。64個可見stall違規與66個遺失word不同，是因相鄰部分payload相同；未把原completed=X改寫成0。20格Boolean truth table另核對RF／PS／不匹配／尚未分類，但不是動態多port或整個UDP stack sign-off。

**測試終點是TX buffer，不是RFDC／DAC或接收成功。** Header-ready、classifier lifecycle、MAC／UDP parser、真實ACK／AXI-Lite／GPIO時序、OFDM／upsample／RF及RX均未因這個PASS而被驗證。

## 2. 原專案是否真的有bug？可以具體回答到這一層

Fresh官方heads：

- [main `96ce1a33`](https://github.com/IMDEANetworksWNG/HELIX/tree/96ce1a335d8ae6f6f2f1955abbf4e803eb619efa)
- [dev `601fe3ab`](https://github.com/IMDEANetworksWNG/HELIX/tree/601fe3ab289001e2c0dcadec1c34fdf29c1bbe2a)

[上游完整核對](upstream/REPORT.md)、[原始下載／Git blob／SHA256比對](upstream/collection_manifest.json)、[接線及issues補充](upstream/supplement_manifest.json)。沒有對本機repo fetch／改refs／checkout；public來源只讀下載到隔離目錄。

| 缺陷或风险 | 官方main／dev對應 | 已有證據與限制 |
|---|---|---|
| `udp_stack_64b_top.v` selected-ready OR | 三者逐byte相同，SHA256 `b9a4b9e4…43d0d` | 本輪actual-source原始失敗／單式candidate成功；明確AXI streaming缺陷 |
| `packet_sync.vhd` sparse-valid時清lock | 三者逐byte相同，SHA256 `ce331349…e9c` | 前輪合法BW_LOW空拍relock fixture已重現；不是本輪修改或重新模擬 |
| `packet_fragmentation.v` completed未reset | 三者逐byte相同，SHA256 `c7f07073…716cc` | 未完成transfer觀測到X，成功才置1；沒有證明Host曾讀取它而誤判 |
| `loadSSB` unsigned failure未攔、DMA timeout仍success | main／dev與local僅CRLF/LF不同 | 前輪actual-source fault tests及selected golden firmware反組譯成立；本輪補上upstream來源 |
| trigger ACK早於clear／size／arm | 同上述ARM source；selected golden也同序 | 控制回覆不等於PL arm完成；**並不證明live payload一定早到** |

官方三個RTL的file history可追到2025-03-21首次公開來源，三個ARM檔到2025-03-20；不是把本機後來的initial-import日期當作者原開發日期。Public history缺少作者內部開發／實驗bitstream的逐版對應，不能據此重建全部實驗生命週期。

**所以可以說「上游公開RTL有已驗證的特定缺陷」，不能說「全部VHDL或PHY演算法都錯」。** 此次demux是Verilog；packet_sync是VHDL；SSB交易／ACK另涉及C/C++。要按block、revision及觸發條件定位。

dev在這三個RTL上沒有提供修正；存在另一個`packet_sync_new`檔名也不代表active design使用它，active component metadata仍選`packet_sync.vhd`。

### BW_LOW接線不是只有函式名稱相同

官方main／dev的FILTER wrapper、HBF、SSB wrapper及component metadata也與本機相同。LOW選HBF repacked valid；Tcl把該輸出接SSB s02/s03，再接packet_sync。上游Tcl與本機可見差異集中在RFDC模式／slice及實體I/Q port連線，並非這段LOW接線。

這把source-level影響範圍加強到RX8／RX7.2x／RX6共用前端；**仍不閉合golden FPGA完整gate／IP來源，也不把七月歷史timeout回寫成當時已知根因。**

## 3. 作者高頻實驗有哪些公開設定？

已fresh下載並讀取[作者最終版論文](https://www.bastibl.net/bib/ruiz2025helix/ruiz2025helix.pdf)，不是只沿用舊preprint。[本輪paper／code參數表](paper/REPORT.md)、[來源pins](paper/evidence.json)。

| 論文項目 | 明確公開的設定 | 不能直接推出 |
|---|---|---|
| 28GHz constellation／BER | 兩ZCU208、外接mmWave frontend、1.5m LOS、240kHz SCS；QPSK及256QAM BER；Fig.8列490/768/921除1024 | exact4.9GHz directRF／BW_LOW已驗證 |
| 28GHz鏈路架構 | low-IF IQ/IQ，外接frontend完成最後RF轉換；Fig.9標400MHz IF | RFSoC直接產生28GHz或與本機XM655單路real-RF完全相同 |
| 60GHz | 280-slot CFO補償評估、240kHz SCS | exact4.9GHz連續payload成功或所有split測過 |
| 2.3GHz | 30kHz SCS constellation | 可以一概說作者從未驗證LOW；或說LOW在目前公開映像必定正常 |
| 數位資料路徑 | FFT2048、245.76MHz fabric、HIGH兩complex/clock、LOW兩complex/八clock、16-bit I/O | 所有reset／invalid gap／背壓組合都已覆蓋 |

因此「完全沒有參數」需修正為「公開了不少設定，但不足以逐run重現」。缺少的關鍵是每次量測所用commit／BOOT hash、完整waveform pin、RFDC active readback、啟動／reset／priming／逐stage handshake trace。檢查到的來源沒有提供與本機exact4.900GHz／BW_LOW一一相符的bundle。

### main／dev的example也不是同一組參數

- main loopback：RX6／TX7.3、145、QPSK、490/1024、BW_HIGH、DAC/ADC±400MHz。
- dev loopback：RX6／TX7.2x、145、256QAM、430/1024、BW_HIGH、±400MHz，且仍含開發者私有waveform路徑。
- main throughput TX：另用TX7.2，並有每次50ms sleep；不能拿此snapshot預設值冒充論文最高throughput那次的完整設定。

這些值來自已按Git blob重核的當前public source，不是推定作者某張圖恰好用了該example。

## 4. 公開BOOT與本機direct-RF golden：確實需要分開

原作者在[issue2回覆](https://github.com/IMDEANetworksWNG/HELIX/issues/2#issuecomment-4810434085)明確說明public version預設不是direct-RF，並指出RFDC mode及`NCO_init()`需要配套調整。這與README的分離I/Q DAC／ADC連線一致，不代表目前已客製化的golden仍犯相同設定錯誤。

論文mmWave成功、public BOOT與本機pinned direct-RF BOOT是不同證據層。今天沒有改RFDC或重建BOOT；既有golden及上板readback不能被一則上游指引自動推翻。

上游還有已承認的example缺漏：[main head commit](https://github.com/IMDEANetworksWNG/HELIX/commit/96ce1a335d8ae6f6f2f1955abbf4e803eb619efa)補上throughput receiver的`enable_rx_radio(true)`。這說明public example也可能不完整；但本機Campaign已有RX enable，不能把該缺漏直接套成本機原因。[issues與comments原始證據](upstream/REPORT.md)

## 5. 為何作者成功，仍可能有這些缺陷？

這裡要同時保留兩邊證據，不以任何一邊取代另一邊：

1. **成功具有條件。** 若selected sink一直ready，原demux可以完全正確；本輪前置研究已測到此positive control。只有出現背壓／未arm時，它才破壞交握。作者某次成功不能排除這個條件性bug。
2. **carrier不是valid cadence。** demux式子沒有RF頻率輸入；RX LOW空拍則與numerology／filter路徑有關。高頻failure不必是高頻專用RTL造成，也不能由高頻兩字定位到RFDC。
3. **LOW的公開成功仍是未解對應問題。** 論文2.3GHz/30kHz與目前同源packet_sync的失敗fixture之間，需要實驗映像、入口cadence／控制與reset證據。沒有資料支持自行說作者用了另一版／特別patch，亦不能因此宣布論文結果不成立。
4. **不是排除硬體，而是降低某種嫌疑。** 學長同port能成功，支持該板卡／port在其配置下可運作；它不驗證HELIX的TX accepted bytes、DAC waveform、RFDC模式及RX成框。今天不要求重接線或上電。

現階段最準確的判斷：**上游streaming／reset邏輯的確有可重現缺陷，值得實作層修正；但本機歷史no-data可能不只一個原因，且尚缺deployed-image與live觸發條件證據。** 不宣稱這是BW_HIGH RX6 intermittent CRC／BER或STRICT_THIRD_ONLY的已确认根因。

## 6. 下一個最高資訊量的離線驗證

保留本輪original/candidate pair作回歸fixture。下一步維持同一原始TX grid與BW_LOW設定，把**actual TX OFDM IFFT＋CP＋upsample/IFS**接到這個已能完整送出的TX prefix，追到RFDC之前的accepted samples與slot尾端，再用固定priming→measured lifecycle比較。

目的不是再證明理想IFFT公式，而是判斷完整grid進來後，actual TX是否完整、正確且順序一致地送出預期波形。Header-ready／完整UDP ingress、真實firmware ACK時序及golden FPGA lineage仍是明確的未涵蓋邊界；本輪一條ready修正不包含它們。

這個下一步不要求上板、不改RX packet_sync、不切BW_HIGH或其他carrier。任何production合併／新BOOT／live均需另外的明確授權與既有bounded-campaign流程；本報告不創造新授權。

## 7. 交付與保存

- [Demux candidate與simulation](demux_candidate/REPORT.md)：精確單式patch、同fixture A/B、20格truth table、完整trace、logs、source/IP pins。
- [官方source／history／issues](upstream/REPORT.md)：immutable main/dev、Git blob/SHA256、LOW共用路徑、公開history與限制。
- [論文及公開參數](paper/REPORT.md)：fresh最終PDF、圖表核對、8份code/config的Git blob核驗。
- [獨立整合驗證](FINAL_CHECKS.json)、[封存](SEAL_VERIFICATION.json)：parent重新從五stage CSV抽取bytes/TLAST、核對單式差異、public blob與local identity，並檢查兩批舊sealed evidence未變。

没有將任何report中的「workflow完成」當作DUT功能PASS；原始DUT的失敗與X狀態都保留。沒有重新跑已完成SSB cleanup／Host contract或改寫前輪結論。
