# 第三輪 N=2 finite burst：Host wire gate 與 RF 時基缺口

本頁是 2026-11-12 的 Host 準備。沒有觸及板卡或發射。`burst_wire.py::FiniteTransferCollector` 接收一次總長 194,880 B 的 UDP transfer，按 97,440 B 切為 G0、G1；它不把 UDP datagram 尾端當作 grid 尾端。可從專案根目錄重跑：

```bash
python3 -m tools.helix_isac_demo.burst_wire \
  results/operator_campaigns/HELIX_MP4_QPSK_THREE_CHUNK_PSS_LIVE_001/P3MOV_bf67d7cb66a0_A10_R1/decoded_batch \
  0 1 results/isac_burst_wire_host_20261112_004
```

已跑收據：`results/isac_burst_wire_host_20261112_003/RECEIPT.json`。G0/G1 是既有 **兩次獨立 conducted acquisition** 的相異 MP4 TB／raw，僅用來模擬一個 finite transfer。兩個 TX TB SHA 經原 plan 綁定核對、兩個 raw SHA 經實際檔案核對，且各自不同。預期 23 個 8,192-B datagram 加 1 個 6,464-B datagram；zero-based datagram 11 包含 G0 尾 7,328 B 與 G1 頭 864 B。Host 驗證 recovered SHA 與順序，並拒絕中段缺包、尾包缺失、截短、額外 datagram、G0/G1 反序與兩個滿包換序。反序與等長換包靠 **已知舊 raw SHA** 才被識別；收據也明列省去該 SHA 時，反序仍符合 wire 長度。新的 RF raw 事前沒有這個 SHA；單靠長度不能識別等長替換或整個 slot 被另一筆補上。

現成 Host vector 入口為 `lib/streamer.cpp::transmit(vector)`（一次 `triggerTX(total_bytes)`）與 `receive(vector)`（一次 `triggerRX(total_bytes, num_slots)`）。`receive(vector)` 逐 slot 呼叫 `recv_exact_datagrams(..., 97440, MSS)`，不符合 `packet_fragmentation.v::SEND` 依整筆 `transfer_size`／MSS 切包的跨 grid 邊界；N=2 需改成一次收 194,880 B，經 `FiniteTransferCollector` 切割。`transmit(vector)` 同樣未經 P3 N=2 完成資格。P3 `CONTROL_CONTRACT.md` 目前每 frame 12,180 個 64-bit words 完整預載、恰 123,776 RFDC beats 才 output-complete，Host 每 child 只准 priming + measured 兩 frame，拒絕第三 frame。新的 N=2 須先在 XSim／整合測試確認兩個 frame 的 TLAST、preload、release、無 valid 空洞、output-start／output-complete 計數與 fault gate；不能把兩份 grid 只相接後套用單 frame 收據。

**symbol 2 的 RF 間隔目前是 UNKNOWN。** 可用的證據應是同一 RF sample clock epoch 下 G0、G1 各自 symbol 2 FFT 視窗中心的 sample counter，`Δt=(counter_G1-counter_G0)/Fs`；另一條路是已驗證的 burst 起點、每 grid 固定 sample 間距、無空洞／丟 slot，以及 RX FFT 對應關係。現有 P3 output-complete 是完整 frame 到 RFDC AXIS 的事件，不含兩筆 symbol 2 視窗的 sample counter。Host `triggerTX`、UDP 到達與名義 30 kHz SCS／0.5 ms slot 都不能獨自建立這個間隔。

現有 `packet_sync.vhd::slotCounter` 遇 PSS 同步會歸零，但 slot ID／sync epoch 沒送到 raw；`packetizer_top.vhd` 的 timestamp 程式段落已註解。`enableRX(0)` 會脈衝 RX hard reset，`setNCOfreq` 會 `XRFdc_ResetNCOPhase`。故現有跨 child CFR 的相位不可直接比較。N=2 應保持同一次 RX arm、同一 NCO 設定與不重啟的同步 epoch，並保存每 grid 的 sequence、PSS/FFT timing、CFO/CPE 與 overflow/drop 訊號；缺這些 sideband 時，即使兩張 raw 都完整，也不得標記 RF Doppler Hz。

下一個上機門檻是 **先在 Host／XSim 確認 N=2 P3 契約**，再在接線確認後做固定同軸、合規衰減、靜態通道的兩筆 finite burst；保存兩個不同 TB／波形身分與所有 gate 及 sideband。若 N=2 output-complete 無法明確區分兩框，先擴充最小控制／RTL 可觀測性，再送 RF。
