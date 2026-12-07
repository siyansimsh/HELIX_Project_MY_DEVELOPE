# HELIX P3 的 PDSCH scrambling 與基頻 PAPR

2026-12-08 離線重算。P3 採用 NR PDSCH bit scrambling。在既有 QPSK、SISO、LDPC 490/1024 profile 下，整個 2,688-byte TB 清零後，4× 過取樣的 PAPR 為 **10.78 dB**。同一個 TB 僅略過資料位元 scrambling 的對照為 **32.04 dB**。

| 輸入 | 2,048 點 IFFT，dB | 4× 過取樣，dB |
|---|---:|---:|
| 全 0 TB，正式 encoder | 10.64945 | 10.78154 |
| frame101，1,798-byte 合成 JPEG | 10.44129 | 10.82760 |
| 30 張 JPEG，各一個 TB，中位數 | 10.32616 | 10.60776 |
| 同批 30 個 TB 的最小值至最大值 | 9.72687–11.17693 | 10.14160–12.01572 |
| 全 0 TB，僅略過 PDSCH XOR 的對照 | 32.04420 | 32.04420 |

## Encoder 與量測邊界

正式 backend 以 MSB-first 展開 TB，呼叫 `nrDLSCH`（RV 0），將 `nrPDSCH` 的輸出填入 template grid 的資料 RE，最後量化為 little-endian int16 的 I0/I1/Q0/Q1。MATLAB R2025b 的 `nrPDSCH.m` 第 181–185 行先與 PRBS 逐 bit XOR，再做 QPSK 調變。`nrPDSCHPRBS.m` 第 53 行採用 `c_init = RNTI × 2^15 + q × 2^14 + NID`。此 profile 的 `PDSCH.NID=225`、`RNTI=1`、`q=0`，所以 `c_init=32993=0x80E1`。實算全 0 TB 的 43,734 個 coded bits 中有 0 個 1，XOR 後有 21,984 個 1。[P3 worker](../../HELIX_REALTIME_SISO_ISAC/src/helix_isac/communication/matlab/helix_realtime_encode_worker.m) · [正式 backend 的 prepare 與量化](../../matlab/helix_host_backend.m)

每個 TB 使用完整 1,740 × 14 grid。以複數頻率 bins −870 至 +869 置中，兩側補零，對每個符號分別做 2,048 或 8,192 點 IFFT。PAPR 是該 TB 全部 14 個符號的 `10 log10(max(|x|²) / mean(|x|²))`，每個 TB 各有一個值，30 筆再取中位數與範圍。全 0 對照保留相同 DMRS、PTRS、保留 RE 與量化比例，只替換 PDSCH 資料 RE。本表的樣點為有效 OFDM 符號，計算範圍止於理想數位基頻，排除 CP、SSB、空閒、硬體濾波、DAC 及 RF。[專案的 IFFT bin 映射](../../HELIX_REALTIME_SISO_ISAC/src/helix_isac/transport/tx_chain_numeric.py)

## 從 Git 重現

在 repo 根目錄執行下列命令。驗證環境使用 Python 3.10、NumPy 2.2.6、Pillow 9.0.1（libjpeg API 8.0）和可從 PATH 啟動的 MATLAB R2025b，含 5G Toolbox、Communications Toolbox 及有效授權。JPEG 編碼與預設字型會影響輸入，腳本先核對 SHA-256，再做 OFDM 計算。

```bash
python3 -B results/papr_scrambling_001/reproduce.py
```

腳本從既有合成圖產生器重建 frame101，採用當時封存的時間戳 `1794427844181460189` ns。另以同張圖縮放、平移及 JPEG quality 40 重建 `tdm23_20261207_230824` 的 30 張 file-producer 測試圖，依每張原始 FRAME 收據中的完整時間戳封裝成 TB。它逐筆核對 31 張 JPEG 和 31 個 TB 的 SHA-256，再以正式 backend 編碼，核對 frame101 及 30 個 COMM grid 的原始 SHA-256。全部 TX 中間檔產於暫存目錄，無須存取原機絕對路徑、歷史 IQ 或板卡。[frame101 產生器](../../tools/helix_isac_demo/offline_smoke.py) · [30 張圖的變換](../../HELIX_REALTIME_SISO_ISAC/results/demo_prep_002/exercise.py) · [frame101 grid 識別](../../HELIX_REALTIME_SISO_ISAC/results/tdm23_20261207_230824/TDM_CONFIG.json) · [30 筆 encoder 收據](../../HELIX_REALTIME_SISO_ISAC/results/tdm23_20261207_230824/encoder/ENCODE_RECEIPT.json)

預設命令將兩種取樣率的全部結果與封存 JSON 比對。要輸出另一份，可在命令後加 `--output /tmp/papr-rebuilt.json`，目的檔須尚未存在。JSON 含兩個全零案例、frame101、30 個逐張結果、雜湊與彙總。[逐筆數值](NUMBERS.json) · [重現腳本](reproduce.py) · [MATLAB 網格準備與無 scrambling 對照](prepare_grids.m)
