# HELIX Direct-RF 後續研究規劃（MP4 Demo + OFDM Sensing）

> 本文件整理目前與 ChatGPT 討論後的研究方向，作為後續與 Codex 協作開發的設計基礎。

---

# 一、目前研究進度

## OTA

目前 OTA 實驗已接近收尾。

目前已完成：

- 多組 modulation / code rate / parameter sweep
- 多種 OTA 配置測試
- 已開始收斂各種參數配置
- 預計挑選一組最穩定的 configuration 作為最終 Demo

目標：

> 不再無限制做 parameter sweep，而是固定一組穩定配置作為之後所有實驗（MP4、Sensing）的 baseline。

---

# 二、老師要求的最終 Demo

目前至少有兩個 Demo 目標。

## Demo 1：MP4 傳輸

老師希望：

```
MP4
↓
HELIX
↓
RX
↓
成功播放影片
```

目的：

證明 HELIX 平台真的可以傳輸實際應用資料，而不是只有 BER 測試。

---

## Demo 2：Sensing (Micro-Doppler)

利用目前 Direct-RF OTA 平台完成：

```
固定風扇 / 螺旋槳
↓
OFDM sensing
↓
Micro-Doppler
```

目的：

展示 HELIX 已經從 Communication Platform 延伸成 ISAC Platform。

---

# 三、Sensing 方法討論

## 不採用第一版 Chirp Radar

另一組使用創未來 SDR：

```
TX Chirp
RX Chirp
Range FFT
Doppler FFT
Micro-Doppler
```

但目前 HELIX 並沒有支援：

- chirp waveform
- radar processing chain
- matched filter
- range FFT
- streaming pipeline

重新開發成本太高。

因此：

第一版不建議走 Chirp Radar。

---

# 四、第一版 Sensing Method

目前決定：

直接利用 HELIX 現有 OFDM waveform。

流程：

```
OFDM TX
↓

OTA

↓

RX

↓

DM-RS / Pilot

↓

Channel Estimation

↓

Repeated CFR Capture

↓

Slow-time Matrix

↓

Clutter Removal

↓

Phase Alignment

↓

STFT

↓

Micro-Doppler Spectrogram
```

也就是：

利用 Channel Frequency Response (CFR)

建立：

```
H(subcarrier, time)
```

再利用 slow-time 做 STFT。

---

# 五、HELIX 已經具備的能力

目前 baseline 已完成：

- OFDM TX
- OFDM RX
- Direct-RF
- OTA
- Channel Estimation
- Pilot
- DM-RS
- Synchronization
- BER Analysis
- SNR Analysis

因此：

目前距離 Sensing 最大差距：

> 幾乎只剩 Host Side Software Pipeline。

不用重新設計 FPGA。

不用重新設計 RF。

---

# 六、Sensing 需要新增功能

需要新增：

1.

Repeated CFR Capture

例如：

```
Packet1
Packet2
Packet3
...
PacketN
```

每包取得：

```
H[k]
```

形成：

```
H(time, subcarrier)
```

---

2.

Static Clutter Removal

例如：

```
H'

=
H

-

mean(H)
```

---

3.

Packet-to-Packet Phase Alignment

避免：

Common Phase Error

造成假 Doppler。

---

4.

Slow-time STFT

產生：

Micro-Doppler Spectrogram

---

5.

未來可增加：

Sliding Window

Continuous Update

形成：

近即時 Spectrogram。

---

# 七、第一版 Sensing Demo

只需要：

Case1

Fan OFF

Case2

Fan Low Speed

Case3

Fan High Speed

比較：

- Spectrogram
- Doppler Spread
- Frequency Shift

即可。

不用一開始：

- GUI
- Real-time ADC Streaming
- Target Tracking

---

# 八、MP4 Demo 討論

## 不拆解 MP4

MP4 內包含：

- Video
- Audio
- Metadata

HELIX 不需要理解：

- H264
- AAC
- MPEG

全部：

當 Binary Data 即可。

流程：

```
MP4

↓

Bytes

↓

Chunk

↓

HELIX

↓

Chunk

↓

Reassemble

↓

MP4
```

播放器自然會解碼：

- Video
- Audio

---

## 第一版 MP4

先完成：

```
Original.mp4

↓

HELIX

↓

Reconstructed.mp4

↓

成功播放
```

即可。

不用：

- Streaming
- RTP
- TCP
- 即時播放

---

## Chunk Header

建議：

```
Magic

File ID

Chunk Index

Total Chunk

Payload Size

File Size

CRC
```

---

## Demo 驗證方式

1.

播放影片

```
vlc reconstructed.mp4
```

即可。

---

2.

SHA256

```
sha256(original)

==

sha256(reconstructed)
```

完全一致。

代表：

所有 Bytes

完全一致。

---

3.

ffprobe

確認：

```
Video Stream

Audio Stream
```

皆存在。

---

# 九、Audio 是否一定要播放？

目前實驗室電腦沒有喇叭。

討論結果：

Audio 不一定需要真的播放。

理由：

若：

SHA256

一致，

表示：

Audio

Video

Metadata

全部完全一致。

因此：

播放器有沒有播出聲音，

只是：

Demo 設備問題，

不是：

HELIX 是否成功傳輸。

正式 Demo：

即使只有畫面，

只要：

- SHA256 相同
- ffprobe 可看到 Audio Track
- MP4 可正常播放

即可證明：

Audio 也成功傳輸。

---

# 十、整體開發優先順序

目前建議：

## 第一階段

OTA 收尾

固定最穩 Configuration。

---

## 第二階段

MP4 Host Prototype

完成：

Chunk

Reassemble

File Integrity。

---

## 第三階段

HELIX Wireline MP4

---

## 第四階段

HELIX OTA MP4

---

## 第五階段

Repeated CFR Capture

---

## 第六階段

Offline Micro-Doppler

---

## 第七階段

Continuous Spectrogram

(若時間允許)

---

# 十一、論文故事線

最後希望形成：

```
HELIX Platform

↓

Direct-RF

↓

OTA Communication

↓

Stable Configuration

↓

MP4 Binary Transmission Demo

↓

OFDM Sensing

↓

Repeated CFR

↓

Micro-Doppler

↓

Communication + Sensing Platform
```

而不是：

只有 BER Demo。

希望最後論文能完整展示：

> 將 HELIX Direct-RF 平台成功延伸成可進行 Communication 與 OFDM-based Sensing 的 ISAC Experimental Platform。