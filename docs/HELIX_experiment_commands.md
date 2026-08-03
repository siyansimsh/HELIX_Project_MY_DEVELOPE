# HELIX 實驗指令：開機、2.4 GHz OTA 與資料保存

最後更新：2026-07-29

這是一份給現場 operator 使用的操作手冊。目標是即使沒有 Codex，
也能從接線、開機、host 設定、build，一路執行目前已驗證的
2.4 GHz OTA control，並保存 raw packets、BER 與 constellation。

本文件以接近原專案控制流程的
`examples/directrf_OTA_loopback_test.cpp` 作為快速 demo 主線。
`experiment_runner` 保留給需要 manifest、UDP fragment timing、NIC counters
與完整 campaign provenance 的正式量測，不再把 runner 的額外
rearm/startup diagnostic 當作一般 demo 的必要流程。

---

## 1. 目前已驗證的 OTA profile

目前最新成功的 continuous-RX control：

| 項目 | 設定 |
|---|---|
| RF | 2.4 GHz，XM655 MFB |
| 場域 | controlled indoor LOS OTA |
| 天線 | VERT2450 ×2 |
| 極化 | 垂直 |
| 幾何 | 約 13 cm 距離、約 20 cm 高度、TX/RX 互相朝向 |
| Inline attenuator | 無 |
| TX split | `SPLIT7_2x` |
| RX split | `SPLIT7_2x` |
| Modulation | QPSK |
| LDPC `code_rate` | `490/1024` |
| `n_re` | 145 grid units，即 `145×12=1740` active subcarriers |
| Bandwidth | `BW_MODE_HIGH` |
| RFDC sample rate | bitstream 固定 3.93216 GSPS |
| Priming | 1 個 TX waveform |
| Measured packets | 5 |
| RX 控制 | RX enable 一次後保持啟用；不逐包 rearm |

2026-07-29 最近一次結果：

```text
Transport       5/5
Packet bytes    97440 × 5
CRC             5/5 PASS
Aggregate BER   0/107520
SNR* range      18.41–19.99 dB
```

注意：

- `490/1024` 是 LDPC code rate，不是 sampling rate。
- `n_re=145` 不是只有 145 個 literal resource elements。
- 目前 demo 不使用 4.95/5.25 GHz、`BW_MODE_LOW`、高階 QAM 或逐包 RX rearm。
- `directrf_OTA_loopback_test` 的 RF/PHY profile 目前固定在程式內；CLI 只選
  TX split、RX split與輸出目錄。

---

## 2. 實驗判讀原則

單次掉包、BER 偏高或 no-data 是一筆有效觀測，但不代表該 profile 永久
不支援，也不必每次立即展開複雜 host/RTL debug。

建議順序：

1. 保存該次結果，不覆寫。
2. 確認 UART、網路、接線、天線幾何與輸出目錄。
3. 在同一 boot/session、同一幾何與同一參數下做一次 exact repeat。
4. 若 repeat 正常，將第一次標記為 transient，繼續既定實驗。
5. 若至少兩次出現相同 signature，才進入 packet/CFR/LLR/transport 分析。
6. 若涉及 ADC overload、接錯 RF port、線材鬆脫或設備異常，先停止 TX。

不要為取得偶然 PASS 無限制重跑；但也不要從單次 FAIL 推論永久不支援。

---

## 3. 關機狀態下確認接線

更換 SMA cable、attenuator 或天線前，先停止程式並關閉板子電源。

目前 2.4 GHz OTA demo：

```text
ZCU208/XM655 Direct-RF DAC output -> VERT2450 TX antenna
VERT2450 RX antenna -> ZCU208/XM655 Direct-RF ADC input
```

Checklist：

- 使用已驗證的 XM655 MFB DAC/ADC connectors。
- ADC 必須接到 tile 226 對應的 Direct-RF input；不要誤接 tile 224。
- 兩根 VERT2450 都保持垂直極化。
- 天線約 13 cm、約 20 cm 高，互相朝向。
- 本次 OTA 不接 inline attenuator。
- SMA connectors 鎖緊，但不要過度施力。
- 測試期間不要讓人員或大型物體穿過兩根天線中間。
- 記錄實際距離、高度、方向、附近環境與是否 power-cycle。

