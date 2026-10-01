# P0 Fresh016／RX7.2x Host-only 整合驗證

## 結論

**離線整合 PASS；RF P0 尚未驗證。** 本輪實際 TX reservations = **0**。
日期：2026-09-30 至 2026-10-01（Asia/Taipei）。
五份不同的 application TB 經 waveform 生成、固定 grid decoder、V2 receipt 與既有隔離
assembler，重組 11,875 bytes；五份 CB/TB CRC PASS、逐塊事後 BER=0、檔案 bit-exact。

## Scope 與 canonical 契約

- Fresh016 為相容性目標；未存取板卡或宣稱本輪 active boot 身分。
- 採用 exact 4.900 GHz／BW_LOW／30 kHz／n_re145／1740 subcarriers／QPSK490/1024／TX7.2x→RX7.2x profile。
- 每份 grid 97,440 B、1740×14、LE int16 I0 I1 Q0 Q1；每份 TB 2,688 B。
- HLXAPPV1 保留 64-byte header，payload 長度為 2624×4＋1379。
- 10392 與 0xB000A000 bit0 0→1 是保留的 future live requirement；本輪沒有觀察 barrier。
- 原 cold-boot/session gate 沒有修改；Monitor A/B 不替代多 payload 或 cold-boot 證據。

## 三個介面與來源 audit

1. **Application → waveform**：沿用 `p0_prepare_sequence.m`，只增加 explicit LOW/SCS30 gate 並移除未使用的 historical_rx6 必填欄位。新增 wrapper 在 output 內建立來源 SHA 綁定的 LOW derived reference；不改歷史 MAT。既有 canonical encoder／grid／quantization gate PASS，LOW text 與 canonical priming binary bit-exact。
2. **Grid → decoded TB**：新增 `p0_decode_rx7_2x.m` exporter；grid unpack、CE/MMSE/PTRS/PDSCH/LDPC 核心與 canonical analyzer 的對應區段 byte-identical，來源檢查見 `PRESERVATION_AND_CORE_CHECK.json`。實際 decoder bits 與低層 LDPC/CB/TB CRC decode 交叉一致，再 MSB-first 輸出 bytes。
3. **Receipt → assembler**：保留 V1；新增 offline-only V2 RX-disabled priming contract。每份 manifest、analyzer、summary、attempt、grid、decoded TB 都綁定來源／SHA；NR CRC 與 HLXAPPV1 wire identity/CRC 通過後呼叫既有 `assemble_anti_copy`。

## Priming

最終 attempt_002 保留 canonical priming TB SHA
`abb6c05f86e9dc5c8817f54997396c9ee68895d5f41e35ba34a5877f501c1e1b`；
生成 waveform SHA `b16cfc06ad881b0ca3d8a4b3dcbd8dbd6c8c3afc1950669bb4297bd0e443e29b`。
這只是生成及比對；沒有 priming TX、RX grid、decoded priming TB 或 assembler priming input。
V2 status 為 `NOT_EXECUTED_OFFLINE`，barrier observed=false。

## 完整正向流程（最終 attempt_002）

| Chunk | 有效 bytes | CB CRC | TB CRC | 事後 BER | decoded TB SHA-256 |
| --- | ---: | --- | --- | ---: | --- |
| 0 | 2624 | 3/3 PASS | PASS | 0 | `b2d7fd6e64570db7c2aa91ab1e9caf5671463d4c456c49753d018e6c01e67d43` |
| 1 | 2624 | 3/3 PASS | PASS | 0 | `f564b534b09e8fc2841ae89bcdc72fb0952077560a5744bac2b7469fbc7553c5` |
| 2 | 2624 | 3/3 PASS | PASS | 0 | `ff98fb54767950084c8cc439414c64a20a62b458933e767fdf6ccb0ab2df7a6c` |
| 3 | 2624 | 3/3 PASS | PASS | 0 | `04524267e6421dc180ad63ff8907306a10fc3df2cfd8157b3646ade5d4b71ff7` |
| 4 | 1379 | 3/3 PASS | PASS | 0 | `a9fa6c71a11ae64f23a25b21c1112931a9c9898700b3aa67115cde705cc99aa7` |

Recovered file：`offline_attempt_002/assembly/recovered/application.bin`

SHA-256：`777e94044835cc9148f782c06ff64ba9cdaa95f0d3b6252b70db02e45b04aa7c`

五個 TB hashes 不同。`abb6…` 不作為 application TB 的共同 reference。
原 fixture bytes 與各 TX TB 只在 decoder／assembler 完成後作事後比對。

## 隔離及 model fidelity

證據類型：**SYNTHETIC_DIGITAL_PATH_STIMULUS**。
使用 identity frequency-grid model，將 TX int16 scale16384 換成 RX scale1024；沒有
時域、RF、FPGA、同步、UDP、loss 或 timing model。不能推論 RF／transport gate 通過。

Receiver 只獲得 grids、公開 PHY 和 PTRS；MAT 只載入 simParameters，不載入 trBlk。
原 tx/ 路徑在 decoder 與 assembler 執行期間移開；兩者各以獨立 process 執行。
assembler 只收到 decoded bytes、receipt 和驗證用的預期 metadata／SHA，不以原檔補洞。
這是介面與 bundle 隔離，不是 OS security sandbox；參見 `offline_attempt_002/ISOLATION_CHECK.json`。

