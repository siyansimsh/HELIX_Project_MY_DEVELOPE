# Legacy 4-byte 回覆的逐筆 MAC 完成來源

新頂層 `ps_dma_completion_island` 在單一 ETH DMA pair／原單 MAC 周圍加入 LWE1 完成 CSR 與被動來源佇列。PS 回覆現在可用 lifetime、RX ticket、global TX sequence 與確切 u32 value 核對同一筆數位 MAC TERM。完整 reference-clock 離線整合通過，尚未配置 SoC 位址、接 GIC 或部署 firmware。

## 完成身分

原 MAC owner 的 lane1 同時承載 ARP、PS reply 與 RF／SM return。lane1 完成數增加，只能證明該 lane 的某個 frame 完成。新 `legacy_frame_tracker` 在實際 `VALID && READY && LAST` 時保存來源；PS frame 保存已提交的 RX ticket，其他 frame 保存0，再依原 owner 的 MAC 完成計數逐筆出列。

來源來自原兩層 whole-frame arbiter 的選擇訊號，沒有使用附近時間戳、DMA IOC、serializer LAST 或 payload 相同作為完成配對依據。原 parser、serializer、MAC、owner 與三路仲裁保持原位；三份衍生 composition 的差異保存在 [本階段 results](../results/legacy_completion_validation_001/)。

RX ticket 與 global TX sequence 是不同欄位。無回覆命令可以使 RX ticket 有間隔；HRE 控制 sequence 也不等同 global TX sequence。LWE 要求兩個欄位各自嚴格增加，不要求相等。本次完整頂層的 legacy 回覆剛好皆為6；unit／C測試另核對相同回覆值的 `(RX6, TX6)`、`(RX9, TX8)`，不能以 value 重複判定為重播。

## 提交、完成與 ACK

1. C consumer 綁定一次性 lifetime nonce，再提交 RX ticket、global TX sequence、4-byte value。
2. C 讀回 immutable active 欄位，確認後才允許 MM2S 傳入相符的 reply。錯誤值、未提交或重複 offer 會關閉 permit 並留下 fault。
3. LWE 核對 PS reply 的 accepted／serialized／PS-subset enqueued／PS-subset MAC completed 計數、completed ticket 與 serializer idle。
4. C 讀取 frozen 32-word bank，驗證身分、計數鏈與 view generation後才回報完成。單筆事件只交付一次。
5. 上層完成 HPR reply lease 後才 ACK LWE；ACK 後讀回 retired、last RX ticket、last TX sequence。ACK 可能已生效而讀回失敗時，C 進入永久 fault，不重試或重用不確定交易。

目前這段順序由完整頂層 C actor 執行；正式 HDS supervisor／HDTX owner 仍待接入。DMA、cache、device hooks 仍為 Host fakes。原 SDK 的 `sendUDPcmd` 路徑未修改，也尚未成為受控 reply adapter。

## 邏輯 CSR

LWE 的 AXI-Lite 邏輯埠位於 UDP domain，沒有實體 base allocation。正常完成 IRQ 目前只輸出 `lwe_irq_udp`；未跨域直接當作 PS IRQ。Fatal 透過既有 platform fence 的 UDP category14 匯入故障路徑，仍須完成 actual SoC mount／GIC／CPU abort 設計。

| Offset | 內容 |
|---|---|
| `0x00 / 0x04` | `LWE1` ID `0x3145574c`／version `0x00010000` |
| `0x08 / 0x0c / 0x10` | status／fatal／source faults |
| `0x18..0x1c` | retired 64-bit |
| `0x20` | command：1 bind、2 begin、3 snapshot、4 release、5 ACK、6 cancel-fault |
| `0x24 / 0x28..0x2c` | MAX_CYCLES／bound lifetime |
| `0x30..0x3c` | view sequence／last RX ticket |
| `0x40..0x44` | bind 前 staged nonce |
| `0x48..0x58` | bind 後 staged RX ticket、TX sequence、value |
| `0x60..0x78` | immutable active RX ticket、TX sequence、value、tap、idle |
| `0x7c..0x80` | last TX sequence |
| `0x100..0x17c` | held 32-word completion bank |

