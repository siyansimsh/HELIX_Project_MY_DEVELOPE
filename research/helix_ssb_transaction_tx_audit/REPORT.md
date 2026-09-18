# SSB 交易完整性與 TX-inclusive no-data 診斷

2026-09-09。全程離線；新增檔案只在本 research 目錄。沒有上板／socket／RF、production Host／ARM／RTL 修改、synthesis、implementation、BOOT／bitstream。先前失敗、封存報告與 golden 均保留。

## Executive conclusion

**TX 必須重新納入排查；但目前尚不能宣稱找到 exact4900 live timeout 的唯一根因。** 本輪新增了 actual TX ingress 的局部丟字機制證據，並完成隔離 SSB 失敗清理與 Host 完成確認。主線仍是 exact4.900 GHz／BW_LOW／SCS30／n_re145／QPSK／490/1024／TX7.2x→RX7.2x→Host→P0/MP4；不是改 carrier 或重新上板。

1. **你記得「TX 以前能成功」是對的。** July31 G03 的5.25 GHz／BW_HIGH曾5/5完整解碼、CRC5/5、BER0/107520；但相同 runner／TX／SSB／MAT hashes 當晚也0/5。它證明可行，不足以排除現在的 TX trigger、buffer、clock／reset 或 RFDC runtime 問題。[歷史核對](tx_history/REPORT.md)
2. **需修正先前 SSB finding 的主線歸因。** Current-source TX7.2x 繞過 SSB_LBM／txBuildGrid；原 Host grid 自己就有正確 PSS。因此 loadSSB 的真實缺陷不能直接推出「主線沒有發 PSS」。其控制／共用 DMA／setup 副作用仍待驗證。這是本輪補充解讀，不改寫先前封存報告。[route與內容](tx_history/REPORT.md#3-important-correction-tx72x-embeds-pss-and-bypasses-lbm-insertion)
3. **TX ingress→slot framing 的條件因果已重現。** 先用actual demux局部A/B重現反壓丟字，再接actual fragmenter＋vendor CDC FIFO＋tx_buffer：同一97,440-byte grid，early arm完整且1 slot TLAST；late arm少528bytes，只剩96,912bytes、0 slot TLAST，FSM一直等缺少資料。Ready由actual DUT產生，FIFO未滿。尚非live ready時序或golden FPGA等價證明。[actual prefix](tx_path/PREFIX_SUPPLEMENT.md)
4. **SSB cleanup／Host contract 已離線驗證，未部署。** C candidate：25種case×O0/O2/ASan+UBSan＝75 PASS；Host contract：34種case×C O0/O2×Python normal/optimized＝136 PASS。不是 production 已修好，也不是真 LBM 內容回讀。[C候選](ssb_firmware/REPORT.md)、[Host完成確認](host_contract/REPORT.md)
5. **RX 的 BW_LOW packet_sync sparse-valid 問題沒有因此消失。** 原RTL在合法空拍relock、不能成框的fixture證據仍成立；它與TX候選可能是獨立問題。既有完整candidate grid→RX export PASS只排查了完整grid以後的區段，不能證明live曾產生grid。[既有封存結果](../exact4900_rx_export_replay/REPORT.md)

## 1. 按實際 functional split 重新劃分邊界

```text
Host 原始完整 TX7.2x grid（內含 PSS/SSB）
 → UDP ingress demux [本輪局部 loss A/B]
 → TX fragmenter / CDC / tx_buffer [本輪actual prefix A/B]
 → TX switch → actual OFDM IFFT+CP → upsample/IFS → RFDC DAC
 → conducted RF → ADC/HBF/PSS/CP/CFO
 → packet_sync [既有 sparse-valid 失敗 fixture]
 → OFDM FFT/crop → RX export [既有完整grid條件下 PASS]
 → UDP/IP/MAC / Host transport → decode

獨立 setup 支路：loadSSB → PS DDR → DMA → SSB_LBM → txBuildGrid
                                         （TX7.2x不選這個grid來源）
```

使用者提供的 block diagram 是架構概觀；上述 split-dependent route 以實際
`arm_baremetal_app/tx_driver.c`及`fpga/HELIX.tcl`為據，不能只憑圖上TX方塊推定每個split使用同一資料路徑。

Current manifest證明requested split；這次已有PL28readback**未讀回TX switch route register**。因此route屬source-level證據，不能假稱active board route已直接觀察。

## 2. 哪些原因被支持／降低嫌疑／仍缺證據

| 候選 | 已有證據與判斷 | 未閉合處 |
|---|---|---|
| 原TX檔本身缺PSS／永遠錯 | 降低：pinned grid有PSS，與separate SSB的PSS symbol bit-exact；歷史同hash有成功與失敗 | 不驗證actual IFFT／插值／DAC輸出 |
| Host已send，所以TX一定完整 | 不成立：sendto只證明Host交給網路；本輪actual demux可在12TLAST下丟512B | live是否有實際ready0／字遺失；MAC/parser仍未測 |
| TX未arm／backpressure／priming state | actual prefix late-arm條件下丟66words、slot TLAST0；golden firmware反組譯亦確認ACK早於arm；priming後沒有物理TX完成確認 | ACK→payload到達／arm的live先後未知；不能因程式順序直接宣布race發生 |
| 單slot97KB必然TXbuffer滿 | 不支持：12180words < actual16384word FIFO | 多slot與downstream drain另論；不可只用兩slot總量判overflow |
| loadSSB RX status／DMA timeout假成功 | 已有actual-source fault A/B與archived golden firmware byte lineage；本輪隔離候選修正與清理PASS | 真板本次是否fault未知；TX7.2x bypass限制直接PSS歸因 |
| BW_LOW packet_sync空拍relock | 已有production-control/candidate模擬機制；共用RX8/RX7.2x/RX6前端 | golden RTL等價與歷史live因果未閉合；不套用BW_HIGH CRC根因 |
| 完整grid後才arm RX必然全丟 | 既有actual RX export early/late都97440B/12fragments且byte-exact，不支持該單一解釋 | 未包含實際MAC/Host、live是否成grid仍unavailable |
| RFDC mixer／更新事件／clock／analog path | profile與readback一致；歷史高頻成功、學長同port成功回報降低「板卡／port完全不能用」的嫌疑 | HELIX實際DAC samples、active頻譜／功率與失敗當下clock狀態未測 |
| Host解碼器造成0datagrams | 無支持：RETEST_01尚未收到grid，decoder沒有可解的輸入 | Host/網路接收 completeness仍是另一層；不能由NIC少數counter排除全部transport問題 |

**這不是已證明只與「RF頻率提高」有關的故障。** 七月BW_LOW在2.4GHz也失敗，而5.25GHz／BW_HIGH有過成功。Carrier、BW／sample cadence、functional split與startup state必須分開；不以改成BW_HIGH或其他carrier迴避現行BW_LOW風險。

學長的平台同port可成功是使用者提供的重要對照，不能當作已完成matched測試。不同平台可能用不同RFDC／clock／插值／TX控制／reset流程；不要求今天重接線或重新上電來證明。

## 3. SSB 交易的本輪實作與實際限制

固定原SSB：2016×int16，4032bytes，wire SHA256
`7d9fd641a069f0f559aa45a6ea3966de1a5170b3b01dc67cf3828c9c56f9c8df`。

- 接收status非success、實際長度不符、RAM digest不同、DMA start／timeout／error／無fresh完成、mock DMA內容不同，都不能新增START，不能讓Host完成。
- 失敗集中停用START／LOOPBACK／LOAD_DATA、保持FIFO reset、bounded reset兩DMA、檢查HALTED／error並恢復IRQ與軟體flags。任一cleanup失敗就latch FAILED，沒有自動重試。
- READY只表示準備接收，不能當loaded。Host核對typed COMPLETE的session／txid／bytes／SHA／DMA／state；legacy ACK、stale reply、wrong session、malformed reply不可通過。
- 正常PASS只到**Host receive buffer＋mock DMA sink**；真LBM內容回讀UNAVAILABLE。沒有發明讀回register，也沒有把mock hash宣稱成硬體回讀。
- 若GPIO-off本身失敗，old START可能仍1；只能報cleanup failed／停止新TX，不能保證已停。若正常load後COMPLETE reply遺失，Host也只能UNCERTAIN；需確認abort才知道cleanup，不能宣稱「任何通訊失敗都能遠端保證停住」。

原firmware接收API没有actual-completed-byte count，新的typed wire/BSP adapter與共享DMA ownership尚未production整合。因此本輪交付的是經測試的隔離候選與契約，**不應把這些檔案直接替換進golden**。

## 4. 實验 fixture 精確性補充

TX demux使用原始TX txt直接packed，97440bytes、SHA256
`b16cfc06ad881b0ca3d8a4b3dcbd8dbd6c8c3afc1950669bb4297bd0e443e29b`，並另編譯actual Host loader獨立比對。

既有RX full-slot generator會用separate SSB overlay原TX grid：576complex值改變，I/Q各最多1LSB；PSS欄完全沒改。這不推翻packet_sync gap失敗，但不能再把該合成pre-HBF fixture叫作actual TX RTL產生的whole-slot byte-exact trace。[逐欄證據](tx_history/evidence.json)

## 5. 證據索引與重現

| 結論／產物 | 來源 | 信心／scope |
|---|---|---|
| 高頻TX曾成功但不穩定 | [歷史矩陣與37份來源pins](tx_history/evidence.json)；G03/G07共10raw重新核hash | 高：歷史saved end-to-end；非current exact4900baseline |
| TX7.2x route及PSS | [TX history §3](tx_history/REPORT.md)、[actual route](tx_path/REPORT.md) | 高：source＋pinned artifacts；deployed FPGA未證 |
| demux64wordloss A/B | [summary](tx_path/runs/demux_002/summary.json)、[独立驗證](tx_path/runs/verification_001/verification.json) | 高：actual-source局部條件因果；live occurrence未知 |
| actual prefix未arm→66wordloss→missing slotTLAST | [prefix summary](tx_path/runs/prefix_analysis_001/summary.json)、[独立驗證](tx_path/runs/prefix_verification_001/verification.json) | 高：actual core/FIFO；控制由TB代理，未測live ACK時序 |
| golden ACK-before-arm與TX7.2x route requests | [反組譯與pins](tx_history/trigger_lineage/REPORT.md) | 高：selected archived firmware；非golden FPGA nets |
| SSB cleanup C候選 | [75case報告](ssb_firmware/REPORT.md) | 高：function-scoped mocked seam；真DMA/LBM未測 |
| Host不得誤判完成 | [136case報告](host_contract/REPORT.md) | 高：ctypes跨層契約；非production wireintegration |
| archived golden的原SSB缺陷 | [前輪software與lineage](../exact4900_rx_export_replay/software_audit/REPORT.md) | 高：selected firmware；非activeSD讀回 |
| 完整grid→RXexport已測 | [前輪REPORT](../exact4900_rx_export_replay/REPORT.md) | 高：固定candidate trace；不能逆推production RX成框 |

各子報告保存完整commands、compiler／XSim版本、source hashes、fixture、logs與output。
保留本輪demux_001工具選项失敗、prefix_001的TB syntax失敗、C matrix_001的LSan ptrace失敗，以及Host contract_001被獨立review抓到的Python `assert`在`-O`消失問題；後者已改explicit checks。再核對實際ACK=16後，最終review_003與contract_004/005通過。**Harness自身缺陷不冒充production原因，也沒有隱藏失敗只留下PASS。**

## 6. 當前停點與下一個單一驗證

本輪actual prefix A/B已完成並停止擴展simulation：

| 相同原97440B／reset／clock | Early arm | Late arm |
|---|---:|---:|
| UDP input／demux TLAST | 12／12 | 12／12 |
| tx_buffer輸出bytes | 97440 | 96912 |
| TX slot TLAST | 1 | 0 |
| 最早遺失 | 無 | demux input word0–65，66words／528bytes |
| Fragmenter最終狀態 | WAIT_TRIGGER | SEND，count12114，缺66words |
| `transfer_completed` | 1 | X：原reset未初始化，不改寫成0 |
| tx_buffer最大握手佔用 | 2words | 2words |

Late在input開始後64clocks拉trigger；actual ready再經FSM到cycle567，故總共66words遺失。Downstream都精確等於input從byte528到結尾，沒有第二次損失。最後2000clocks已排空仍未完成，不是模擬停太早。**可確定這個條件能破壞TX成框，但不能確定live曾落入此條件。**

Control直接驅動core inputs，未模擬ARM／Host／網路／AXI-Lite／GPIO的時間；終點ready1，未含TX switch、OFDM、upsampler與DAC。GoldentriggerTX反組譯確認ACK call→clear→usleep1→size→arm順序，但ACK call先發不等於Host payload必定先到，Ethernet往返／CPU執行仍可能讓arm先完成。

**下一個最高資訊量的單一驗證：固定這次late-arm失敗fixture，只在隔離demux候選修正selected-port ready回傳條件，確認97,440bytes／1 slot TLAST是否恢復。** 不同時改arm時點、PHY、BW、delay、RX或FIFO。輸入資料與source offered schedule相同，實際accepted cadence必須依法遵守修正後backpressure；不能硬要求握手時點也與有bug DUT相同。成功只閉合局部修正因果，不授權production合併。

再下一層才是actual TX OFDM IFFT＋CP＋upsample的priming→measured lifecycle／DAC前accepted samples驗證，不以理想IFFT結果替代。真正類比RF輸出仍需未來受控證據。今天不再上板，不切carrier，不宣布BW_LOW baseline建立或歷史問題已解决。

完整整合驗證與封存：[FINAL_CHECKS.json](FINAL_CHECKS.json)、[SEAL_VERIFICATION.json](SEAL_VERIFICATION.json)。
