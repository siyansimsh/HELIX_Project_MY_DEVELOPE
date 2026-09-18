# HELIX RX Observability Matrix

狀態：第一版 BOOT candidate 已在 no-TX RFDC readback fail-stop，且未發射；
以附件與歷史 DirectRF XSA 為準修正 RFDC 後，第二版已通過 xczu48dr 完整
synthesis、route、bitstream／BOOT packaging 與 pre-CE connectivity audit，並通過
SD staging／readback、boot-only application-ready 與 no-TX RFDC/PL readback。
2026-08-20 經人工確認 conducted path 後，只執行一次授權的 live TX；RX6 data
plane 完整收到 2,904 bytes，但 metadata plane 收到 0/104,432 bytes。這不是
RX6 decode failure：舊 host cleanup 在 metadata fail 時刪除了已收到的 payload，
所以該封包沒有可供 MATLAB decoder 使用的 raw file。修正此 sequencing 與
payload-preservation 問題的 v3 已完成離線 synthesis、route、bitstream 與 BOOT
packaging，並已部署後通過 UART application-ready 與 no-TX RFDC/PL readback。
其後單一授權 live packet 證明 RX6 payload 會在 metadata failure 時保留，但
pre-CE／CE／energy／CFO metadata 仍為 0 bytes；保存的 RX6 payload 經 MATLAB
解碼為 CRC FAIL。v3 因此不是通過的 pre-CE observability gate。
後續已加入只讀、無 backpressure 的 pre-CE／FIFO／packetizer status readback；完整
synthesis 與 route 通過，post-route WNS/TNS 為 0.008/0.000 ns，且狀態邏輯仍存在。
新 bitstream 與 DirectRF BOOT candidate 已完成離線封裝及 bootgen header／partition
readback；沿用已核對 hash 的 custom DirectRF FSBL、PMUFW 與 FreeRTOS app，未使用
repository default PMUFW。v4 已在保留 v3 與 historical known-good 後寫為 SD active
`BOOT.bin`，且同步後回讀 hash 正確；UART application-ready、no-TX RFDC raw readback、
28 個 PL 設定 readback 與 `STATUS0` stable read 均通過，transmitted waveforms 為 0。
idle `STATUS0=0x00000000` 符合未進入 receive path 的 preflight；尚未以 live packet
觸發 counter，不能由此推論 RX failure boundary。其後只執行一次另行授權的
v4 controlled packet：RX6 payload 完整到達並經 MATLAB 解碼為 CRC FAIL，
但 metadata 仍為 0 bytes，而 post-receive `STATUS0` UDP readback timeout。
UART 後續恢復實際 `STATUS0=0xEEA12F94`，再以真實 `CHAN_FIFO_2`
Vivado simulation 與 downstream RTL 路徑核對，已證實本次 sidecar 卡在
「過大的單一 metadata frame 填滿 UDP checksum payload FIFO，而 checksum
路徑又要先看到 TLAST 才能開始送出」的結構性 backpressure。這是
**observability sidecar transport** 的 block-level root cause，不是原始 RX6 CRC
failure 的 root cause；pre-CE 數值仍未取得，所以不得將
pre-CE／CE／OFDM 本體稱為原始錯誤的 root cause。

本矩陣把「目前可由保存結果查看的輸出」與「仍沒有 export path 的內部
stage」分開。RX6、RX7.2x、RX8 若分開執行，是相同 RF/PHY 條件的 paired
reproduction，不是同一封包的 simultaneous taps。

## Canonical analyzer

```text
python3 tools/analyze_rx_pipeline.py \
  --manifest RESULT_DIR/manifest.json \
  --reference-result-dir REFERENCE_RESULT_DIR \
  --output-dir /tmp/helix_rx_pipeline_report
```

工具只讀取 manifest、raw packet、transport sidecar 與既有 analyzer summary；
輸出 `summary.json` 與 `report.txt`，預設拒絕覆寫既有結果。輸出明確包含
`hardware_accessed=false`、每個 packet 的 SHA-256/shape/statistics、transport
sidecar 摘要、stage status、paired byte/bit comparison 與 unresolved gaps。

