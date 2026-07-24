# RX7.2x Host Streamer / Boundary Audit

日期：2026-07-24
狀態：host-side inspection complete；未控制 RFSoC、未執行 TX、未修改
RTL／Vivado／bare-metal firmware／BOOT.BIN

## 1. 結論

本次 audit 沒有發現 C++ `std::vector` reuse、host CPU cache 或 PS DDR DMA
直接造成 RX7.2x raw-grid 尾端損壞的證據。RX7.2x data plane 並不經過
PS DDR DMA；它由 PL AXI-Stream 經 FIFO、stream manager 與 10GbE UDP
直接送到 host。

但是目前 transport correctness 的定義有明確盲點：

1. Host 只確認每次 `recv()` 累積到 97,440 bytes，沒有驗證 12 個 UDP
   datagrams 的數量、長度、次序或 slot identity。
2. Stream manager 只依 64-bit beat count 輸出一個 slot，不檢查上游
   `TLAST` 是否正好落在第 12,180 beat。
3. RX controlled buffer 可在壓力下接受但丟棄上游 slot，沒有 host 可見的
   overflow、partial-slot 或 boundary error counter。
4. Timeout 發生在 partial receive 後，host 會丟掉 partial byte count，
   但不清除／重新同步 data socket；晚到 datagram 可能污染下一次 receive。

因此目前的 `97,440/97,440` 與 `transport complete` 只能證明 host 最後
湊滿指定 byte 數，不能單獨證明 raw file 恰好由同一個完整 FPGA slot 的
12 個合法 UDP fragments 組成。

既有 P02/P07 異常是在 OFDM symbol 10、12、13 或 14 附近開始，並不對齊
8,192-byte UDP fragment boundary。這使「單純 host UDP fragment boundary
錯位」不是目前最高機率根因；較值得優先懷疑的是 UDP 之前的 RX-grid
slot/TLAST/lane alignment 或 partial-slot 生成。但因現有 capture 完全沒有
datagram telemetry，尚不能排除 transport-side malformed fragment、socket
queue drop 或 stale datagram。

## 2. 實際 RX7.2x data path

```text
RX DSP / OFDM-demod two lanes
  -> AXIS interconnect
  -> AXIS combiner (64-bit)
  -> rx_controlled_buffer (2 x 32,768-word AXIS FIFO)
  -> stream_manager clock-crossing FIFO
  -> packet_fragmentation
  -> PL UDP/10GbE stack, UDP port 10001
  -> Linux UDP socket
  -> streamer::receive()
  -> slot_str::data
  -> raw/Packet_N.bin
```

Control path 是另一條路：

```text
host UDP port 10000
  -> PL UDP stack
  -> eth_dma_internal S2MM
  -> PS DDR command buffer
  -> bare-metal cmd parser
  -> triggerRX / register writes
```

所以 `eth_dma_internal` 的 cache maintenance 會影響 command/control，但
不搬運 RX7.2x 的 97,440-byte frequency grid。

主要依據：

- `fpga/HELIX.tcl:3035-3046`：RX grid 經 controlled buffer、stream
  manager 與 PL UDP stack；port-10000 command traffic 才導向
  `eth_dma_internal`。
- `arm_baremetal_app/rx_driver.c:138-168`：`triggerRX` 只設定 packetizer、
  transfer size 與 stream-manager trigger。
- `lib/streamer.cpp:136-167`：host data socket 直接填入
  `slot_str::data`。

## 3. 97,440-byte slot contract

RX7.2x 的 host contract 計算正確：

```text
n_re=145
active subcarriers = 145 x 12 = 1,740
symbols per slot = 14
complex int16 = I int16 + Q int16 = 4 bytes
slot bytes = 1,740 x 14 x 4 = 97,440
64-bit AXIS beats = 97,440 / 8 = 12,180
```

相關程式：

- `lib/radio_control.cpp:326-334` 依
  `num_sc * num_OFDM_syms * 2 * 2` 計算 RX7.2x bytes。
- `experiments/experiment_runner.cpp:1723-1734` 將該值與 campaign 的
  `--expected-rx-bytes 97440` 比對。
- 兩次 P02 full run 的 40 個 raw files 均實際為 97,440 bytes。

在 `udp_rx_mss=8192` 時，預期每個 slot 是：

```text
11 x 8,192-byte datagrams
 1 x 7,328-byte final datagram
total = 97,440 bytes
```

8,192 bytes 與 7,328 bytes 均為 8-byte aligned，故這個 profile 不需要
partial `TKEEP` 才能表示尾包。