Conducted SMA loopback 與 OTA 不同。若改回 conducted，必須使用並記錄
適當 attenuation 以保護 ADC。

---

## 4. 板子上電與 UART

1. 完成接線後再開啟 ZCU208 電源。
2. 保持 UART terminal 開啟。
3. 等待初始化完成，不要在初始化途中執行 host 程式。

UART 至少確認：

```text
ADC DataPathClockStatus = 1
DAC DataPathClockStatus = 1
IsFIFOFlagsAsserted = 0
GPIO Driver initialized
SD Driver initialized successfully
```

若沒有看到 `SD Driver initialized successfully`，不要執行 OTA TX。先檢查
SD card、BOOT mode、供電與 UART。

為當次測試建立 session 記錄，例如：

```bash
HELIX_BOOT_SESSION_ID="$(date +%Y%m%d)_boot1_sd_init_ok"
echo "$HELIX_BOOT_SESSION_ID"
```

這只是一個 operator label；host 無法用它證明實際 SD card 上的 BOOT image。

---

## 5. Host 10GbE 設定

進入 repository：

```bash
cd /home/lab609/HELIX_Project_My_Develope
```

Host 每次重新開機後，重新設定 `enp2s0`：

```bash
sudo ip link set dev enp2s0 up
sudo ip link set dev enp2s0 mtu 9000
sudo ip addr add 192.168.5.1/24 dev enp2s0 2>/dev/null || true

sudo sysctl -w net.core.rmem_max=134217728
sudo sysctl -w net.core.rmem_default=134217728
sudo sysctl -w net.core.wmem_max=134217728
sudo sysctl -w net.core.wmem_default=134217728
```

確認設定：

```bash
ip -br link show enp2s0
ip -br addr show enp2s0
ip -d link show enp2s0 | head
ethtool enp2s0 | grep -E 'Speed|Link detected'

sysctl net.core.rmem_max
sysctl net.core.rmem_default
sysctl net.core.wmem_max
sysctl net.core.wmem_default
```

期待看到：

```text
enp2s0 UP ... LOWER_UP
192.168.5.1/24
mtu 9000
Speed: 10000Mb/s
Link detected: yes
buffer values = 134217728
```

可做 control-plane connectivity check：

```bash
ping -c 3 192.168.5.128
```

Ping 或 `Connected to platform with version: 1.0` 只證明 control path，
不能證明 OTA data path 一定正常。

不要用 `sudo ./build/directrf_OTA_loopback_test`。普通使用者執行時若看到：

```text
Failed to set process priority: Operation not permitted
```

這是 non-fatal warning；程式仍可正常收發。

---

## 6. Build

第一次建立 build directory：

```bash
cd /home/lab609/HELIX_Project_My_Develope
cmake -S . -B build -DBUILD_TESTING=ON
cmake --build build -j2 --target directrf_OTA_loopback_test
```

之後如果沒有修改 C++：

```bash
cmake --build build -j2 --target directrf_OTA_loopback_test
```

確認 executable：

```bash
test -x build/directrf_OTA_loopback_test
sha256sum build/directrf_OTA_loopback_test
git rev-parse HEAD
git status --short
```

這些命令不會重新 build RTL、Vivado project、bitstream、firmware 或
`BOOT.BIN`。

---

## 7. 最快的 continuous-RX 5-packet OTA control

這條路徑保存到唯一目錄，適合確認目前 OTA 是否可以收到五包。它不使用
runner，也不逐包 rearm。

```bash
cd /home/lab609/HELIX_Project_My_Develope

HELIX_RUN_ID="$(date +%Y%m%d_%H%M%S)"
HELIX_RUN_ROOT="results/manual_ota/${HELIX_RUN_ID}_2p4_qpsk490_tx7_2x_rx7_2x_continuous"

mkdir -p "$HELIX_RUN_ROOT"
set -o pipefail

./build/directrf_OTA_loopback_test \
  --tx-split 7.2x \
  --rx-split 7.2x \
  --output-dir "$HELIX_RUN_ROOT" \
  2>&1 | tee "$HELIX_RUN_ROOT/run.log"
```

