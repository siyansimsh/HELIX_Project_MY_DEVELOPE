# P3 持續 session（P0，只改 Host）

目標：在 P3 BOOT 867e2b05 不變的前提下，把 11/11「一個 process 一個 chunk」改成「初始化一次、逐框 TX/RX」的持續 session。

## 1. 與 11/11 的關係

實體路徑盡量沿用 11/11 的 P3 live 實作，只替換迴圈。

| 部分 | 來源 | 狀態 |
|---|---|---|
| preflight（helix 建構子／initPlatform、configure_platform、RFDC／PL／LDPC 讀回、load_SSB 與 LBM 讀回、stale queue、snapshot） | `campaign_a::Hardware::preflight`（mp4_runner.cpp → sealed_runner_base.inc → experiment_runner_10392.cpp） | 原樣 |
| transmit、receive_and_preserve、NIC 計數、transport 報告 | 同上 | 原樣 |
| priming 的 fragmenter 0→1 barrier | `TxFragmentationCompletionBarrier` | 原樣 |
| P3 Guard | 由 11/11 的 `p3_contract.hpp`（e01eee47…）經 7 處受檢文字替換產生 | 計數改成 mod 16，TX 上限改由 session 設定 |
| `entry_boot`／`entry_plan` | 抄自 11/11 的 `p3_main.cpp`，綁 P3 RUNNER_SPEC 與 BOOT 867e2b05 | 刪去只適用單一 chunk 的 budget、E1、observer 檢查 |
| 編譯旗標 | 11/11 的 `HOST_ADAPTER_COMPILE_002.json`（預先 include `radio_control_p3.h`） | 只換來源、輸出路徑與自己的 include 目錄 |
| 連結物件 | 11/11 binary 543625934574… 的同一組 object（udp_transport_observed.o、radio_control_10392.o、runtime_observer.o、rfdc_runtime_snapshot.o、helpers.o、libHELIX.a） | 原樣 |

**偏離 11/11 的地方**（都寫在收據的 `deviations_from_11_11` 欄）：
1. 每個 session 只初始化一次。
2. 計數 mod 16，取代「兩筆上限」。
3. 狀態讀值先存在記憶體，每框寫一次。原版是每讀一次就 fsync 一次。
4. 不收集 E1 first-read status（11/11 衰減研究用的觀測）。
5. 以下可用 policy 切換：
   - `rx_flush_per_grid`（預設開）：每框前送 enableRX 0→1，清掉 controlled buffer 裡排隊的舊視窗。
   - `fragmenter_wait_per_grid`（預設開）：TX 後輪詢 0xB000A000 bit0＝1。
   - `priming`：`SESSION_ONCE`（預設）或 `PER_GRID`（每框重做 11/11 的 priming 順序）。

## 2. 每框流程

```
[rx_flush] enableRX 0 → enableRX 1
讀 0xB000A000（記錄 TX 前 bit0；前一框留下的 1，不要求為 0）
Guard.before_tx：P3 狀態＝0xD3｜permit｜(done mod 16)×0x1111
transmit：triggerTX 97440＋12 個 datagram（原 library）
[fragmenter] 輪詢 bit0＝1（25 ms，100→1000 µs 退避）
receive_then_complete：triggerRX＋收 97,440 B（原 library 與完整性判定）→ 等 P3 output-complete（mod 16）
寫 Grid_i.json（時間線、狀態樣本、raw SHA），不完整就停，不重送
```

**fragmenter bit0 的語意**依實際部署的 fragmenter（v14 rx6_atomic 系列）：trigger 上升緣與 TX arst 時清 0，傳完設 1。11/11 的收據也吻合：C1 在 priming 前讀到 0x80000000。repo 的 `fpga/IP_REPO/stream_manager_1_0` 是較舊的版本，不會清 bit0，不能拿來判讀。

## 3. 安全與界限

- **實體模式**：
  - 必須有單次使用的 `HELIX_P3_RF_AUTHORIZATION_V1`，內容包括 BOOT 867e2b05、CONDUCTED、總衰減 10 dB、不接天線或放大器、最長秒數與最大框數，以及六項現場確認。使用時會產生 `.consumed` 標記。
  - 要取得 `results/P3_BOARD.lock`，不得以 root 執行，也不能在有 LD_PRELOAD 或 shim 的情況下執行。
- **RF stop**：遇到 STOP_REQUEST、SIGINT／SIGTERM 或時間上限時，不再送 trigger，接著 enableRX 0、做 post snapshot、關 socket。
- **離線模式**：跑同一個 binary，透過 LD_PRELOAD shim（`p3_offline_shim.c`）與模擬板（`emulator.py`）。
  - shim 把板卡的三個埠對應到 127.0.0.1，回包時把來源改寫回 192.168.5.128，並用一份單筆路由表取代 `/proc/net/route`（離線時 enp2s0 是 DOWN）。
  - 往其他非 loopback 位址送的封包一律拒絕。
  - binary 必須偵測到 shim 才肯以離線模式執行。

## 4. 離線驗證（2026-12-02）

`scripts/test-p3-session --root results/p3_session_test_002 --build results/p3_continuous_build_001`：14/14 PASS。

