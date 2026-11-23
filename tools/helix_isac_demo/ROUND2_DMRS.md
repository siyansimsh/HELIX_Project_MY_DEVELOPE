# 第二輪：DMRS 時序能力與短 burst 準備

範圍：2026-11-12 工作樹及既有 exact 4.900 GHz、BW_LOW、30 kHz、`n_re=145`、QPSK 490/1024、TX7.2x／RX7.2x／Host 收據。本輪沒有板卡命令或 RF 發射。下述兩筆 grid 的 Host 練習是**把兩份既存 capture 合成串接**，不是連續 RF burst。

## 已有的取樣位置

`matlab/helix_isac_extract_dmrs.m::helix_isac_extract_dmrs` 由已保存的 97,440-byte raw RX7.2x grid 還原 `1740 × 14` 複數矩陣，以 `nrPDSCHDMRSIndices`／`nrPDSCHDMRS` 取得 symbol 2（zero-based）的 580 個 pilot，計算 `pilotCfr = pilotRx ./ pilotReference`。輸出包含 raw SHA、acquisition ID、pilot 索引及複數 CFR，沒有執行 payload 解碼，因此不依賴 TB CRC。`tools/helix_isac_demo/export_dmrs.py::export` 會把實際 capture manifest、缺 grid、Host `triggerTX` command time 綁定在 `BINDING.json`，明示後者不是 RF pilot 時刻。這些 pilot 同屬一個 OFDM symbol；目前只有一筆 CFR 的頻率維度，不能把 580 個子載波當成 580 個時間樣本。

## 一次 trigger 與多筆 grid 的邊界

`lib/streamer.cpp::transmit(vector)`（161–171）能用一次 `triggerTX(total_bytes)` 送多個 slot 的 byte vector；`receive(vector)`（265–304）也能一次 `triggerRX(total_bytes, num_slots)`。所以 Host API 有**有限長 burst 的入口**，但這不是現行 P3 的已驗證發射程序。P3 的 `CONTROL_CONTRACT.md`（44、50、54–66）只封存固定長度的一筆 priming 加一筆 measured frame；其 output-complete 檢查恰為 123,776 RFDC beats，Host 計數規則拒絕第三個 frame。一次 N=2 measured trigger 會是新的 transfer 長度／完成契約，不能宣稱沿用單 frame 的 P3 output-complete。現行 MP4 coordinator `fast_coordinator.py::attempt` 每 chunk 啟動一個 child `subprocess.run`，收完 47 個 chunk 才進 `aggregate_decode`。重新觸發是目前 coordinator／P3 合格契約的選擇；現有資料尚不能證明 FPGA 不能連續送收，也不能聲稱 vector 路徑已符合 P3 FIFO／完成條件。

RX UDP 的 byte 邊界另有一個實際障礙：`fpga/IP_REPO/stream_manager_1_0/hdl/packet_fragmentation.v`（95–143）依 `transfer_size`／MSS 送出，沒有在 97,440-byte grid 邊界重開 UDP datagram。兩筆 grid 合計 194,880 B，以 8,192-B MSS 應是 23 個滿包與 1 個 6,464-B 尾包；第一個 grid 邊界在第 12 個 datagram 內。現有 `streamer::receive(vector)` 卻逐 slot 呼叫 `recv_exact_datagrams(..., 97440, receive_mss())`，不能直接假設每 slot 有自己的 11 個滿包與一個尾包。新 `burst_wire.py::split_finite_transfer` 先收完整 finite transfer 再依 97,440 B 切割，並對缺 datagram fail closed；`results/isac_burst_wire_host_20261112_001/RECEIPT.json` 證明兩份既存 raw grid 的 bytes／SHA 可如此重建。這個練習無法識別等長替換、整個 slot 遺失或 RF 時序。

## 時間與相位目前缺甚麼

