# BOOT-B4.1 複審（Claude，2026-12-01）

**結論：有條件可上板。** 僅適用於 BOOT SHA-256 `97083f926d833b6ddb7a535c61ee08c5ebc212f0e72654033b8d5da7a0b41f71`（app ELF `a86447818d35…`）。
條件見第 8 節，其中 **K1（寫卡後必須用 O_DIRECT 讀回）是新增的必要條件**；其餘沿用 kit。
B4.1 由 Codex 建置，也由 Codex 審查（`results/codex_b4_review_002`）；本審查沒有沿用那份審查的結論，只引用原始檔案、ELF 與工具本身。
本次沒有連板、沒有寫 SD，也沒有執行 Vivado 或 XSim；只做離線 ELF/BOOT 解析與重建。證據在 `evidence/`。

## 1. 身分與可重現性

| 項目 | 結果 |
|---|---|
| BOOT 分區（`evidence/bootcmp.py`） | 與 BOOT_B4 比較：分區 0（F1 FSBL＋PMUFW，0x2880，232,784 B）與分區 1（重建 A 的 PL，0x3b600，34,437,356 B）SHA 相同；分區 2（app，0x2112f00，434,248 B，`c6b6a91f…`）與交付 ELF 經 `objcopy -O binary` 的結果逐 byte 相同。開機標頭 0–0x100 相同 |
| 由交付原始碼重建 | 拿 `results/b41_codex_build_001/src`，用 `firmware/b41/Makefile`（與 `/home/lab609/HELIX_fw/b2_ws/Makefile.b41` 相同）在 scratchpad 重建。可載入映像與交付版只差 20 byte，位於 0x624d0–0x624e3，也就是 `.note.gnu.build-id`。build ID 是對整份輸出算的 SHA-1，其中包含記錄絕對建置路徑的除錯節，換一個目錄建置就會變。其他可載入 byte 全部相同，所以 **ELF 確實是由這份原始碼產生** |
| 相對 B4 的修改 | 14 個檔：`udp_dma_driver.c` 重寫、`cmd_parser.c` 改成嚴格解析、各命令 handler 改為回傳 int、`xrfclk.c` 會回傳 LMK 失敗。`net1_lwe.c` 只改了兩處：send 失敗時停止，以及在回覆行印出 tick |

## 2. ELF／map 緩衝區界線（由 ELF section header、符號表與 map 直接讀出，不依賴 Codex 的 JSON）

| 區段 | 範圍 |
|---|---|
| PT_LOAD | vaddr 0，filesz 0x6a048，memsz 0xc4480；入口 0 |
| `.bss`（含 FreeRTOS `ucHeap` [0x6e5a8,0x7e5a8)） | [0x6a080,0x7f400) |
| `.heap` | [0x7f400,0x81400) |
| `.stack`（EL3/2/1/0，`__el0_stack`＝0x84400 是堆疊頂端） | [0x81400,0x84400) |
| `.dma_buffers`（NOLOAD） | [0x84400,0xc4480)，map 中只有 `tx_driver.o` 0x40000 與 `udp_driver.o` 0x80 |
| `b41_ssb_dma` | [0x84400,0xc4400)，loadSSB；目前被 dac_deferred 擋住，執行不到 |
| `b41_rx_dma` | [0xc4400,0xc4440)，S2MM，64 B |
| `b41_tx_dma` | [0xc4440,0xc4480)，MM2S，64 B |
| `_end` | 0xc4480 |
| `Packet`（tx_dma_driver） | 值為 0x400000（從 ELF 讀出），在 `_end` 之上，程式沒有引用 |

三個緩衝區都對齊 64 B、長度是 64 的倍數，而且所在節區沒有其他物件，所以每塊緩衝區都獨占完整的 cache line。它們和程式、資料、bss、heap、stack、MMU 表都不重疊。
DDR 0–0x7FFFFFFF 經 HP0 可被 DMA 存取（B 的 HWH 第 8398–8399 行）。原版 75bc63fc 的 `recv_buf=0x10000`（XRFdc_CustomStartUp 內）與 `tx_buf=0`（向量表）已由前次調查確認，屬於原 HELIX 的潛伏缺陷（HW_SW_CONTRACT C15 補充）。

## 3. Cache 維護（以交付 ELF 的反組譯為準，見 `evidence/`）

