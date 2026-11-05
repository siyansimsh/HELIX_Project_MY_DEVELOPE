# HELIX 16QAM 有效 synthetic job 交接補充報告

日期：2026-10-19（Asia/Taipei）

所屬任務：`HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001`

結果：**`MP4_16QAM_VALID_JOB_HANDOFF_PASS`／`LIVE_NOT_EXECUTED`**

本補充只結案 smoke fixture 修正及一筆有效 job 的完整 Host 交接。原任務的失敗嘗試、原始 receipts 與報告均保留；本輪沒有連板、發 RF、建立授權、執行 candidate acquisition binary、重組影片或播放。

## Fixture 修正與輸入預檢

前次 smoke 使用 `shutil.copytree(source, archive, ignore=ignore_patterns('analysis'))`。來源 JOB archive 本身已包含舊的根層控制／結果檔：`DATA_READY.json`（SHA-256 `75bd8e4940b9e38071d6a1e5eebe3705f857211e75310c35ca4f206d4a37c869`）、`JOB_RECEIPT.json`（`c822f85d9a8c7ea3c2716058e8d48d05b57616aadc787039374f5b782199bd3a`）、`RECEIPT_WRITE_TIMING.json`（`e47b03c1e8a23aaa5f3303bfbcee4feead287176150fd731dbb7f4135c5ca053`），以及 `preview/PENDING.json`、`preview/RESULT.json`。舊 DATA_READY 的 hash 與前次碰撞證據相同。這些檔案被整包複製後占用了新 job 的 no-overwrite 發布位置。

本輪新增的 [recovery_smoke.py](recovery_smoke.py) 只修 fixture 準備：不複製舊 JOB/run/analysis 目錄，而是建立全新 `WORKER/jobs/JOB_000`，以白名單複製 raw、plan、`public_phy.mat`、`ptrs.mat`、`phy_contract.json`，並重新產生 manifest、run context、worker config 與 batch context。reference 僅保留於新 run context，MATLAB job 不含 reference；它只在 fresh decode 完成後供 `pd.validate_decoded` 比對。正式 worker、candidate、decoder math、waveform 與原 evidence 均未修改。

MATLAB 啟動前，實際 smoke 使用的 archive validator 和路徑生成邏輯均已通過。新 job archive 的檔案集合恰為 7 個白名單檔案（含 manifest seal），不存在舊 DATA_READY／ACCEPT／receipt／analysis 輸出。manifest、profile、raw SHA、run/job/attempt 身分、worker output path 與控制標記空位均核對通過。預檢記錄為 [PREFLIGHT.json](run_001/PREFLIGHT.json)；當時 MATLAB、decode、板端命令與 RF 計數均為 0。

輸入及執行身分沿用已封存 receipts 核對：candidate_003 binding SHA `115eab0cf6ee155320598dac7cd1f89f8c9de46e36954eff8584f1bf43db2654`、candidate binary SHA `707f1673c4b81b7a4b9936676e13b21ac3af200753a7a55abc3457184ebada1f`（僅身分核對，未執行）、16QAM worker identity SHA `ff3833ef7b6399d6768b90a8613452c54fe8430edf0130edb09743703833e4a3`、profile contract SHA `8790a260fcefe33d717b7ce7e744d506a10ab942c32a0501eb50a29af230a60a`。raw 為 97,440 bytes，來源及新副本 SHA 均為 `ad6966b345b360ba2d15b50fb49f65e6b659b64f7a5f4d29cdbeaf065b2fd162`。

## 一筆有效 job 的交接結果

唯一一筆工作使用新 attempt ID `SYNTHETIC_RECOVERY_001_CHUNK_0`，由既有 `CaptureClient`、Host analysis dispatcher、sealed persistent MATLAB worker 與固定 decoder 處理。worker 依新 run context 提交動態 job，沒有讀取舊 decoded TB 或答案 cache。MATLAB fresh decode 回報 `JOB_DECODE_PASS`；Python 解碼後核對為 CB CRC **6/6 PASS**、TB CRC **PASS**、Chunk 0 identity **PASS**，有效 application bytes 為 5,315。decoded TB 為 5,379 bytes，SHA-256 `72b1b324707fe3f3183fa3b3fa80b730178e8925b93733f9d8f6cb45e2296e41`，與 Chunk 0 reference 相符；reference 使用標記為 `POST_DECODE_COMPARISON_ONLY`。

正式 [JOB_RECEIPT.json](run_001/WORKER/jobs/JOB_000/JOB_RECEIPT.json) 保存後，新的 [DATA_READY.json](run_001/WORKER/jobs/JOB_000/DATA_READY.json) 發布為 `VALIDATED_DATA_READY`，preview 明確為 `PENDING`。worker 收到 [ACK_000.json](run_001/WORKER/ipc/ACK_000.json) 的 `ACCEPT`，`done_sha256` 與本次 DONE receipt 相符；最後 [WORKER_EXIT.json](run_001/WORKER/WORKER_EXIT.json) 為 `COMPLETE`、`attempt_count=1`、`accepted_count=1`、exit 0，[PROCESS_EXIT.json](run_001/WORKER/PROCESS_EXIT.json) 亦為 exit 0 且記錄已接受 job `[0]`。沒有生成 preview PNG 或假造 preview COMPLETE。

解碼 stdout/stderr 已保存，兩者均為 0 bytes；worker 與 Python IPC receipts 提供完整終態及錯誤欄位。獨立的 [POSTCHECK.json](run_001/POSTCHECK.json) 再以既有 archive／decoded validators 核對 CRC、TB SHA、identity、receipt、DATA_READY、ACCEPT 與正常退出，結果 PASS。原任務的 `REPORT.md` 與 `SMOKE_GATE_RESULT.json` hash 均與原 source identity 相符，未被改寫。

| 單筆 Host smoke 計時 | 實測 |
|---|---:|
| MATLAB process spawn → driver ready | 5.250 s |
| MATLAB process spawn → initialized ready | 5.589 s |
| job submit → DONE observed | 721.03 ms |
| analysis decode 呼叫總耗時 | 723.64 ms |
| necessary post-decode validation | 1.132 ms |
| receipt 保存 → DATA_READY | 0.265 ms |
| DATA_READY → ACCEPT | 0.096 ms |
| ACK → MATLAB process exit | 4.278 s |
| spawn → process exit | 10.600 s |

以上是一筆 saved synthetic raw 的交接計時，不是效能 benchmark、RF PHY throughput 或 live goodput。

## 操作命令與界線

從 repository root 重現本輪的準備與單筆執行入口：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/recovery_001/recovery_smoke.py prepare
PYTHONDONTWRITEBYTECODE=1 python3 research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/recovery_001/recovery_smoke.py execute --root research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/recovery_001/run_001
```

本次各執行一次 prepare 與 execute；MATLAB launch/process/decode jobs 均為 **1**，沒有 retry。此隔離 root 已含 launch marker 與完成 receipts，execute 入口會拒絕再次啟動。board commands、acquisition processes、RF TX、TX reservations、triggerTX、triggerRX、live authorization 均為 **0**。僅 Chunk 0 smoke 通過；第二塊、影片 assembly、媒體解碼與 live RF 仍未執行。本結果只解除「有效 job → fresh decode → DATA_READY → ACCEPT → worker 正常退出」的 synthetic Host 交接阻塞，不能視為兩塊 live 16QAM 或 RF qualification。

最終機器可讀結果為 [RECOVERY_RESULT.json](run_001/RECOVERY_RESULT.json)；保留此前失敗證據，不將舊 attempt 追改成 PASS。
