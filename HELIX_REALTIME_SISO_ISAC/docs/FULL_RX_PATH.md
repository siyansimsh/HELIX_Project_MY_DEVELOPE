# 完整 reference RX → RXM1 Ethernet 隔離整合

`rx72_full_path_candidate.sv` 將同一條完整 reference FFT、被動 grid tap、RXR1/RXS1、producer、frame CDC 與共用 UDP/IP/Ethernet engines 串接。`results/full_rx_path_003/FULL_RX_PATH_RECEIPT.json` 為 PASS；刺激全為 synthetic SSR2，Host socket 為 literal localhost。沒有新 RF、CRC evaluation、部署或板卡命令。

```mermaid
flowchart LR
  I[Synthetic SSR2] --> F[Pinned VHDL FFT / vendor FIFOs]
  F --> T[Passive RX72 grid tap]
  T --> R[RXR1 / RXS1 admission]
  R --> P[Two-bank RXM1 producer]
  P --> C[Packet frame CDC]
  C --> E[UDP checksum / UDP / IP / Ethernet]
  E --> H[Saved frames / Host oracle]
  H --> S[Actual localhost receiver]
  E -->|final LAST handshake count| R
```

Reference 97 份與 UDP 20 份 inputs 透過既有 archive helpers pin；81 份 VHDL 的完整 FFT 確實編譯與執行。Vendor FIFO 使用既有 guarded `rx72_vendor_fifos_002` 產物及 39 份 library files／xsim.ini pins，沒有生成新 IP。候選沒有拷貝協定 engines 或 DSP 本文。

## 邊界與設定

RF、UDP、control model clocks 分別為 4.069010416、6.4、10.6 ns。Reference FFT AXI configuration 在此候選直接使用 RF clock，RXR1 control AXI 使用 control clock；不能由此推定實板 clock tree。先寫入及讀回原 AXI registers 的 CP `176|(144<<9)|(14<<18)`、bins `153|(1894<<12)`，再解除 RF reset 並允許 profile。

Tap 依原 reference 的兩路 valid、SC1..870／symbol1..14、marker 與 whole-grid LAST 擷取 I0,I1,Q0,Q1，不向原來源回壓；原 FFT output ready 固定為1。錯誤或無法保存完整 grid 必須 fatal，不能靠停止原來源掩飾。Nonce、binding/reset 與 profile_ok 都是外部 model inputs，沒有 physical map／SDK backend。

`rxm1_eth_egress.sv` 直接 instantiate 已 pin 的 `udp_checksum_gen_64`、`udp_ip_tx_64`、`ip_eth_tx_64`、`eth_axis_tx`。輸出是 **Ethernet AXIS，沒有 FCS／ARP／MAC PHY**。Fixture immutable endpoints 為 MAC `02:00:00:00:00:01`→`02:00:00:00:00:02`、IP `192.0.2.1`→`198.51.100.2`、UDP10001，不能當實體網路設定。

## STOP 必須排空到最後 serializer

Input packet LAST handshake 增加 accepted counter，最終 Ethernet LAST handshake 才增加 completed counter；兩者為 lifetime 64-bit、不 wrap。Idle 同時要求 counters 相等、所有 engines／interstage valids／來源 valid 清空且無 fatal。RXS1 的 egress_completed／idle 現在接到此 wrapper。

8 個窗口都刻意阻擋最後一個 Ethernet LAST。`STOP_BLOCKED_0..7.json` 中 source committed、CDC delivered、egress accepted 已相等，completed 仍少1，bank_valid=0、control_status=16。解除 backpressure 後才能匯出 healthy STOP bank；因此沒有以 CDC delivery 或 Host ACK 代替完成。

RXS1 `RF_QUIET` 只描述 selected capture path。STOP 後未選取的上游 FFT grid 仍可繼續；不能據此認定 ADC／reference 已 quiet。此 fixture 另等未選 grid 完成，再做測試用 quiet RF reset。正常 STOP→PREPARE 可沿用同一 epoch，不需要 RF reset。

## 實際保存的分母

| 項目 | 結果 |
|---|---|
| Source cadence phases／窗口 | 8／8 |
| Ordered synthetic SSR2 inputs | 368640 beats，與既存 reference input 次序及值一致 |
| Reference tap grids | 24，292320 words |
| Selected grids | 23，280140 words；phase0 第3 grid 明確未 admission，不算 UDP loss |
| Final Ethernet frames | 276，79566 stalled cycles |
| Final 四個 packet counters | source／CDC／accepted／completed 全為276 |
| Bindings | epoch `[1,1,2,3,4,5,6,7]`；first sequence `[1,3,1,1,1,1,1,1]` |
| Host localhost owners | 8，反序 datagrams 重組23個完整97440-byte raw，皆與同次 tap SHA 一致 |

