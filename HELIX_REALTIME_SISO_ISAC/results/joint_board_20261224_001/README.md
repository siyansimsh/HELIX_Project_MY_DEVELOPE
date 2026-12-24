# joint_board_20261224_001：12/24 上板後的事後探索性分析（使用者當晚所做）

2026-12-24 補上這份說明。目錄內其他檔維持原樣，沒有改動。

- 這是**事後探索性分析**，不是事前登記的檢定。
- 分段走動對靜止用的是 12/23 事先固定的 [segment_rd.py](../joint_v1_board_entry_20261223_001/scripts/segment_rd.py)；`crc_time_check.py` 與 `noise_hits.py` 是看過資料後才寫的。

| 檔案 | 內容 |
|---|---|
| boot7_joint、boot7_tdm、boot8_tdm、boot9_joint、boot9_tdm／SEGMENTS.json、per_burst.tsv | segment_rd.py 的輸出（A 0–95 s、B 105–195 s、C 205–300 s） |
| crc_time_check.py → boot9_joint_crc_time.tsv、boot9_tdm_crc_time.tsv | 每個 burst 的 CRC、缺窗、w1 訊號與雜訊、直達 tap 對時間 |
| noise_hits.py → noise_hits.txt | 哪些 0.5 ms 窗有額外雜訊，以及雜訊的 symbol 與頻率分布 |

- noise_hits.txt 開頭 14 段 `tdm3_ota_demo_demo_day_shim_20261224_*` 是零 RF 的 loopback 排練。它們的「100% 額外雜訊」是 shim 合成資料的結果，**不列入任何結論**。
- 12/24 BOOT08 第 2 場在 RF 前失敗，沒有 `authorizations/initial.json`，所以出現 FileNotFoundError。
- 獨立覆核見 [lab_20261224_review_001/REPORT.md](../lab_20261224_review_001/REPORT.md)。總結見 [docs/LAB_20261224_SUMMARY.md](../../docs/LAB_20261224_SUMMARY.md)。
- 干擾來源：首要懷疑為鄰近的 Wi-Fi 路由器，未做關閉對照，因此未證實。

## 2026-12-24 深夜補充（BOOT10、BOOT11）

以下也是**事後探索性分析**，由使用者當晚新增：

| 檔案 | 內容 |
|---|---|
| boot10_joint、boot10_tdm、boot11_joint、boot11_tdm／SEGMENTS.json、per_burst.tsv | segment_rd.py 的輸出；與 lab_20261224_review_002 重跑的結果逐位相同 |
| boot10_joint_crc_time.tsv、boot10_tdm_crc_time.tsv、boot11_joint_crc_time.tsv、boot11_tdm_crc_time.tsv | crc_time_check.py 的輸出 |
| boot10_noise_hits.txt、boot11_noise_hits.txt | noise_hits.py 的輸出（只有實板場次） |
| stage_times.py → stage_times.txt | 各場 STAGES.jsonl 每個階段的中位數／p95（BOOT09–11） |

- BOOT10 joint 約 250 s 後是備援 SENSE（手機停止送圖，原因未確認）。
- 覆核：[lab_20261224_review_002/REPORT.md](../lab_20261224_review_002/REPORT.md)。