## 測試

- 最終離線 integration：5/5 distinct data TBs；每份3CB及TB PASS；BER皆0；fixture bit-exact。
- 新 V2 contract suite：**21/21**，其中19個負向案例均拒絕，無 SUCCESS／重組檔案；2個正向為亂序 receipt、相同內容 duplicate 去重。
- 負向涵蓋缺塊、衝突 duplicate、chunk/file/attempt/summary 錯配、NR CB/TB CRC、application/header CRC、非零 tail padding、grid hash、假 priming、假 barrier、錯 SCS、reference 依賴與 live scope relabel。
- mutation copies 明確為 contract fixtures，不是新增 RF 或實際重新解碼證據；原 positive bundle hashes 完全不變。
- 既有 `helix_p0_protocol_tests.py`、`helix_p0_rx7_adapter_tests.py`：PASS；詳細 stdout/stderr 已封存。
- 舊 BW_HIGH supplied-TB MATLAB generation／canonical gate：PASS，見 `legacy_bw_high_regression/`。
- `git diff --check`：PASS。

`offline_attempt_001` 是保留的開發階段完整離線結果，使用舊 HLXPRMV1 生成 priming
但從未傳送或解碼它。最終資格依 attempt_002，已改為 unchanged canonical priming。
兩者都是離線執行，不是 live retry／replacement；沒有消耗 RF reservation。

## 保留與限制

Monitor sources、canonical analyzer、P0 wire protocol、原 profile/reference pins 未變。
先前 Fresh016 Monitor A/B 的298份檔案以原 SHA manifest 完整核對，全部相符。
沒有修改既有 live receiver/capture、RF runner、RTL、BIT、BOOT、firmware，也沒有新增 UDP receiver。

本輪尚未執行：Fresh016 RF 多 payload、UDP fragmentation/barrier 驗證、跨 boot/session
reproducibility、MP4、ffprobe 或播放。新 exporter／V2 receipt 僅接受 offline scope，後續 live
需依當輪核准 gate 與真實 capture/observer evidence 完成介接；不能把合成 receipt 改名當 live。

## 操作與證據路徑

操作手冊：`docs/HELIX_P0_FRESH016_RX7_HOST_ONLY_INTEGRATION.md`。

```bash
python3 -B scripts/helix_p0_rx7_offline.py \
  --output-directory results/host_integration/p0_rx7_offline_manual_001
```

Evidence root：`/home/lab609/HELIX_Project_My_Develope/results/host_integration/fresh016_rx7_2x_p0_integration_001`

- `offline_attempt_002/OFFLINE_INTEGRATION_PASS.json`
- `offline_attempt_002/tx/canonical_tx_gate.json`
- `offline_attempt_002/tx/sequence_manifest.json`
- `offline_attempt_002/rx/decode/summary.json`
- `offline_attempt_002/rx/decoded_tb_receipt.json`
- `offline_attempt_002/assembly/rx7_p0_adapter_gate.json`
- `receipt_contract_tests_001/TEST_RESULTS.json`
- `PRESERVATION_AND_CORE_CHECK.json`
- `P0_FRESH016_RX7_2X_HOST_ONLY_VALIDATION_PASS.json`
- `SOURCE_BEFORE.json`、`SOURCE_AFTER.json`、`SHA256SUMS`
- `PROCESS_CLEANUP.json`

## Git 與 process cleanup

Branch：`checkpoint/2026-09-04-helix-state`；HEAD：`ec2edd25b5d42cdd2946690abd781fa7fe6a1836`。
修改2個既有 Host P0檔案，新增6個 source/test/config/doc檔案與本輪 result root；沒有 commit/stage。
原始 tracked state乾淨；最後 status/diff另存根目錄。MATLAB 與本輪 Python runner 均已結束。
本輪未啟動 RF runner、Monitor、tcpdump 或 UART；沒有終止使用者既有 processes。

## 本輪 source SHA-256

| 檔案 | SHA-256 |
| --- | --- |
| `matlab/p0_prepare_sequence.m` | `1bf92914a5e313d196534e63b327f5e0380fe0429615f08e550936b17504777c` |
| `scripts/helix_p0_rx7_adapter.py` | `0e0b919213a195046344741ca0c84d50af1bccc18db5a45c86dbee8cb292c90d` |
| `matlab/p0_prepare_rx7_sequence.m` | `043fd449a1866b8ff47620dc3ee98da289b7d33cf82800c86ae80927ef29cee6` |
| `matlab/p0_decode_rx7_2x.m` | `57e8f62ecb8382910dd3f8da834cef4c9aace3ee68b0897273e82be8392626f3` |
| `scripts/helix_p0_rx7_offline.py` | `5e5612a9a03492a186e1cc509b6470dce4fe2f9a77c4370ad8ebd2bd35e10640` |
| `experiments/p0/p0_fresh016_rx7_2x_offline.json` | `e178e02ae013fc407d45a066cca7b58ee9966fafd723dad8e5d7d4d8a8153a93` |
| `tests/helix_p0_rx7_offline_tests.py` | `86a04932cf06c728ff653927e2459068ff09a9b3981cae1f4c56924995b90c18` |
| `docs/HELIX_P0_FRESH016_RX7_HOST_ONLY_INTEGRATION.md` | `4a4dbed8502eb98ab7d87daa69474f67f74da2e6381726154a92e220bddd3350` |
