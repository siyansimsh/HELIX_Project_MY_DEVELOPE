# candidate_007：可重用 Batch ID 入口

2026-10-20；承接 `HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001`。結果：**`HOST_BATCH_ID_REUSE_OFFLINE_PASS`／`LIVE_NOT_EXECUTED`**。

已將 candidate_006 的固定 Batch ID 改為執行時身分。未來在本候選的固定範圍內，新批次只需新的 proposal、run context 與明確有效授權；**不用修改 source、更新舊 pins 或重新編譯**。本候選仍只排程原 Chunk 1，10 dB、1 acquisition／1 worker／2 TX reservations／2 triggerTX／1 triggerRX／0 retry；沒有擴張成其他 chunk、PHY 或可任意更換來源的 runner。

## 修改與身分

| 項目 | 本次結果 |
| --- | --- |
| Parent | `prepare --batch-id` 接受 1–58 個 ASCII 英數、底線或連字號；proposal、authorization、claim 與續行檢查綁定同一批次。 |
| Child／C++ | 檢查 Batch ID 格式與 session／run context 一致性；原有 proposal／authorization／claim／readiness 關聯檢查保留。 |
| 固定來源 | 編譯時 binding 與 chunk plan 改記 `batch_id_policy`，不保存某筆 batch；原 Chunk 1 的 waveform、TB reference、2393-byte 有效長度及 2922-byte padding 不變。 |
| Prepare | 來源核對成功後，產生該 proposal 專用的 `OFFLINE_READINESS.json` 及 `AUTHORIZATION_INACTIVE.json`。readiness 僅表示來源／綁定核對，不是新增 PHY 或 RF PASS。 |
| 保護 | 原授權期限、消耗標記、持久 claim、板卡 lock、PCAP 前置條件、來源 hash、額度、防覆寫、防重放、stop gate 均保留。 |
| Acquisition | `config`、`ApplicationHardware`、base、barrier、cleanup 與 linked inputs 維持原版本；未改 RFDC、timeout、decoder 或 waveform。 |

Binary：[`../acquisition_candidate_007_build_001/build/mp4_runner`](../acquisition_candidate_007_build_001/build/mp4_runner)，1,087,984 bytes。

```text
SHA-256 e0d8885249bca4e8a100545be414fd7e6b1ea02fbbcbcf9f55cda49d4257d25d
```

完整索引：[SOURCE_IDENTITY_007.json](SOURCE_IDENTITY_007.json)、[BINDING.json](../acquisition_candidate_007_build_001/BINDING.json)、[BUILD_RECEIPT.json](../acquisition_candidate_007_build_001/BUILD_RECEIPT.json)。一次 compile（6.005 s）＋一次 link（0.055 s）；完整 stdout／stderr 在 build root，沒有再次重編。編譯有繼承來源的 Boost／linkage 警告，exit 0。

必要差異：[parent](diffs/parent.patch)、[child](diffs/run_chunk.py.patch)、[C++](diffs/mp4_runner.cpp.patch)、[builder](diffs/source_builder.patch)。其中 C++ 僅將固定字串比對改為格式／長度檢查，既有 session 與 parent authority 比對未移除。

## 局部離線檢查

[LOCAL_CHECKS.json](LOCAL_CHECKS.json)：9 個測試方法均完成通過；同一 binary／同一 Chunk 1 plan 使用 `MOCK_REUSABLE_A` 與 `MOCK_REUSABLE_B`，沒有為第二個 Batch 編譯。

| 檢查 | 證據與邊界 |
| --- | --- |
| 不同合法 Batch | 正式 prepare／proposal 驗證及兩份 compiled configuration-only layout 通過；binary SHA 前後相同。 |
| Parent／child 正向身分 | 兩個 Batch 的 Python 純函式驗證通過。測試將 Python 時鐘固定於 2000 年；child 的 plan argument 輸出基底指向 research fixture。未執行正向 live orchestration。 |
| C++ 動態 Batch | 實際新 binary＋sealed plan 接受兩個新 ID，接著由未修改的 `PARENT_AUTH_EXPIRED` gate 拒絕；不是完整 live 授權鏈通過。 |
| 拒絕 | 已消耗授權、重複 claim／輸出、來源／plan hash 不符、session／context Batch 錯配、不合法 ID、未啟用及過期授權均被拒絕。 |
| 舊版本保留 | candidate_006 及其 build 的 43 份既有檔案與執行前 hash 相同。原 acquisition 實作與 child plan 除 batch metadata 外相同。 |

所有落盤的授權測試資料不是 inactive 就已於 2000 年過期；沒有新增有效 RF 授權。C++ 拒絕測試沒有持有板卡 lock，也未進入 acquisition。初次測試有一個斷言預期字串 `hash`，實際正確拒絕訊息是 `pinned file mismatch`；[原 FAIL 紀錄](tests/run_001/TEST_RESULT.json)與當時測試 source 保留，只修正斷言並[重跑該方法](tests/run_002/TEST_RESULT.json)，正式候選未改動。

本輪 **0 MATLAB 啟動／0 decode／0 waveform generation／0 board commands／0 RF**。未重新分析舊 raw，未建立新 live batch claim。

## 未來可重用命令

工作目錄 `/home/lab609/HELIX_Project_My_Develope`。以下 Batch ID 是示例，尚未建立或授權；每筆使用新的未使用 ID 與 proposal 目錄。

```bash
HELIX_ENTRY=research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/acquisition_candidate_007/host/run_live_batch.py
HELIX_BATCH=HELIX16QAM_CHUNK1_NEXT_001
HELIX_PROPOSAL="research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/proposals/$HELIX_BATCH"

PYTHONPATH=scripts PYTHONDONTWRITEBYTECODE=1 python3 "$HELIX_ENTRY" prepare \
  --binding research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/acquisition_candidate_007_build_001/BINDING.json \
  --worker-adapter research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/worker_adapter_001/SOURCE_IDENTITY.json \
  --batch-id "$HELIX_BATCH" --output "$HELIX_PROPOSAL"
```

此命令只準備檔案，不啟動 MATLAB／板端或取得 RF 額度。`--batch-id` 會推導 `_C1` attempt、batch output 與 capture output。若只需核對已準備 proposal，可用 `check --proposal "$HELIX_PROPOSAL/PROPOSAL.json"`。

下一輪確認現場與明確 RF 授權後，由既有流程建立綁定該 proposal 的 `AUTHORIZATION_APPROVED.json`；不因 prepare 成功自動啟用授權。使用同一個一般使用者 Terminal：

```bash
sudo -v && PYTHONPATH=scripts PYTHONDONTWRITEBYTECODE=1 python3 "$HELIX_ENTRY" execute-live \
  --proposal "$HELIX_PROPOSAL/PROPOSAL.json" \
  --authorization "$HELIX_PROPOSAL/AUTHORIZATION_APPROVED.json"
```

`execute-live` 內含既有 preflight、lock 下二次核對與一次性 claim；未授權、過期或已消耗即拒絕。本輪未執行上述 live 命令。

本次只完成 Host 入口修補；10 dB 類比過載裕量仍未量測，前段 OFDM grid 異常根因未確認。下一筆 Chunk 1 RF 對照仍待新授權，沒有跨 batch MP4 重組或新增可靠性實驗。
