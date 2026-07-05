# HELIX 實驗相關指令與資料處理流程

本文件整理目前 HELIX 單板 I/Q cable loopback 實驗的固定操作流程。目標是讓之後不只 `loopback_test.cpp`，只要有 C++ 程式把 `Packet_*.bin` 收進來，都能走同一套資料處理模式：

```text
C++ capture raw packets
  -> matlab/RX_data/<SPLIT>/Packet_*.bin
  -> MATLAB decoder 產生正式 BER / equalized constellation
  -> Python post_processing 做 raw sanity / ISAC 後處理
```

目前不要把 Python raw constellation 當作正式通訊結果。正式 BER 與 equalized constellation 以 MATLAB decoder 為準。

## 0. 目前支援狀態

HELIX public code 的 5 種 split：

```text
SPLIT6
SPLIT7_3
SPLIT7_2
SPLIT7_2x
SPLIT8
```

目前專案支援狀態：

| Split | C++ capture | 自動建立 RX folder | Python summary/raw plot | MATLAB decoder 自動化 | 目前驗證狀態 |
|---|---:|---:|---:|---:|---|
| `SPLIT6` | yes | yes | yes | yes | 已驗證 BER，可當 baseline |
| `SPLIT7_2x` | yes | yes | yes | yes | 已驗證 BER=0，並輸出 constellation |
| `SPLIT7_3` | yes | yes | partial | not yet | legacy decoder 尚未整理 |
| `SPLIT7_2` | yes | yes | partial | not yet | legacy decoder 尚未整理 |
| `SPLIT8` | yes | yes | partial | not yet | legacy decoder 尚未整理 |

結論：

```text
目前架構已經支援 5 種 split 的 packet capture。
目前正式一鍵 MATLAB decode 已支援 SPLIT6 與 SPLIT7_2x。
SPLIT7_3 / SPLIT7_2 / SPLIT8 需要下一階段整理 decoder 路徑、reference .mat、BER summary 與圖檔輸出。
```

## 1. 開機與 Performance tuning

板子上電後，先確認 UART log 正常：

```text
FSBL 起來
ADC/DAC datapath clock status = 1
GPIO initialized
SD Driver initialized successfully
```

Host 電腦每次重開機後，跑 HELIX 實驗前第一件事是重新套用 10GbE performance tuning。這一步非常重要：如果只看到
`Connected to platform with version: 1.0`，只能代表 control plane 正常；如果 MTU 或 socket buffer 沒調好，data plane 仍可能完全收不到 packet，並出現：

```text
STREAMER_DEBUG: Less bytes received than expected: -1
```

### 1.1 重開機後必做

```bash
cd /home/lab609/HELIX_Project_My_Develope

sudo ip link set dev enp2s0 up
sudo ip link set dev enp2s0 mtu 9000
sudo ip addr add 192.168.5.1/24 dev enp2s0 2>/dev/null || true

sudo sysctl -w net.core.rmem_max=134217728
sudo sysctl -w net.core.rmem_default=134217728
sudo sysctl -w net.core.wmem_max=134217728
sudo sysctl -w net.core.wmem_default=134217728
```

README 的 network buffer 建議值是 `33554432`。目前實驗中使用 `134217728`，是更保守的大 buffer 設定，對 HELIX 這種大量 UDP burst 較穩。

### 1.2 確認 tuning 是否生效

Host 端檢查 10G 網卡與 buffer：

```bash
ip -br link
ip -br addr
ip -d link show enp2s0 | head
ethtool enp2s0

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
net.core.rmem_max = 134217728
net.core.rmem_default = 134217728
net.core.wmem_max = 134217728
net.core.wmem_default = 134217728
```

如果 `enp2s0` 是 `mtu 1500`，代表 host 重開機後 jumbo frame 設定被還原。此時可能會出現 control channel 可連線，但完全收不到 `Packet_*.bin` 的情況。請重新執行 1.1。

不要用 `sudo ./build/loopback` 跑實驗。`Failed to set process priority: Operation not permitted` 可以先忽略，普通使用者執行比較穩。

### 1.3 Performance tuning 失敗時的典型症狀

如果 tuning 沒做好，常見現象是：

```text
Connected to platform with version: 1.0
Starting experiment:
STREAMER_DEBUG: Less bytes received than expected: -1
STREAMER_DEBUG: Less bytes received than expected: -1
...
Experiment finished!
```

但 `matlab/RX_data/<SPLIT>/Packet_*.bin` 沒有任何新檔案。這不代表 CMake 壞掉，也不一定是 RF 接線錯；請先檢查 MTU 與 socket buffer。

目前已確認：在重開機後恢復 `mtu 9000` 與上述 socket buffer 後，`SPLIT6/SPLIT7_3` cable loopback 可以產生 5 個 packet，且 MATLAB decoder 顯示：

