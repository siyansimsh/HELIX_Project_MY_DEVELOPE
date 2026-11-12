# 實際架構與證據邊界

## 目前可執行的 Host 管線

```text
手機／平板 HTTPS getUserMedia
  → Camera Preview（本地 video）
  → POST JPEG + source/frame identity + camera clocks
  → CameraIngress → canonical HLXJPG01 / HLXAPPV1 TB spool
  → prepare-camera-frame → 既有 canonical QPSK encoder → TX plan
                                                    RF adapter 尚未接上

明確指定的歷史 _004 結果收據
  → archive / decode summary / CRC / TB / raw SHA / DMRS MAT 數值同源核對
  → 不可變 SavedObservation
  → 三個獨立 bounded queue（各 2 筆，滿時丟最舊並計數）
       ├─ communication → RX JPEG → Browser img.onload identity receipt
       ├─ visualization → RX resource-grid magnitude / waterfall / CFR
       └─ sensing → UNQUALIFIED（缺 RF time / epoch，不輸出實測 RD）
```

`decode-saved` 額外以既有 `matlab/helix_isac_stream_worker.m` 對 saved RF 建立新 job、新 archive、新 output、ACK 與正常退出收據，產生可供同一 Dashboard 匯入的 `REPLAY_MANIFEST.json`。worker 原契約為一次初始化、1..12 個有限 job；目前不是無限 decoder。

`import-native` 將已完成 loopback session 的 config／TX reservation／peer／raw 綁成 capture input，`decode-capture` 使用同一 controller 做新鮮 MATLAB 解碼；經 CRC 的 received TB 才進 canonical frame assembler，完成 JPEG 具有每個 fragment 的來源。Dashboard 依 manifest 顯示 SYNTHETIC UDP LOOPBACK；兩張完成影格已有同批次 Chrome onload 證據。詳見 [CAPTURE_STREAM_CONTRACT.md](CAPTURE_STREAM_CONTRACT.md)。這條路目前讀已保存的 native capture，尚未與 acquisition 同時運行。

多 TB Camera job 已接通：每個 waveform／TB 分別對應 native grid 與 decoder job，保留原 P0 index；兩張 3-TB JPEG 的 6 次新鮮 CRC 解碼／重組／桌面及窄螢幕 onload 通過。flattened TB 上限為12；長期 runtime／跨 TB `nrDLSCHDecoder` 物件重用仍待完成。fanout 的 LatestQueue 在完成 upstream frame validation 之後，不能把可視化或 pending event 的 queue drop 當成 native raw loss。

Controller現已抽為`FiniteDecoderSession`：worker READY後才逐筆stage raw／publish job，最多2筆未消費；collect驗證後才ACK，stop保留未提交／未消費分母。新增僅synthetic UDP的static stream plan，允許先READY再接新native grid；credits在P3-complete後回壓owner，第一張JPEG先於最後capture的因果證據與雙actor stop已通過。final manifest仍需native／peer正常收尾與完整capture reconciliation。詳見 [STREAM_OVERLAP.md](STREAM_OVERLAP.md)。

`DashboardService` 可先啟動 HTTP／Chrome，再將 capture 期間已驗證的 observations 非阻塞送入上述三 queue。`live_dashboard_001` 四張／12 TB synthetic run 的第一張 browser onload 早於最後 capture，4張皆有同批次 fragment binding；renderer 被持續阻擋時仍完成12筆 acquisition／decode。該run的Camera preview／upload是另一路canvas，未進TX；三actor stop與116項回歸見 [REALTIME_DASHBOARD.md](REALTIME_DASHBOARD.md)。

後續runtime路徑已接實際Camera HTTP ingress：`CameraIngress.take_pending()` → `RuntimeEncoderSession` → `RuntimeLedger`／`TX_i.json` → native dynamic owner → `FiniteDecoderSession` runtime admission → Dashboard。所有owner READY時沒有Camera payload或measured TX；之後才開始Chrome合成來源。原多TB9 CRC／3 onload及單TB6 decoded／5 onload分開保存，DSP不變IPC overlay見 [RUNTIME_CAMERA_TX.md](RUNTIME_CAMERA_TX.md)。

共用`RuntimeCoordinator`現已同時供CLI service與QA callbacks使用；CLI supervisor先登記後啟動workers，status保存啟動階段，stop短鎖發布請求後鎖外等待，支持startup pause與fresh namespace恢復。HTTP(S)在native ready後才開始接Camera；完成有限輸入後進MONITORING，preview upload與RX freshness保持獨立。真正getUserMedia／capture／upload UI以Chrome假裝置完成6 CRC／6 onload，Host本機／自身LAN IP的CA／SAN／角色檢查通過，沒有實體手機或RF資格。onload另有1024筆有界ledger，不受256筆一般event ring擠出；並發callback使用自己的request identity。最新148項回歸見 [RUNTIME_SERVICE.md](RUNTIME_SERVICE.md)。

`encode-camera-batch` 使用隔離 MATLAB wrapper，在同一 process 呼叫既有 `helix_host_backend::prepare`，不複製 encoder。兩張本輪 browser 合成 camera frame 已通過，首張與原 canonical 入口 waveform 逐 byte 相同、第二張不同。canonical encode 耗時約 4.930 s／39.6 ms（首張含 toolbox/JIT 暖機，未含 MATLAB process startup）；Host job→verified 約 4.979 s／55.6 ms。這不是 live fps，profile load／nrDLSCH 建立仍在每個 canonical job/TB 中。

