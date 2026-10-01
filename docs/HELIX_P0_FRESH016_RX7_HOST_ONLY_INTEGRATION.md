# P0：Fresh016／RX7.2x Host-only 整合

## 狀態與邊界

本入口完成 **P0 離線整合**：五個不同的 HLXAPPV1 TB 經既有 TX7.2x
encoder、合成 RX7.2x grid、固定 Host decoder、來源 receipt 與既有隔離
assembler，重建 11,875-byte fixture。

證據分類固定為 `SYNTHETIC_DIGITAL_PATH_STIMULUS`。Fresh016 是相容性目標，
不是本輪板上身分證明；exact 4.900 GHz 是採用的 profile metadata，離線程式不產生 RF。
本輪沒有 TX reservation、板端存取、UDP receiver 或 live runner。

**這不是 RF P0 PASS、cold-boot PASS 或 MP4 PASS。**
[原 runbook](HELIX_A1_DELIVERY_AND_B1_RUNBOOK_20260903.md) 的 live 資格 gate
及[進度報告](HELIX_PROGRESS_REPORT_20260807_20260919.md) 的驗收順序保持不變：
三個獨立 cold-boot/session 各 1 priming＋5 measured，或另有明確核准的新版決策。
Host 離線開發可先進行；Monitor A/B PASS 不抵換這個 gate。

## 原有元件與本次銜接

| 介面 | 原有狀況 | 本次處理 |
| --- | --- | --- |
| application TB → TX7.2x | `p0_prepare_sequence.m` 已可接受不同 supplied TB，但 PHY 檢查固定 SCS 240 kHz | 保留 encoder；增加明確 BW_LOW／30 kHz profile 分支及 Host wrapper。舊 BW_HIGH 路徑另做回歸 |
| RX7.2x → decoded TB | canonical analyzer 有固定解碼核心；歷史 fixed wrapper 另有 CB/TB CRC 與 byte export | 新增離線 exporter，沿用 canonical grid→CE→MMSE→PTRS→LDPC 核心；輸出實際 decoded bytes 與 CRC，不讀 application reference |
| receipt → assembler | V1 receipt 要求一份可解碼 priming TB；現有成功主線採 RX-disabled priming | 新增明確且僅限離線的 V2 contract，priming 是未執行的 control event；data TB 經既有 `assemble_anti_copy` |

不修改 canonical analyzer、live capture、Monitor、RTL、BIT、BOOT 或 firmware。
`scripts/helix_p0_protocol.py` 的 wire format、CRC、fixture 與 assembler 也保持原樣。

## 固定資料契約

| 項目 | 契約 |
| --- | --- |
| PHY | BW_LOW、SCS 30 kHz、n_re=145、1740 subcarriers、QPSK、rate 490/1024、TX7.2x→RX7.2x |
| 頻域 grid | 1740×14 complex samples；97,440 bytes；LE int16，I0 I1 Q0 Q1 |
| application TB | 2,688 bytes，含 64-byte HLXAPPV1 header |
| fixture | 11,875 bytes |
| chunk 有效長度 | 2,624、2,624、2,624、2,624、1,379 bytes |
| fixture SHA-256 | `777e94044835cc9148f782c06ff64ba9cdaa95f0d3b6252b70db02e45b04aa7c` |

五個 data TB 各有自己的 SHA／chunk identity。`abb6c05f…` 只用於確認保留的
canonical priming TB，不能當五個 application TB 的共同 BER reference。

### 生成 reference 的來源

canonical BW_LOW MAT 只保存 `simParameters` 與固定 `trBlk`，沒有 supplied-TB
generator 所需的完整 golden intermediates。因此 wrapper 在新的 output 下建立
derived reference：LOW 的 PHY 參數配合舊完整 MAT 的 golden grid/coded products。
它先核對來源 SHA、兩份固定 `trBlk` 一致，再執行既有 canonical encoder／grid／
quantization bit-exact gate，核對 LOW TX text。歷史 MAT 不會被覆寫。

priming waveform 必須仍等於 canonical binary SHA：
`b16cfc06ad881b0ca3d8a4b3dcbd8dbd6c8c3afc1950669bb4297bd0e443e29b`。
僅生成它；不建立 priming RX grid，不解碼它，不送入 assembler。

## 執行方式

需求：Python 3.10+、MATLAB R2025b 與現有 5G Toolbox。預設 MATLAB 位於
`/usr/local/MATLAB/R2025b/bin/matlab`，可透過 `--matlab` 指定。

在專案根目錄執行；output 必須是不存在的新目錄：

```bash
cd /home/lab609/HELIX_Project_My_Develope
python3 -B scripts/helix_p0_rx7_offline.py \
  --output-directory results/host_integration/p0_rx7_offline_manual_001
```

這個命令不需要 UART／PCAP observer，也不會呼叫 RF runner。
執行中會隔離 `MATLAB_PREFDIR`，保存兩次 MATLAB invocation 的 argv、PID、log、exit code。
失敗保留 `FAILED.json`，不會自行重試或覆寫 output。

