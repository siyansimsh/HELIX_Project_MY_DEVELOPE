# 16QAM RX7.2x Host 接入契約

任務：`HELIX_MP4_THREE_CHUNK_AV_HOST_INTEGRATION_001`，P2。範圍固定 exact 4.900 GHz／BW_LOW／SCS30／n_re=145／490/1024／TX7.2x→RX7.2x→Host。

**結果：`16QAM_ISOLATED_GAIN_CANDIDATE_NUMERICAL_ROUNDTRIP_PASS`。** 已確認衝突來自整個 frequency grid 的幅度契約；保留原來源與 production gate，在隔離且明列 gain 的候選中完成一筆新的5,379-byte PHY payload round-trip，**CB CRC 6/6、TB CRC PASS、decoded TB SHA exact**。production 16QAM resolver 仍是 `BLOCKED_UNCHANGED`，application framing／ssb_sync10392／live 均未資格。`LIVE_NOT_EXECUTED`。

依據：`MATLAB_CONTRACT_AUDIT.json`、`candidate_001/CANDIDATE_CONTRACT.json`、`candidate_001/ROUNDTRIP_RECEIPT.json`、`candidate_001/SOURCE_DIFF.patch`。MATLAB R2025b Update 4；16個原始來源的before/after hashes全部相符。

## 已確認的接入能力與缺口

| 項目 | 精確依據與邊界 |
|---|---|
| TX7.2x generator | `matlab/helix_host_backend.m:16` 的 resolve 使用 profile modulation 建立 `nrDLSCH`、`nrPDSCH`，並逐位比較 archived coded bits、PDSCH symbols、DMRS；`prepare` 以新 TB 替換 PDSCH RE，保留 template 的固定 RE。16QAM 演算法路徑已存在，但 immutable catalog 來源尚未通過最終 TX text 比對。 |
| MAT／TX 衝突位置 | `matlab/helix_host_backend.m:47` 要求整個 TX int16 stream 與 catalog text 相同；`:345` 固定 scale=16384、half-away-from-zero、int16 saturation、`[I0,I1,Q0,Q1]`。歷史失敗 stderr 明確停在此處，不能把前面已寫入的 MAT 當成成功 profile。 |
| 衝突具體結果 | 原 scale16384 在 **48,110/48,720 components** 不符，最大4,172 LSB；差異遍及PDSCH、DMRS、PTRS、固定RE。整個 frequency grid 在原rounding前乘 **`sqrt(5)/3 = 0.7453559925`（−2.552725 dB）** 後，與原pinned text **48,720/48,720 exact，最大差0 LSB**。這是逐值證實的幅度模型；未找到並認定原始exporter是哪一行程式，因此不聲稱原exporter已修復。 |
| BW_LOW 合法來源 | catalog 16QAM 的正式 MAT／TX 條目都是 HIGH／SCS240。`scripts/helix_host/profiles.py:61` 會衍生 SCS30 public PHY，量化 gate 尚未過，沒有完整合格的 exact4900 LOW 16QAM profile。既有 `generate_5p25_bw_low_qpsk_profile.m:80` 明確限 QPSK，不能改路徑冒充16QAM generator。 |
| SSB／DMRS／PTRS／10392 | QPSK、16QAM、64QAM 的獨立 SSB text SHA 完全相同。MATLAB已確認16QAM SCS240→30 的PDSCH indices/info、DMRS indices/symbols、PTRS indices/symbols全相同；QPSK與16QAM的固定RE／DMRS／PTRS亦相同。這支持頻域候選重用，未量測時間域同步。`profiles.py:89–92` 明確只讓 baseline 使用10392／completion-barrier recipe，高階 QAM 是 `UNQUALIFIED_SSB_PRIMING_TIMING`。本輪不移除此 gate。 |
| TBS／segmentation／LDPC | **MATLAB `nrTBS/nrDLSCHInfo` fresh確認**：TBS43,032 bits＝5,379 bytes，BG1、C=6、K=7,744、Zc=352、N=23,232、每CB filler F=544、CB CRC24、TB CRC24A；QPSK為21,504 bits／C=3／K=7,744。實際PDSCH RE=21,867、G=87,468 coded bits、NREPerPRB=164、XOverhead=6；TBS計算使用標準上限／overhead規則，不能直接拿G乘rate當TBS。保持RV=0、rate=490/1024、1 layer、RNTI=1、NCellID=225。 |
| HLXAPPV1 | 現有 wire header 64 bytes，`payload_length` 為uint16；但 `scripts/helix_p0_protocol.py:27–29` 固定 TB=2688／capacity=2624，`application.py:51,86` 亦拒絕非baseline或其他TBS。16QAM `5379−64=5315` bytes 是候選容量，不是目前可使用的 protocol。須由明確 PHY plan 綁定 TB長／capacity／offset／padding，並完整保留 wire index、header/payload CRC、file identity、SHA與fail-closed assembler。 |
| Host CE／EQ／demapping／LLR | `helix_host_backend.m:244` 為 DMRS channel estimate → MMSE → pinned PTRS CPE → `nrPDSCHDecode`，Modulation 來自 public PHY。RX仍1740×14、97440 bytes、LE int16 `[I0,I1,Q0,Q1]`、除1024。Demapper 輸出soft LLR送 `nrDLSCHDecoder` 與獨立 rate-recovery／LDPC／CB/TB CRC 路徑，Normalized min-sum、最多10 iterations、RV0；不引入 FPGA RX7.3 的定點 LLR 契約。Native QPSK-only demapper 不阻擋這條Host路徑，但也不是16QAM已驗證的證據。 |

