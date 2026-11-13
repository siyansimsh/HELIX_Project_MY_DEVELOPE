# Canonical grid、理想 OFDM、原 FFT/MAC 與接收解碼

本輪把已封存的一個 canonical QPSK／490 TB grid 轉為明確的理想 OFDM 時域輸入，先核對原 FFT core／wrapper 的各數值stage，再經同次 Host FCG1/RXR1、完整 FFT、serializer／owner、原 MAC 的 actual XGMII bytes，轉送 localhost receiver並由新鮮 canonical MATLAB decoder解碼。3/3 CB CRC及TB CRC通過，decoded TB與JPEG SHA均相同，JPEG可讀為160×90。

這是**離線理想 OFDM 的 digital-path驗證**。沒有原TX IFFT／upsample RTL、DAC／ADC、同步／CFO通道或RF，沒有新camera acquisition／browser onload；不是continuous RF、OTA、相干sensing或實板SDK資格。原P3 TX修補、歷史RF、native binary及12TB／25ms gates保持。

## 明確輸入與數值契約

canonical `Waveform_0.bin` 是1740×14的**頻域grid**，LE int16 I0,I1,Q0,Q1、TX scale16384，並非時域waveform。本輪使用`rolling_runtime_https_001/encoder/ENCODE_JOB_000.json`的完整admission／job／DONE／ACK／profile binding；沒有重跑encoder或拿其他batch資料補輸入。來源是已保存的Chrome假鏡頭JPEG，輸出由同一TB的原canonical encoder產生。

新`fft_numeric.py`把grid放到2048-point fftshift bins `[154,1894)`，使用宣告的ideal IFFT合成，input integer gain32768；每symbol加CP `[176,144×13]`，共30720complex samples／15360 SSR2 beats。來源設定R1／R2與模型one-valid-per8 RF cycles保持，model sample rate為245.76MHz×2/8=61.44Msps。這些是fixture／source參數，不是實板量測或RF tick。

量化採half-away-from-zero，任何超過安全int16對稱範圍或非有限值均拒絕，不以clipping掩蓋。Real LSB是原wrapper的trigger channel，因此各real sample LSB清0，只有第一個CP的前兩samples置1；它們在宣告的discarded CP部分。原wrapper會儲存後半CP，再於symbol末尾經FIFO送回FFT。probe以實際FFT input確認此重組，沒有假設單純丟掉整個CP或事後搜尋phase。

原FFT是非縮放的27-bit output，wrapper取每lane bits20:5再當16-bit輸出；input gain32768配合此`>>5`得到canonical RX scale1024。這是integer scale契約，不是ADC絕對功率校準。原wrapper再FFTshift／裁切與覆寫real marker LSB。

## 原RTL數值probe

`fft_numeric_001`同次執行standalone `FFT_HDL_Optimized_Streaming`及原`OFDM_demod_TOP_v3_wrp`，編譯81份原VHDL、相同guarded vendor FIFOs。SV只讀inner VHDL signals，不改datapath、不插入FFT stub、沒有forcing。輸入／輸出count分別14336 core words、14336 wrapper FFT input/output words、14336 shifted words及12180 exported grid words。

| 檢查 | 結果 | 判讀 |
|---|---:|---|
| standalone core對quantized input的理想FFT | RMS18.4493 integer counts；relative RMS0.06131% | 低於事前0.1%門檻；不是bit-exact fixed-point model proof |
| wrapper FFT input對宣告quantized time samples | 28672complex samples、0差異 | 半CP／FIFO重組於本次刺激完全符合 |
| wrapper core對其actual input理想FFT | relative RMS0.06131% | 與standalone相同，不做gain／phase fit |
| FFTshift／FIFO對observed core的exact bit slice／rotation | 28672complex samples、0差異 | 這一stage為逐值exact |
| 裁切／marker export對前述stage oracle | 24360complex samples、0差異 | `[154,1894)`與marker符合 |
| exported raw對canonical frequency grid | EVM0.187575% | 低於事前1%門檻；不宣稱與浮點grid bit-exact |

門檻在第一次simulation前寫入source；oracle不擬合gain、bin shift、alignment或phase。保留實際core的28616/28672個非零浮點差異，不能把wrapper stages exact改寫成整個fixed-point FFT bit-exact。