## 2026-08-20 single-packet boundary

唯一 live TX 的 evidence directory 是
`/tmp/helix_directrf_prece_v2_live_20260820/20260820_195304_directrf_prece_v2_single_packet_rf2400_rxSPLIT6_txSPLIT7_2x/`。
行前確認 UDP port 10001 沒有上一輪 queue/socket，並使用全新、未覆寫目錄。
結果如下：

- TX waveform 一次，沒有 warm-up、retry 或第二次發射。
- RX6 transport `complete`：一個 2,904-byte datagram，來源
  `192.168.5.128:10001`；沒有 truncation、socket overflow、NIC RX drop/error。
- 第一個 RX6 datagram 在 host 記錄的 TX complete 後 673,964 ns 到達。
- metadata transport 0/104,432 bytes；pre-CE、CE、energy、CFO 均未保存。
- 舊 streamer 因 metadata failure 清除了已完整收到的 RX6 payload，因此沒有
  `raw/Packet_0.bin`，不得替該封包產生或推測 MATLAB decode 結果。

這把**本次 sidecar failure**縮到 packetizer export sequencing：firmware 由
`triggerRX` 第四個參數把 pre-CE enable 放入 R0[9]，但一般 host 時序是在 TX
結束後才送 `triggerRX`。v2 同時以 R0[9] gate pre-CE FIFO write，導致 grid
出現時 FIFO 尚未寫入；之後進入 pre-CE export state 又等待空 FIFO，因而阻塞
pre-CE 與其後的 CE／energy／CFO。這是 source 與 runtime timing 的 block-level
evidence，只解釋本次 metadata sidecar failure；**不是**較早 conducted packet
錯誤的 root cause。

修正後的 source 讓 pre-CE FIFO passive capture，R0[9] 只選擇是否 export；host
也會在 metadata failure 時保存已完整收到的 RX6 payload、寫入 manifest，讓同一
封包仍可交給 MATLAB decoder。host build 與全部 35 個 test groups 已通過；其中
UDP loopback test 因 sandbox socket policy 另以本機 socket 權限重跑通過。v3
FPGA/BOOT 已完成離線 implementation、packaging 與部署。

## 2026-08-20 v3 single-packet result

v3 live evidence directory 是
`/tmp/helix_directrf_prece_v3_live_20260820/20260820_215305_directrf_prece_v3_single_packet_rf2400_rxSPLIT6_txSPLIT7_2x/`。
在 TX 前確認 UDP port 10001 不存在、所有可見 UDP receive queue 為 0，並確認
結果目錄尚不存在。只送出一次 2.4 GHz BW_HIGH、QPSK、n145、490/1024、
TX7.2x→RX6 waveform；無 warm-up、retry 或第二次發射。

- RX6 data plane：一個 2,904-byte datagram，`complete`；無 truncation、socket
  overflow、NIC RX drop/error。raw SHA-256 是
  `3684494dadcfda88c0c34f19a89e47d21865772a2dea9277419c14eee708b514`。
- metadata plane：`0/104432 bytes`、`timeout_no_data`；pre-CE、CE、energy、
  CFO 均未保存。host v3 正確保留了已完整收到的 RX6 payload。
- MATLAB `analyze_runner_split6`：2,362/21,504 wrong bits，
  BER `0.109840029762`，CRC-24A remainder `0x4B02B7`，CRC FAIL。
- canonical host-only stage report 只將 LDPC/RX6 與 host transport 標為
  `AVAILABLE`；pre-CE、CE、equalizer、demapper/LLR 仍是
  `OBSERVABILITY_GAP`，不得由 CRC FAIL 回推其中任何 block 為 root cause。

