# 單一 PS RX owner 的 HRE／ASCII 分派

本階段新增 `native/ps_rx_dispatch.{h,c}`，讓一個已建立 lifetime 的 `hdrx_owner` 同時處理 HRE 控制封包與 legacy ASCII 命令。使用原 `hct_handle`、`hcp_parse` 和原 readReg／writeReg handler bodies，沒有修改既有 RX owner、XAxiDma backend、HCT、ASCII parser／dispatcher 或 HDS supervisor。

這補上前階段 fixture 分別呼叫兩個 C consumer 的缺口。**尚未把 RTL 的兩路輸出接到同一個實際 S2MM**，也沒有把兩種回覆接入同一個實際 MM2S。離線 C owner 的完成不等於正式 SoC／BSP 或 DMA 已整合。

## 接點稽核

保存的 ETH XAxiDma backend核對 `RxNumChannels==1`。目前 `ps_legacy_admission_island` 仍分別輸出 HRE 的 `e_data/e_keep/e_valid/e_last/e_ready` 與 ASCII 的 `ps_data/ps_keep/ps_valid/ps_last/ps_ready`，兩者在 UDP domain；回覆分別由 `hrt_dma_*` 與32-bit `ps_reply_*` 進入不同 serializer。不能由 C fixture 的兩個獨立入口推論實際存在兩個 S2MM channels。

原 `udp_driver.c` 的 `sendUDPcmd` 使用全域 `tx_buf`，直接呼叫舊 `send()`；`process_request` 仍使用只回傳 status 的 `recv()`。它們沒有被修改或部署。本候選的 ASCII adapter只能捕獲原 `sendUDPcmd` 的一個 u32回覆，不能在 handler中繞過 owner 直接啟動 DMA。實際 adapter與 PL TX路由仍待完成。

[接點與格式來源稽核](../results/ps_rx_dispatch_validation_001/RECEIVE_CONTRACT_AUDIT.json) 綁定原 BSP／driver／RTL 來源，格式沿用 HRE96 bytes、ASCII最多127 bytes、原 command reply4 bytes。

## 使用權與錯誤行為

`HPR_IDLE → HPR_RX → HPR_DISPATCH → HPR_REPLY → HPR_IDLE`。無回覆的有效 ASCII 命令在同步 consumer返回、RX lease交還後直接回到 IDLE。

- `hpr_arm` 透過原 RX owner依序執行 cache prepare與 start。`hpr_step` 只接受原 RX owner完成 IOC／IDLE／length／cache檢查後交出的 const view；IOC前的 capacity register不能作為封包長度。
- 以實收 bytes中的 `HRE1` prefix辨識 HRE；HRE仍由原 parser驗證96-byte長度、version、peer與sequence。錯誤 HRE不會 fallback到 ASCII。沒有 prefix的輸入先經原 candidate ASCII parser完整驗證，再呼叫 command adapter；96-byte ASCII仍是 ASCII。
- ASCII adapter在 `HDRX_LEASED` 期間同步消費實收 bytes，回覆只先寫到 stack staging；成功且 RX lease交還後才複製到獨立 reply allocation。無法透過錯誤 handler／重入／取消發布回覆。Handler已執行的 MMIO副作用無 rollback保證。
- Reply lease綁定 data、length、lifetime、RX transfer、HRE control sequence與kind。RX交還不代表回覆完成；持有 reply時不能再 arm或重新 init。回覆完成的呼叫端必須另外證明同一封包的 DMA與 fault-free MAC完成，不能只靠 IOC、時間接近或 peer ACK。
- HRE sequence由原 HCT管理，ASCII不消耗 HRE sequence。`hpr_finish`只對 HRE呼叫 `hct_tx_complete`，失敗／取消使 pending HCT失敗一次，無成功額度。新 actor的故障永久保留，沒有 reset／rebind／buffer自動重用 API。
- Stop使軟體使用權失效，**不會停止或 reset真實 DMA**。Lifetime fault後半包清理、硬體 quiescence、CPU abort／stalled MMIO與外部 deadline仍須由正式 supervisor完成。

## 執行證據

`results/ps_rx_dispatch_003` 的 strict C11／UBSan Host binary完成10個情境；之後只增加2個 ownership tests與正向 trace記錄，C／A53 bytes未改。Host126以目前776 source pins完成830/830，包含目前12個 dispatcher情境。舊10項執行的 source archive與目前完整回歸 identity分開核對。

同一個 RX owner、lifetime777、transfer1～5的實際 C執行紀錄如下。HRE／backend response使用保存的 control transaction重播；ASCII19與127來自前階段已放行的保存 bytes。DMA、cache、裝置存取與 MAC完成通知均為明確 Host fakes，沒有 fresh RTL或板卡交易。

