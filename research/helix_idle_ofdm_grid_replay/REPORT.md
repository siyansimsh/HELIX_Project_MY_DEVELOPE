# Idle A/B → actual OFDM FFT/crop，以及 timeout_no_data 的因果界線

2026-09-09；本輪只新增本隔離 research 目錄。沒有上電、板端命令、RF、production RTL/Host 修改、synthesis、implementation、BOOT/bitstream 生成或部署。保留既有 fixture、candidate、delay10392，不重跑或改動已封存的 TX/RX upstream。

## 結論

**8 個尾端 packet-word 差異沒有進入第一個有效 FFT 視窗，也沒有進入 97,440-byte grid。** 兩個獨立 XSim 的第一完整 grid 逐 byte 相同，14×1740 complex samples、1 個 output TLAST，符合本輪限定目標。

這對定位有用：它把「本 fixture 的 idle A/B 尾差異污染第一 grid」降為低優先級。但不是「原始軟體／RTL 都正常」，也不是 Campaign A live 根因已找到，更不能推成「只剩沒接 LPF」。已知成功路徑使用了未部署的 TX demux selected-ready candidate、RX packet_sync gap-hold candidate，以及10392；RETEST_01 的 delay readback 是10447，golden FPGA 與受測 source 的等價性仍未證明。

## 1. 本轮固定條件與 actual DUT

| 項目 | 實際使用／邊界 |
| --- | --- |
| Input | 前輪 sealed `raw_idle/rx.csv` 和 `zero_idle/rx.csv`，各346030 clocks；不是另造理想 OFDM waveform |
| Source SHA-256 | raw `df71640a3cb1bce6ccb27ce445786c1dc679e8d02132a872b5f2e005f3e632ba`；zero `b51691564fee64c8a3d7ed142c66a02a2625fa459f55cfb7185d515ede4ccc2d` |
| Clock/reset | 首posedge2034ps、period4069ps；reset rows0–100；没有中間reset、drain、延長輸入或遮掉第二個frame |
| Interface | packet I/Q、visible-valid 全時鐘重播；trigger 真正取 I-lane LSB，與production wrapper相同；packet TLAST只記錄，不捏造core不存在的TLAST輸入 |
| Core | 不改動 `OFDM_demod_TOP_v3.vhd`，SHA `751bb790ddf37e7913152ed893d6fff26e45e59c1c4276f509ae73dba9c47a7e`；repo `FFT_HDL_Optimized_Streaming` 全依賴；actual vendor FIFO_SYM_OFFSET／FFT_SHIFT_FIFO |
| 設定 | NFFT2048、SSR2、CP400/144 scalar samples、14symbols、nullFirst153/nullLast1894、GlobalStart1 |
| Observer | 另建只加輸出探針的twin；inverse patch恢復原文。兩臂均346030/346030 clocks全部public ports與不改動primary相同，包括reset/invalid/X/U |
| 輸出 | 複用actual wrapper逐字assignment，包括I0/I1最低位sync覆寫；沒有把理想crop當actual輸出 |
| 未涵蓋 | 本輪不新增AXI-Lite/CDC wrapper、RX export、UDP或Host decode；不包含RFDC、類比RF、AGC與CFO correction feedback |

前輪 [RX shadow](../helix_tx_idle_rx_shadow/REPORT.md) 的介入位置是 post-AGC/post-CFO-correction、pre-HBF 的理想數值耦合；不能稱為實際ADC capture。其 input 的有效樣本相同、僅TX-invalid payload原值／歸零不同。本輪重播前輪成框輸出，沒有再次套用空拍歸零。

## 2. 實測 grid 與尾差異去向

| 第一完整 frame | 原始空拍資料 | 空拍歸零 |
| --- | ---: | ---: |
| packet input |15474 SSR2 words|15474 SSR2 words|
| 有效pre-FFT words |14336|14336|
| FFT symbols |14|14|
| Crop complex samples/symbol |1740|1740|
| Grid bytes |97440|97440|
| Grid start cycle |108640|108640|
| Grid TLAST cycle |223493|223493|
| Grid TLAST word index，0-based |12179|12179|
| 尾8差異被選入FFT的筆數 |0|0|
| Signed16 slicing wrap components |0|0|

