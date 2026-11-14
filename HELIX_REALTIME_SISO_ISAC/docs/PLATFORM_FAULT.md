# Platform fault fence、PS IRQ 與一次性快照

`ps_fault_data_mac_island.sv` 包住未修改的 `ps_legacy_data_mac_island`，保留原 C／FFT／RXR／legacy engines／單一 MAC，新增 `platform_fault_fence.sv`。本輪完成10個 guard 單元情境與7個完整頂層的有界 reset／停鐘情境；完整系統仍為 ACTIVE。

## 故障與完成數的契約

外層觀察 UDP-domain 的 legacy serializer／RX serializer／MAC owner／HWE／ingress 故障、RF-domain 的 configuration／tap／session 故障，以及 PS-domain bridge 故障。跨 domain 的輸入是獨立 sticky category flags，經 XPM synchronizers；它們不是需要原子同步的計數器。

三個 raw reset（UDP、MAC-RX、RF）沿用原 lifetime guard，即使 UDP 停鐘也會保留 reset pulse。Registered reset launch 驅動 UDP／RF local release；故障後封鎖 HRT、PS、SM、RX／FFT 的相關 VALID／READY handoff，不准 soft reset 重新啟動。

原 owner 保留已完成／已排隊 prefix。故障快照在 fencing 後才凍結，因此它是 **fencing 後觀測值**，不是實體錯誤發生瞬間。Reset 與 TERM 接近時採保守失效：TERM 可在 XGMII 上被看見，尚未退休的 HRT 仍不能因此獲得 C 成功完成。

`fault_irq_ps` 經同步送到 PS，並與原事件 IRQ 合為 `irq_ps`。IRQ 可以先於快照，尤其在 UDP 停鐘時；軟體不能將 IRQ 當成資料已就緒或交易完成。

## PS-domain bank

一次性448-bit bank 經 XPM full-handshake 傳輸，bank 凍結後才發 SEND，PS 以 `snapshot_valid_ps` 宣告可讀。它不因 soft reset 重寫；本輪沒有新增 CPU 可讀實體 CSR 地址。

| Bits | 欄位 |
|---|---|
| 191:0 | HRT／legacy／RXR 的三個64-bit completed counters，HRT在最低位 |
| 383:192 | 同樣順序的三個 enqueued counters |
| 415:384 | bank 凍結時的 raw reset flags |
| 447:416 | 首次 UDP 觀測到的 category flags |

Category bits：0 UDP reset、1 MAC-RX reset、2 RF reset、3 legacy serializer、4 RX serializer、5 owner、6 HWE、7 ingress、8 configuration、9 tap、10 session、11 PS bridge。

這不是根因排序。例如 RF reset 案例首次觀測為68（RF reset4＋HWE64）；HWE 同時可因 reset 被判定失效，不能將64當作獨立初始根因。Bank 也沒有 BOOT identity、RF timestamp、phase epoch 或新的 C transaction tag。模型透過同一新結果目錄內的 fresh HRC／HRE／HRT、實際 backend tag 與 single-actor pending state 綁定，沒有依靠相近時間戳配對。

## 原 C actor 的停止

每個完整頂層案例先完成正常控制 prefix，再由 fresh MAC RX／HRE 讓原 C／HDS／AXM／HWE 產生下一筆 HRT。它已完成24-word immutable readback 與 fake MM2S 提交，但尚未獲得 wire retirement。

RTL 觀測到 IRQ／有效 bank 後，模型將同次 bank 透過 file IPC 交給原 C single actor，呼叫既有 `hds_stop`。這不是 GIC／ISR 執行，也不會 preempt blocking SDK call。

- C/HCT：正常 completed 保留，failed_pending 增加1，fault=1、pending=0；late success 與重新 arm 均拒絕。
- HWE source：fault=1、pending=1、retired 保留正常 prefix。這個 pending 與最後讀到的舊 HWE bank 都不能被誤認為已清空或新的 platform snapshot。
- Stop 不新增 PS MMIO callbacks。既有 API 的軟體原因是 `HDS_CANCEL`；硬體 category bank 另存，不將 CANCEL 改稱硬體根因。

Real DMA quiescence、cache、實體 IRQ／GIC、CPU stalled-MMIO／abort 與 persistent buffers 尚未驗收。PL handoff fencing 不能替代 DMA halt，也不代表 RF_STOP。

## 已執行的有界情境

| Case | 正常 prefix | 故障邊界 |
|---|---|---|
| 0 | 原C完成8、legacy4、RXR12；完整FFT一grid | 第9筆HRT接受1個beat後 MAC-RX reset |
| 1 | 原C完成1 | 下一筆HRT接受1個beat後 RF reset |
| 2 | 原C完成1 | 下一筆完整HRT已排隊、未退休時 RF reset |
| 3 | 原C完成1 | 下一筆TERM可見、owner尚未退休時 UDP reset |
| 4 | 原C完成1 | 停UDP，MAC-RX reset pulse；IRQ先到、bank尚未就緒 |
| 5 | 原C完成1 | 停RF，再給RF reset pulse |
| 6 | 原C完成1 | 停PS，MAC-RX reset後等待PS恢復接收bank |

7個案例各將一筆 pending HRT 判失敗；正常 C completed 合計14，另7筆 failed pending。Case0的正常 prefix 保留24個 wire/FCS、97,440 bytes 與同次 FFT tap 一致；其他6個正常 prefix 各核對1個 C HRT frame。Case3的可見 TERM 不授予 pending HRT 成功。

10個 guard 單元另涵蓋 UDP／RF／PS category、三 raw resets、停UDP／RF／PS、晚啟動RF的 two-edge release，以及 bank 不變／不能 reset rearm。單元的計數與 category 是 constructed inputs，不能替代完整頂層的實際 producer 故障注入。

正常 prefix 的 `normal_work`／`normal_review` 是同次執行在故障前凍結的資料與分析，不是另一次 FFT／RF 實驗。Case1–6沒有FFT input，整批只有Case0執行一個新 FFT grid。原 control C、legacy parser、capture executable 與A53 objects均保留原身份；沒有 C／A53／IP generation／synthesis。

入口：`scripts/test-platform-fault --mode units --root <新目錄>`，或 `--mode case --case N --root <新目錄>`。Runner 保留 preflight、source archive、工具／library pins、cooperative group stop 與 matching terminal witnesses。首次入口未登記被拒、unit001缺少glbl而elaboration失敗的紀錄均保留；unit002通過，沒有重跑已通過單元或模型。

## 尚未完成

PS／control reset 的有界案例與實際 parser error 注入已由後續 [PLATFORM_PROTOCOL](PLATFORM_PROTOCOL.md) 推進；其他 faults／timeout 與 active-grid 組合的完整 native matrix 仍待驗證。Fault bank 目前為 PS-domain sideband，尚未完成正式 SoC CSR／base allocation、SM AXI CDC、GIC/deferred handler 與 firmware 整合。

新頂層 OOC、mapped INIT、reset／CDC、I/O constraints 與 PNR 尚未通過；不能套用舊 PS-only 或舊 legacy wrapper 的資格。長時間多grid、25ms、真實 camera／RF video、相干感測及 BOOT/session 身份仍未驗收。本輪沒有板卡／RF／部署操作，也沒有重新開啟原 P3 DCP。