### 檢查輸出

```bash
cat results/host_integration/p0_rx7_offline_manual_001/OFFLINE_INTEGRATION_PASS.json
sha256sum results/host_integration/p0_rx7_offline_manual_001/assembly/recovered/application.bin
cmp results/host_integration/p0_rx7_offline_manual_001/tx/fixture.bin \
    results/host_integration/p0_rx7_offline_manual_001/assembly/recovered/application.bin
```

重點檔案：

- `tx/canonical_tx_gate.json`：既有 encoder 的 bit-exact gate。
- `tx/sequence_manifest.json`：一份 priming 與五份不同 data waveform 的來源 hash。
- `rx/manifest.json`：合成 grid、公開 PHY、PTRS、attempt identity 與來源 hash。
- `rx/decode/Attempt_N.tb`：decoder 實際輸出的 TB bytes。
- `rx/decode/summary.json`：每份 grid／TB 身分、CB/TB CRC；此處 BER 為 unavailable。
- `rx/decoded_tb_receipt.json`：V2 receipt，綁定 manifest／analyzer／summary／grid／TB。
- `assembly/rx7_p0_adapter_gate.json`：來源驗證、wire chunk identity、重組結果。
- `assembly/recovered/application.bin`：只從 decoded TB payload 重組的檔案。
- `ISOLATION_CHECK.json`：原 TX input paths 在 decoder／assembler 執行期間不可用。
- `OFFLINE_INTEGRATION_PASS.json`：事後逐塊 BER、hash、最終檔案比對；`rf_p0_pass=false`。

### 錯誤注入與回歸

```bash
python3 -B tests/helix_p0_rx7_offline_tests.py \
  --bundle results/host_integration/p0_rx7_offline_manual_001/rx \
  --output-directory results/host_integration/p0_rx7_contract_manual_001
python3 -B tests/helix_p0_protocol_tests.py
python3 -B tests/helix_p0_rx7_adapter_tests.py
```

錯誤注入只改獨立 copies，不改原 positive bundle。21 cases 包含兩個成功情境
（receipt 順序不同、相同內容重複）與19個負向情境：缺塊、衝突重複、身分錯配、
NR CB/TB CRC、application/header CRC、非零 padding、來源 hash、假 priming／barrier、
錯誤 SCS、reference 依賴及偽裝 live scope。負向案例必須沒有成功 receipt／重組檔案。
這些 mutations 是 contract 測試，不是假稱重新解碼或 RF 收到的資料。

## 解碼、比較與重組的分離

1. 先由五個 application TB 生成各自 waveform。
2. 合成 model 將 TX int16 scale 16384 換為 RX scale 1024，保持頻域 grid packing。
3. Receiver bundle 只提供 grid、公開 PHY、PTRS。MAT 只載入 `simParameters`；
   不載入其中的固定 `trBlk`，也不提供五個 application TB 或 fixture。
4. decoder 與 assembler 以分開的 processes 執行；其間原 `tx/` 路徑移開。
   這是程式介面與 bundle 隔離，**不是 OS security sandbox**。
5. 固定 LDPC decoder 輸出 bytes，再用低層 CRC 流程交叉核對 CB/TB 結果。
6. receipt 驗證通過後，assembler 依 decoded header 的 file ID、chunk index、有效長度、
   CRC 重組。預期 SHA 只用於驗證，沒有原檔 bytes 可以補洞。
7. 完成解碼與重組後，獨立 evaluator 才依 chunk identity 讀取各自 TX reference，計算 BER。

V2 名稱為 `HELIX_P0_RX7_2X_OFFLINE_RX_DISABLED_RECEIPT_V2`；僅接受
`hardware_accessed=false`、`tx_reservations=0` 與 synthetic evidence kind。
priming 記錄 `NOT_EXECUTED_OFFLINE`、`grid=null`、`decoded_tb=null`、
`assembler_eligible=false`。10392 與 `0xB000A000 bit0 0→1` 保留為未來 live 契約；
`transition_observed=false`，不捏造完成 barrier。

## 已知限制與下一步

- 合成 model 是 identity frequency-grid channel；未模擬時間域、RF、同步、FPGA、
  UDP fragmentation、Host transport loss 或 completion barrier。
- 五塊成功只證明這個固定 PHY 的 Host 整合，未證明 Fresh016 實際 RF 多 payload 能力。
- 新 exporter／V2 receipt 刻意拒絕 live scope；後續 live 介接須以當輪真實 capture／
  observer／reservation evidence 完成相應契約，不能直接替合成 manifest 改標籤。
- 此入口固定使用既有 P0 fixture。真實 MP4、任意長度輸入、`ffprobe` 與播放尚未驗收。
- 後續順序仍是核准的 live 資格 → 有限五塊 RF P0 → 小型 MP4 全塊重組、SHA、
  `ffprobe` 與播放。Monitor 保持既有觀測角色。

本次封存結果見
[Host-only REPORT](../results/host_integration/fresh016_rx7_2x_p0_integration_001/REPORT.md)。