v3 結果排除了「host metadata failure 清掉 raw payload」與「只有 v2 的
R0[9] write gate」作為完整解釋。它仍不能區分 preCeValid 未出現、preCeLast
未完成、pre-CE FIFO 未形成完整 frame，或 packetizer/metadata output state
未前進。舊 BOOT 的 2026-08-19 RX6 side-info captures 曾輸出完整 6,960-byte CE
files；因此本次**sidecar**的新 divergence 位於 pre-CE mirror/FIFO/first-export
stage，不代表原 RX6 CRC error 的 root cause 已找到。

下一個 live packet 之前所需的只讀 counters 已完成離線驗證：preCeValid beat／
preCeLast count、pre-CE FIFO valid／last／read、packetizer start／state，以及
metadata transfer／TLAST。單一 32-bit status 位於 packetizer `0xB001500C`，host
會穩定讀取兩次並寫入 manifest。離線證據集中在
`/tmp/helix_directrf_prece_status_v4_impl_evidence_20260820/manifest.json`；下一步不是
盲目重跑，而是先在另行授權部署後做 boot-only／no-TX readback；通過後才可在再次
取得 live-TX 授權時，用一個 controlled packet 讀出 divergence boundary。

Passive capture 不可跨 run 沿用：runner 的 platform configuration 第一個動作是
`enable_rx_radio(false)`，firmware 會 pulse RX hard reset，而 packetizer
`aresetn` 接在同一 RX reset net。這會在載入本輪設定與啟用 RX 前清空 pre-CE
FIFO；每輪結束也再次 disable/reset RX。普通、不要求 pre-CE 的 run 即使曾在
本輪內產生 grid，也不會讓 FIFO 內容存活到下一輪。這個 reset ordering 與 RTL
reset connection 已納入 host-only regression check。

## 2026-08-21 v4 single-packet result

v4 live evidence directory 是
`/tmp/helix_directrf_prece_v4_live_20260821/20260821_012339_directrf_prece_v4_single_packet_rf2400_rxSPLIT6_txSPLIT7_2x/`。
僅發送一次受控的 2.4 GHz、BW_HIGH、QPSK、n145、490/1024、
TX7.2x→RX6 waveform；沒有 warm-up、retry 或第二次發射。行前確認
UDP ports 10001/10002 沒有 socket 或 queued bytes，並使用全新結果目錄。

- RX6 data plane 是一個完整的 2,904-byte datagram；無 truncation、
  `SO_RXQ_OVFL`、NIC RX drop/error。raw SHA-256 是
  `46d1bd2dd5d6565168b45db174f75eeac98ee280c2743d3a8065874ebc1780e3`。
- MATLAB `analyze_runner_split6`：10,720/21,504 wrong bits，BER
  `0.498511904762`，CRC-24A remainder `0x2C3AA6`，CRC FAIL。這是一個
  packet 的結果，不是 baseline 或 reproducibility 證據。
- metadata plane 是 `0/104432 bytes`、`timeout_no_data`；pre-CE、CE、
  energy、CFO 都沒有保存。
- post-receive `STATUS0` (`0xB001500C`) 的 `readReg` 超時。因此不能
  解讀 manifest snapshot 內的 `raw=0` 或其他零值；那些只是讀取
  失敗後的初始值。
- v4 與 v3 的 RX6 raw payload 有 2,691 個 differing bytes，第一個
  exported divergence 仍只能定在 RX6 packet boundary；沒有 simultaneous
  upstream sidecar，所以無法由此定位 FPGA 內部最早 divergence。

這次實驗排除了 stale UDP、host truncation、socket overflow 與 NIC drop 作為
這個 RX6 payload 的解釋，但沒有排除任一 RX processing block。靜態路徑
查核顯示 side-info 與 firmware control reply 會在送往 UDP stack 前競爭同一個
AXI-stream interconnect；該 interconnect 同時使用 `ARB_ON_TLAST=1` 與
`ARB_ON_MAX_XFERS=1`。packetizer 在 pre-CE state 只有遇到 pre-CE last 才能
離開，而對外 TLAST 只在 idle state 輸出。這最初將「未完成的
metadata transaction 持有仲裁，使 firmware `readReg` reply 無法到達
host」列為待驗假說；下方 actual-IP simulation 與 checksum/UDP source
路徑查核已將它確認為 sidecar transport 的 block-level root cause。同一
run 的 UART 後續確認
`Address:B001500C Value:4003540884`，因此 firmware 已處理 command 並完成
MMIO read；host timeout 發生在 MMIO read 之後、host 收到 UDP reply 之前。