## 4. Host streamer 與 UDP receive audit

### 4.1 Buffer ownership / reuse

判定：PASS。

- `streamer::receive()` 每次先用 `assign(num_bytes, 0)` 建立完整、清零的
  destination vector。
- 成功後 runner 在同一 thread 中先寫出 raw file，再重設 vector。
- 現行 measured loop 沒有另一條 RX thread，也沒有 concurrent access、
  dangling pointer 或 asynchronous write-after-save。

所以 host vector lifecycle 不支持「舊 packet tail 因 C++ buffer reuse
殘留」這個假說。

### 4.2 UDP datagram assembly

判定：FAIL（validation/observability gap）。

`udp_socket::recv()` 在 `lib/udp_transport.cpp:83-105` 反覆呼叫：

```cpp
recvfrom(socket_, ptr + totalReceived, num_bytes - totalReceived, ...)
```

直到累積 byte count 等於要求值。這對 UDP 有下列問題：

- datagram boundary 在回傳後立即遺失；
- 沒有記錄每個 datagram length；
- 沒有 fragment index、slot ID 或 sequence number；
- 沒有驗證 expected `11 x 8192 + 7328` shape；
- 沒有 `recvmsg(MSG_TRUNC)`，因此 oversized datagram 被較小的 remaining
  buffer 截斷時，無法得知 wire length；
- 沒有讀取 `SO_RXQ_OVFL` ancillary counter；
- socket 沒有自行設定或記錄 `SO_RCVBUF`，完全依賴 host 當時的 sysctl。

Source IP 與 source port 有驗證，這一項是正確的。

### 4.3 Partial receive / timeout recovery

判定：FAIL。

Socket timeout 是 200 ms。若 timeout 發生在已收到部分 fragments 之後：

- `udp_socket::recv()` 直接回傳 `-1`，不回報 partial byte count；
- streamer 清除 slot vector；
- runner 預設可進入下一個 packet；
- socket queue 沒有 drain、epoch change 或重新建立；
- 晚到的舊 fragment 可能成為下一次 `recv()` 的第一個 datagram。

本次 P02 兩個 full runs 的 manifest 都是 `receive_failures=0`，所以這個
路徑不是三個已保存異常 packet 的直接證據；它仍是 campaign 必須修正的
跨-packet desynchronization 風險。

### 4.4 Trigger order

Measured loop 的順序是：

```text
transmit waveform
-> triggerRX command
-> blocking receive
-> save raw packet
-> 100 us inter-packet delay
```

RX radio 在 measured loop 前已持續 enable；`rx_controlled_buffer` 可先收
RX output，故「triggerRX command 在 TX 後」不等於 ADC/RX chain 才在 TX
後啟動。它實際上是命令 stream manager 將已排隊或即將到達的 slot 送往
UDP。

另外，`warmup_packets=1` 發生在 `enable_rx_radio(true)` 之前。這是 TX
priming，不是 RX streamer/FIFO warm-up，文件與分析時不可把它當成 RX
capture priming。

## 5. PL buffer、partial fill 與 slot framing

### 5.1 RX controlled buffer

`rx_controlled_buffer` 使用兩個 32,768 x 64-bit AXIS FIFO，總容量
65,536 beats。RX7.2x 設定時：

```text
programmed threshold = 65,536 - 12,180 = 53,356 beats
```

目的是在開始接收一個 slot 時保留至少一個完整 slot 的 headroom。

風險如下：

- `s00_axis_tready` 被固定為 1；
- 真正寫入由內部 `wr_en` 控制；
- buffer full 時，上游仍看到 ready，但資料會被刻意丟棄；
- 停止／恢復只在上游 `TLAST` 時切換；
- 沒有 overflow、dropped-slot、short-slot、lane mismatch 或 FIFO
  backpressure counter 可由 host 讀取。

只要上游 `TLAST` 完全可靠，這個設計意圖是整-slot drop；若 `TLAST`、
lane alignment、threshold latency 或 FIFO readiness 有異常，host 無法
辨識 partial slot。

### 5.2 Stream manager framing

判定：FAIL（slot semantic validation）。

`packet_fragmentation.v` 的輸入雖然帶有 `s_axis_tlast`，實際 SEND state
完全不使用它。輸出結束只由：

- `transfer_size_count == 12,180 beats`
- `mss_count == 1,024 beats`

決定。

因此：

- 上游 `TLAST` 提早：stream manager 仍會繼續讀，可能跨到下一個
  upstream slot 才湊滿 12,180 beats；