- BSP 的 `Xil_DCacheFlushRange` 是 `#define` 成 `Xil_DCacheInvalidateRange` 的巨集（`xil_cache.h:51`），整份 ELF 只有後者一個實作。它的指令是：關中斷（DAIF），把起點向下對齊 64，每條 line 執行 `dc civac`，迴圈到範圍結尾，最後 `dsb sy`，再恢復 DAIF（`cache_invalidate_range.dis`）。
- `send()` 的呼叫順序：InvalidateRange(=clean+invalidate) → `XAxiDma_SimpleTransfer` → 等待 IOC。CPU 寫入值在 `net1_lwe.c`，發生在 send 之前，所以 MM2S 讀到的是已寫回 DDR 的資料。
- `b41_receive()` 的呼叫順序：（首次掛出時）InvalidateRange 整個容量 → SimpleTransfer → 等待 → 讀 S2MM_LENGTH（0x58）→ 長度必須 >0 且 ≤ 容量 → InvalidateRange 整個容量 → 交給 parser。
- `dc civac` 也會寫回髒資料，所以 DMA 擁有緩衝區期間 CPU 不能寫它。檢查結果：parser（strtok_r）只在 OK 之後才寫 RX buffer；下一次掛出前會先 clean，而掛出期間的 PENDING 路徑不碰 buffer。TX 在 DMA 進行中沒有寫入。另一個可能是投機預取產生的乾淨 line，完成後的 invalidate 會把它丟掉。結論：**順序正確**。

## 4. GIC 共用與 121／122 設定

- 整份 ELF 中，`XScuGic_CfgInitialize` 與 `Xil_ExceptionRegisterHandler` 各只有一個呼叫點，都在 FreeRTOS 的 `prvEnsureInterruptControllerIsInitialised`（`gic_init_callsites.txt`）。app 沒有第二個 GIC instance，也沒有改 IRQ 向量。
- `b41_dma_irq_setup` 的機器碼：兩次呼叫 `XScuGic_SetPriorityTriggerType`，trigger 都是 1（level-high），priority 分別是 0xA0 與 0x00；`init_udp_dma_driver` 傳入的 ID 是 121 與 122。這和 HWH 的 level-high 一致。
- `vApplicationIRQHandler` 透過 `XScuGic_ConfigTable[0].HandlerTable` 分派，與 `XScuGic_Connect(&xInterruptController, …)` 寫入的是同一張表。兩個 ISR 都先讀取並 ACK DMA，再設旗標；error 優先。0x00 優先權的 ISR 不呼叫 FreeRTOS API，所以不會違反 configMAX_API_CALL_INTERRUPT_PRIORITY。
- **限制**：Codex 的 QEMU 收據中，121、122 和 tick 68 讀回的 cfg 都是 0。tick 本身也設成 level（`ucLevelSensitive`），而且沒有寫入 edge 再讀回 2 的反例，所以那份讀回**不能區分 level 和 edge**。level 的證據以機器碼為準。在實板 GIC-400 上 edge 會讀回 2，因此 kit §2 的 `B41IRQ cfg` 檢查到上板時才有判別力。

## 5. 錯誤傳遞

- `init_drivers` 的失敗會傳到 main_thread，不會 bind NET1、也不會建立命令 task。失敗來源包括：`clockCFG_init` 新增的 LMK 失敗回傳、RFDC、conv、GPIO、SD、DMA TX、`UDP10G_init`（回傳 `init_udp_dma_driver`：CfgInitialize、SG 檢查、`b41_dma_irq_setup` 讀回失敗），以及 xbar。`b4_net_bringup` 失敗或 task 配置失敗也會停止。
- `send` 失敗包括 SimpleTransfer 錯誤、約 1 ms 內沒有 IOC、DMA error，都會讓 DMA 進入終止狀態。`b4_lwe_send_reply` 隨即 fail，net_state 變成 -1；`sendUDPcmd` 回傳失敗，`readReg` 回傳失敗，`cmdParse` 回傳 ERROR_EXECUTE，命令 task 印出 STOP 並結束。同一筆不會印 `B4LWE ok` 或 `B41 IOC`。
- RX 方面：長度為 0 或超過 64、payload 中沒有 NUL、未知命令或參數錯誤，都會讓命令 task 停止。這比原版嚴格，在只送固定 18 筆的前提下屬於預期的 fail-stop。
- 既有問題（B3 就存在，未改）：`sdfs_driver.c read_ip_from_file` 有缺回傳值的警告，`read_from_file` 隱式宣告 strtol。這兩個函式不在 B4.1 的讀取路徑上，屬於低風險。