UART 值 `4003540884 = 0xEEA12F94` 的 v4 定義解碼為：

- pre-CE input `valid` count = 12,180，剛好是 BW_HIGH n145 的預期 sidecar beats；
  `valid && last` count = 1，因此 OFDM/pre-CE tap 曾呈現完整長度與一次 input TLAST。
- FIFO output valid seen = 1、FIFO read transfer seen = 1、metadata transfer seen = 1；
  packetizer 已開始從 pre-CE FIFO 輸出。
- FIFO output TLAST seen = 0、metadata TLAST seen = 0，而當時 packetizer state = 6
  (`SEND_PRE_CE`)；狀態機正等待未出現的 `b9_last`。
- start、enable 與 pre-CE request 皆 seen = 1，所以不是 host 未要求 export。

真實 `CHAN_FIFO_2` IP 已在 Vivado 2022.2/xsim 中以四種 handshake
情境驗證，不是用簡化行為模型代替：

- 精確 12,180-beat frame：input ready 全程為高，最後 TLAST 被接受，
  output 原樣產生 12,180 beats 與一次 TLAST，data mismatch = 0。
- 早期 snapshot 在 output 1,000 beats 時當然看不到 TLAST，但持續
  ready 時完成正常；100 MHz 下完整 drain 約 121.81 µs，遠小於
  host 200 ms receive timeout。
- downstream 在 1,024 beats 後停止 ready 時，可重現「已有 output
  transfer，但 output TLAST 未出現」；恢復 ready 後 TLAST 正常出現。
- 故意先填滿 FIFO 確實可造成 final input TLAST 未被接受，但這不會
  在本次 12,180/32,768 的 exact-frame 條件下發生。

因此三個原先選項的判定是：

1. input TLAST 當下未被 FIFO 接受：未在 exact-frame 條件重現。
2. TLAST 在 `CHAN_FIFO_2` 內沒有正確傳遞：已排除。
3. output 在 snapshot/timeout 前尚未 drain：僅當 downstream backpressure
   存在時成立；不是 FIFO 本身太慢。

下游 source 查核給出了具體原因：pre-CE 單獨已有 97,440 bytes，
加上 CE／energy／CFO 後的單一 metadata frame 是 104,432 bytes。
`udp_complete_64` 啟用 checksum generator，payload FIFO 參數為 9,000
bytes；該 FIFO 以 64-bit `tkeep` 計算並上捨為二次方，實際只能緩衝
2,048 beats = 16,384 bytes。checksum state machine 要在收到 input TLAST 後
才宣告 header valid，但 FIFO 在 TLAST 到來前已滿，因而將
`s00_axis_tready` 拉低。`udp_fragmentation` 在目前 top-level 被整段
comment out，所以沒有人先切片。這就是 UART 看到 FIFO read 已開始、
packetizer 停在 `SEND_PRE_CE`、卻沒有 output TLAST 的結構性原因。
同一個未結束 frame 還持有 `ARB_ON_TLAST=1` 的 shared interconnect，
因此 firmware MMIO read 已印在 UART，但 control UDP reply 仍到不了 host。

這是**本次 metadata observability sidecar 的 root cause**，不是實體
RF 板卡故障，也不解釋 RX6 CRC failure。不可只增大 FIFO：104,432-byte
payload 本身就無法放進單一 16-bit-length UDP datagram；正確修正方向是
將 sidecar 切成多個各自有 TLAST 的 UDP datagrams，並在 host 依 fragment
index 重組。離線 simulation log 在
`/tmp/helix_chan_fifo2_sim_20260821/vivado_project/chan_fifo2_sim.sim/sim_1/behav/xsim/simulate_final.log`。

