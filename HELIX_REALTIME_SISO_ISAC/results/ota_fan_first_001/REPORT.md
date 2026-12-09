# V3 OTA 風扇首測準備與 conducted 對照

12/09 實機 conducted A、B 的 **202 個完整 SENSE aperture** 通過全 grid 分析。未採集風扇 OTA 樣本。兩場 raw 的非零 Doppler 能量已有差異，日後應用同一次開機、同位置的風扇關／開場比較。 [操作卡](../../runbooks/p3_p0/OTA_FAN_FIRST.md) · [比較圖](nonzero_doppler.png) · [逐 burst 數值與輸入 SHA](energy.json)

## 同次開機與保留量

沿用獨立 V3 入口及原有 gate、K1、人工授權與 native 預留、期限、STOP。實機參數為 `--ota --boot-dir "$L"`。Host 在授權題核對當次 conducted S4 的終態，並請操作者確認其後持續供電、RF 停止後才換接雙 VERT2450。收據記 PHYSICAL_OTA、外接衰減 0 dB、已接天線及無放大器；空中路損未知。現有 V3 native 明確要求 conducted/10 dB/無天線，因此另從原 V3 Host 配方編出 OTA 版本，輸出在 `demo_prep_003/native_ota`，兩種接線各用自己的 Host build。Shim 使用同一 OTA 執行檔的 offline 入口。OTA dashboard 保留原始 live RD；無 OTA 靜態 leakage 參考時，極性記成無法判定。本文的 full-grid 處理獨立於 live DMRS 圖。

每次 SENSE 有 16 × 97,440 = **1,559,040 B** raw。120 s 不續期最多 120 次，共 **187,084,800 B（178.42 MiB）**。12/08 無相機場的 Burst_180 加同次 map 約 1,783,198 B；照此推算 120 次約 **204 MiB**，另加 Host 共用紀錄。pcap 的 grid payload 約 **190 MiB**（每次一份 TX、16 份 RX），另有協定標頭與控制包。以 **約 0.4–0.5 GiB／無相機場**安排，兩場再另留 gate、UART 與餘裕。`--disk-mib 2048` 是容量上限；`--ota` 下全部 SENSE raw 與 stamp 留在原場內，磁碟不足仍會以 DISK_LIMIT 收尾。`--keep` 控制 COMM 的保留數。只預留、未完成的 burst 與缺少 RX 窗的 burst 在分析分母中分別註明。

## Doppler、range 與風扇幾何

4.900 GHz 的波長約 0.06118 m。每個 slot 為 123,776 / 245,760,000 = **503.646 µs**。16-slot FFT 的格距 **124.095 Hz**，無模糊區間 **[−992.761, +992.761) Hz**；實際有號中心在 −8 至 +7 個 bin。每個 burst 的 16 個 slot 獨立形成一張 RD，跨 burst 不拼接慢時間。52.2 MHz 的等效單站距離解析度 c/(2B) = **2.872 m**。天線相距 0.13 m、扇心距天線對約 1 m 時，經扇葉的路徑與直達路徑換算出的半程差約 0.94 m，預期落在同一解析單元。格點邊界、多徑與固定群延遲可使能量跨到鄰格；應看 Doppler 及全 range 的結果，絕對 range bin 不能直接當成距離讀值。

