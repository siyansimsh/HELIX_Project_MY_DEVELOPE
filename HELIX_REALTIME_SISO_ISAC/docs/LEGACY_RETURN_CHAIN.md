# 同次返程 MAC 與 C TX completion

返程候選已把同次 HRT、ASCII reply 與 SM return 接到一個原 MAC。`legacy_return_002` 七個工具／actor commands 全部 return 0，原 XSim 與 C actor 均 PASS；根 receipt 保留 FAILED，因最後的分析器額外要求未安排的 case1 MAC stall。修正 scope 後，唯讀分析另存 `legacy_return_saved_analysis_001`，沒有改寫002、沒有重跑成功模擬。Host096完整 **612/612 PASS**，590 source pins 前後一致。

## 真正核對的閉環

| 同次來源 | MAC wire 結果 | C 結果 |
|---|---|---|
| 兩筆新 HRE／不同 transaction IDs | 2筆 HRT→HRA，payload與C packed output相同 | 兩筆新 RTL register transaction完成；收到matching completion後才退休pending，最後fault0/pending0/sequence2 |
| 六筆新 PS／原 readReg body＋Host stub | 6筆4-byte reply；固定peer42000、partial-LAST keep0f、IP/UDP checksum／FCS皆核 | 同次C output bytes一致；未執行device MMIO／實際send |
| 兩批各113-word constructed SM return | 各29包，12×64-byte＋17×8-byte payload；合計58包 | 非ADC／decoder或真實RF接收 |
| 原 legacy ARP | 各1包，共2包 | 原ARP reply bytes/FCS保持 |

輸出共68個frames，兩批35／33。每個selected MAC input frame的完整bytes＋padding＋FCS，均與同次XGMII wire序列一致；frame內owner不變。HRT有獨立MAC owner lane，另一lane只容納ARP／PS／SM return。C TX completion以這條HRT lane的fault-free XGMII TERM計數對上capture sequence1、2，且晚於對應MAC input LAST；不是按鄰近時間配對、payload LAST、serializer counter或peer ACK。

HRE完整交付後，fixture暫停該actor的新HRE admission；同次C輸出HRT，再由獨立sender送入TX。監測器仍持續記錄其他流量。TERM之後產生8-byte sequence的kind4事件，C呼叫 `hct_tx_complete` 成功並ACK後，才重新開放下一筆HRE。PS不因HRT pending停止。兩個C actors合計202個新RTL mailbox callbacks（176／26）；正常批有2次原VHDL register writes，fault批沒有target transaction。

兩批upload仍各1553words、constructed return各113words、0hidden captures，22／28個incoming MAC frames與20個legacy raw frames維持。Fault批的router通知仍完成，之後兩筆PS及其wire replies繼續。原HRC stimulus重用pinned payload，再產生unique transaction IDs並重新計算UDP/IP checksum／FCS；不是實體Host NIC請求。

## 重用與新增

`legacy_return_mac_candidate.sv` 重用原 `control_reply_stream`、protocol engines、whole-frame arbiters與 `rxm1_mac_boundary`，原MAC在外部只有一份。HRT protocol glue沿用既有可逆derivation；PS glue由相同pinned組合衍生，只改module/ports與允許contiguous partial-LAST的KEEP guard，實際PS介面固定4bytes。共享protocol RTL、原firmware、DCP、license與bitstream均不改。

SM source tag1在此明確映射為RF port10001，serializer的USER error輸入為0；原SM USER／payload監測仍核對。新的return-ready直接接serializer，只受單次上升的return_allow限制，避免以週期gate撤回已offer的VALID。Peer IP/MAC/port為fixture固定契約，不採用最後一筆RX header；不是實際BSP／endpoint綁定。

## 保留的失敗與資格界線

`legacy_return_001` 的並發sender共用static wait task，互相覆寫等待路徑，造成PS檔案geometry fatal／C wait timeout。它已產生部分HRT／transaction前綴，但整體FAILED且無完整native QA；不能因C完成marker缺少就推論沒有target effect。修正為automatic task後執行002；001不改。

002模型與C完成，正常case有679個MAC input stall cycles；case1只安排RX queue fault，MAC stall為0。舊分析器要求兩批都stall而FAILED。另存分析只驗收case0已安排的backpressure，**case1 RX fault＋MAC stall組合尚未驗收**；不能追補該組合為PASS。分析方法已另存SHA對應的archive，根receipt與原native資料保持原bytes。

所有三個legacy model clocks在Host event IPC期間會暫停；獨立mailbox model跑C callbacks。TERM只代表數位MAC完成，不代表PHY、remote reception、CB/TB CRC或25ms。原readReg body仍使用Host device/send stubs；實際DMA實收長度／BSP／MMIO／cache／IRQ／buffer ownership／peer與firmware build/link尚未接。這輪沒有新完整FFT／decoder／CRC、synthesis、P3開檔、板卡、部署、NIC或RF操作。

後續[返程故障與取消驗收](LEGACY_RETURN_FAULTS.md)已補五個新bounded案例：107wire、430新callbacks／4原VHDL writes；同邊緣fault不creditTERM、late callback拒絕、兩個C取消時點sticky fault保持、RX queue fault＋79 MACstall通過。完整assembly OOC／實際DMA／firmware／持續容量與clock/reset／CDC／PNR仍待完成。Production12TB／25ms、continuous RF video／visualization／相干fan RD仍未完成。P3開檔額度0；新實板／RF仍須當次授權。

```sh
HELIX_REALTIME_SISO_ISAC/scripts/test-legacy-return \
  --root HELIX_REALTIME_SISO_ISAC/results/legacy_return_NEW
```

已完成的root不重跑。恢復先讀 [CURRENT_STATUS.md](CURRENT_STATUS.md)。