兩份 `first_grid.bin` SHA-256 同為：

```text
ceb8002018fb9008bf3c8fc39111b024ec54f395d182918cde206c7d15637fad
```

原始 packet 第一差異cycle220858、末差異220914，word indices15466–15473。最後symbol起點14376，actual CP/FIFO 規則為：

| 最後symbol的0-based packet索引 | 實際用途 |
| --- | --- |
|14376–14411|丟棄前半CP|
|14412–14447|存入FIFO，稍後作FFT末36words|
|14448–15435|direct送入FFT，988words|
|15436–15471|消耗input但改讀上述FIFO，因此其原始payload不進FFT|
|15472–15473|14-symbol處理結束後的packet額外2words|

因此不能把8筆全部說成「多出的2筆」：其中6筆在名義frame內，但被actual CP/FIFO window排除。這個索引推導在模擬結果產生前固定於 [prediction_001](reference/prediction_001/prediction.json)，之後 actual strobe／FIFO history／payload 全部吻合。

兩frame合計24869有效pre-FFT words逐筆映射零錯誤；CP FIFO1028writes／992reads，末36words屬第二frame第11個未完symbol，不能當stale-state bug。FFT shift FIFO12288reads與來源歷史完全吻合。

A/B input bus在33544個全時鐘row不同，其中有效差異8筆；pre-FFT bus在33538個invalid rows不同，但**有效pre-FFT差異0**。從FFT output至truncate／shift／counter／crop／wrapper grid，所比對欄位在全部346030 clocks均零差異。不能把「下游全時鐘相同」擴大成整個input bus相同。

FFT27對實際integer pre-FFT input的自然順序未正規化floating FFT，第一frame相對RMS差約0.009272%；没有擬合gain、phase或delay。這是獨立數學sanity check，不是浮點與fixed-point逐bit相同，也不是CRC/BER驗證。

Grid TLAST比packet TLAST220914晚2579 clocks；它是OFDM自身counter產生，不是直接轉傳input TLAST。所核對的是97440-byte grid，不是本輪真的送出12個網路datagrams；若交給既有8192-byte fragment contract，應為11×8192＋7328。

第二個packet仍依原trace截止：只觀察到10個完整OFDM symbols、69600-byte partial grid、0 TLAST，兩臂prefix exact。前輪第二packet的預計完整終點在record之外，**不得稱兩slot都完整PASS，也不把這個right-censored結果當新DUT failure**。

共同startup控制unknown仍保留：input/pre-FFT/shift valid在cycle101，counted valid在101–102未知；本輪所檢查qualified payload無unknown。不是所有reset語義或所有lifecycle已驗證。

## 3. 模擬能不能找出這次 timeout 的根因？

**能提供局部因果證據，但尚不足以判定這次live唯一根因。** 模擬的價值包括重現原版失敗、單變因修正恢復、追到最早資料或狀態差異；目前已做到其中多項。需要區分以下既有結果，不因本輪PASS抹掉舊失敗：

| 候選／路段 | 現有證據 | 對本次timeout的判讀 |
| --- | --- | --- |
| 原TX demux selected-ready | 固定late-arm fixture：原版丟66words/528bytes，96912bytes且0 slotTLAST；只修ready條件即恢復97440bytes/1slotTLAST | 高優先级數位候選；live是否真的出現這種ready/arm先後未測。後續TX waveform的PASS已使用候選，不能替原版背書 |
| 原BW_LOW packet_sync | 合法1-in-8 valid空拍relock；原六lifecycle/12process均1valid/1sync/0TLAST；gap-hold單變因恢復完整frame | 高優先級共用RX8/RX7.2x/RX6成框候選；不是只影響RX6 downstream。golden FPGA等價／live事件未證 |
| 本輪idle尾8words | 沒進有效FFT、第一grid byte-exact | 在這份fixture下可降低其grid污染嫌疑；不證明所有idle幅度／時間／AGC環境都無害 |
| 完整grid→RX export | 既有actual export early/late-arm均完整97440bytes/12fragments，逐byte吻合 | 降低「單個完整grid必因晚arm全丟」嫌疑；不證明live生成grid，也未排除所有MAC/UDP/多frame/reset條件 |
| SSB接收/DMA/完成確認 | 原firmware有假成功缺陷，隔離cleanup／Host contract已測；部分archived golden firmware有byte lineage | 不能直接說TX7.2x因此沒PSS：該split繞過SSB_LBM，原grid內有正確PSS。共用setup/DMA副作用仍open |
| RFDC／RF／ADC | 寄存器讀回PASS；沒有當次DAC/RF burst、ADC pre-sync IQ或有效PSS量測 | wrong image、功率／clipping、clock／NCO更新／AGC仍未被數值耦合模擬排除 |
| Host最後解碼 | live沒有完整grid；decoder未取得可解輸入 | 不應把0datagrams叫CRC fail或BER=0，亦不能只靠Host單元測試排除transport |

