# 混合 PS 回覆的共用 supervisor

`ps_mixed_supervisor.{h,c}` 將原 HPR RX dispatcher、HDTX TX owner 與新 HMW wire-source adapter 放在同一個 C actor。控制 HRT96 與 legacy reply4 共用 RX／TX ownership、交易期限及完成／故障流程；原 HDS、HPR、DMA owners、HWE／LWE consumers 與 RTL 保持原位。

本階段有22項 native 測試、兩個 A53 object 與一次 fresh 完整 DMA／CSR／FFT／MAC 模型。這些是離線證據；DMA/cache/device hooks、SM return仍有明示的模型替代。尚無完整 firmware、SoC 位址／GIC、硬體 DMA halt／quiescence 或 physical25ms資格。

## 單 actor 與期限

HMS 初始化時拒絕重用已開始的 RX／TX lifetime，並核對 CPU buffer、DMA address 與 metadata 不重疊。RX、HPR reply、HDTX TX buffer 分開持有。沒有獨立的第二個 HDS 或其他 actor 共同 poll 同一 RX owner。

`hms_arm` 透過 HPR 開啟接收。`hms_step` 先以原 `hdrx_poll` 觀察 READY，在交給 HPR handler 前建立至多25000us的軟體期限。原 owner 在 READY 狀態再次 poll 是無 I/O 的 idempotent read，因此 HPR沒有第二次 DMA snapshot或多次執行 handler。

HPR產生回覆後，HMS取得HDTX lease、複製實際回覆 bytes，先由 HMW完成對應 CSR 的 immutable commit/readback，再呼叫原 TX cache prepare／start。TX IOC與正確 MAC completion各自保持狀態，兩者都有才 retire HDTX、finish HPR，最後 ACK completion source。IOC不能自行釋放 HPR／TX buffer。

期限涵蓋 handler、commit/readback、submit、poll與ACK，於各 callback前後核對單調時間。等待RX資料時尚未開始 reply期限；期限起點是軟體觀察到READY，並非實體RX arrival。模型clock在file IPC間受控停止，不能用這個數字主張真實25ms或RF_STOP。

## 三種 sequence

| 身分 | 所屬來源與用途 |
|---|---|
| RX ticket | 原 RX owner 的實收 transfer；每個命令均消耗，包括無回覆命令 |
| Control sequence | HRE／HRT與HCT／HWE使用的控制順序；ASCII不消耗 |
| Global TX sequence | HDTX連續回覆順序；只有真正有回覆的命令消耗 |

Native混合測試實際執行五筆命令：

| RX ticket | Global TX | Control sequence | 結果 |
|---:|---:|---:|---|
| 1 | 1 | 0 | readReg reply4 |
| 2 | 2 | 1 | HRT96 |
| 3 | 3 | 0 | 同值readReg reply4 |
| 4 | 無 | 0 | writeReg無回覆 |
| 5 | 4 | 0 | readReg reply4 |

HMW以一個lifetime初始化、綁定原HWE與LWE C consumers。HRT的完整96 bytes與control sequence仍由原HWE核對；HMW保存同一筆已提交的RX ticket／global TX tuple，將HWE回傳的control completion明確映射給HMS。Legacy使用LWE直接回傳RX ticket／global TX／value身分。沒有用時間戳或總MAC完成數配對。

## 故障與不確定性

Stop、API reentry、回退clock、期限到期、DMA錯誤、錯lifetime／RX／TX、CSR callback失敗都使軟體lifetime進入永久fault。HMW poison兩個consumer，HPR停止並將pending HCT回覆標為失敗，HDTX不再允許新提交。這些abort不執行硬體quiescence，也不允許以清除struct恢復。

若frame已完成且HPR/HDTX已retire，但source ACK讀回失敗或逾期，`retired_before_ack`保留已發生的retirement，`completed`不增加；下一筆arm／ACK retry被禁止。完成的錯誤HRT回覆會先ACK一次，再保持service fault，避免把錯誤回覆當成可繼續的正常服務。

