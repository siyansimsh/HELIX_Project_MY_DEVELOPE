# Native persistent session：來源與副作用核對

## 本輪來源與現場資格的邊界

`results/NATIVE_SIDE_EFFECT_AUDIT_001.json` 保存本輪讀取的 library、header、firmware source、封存 runner／adapter 及 `_004` engine manifest 的 descriptor。以下韌體結論是 repository source 觀察，不能單憑檔名或 Git HEAD 認定為當前板卡執行映像。沒有讀板卡、重新初始化、reset、TX/RX、BOOT／SD／JTAG 操作。

| 實際路徑／符號 | 觀察與 persistent session 的影響 |
|---|---|
| `lib/helix.cpp::helix` | 建立三個 UDP sockets、command manager、streamer、radio control，constructor 立即呼叫 initPlatform；最多 5 次嘗試、每次間隔 100 ms |
| `include/helix.h::helix` | 使用 owning raw pointers，沒有宣告釋放它們的 destructor；舊 child process 結束會由 OS 關閉 FD，不能將這點直接當成長駐 owner 的資源契約 |
| `arm_baremetal_app/cmd_parser.c::initPlatform` | source 中脈衝 TX／RX reset；版本字串不是 BOOT identity |
| `arm_baremetal_app/rx_driver.c::enableRX` | source 中 `false` 會脈衝 RX reset；不能在每個 grid 間不加分析地重用 cleanup |
| `lib/radio_control.cpp::configure_radio` | disable RX、更新 profile、配置 TX/RX blocks、dynamic buffer；current source 的 SSB sync 預設 10447，與封存 runtime 10392 overlay 不同 |
| sealed `ApplicationHardware::preflight` | 還包含 NIC route/MTU、stale prebind、configure/SSB/readback、E1 first-read baseline，不能只保留 configure_radio 就宣稱完整硬體入口 |
| `p3_application_adapter.hpp` | P3 profile、disarm/arm、counter、deadline、completion、fault 與 first-error gate；本候選沿用 pinned guard 生成器，未修改原檔 |

`_004` manifest 的 streaming readback 為 RX MSS `0x400` words、IFG `0x66` words、radio TX MSS `0xffffffff`、TX IFG `0`。新 loopback 候選用 `(2^35-1), 0, 8192, 819` 的 byte-valued API 輸入並核對相同暫存器值，另明確寫／讀 SSB sync 10392。12,180 是 grid words，不是該 API 的 byte-valued radio MSS。

## 現在已實作的 owner

`src/helix_isac/capture/native/session_main.cpp` 以 value-owned `Bundle` 持有現有 `udp_transport → cmd_manager → streamer → radio_control`。一次 session 只建立一組三個 sockets、一次 initPlatform、一次 configure／SSB load、兩個 NCO commands；以一次 RX-disabled priming 後接 1..14 個 measured jobs。14 上限來自 priming＋measured 不跨越 4-bit P3 counter 的 15。

`native_build.py` 把本輪已 pin 的共同 sources 複製到本機 build root，除測試 endpoint overload 外逐 byte 不變；編譯／link 的完整輸入、candidate guard、main、命令與 binary SHA 在 BUILD_RECEIPT。共同 `include/`、`lib/` 沒有 source 修改，沒有把 build copies 提交 Git。

可執行模式只有 `--loopback-session CONFIG`，config 必須是 `SYNTHETIC_UDP_LOOPBACK_ONLY` 及字面值 `127.0.0.1`，且 Bundle 仍硬編碼使用 loopback。任意 physical endpoint、static measured清單的錯誤source SHA在sockets／commands前拒絕。runtime波形要到啟動後才有，另在逐筆admission驗證，錯誤時不送measured TX；此前可能已有priming。**沒有實板 CLI**，本地 session lease 也不替代正式 Board Lease。

## Completion／保存／停止

P3 counter 與控制回覆判定保留 25 ms deadline。原生首版在每個 status callback 做 fsync，真實 Host 檔案系統延遲會觸發 `P3_LATE_CONTROL_REPLY_STOP_CAMPAIGN`。本候選改為 callback 先記錄有 Host 時戳的原始 status，透過 guard 的 flush callback 在判定後、返回呼叫者之前原子保存整批；before-TX 的 status 也在實際 trigger 前保存。落盤失敗會停止後續 TX。這是明確記錄的候選 callback 政策變更，並非宣稱與封存執行時序相同。

每張仍使用既有 single-grid `streamer::transmit`／`receive`，未把現有 `receive(vector)` 的 UDP/grid 邊界問題掩蓋掉。收到完整 raw 後仍需 P3 output-complete；complete transport＋P3 fault 只保存診斷 raw，不增加 completed grid。no-data、partial、完整 grid／CRC 尚未評估分開標示。共同 streamer 會丟棄不完整 slot 的 data vector，本候選保留 transport 長度／datagram 診斷，沒有宣稱保存 partial raw。

完成後或故障時，保留第一個錯誤，只做一次 RX cleanup 並釋放 value-owned sockets，不 reset／retry／發下一框。STOP_REQUEST、signal、Host session deadline 在每框及實際 TX API 前檢查；當前 blocking receive 有有限 timeout。這是 Host cooperative deadline，不是 FPGA hard real-time deadline或類比 RF 靜音證明。

## 真實 UDP 測試覆蓋

`test-native-session` 使用真正 Host UDP sockets、原 HELIX transport/command/stream code，另一端是明示 synthetic protocol peer。peer 的 counter 與 TX→RX `/16` rounding 只是 digital identity model，不含 FIFO、OFDM sync、RFDC、時序／CDC 或 RF。

control 與 data socket 間沒有封包順序保證。測試 peer 必須把 triggerRX 綁到該次 TX reservation，等該 grid 的完整 data bytes，再交付它的 synthetic RX。不能拿最近已完成的前一框充數。每個成功 raw 皆與該次已知 TX waveform 的 digital model 逐 byte 相同。

最終 10 個情境：正常兩張、timeout_no_data、timeout_partial、P3 starvation、遺失 control reply、第一張後停止、session 前停止、priming 後停止、拒絕 physical endpoint、拒絕錯誤 source SHA。全部通過；不因此取得 live RF、CRC、phase 或 sensing 資格。

## 跨 Codex 環境的程序恢復

已實測 restricted executor 與 native Host 使用不同 PID namespace。看不到 Host PID 不等於程序已退出。新的 process identity 加入 namespace；foreign／legacy namespace 沒有終止見證時，`resume-check` 必須 REVIEW_REQUIRED。

native／MATLAB wrapper 在 wait/poll 已返回後，保存並 pin `PROCESS_TERMINAL.json`；web stop 則需在 origin namespace 確認原 PID 消失或已被重用。其他 namespace 可以讀取相符的 terminal witness，不能自行以本地 `/proc` 缺少 PID 宣稱停止。本輪 28 筆舊 owned registry 已在 Host context 逐筆唯讀 audit，沒有仍活著或未知的程序；見 `PROCESS_NAMESPACE_AUDIT_001.json`。

後續 `runtime_native_build_001` 新增 `DYNAMIC_TX_JOBS_V1`，一次init／priming後等待執行期間的TX job，config／ordinal／transaction chain／waveform SHA均需通過才送measured TX；明確END允許容量未滿收尾。原10/10與新9/9邊界通過，多TB runtime9 CRC／3 onload另有端到端證據，見 [RUNTIME_CAMERA_TX.md](RUNTIME_CAMERA_TX.md)。這組新binary不追溯升級舊測試；physical、BOOT、RFDC／FIFO／phase資格仍UNKNOWN。