## 6. NET1／LWE 順序與 RTL

`net1_lwe.c` 的 bring-up 與逐筆回覆，除了第 1 節列的兩處外，與 B4（a4714870）相同：PFS1 預檢 → udp_ip → NET1 identity → ATB → stage 0x40–0x58 → commit → LWE identity → bind，每筆回覆走 stage → ACTIVE → MM2S → DONE → retire。
這個順序在 B4 時已用整板 RTL（udp_stack、ethernet_axis、network_control、HPM1）做過 XSim（`net_contract_xsim_20261201_001` b4 模式）。我也比對過反組譯，MMIO 順序與測試台相同。這次 send 失敗改為停止，正好符合 RTL 的語意：LWE 停在 ACTIVE，不會 retire。

## 7. 測試台與收據有沒有循環論證

| 收據 | 判斷 |
|---|---|
| QEMU IRQ 模型（`b41_codex_build_001/irq_model`） | 實際編入交付的 `udp_dma_driver.c` 與 `b41_irq.c`，用 QEMU 的 GIC、TTC 與 FreeRTOS 執行真正的 ISR；只把 `XAxiDma_CfgInitialize`／`SimpleTransfer` 換成模擬，用軟體 pending 觸發中斷。「48 次 IOC、tick 推進 48」驗證的是 ISR 有被呼叫、tick 沒有停，不是循環論證。但它**沒有驗證** level 電平與 ACK 的關係、DMA 與 cache 的一致性，cfg 讀回也不具判別力（見第 4 節） |
| Parser XSim（`codex_b4_review_002/parser/release02`） | `cmdParse` 來自交付原始碼，輸入是 S2MM 實際收到的 22 byte。第一筆的 PFS1 ID 由測試台 stub 提供；第二筆 0xB0000000 從 UDP RTL 實際讀出 c0a80580；回覆內容取自 parser 的回傳值。NET1／LWE 的寫入序列由測試台照韌體順序撰寫，不是執行韌體本身，**這一段屬於「同一作者寫兩邊」的一致性檢查**；獨立證據來自第 6 節的反組譯比對。send 失敗注入得到 cmdParse=3，有獨立價值 |
| Host kit fixture（15 項） | 用模擬的掛載與封包測試工具的分支邏輯；SHA 與現場版相同。真實的檔案系統與 page cache 沒有涵蓋，這就是 K1 的來源 |
| `codex_b4_review_002` | 由建置者的同一方提出，本審查不把它當作獨立證據 |

## 8. 上板條件

K1（**新增，必要**）：`b41_card.py put` 的讀回是寫完後立刻在同一次掛載中讀取，可能直接從 page cache 取得，無法證明資料已經寫進卡片。卸載前要再做一次繞過快取的讀回，結果必須等於 `97083f92…`，否則停止、不得上電：

```bash
dd if="$M/BOOT.bin" iflag=direct bs=1M status=none | sha256sum | tee "$L/boot_odirect.sha256"
```

這與 11/30 B3 的做法相同。只要 put 沒有成功（回傳非 0），就不會執行到卸載，可以保持原狀。

K2：完全照 `docs/LAB_B41_KIT_SUPPLEMENT.md` §1–§4 操作，並沿用 `docs/LAB_B4_KIT_SUPPLEMENT.md` 的停止條件：NET1 bind 前不觸發任何 RF；session 期間不拔插 SFP、不動網卡；不讀 0xB0030204。B5b 可以跳過。

K3：`B41IRQ setup_ok` 那一行中，121／122 的 cfg 必須是 0 或 1，en=1，prio 為 a0／00，而且 68 en=1。出現 2 或 3 就表示是 edge，立即停止。

K4：上板只驗證控制讀取。實板的 IRQ 電平、DMA 與 cache 一致性、C17（link 掉線就永久 fault），以及阻塞的 MMIO，都還是 UNKNOWN。新增的 fail-stop 路徑（LMK 回傳檢查、嚴格解析）在實板上第一次執行；如果因此停止，屬於可以接受的保守結果，記錄後停下即可，不要重試。

舊 B4（`c806b2f7…`）維持「不可上板」。
