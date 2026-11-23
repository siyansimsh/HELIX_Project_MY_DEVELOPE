# TX SDK Host fixture 的紀錄預算

完整 DSP 第 004 輪在 bootstrap bank 的第 5 個 word 中斷，尚未 ARM，grid／DAC trace 均為空。原始 FAILED 收據、4-word prefix、INFO 與 CONFIGURE 的部分證據全部保留。

`tests/native/tx72_binding_host.c` 原先只有 128 筆 handler journal。已完成的 53 次 handler read 各記錄 read／reply 兩筆，加上 22 次 write，共 128 筆；第 76 個命令進入 read callback 後，journal overflow 使原生 fixture 設定 fault，HSC 因此失敗。以原 pinned `tx72_native_004/tx72_binding.so`、相同命令順序和保存的 callback 值短程重放，已重現第 75 命令成功／第 76 命令失敗的同一邊界。此重放沒有重跑 HSC、MAC、RTL 或 RF。

修正僅涉及 Host 測試 fixture、診斷及錯誤處理：handler journal 為 4096 筆，每個完整命令先檢查所需空間，空間不足時先拒絕，不執行無法記錄的 callback，也不覆寫歷史。新的 TX native library 在自己的結果目錄衍生 SDK device/cache fixture，將 journal 設為 65536 筆，保存可逆 diff 與來源審查；共用 fixture 保持原始 4096 筆與逐 byte 相同內容。兩種容量都可從 ABI 讀回，完整 continuous 模型在開始前檢查能力與實際載入值。

作為預算參考，已通元件的必要流程有 264 次 register read 與 73 次 write，光這些 handler 即需至少 601 筆紀錄，另有原 TX 控制流程。新的有限兩框測試保留完整紀錄，並檢查實際使用量／overflow。這些固定容量仍是有界測試預算，不能當作任意長度 live session 的日誌實作或 RF 資格。

第 004 輪也暴露裸 `AssertionError()` 會產生空字串錯誤。Host owner 現在保留非空的第一個錯誤並拒絕後續操作；C dispatcher 失敗時保存 step code、SDK 狀態、handler counters、trace 尾端和容量。這些修正仍須新的 native 邊界測試、實際 TCR1 Host 元件重驗及完整回歸，不能沿用舊版的 PASS。

原 SDK handler 的擷取函式本文、RF 模型時鐘、25 ms 操作期限、TCC1 的 `F_HOLE` 與原 routed DCP／bitstream 不修改。修正後仍須新結果目錄執行完整兩框 SDK／MAC／IFFT／CP／FIR 整合、同批數值與 DAC cadence 驗證；第 004 輪保持 FAILED。

證據：`results/tx_continuous_journal_repro_001/RECEIPT.json`、`RESULT.json`，以及 `results/tx_continuous_journal_validation_001/BASELINE.json`。新 native library 的通過狀態以其當次收據為準。