## Stage matrix

| Stage | Current source/API | Expected shape / dtype | Host plots / metrics | Current status and limitation |
|---|---|---|---|---|
| RX8 time-domain I/Q | `raw/Packet_*.bin`; `SPLIT8` result | Manifest-pinned bytes; active RX8 packing is signed int16 lanes | I/Q waveform, magnitude, RMS/peak, crest/clipping ratio, histogram, FFT/PSD, slot boundary | `AVAILABLE` only when a PSS/SSB-gated RX8 payload exists；不是 free-running ADC capture |
| PSS/SSB synchronization | RX8 analyzer summary/sidecars | Analyzer-defined trace/state | PSS correlation, threshold/peak ratios, detected index, CFO, valid-event timeline | `OBSERVABILITY_GAP` unless an explicit trace/summary is present；不得由 timeout 反推 detector state |
| RX7.2x OFDM grid | `raw/Packet_*.bin`; `matlab/analyze_runner_split7_2x.m` | `n_re*12 × 14` complex int16 grid; manifest expected byte count | subcarrier×symbol power, per-symbol power, gated/truncated symbols, SSB/DM-RS/PTRS/PDSCH regions | Exported grid is observable；upstream AXIS/TLAST/lane state remains unavailable |
| RX6 pre-CE OFDM/DM-RS grid | Proposed `files.pre_ce_grid`; `metadata/PreCE_*.bin` from the same RX6 packet | `n_re*12 × num_OFDM_syms` complex int16; BW_HIGH n_re145 = 97,440 bytes | grid heatmap, per-symbol/subcarrier power, DM-RS comparison against CE and same-packet RX6 outcome | `SIDECAR_TRANSPORT_ROOT_CAUSE_CONFIRMED__RX6_ROOT_CAUSE_OPEN`: actual-IP simulation 排除 `CHAN_FIFO_2` 吞 TLAST；104,432-byte 單一 frame 在 16,384-byte checksum buffer 結束前被 backpressure 卡住。需分片後才能取得 grid；尚未證明 grid 數值或 RX6 CRC root cause |
| DM-RS channel estimation | RX7.2x analyzer products or `files.channel_estimation` | Manifest `channel_estimation_bytes_per_packet` when enabled | DM-RS correlation, LS/interpolated CFR, noise variance, deep fades/outliers | Host-derived from exported grid/side-info；not an independent FPGA tap |
| MMSE equalization / phase tracking | RX7.2x analyzer products | Analyzer-defined equalized symbols | constellation, EVM overall/per-symbol/per-subcarrier, equalized power, CPE/PTRS residual | `AVAILABLE` only after RX7.2x analyzer output；downstream of exported grid |
| Demapper / LLR | No canonical packet sidecar | Not currently exported | LLR histogram, sign balance, saturation, coded BER if format permits | `OBSERVABILITY_GAP`; CRC/BER alone cannot establish LLR behavior |
| LDPC / RX6 | `matlab/analyze_runner_split6.m`; `analysis/split6/summary.json` | Manifest-pinned RX6 raw bytes and transport block | CB/TB CRC, wrong/decoded bits, aggregate BER, first differing byte from paired raw comparison | RX6 export and decoder are observable；first FPGA-internal divergence is not |
| Host transport | `transport/Packet_*_transport.json`; `udp_receive_report` | Exact ordered datagram lengths from RX bytes and MSS | count/size, timestamps, source endpoint, `MSG_TRUNC`, partial timeout, SO_RCVBUF, SO_RXQ_OVFL, NIC before/after, assembly timeline | Complete for newly instrumented runs; historical runs without sidecars remain `PARTIAL`/`OBSERVABILITY_GAP` |

## Paired comparison rule

1. Freeze one reference result and one failing result; do not call either a
   reproducible baseline from a single run.