來源：[demux A/B與upstream](../helix_demux_ready_upstream_audit/REPORT.md)、[原packet matrix](../helix_rx6_shadow_chain_20260904/REPORT.md)、[packet單變因](../helix_rx6_shadow_chain_20260904/packet_sync_gap_hold_ab/REPORT.md)、[actual RX export](../exact4900_rx_export_replay/REPORT.md)、[TX/SSB整合核對](../helix_ssb_transaction_tx_audit/REPORT.md)。本輪引用既有已封存結果，不重做。

本輪另直接核對 corrected-wiring RETEST_01 保存的manifest/transport：**0bytes／0datagrams，207.327367ms**；PSS與packet_sync runtime明列unavailable。`Campaign TX completed`是Host控制／送出路徑的記錄，不是實際RF發射完成確認。[machine checks與pins](CAMPAIGN_EVIDENCE.json)

Delay10447是當次readback，不是猜測；原production packet source的SHA仍與失敗control相同。Archived golden BOOT hash只能識別host檔，owner確認同golden冷開機與FPGA source等價是不同證據。不能把已比對的ARM firmware指令等同整個FPGA邏輯都已追溯。

歷史上2.4GHz BW_LOW也無完整slot，而5.25GHz BW_HIGH曾完整5/5、CRC5/5，後來又0/5。這反對「升到高RF必然不能用」的過度簡化，也不代表高RF的類比風險不存在。BW_LOW舊campaign確實因no-data/incomplete-slot停用；本輪不能改寫為當時已知道根因，也不能把BW_LOW機制當BW_HIGH間歇CRC/BER或STRICT_THIRD_ONLY的已確認根因。

## 4. 是沒有接 LPF 嗎？