`CROSS_LANGUAGE.json` 驗證每份 frame 的 MAC／IPv4／UDP shape、length、checksum，payload 逐 byte 等於同次 CDC trace；Host assembler 與真正 UDP receiver 分別核對同次 tap raw。每個 owner 的 raw／receipt 先 fsync，再發布 matching ACK barrier。所有窗口 first_error／unobserved_tail 為空。

24 份本次 FFT raw 也觀察到與歷史 `rx72_boundary_004` 對應 raw bytes 相同；這是額外 saved-data 比較。完整控制／idle／reset 排程並非歷史方法的逐 cycle 重播，不能升為一般數值等價或 RF continuity／延遲證明。Localhost relay 亦不保留 RTL arrival spacing。

## Fault 接口

RXS1/RXR1 新增 UDP-domain `udp_path_faults` input。RXS1 word27 保留低位 destination CDC faults；本 full wrapper 將 Ethernet faults 放在高16位。Word27 任意非零仍由既有 Host `Status.healthy()` 拒絕，magic／version 沒有改變。其他 component fixtures 明確 tie0。

Ethernet fault bits 為 RESET1、KEEP2、USER4、EARLY8、ORDER16、EXHAUST32、OUTPUT64。UDP runtime reset 以 async preset 保留整個短 pulse，fatal_level 及 counters 不自動清除；source RF domain 只同步 registered fatal level，局部 fault vector 留在 UDP bank。需要實際 clock/reset／pulse width／placement qualification，理想模擬不足以授予。

`full_rx_faults_001/FULL_RX_FAULT_RECEIPT.json` 為3個情境 PASS。實際完整 FFT 路徑 capture 到1000 words 後改 profile，tap faults17、session faults8，tap complete0；另一 fresh instance 在 PREPARE 後注入兩個 UDP clock edges 之間的0.3ns reset，egress fault1、word27 同時保留 destination CDC reset4及 Ethernet reset `0x10000`，之後 START selected words0。兩者 running0、committed0、wire packets0，Host 都以 `RX_STATUS_FAULT` 拒絕 bank。另以 constructed MAX64 counter seed 的單8-byte packet 驗證飽和／EXHAUST32／idle0；此 packet 不是完整 RXM1 grid，不計成來源成果。

## 操作與證據保存

在 repository root 執行，root 必須全新且不得有未確認 owned actors：

```bash
HELIX_REALTIME_SISO_ISAC/scripts/test-full-rx-path --root HELIX_REALTIME_SISO_ISAC/results/<fresh-normal-root>
HELIX_REALTIME_SISO_ISAC/scripts/test-full-rx-faults --root HELIX_REALTIME_SISO_ISAC/results/<fresh-fault-root>
```

兩入口保存完整 source archive、compile inputs、工具／kernel 前後 SHA、PID namespace／start ticks／terminal witnesses。已完成 root 不重跑。001／002 的 SV compile failure 原位保存，各僅2個工具子程序且沒有功能 oracle；003 為修正 declaration 問題後的新 root。

本文件 normal003 所執行的舊 runner 只將工具children納入registry；當時archive preflight的parent未登記。後續[RUNNER_LIFECYCLE](RUNNER_LIFECYCLE.md)已為兩個full入口與RXR1入口加入owned preflight worker、matching wait／completion、persistent pause gate及explicit Host resume；本輪以Host lifecycle驗證，沒有重跑normal003或將舊runner追溯升為新版。直接呼叫者的tool handle仍須確認terminal。

以上未完成 physical ADC／RFDC top、SDK／base address、共用 traffic routing、實體 endpoint／MTU、MAC FCS／ARP／PHY、完整 CDC／routed timing、RF sample tick／phase lineage／TX association，以及 Camera RF／fan RD 驗收。Metadata flags／tick／phase 欄位保持0（UNKNOWN），原 native binary／12TB／25ms gate 不變。

後續[完整OOC與scoped CDC](FULL_RX_SYNTHESIS.md)已用同一pinned FFT／candidate／engines取得無黑盒mapped DCP及有timing witness的full-top約束review；沒有重新執行本文件normal003的FFT模擬或RF claims。實際clock／FFT配置AXI跨域／SDK／routed timing仍待整合。