程式的實際順序：

```text
configure 2.4 GHz Direct-RF
load QPSK/n_re145/code_rate490 waveform
send 1 priming waveform
enable RX once
send and receive 5 measured packets
disable RX
```

成功 console：

```text
Connected to platform with version: 1.0
Starting Direct-RF 2.4 GHz OTA experiment
TX split: SPLIT7_2x, RX split: SPLIT7_2x
Experiment finished: received 5/5 packets
```

檢查 raw packets：

```bash
find "$HELIX_RUN_ROOT/SPLIT7_2x" \
  -maxdepth 1 -type f -name 'Packet_*.bin' \
  -printf '%f  %s bytes\n' | sort

sha256sum "$HELIX_RUN_ROOT"/SPLIT7_2x/Packet_*.bin
```

RX7.2x 每包應為：

```text
97440 bytes
```

五個 SHA-256 不必相同；OTA noise/channel variation 會使 raw frequency grid
不同。

---

## 8. 一次完成 capture、BER 與 constellation

目前 legacy MATLAB decoder 固定讀：

```text
matlab/RX_data/SPLIT7_2x/
```

且固定輸出：

```text
results/split7_2x_matlab_decoder/
```

因此 demo 前先用 `mv` 保存舊資料。以下流程不使用 `rm`，不覆寫既有 raw
packet 或 decoder summary。

```bash
cd /home/lab609/HELIX_Project_My_Develope

HELIX_RUN_ID="$(date +%Y%m%d_%H%M%S)"
HELIX_RUN_ROOT="results/manual_ota/${HELIX_RUN_ID}_2p4_qpsk490_tx7_2x_rx7_2x_demo"
HELIX_PREVIOUS_ROOT="results/manual_ota/preexisting_${HELIX_RUN_ID}"

mkdir -p "$HELIX_RUN_ROOT"
mkdir -p "$HELIX_PREVIOUS_ROOT"

if [ -e matlab/RX_data/SPLIT7_2x ]; then
  mv matlab/RX_data/SPLIT7_2x "$HELIX_PREVIOUS_ROOT/"
fi

if [ -e results/split7_2x_matlab_decoder ]; then
  mv results/split7_2x_matlab_decoder "$HELIX_PREVIOUS_ROOT/"
fi

set -o pipefail
./build/directrf_OTA_loopback_test \
  --tx-split 7.2x \
  --rx-split 7.2x \
  --output-dir matlab/RX_data \
  2>&1 | tee "$HELIX_RUN_ROOT/run.log"
```

先確認五包都存在且每包 97,440 bytes：

```bash
find matlab/RX_data/SPLIT7_2x \
  -maxdepth 1 -type f -name 'Packet_*.bin' \
  -printf '%f  %s bytes\n' | sort
```

執行正式 MATLAB equalization/LDPC BER：

```bash
matlab -batch \
  "cd('/home/lab609/HELIX_Project_My_Develope/matlab'); decode_latest('SPLIT7_2x')"
```

查看結果：

```bash
cat results/split7_2x_matlab_decoder/BER_summary.txt
ls -lh results/split7_2x_matlab_decoder/constellation_packet_*.png
```

將本次 raw 與 decoder output 收進唯一 result directory：

```bash
mv matlab/RX_data/SPLIT7_2x "$HELIX_RUN_ROOT/raw_SPLIT7_2x"
mv results/split7_2x_matlab_decoder "$HELIX_RUN_ROOT/matlab_decoder"

sha256sum "$HELIX_RUN_ROOT"/raw_SPLIT7_2x/Packet_*.bin \
  > "$HELIX_RUN_ROOT/raw_packet_sha256.txt"

cat "$HELIX_RUN_ROOT/matlab_decoder/BER_summary.txt"
```

最容易辨識的 demo 產物：