**目前沒有證據支持這個確診。** [AMD UG1410 p67](https://docs.amd.com/api/khub/documents/ckCyYWZW28TiC5TY1lMC_Q/content#page=67)明列XM655 Filter=No；pp85–86表明4–5GHz路徑是balun。Balun不是具有指定stop-band的RF濾波器，但沒有外接filter不等於這個conducted平台必然不能通訊。

Campaign Fs=3932.16MHz、effective NCO=±967.84MHz，wanted4.900GHz在第3Nyquist zone。較高zone可能有DAC sinc／analog roll-off，寄存器讀回不能替代實際RF功率。[AMD PG269](https://docs.amd.com/r/en-US/pg269-rf-data-converter/RF-DAC-Nyquist-Zone-Operation)

這個頻率規劃下，需要辨別wanted4.9GHz與其他image／blocker的通過及抑制；不能任意加一顆低截止LPF，否則會擋掉wanted4.9GHz。若確需RF選頻，應先量測／定義對應bandpass需求。即使未來加了合適filter，也不會修掉數位demux握手或packet_sync FSM問題。詳見含官方頁碼、照片／pinout及RF image推導的 [hardware audit](hardware_audit/REPORT.md)。

學長另一平台同埠成功，支持板卡／該埠並非永久完全失效，但不是HELIX的Fs、mixer、VOP/DSA、實際TX burst與RX成框都相同的對照實驗。不能因此只剩軟體或只剩硬體兩選一。

## 5. 停點與下一個最有資訊量的驗證

本輪「8尾差異是否進第一grid」已完成，**不再把這條分支無限往下延伸，也不自動重跑Campaign A**。主線仍exact4.900GHz/BW_LOW，未建立live baseline；不自行切BW_HIGH或其他carrier。

離線交付時保留原版失敗fixture、單一變因candidate和golden對應缺口；候選要進production仍需另行授權及timing/CDC/rollback驗證，不因模擬PASS跳過。

若目標是進一步區分「本次live TX/RF根本沒有送出預期packet」與「有送出、但RX未輸出」，下一個最高資訊量的**單一新觀測**是：在未來另行批准的bounded session，以可用外部接收／頻譜儀確認固定exact4.900GHz TX burst的頻帶、時間包絡及功率，而不是再只看Host send成功或RX timeout。它不需在frozen RX6內加入debug邏輯；但儀器可用性、量測接法和安全input range尚未核定，**本輪沒有執行或擅自修改接線**。

這項觀測只可分辨TX RF是否存在/是否在所需頻帶；單有能量也不等於payload正確，若只有頻譜而無IQ，packet內容仍unavailable。須先確認量測接法、觸發和靈敏度有效，再以wanted burst不存在定位往TX runtime/RFDC；若存在，則繼續RX輸入／共用同步成框，不能宣告RX根因已證。今天不要求上板，也不重新詢問未變動接線／衰減器。

## 6. 產物、命令與完整性

- [獨立索引與數值分析](reference/analysis_001/analysis.json)、[reference說明](reference/REPORT.md)
- [原始空拍第一grid](reference/analysis_001/raw_idle/first_grid.bin)、[空拍歸零第一grid](reference/analysis_001/zero_idle/first_grid.bin)
- [實際simulation報告](simulation/REPORT.md)、[process receipts](simulation/runs/grid_002/process_summary.json)
- 全時鐘、stage及FIFO traces：`simulation/runs/grid_002/{raw_idle,zero_idle}/trace/`
- source copies／pins、read-only probe patch、IP生成與compile order／logs：各arm的`inputs/`、`manifest/`、`reports/`、`logs/`
- [root獨立serializer與完成檢查](FINAL_CHECKS.json)、[既有source／evidence完整性](INTEGRITY_FINAL.json)、[最終seal](SHA256SUMS)
- [所有嘗試](ATTEMPTS.md)：grid_001在XSim啟動前因備份XCI的目錄配置失敗；grid_002只修setup，actual DUT每臂只跑一次。Root checker另有一次relative-path錯誤，沒有改模型或數值判準。

Vivado/XSim2022.2；raw/zero kernel PID741058/741076，實際兩process exit0，約154.650/155.405秒。工具成功並非功能PASS的唯一判準：同時核對輸入每clock、實際選樣、FIFO歷史、14symbol/grid數量、TLAST、binary及跨臂相同性。

從repo root執行的主要命令（模擬輸出目錄必須未存在，不可覆寫本次證據）：

```sh
python3 research/helix_idle_ofdm_grid_replay/evidence.py capture
python3 -B research/helix_idle_ofdm_grid_replay/simulation/run_grid_v2.py research/helix_idle_ofdm_grid_replay/simulation/runs/grid_002
python3 -B research/helix_idle_ofdm_grid_replay/reference/analyze_ofdm.py --raw-run research/helix_idle_ofdm_grid_replay/simulation/runs/grid_002/raw_idle --zero-run research/helix_idle_ofdm_grid_replay/simulation/runs/grid_002/zero_idle --raw-source research/helix_tx_idle_rx_shadow/simulation/runs/idle_001/raw_idle/rx.csv --zero-source research/helix_tx_idle_rx_shadow/simulation/runs/idle_001/zero_idle/rx.csv --output research/helix_idle_ofdm_grid_replay/reference/analysis_001
python3 research/helix_idle_ofdm_grid_replay/check_campaign_evidence.py
python3 -B research/helix_idle_ofdm_grid_replay/final_verify.py --analysis research/helix_idle_ofdm_grid_replay/reference/analysis_001/analysis.json --run research/helix_idle_ofdm_grid_replay/simulation/runs/grid_002
python3 research/helix_idle_ofdm_grid_replay/evidence.py verify
python3 research/helix_idle_ofdm_grid_replay/evidence.py seal
```

封存前再次核對6個既有bundle共6077個sealed files、1927個source/evidence pins、git HEAD和4份既有tracked修改內容，全部不變；不覆寫舊結論或把新candidate合併进baseline。