| Transfer | 實收長度 | Consumer | 回覆 bytes | HRE sequence |
|---|---:|---|---:|---:|
| 1 | 19 | 原 readReg | 4 | 不消耗 |
| 2 | 96 | 原 HCT／AXM parser | 96 | 1 |
| 3 | 127 | 原 readReg，尾端空白 | 4 | 不消耗 |
| 4 | 15 | 原 writeReg | 0 | 不消耗 |
| 5 | 96 | 原 readReg，尾端空白 | 4 | 不消耗 |

RX prepare/start/snapshot/complete共5組，各一次；ASCII callback觀測的 RX state均為 LEASED。HRE前26筆保存 backend bootstrap觀察，只有 HRE增加 backend紀錄；其餘 ASCII不新增 AXM存取。4筆 reply completion是測試構造完成通知，不能列為新增 MAC／RF完成。

Trace中的 `callback_observed_rx_state` 保存最近一次 ASCII callback觀察；HRE那一列沿用前值，不能當作 HRE callback的獨立 runtime觀測。HRE處理期間是否仍持有 RX lease，本批由 C呼叫順序與回歸檢查支持，沒有另外匯出 HRE consumer內的 state tap。

負向情境涵蓋：實收7-byte ASCII但 buffer tail有完整命令、95-byte HRE但 tail仍有有效第96 byte、錯 version／binary magic／多1 byte／NUL／未知命令、IOC前capacity、DMA error／halt／非法長度、callback cancel／重入／多回覆／handler失敗、alias、6種錯誤 reply欄位、未完成 reply禁止 arm／init，以及 stop／failed completion不增加成功。

首次 `_001` 因前置檢查把不存在的 `gcc.real` 當必要檔案而 FAILED，沒有編譯。`_002` 原 parser compile完成，但 native link因同時列入 `control_transaction.c` 與內含原實作的 `control_transaction_fault.c` 而 FAILED，沒有執行 native tests。`_003` 依原註解只列 fault版，全部完成。原錯誤收據與stderr保留，未追補成 PASS。

## A53 範圍

使用保存的 Vivado／Vitis2022.2工具與 XAxiDma9.15／Standalone8.0 headers，新編譯 `ps_rx_dispatch.o`、`legacy_ascii_candidate.o` 兩個 AArch64 objects，與11個保存的 RX owner／真實 XAxiDma／cache／HCT objects部分連結；13個 objects來源與 SHA均核對。New C／A53 compile零 warnings；原 parser TU的歷史 warnings保持。

部分 ELF仍有9個 undefined symbols：`XAxiDma_BdRingStart`、`__errno`、`memcmp`、`memcpy`、`memset`、`strlen`、`strtod`、`strtoll`、`strtoull`。尚未加入完整 libraries、startup、main、linker／MMU與保留 DDR allocation，因此不是完整 firmware。沒有執行 MMIO、cache instructions、IRQ或 DMA。

## 收據與接續

- [Native／A53 accepted binding](../results/ps_rx_dispatch_validation_001/ACCEPTED_NATIVE.json)
- [單 owner五筆混合接收 trace](../results/ps_rx_dispatch_validation_001/full/MIXED_RX_QA.json)
- [Host126830/830](../results/HOST_NETWORK_TESTS_126.json)
- [最終範圍 audit](../results/PS_RX_DISPATCH_FINAL_AUDIT_001.json)
- [本機 commit與恢復檢查](../results/PS_RX_DISPATCH_RECOVERY_001.json)

下一步須完成 UDP↔PS DMA的 packet合流、HRT／4-byte回覆分流與 CDC／lifetime，將本 C owner與 deadline／wire completion／fault supervisor接在同一條實際路徑，並以原 handlers的受控回覆 adapter取代舊 `send()` bypass。Formal CSR／IRQ／GIC、physical RAM／INIT／clocks／reset／PNR、長時多grid／25ms／fresh CRC與continuous RF仍待完成。

保留 HPM1既有25 targets與SM M03/B000A000；B0020000尚未allocation。原P3唯讀額度0；本階段新XSim／FFT／synthesis／RF／板卡／部署均0。目標維持 **ACTIVE**。

後續[單一ETH DMA PL整合](PS_DMA_BRIDGE.md)已將同一RX C owner接到完整頂層：9筆混合S2MM/MM2S、8HRT/1ASCII、同次FFT97440B/24FCS；依reference BD採UDP與DMA stream共同clock，PS AXI clock另行保留。這只關閉離線PL接線／C消費缺口，正式HDS/deadline/TX owner、legacy reply完成CSR、BSP/firmware/physical仍未驗收。