- 上游 `TLAST` 延後：stream manager 會在固定 byte count 截斷；
- host 最後仍可能看到合法的 97,440 bytes 與 12 個合法長度 datagrams。

這是目前最重要的 framing blind spot。它尚未證明現有異常一定由此造成，
但它解釋了為何 byte count 完整不能排除 partial/cross-slot assembly。

### 5.3 Bare-metal DMA/cache

判定：RX grid data plane 不適用；control plane 有 audit warning。

`arm_baremetal_app/udp_dma_driver.c:159-193` 的 command RX DMA 在
device-to-memory transfer 前呼叫 `Xil_DCacheFlushRange()`，完成後沒有
明確的 `Xil_DCacheInvalidateRange()`。Repository 內也沒有證據顯示整體
D-cache 被關閉。

這應在未來 firmware 維護時確認 BSP 對 `Xil_DCacheFlushRange()` 的精確
語意，或在 DMA 完成後明確 invalidate。但目前：

- 這個 DMA 只搬 port-10000 command buffer，不搬 97,440-byte raw grid；
- `triggerRX` ACK、profile configuration 與 40/40 transport 均正常；
- cache 問題若只影響 command arguments，較難形成單一 packet 的
  symbol-14-only raw collapse。

所以它不是目前 raw-tail 根因的優先候選，也不建議為此先重建 firmware
或 BOOT.BIN。

## 6. 與 P02/P07 transient 的對照

每個 OFDM symbol 是：

```text
1,740 complex samples x 4 bytes = 6,960 bytes
```

已觀察的 coarse symbol onset 與 UDP fragment 的關係如下：

| First affected symbol | Slot byte offset | UDP datagram (one-based) | Offset inside datagram |
|---:|---:|---:|---:|
| 10 | 62,640 | 8 | 5,296 |
| 12 | 76,560 | 10 | 2,832 |
| 13 | 83,520 | 11 | 1,600 |
| 14 | 90,480 | 12 | 368 |

沒有一個 onset 對齊 8,192-byte boundary。尤其 P07 packets 2–4 都從
symbol 10 附近開始 collapse，若是固定 UDP MSS slicing bug，較合理的
斷點會落在 byte 65,536，也就是 symbol 10 中間，而不是 symbol 10 起點。

目前證據排序：

| Candidate | 判定 | 理由 |
|---|---|---|
| Host vector reuse / host CPU cache | 低 | synchronous ownership、每包重建 vector；data plane 不經 PS DMA |
| Bare-metal command DMA cache | 低 | 不搬 raw grid，且 ACK/config/transport 正常 |
| 單純固定 8,192-byte UDP slicing bug | 低至中 | 異常 onset 不對齊 MSS boundary；但無 datagram telemetry，不能排除偶發 malformed datagram |
| Linux socket queue drop / stale datagram | 中、未證實 | receiver 沒有 overflow/fragment log；但既有異常 runs 無 receive timeout |
| Controlled-buffer partial fill / slot boundary | 中至高 | upstream drop 無 counter，stream manager 忽略 input `TLAST` |
| RX7.2x upstream grid/TLAST/two-lane alignment | 中至高 | 異常最早已在 raw grid，且常沿 OFDM symbol boundary 出現 |

這是根因候選排序，不是永久定案。

## 7. Audit checklist

| Item | Status |
|---|---|
| RX7.2x 97,440-byte arithmetic | PASS |
| Raw file exact size | PASS：P02 40/40 |
| C++ buffer ownership/lifetime | PASS |
| Source IP/port validation | PASS |
| Per-datagram count/length validation | HOST-ONLY PASS；hardware capture 尚待 |
| UDP fragment sequence / slot identity | NOT AVAILABLE |
| `MSG_TRUNC` detection | HOST-ONLY PASS |
| Socket overflow telemetry | IMPLEMENTED：`SO_RXQ_OVFL`；hardware capture 尚待 |
| Partial-timeout resynchronization | HOST-ONLY PASS：fail closed，不再拼下一包 |
| Stream-manager input `TLAST` validation | FAIL |
| Controlled-buffer overflow/drop counters | NOT AVAILABLE |
| Host network snapshot in current campaign manifest | IMPLEMENTED：`enp2s0` before/after counters |
| PS DMA/cache involvement in raw-grid data plane | NOT APPLICABLE |
| Bare-metal command DMA post-receive cache audit | WARNING |

目前 host 的 `enp2s0` 可由 sysfs 讀到 MTU 9000、10,000 Mb/s、full
duplex；當下 interface counters 為 `rx_dropped=0`、`rx_errors=0`、
`rx_missed_errors=0`。這些是 audit 當下狀態，不是 P02/P07 capture
期間的 before/after snapshot，不能回溯證明當時沒有 socket drop。

