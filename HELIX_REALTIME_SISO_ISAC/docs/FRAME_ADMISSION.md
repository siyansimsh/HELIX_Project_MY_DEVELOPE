# Legacy PS／RF 整包驗證與放行

原 legacy parser 的 payload error 可能在最後一拍才出現。前階段 case11 實際量測到 PS consumer 已接受7 words：正常命令3 words，加上錯誤封包4 words，最後才收到 USER error。Platform fence 能停止後續交易，不能收回已經送出的資料。原紀錄與失敗收據保持原位，詳見 [PLATFORM_PROTOCOL](PLATFORM_PROTOCOL.md)。

本階段在原 UDP parser 與 PS consumer／SM 之間各加入一個 `axis_frame_admission`。必須先收到 LAST，核對 USER、KEEP、宣告長度、實收 byte 數與容量，整包有效才產生 consumer VALID。沿用原 MAC、FCG1、FFT、SM、三路 owner 與 retained C，不修改共用 IP 或原 wrapper。這是離線候選整合，尚未部署。

## 格式與使用權

- PS 上限127 bytes：依據原 `arm_baremetal_app/cmd_parser.h` 的128-byte buffer，保留終止字元空間；允許最後一拍連續低位 KEEP。127不是 DMA 容量。原 DMA 的256-byte receive capacity 與只回傳 status 的 `recv()` 均未修改。
- RF 上限8192 bytes：依據 `include/udp_transport.h`、`lib/udp_transport.cpp` 與 ARM UDP driver 的既有分包契約。SM 不消費 KEEP，因此 RF 每拍必須完整8 bytes，封包長度亦須8-byte對齊。
- 每個 gate 有兩個 packet slots、單一待處理 header 與同步 RAM 讀出的 elastic output。兩個 slots 滿時 payload 背壓，等待 gate 自身空間不計成來源 idle timeout。
- `ps_admitted_length`／`rf_admitted_length` 是已驗證的實際 byte 數，與輸出 VALID／packet 同步，stall 時保持。它們目前在 UDP domain；尚未成為 physical CSR 或真實 PS DMA actual-length API。
- PS 容量錯誤可整包拒絕後接下一正常命令。RF 拒絕會停止當前平台 lifetime，因為單純跳過無序號的 waveform chunk 可能錯用剩餘 SM 額度。
- 缺 LAST 的輸入以 idle／持續輸入 word limit 觸發 fatal，沒有完整封包結束證據時不增加 terminated rejected frame 計數。

Warm reset 使 lifetime 失效並保留計數／fault，不會重新 arm。**已驗證的正常封包在輸出途中遭 reset，仍可能已送出部分資料**；unit14刻意觀測 admitted1／completed0／output1。實際接收端仍須用 lifetime fault 取消及丟棄半包，不能宣稱 rollback。Completed 只在 consumer 接受 LAST 時增加。

## 已執行證據

| 層級 | 情境 | 結果 |
|---|---|---|
| Gate XSim units | 16個情境：晚到／中途 USER、KEEP、長度、超長 drain、雙 buffer 背壓、缺 LAST、重複 header、暖 reset／停鐘 reset | PASS；未完成輸入與已結束拒絕封包分開計數 |
| Full top case14 | PS 最後一拍 USER error | 正常19-byte命令通過原 C；bad PS words0 |
| Full top case15 | RF 實收32 bytes、宣告128 bytes | SM 尚有接收額度，bad SM／RF words均0 |
| Full top case16 | PS128拒絕、PS127接受，再觸發 PS reset | 128-byte封包0 consumer words；127-byte命令實收長度正確並由原 C 回覆 |
| Full top case17 | RF9-byte非完整 word | admission alignment error16，bad SM／RF words均0 |
| Full top case18 | RF8200超過8192上限 | admission size error8，bad SM／RF words均0 |
| Full top case19 | 完整81份原 VHDL FFT，正常三路同 MAC，再注入 PS error | 正常97440 bytes與同次 tap一致，24 FCS／完成8,4,12；額外正常 PS 後25 FCS／8,5,12；pending9不加成功 |

