# HDS 整合封包提交、MAC 事件與退休 ACK

後續 [Lifetime observed assembly](LIFETIME_OBSERVED_ASSEMBLY.md)已掛入完整legacy lifetime wrapper並完成新scoped model timing。本文件保留HDS階段的當時範圍；下一步actual HRE／同次AXM、實體MMIO/IRQ與韌體整合仍未完成。

本階段將既有 `wire_event_source` 接入 `dma_control_supervisor`，補上 component driver 在 fake DMA 提交後才 BEGIN 的順序缺口。完整 RF／影片／感測目標維持 ACTIVE；目前證據限數位 MAC component、Host C 與 A53 部分連結。

## 正式候選呼叫順序

呼叫端須提供互不重疊、生命週期涵蓋服務期間的 RX／TX／HCT／HWE storage，並替 HWE 與 HDS 提供同一個單調微秒時鐘。沒有預設 MMIO base、裝置探索、BOOT 認定或自動重設。

1. 初始化 RX／TX owners、HCT 與 HDS；初始化 HWE 並明確 BIND lifetime。
2. 在首次 arm 前呼叫 `hds_attach_hwe(supervisor, source, deadline)`。Attestation 核對已綁定的 idle CSR nonce／next sequence／retired；期限不得超過 supervisor budget。僅能 attach 一次。
3. 呼叫 `hds_arm`，由單一 actor 反覆執行 `hds_step`。IRQ 日後須先 defer 到此 actor，不能直接重入。
4. RX 完成後，HCT 建立 96-byte 回覆；HWE 完成 staging、BEGIN 與全部 24 次 immutable readback，且時間與狀態檢查通過，才進 `hdtx_submit` 的 cache prepare／MM2S start callbacks。
5. TX 階段由 HDS 查詢 HWE，驗證事件後交 TX owner。只有 MM2S 完成與同筆 MAC 事件都到齊，才退休 HCT 與 TX buffer，接著 exact-sequence ACK HWE。
6. ACK 成功且期限／狀態仍有效後才增加 HDS healthy completion、返回 idle。Attached source 禁止外部 `hds_wire_event` 代填完成。

既有未 attach 的手動事件 API 保留供診斷／測試，不是已部署的 production 入口。完整 startup/main/linker 尚未提供。

## 故障行為

讀回錯誤、BEGIN 回應遺失、逾時或 callback 重入 stop 都阻止 TX cache prepare／start。HDS fault 同時 poison HWE、RX、TX 與 HCT；不重試、不重新綁定、不釋放故障中的 DMA buffer，也不宣稱硬體已停止。

ACK 回應遺失時，HCT／TX 已完成退休，但 HDS 不增加 healthy completion，服務保持故障；source 保留 pending／delivered／未確認 retired 的診斷，不重新 ACK 或重送回覆。這與封包根本未送出的失敗不同。

## 本次證據

- [observed_control_001](../results/observed_control_001/RECEIPT.json)：三個原 MAC／CSR／新 C HDS 案例。全部 24 次 readback 都早於 TX cache prepare 與 start；正常 ACK 發生時 TX 已 idle、HCT pending 已清除、HDS healthy count 尚為 0。
- 正常一筆 HRT 加一筆背景 PS，2 個 FCS；同 TERM 注入 model fault，1 個完整 HRT/FCS 但不 credit；最後 payload 一 bit 錯誤在第 12 beat 前攔下，0 wire frame／無假 IOC。舊 14 個 CSR units 未重跑。
- 修改後 HDS 的 15 個既有 fake-hook 案例通過。新增 Host 保存 CSR 回應負向案例涵蓋壞讀回、BEGIN/ACK 回應遺失、逾時、重入 stop、手動事件注入、錯 live nonce，以及 MAC 事件先於 IOC。額外 delivered-state reads 使用明確保存值，並非新 RTL 執行。
- [A53 QA](../results/observed_control_001/A53_WIRE_EVENT_QA.json)：重編 HDS、HWE source、MMIO、adapter 共 4 objects，保留既有 84 globals，加 3 APIs 共 87。126 個 relocation 的 live undefined 為 0；raw UND 仍有未被引用的 `_sbrk`／`xil_printf`，沒有將 ET_REL 當成完整韌體。
- [Host109](../results/HOST_NETWORK_TESTS_109.json)：708/708 PASS、667 source pins 前後相同。RTL/C 執行 archive 為 666 sources；其後只新增／修正 Host 驗證檔，所有實際 compiled inputs 仍與目前 source 相符。

初次 focused check 的 7 個 native 測試與其他 evidence 檢查通過，但一項 evidence assertion 把 A53 欄位讀自 outer receipt 而出現 KeyError。修正欄位位置後完整 Host708 通過；沒有重跑 C／RTL 聯合實驗。[原失敗與 method correction](../results/observed_control_validation_001/METHOD_CORRECTION.json)保留，舊 method 由修正差異重建並核對原 SHA。

## 尚未取得的資格

聯合測試中的 RX／MM2S／cache／supervisor clock 是 Host fakes，CSR 使用 model clock edges，AXM target 回應使用保存重播。這些不能證明共同實體時鐘、25ms、DMA quiescence、PHY／peer 或 RF_STOP。

下一步將 observed CSR 掛入完整 lifetime／clock-reset assembly，核對原始 HRT offer、實際 handshakes 與各 reset 的 retained fault；再整合 AXM/HWE MMIO map、peer、deferred IRQ、data-abort／stalled-MMIO 處理與 startup/main/linker。CPU access 返回不等於取得 AXI RRESP/BRESP；軟體 deadline 不能中斷卡住的 MMIO。新 gate 尚無整板 PNR／physical timing 資格。

原 P3 DCP 不重開。新板卡、部署、RF、接線仍須當次明確授權。恢復先讀 [CURRENT_STATUS](CURRENT_STATUS.md)。