葉尖速度 v = 2πr × RPM / 60。雙天線的 Doppler 是速度在 TX、RX 視線上的投影之和除以波長；小基線時以 2v/λ 作最大幅值估算，斜視、扇軸朝向及葉尖方位會降低投影。以 Air King 9102 的 12 吋葉徑（r = 0.1524 m）作參考，低／中／高 1,090／1,300／1,450 RPM 對應葉尖 **17.40／20.75／23.14 m/s**，最大 **569／678／756 Hz**，均在量程內。超過 **30.37 m/s 徑向速度**才越過 Nyquist；同廠 16 吋、1,545 RPM 例子在最大投影可到 **1,075 Hz**，正頻率會折回約 **−911 Hz**。場內應以實際葉尖貼箔半徑、轉速與視角代入。葉尖鋁箔增加反射，但偵測仍受直通、幾何與窗間相位穩定度影響。 [Air King 葉徑與三檔轉速規格](https://www.airkinglimited.com/product/commercial-grade-table-fans/)

## 離線方法

程式讀取兩個 run。每個 SENSE 核對 frame101 TX SHA、整包及逐窗 IQ SHA、stamp census、seq、tick 與 16 個完整窗。從 I0/I1/Q0/Q1 little-endian int16 還原 1,740 × 14 頻域 grid，TX /16,384、RX /1,024。逐 slot 對每個子載波以 Σ conj(X)Y / Σ |X|² 合併 14 個符號，有能量的已知 RE 都參與。對子載波 IFFT 後，在同一 burst、同一 range bin 扣除 16 個複數 slot 的平均，再作 16 點矩形窗 FFT /16。保留有號頻率；零頻排除，功率用線性值跨 burst 平均再換 dB。各場共用尺度，未逐張按峰值正規化、相位對齊或極性校正。

圖左為所有 range bin 的非零 Doppler 功率譜，圖右是 baseline 的未去雜波靜態功率選出的最強 bin，關／開固定用該 bin。JSON 附完整分母、排除原因、每個 burst 的非零能量與原始 SHA。相位或 AGC 跳變也會留下非零頻能量，故保留風扇關的底噪對照；同一場的各個 burst 不當作獨立開機重複。

| 12/09 實機 conducted | SENSE 總數 | 納入 | 全 range 非零能量 | 固定 bin 4 非零能量 |
|---|---:|---:|---:|---:|
| A，BOOT01 | 145 | 145 | 3.01425 × 10⁻⁴ | 2.90174 × 10⁻⁵ |
| B，BOOT02 | 59 | 57 | 4.03450 × 10⁻⁴ | 2.88305 × 10⁻⁵ |

B/A 全 range **+1.266 dB**、固定 bin **−0.028 dB**。B 的 SENSE_0132、0173 有 16 個 stamp，分別只有 12、13 份 IQ，均列入排除清單。兩場各剩 8 個 SENSE raw pack；其餘從各自的歷史 pcap 擷取，依既有索引的 SHA 及順序重組並驗證，全程只使用暫存空間。實際 OTA 分析直接要求 run 中有 raw。 [分析程式](../../scripts/ota-fan-rd)

在子專案根目錄重現，最後一個位置參數用新的分析目錄。

```bash
PY=/home/lab609/.venv/bin/python3
A=results/tdm3_phone_day_p3_lab_20261209_P3PDUA_boot1_1796814906699787335
B=results/tdm3_phone_day_p3_lab_20261209_P3PDUA_boot2_1796815572549795194
"$PY" -B scripts/ota-fan-rd "$A" "$B" results/ota_fan_conducted_repeat --conducted-check \
  --conducted-pcaps results/p3_lab_20261209_P3PDUA_boot1/control.pcap results/p3_lab_20261209_P3PDUA_boot2/control.pcap
```

## 零 RF 驗收

既有真實 gate、K1 與 S4 收據通過 Host 授權邏輯的記憶體測試；拒絕換線題、BOOTSESSION 不同均被拒絕。測試攔截授權檔的寫入。原 conducted 授權題與額度回歸通過。首次在沙箱內開 loopback socket 被拒絕，改在允許 localhost 的環境實跑，未指定實體 boot 目錄。15 s 無相機 shim 場取得 15 RD；25 s 使用同一份 JPEG producer、`--keep 1` 實跑，10 個完整 SENSE 的 raw 與 stamp 全部保留（160 窗），10 張 JPEG，9 組 COMM 已輪替。最後還有一個 SENSE 預留；native 的 20 次 trigger／20 個完成 burst 只對應 10 SENSE、10 COMM。兩場均 SECONDS_LIMIT，RX 已關，cleanup_error 空，emulator 的 rf_operations=0。實體 OTA 路徑與風扇開關差異待上板量測。 [乾跑收據摘要](DRY_RUN.json) · [OTA Host 建置收據](HOST_BUILD.json)