```text
Packet 0 BER = 0/21504
Packet 1 BER = 0/21504
Packet 2 BER = 0/21504
Packet 3 BER = 0/21504
Packet 4 BER = 0/21504
Total BER = 0/107520
```

因此，之後若 `Packet 0` 錯誤或完全沒有 packet，先不要直接判斷為 RF warm-up / synchronization 問題；請先確認 performance tuning。

## 2. 選擇 split

目前 `examples/loopback_test.cpp` 裡用這兩行選 split：

```cpp
uint8_t rx_split = SPLIT_7_2x;
uint8_t tx_split = SPLIT_7_2x;
```

常用組合：

```cpp
// SPLIT6 BER baseline
uint8_t rx_split = SPLIT_6;
uint8_t tx_split = SPLIT_7_3;

// SPLIT7_2x constellation / BER
uint8_t rx_split = SPLIT_7_2x;
uint8_t tx_split = SPLIT_7_2x;

// 待驗證
uint8_t rx_split = SPLIT_7_3;
uint8_t tx_split = SPLIT_7_3;

uint8_t rx_split = SPLIT_7_2;
uint8_t tx_split = SPLIT_7_2;

uint8_t rx_split = SPLIT_8;
uint8_t tx_split = SPLIT_8;
```

目前 10 MHz-1 GHz cable loopback baseline 的 NCO 維持：

```cpp
return {{400, RFDC_DAC_TYPE, 0, 0, true},
        {-400, RFDC_ADC_TYPE, 2, 0, true}};
```

改 C++ 後要重新 build：

```bash
cmake --build build --target loopback
```

只重跑實驗、不改 C++，不用重新 build。

## 3. 跑 loopback capture

以目前選好的 split 為準：

```bash
cd /home/lab609/HELIX_Project_My_Develope

cmake --build build --target loopback
./build/loopback
```

成功訊號：

```text
Connected to platform with version: 1.0
Starting experiment:
Experiment finished!
```

如果看到：

```text
STREAMER DEBUG: Less bytes received than expected: -1
```

代表該次有封包 timeout 或接收不完整。最常見原因之一是 host 重開機後 `enp2s0` 回到 `mtu 1500`，或 Linux socket buffer 回到預設值。請先回到第 1 節重新套用 performance tuning。若仍有成功寫出部分 packet，可以先做 sanity check；正式 BER 建議重跑到 packet 數量完整。

## 4. Packet 輸出位置

C++ examples 會把 packet 存到：

```text
matlab/RX_data/<SPLIT>/Packet_*.bin
```

對應關係：

```text
SPLIT_6    -> matlab/RX_data/SPLIT6/
SPLIT_7_3  -> matlab/RX_data/SPLIT7_3/
SPLIT_7_2  -> matlab/RX_data/SPLIT7_2/
SPLIT_7_2x -> matlab/RX_data/SPLIT7_2x/
SPLIT_8    -> matlab/RX_data/SPLIT8/
```

目前 `writeBinaryFile()` 已經會自動建立資料夾，所以不需要手動 `mkdir -p`。

檢查 packet：

```bash
ls -lh matlab/RX_data/SPLIT7_2x/Packet_*.bin
hexdump -C -n 128 matlab/RX_data/SPLIT7_2x/Packet_0.bin
```

檢查是否全零：

```bash
for f in matlab/RX_data/SPLIT7_2x/Packet_*.bin; do
  printf '%s ' "$f"
  od -An -tx1 -v "$f" | tr -d ' \n' | grep -q '[1-9a-f]' && echo nonzero || echo allzero
done
```

## 5. 一鍵 MATLAB decode

自動選最新有 packet 的 split：

```bash
matlab -batch "cd('/home/lab609/HELIX_Project_My_Develope/matlab'); decode_latest"
```

指定 split：

```bash
matlab -batch "cd('/home/lab609/HELIX_Project_My_Develope/matlab'); decode_latest('SPLIT6')"

matlab -batch "cd('/home/lab609/HELIX_Project_My_Develope/matlab'); decode_latest('SPLIT7_2x')"
```

目前已整理且驗證：

```text
SPLIT6      -> split6_decoding.m
SPLIT7_2x   -> split7_2x_decoding.m
```

輸出位置：

```text
results/split6_matlab_decoder/
results/split7_2x_matlab_decoder/
```

查看 BER：

```bash
cat results/split6_matlab_decoder/BER_summary.txt
cat results/split7_2x_matlab_decoder/BER_summary.txt
```

`SPLIT7_2x` 也會輸出：

```text
constellation_packet_0.png
constellation_packet_1.png
...
```

## 6. Python raw sanity / ISAC 後處理

Python post-processing 不等於正式 5G decode。它適合：

```text
packet summary
raw waveform
raw spectrum
raw constellation quick look
未來 CE / CIR / Range-Doppler / micro-Doppler pipeline
```

直接看 legacy RX folder：