Frozen bank 含 ID／version／status／fault、nonce、RX／TX、value／tap、四組 PS-subset 計數、completed ticket、retired、view sequence、age、source fault、last RX／TX。未持有 view 讀 bank、部分 WSTRB、錯誤 command、counter jump、queue overflow／underflow、來源改變、timeout、warm reset 都會留下 fault。一般暖 reset 不清除 lifetime fault；fault 前已被接收的資料也不具有 rollback 保證。

## 本次證據

- [現版16個 RTL 情境](../results/legacy_completion_validation_001/ACCEPTED_UNITS.json)：正向 ARP／PS／RF 次序、相同值不同 RX／TX、held bank 穩定性，以及錯誤值、early ACK、錯 ticket、重複 offer、counter jump、空／滿 queue、mid-frame origin 改變、timeout、warm reset／停鐘、WSTRB、未持有 view。
- [C consumer](../results/legacy_completion_validation_001/ACCEPTED_NATIVE.json)：8項測試使用保存的實際 RTL banks，CSR 控制 callbacks 是模型；strict C11／UBSan 通過，產生一個 AArch64 relocatable object，沒有完整 firmware link。
- [完整頂層](../results/legacy_completion_validation_001/ACCEPTED_LWE.json)：`legacy_event_full_002`，同一 HPR owner 接收9 frames，8筆 HRE／HRT 與1筆 ASCII／4-byte reply。Lane1共有4個 MAC TERM，其中恰好1個屬於 RX ticket6 的 PS 回覆；LWE bank value `cafe0005`，實際回覆 bytes `05 00 fe ca`，ACK 後 retired1。
- 同次81份原 VHDL FFT 處理15360 inputs／12180 selected words，97440 bytes 與同次 tap 逐 byte 相同；24個 frame 的 FCS 正確，三路 owner 完成8／4／12。8筆 HRT 仍由原 HWE consumer 核對；C 交易與 FFT 有重疊。
- Host128完整 **848/848 PASS**：先前835項保留，新增8個 native C 測試與5個跨 artifact 核對。現版798 source pins；unit793、native795、fulltop797分開封存，沒有把後來加入的檔案補造為早期執行來源。

失敗歷史原位保存：`legacy_event_units_001` 因 fixture 宣告順序 compile FAILED；`legacy_event_units_002` 是早期16情境 PASS；`003` 才含現版 last-TX readback／兩份 bank 匯出。`legacy_event_full_001` 在 VHDL compile 後因 fixture forward declaration 失敗，沒有啟動 C actor／FFT simulation；`002` 修正後完整 PASS。本階段2次 fulltop attempts，實際1次 simulation／1個完成 model grid。

整體核對：[final audit](../results/LEGACY_COMPLETION_FINAL_AUDIT_001.json)。執行來源、工具、binary、command／process／matching terminal、歷史收據與受保護檔案分別保存。

## 接續工作與界線

下一步將 HPR、HDS deadline、HDTX owner、HWE／LWE 完成來源與受控原 handler reply adapter 接成正式 mixed supervisor，並處理 DMA halt／quiescence。之後完成 SoC mount／base／GIC、保留 DDR／MMU／cache、完整 firmware 與新頂層 fault matrix／OOC／RAM／INIT／CDC／reset／I/O／PNR。

Reference ETH DMA stream 與 UDP 共用 `phy_tx_clk`，AXI-Lite 才使用 `pl_clk0`；本頂層保持預設 DMA_ASYNC0，不額外新增 reference data CDC。HPM1既有25 targets、SM M03／B000A000保持；B0020000未配置。

本批新 IP／synthesis／CB-TB CRC／P3開檔／板卡／部署／RF操作均0。原P3開檔額度0；BOOT/session UNKNOWN，physical 25ms／RF_STOP／長時連續 video／真實camera／相干fan RD仍未驗收。模型 IPC 使用受控 model clock，不能拿 callback wall time 證明 RF deadline。整體目標保持 ACTIVE。

後續[共用mixed supervisor](PS_MIXED_SUPERVISOR.md)已把HPR/HDTX/HWE/LWE接到同HMS/HMW actor，完成22native測試與fresh完整頂層9回覆／97440B／24FCS。HWE與LWE commit/readback時TX仍FILL，ACK時HPR/HDTX已retire。正式platform fault通知、fulltop fault matrix、受控handler／硬體DMA quiescence、SoC/base/GIC/BSP/firmware及physical仍待完成。