| 情境 | 結果 |
|---|---|
| 33 框持續（跨過 4-bit wrap 兩次） | COMPLETE；TX 34／RX 33；每框 RX raw 都等於自己那框 TX 經 identity 模型的結果；只初始化一次；結束時 RX 已 disable |
| P3 fault bit、少一個 datagram、狀態回覆遺失、少一個 RX 視窗 | 都在故障那一框停止，沒有下一筆 TX，沒有重送 |
| 多出一個假 RX 視窗 | 預設的 rx_flush 會清掉它；關掉 rx_flush 時，後續框的 raw 會錯位，而且看得出來 |
| PER_GRID priming | 5 框，TX 10 次，全數正確 |
| 實體模式遇到 shim 或沒有授權、離線模式沒有 shim | 都在接觸板卡之前停止 |

模擬板的時間（每框約 2.5 ms）只反映 Host 流程，不代表 RF 或實板時序。

build：`results/p3_continuous_build_001`（binary e6845af4…，shim 6ee0c376…）。

## 5. Saved RF replay（U3，2026-12-02）

`scripts/test-p3-replay --root results/p3_replay_test_003 --build results/p3_continuous_build_001`：7/7 PASS。

做法：
- TX 送 11/12 的 measured 波形（frame 101，文字轉二進位，推導過程留在 inputs/DERIVATION.json）。
- 模擬板以 replay 模式，對每次 RX 都回傳 11/12 _004 的 raw（9a68cc4f…）。
- session 照實體路徑存檔，再由既有的 MATLAB decoder 以新來源類型 `P3_CONTINUOUS_SESSION` 解碼。這個類型要求 raw 必須逐一對到 session 某一框 Grid_i.json 的路徑與 SHA。

結果：
- 3 框的 CB／TB CRC 全部通過，TB 都是 2bcfa391…（等於 11/12）。
- frame 101 組出一次 JPEG，c440320f…（等於 11/12）。
- 後兩框因為 frame ID 重複，被 frame assembler 正確歸類為 DUPLICATE_OR_STALE，沒有當成新影格。
- decoder 只初始化一次，沒有使用 reference payload。

這是 Host 資料鏈的驗證，不是新的 RF 實驗。

## 6. 上板工具與 runbook（U4，2026-12-02）

- `scripts/p3-session`：
  - `authorize`：互動式，產生單次使用的授權檔。
  - `run`：實體模式，不使用 shim；enp2s0 未 UP、MTU 不是 9000、UDP 10000–10002 被占用或設了 LD_PRELOAD 時直接拒絕。
  - `decode`：以既有 decoder 解碼，最多 12 框。
  - `metrics`：每框 Host 交易拆解、grid rate、RF duty（airtime 為計算值），加上 fps 與 goodput。
- runbook：[runbooks/p3_p0/RUNBOOK.md](../runbooks/p3_p0/RUNBOOK.md)。分段是 S1 單框 PER_GRID → S2 30 框 → S3 30 框 PER_GRID → S4 300 框（≤120 s）。
- 離線檢查：
  - metrics 可以處理 33 框的模擬板 session（只代表 Host 流程）。
  - 實體 `run` 在 enp2s0 DOWN 時拒絕執行，不建立任何檔案。

## 7. U2 Camera、rolling decoder 與 Dashboard

對應接手指令第 3 項。啟動一次 encoder、decoder 與 session。瀏覽器連到命令顯示的 localhost 位址，使用該次 dashboard/CREDENTIALS.json 的 viewer 與 camera 權限配對，開啟相機。每個經驗證的 JPEG 產生一至多個 TB，Host 編碼產生 TX7.2x grid。每筆完成的 Grid_i 綁定該次 TX job、raw 路徑與 SHA，decoder 完成後發布 credit；Dashboard 取用通過 CRC 的接收影格，並顯示 acquisition mode。可用網頁 STOP 或 Ctrl-C 提前結束。

```bash
/home/lab609/.venv/bin/python3 scripts/p3-session camera --offline-shim \
  --run-dir results/p3_camera_local_001 --build results/p3_continuous_build_001 \
  --run-id P3CAM_LOCAL --frames 2 --grids 4 --max-seconds 120 --idle 45
```

實板入口使用同一個 camera 子命令，改指定該次 `--authorization`。目前 encoder 每次最多 12 TB，跨 TB 的完整 JPEG 須能放入剩餘容量。相機 HTTP 入口綁定 localhost；預期 FPS、實體相機取像、實板包遺失、conducted 及瀏覽器實際呈現時間待現場確認。

[離線基本回歸](../results/p3_camera_test_001/final_result.json) 使用兩張不同的 HTTP JPEG fixture、實際 MATLAB encoder／decoder、P3 shim 與兩個 rolling slots。共 3/3 grid CRC PASS，組回 2/2 影格。Dashboard 最後影格 SHA 與第二張輸入相同。既有 [rolling regression](../results/p3_camera_test_001/basic2.log) 共 15/15 PASS。正式回歸收據 SHA-256 `8392a8156cd497cc3aa4ca2a0d636aa29bfe518c4402eb56145ccd129b4cba26`。