每個 full-top case 都先經原 parser 的3個 header errors與1個 bad FCS，再由同 MAC 回覆下一筆有效命令 `cafe0006`。命令的裝置讀值是 Host stub，原 retained C binary 不改。PS consumer 的 KEEP-derived bytes 與 admitted length 均逐筆核對，沒有用 DMA buffer capacity 代替實收長度。

每個案例都先送正常8192-byte RF payload，核對 gate→SM 與 SM→RF 的1024 words逐 byte相同、SM LAST與每16 words的 RF fragment LAST，並確認錯誤注入前 SM READY 為1。零 bad handshakes 因此具有已開啟接收路徑的前提。

6個 pending C交易各失敗一次。C停止後無新 PS callbacks，late success／重新 arm 被拒絕；完成 prefix 保留。HWE source fault1／pending1／retired prefix 保持，不能重用。HDS仍回既有 `HDS_CANCEL`，硬體 cause 類別另記錄，未改 C API。

第一次 case14 執行因 test fixture 在通知 C actor 前漏 flush `ADMISSION_PS.tsv`，actor讀到空 metadata 而失敗；終止後檔案中3筆 length均19。僅補 fixture flush，另建 `_002` 通過，原 `_001` 的 stderr、來源 archive、terminal witnesses保留。這不是已觀測的 gate資料錯誤，也不是板卡故障。

## 收據與來源

- [Gate units](../results/frame_admission_units_001/QA.json)
- [六個 full-top bindings](../results/frame_admission_validation_001/MATRIX_RECEIPT.json)，case14另有獨立 [binding](../results/frame_admission_validation_001/ACCEPTED_CASE_14.json)
- [Source format audit](../results/frame_admission_validation_001/ADMISSION_CONTRACT_AUDIT.json)
- [完整範圍 audit](../results/FRAME_ADMISSION_FINAL_AUDIT_001.json)
- [Host125 regression](../results/HOST_NETWORK_TESTS_125.json)
- [本機 commit／resume 核對](../results/FRAME_ADMISSION_RECOVERY_001.json)

Units執行時765 source pins，full-top執行770，最後加入 artifact tests 後 current771；這三種 identity 分開封存。Host125完整818/818 PASS，不把回歸數量算成新的 RF／FFT／CRC實驗。新完整 FFT只有case19的一個 grid。

## 上板前尚缺

1. 正式 PS receive ownership：同一 DMA上的 HRE與 ASCII 封包如何分類、驗證實收長度、交還 cache／buffer，以及 lifetime fault後如何丟棄半包。Fixture分開呼叫原 C consumer不能證明實際 BSP 已完成分類。
2. 正式 SoC control／fault／protocol CSR、base allocation、CDC與 IRQ／GIC連接；保留 reference HPM1既有25 targets與SM M03／B000A000。B0020000的無重疊 probe不是 allocation，更不是 current BOOT證據。
3. 真實 DMA halt／quiescence、CPU abort／stalled MMIO、startup／main／linker與 firmware。這一階段沒有新 C／A53 build。
4. 新頂層 OOC、RAM mapping／INIT、實際 clocks／reset／CDC／I/O／佈局時序。`ram_style`與同步讀法不等於實際 BRAM mapping已驗收。Generic watchdog是模擬契約，不能當作 physical25ms達標。
5. 更完整 fault／多 grid／長時間與電源中斷驗證，以及同頂層 fresh MATLAB CRC／JPEG、真實 camera、continuous RF video與相干 sensing。Current BOOT/session UNKNOWN，尚無新板卡／RF／部署證據。

原 pinned P3唯讀額度0，本階段未再開啟。License、原 DCP、歷史收據、共用 bitstream與三個 retained binaries未改。整體 continuous SISO ISAC目標仍 **ACTIVE**。

接續[單一RX owner C分派](PS_RX_DISPATCH.md)已完成12個有界情境，使用實收長度在同一個RX lifetime處理HRE／ASCII並保留reply ownership。這不等於本文realBSP門檻已完成：現有RTL仍有分開的兩路接收及兩種回覆入口，PL合流／TX分流／CDC、正式supervisor與firmware仍待整合。