2. Compare same-index raw files by byte count, SHA-256, first/last differing byte,
   differing-byte count and XOR bit count.
3. Join the packet comparison with its transport sidecar. `20/20` bytes received
   is not equivalent to verified datagram shape when the sidecar is absent.
4. Report the earliest **confirmed exported** divergence. If no upstream export
   exists, report `OBSERVABILITY_GAP` and stop; do not label the result
   `transient` as a root cause.

## Minimum evidence package for a future live run

Each packet result directory should preserve, without overwrite:

- `manifest.json`, exact command and `run.log`;
- `raw/Packet_<index>.bin` and SHA-256;
- `transport/Packet_<index>_transport.json`;
- enabled side-info (`metadata/`, channel estimation, energy/CFO);
- analyzer summaries and stage plots;
- host NIC/socket counters and command-timeline timestamps;
- a summary naming the earliest confirmed stage and every remaining gap.

The current source package adds only a passive pre-CE OFDM-grid mirror; it does
not create a PSS/AGC/packet-sync trace. The corrected 2026-08-20 build used
Vivado 2022.2 and `xczu48dr-fsvg1517-2-e`. It preserved the historical active
DirectRF configuration: ADC20 enabled, real-to-IQ/fine mixer, 8× decimation,
NCO -0.4 GHz; DAC00 enabled, IQ-to-real/fine mixer, 8× interpolation, NCO
+0.4 GHz; ADC22 and DAC02 disabled. The recovered FreeRTOS application also
retains the commented `NCO_init()` call, so ARM does not overwrite this NCO.
Vivado normalizes several default metadata fields of the disabled ADC22/23 and
DAC02 slices; they remain disabled and disconnected from the active path.

Full synthesis passed. The routed design has 200,254/200,254 routable nets fully
routed and zero routing errors. For paths covered by current user constraints,
post-route WNS/TNS are 0.032/0.000 ns and WHS/THS are 0.009/0.000 ns. Timing
coverage is not complete: `check_timing` reports 11,573 no-clock register/latch
pins, 28,749 unconstrained internal endpoints, and two outputs without output
delay; methodology retains `TIMING-2` and `TIMING-17` critical warnings. A
routed-checkpoint audit verified all 66 pre-CE sidecar connections with zero
mismatches and zero route issues. This establishes offline implementation
feasibility, not complete timing sign-off or board behavior.

The passive-capture v3 was rebuilt from the same DirectRF RFDC configuration
and exact FSBL, PMUFW, and FreeRTOS application artifacts. Initial routing had
WNS/TNS -0.107/-3.236 ns; two iterative post-route `AggressiveExplore` passes
closed all user-specified timing constraints at WNS/TNS 0.000/0.000 ns and
WHS/THS 0.009/0.000 ns. The setup margin is effectively zero, not a robust
margin. The final design has 200,199/200,199 routable nets fully routed, zero
routing errors, and all 66 pre-CE connections intact. Bus-skew analysis covered
25 of 58 constraints with no violation and minimum slack 3.516 ns; 33 are NA
because of the existing missing-clock constraint gaps. `check_timing` still
reports 11,574 no-clock pins, 28,751 unconstrained internal endpoints, two
outputs without output delay, and the existing `TIMING-2`/`TIMING-17`
methodology critical warnings. Therefore v3 passes only the currently specified
timing gate, not complete design timing sign-off.

