# 同卡單變量 A/B 草案

現場請使用新版入口與明確的 suffix。以下 001 命令是 12/03 的歷史版本。[P3PD／P3PDU／P3PDUA 操作指令](../../runbooks/p3_p0/AGC_AB.md)

**優先測 AGC。** A 用原始 0x80000320，B 保持啟用、只改 Vref 到 512（0x80000200），A′ 回 0x80000320。模型中 ADC RMS 85、雜訊 15 的同一輸入在這個 B 值恢復開窗；直接 bypass 在同一點仍因幅度過低而漏窗，所以把 bypass 放在第二個獨立比較。這個 bitstream 沒有任意固定數位增益的 CSR。三輪都用 K1 對應的 P3PD、同一個 frame101、外部 10 dB、N=16。每一輪都需要操作者新的 RF 授權。工具為本報告目錄的實驗版，已對 localhost shim 驗證。[AGC RTL、定點與資料](REPORT.md) · [Host 測試收據](HOST_TEST.json)

| 輪次 | 唯一變因 | 預期讀回 | 判讀 |
|---|---|---|---|
| A | 啟用 AGC，Vref 800 | AGC 0x80000320，兩路 DSA raw 0x1B | 記錄開窗與交付 raw 各自分母 16，保留所有漏窗及失敗 |
| B | 保持啟用，只改 Vref 至 512（0x80000200） | DSA raw 0x1B；退出時 AGC 0x80000320 | 若 512 改善，可檢查工作點跨過增益正負邊界的預測；若惡化，檢查小振幅量化。單獨再與 A 對照 |
| A′ | 回原值，獨立授權 | 同 A | 若三輪本身有變異，分開報各輪與重複 A/B 配對，不合併成一次 PASS |
| B′，選做 | bypass | AGC 0x00000320，兩路 DSA raw 0x1B | 若 B 改善且 A′ 復現，支持動態增益介入。若 B 全漏，可能是 1× 位準過低。以單輪 16/16 推論因果仍不夠 |
| D，另外的 A/B | 固定 AGC 0x80000320，只增加內部 DSA 至 3 dB | 兩路 raw 0x18；退出時 0x1B | 若 ADC 內部底噪主導，SNR 傾向下降；若改善，查過載／AGC 工作點。固定干擾與訊號等比時 EVM 可近似不變。這組不要和 AGC B 輪合併 |

可先做下列環境設定。K1 範例只適用於對應的卡與 boot 紀錄，換卡或重開機要使用實際 boot 身分。保存 UART、pcap；確認當次板卡獨占、conducted 與 10 dB 衰減且沒有天線或放大器。以下命令未在板上執行。

```bash
cd /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC
PY=/home/lab609/.venv/bin/python3
P="$PWD/results/p3pd_snr_pss_model_001"
K1="$PWD/results/p3_lab_20261203_P3PD_001/put_K1.json"
W="$PWD/results/p3_replay_test_003/inputs/frame101_Waveform_0.bin"
R=$(mktemp -d "$PWD/results/p3pd_agc_ab_XXXXXXXX")
sha256sum "$P/host/p3_continuous_session" "$W"
```

以下是一輪。先設定真實的 BOOTSESSION 並取得該輪授權。每次選一列，使用新的 TAG。A′ 可用 TAG=A2。計畫中的 D 輪才用 D=3。授權 JSON 的 adc2_dsa_db 是衰減的物理 dB，agc_word 是硬體的完整 32-bit 控制字。

```bash
TAG=A
D=0
G=0x80000320
RID="P3PD_${BOOTSESSION:?請設定現場確認的BOOTSESSION}_${TAG}_${R##*_}"
"$PY" -B "$P/host/p3-session-ab" authorize \
  --output "$R/${TAG}_AUTH.json" --run-id "$RID" --session-id "$BOOTSESSION" \
  --operator "$USER" --card-readback "$K1" --max-seconds 60 --max-grids 16 \
  --replay-copies 16 --adc2-dsa-db "$D" --agc-word "$G"
```

授權後才執行該輪一次。S4 模式只做一次上傳、一次有限 replay/drain，沒有 priming 或自動重試。每輪的實際 CONFIG 均含這兩個參數。B 輪重新從設定 TAG=B、D=0、G=0x80000200 開始。

```bash
"$PY" -B "$P/host/p3-session-ab" run --run-dir "$R/$TAG" --build "$P/host" \
  --authorization "$R/${TAG}_AUTH.json" --run-id "$RID" --grids 16 --max-seconds 60 \
  --replay-copies 16 --waveform "$W"
("$PY" -B "$P/pilot_ab.py" --run-dir "$R/$TAG") > "$R/$TAG/SNR_AB_SUMMARY.json"
cat "$R/$TAG/SNR_AB_SUMMARY.json"
```

Host 持有原 session command manager。在既有 preflight 後、第一次 trigger 之前，讀兩次 ADC2 的 0xB00DC244/248 和 AGC 0xB0016000，檢查原值。AGC 寫後雙讀。DSA 若要變更，兩個 staging 寫入同一碼並雙讀，以 0xB00DC254 bit0 發出 update，再雙讀兩個 staging。這是 CSR 與更新請求的證據，類比增益變化可用量測確認。結束和例外清理都先停止後續 trigger、關 RX，驗 ISR，再恢復並雙讀原值。主機斷電、強制 kill 或通訊失聯時無法保證軟體還原，還原欄位為 UNKNOWN 就停止該次比較。[Host 入口](host/p3_session_main.cpp) · [寫入程序](dsa_pair.hpp)

每輪核對 DONE32 差 16、兩路 converter ISR 的 bit2/3、AGC 原值／設定值／還原值、DSA raw 設定及還原、FIFO lost、時戳槽位置、完整 raw 數、每窗 DMRS SNR 與窄帶殘差。保留 run receipt、每窗 Grid/Packet、UART 和 pcap。乾淨的 PARTIAL 可以算 PSS 開窗率；FAULT 若有未配對 stamp，收包率與開窗率分列，保留 UNKNOWN 直到 FIFO 或 pcap 證據能辨識。所有中斷都保留原分母。

**停止條件。** 任一 ISR 0xB00DC208/210 的 bit2（over-voltage）或 bit3（over-range）置位、原值或還原雙讀不一致、任何新 fault／遺失、RX 沒有關閉，停止下一輪。無人為清除 ISR。單次 burst 在 N=16 自停；操作者可使用該輪的 STOP_REQUEST.json 或 Ctrl-C，必要時斷電。兩次 ISR 快照無法排除所有瞬態。AGC 後級若 16-bit 回繞也可能沒有 ADC 過量程旗標，若另有前後端向量看到削頂／回繞，停止增加振幅或 Vref。實際 0 dB 已到下限，無任何 DSA 下調步階。DSA 加衰減不會降低 SMA 接頭實際入射功率。