真正的stalled-MMIO／CPU abort、DMA halt／buffer不再被硬體存取的證明，以及platform IRQ至actor的停止通知，仍須由SoC/BSP整合提供；單靠callback後的clock check無法中斷已停住的CPU。

## 證據範圍

- [Native execution](../results/mixed_supervisor_validation_001/ACCEPTED_NATIVE.json)：22項測試，strictC11／UBSan通過；19項HMS測試使用明示的Host DMA/cache/device/wire fakes，包含IOC／wire先後、錯身分、deadline、callback錯誤、reentry、alias、no-reply、error reply、stop與ACK不確定性。另3項HMW測試以保存的實際CSR交易核對9筆tuple映射與失敗；兩份tape採獨立單調model clocks，是元件重播。
- [Fresh完整頂層](../results/mixed_supervisor_validation_001/ACCEPTED_MIXED.json)：`mixed_supervisor_full_001` 使用同一個新combined C library執行HPR/HMS/HDTX/HMW/HWE/HLE，實收9DMAframes、8HRT／1ASCII；HMS completed9／retired9、HPR9、HWE8／LWE1。Control sequence6／7／8分別對應globalTX7／8／9，均有明確RX ticket。
- 同次HWE每筆24word、LWE5word immutable readback時HDTX仍為FILL；ACK時HDTX已IDLE、HPR已finish。Legacy lane1共4個TERM，PS僅ticket6一個。實際MM2S由模型driver餵入HDTX-owned bytes，DMA IOC仍為明示替代，不是實板XAxiDma。
- 同次81份原VHDL FFT：15360inputs、12180selected、97440B與tap逐byte相同；24個FCS、三路owner8／4／12，C與FFT有重疊。Saved request／AXI response／預建HRT均未驅動fresh執行。
- Host129完整 **875/875 PASS**；native805、fulltop807、加入5項artifact核對後current808 source pins分別封存。兩個新A53 object僅為relocatable objects，沒有firmware link。原parser object由既有合格收據保留，未重新編譯原parser。

完整頂層的準備函式仍保存舊fixture derivation與舊library descriptors，以保留來源鏈；實際C actor選用`MIXED_NATIVE_INPUT.json`指定的一個combined library，沒有由這些舊準備前綴驅動交易。Native元件重播與fresh完整頂層各有自己的receipt／source archive，沒有互相升級資格。

收據：[final audit](../results/MIXED_SUPERVISOR_FINAL_AUDIT_001.json)。本階段1次native build、2個A53 objects、1次fresh fulltop／1個完成model grid。新IP／synthesis／CB-TB CRC／P3開檔／板卡／部署／RF操作均0。新增mode時的preflight縮排錯誤在啟動fulltop前修正，沒有冒列成simulation失敗或新的RTL結果。

## 接續整合

下一步將platform fault bank／IRQ／clock-stop通知接入同一HMS actor，完成mixed完整頂層fault矩陣；以受控原handler reply adapter取代Host-only `sendUDPcmd` stub，補DMA halt／quiescence與實際buffer lifetime。

後續仍須完成SoC CSR/base／正常IRQ CDC／GIC／CPU abort、保留DDR／MMU／cache、BSP/startup/main/linker、完整firmware，以及新頂層OOC／RAM／INIT／CDC／reset／I/O／PNR。Reference ETH DMA stream=UDP `phy_tx_clk`、AXI-Lite=`pl_clk0`、HPM1既有25targets與SM M03保持；B0020000未配置。

Physical25ms、長時多grid、fresh CRC/JPEG、真實camera、continuous RF video與相干fan RD未驗收，current BOOT/session UNKNOWN。原P3開檔額度0，板卡／部署／RF／接線操作須當次明確授權。整體目標維持ACTIVE。

後續[PS fault CSR與IRQ-first guard](PLATFORM_GUARD.md)已把原fence的PS IRQ／snapshot交給同一HMS actor：9fresh fault profiles與1normal full-grid通過，UDP停鐘先停止pending交易、恢復後收bank。原HMS／owners／consumers／RTL不改，固定等待窗FAIL與native compile FAIL均保留；硬體quiescence、正式GIC/handler/BSP/firmware與physical仍待完成。