The offline v3 files are under
`/tmp/helix_directrf_prece_candidate_v3_20260820/`:
`HELIX_directrf_preCE_observability_candidate_v3.bit` is 34,437,478 bytes with
SHA-256 `6d33aa9b2f31daa10f8535858dc3a7410038cc96a94d761c398ed0b2a7b43edc`;
`BOOT_directrf_preCE_observability_candidate_v3.bin` is 35,106,568 bytes with
SHA-256 `3f4e7cb3e690194339626e2c22a690a8b4b375383f3893b3c513040e6abb1822`.
Bootgen reports the same three partition roles and attributes as v2. The longer
v3 PL image name shifts header offsets, while FSBL, PMUFW, and application
inputs remain byte-identical. After recording the single live validation, the
v3 manifest SHA-256 is
`a235ae99ebfd4b73257ef1d66bf57f43e84871174a2d10a5be643d5ff43e27a4`.
After explicit authorization and with the board powered off, v3 was staged to
`HELIX_DIREC`, hashed before activation, renamed to active `BOOT.bin`, synced,
read back with the expected SHA-256, and safely unmounted. The previous active
v2 is preserved as `BOOT_PRECE_V2_ACTIVE_20260820.bin`, while the historical
known-good file is unchanged. v3 then reached UART application-ready with
ADC20/DAC00 datapath clock status 1 and FIFO asserted flags 0. Its no-TX
preflight passed DirectRF mixer, Nyquist, Mode2 calibration, DAC/ADC NCO,
tile-event, and 28 PL-register readbacks; it loaded no waveform, transmitted
zero waveforms, received zero packets, and returned RX to disabled. The result
is under `/tmp/helix_directrf_prece_v3_preflight_20260820/`. v3 was never
loaded by JTAG. Its later single live packet is recorded above: it validates
RX6 payload preservation, but the zero-byte metadata outcome does not validate
pre-CE contents and one packet is not a reproducible baseline.

Vivado generated
`HELIX_directrf_preCE_observability_candidate_v2.bit` successfully: 34,437,478
bytes, SHA-256
`f526a4627281e5cef2a9c505f24bc119e8d8b70456132de84cf1719215c66988`.
It was packaged into the v2 BOOT and deployed through SD; it was never loaded
through JTAG.

The existing ARM command grammar does not require a firmware source change for
this sidecar. `triggerRX` already parses five unsigned arguments and shifts its
fourth argument into packetizer register bits starting at bit 8. The host keeps
bit 0 as CFO and uses bit 1 as the pre-CE enable, so it reaches packetizer
`R0[9]`.

The exact 2026-07 DirectRF FSBL, PMUFW and FreeRTOS application ELF were reused.
Rebuilding the historical recipe remains byte-identical to the known-good BOOT
(35,106,504 bytes, SHA-256
`0da7ec420dbfca589da2d805291a90c3e810484370ade65ecd96015a1112793c`).
Packaging v2 with the same internal image names produced
`BOOT_directrf_preCE_observability_candidate_v2.bin`, also 35,106,504 bytes,
SHA-256 `7460a8323665357dbf89e220899b2e0442bdab8d8778d407a3e3921c8caa2734`.
The historical and v2 Bootgen structure reports are byte-identical; header,
FSBL/PMUFW partition, FreeRTOS application and tail are identical, and only the
PL configuration payload differs. The v2 manifest and source image remain under
`/tmp/helix_directrf_prece_candidate_v2_20260820/`. After explicit operator
authorization, v2 was staged to `HELIX_DIREC`, hashed, atomically renamed to
active `BOOT.bin`, synced, and read back with the expected SHA-256. The historical
known-good file remains byte-verified on the card. The SD was safely unmounted.
After reinsertion, v2 reached UART application ready with ADC20/DAC00 datapath
clock status 1 and FIFO asserted flags 0. A subsequent no-TX preflight passed
DirectRF mixer, Nyquist, Mode2 calibration, DAC/ADC NCO and tile-event readback,
plus 28 PL configuration registers. It loaded no waveform, received no packet,
returned RX to disabled, and recorded zero transmitted waveforms. This does not
validate analog RF or pre-CE contents.

For provenance, the rejected first candidate remains a separate event: it booted
to application ready, then no-TX preflight observed mixer-mode readback
`0xF/0xF/0xF` instead of DirectRF `0x3/0x5/0x5` and stopped with zero transmitted
waveforms. That evidence explains the v2 RFDC correction; it is not an RX
decoder/channel root-cause claim and does not validate the new sidecar.