Browser 經帶 viewer token 的 HTTP polling 取得快照，Camera upload 使用獨立 token。網頁 rendering 與 acquisition fanout 不在同一 thread。HTTP 同時最多 16 個 handler、socket timeout 5 秒。每個 worker queue 2 筆、waterfall 48 列、記憶體事件 256 筆、display identity 1024 筆。Camera pending queue 2 張、最多 4 個 source、20 fps ingress 上限，每 session 上限 256 張／64 MiB JPEG（TB 與 metadata 另計）。滿額拒絕並停止 browser upload，不默默刪實驗資料。

Camera 的原始 `camera_frame_id` 與 `source_id` 分開保存；Host 每 session 配發不重複的 wire `frame_id`，避免不同相機都從 frame 0／1 開始而混合片段。舊收據維持原值，不追溯修改。

## 格式與座標

- raw：97,440 bytes，LE int16 `I0 I1 Q0 Q1`，除以 1024，column-major 還原 `1740 × 14`。沿用有 SHA pin 的 CanonicalReaders，未另寫 raw／MAT parser。
- magnitude：14 symbols 的 `mean(|Y|²)`，每 6 個 subcarriers 平均成 290 點，再用 `10 log10`。是相對 resource-grid 數值，非 ADC IQ、dBFS 或校準 dBm。
- frequency：以 active grid 中心為參考的相對 MHz；絕對 DC／carrier bin mapping 尚未另外合格。
- CFR：同一 raw 的 symbol 2、580 個 `Y/X_DMRS`；Python 用 MAT 中實際 reference 重新數值核對。實際 indices `[0,1,6,7,...,1734,1735]`，差分為 1、5。不能把它當 580 點等間距頻率或時間樣本。
- waterfall 縱軸是 Host 資料 event 順序，不是 RF slow-time。`--repeat` 不增加 unique historical acquisition，重複同一影格不刷新 RX freshness。

## RD 演算法與資格

`sensing/range_doppler.py` 已有 synthetic 驗證的 sparse CFR scatter、static mean removal、Hann window、range IFFT、Doppler FFT 與座標。先把 pilot 放回真實 1740 個子載波位置，其餘為零，保留 sparse-mask point-spread function。輸出的約 2.872 m 是 `c/(2·1740·30 kHz)` 的 bin spacing，不能直接稱實際 range resolution；稀疏 pilot 與 Hann 會形成旁瓣／grating lobes，尚無 leakage／cable delay 校準。

慢時間只接受共同 RF clock 的整數 ticks、固定 tick rate、連續 sequence、同一 phase epoch／來源及至少 16 筆 CFR。缺 grid、不等間隔、epoch 改變或沒有 reviewed qualification 時拒絕輸出 Doppler Hz。qualification 的 `inputs` 綁每筆 acquisition/raw SHA，另需 `rf_time_observed`、`sync_cfo_cpe_nco_reviewed`，並與 source、clock、epoch 相符。此檔是外部經審查的量測資格聲明，程式不能自行證明它的物理真實性；現有 `_004` 無此資格，pipeline 固定 N/A。

`delay_s = r/(Ngrid·30 kHz)`；`fD = fftshift(fftfreq(Nslow, tick_step/tick_hz))`。觀測 aperture 是 `(Nslow-1)·dt`，FFT period 為 `Nslow·dt`；不得混用。IFFT 先 `/Ngrid`，再依實際 pilot Hann 權重校正；Doppler FFT 除 slow-time Hann 權重總和。仍為相對幅度。

## 持續 RF 所缺的契約

`lib/streamer.cpp::transmit(vector)` 一次 triggerTX 可送 total bytes，但 P3 固定 12,180 words／97,440 bytes 完整 grid，原契約只接受 priming＋measured、每框 123,776 RFDC beats；4-bit counter 的 Host gate 拒絕第三框。vector API 不等於 P3 多框資格。

`receive(vector)` 逐 slot 呼叫 `recv_exact_datagrams(97440)`；`fpga/IP_REPO/stream_manager_1_0/hdl/packet_fragmentation.v` 依整次 transfer/MSS fragment，不按 grid 重開 UDP。N=2 合計 194,880 bytes，23 個 8192-B 包＋6464-B 尾包，第一個 grid 邊界落在第 12 包內。沿用 `FiniteTransferCollector` 可在 Host 先收整個 transfer 再切 grid，但 wire 沒有 sequence、sample counter 或 epoch，完整長度不能保證 live ordering/phase。saved SHA 可驗證重排；未知的 live RX 不能套用預知 RX SHA 來假裝偵測重排。

`fast_coordinator.py::attempt` 每 chunk 啟動 child；`run_chunk.py`／native runner 每次 init/config／priming／receive／E1／cleanup。`capture_lease` 在 parent 持有並傳入 child FD；重構須延續排他與 fault gate，不得另開競爭 receiver。RFDC/NCO/reset reuse 尚無合格契約。

## 時鐘與安全停止

Camera 的 `Date.now`／`performance.now`、Python Host monotonic、MATLAB process-local nanoTime、RF ticks、Browser display clock 分開。伺服器收到 onload 是 Host receipt time，非實際 RF→Browser latency。

本入口沒有 RF control endpoint。Host stop 透過 owned session 的 STOP_REQUEST，MATLAB 透過 ABORT；記錄 PID、Linux start ticks 與 boot ID，拒絕對相同 PID 的別個程序動作。期限內不能證明退出則記 UNKNOWN，不 force-kill。這不構成板卡停止／類比 RF 靜音證據。