## 已完成的隔離候選與最小後續修正

gain模型全component exact後，已建立 `HELIX_16QAM_EXPLICIT_GRID_GAIN_OFFLINE_CANDIDATE_V1`。`candidate_001/qam16_candidate_backend.m` 是既有backend的隔離copy，只調整入口名稱、16QAM限定assert、gain metadata、整grid量化前gain；完整diff為4個hunks。原rounding／saturation／packing與原pinned golden text gate保留；production source/catalog未改。

候選先由原MAT重建coded bits／PDSCH，確認與原MAT exact，再通過原TX text全值gate。之後沿用既有prepare，以 `uint8(mod(index*73+19,256)), index=0..5378` 的新payload產生waveform。synthetic RX沿用`archive.py`的digital identity-grid模型、將TX整數除16後half-away rounding，以97,440-byte RX grid送入**未修改的production `helix_host_backend` decode**。TB reference只在decode結束後比較，未輸入decoder。

| 新候選結果 | 值 |
|---|---|
| PHY payload／decoded TB | 5,379 bytes，逐byte完全相同 |
| 來源與decoded SHA-256 | `21e0468c0ecd6a99685f05b252c3d7aeef6a59e96a439b709739b5e7e551e38a` |
| Waveform SHA-256 | `65839f9879b7a9931b77de31633ddef1138bd988a76203169064a7e5ac1c99f3` |
| synthetic RX SHA-256 | `f5f7176a2c63272b24d30ec9c63ec1ac13e7f6c7bd03a0885343ce94306932b0` |
| CRC | 6/6 CB、TB PASS；各CB實際1 iteration，maximum setting仍10 |
| 固定decoder SHA-256 | `7b717c8a8dc474398f18216d26f04e529a5fe3cb1d55cd7452d7c9278e014e30` |
| RF／同步／application | 未執行RF、未驗證10392、非HLXAPPV1 TB、未整合MP4 |

候選local `phy_contract.json` 沿用backend欄位名 `canonical_generation_gate=PASS`，只指**這個明確gain候選已對原pinned text全值相符**；正式結果以外層 `production_catalog_gate_status=BLOCKED_UNCHANGED` 為準，絕不表示production resolver已修復。未建立production execution plan或live authorization。

下一個最小Host任務：將已證實gain政策作為明確版本化profile contract，以gain=1維持QPSK，以gain=sqrt(5)/3建立16QAM候選；保留完整hash/golden gate，接著對由實際TBS導出的5,315-byte payload capacity完成HLXAPPV1 framing／padding／offset／negative tests與MP4 synthetic round-trip。此候選仍不能直接取得live資格；LOW同步／priming／幅度與接收品質需另案有界驗證。不得臨時改全域scale、跳過text、增加誤差容忍或只縮放PDSCH而漏掉固定RE。

## Payload 增益與品質界線

Host parity model 預算見 `HOST_PARITY_BUDGET.json`。同一 n145/r490 下，16QAM 的候選 application capacity 為5,315 bytes，對2,624 bytes為 **2.02553×**；64QAM 初步 model 為TBS64,552 bits、8,069 bytes、候選payload8,005 bytes、**3.05069×**，未做本輪64QAM MATLAB驗證。這些是每TB容量比，不是實測 application throughput。

16QAM 的CB數由3增至6，因此 decoder cost 不應假設不變。相同平均symbol能量下，理想16QAM最近鄰距離相對QPSK為 `sqrt(0.2)`，距離比約−6.99 dB；這是星座幾何，不是本板所需SNR、EVM門檻或RF鏈路預算。新profile需實測EVM／CRC／goodput與幅度headroom，不可把高階QAM當作process啟動與排程成本的解法。

## 可重現的量測入口與下一步

兩個MATLAB process序列執行，與P0／P1互斥；audit 13.903 s、candidate resolve＋prepare＋decode＋save 15.068 s。這是整個process wall time，不能當作16QAM decoder latency或goodput量測。`run_audit.py` 先後核對 `SOURCE_HASHES.json`；`run_candidate.py`先要求audit的精確gain模型通過，保留candidate contract與diff。這兩個入口均拒絕覆寫，以下為已執行命令，**不重跑已完成結果**。

```bash
python3 research/HELIX_MP4_THREE_CHUNK_AV_HOST_INTEGRATION_001/qam16/run_audit.py
python3 research/HELIX_MP4_THREE_CHUNK_AV_HOST_INTEGRATION_001/qam16/run_candidate.py
```

本輪不修改RTL、BOOT、native demapper或canonical來源，不安裝套件。64QAM保留為16QAM明確量化／framing／LOW同步／Host CRC／有界live驗證之後的目標。最終30秒／480p／有聲影片仍需由實際codec／bitrate測試決定goodput與緩衝，不能由modulation倍數直接宣稱達到即時串流。