## 8. 下一步

### Step 1：先做 host-only transport instrumentation

在不改 RTL、firmware 或 BOOT.BIN 的前提下，最小修改應是：

1. `udp_transport` 改為逐 datagram 收進固定 MSS staging buffer，使用
   `recvmsg()` 檢查 truncation、source、actual datagram length 與
   `SO_RXQ_OVFL`。
2. RX7.2x 每 slot 強制驗證 expected shape：
   `11 x 8192 + 1 x 7328`。
3. 一旦 partial timeout 或 shape mismatch，將 data stream 標為
   desynchronized 並中止該 run；不要默默進入下一個 packet。
4. 每個 raw packet 旁新增不可覆寫的 transport diagnostic JSON/CSV：
   fragment lengths、cumulative offsets、monotonic timestamps、socket
   buffer readback、overflow counter與source endpoint。
5. Manifest 加入 MTU、`SO_RCVBUF`、interface counters before/after 與
   exact streamer contract。
6. 新增 localhost host-only tests，至少覆蓋：
   correct 12 fragments、short middle fragment、early final fragment、
   oversized final fragment、partial timeout、late stale fragment與
   unexpected source。

完成 build、unit tests 與 dry-run 後再碰硬體。

### Step 2：只做一個小型 P02 boundary diagnostic

Step 1 通過且經 operator 授權後，下一個 hardware action 應是：

```text
P02 16QAM / 490/1024
TX7.2x / RX7.2x
n_re=145
BW_MODE_HIGH
2.4 GHz conducted
20 dB inline attenuator
5 measured packets
同時保存 per-datagram telemetry 與 port-10001 pcap
```

這不是 P02 replicate 3，也不是 20-packet full run；用途只有定位
transport/slot boundary。

判讀：

- 若 raw 異常 packet 同時有 fragment length/count、truncation、
  overflow 或 timestamp gap 異常：先修 host/UDP transport，再恢復
  campaign。
- 若 raw 異常但 12-fragment shape、pcap、socket counters 全部乾淨：
  host streamer、NIC 與 UDP assembly 可大幅降權，下一步轉向
  RX7.2x AXIS combiner、upstream `TLAST` 與 controlled-buffer boundary；
  到那一步才規劃 ILA/RTL observability，且仍需另行批准。
- 若 5/5 都正常：只能證明該次 transport trace 正常；再做第二個
  5-packet diagnostic，而不是直接宣告 root cause 消失或進 P03 full。

目前不建議直接執行 P03 full、P02 full replicate 3，或以重跑取得偶然
20/20。

## 9. Host-only instrumentation completion（2026-07-24）

本節記錄 Step 1 的實作與停止點；本輪沒有 RFSoC connection 或 TX。

### 9.1 Receiver contract

- `udp_socket` data receive 改用 `recvmsg(MSG_TRUNC)`，每個 datagram 先
  收入 MSS-sized staging buffer，通過 source、wire length、truncation
  與 `SO_RXQ_OVFL` 驗證後才 copy。
- RX7.2x / 97,440-byte / MSS 8,192 的 dry-run contract 是精確
  12 datagrams：`[8192 × 11, 7328]`。
- zero-datagram timeout 可重試；一旦已收到至少一個 fragment 後 timeout，
  或遇到 wrong source、wrong length、truncation、queue overflow，就將
  socket 標為 desynchronized。Runner 保存當包 transport JSON 後立即
  中止 run，不會進入下一個 packet。
- 每個 measured packet 預定寫入
  `transport/Packet_<index>_transport.json`，包含 zero/one-based packet
  identity、expected/observed fragment lengths、wire/copy bytes、
  cumulative offsets、monotonic timestamps、source endpoint、
  `SO_RCVBUF`、`SO_RXQ_OVFL` 以及 `enp2s0` counters before/after/delta。

### 9.2 Host-only validation

```text
Build: PASS
CTest: 7/7 cases PASS
  exact_rx7_2x_boundary
  invalid_boundary_fails_closed
  truncation_fails_closed
  oversized_final_fragment_fails_closed
  unexpected_source_fails_closed
  no_data_timeout_is_retryable
  partial_timeout_blocks_stale_fragment
Catalog check: PASS
P02 campaign plan: PASS, plan-only
P02 runner dry-run: PASS, capture.status=dry_run
Hardware TX in this validation step: 0
```

Validated dry-run output：

