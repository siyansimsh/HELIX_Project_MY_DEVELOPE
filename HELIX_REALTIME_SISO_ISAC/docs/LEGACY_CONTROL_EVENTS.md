# 同次 MAC／ASCII／C fault 整合

後續[同次返程MAC與C completion](LEGACY_RETURN_CHAIN.md)已另核68wire/FCS及2matching C completion；本文件原002仍保留pending-HRT/0TXcompletion的舊scope。

`results/legacy_control_002` 已把新混合 XGMII→原 MAC／shared router／完整 legacy UDP／雙向 SM 與 C actor 同次執行。原 firmware、RTL、DCP、license 與 bitstream 不改。這次不使用保存 mailbox 回應或保存 PS 重播；輸入是構造的 XGMII，HRC stimulus 重用 pinned 舊 request payload，不是實體 Host NIC／RF 流量。

## 實際交付

新 fixture 以 `(case, event sequence, kind, model cycle, exact byte length)` 綁定 event、payload 與 C ACK。PS 依 accepted AXIS TKEEP／TLAST 集合，HRE 完整 96 bytes，fault 取 router sticky level 第一次上升。相同拍先完成所有取樣／hold checks，再按 fault、PS、HRE 優先序交付，避免 IPC 等待時的 NBA 更新改變監測資料。

每次交付暫停該 legacy fixture 的 UDP／RX／RF 三個 model clocks；獨立 AXM mailbox model 可繼續跑 C backend callbacks。這個 Host file IPC 不是 FPGA→PS 實際中斷、CDC、持續 line-rate 或 25ms 方案。C actor 在該批資料流開始前已初始化；沒有按鄰近時間配對或在模擬結束後重建事件。

| 同次情境 | C 結果 | backend／資料結果 |
|---|---|---|
| case 0，兩筆 HRE | 第一筆產生 96-byte HRT，sequence 1／pending 1；未給 TX completion。第二筆被拒絕，output／sequence 保持，sticky fault 1／pending 1 | 26 個 bootstrap callbacks＋75 個第一筆交易 callbacks；實際 AXM AW／W／B 與原 VHDL register write 各 1，第二筆新增 I/O 0 |
| case 1，HRE sink 被刻意阻塞 | model cycle 2293 的 router fault 交給 `hct_external_fault`，C 確認 fault 0→1、pending 0；有效 HRE 在該 fault state 下拒絕，新增 I/O 0 | 只有 26 個 bootstrap callbacks，沒有 target request；fault 交付後仍完成兩筆 PS |

兩批各 3 筆新 PS payload，共 6 筆、每筆 19 bytes，交給同一 process 中的 length-bound ASCII candidate，再執行原 `readReg` body。Device read／send 仍是明確 Host stub，每筆恰一次讀取、一次回覆；沒有真實 MMIO 或返程 UDP 命令 reply。

這次九個事件：case 0 五個（3 PS／2 HRE），case 1 四個（3 PS／1 fault）。C fault 不自動停止 legacy RF／PS 路徑，不代表 RF_STOP。第一批的 pending HRT 沒有被假定完成，也未接回 TX 網路；fixture 結束時保存其證據，不提供 live actor 重建或 pending adoption。

## 同批資料仍完整

正常／queue-fault 兩批為 22／28 個 MAC frames。每批：1553 個 upload words、113 個 constructed RF-return words、三次 transfer、零 hidden capture；原 20 個 legacy raw frames 逐 AXIS bit 保持，3 筆 PS 與 1 筆 ARP reply／FCS 維持。Return 仍只到 SM UDP AXIS，不是 ADC／decoder 或返程 Ethernet。既有資料路徑驗證被重用；新 composite/native QA 才提供 C actor 與事件交付證據，base 分析器的舊 C scope 旗標另記對照，不追補成舊 execution 已執行 C。

原 `legacy_control_001` 因 task 在 `cycle` 宣告前引用而 compile FAILED，只有 VHDL／SV compile，未執行 XSim 或 C。修正宣告與 monitor 取樣時序後，`002` 七個工具／actor commands 均 return 0，matching wait witnesses 保存。

第一輪 Host094（604 tests）在新查核 reader 發現兩項問題：HRE tap 是三欄、PS 是四欄；accepted002 的 library pin 在 native QA，未直接列於根 receipt。已修正查核，另存 `NATIVE_BINARY_BINDING.json`，沒有改寫 accepted002 或重跑模擬；未來 receipt writer 直接提供 binary 欄位。Host095 完整 604/604 PASS，586 current source pins 前後相同。

## 接續缺口

下一步接回 pending HRT／ASCII reply／SM return 至原 MAC，只有觀察到相符 TX 完成才退休 C pending，並驗證背壓下的單 actor admission。接著綁實際 DMA 實收長度、BSP／MMIO／cache／IRQ／ownership 與 peer endpoint。實際 firmware fault delivery、整板 clock/reset／PNR、production12TB／25ms、continuous RF／video／相干 fan RD 均未完成。原 P3 開檔額度 0；本項沒有新 synthesis、完整 FFT／decoder／CRC、板卡、部署、NIC 或 RF 操作。

```sh
HELIX_REALTIME_SISO_ISAC/scripts/test-legacy-control \
  --root HELIX_REALTIME_SISO_ISAC/results/legacy_control_NEW
```

完成的 root 不重跑。恢復先讀 [CURRENT_STATUS.md](CURRENT_STATUS.md)。
