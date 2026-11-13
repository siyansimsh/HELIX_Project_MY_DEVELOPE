# FCG1 Host 設定控制與實際 AXI 驗證

新增 `FftConfigOwner`，把原本只在 SV BFM 執行的 FCG1 R1／R2 設定、讀回、SEAL 與健康確認提供給 Host callback caller。當前實際執行為 Host → immutable file fixture → AXI BFM → 既有 Xilinx AXI Clock Converter → 未修改 FCG1 guard → 原始 `OFDM_DEMOD_AXI_LITE` VHDL。沒有實板 SDK／MMIO backend、physical base map、ADC input 或新 FFT data。

後續[同次Host configured RX/MAC整合](CONFIGURED_HOST_CONTROL.md)已重用此owner及RXR1 controller，實際完成兩份full FFT received raw、26 wire/FCS、9 banks與第三partial fault清理。下文四case保留其獨立範圍，不追補為原收據的full-path資格；實板SDK／位址／RF仍未合格。

此單元不會開啟 P3 DCP。原額外一次唯讀 boundary query 仍待使用者授權；與 [SD-FEC/P3 診斷](SDFEC_P3_DIAGNOSTIC.md) 的結果分開。

## Host API 與生命期

實作：`src/helix_isac/transport/fcg1_control.py`。`exchange(kind, offset, value, absolute_deadline_us)` 使用既有 RXR1 `Reply` 的 software association 格式；W callback 必須發出 full WSTRB15。offsets 只屬 [FCG1 symbolic ABI](FFT_CONFIG.md)，不是 board address，也不是 device 回顯的 transport identity。

`configure()` 的順序是保存 intent → 檢查 ID/version 與 fresh/unsealed/fault-free 狀態 → 保存寫入前 barrier → 寫兩筆 exact profile → 實際讀回 R1/R2 與 seen bits → 保存 SEAL 前 barrier → write SEAL → 檢查 ready/locked/sealed/faults 及再次讀回原 R1/R2 → 保存 healthy observation。只有最後 sink 成功且未逾期，才回傳該 descriptor。

`verify()` 只能由本 owner 成功 configure 後執行，全部為 reads；不採認別的 owner 已 sealed 狀態，不重新 configure、unseal、reset 或重試。`configured` 記錄本 owner 曾成功完成 configure；當前可用性須以 `verify()` 的成功回傳及沒有 `first_error` 判定，不能單看該歷史旗標。每次 operation 開始便清除前一個 current barrier，failure 後保持 `barrier=None`，後續 operation 在發出 I/O 前拒絕。

每個 operation 預設共同 absolute deadline 25,000us，最多256 I/O、ready poll最多64輪；clock 不前進亦有界。callback／sink 必須自行遵守 deadline，owner 不能搶先中斷 blocking backend。只有單一 actor，拒絕 copy／reentry；第一次錯誤保留，partial returned I/O／實際 response 及 failure sink error 分別保存。

FCG1 沒有 cancel register，失敗後不發補救寫入。即使 SEAL 的 B 逾時，仍可能在外部 clock 恢復後完成；不得推論 FPGA 停止、configuration 未生效或可以重送。資料 release、RXR1 cancel 與 RF stop 由後續明確 caller/backend 負責，這裡沒有自動控制。

## 證據界限

FCG1 ABI 沒有 device nonce、BOOT identity、configuration generation 或 frozen status bank。本單元的 register reads 是有序觀察，不能當原子 snapshot 或跨 FCG1／RXR1 同一 physical instance 的證明。caller 必須自行綁定正確的 control window／board session，並在保存 configure 結果前保持 `data_release_request=0`。本輪沒有將它接入現有 production native binary 或 RXR1 `SessionController`，也沒有新增 RF 命令。

本驗證以5秒 simulation callback budget執行正常／fault cases、2秒 budget執行整個 stopped-SEAL operation；這些檔案 transport 與 fsync overhead 不代表 production 25ms 或實板 SDK timing 已合格。

## 實際執行

入口：

```bash
HELIX_REALTIME_SISO_ISAC/scripts/test-fft-config \
  --host-control-only \
  --root HELIX_REALTIME_SISO_ISAC/results/NEW_FRESH_ROOT
```

沿用 owned supervisor／preflight／source archive／persistent pause gate。新 mode 與既有 full-FFT、MAC、saved analysis modes 互斥；沒有重跑舊 full FFT／MAC simulation、synthesis、RF 或 IP generation。converter wrapper、vendor libraries、原 VHDL slave、目前 Host driver／worker／fixture 都有獨立 SHA bindings；所有 compiler、simulator、Host worker 均有 matching wait terminal。

| Root | 結果與範圍 |
|---|---|
| `fcg1_host_001` | FAILED。四項 Host 斷言完成，但 stopped-SEAL fixture 沿用標準 BFM 的512-cycle AW/W限制，log出現 Fatal；simulator rc0不代表工具資格通過。另有 output宣告初始化 warning。原 root、原 source archive及所有收據保留。 |
| `fcg1_host_002` | PASS。只修新 fixture：failed 以 initial 明確初始化，stopped-SEAL 專用 AW/W/B 有大且有限的 simulation bound；原 BFM、guard、converter、VHDL及 production門檻未改。四個 actual Host cases均通過且沒有 simulator Fatal。 |

四情境與原 slave 的實測 operation denominators：

| Case | 實際行為 | 原 slave writes/reads | 最後 faults |
|---|---|---:|---:|
| 0 | configure成功；fixture release／quiet data reset後 readonly verify成功；raw fixture locked write被拒，owner verify保存fatal | 2/8 | 16 |
| 1 | Host preseal讀回正確後，fixture只污染guard內部SEAL readback回線；SEAL B=SLVERR，Host不採認ready | 2/3 | 128 |
| 2 | configure成功後，在RF clock停止期間注入0.3ns warm config reset；復鐘後owner verify拒絕 | 2/6 | 32 |
| 3 | SEAL request已提交fixture但callback未在deadline內返回；復鐘後保存實際late B=OKAY，owner保持FAILED、0後續owner I/O | 2/4 | 0 |

Case3最後 hardware model 的 sealed／profile_ready均為1，但 `data_release_request=0`、`data_resetn=0`，且 Host沒有 configured結果。這證明 timeout 不能當作「寫入沒有發生」；沒有紀錄 deadline 前的每個 AXI handshake 時點，故其當時的 AW/W接受狀態保持 NOT_CAPTURED。晚到回應以相同 file transaction sequence 綁定，不靠相近 timestamps 配對。

原 `FCG1_HOST_RECEIPT.json`／`FCG1_CONTROL_QA.json`／`FCG1_FILE_TRANSPORT.json` 保存各case、durable barriers、partial callback trace及實際 request/reply descriptors。18項新增 Host unit／saved-evidence checks（14模型＋4 actual artifacts）與完整回歸／final audit見 [EXPERIMENT_INDEX](EXPERIMENT_INDEX.md)。完整 continuous RF video／visualization／相干 fan RD 目標仍 ACTIVE；下一步把此 Host 設定前置流程接到同一次 RXR1／完整 FFT-MAC 控制路徑，再完成 actual P3／SDK／physical qualification。
