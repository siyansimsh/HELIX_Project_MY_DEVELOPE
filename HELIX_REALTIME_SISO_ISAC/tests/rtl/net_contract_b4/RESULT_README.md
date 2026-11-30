# 網路控制路徑與 RX soft reset 的 XSim 共驗（2026-12-01）

bitstream B（重建 A，c213540a）的 hwh `gen/design_1_B.hwh`（153c6a0a…）產生接線；
受測 RTL 都是板上原檔（udp_stack_64b_v1_0 mode 2、helix_ethernet_axis_0、helix_network_control_0、
helix_pbm1_dma_0、重建 A 的 helix_hpm1_control_0）。GT PHY 換成 `tb/eth_10g_0_stub.v`，XGMII 由 TB 驅動與解碼。
沒有碰硬體、沒有 RF；XSim 執行前已用 ps 確認他人的 Vivado／xsim（m114064552 的 GUI 1680179 與 xsimk 2422960），未動。

## 結果

| 收據 | 狀態 | 內容 |
|---|---|---|
| `XSIM_RECEIPT_final.json`、`RESULTS_final.tsv` | PASS_NET_CONTRACT_XSIM（77 項 PASS） | 同一份 TB（`tb/tb_net.sv` 51a74d38…）、同一次建置跑 5 個模式 |
| `XSIM_RF_RECEIPT.json`、`RESULTS_RF.tsv` | PASS_RF_SOFT_RESET_XSIM | `tb/tb_rf.sv`，PROFILE 0／1 |
| `XSIM_RECEIPT_{b4,nobind,early}.json` | PASS | 較早的 TB 版本（lwe_reply 尚未過濾 RF 封包），已被 final 取代，保留 |
| `iter1_tb_bug/`、`iter2_pre_rx8/` | — | TB 錯誤與 rx8 第一版（順序錯誤）的存檔，不是設計結果 |

## 各模式

- **b4**：B4 app 的 AXI 寫入順序（udp_ip → NET1 identity → stage 0x40–0x58 → commit → LWE identity → bind）。
  ARP 回覆；readReg（pcap 原封包，dst 10000）到 S2MM；兩筆 4 byte 回覆經 LWE 登記後送出
  （dst MAC 90:e2:ba:ed:09:e8、src 02:00:00:00:00:00、192.168.5.128:10000 → 192.168.5.1:10000、payload LE），
  DONE 0x05 → retire 0x21；全程 udp_causes／ps_causes／pbm_fatal 為 0。
- **nobind**（重現 11/30 B3）：ARP 有回覆、readReg 被丟、NET1 st=0、沒有 cause；
  沒有 bind 就送 MM2S → 不被接受且 udp_causes=0x01000000（foreign_dma）。
- **early**：LMK 後 500 µs 讀 NET1，會停住直到 target_resetn 放開；run_udp 後 1 ms 讀 LWE，
  會停住直到 startup_armed（run_udp 後約 2.62 ms），沒有 ps_causes；頁 0（AXM）沒有回應者時，
  41 µs 後回 SLVERR，並產生 ps_causes 0x800（bridge timeout）。
- **rx8**（kit RX8 的 legacy RF 路徑，從 sid1_udp_aggregate m_axis → udp_stack s00_axis 起算）：
  bind 前的 legacy 命令被丟；bind 後 readReg 被接受（legacy RX 學到 host IP），
  RF 1024 B 與 4×4096 B 都送到 192.168.5.1:10001（UDP 長度、payload、FCS 正確）；
  RF 封包連續送出期間，LWE 回覆仍然正常（6 µs 內送出，DONE）。
- **rx8stall**：在 legacy 收到任何被接受的 UDP 之前送 RF，目的 IP 為 0，stack 會改向 gateway
  192.168.5.255 發 ARP；host 不會回，legacy UDP TX 會被卡住
  （arp.v 預設 retry 1.6 s ×3 加 24 s 逾時，約 29 s）。這段期間 bind 後的 RF 也送不出去，但 PS 回覆不受影響。
- **tb_rf**（EMIO RX soft reset）：2 µs／10 µs 各 3 次加 enable 切換，FCG1、fft_native_lifetime、
  fft_event_write_tag、ssb_pair、rxr_path 在 NET1 未 bind／已 bind 下都沒有 fault 或 cause。

## 沒有模擬的部分（上板才知道）

- RX8 上游：packetizer_sid1 → legacy_s02_adc_cdc → legacy_s02_path → sid1_udp_aggregate。
  只做了靜態檢查：這段沒有接到 NET1 或 FCG1，只受 run_udp_resetn、s02_fabric_ready、RX soft reset 控制。
- AXI DMA 本體、GIC 與 app 的收送；GT／SFP link；PFS1（B4 的 PFS1 預檢讀取不在這份網表）；PS 端的 FPD ATB。
- **link 中斷**：tap armed 之後，只要 phy_rx_rst 出現一次（10G RX watchdog 在 16×125 µs 沒有 sync header
  時會重置 GT RX），就會鎖住 rx_event → raw_fatal，run_udp_resetn 永久拉低，只能重新上電
  （`platform_fault_fence_shared_s02.sv` 第 168–176、79–84 行；`eth_phy_10g_rx_watchdog.v`；`eth_10g_v1_0.v` 第 81、232 行）。

XSim PASS 不等於實板資格。