`packet_sync.vhd`（111、170–204）的 `slotCounter` 是 PSS 後的內部計數，遇到同步會歸零，沒有進 raw grid／UDP 的 slot ID。`packetizer_top.vhd`（535–552）的 timestamp 計數段落被註解。RX buffer 可讓上游 `tready` 恆為 1（`rx_controlled_buffer_v1_0.v` 123–125），目前 Host 封包長度不能證明沒有內部丟 slot。若只靠 Host `triggerTX` 或 UDP 到達時間，得到的是控制／傳輸延遲，**不能**作 Doppler 的取樣間隔。30 kHz SCS 的名義 slot 時長 0.5 ms 也不能自動指定給分開 trigger 的 capture。

跨現行 P3 chunk 的 raw CFR 相位不可直接比較：每 child 重新設定，`arm_baremetal_app/rx_driver.c::enableRX(0)`（12–20）脈衝 RX hard reset；`rfdc_driver.c::setNCOfreq`（41–67）呼叫 `XRFdc_ResetNCOPhase`；每次 PSS 重新同步可能改變 FFT 視窗。即使新的 finite burst 不在 grid 間重設 NCO，仍須以固定 conducted 通道檢查每筆同步、CFO／CPE 與 pilot 相位；目前沒有可追溯的共同 RF sample counter、接收 slot 序號或已驗證的固定 pilot 間隔。沒有這些量，就不輸出「實測 Doppler Hz」。

## 下一次最小靜態 conducted 短 burst

1. 上機前先整合兩個相異 P0 payload 的 Host whole-transfer 收包／97,440-B 切割；目前的 `burst_wire.py` 只完成離線 byte 練習。再以 XSim／OOC 與整合觀測驗證**整個 N=2 burst** 的完整 preload、兩個 grid 邊界、無 starvation、連續輸出、適當的 output-complete 與 fault 停止。這需要明定新的雙 grid transfer 長度／P3 完成契約，必要時修改 RTL 與 Host gate；不得把單 frame 的 123,776-beat output-complete 套到 N=2。保留 11/11 單 frame 路徑作回歸。若雙 grid 契約未通過，先停在 Host／模擬階段，不送 RF。
2. 上述新契約合格且接線確認後，固定短同軸與合規衰減器、TX/RX 不移動，使用 exact 4.900 GHz BW_LOW、同一個設定 epoch 和一筆 `N=2` finite measured burst；不要在兩筆中間 disable RX、重設 NCO 或重新 configure。保存 BOOT／波形／P0 payload SHA、trigger／新 burst 契約的 raw status（commit、release、output-start、output-complete、fault）、每個 UDP datagram 的順序／長度／缺口、兩份 raw SHA、PSS／sync epoch 與兩份 580-pilot 複數 CFR。
3. 兩筆靜態 CFR 只能檢查時基、身分與相位穩定性，至多得到有 `2π` 相位折返歧義的差值，**不能**據此估計完整 Doppler 頻譜。須保存**同一 RF sample clock**下兩個 symbol 2 FFT 視窗的 sample start/center（或經驗證的 burst 起點與固定 grid 間距）、可識別的 slot 序號與 dropped-slot 訊號。先查既有 observer 可否讀到；若無，最小 RTL 缺口是把 `frame_seq`、pilot sample counter、sync/reset epoch、overflow/drop 狀態送到可綁定 raw grid 的 sideband。其後取得多筆連續 CFR、實測慢時間間距、相位參考及 CFO／CPE 控制並處理缺口，才可估計物理 Doppler Hz。靜態通道若有不連續的任意相位跳變，先處理同步／CFO／CPE，不能把跳變畫成風扇 Doppler。

這是上機**方案**，不是已執行的 RF 命令。現行封存的 47-chunk MP4 package／runner 有固定 chunk plan，不能拿它直接宣稱單張 JPEG 或兩筆連續 burst 已具備 live 入口；應另做新 session 的封存輸入與身分／fault gate。