```text
results/phase1_2_conducted_joint_sweep_20260718/
  20260724_150134_phase1_2_joint-sweep_p02_16QAM-n145-r490-
  TX7_2x_pilot_rx7grid_diag_initialrx10000us_control_
  boundary_transport_diag_rf2400_rxSPLIT7_2x_txSPLIT7_2x/
    manifest.json
    run.log
    raw/
    metadata/
    transport/
```

Manifest JSON parse 與以下 gate 均 PASS：

- `expected_rx_bytes_per_packet=97440`
- `expected_datagram_count=12`
- expected fragments 為 11×8,192 + 7,328 bytes
- `receiver=recvmsg(MSG_TRUNC)`
- `network_interface=enp2s0`
- NIC start/end snapshots valid
- waveform 為
  `matlab/TX_data/16QAM/N_RE_145_RATE_490/slotFR2_CH1_7.2x_TX1.txt`

### 9.3 下一個 hardware gate

現在可「建議」一個 P02 5-packet boundary diagnostic，但仍須 operator
再次確認實體 20 dB conducted path、boot session、attenuator ID 與執行
授權後才加入 `--execute`。不得直接做 20-packet replicate。

## 10. P02 5-packet boundary diagnostic result（2026-07-24）

Operator 完成實體條件確認並授權後，已執行一次且只執行一次：

```text
Result:
results/phase1_2_conducted_joint_sweep_20260718/
  20260724_152445_phase1_2_joint-sweep_p02_16QAM-n145-r490-
  TX7_2x_pilot_rx7grid_diag_initialrx10000us_control_
  boundary_transport_diag_rf2400_rxSPLIT7_2x_txSPLIT7_2x/

Measured packets: 5
Priming TX: 1
Total transmitted waveforms: 6
Transport received: 5/5
Transport desynchronizations: 0
```

### 10.1 Packet transport

| Packet | Bytes | Datagrams | Shape | `SO_RXQ_OVFL` delta | NIC `rx_dropped` delta | Max inter-fragment gap |
|---:|---:|---:|---|---:|---:|---:|
| 0 | 97,440 | 12/12 | PASS | 0 | 0 | 3.180 us |
| 1 | 97,440 | 12/12 | PASS | 0 | 0 | 2.793 us |
| 2 | 97,440 | 12/12 | PASS | 0 | 0 | 2.985 us |
| 3 | 97,440 | 12/12 | PASS | 0 | 0 | 4.468 us |
| 4 | 97,440 | 12/12 | PASS | 0 | 0 | 24.124 us |

所有 packet 都符合 `11×8192 + 7328`，沒有 truncation、wrong source、
wrong length、partial timeout 或 socket overflow。Packet 4 的最大
inter-fragment gap 較高，但該包 PHY 為 BER 0 / CRC PASS；catastrophic
Packet 2 的 fragment timing 反而位於正常範圍。

### 10.2 RX7.2x decoder

| Packet | CRC | Wrong/decoded bits | BER | SNR* | Equalized power | Mean abs CPE |
|---:|---|---:|---:|---:|---:|---:|
| 0 | FAIL | 3/43,032 | 0.00697% | 20.0218 dB | 0.9670 | 0.0143 rad |
| 1 | PASS | 0/43,032 | 0 | 19.2711 dB | 0.9644 | 0.0126 rad |
| 2 | FAIL | 7,229/43,032 | 16.7991% | 20.1046 dB | 0.6617 | 0.2116 rad |
| 3 | PASS | 0/43,032 | 0 | 19.5937 dB | 0.9522 | 0.0213 rad |
| 4 | PASS | 0/43,032 | 0 | 19.3783 dB | 0.9518 | 0.0252 rad |

Aggregate 為 BER `7,232/215,160 = 3.3612%`、CRC `3/5`，所以
strict PHY FAIL。Transport 則是 strict PASS。

### 10.3 判讀與停止點

這次 diagnostic 已直接排除「Packet 2 是 host UDP short/truncated
datagram、socket overflow、NIC drop 或錯誤 12-fragment assembly」。
Packet 2 的異常伴隨 equalized power 明顯下降與 CPE 大幅上升，異常層級
較接近 raw grid / channel estimation / CPE / equalization，而不是
host-side UDP boundary。Packet 0 則是完全不同的 near-pass signature：
channel/CPE 指標正常，只剩 3 個 decoded bit errors。

本停止點不再自動重跑硬體。下一步應先對新 Packet 2 與 Packet 1/3
做 host-only per-symbol raw-grid、CFR、CPE、equalization comparison，
並利用本次 transport telemetry 作為 negative control。
