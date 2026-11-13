# Legacy ASCII 命令 consumer

後續[同次MAC／C整合](LEGACY_CONTROL_EVENTS.md)已完成新6筆PS、2筆HRE及router fault交付；本文件的6筆保存重播維持原scope，實際firmware/DMA與返程TX仍未接。

隔離候選 `legacy_ascii_candidate.c/h` 與 `legacy_ascii_dispatch.c` 已完成 Host sanitizer 驗證。原 `arm_baremetal_app`、共用 library、RTL 與 routed DCP 沒有修改。這是接回原命令 consumer 的一個步驟；實際 DMA／firmware 與同次 router fault→C 送達仍未完成。

## 原來源與觀察

`lib/cmd_manager.cpp::sendCmd` 傳送 ASCII 命令、參數與換行，不附 NUL。`arm_baremetal_app/udp_driver.c::process_request` 固定呼叫 `recv(recv_buf,64)`，成功後直接呼叫 `cmdParse(recv_buf)`。原 `udp_dma_driver.c::recv` 只回傳成功／失敗；其 header 宣告 `u32*`，definition 使用 `u8*`。目前來源沒有提供 DMA 實收長度，也沒有在這條 RX 路徑觀察到 completion 後的 cache invalidate。IOC handler 設 `RxDone`，error handler 會操作 DMA reset；這些是來源觀察，未執行它們，也不代表目前 BOOT 的身分。

原 `cmd_parser.c` 的 14 筆 `cmdtab` 沒有 sentinel，搜尋卻使用 `*cmdtab[i].cmdString`；已找到命令後也沒有跳出迴圈。新 Host 負例確認：

| 獨立 process 輸入 | 實際診斷 |
|---|---|
| 合法 `readReg 0x0\n` | ASan global-buffer-overflow，原檔 line 154 |
| 未知命令 | ASan global-buffer-overflow |
| 200-byte 文字加 NUL | ASan stack-buffer-overflow，無界 `strcpy` |
| 64-byte allocation，沒有 NUL | ASan heap-buffer-overflow |

這不是實板 crash 或 RF 根因證明。原 translation unit 另外保留不相容 function pointer、signedness 與 unused-variable warnings；新程式以 `-Werror -Wconversion` 編譯。原 TU 的 Host libc fortification 在診斷 compile 明確關閉，讓 ASan 能觀察越界本身；原 source bytes 與 production compile flags 均不改。

## 候選契約

`hcp_parse(input, actual_length, output)` 接收一筆完整、由 receive owner 持有的 datagram。長度必須是實收長度，不可用 capacity 或 `strlen` 代替。輸入長度 1～127 bytes；拒絕 embedded NUL、非 ASCII 與不支援的控制字元。命令名不分 ASCII 大小寫，接受原分隔符與 CR/LF；參數數量必須完全一致。純分隔符不呼叫 handler。解析不改輸入，拒絕時不改 caller output。

14 個名稱／type grammar 在 compile 前與 pinned 原表逐筆比對。`u` 為 uint32，`l` 為 uint64，`i` 為 int32；數值必須完整消耗 token，拒絕 overflow、unsigned 負數、NaN／Inf／浮點範圍錯誤。`writeReg` 的 `i` 額外接受 uint32 正值的完整 bit pattern，保留原 C++ `writeReg(uint32_t)` 以 unsigned decimal 傳送 `4294967295` 的行為。

`hcp_run_legacy` 先完成解析才 dispatch；使用符合原 handler definition 的 prototype，原 `triggerTX`／`triggerRX` 為 `void`。int handler 非零回傳轉成 `ERROR_EXECUTE`；void handler 只能表示呼叫返回，不能推論 AXI response、DMA completion 或 ACK barrier。`convData_t` 使用 pinned 原 header，不另定一份 ABI。候選適用單 actor／owned buffer；沒有新增 ISR、thread、hook preemption、取消或 RF_STOP 契約。

## 已執行的離線驗證

`results/ascii_consumer_003/ASCII_CONSUMER_RECEIPT.json` 與 `ASCII_CONSUMER_QA.json`：

- 14 個命令 dispatch、極值、缺／多參數、malformed numeric、實收長度與 residual buffer、拒絕時無 handler 呼叫與輸入／output 保持、int handler error，共 46 項檢查。
- 10,000 筆固定 seed、精確 allocation 的任意 byte strings，執行 ASan／UBSan parser 檢查。
- 從既有 `legacy_duplex_003` 正常／fault 兩批的 accepted PS AXIS，以 TKEEP／TLAST 取得 6 筆各 19-byte payload；逐筆重播至候選，再呼叫原 `readReg` body，每筆恰一次 stub read、一次 stub reply。

Host executable 連結 pinned 原 parser TU，候選直接呼叫其 `readReg`／`writeReg`／`initPlatform` body；所有 device I/O、GPIO、send、delay 與其餘 handler 都是明確的 Host stub。任意 read 位址／回覆 pattern 僅屬這個 fixture，沒有操作真實 MMIO。保存 PS 的來源不會變成這次新的 MAC／RTL execution，也不會變成 firmware qualification。原 TU 使用 ASan，新候選與 checks 同時使用 ASan／UBSan；動態 runtime 未完整封存。

前兩次 root 保留：`ascii_consumer_001` 的長輸入先被 Host libc fortification abort，未符合原 ASan-specific guard；`ascii_consumer_002` 四項原負例成立，但正常 candidate process 被 LeakSanitizer 的 ptrace 限制中止。`003` child environment 明確使用 `ASAN_OPTIONS=detect_leaks=0:halt_on_error=1`，保留 ASan／UBSan，**未驗收 memory leak**。沒有把前兩份 FAILED 收據升級。

## 尚待整合

repository 含 ignored files 的 `xparameters.h`／`xaxidma*.h/c` 搜尋只找到一份研究用 stub，未找到可綁定本專案的 generated BSP／AXI DMA driver。實際 MMIO base、driver version、DMA 實收長度、cache／IRQ／buffer ownership、peer filtering 與 firmware build/link 身分仍需綁定。原 `recv()` 不符合新 parser 所需的 length 契約；現在不能直接以新名稱替換原呼叫就宣稱完成。

下一步將候選接進新的同次 MAC／C fixture，讓原 PS payload 的實收長度與 router sticky fault 有明確、可核對的事件交付，再補接返程 Ethernet；不能以此處保存 trace 重播代替同次送達。原 P3 開檔額度 0。本項無新 RTL／FFT／decoder／CB-TB CRC／synthesis、板卡、部署或 RF 操作。

後續離線入口：

```sh
HELIX_REALTIME_SISO_ISAC/scripts/test-ascii-consumer \
  --root HELIX_REALTIME_SISO_ISAC/results/ascii_consumer_NEW
```

已完成的 root 不重跑；恢復優先讀 [CURRENT_STATUS.md](CURRENT_STATUS.md)。
