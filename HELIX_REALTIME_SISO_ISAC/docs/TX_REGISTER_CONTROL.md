# TX TCR1 控制介面

TCR1 是 `tx_register_candidate` 的符號 AXI-Lite 控制窗口，接到已保存的 TGP1 原 TX 設定與 TCC1 連續控制組成。沒有指定實體 MMIO base，也沒有賦予板卡、部署或 RF 權限。

## 暫存器契約

所有暫存器為 little-endian 32-bit words，地址必須四位元組對齊。非零 write strobe 必須為 `0xf`；零 strobe 無副作用。AW/W 可分離，B/R 回覆在 backpressure 下保持穩定，每個方向至多一筆 outstanding。

| Offset | 內容 |
| --- | --- |
| `0x000` / `0x004` | TCR1 ID `0x31524354` / version `0x10000` |
| `0x008` | ready、bank-valid、fatal、pending、INFO-held、command-port-ready，依序為 bits 0–5 |
| `0x00c` | sticky frontend faults |
| `0x010`–`0x03c` | 12 個 request staging words |
| `0x040` | action：1 submit、2 bank release、3 INFO latch、4 INFO release |
| `0x044` | 寫 1 保留 ingress cancel；不是 RF_STOP 證據 |
| `0x048` | staging written mask，低 12 bits |
| `0x080`–`0x0bc` | 16-word frozen INFO |
| `0x100`–`0x1ac` | 44-word frozen TCC1 bank |

Request 順序是 cookie、nonce、RF epoch、sequence、profile 各兩個 words，再接 key 與 opcode。Opcode 高 24 bits 必須為零。每次 submit 需要重新寫齊 12 words；cookie 必須非零且嚴格遞增。TCC1 的 ARM/END/SNAPSHOT/cancel 效果判定仍由 RF domain 與原 frozen-bank schema 決定。

Pending 或 INFO-held 期間，只允許改寫 cookie 的兩個 staging words，供 matching release 使用。Bank release 要求 mask 恰為 `3`、cookie 同時匹配已提交命令與 frozen bank；錯誤釋放不清除 bank。正常完成後 mask 清零，才可準備下一筆 request。

Frontend fault bits 為 decode `1`、strobe `2`、stage `4`、command `8`、port `16`、cancel `32`、warm-reset `64`、exhaustion `128`。故障保留並送入 ingress fence。讀錯地址與 submit 同 edge 時，該 submit 必須被抑制。

## INFO 與工作階段

INFO 只在 explicit latch 時凍結。16 words 為 TCI1 magic/version、status/faults、generation、last-cookie、held-bank cookie、bus epoch（各 64 bits）、staging mask、bank words=44、last opcode、reserved=0。

Cold bus epoch 為 1。暖 AXI reset 即使發生在 CTRL 停鐘期間，也會保留 reset event；恢復後 epoch 增加並永久 poison 此 frontend lifetime。Reset 不替 Host 清除 pending、last-cookie 或已凍結 bank。INFO 必須以同 generation 的兩個 cookie words matching release。

RF soft reset 可在 bank 凍結之後發生，因此舊 bank 即使仍完整且 header 正確，也不能證明「目前」的 RF epoch、BOOT 或實體相位。已知 context 的 epoch 不匹配必須拒絕；未知但未觀測到的 reset 不能由舊 bank推斷不存在。

## Host backend

`TxRegisterOwner` 使用分開的 TGP1/TCR1 callbacks，並要求 explicit nonce。Callback 必須自行遵守傳入的 deadline；此同步 actor 無法中斷阻塞 callback 或 sink。`Reply.offset` 只代表軟體 callback 關聯，AXI 沒有回傳地址 echo。

流程為 configure → open/bootstrap → ARM → snapshots/END 或 ordered ingress fence。Open 拒絕 prior cookie、dirty staging、orphan bank/INFO，以及不符合 fresh RF snapshot 的資料；不接管前一個 owner。每筆副作用前先保存 durable intent；完整原始 44 words 在驗證與 release 之前保存。所有相關身份、profile、計數順序與已知 epoch 均通過後才 release。已知 fault 不會因 callback 遲到而只被歸類成 timeout。

錯誤後保存第一個失敗、部分 INFO/bank prefix 與觀測 mask，至多執行一次另有 deadline 的 best-effort ingress cancel。沒有命令重送、重新 ARM、自動恢復或 RF_STOP 推論。預設 operation budget 為 25 ms；file IPC 模擬允許 10 秒處理 fsync/排程，不能作為 25 ms 或實板吞吐量驗收。先前 5 秒 budget 的失敗與 24-word prefix 保留，不追補為 PASS。

## 證據與後續

驗證入口：`scripts/test-platform-fault --mode tx-register --root <新的結果目錄>`。每次保存獨立 source archive、原 VHDL slaves、vendor converter/XPM、產生的 fixture 與 diff、Host barriers/transcript、工具與 process terminal 收據。完整歷史中 FAILED 結果保持 FAILED。

File IPC request 使用完整寫入後的原子 hard-link 發布，名稱不可覆寫；這些暫存訊息不保證斷電存活。Owner intent、INFO/raw bank 與驗證前後 barriers 仍以 file/directory fsync 保存。只有 request 檔存在不代表 command effect 或可以恢復 owner。先前 10 秒模型在完整 bank/release 後的最後確認讀取仍逾時，該結果維持 FAILED；暫存訊息與 durable journal 的保存需求分開。

符號控制元件測試的 dimensions 為 grid/CP/DAC=`4/3/6`。完整同 SDK IFFT/CP/FIR、多框 numeric/cadence、SoC base/reset/IRQ、firmware、實體 DMA、OOC/CDC/timing、影片與 Range-Doppler 均為後續獨立門檻。驗證通過的目前 binding 見 `results/tx_register_validation_001/ACCEPTED_MODEL.json`；未產生該 binding 前不可將此文件視為 PASS。