```text
$HELIX_RUN_ROOT/run.log
$HELIX_RUN_ROOT/raw_SPLIT7_2x/Packet_0.bin ... Packet_4.bin
$HELIX_RUN_ROOT/raw_packet_sha256.txt
$HELIX_RUN_ROOT/matlab_decoder/BER_summary.txt
$HELIX_RUN_ROOT/matlab_decoder/constellation_packet_0.png ...
```

目前 `decode_latest('SPLIT7_2x')` 的 summary 主要回報 BER。需要 canonical
CRC、SNR*、CFR、CPE 與 channel products 時，改用 manifest-pinned
`analyze_runner_split7_2x.m` 流程；不要把 legacy BER summary 誤稱為獨立
CRC summary。

---

## 9. RX6 communication correctness baseline

原定的 communication regression primary baseline 是：

```text
TX7.2x / RX6
2.4 GHz
QPSK
n_re=145
code_rate=490/1024
BW_MODE_HIGH
continuous RX
```

快速 5-packet 指令：

```bash
cd /home/lab609/HELIX_Project_My_Develope

HELIX_RUN_ID="$(date +%Y%m%d_%H%M%S)"
HELIX_RUN_ROOT="results/manual_ota/${HELIX_RUN_ID}_2p4_qpsk490_tx7_2x_rx6_continuous"

mkdir -p "$HELIX_RUN_ROOT"
set -o pipefail

./build/directrf_OTA_loopback_test \
  --tx-split 7.2x \
  --rx-split 6 \
  --output-dir "$HELIX_RUN_ROOT" \
  2>&1 | tee "$HELIX_RUN_ROOT/run.log"
```

如果要使用 legacy RX6 MATLAB decoder，capture 要放在：

```text
matlab/RX_data/SPLIT6/
```

decoder 指令：

```bash
matlab -batch \
  "cd('/home/lab609/HELIX_Project_My_Develope/matlab'); decode_latest('SPLIT6')"

cat results/split6_matlab_decoder/BER_summary.txt
```

使用固定 staging directory 前，同樣先以 `mv` 保存既有
`matlab/RX_data/SPLIT6` 與 `results/split6_matlab_decoder`。

---

## 10. Raw sanity 與正式 constellation 的差別

正式 communication 判讀：

```text
MATLAB channel estimation
-> equalization
-> CPE correction
-> demapping
-> LDPC decode
-> BER / decoder status
```

Python raw plot 只適合快速 sanity check：

```bash
python3 post_processing/helix_post_process.py summary \
  --rx-dir "$HELIX_RUN_ROOT/SPLIT7_2x" \
  --split SPLIT7_2x

python3 post_processing/helix_post_process.py plots \
  --packet "$HELIX_RUN_ROOT/SPLIT7_2x/Packet_0.bin" \
  --split SPLIT7_2x \
  --kind all \
  --out-dir "$HELIX_RUN_ROOT/raw_plots"
```

不要把未 equalize 的 raw constellation 與論文中的 equalized constellation
直接比較，也不要用 Python raw plot 取代正式 BER/CRC 判讀。

---

## 11. 異常時的快速處理

### A. 完全沒有 packet

依序檢查：

```bash
ip -br link show enp2s0
ip -br addr show enp2s0
ip -d link show enp2s0 | head
ping -c 3 192.168.5.128
```

再確認：

- UART 仍顯示 SD initialization successful。
- ADC 沒有接錯 tile 224；應使用已驗證的 tile 226 path。
- TX/RX antenna、SMA connector 與 MFB path 正確。
- 沒有把舊 output directory 重複交給 direct app。
- Host MTU 是 9000，socket buffers 是 134217728。

若都正確，建立另一個唯一 result directory，在不改硬體與參數的情況下
做一次 exact repeat。

### B. 收到 1–4/5 packets，或單包 BER 很高

1. 保存第一次。
2. 不 power-cycle、不移動天線、不改 profile。
3. 以新 result directory exact repeat 一次。
4. repeat 正常：記錄為 transient。
5. repeat 仍有相同 signature：再做 CFR/CPE/LLR 或 transport audit。

