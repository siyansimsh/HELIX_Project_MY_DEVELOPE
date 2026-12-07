# V2.1 conducted demo 上板步驟

1. 依 [V2 上板流程](../demo_prep_002/RUNBOOK.md) 完成當次 BOOTSESSION、K1、boot_gate PASS、獨占、UART、pcap 與網路檢查。接線維持 DAC → 10 dB → ADC、無天線或放大器。保留既有完整 pcap 參數。資格測試與本場 RF 分別授權。
2. 三個終端使用同一子專案及全新輸出目錄。令 `L` 指向這次實際的 boot 目錄，包含 `put_K1.json` 和 `BOOT_GATE/BOOT_GATE.json`。先在終端一設定下列變數，把當次 **R 的完整值**複製給另兩個終端。

```bash
cd /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC
export OPENBLAS_NUM_THREADS=1
PY=/home/lab609/.venv/bin/python3
D="$PWD/results/demo_prep_002b"
R="$PWD/results/tdm21_$(date +%Y%m%d_%H%M%S)"
echo "$R"
sha256sum "$D/native/p3_continuous_session"
```

3. 核對 Host SHA-256 為 `550d2de7b54a860ccbc5bf91098e192ac005f92269c7f06cd0886ab593aac215`。終端二可先啟動只讀 dashboard。終端三可先啟動檔案 producer。下例選兩張不同的小 JPEG，每張可裝入一個 TB。也可改用現場授權的瀏覽器相機。controller 列印 ingress 網址後，用當場 camera token 配對。瀏覽器先送一份預覽，再等待 READY。期間保持本地預覽。檔案 producer 自動提交預覽。

```bash
"$PY" -B "$D/viewer.py" "$R" --port 8765
```

```bash
"$PY" -B "$D/producer.py" "$R" --wait-taken --interval 0.1 \
  "$PWD/results/demo_prep_002/mixed30_final/fixtures/000.jpg" \
  "$PWD/results/demo_prep_002/mixed30_final/fixtures/001.jpg"
```

4. 終端一執行短場。MATLAB 暖機與預覽完成後回答原有的逐項 RF 授權問題。Host 建立原始期限及 native session，發布 `CAMERA_READY.json`。正式來源此時才進入 encoder 佇列。等第一張正式影像會消耗原來的秒數。STOP、Ctrl-C、四個授權上限都沿用原流程。

```bash
"$PY" -B "$D/demo.py" "$R" --boot-dir "$L" --cycles 2 --windows 16 \
  --sensing-per-frame 1 --max-sense 2 --max-tbs 2 --max-grids 36 \
  --max-seconds 60 --camera-wait 60
```

5. 短場正常時應收到兩張 CRC 通過且 SHA 對得上的 JPEG、兩張 RD，DONE32 依序 16、18、34、36，一次初始化，RX 最終關閉。每個已發布 burst 有 `raw/iq.bin`、`Grid.index.json`、`BURST.json`。核對 seq、tick、lost、raw SHA、終態及 dashboard。若時間先到，保存實際分母與終止原因。多出 stamp、DONE32 不符或來源錯配時原生流程停止整場，保留未配對 raw，不消耗下一 burst。STOP 可用 Ctrl-C，或另一終端執行 `touch "$R/STOP_REQUEST.json"`。需立即停止 RF 時由在場操作者斷電。
6. 短場通過後，另建 R 並取得新授權。30 張使用 `--cycles 30 --max-sense 30 --max-tbs 30 --max-grids 540`，其餘沿用，秒數必須明確授權且不超過當次上限。120 s 場展示實際可交付的張數。若要求必須傳滿 30 張，依暖態 p95 加上 encoder 首張及收尾時間估算，再由現場操作者決定可授權的秒數。檔案 producer 可將最後兩個引數改成 `"$PWD"/results/demo_prep_002/mixed30_final/fixtures/*.jpg`。實拍要追求新鮮畫面可用原相機連續送圖。要逐檔比對則使用 `--wait-taken`。
7. 保存 `TDM_RECEIPT.json` 所列效能檔案、整份 session、原始 pcap 與 UART。以第 2 張 JPEG 發布到最後一次發布的相鄰週期計算平均與 p95。短場只驗證功能。跨版本控制相同 JPEG、相同波形與授權上限。若需退回，先結束本場，再以新 R 與新授權執行原 [V2 入口](../demo_prep_002/RUNBOOK.md)。

## 既有分析器讀取 packed IQ

在空白目的目錄展開相容副本，會驗證容器、每窗位址、長度、順序與 SHA，再重建 Packet 和 Grid。正式資料留在原 session。

```bash
"$PY" -B "$D/packed.py" "$R/p3_run/Burst_1" "$R/export_first_sense"
"$PY" -B runbooks/p3_p0/check_agc_polarity.py "$R/export_first_sense" \
  --windows 16 --output "$R/first_sense_polarity.json"
```

boot_gate 本身照原版對獨立 S4 做資格判定。若離線分析單一已具 S4 config、claim 和 observer 的封存資料，`packed.py --engine` 可還原其 `engine/raw` 配置。TDM 的感測 burst 並無獨立的 S4 授權身分。

收尾可從已封存的三個 trace 匯出一份逐輪、逐 burst 表。此步只讀收據，輸出檔需使用新名稱。prepare／commit 等區間可以包含 fsync。worker 只比較自身的起訖時間。

```bash
"$PY" -B "$D/profile_session.py" "$R" "$R/PERF_BREAKDOWN.json"
```