## 同次 MAC／Host／DSP／JPEG

`ofdm_host_001`使用相同理想OFDM slot，原FCG1/RXR1由Host控制，不呼叫SV boot/config或SV發PREPARE/START/STOP。原full FFT及原MAC輸出的12個closed XGMII frames先驗preamble、Ethernet FCS、IP/UDP tuple與checksum；STOP等待actual final TERM後，才把這12份實測payload以明示bounded relay送literal localhost，Receiver重組97440-byte raw。relay不保留wire spacing，不證明NIC／MTU／physical transport timing。

獨立分析核對：15360input beats逐筆等於已封存slot；12180selected FFT words、12 RXM1 packets與Host raw逐byte相同；12 Ethernet FCS、3個PREPARE/START/STOP banks及STOP/finalTERM fence通過。這份raw與standalone數值probe raw SHA同為：

`6976f3e0a19622e9d74b6b8583b5f7cdde1806c49615b8b998028ea53ba727d2`

新鮮MATLAB只收到actual received raw與public PHY/DMRS/PTRS設定，沒有reference TB／JPEG當decoder輸入。解碼完成後才比較產品：

- 3/3 CB CRC與NR TB CRC PASS；一個2688-byte TB SHA `b3aab29e427fe9b1c4bcaae9a7d8f69142e662947a6a997d11f41c7cb014d6bb`。
- 原P0 validator與`FrameAssembler.ingest`重組一張1305-byte JPEG，SHA `a1c62cc576a669265cdddfb5b239cce80dfc0088fb22e33a268a46fa9ecff9b6`，Pillow完整解碼160×90。
- 這些reference comparisons不回饋DSP，不修改received bytes、補missing packets或替換decoded TB。

## 原失敗與saved analysis

`ofdm_host_001`的全部六個tool processes（含XSim／Host／MATLAB）均rc0、raw與CB/TB CRC已完成，但Python後處理把`FrameAssembler.ingest`誤呼叫成`accept`，outer receipt保留FAILED。原`crc_evaluated=false`旗標依賴最後Python analysis結果，不能被解讀成未執行DSP；`fft_numeric_validation_001/ACTUAL_DSP_STAGE_CORRECTION.json`另存實際1次decoder／1 TB／3 CB結果，原收據未改。

修正後在新`ofdm_host_analysis_001` root做saved completed-DSP analysis：0新XSim、0新MATLAB／decoder、0新CRC evaluation，只讀原完整輸出並新增JPEG與derived receipts。`OFDM_FULL_PATH_ANALYSIS.json`再獨立核對same-batch input/tap/MAC/Host/decoder/products。兩層證據分開保存，不把saved analysis追補成原tool PASS，也不重跑已完成結果。

## 操作與接續

下列限Host離線、fresh root；同一root不能重用，owned pause／source archive／matching waits保持：

```bash
HELIX_REALTIME_SISO_ISAC/scripts/test-fft-config --phy-numeric \
  --encoded-job HELIX_REALTIME_SISO_ISAC/results/rolling_runtime_https_001/encoder/ENCODE_JOB_000.json \
  --root HELIX_REALTIME_SISO_ISAC/results/NEW_NUMERIC_ROOT

HELIX_REALTIME_SISO_ISAC/scripts/test-fft-config --ofdm-host \
  --encoded-job HELIX_REALTIME_SISO_ISAC/results/rolling_runtime_https_001/encoder/ENCODE_JOB_000.json \
  --root HELIX_REALTIME_SISO_ISAC/results/NEW_OFDM_HOST_ROOT
```

`--saved-ofdm-receipt ... --root NEW_ANALYSIS_ROOT`只接受上述已完成DSP、指定assembler-method failure的收據，先核對全部tool／kernel／library／compile pins及matching terminals，再分析；不能用來採認未完成simulation或CRC fail。

10項新增unit／artifact checks與完整Host回歸、來源／程序audit見[EXPERIMENT_INDEX](EXPERIMENT_INDEX.md)。本次只證明一個既有canonical TB的ideal digital path，沒有長期串流、continuous video、原TX→RF→RX、phase epochs或RD qualification。實板SDK/base map／endpoint／actual P3 clock-reset／整板PNR仍未完成，額外一次P3唯讀query仍待使用者授權；本入口不開啟DCP。
