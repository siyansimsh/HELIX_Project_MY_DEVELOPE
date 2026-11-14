# 原 C 與完整 FFT／RXR1／單 MAC 的同次閉環

`ps_data_native_001`沿用原 `observed_control_001` C binary，沒有 C／A53 重建。這輪的8個新 HRC 均由同一個原 MAC RX 模型接收，經 HRC guard產生實際96-byte HRE，再交給原 C／HDS／AXM backend。C實際產生的96-byte HRT經原 HWE／serializer、三路 owner與同一個 MAC送出；沒有預建 HRT、saved request 或 saved AXI response。

同次完成 **11,437筆PS callbacks／11,457個IPC requests／137筆AXM target transactions**。137筆包括129筆由同一C AXM backend直呼的RXR1操作，以及8筆實際HRC經C dispatcher送達的操作；不宣稱129筆RXR1 staging／bank reads各有獨立HRC。每筆target以C backend tag、window、offset及response核對，tag不等於HRC job number，沒有用時間鄰近配對。

## 資料面與完成前綴

| 路徑 | 同次數量 | 完成依據 |
|---|---:|---|
| C HRC→HRE→HRT | 8 | actual HRE、原C TX buffer、HWE readback、同MAC TERM |
| constructed legacy Ethernet | 4 | 完整frame grant與同MAC TERM |
| RXR1 | 12 packets／1 grid | 原完整FFT、RXM1、同MAC TERM與STOP bank |

新 arithmetic input為15,360 beats，原完整FFT輸出及RXR1 selected words皆12,180。從實際XGMII closed bytes驗FCS、IP及UDP checksum後，RXM1重組97,440-byte grid，與同批FFT tap逐byte一致。三路總共24個wire/FCS frames；8個control及12個RXR1另驗IP/UDP，4個constructed legacy frames核對bytes/FCS。RXR1 STOP bank只計12，HWE completed／retired只計8。

第6筆C交易在input332時開始；完整回覆與退休時input9460／selected6960／HRT completed6，input仍未完成。第7筆從input9639／selected6960開始，結束時RXR1已完成8個packets，直接觀察到C控制與資料drain重疊。這些是同次fixture model observations，不是實體latency或RF time。

每筆HRT的24-word immutable readback都發生在公開owner API所示的TX_FILL／completed=job−1／HCT pending1；HWE ACK時則為TX_IDLE／completed=job−1／pending0。原fake trace容量仍256，不擴充C trace；即使trace飽和仍保存逐筆owner-state證據。數位wire event先於fake DMA IOC，之後C才退休，不能將fake IOC當作wire completion。

## Clock、停止與執行身份

沿用上一版top的PS10ns／control10ns／RF4.069010416ns／UDP6.4ns／MAC RX8.2ns／TX observer7.4ns。Idle IPC期間model clocks可暫停；背景source啟動後持續推進，直到完整FFT及12個RXR1 TERM。C callbacks使用觀察到的UDP cycle換算model clock，原production25ms值沒有改動；600秒group wall budget與file callback等待不授予實體25ms資格。

`native_file_probe.vhd`以textio狀態檢查request，不產生不存在檔案的逐次警告；另有不依賴clock的stop marker observer。`probe_002`在沒有clock、request2仍pending時，觀察stop且ready serial保持1。這是局部constructed probe測試，不是使用者pause，也沒有寫global stop或更改goal status。

`ps_data_native_probe_001`因跨語言VHDL instance使用 wildcard `.*` 而elaboration FAILED；改為顯式port binding，並將probe分析放到simulation之後，002通過。原收據保留，沒有重跑已完成的native／FFT模型。

Native執行source742、probe002執行source743，之後加artifact tests為current744；Host121完整795/795通過。Current wrapper增加probe分支；native001的source身份不回填為current744。實際native C actor、top／owner RTL、native_file_probe與native analyzer的執行bytes均保留核對。

Control C library為`wire_event_host.so`（SHA前綴`955738b5`）；歷史checkpoint的generic `native_binary`則是capture executable `isac_native_loopback`（`84176d9f`）。兩者角色不同且都未變。首版audit誤比較兩種binary而失敗，另存方法／failure後修正audit，沒有因此重跑C／FFT或改寫執行收據。

入口：`scripts/test-ps-data-mac --mode native --root <新的 results root>`；`--mode probe`為獨立停止偵測fixture。未完成操作保持pending／UNKNOWN，只有matching parent wait／terminal收據才證明程序結束。不能搶先中斷任意blocking SDK；實體DMA/GIC/deferred handler與RF_STOP仍未完成。

## 尚未完成

本輪是Host native C、fake DMA/cache、synthetic arithmetic FFT及digital MAC模型；不是target firmware、實體MMIO、fronthaul NIC、RF、fresh MATLAB CB/TB CRC或JPEG。只驗一個正常grid及8個正常control；新top的完整fault matrix、長時多grid、25ms、OOC/mapped INIT/CDC/reset/I-O/PNR仍待完成。

完整legacy ARP／PS四byte reply／SM engines尚未接回目前Ethernet seam；下一步須讓原legacy streams接到單一三路owner，避免疊加舊MAC或重複計同一TERM。接續aggregate faults/IRQ、正式SoC map/reset/USER政策、realBSP／完整firmware，以及另需當次授權的實板、continuous RF video與相干感測驗收。目標仍ACTIVE。

恢復先讀 [CURRENT_STATUS](CURRENT_STATUS.md)；各收據及SHA見 [實驗索引](EXPERIMENT_INDEX.md)。

最新 legacy 整合：[完整 legacy streams 與原 C／full FFT／單 MAC 同次模型](PS_LEGACY_STREAM.md) 已通過 `ps_legacy_stream_004`，ARP1／PS1／SM return2取代任意背景封包，完成 prefix仍為8／4／12。正式 SoC／BSP／fault IRQ／physical／continuous RF目標尚未完成。