```bash
python3 post_processing/helix_post_process.py summary \
  --rx-dir matlab/RX_data/SPLIT7_2x \
  --split SPLIT7_2x
```

不需要 manifest，直接畫 raw sanity plot：

```bash
python3 post_processing/helix_post_process.py plots \
  --packet matlab/RX_data/SPLIT7_2x/Packet_0.bin \
  --split SPLIT7_2x \
  --kind all \
  --out-dir results/split7_2x_raw_plots
```

只畫 spectrum：

```bash
python3 post_processing/helix_post_process.py plots \
  --packet matlab/RX_data/SPLIT7_2x/Packet_0.bin \
  --split SPLIT7_2x \
  --kind spectrum \
  --out-dir results/split7_2x_raw_plots
```

只畫 waveform：

```bash
python3 post_processing/helix_post_process.py plots \
  --packet matlab/RX_data/SPLIT7_2x/Packet_0.bin \
  --split SPLIT7_2x \
  --kind waveform \
  --out-dir results/split7_2x_raw_plots
```

如果是 `experiment_runner` 產生的實驗資料，可以用 manifest：

```bash
python3 post_processing/helix_post_process.py summary \
  --manifest results/<run>/manifest.json

python3 post_processing/helix_post_process.py plots \
  --manifest results/<run>/manifest.json \
  --kind all
```

## 7. Manifest 是什麼，現在還需不需要？

`manifest.json` 是實驗紀錄檔，記錄：

```text
experiment name
rx_split / tx_split
modulation
N_RE / rate
packet file path
metadata
git state
```

目前結論：

```text
legacy examples:
  不需要手動補 manifest
  Python plots 可以直接用 --packet

experiment_runner:
  仍然建議使用 manifest
  適合正式可重現實驗

MATLAB BER / constellation:
  不依賴 manifest
  直接讀 matlab/RX_data/<SPLIT>/Packet_*.bin
```

## 8. 建議固定 SOP

### SPLIT6 baseline

0. 每次 host 重開機後，先跑第 1.1 節 performance tuning。

1. 在 `loopback_test.cpp` 設：

```cpp
uint8_t rx_split = SPLIT_6;
uint8_t tx_split = SPLIT_7_3;
```

2. 跑：

```bash
cd /home/lab609/HELIX_Project_My_Develope
cmake --build build --target loopback
rm -f matlab/RX_data/SPLIT6/Packet_*.bin
./build/loopback
ls -lh matlab/RX_data/SPLIT6/Packet_*.bin
matlab -batch "cd('/home/lab609/HELIX_Project_My_Develope/matlab'); decode_latest('SPLIT6')"
cat results/split6_matlab_decoder/BER_summary.txt
```

### SPLIT7_2x constellation / BER

0. 每次 host 重開機後，先跑第 1.1 節 performance tuning。

1. 在 `loopback_test.cpp` 設：

```cpp
uint8_t rx_split = SPLIT_7_2x;
uint8_t tx_split = SPLIT_7_2x;
```

2. 跑：

```bash
cd /home/lab609/HELIX_Project_My_Develope
cmake --build build --target loopback
rm -f matlab/RX_data/SPLIT7_2x/Packet_*.bin
./build/loopback
ls -lh matlab/RX_data/SPLIT7_2x/Packet_*.bin
matlab -batch "cd('/home/lab609/HELIX_Project_My_Develope/matlab'); decode_latest('SPLIT7_2x')"
cat results/split7_2x_matlab_decoder/BER_summary.txt
```

3. 看 constellation：

```text
results/split7_2x_matlab_decoder/constellation_packet_*.png
```

## 9. 下一階段 TODO

為了達成 5 種 split 都能跑出正確且對應的結果，還需要：

```text
1. 整理 split7_3_decoding.m
   - 修正 TX reference .mat 路徑
   - 修正 RX folder 路徑
   - 自動偵測 Packet_*.bin
   - 輸出 BER_summary.txt

2. 整理 split_7_2_decoding.m
   - 目前仍指向 SPLIT6，需修正
   - 需要確認 packet format / valid flag / equalization 流程

3. 整理 split8_decoding.m
   - 修正 TX reference .mat 路徑
   - 修正 RX folder 路徑
   - 自動輸出 BER summary

4. 讓 loopback_test.cpp 可以用 CLI 指定 split
   - 未來不要每次手動改 C++
   - 例如 ./build/loopback --rx-split 7.2x --tx-split 7.2x

5. 將 experiment_runner 與 MATLAB decoder 串起來
   - runner 產生 manifest
   - decode_latest 或新工具讀 manifest 後自動 decode
```

目前最可靠的實驗證據：

```text
SPLIT6 BER baseline: verified
SPLIT7_2x equalized constellation + BER: verified
SPLIT7_3 / SPLIT7_2 / SPLIT8: capture path supported, formal decoder pending
```