### C. `Failed to set process priority`

可以忽略。不要因為這行 warning 改用 `sudo` 執行。

### D. `Less bytes received than expected`

先查 MTU、socket buffer、NIC link 和 packet output，再做一次 exact repeat。
只有可重現時才進入 streamer/DMA/packet-boundary 分析。

---

## 12. Runner 何時才需要使用

以下需求才優先使用 `experiment_runner`：

- 每個 packet 的 12 個 UDP datagrams、offset、timestamp。
- `recvmsg(MSG_TRUNC)`、socket overflow、NIC counters。
- manifest、git state、waveform SHA-256、executed command。
- 多 cell campaign 或需要正式可稽核的比較。

目前 E01–E04 是歷史 acquisition/rearm diagnostics，其中部分流程會在
startup 或 measured packets 前 reset/rearm RX。它們不是目前
continuous-RX demo 的預設指令。

只 review、不 TX：

```bash
./experiments/campaigns/20260729/E03_2p4_qpsk490_rx7_2x_ota_grid_control.sh \
  --print-dry-run

./experiments/campaigns/20260729/E03_2p4_qpsk490_rx7_2x_ota_grid_control.sh \
  --dry-run
```

不要把上述 E03 live campaign 當成 continuous-RX direct demo；它保留的是
當時的 startup-discard/per-packet-rearm diagnostic sequence。

---

## 13. 未來 5.25 GHz campaign（目前只可 review/dry-run）

5.25 GHz不是目前2.4 GHz demo的替代命令。它使用XM655 **HFB 5-6 GHz**
physical ports、VERT2450、`BW_MODE_LOW`／SCS 30 kHz，且只有
QPSK/490、TX7.2x/RX6、`n_re=145`這一格已建立exact host-validated
profile。5.25 GHz的完整52.2 MHz grid為5.2239-5.2761 GHz。

只顯示及執行host-only dry-run：

```bash
./experiments/campaigns/20260729/F01_5p25_bw_low_qpsk490_tx7_2x_rx6.sh \
  --print-dry-run

./experiments/campaigns/20260729/F01_5p25_bw_low_qpsk490_tx7_2x_rx6.sh \
  --dry-run
```

目前不要使用`--execute-preflight`或`--execute-pilot`。必須先完成2.4 GHz
主線，關機改接並記錄HFB 5-6 GHz exact ports，然後由operator分別授權
zero-TX preflight及5-packet pilot。詳見
`docs/5P25_BW_LOW_OTA_PROFILE.md`。

---

## 14. Demo 前的一頁式 checklist

```text
[ ] 板子關機時完成兩根 VERT2450 與 XM655 MFB 接線
[ ] ADC 使用已驗證的 tile 226 path，不是 tile 224
[ ] 無 inline attenuator
[ ] 垂直極化，約 13 cm 距離、20 cm 高度、互相朝向
[ ] 板子上電
[ ] UART：clock status=1、FIFO asserted=0、SD initialized successfully
[ ] enp2s0 UP / LOWER_UP / MTU 9000 / 192.168.5.1/24
[ ] socket buffers = 134217728
[ ] build/directrf_OTA_loopback_test 存在
[ ] 使用新的 timestamp result directory
[ ] TX7.2x / RX7.2x / QPSK / 490 / n_re145 / BW high
[ ] continuous RX；不逐包 rearm
[ ] console 收到 5/5
[ ] 五個 RX7.2x packet 都是 97440 bytes
[ ] 保存 run.log、raw SHA-256、BER summary 與 constellation
```

目前最快且最接近原專案行為的 demo 主命令是：

```bash
./build/directrf_OTA_loopback_test \
  --tx-split 7.2x \
  --rx-split 7.2x \
  --output-dir results/manual_ota/UNIQUE_RUN_NAME
```

如果第一次表現異常，先保存並用新的 `UNIQUE_RUN_NAME` exact repeat 一次；
不要立即改 RTL、bitstream、BOOT.BIN 或加入新的 RX rearm sequence。
