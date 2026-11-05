# 待新授權命令：兩塊16QAM有聲片

本輪只準備，**以下live命令未執行**。`proposal_001/AUTHORIZATION_INACTIVE.json` 是無效模板，不能視為授權。只有下一輪使用者明確授權後，才可建立新的 `AUTHORIZATION_APPROVED_FOR_NEW_SESSION.json`；目前此檔不存在。需填入當時operator（至少3字元）、session_id（至少6字元）、既有UART log、BOOT／20dB／獨占／網路／UART確認，以及 `YYYY-MM-DDTHH:MM:SSZ` UTC到期時間；proposal與budget不可更改，不能沿用舊campaign或已consumed authority。

從repository root執行；Host-only proposal檢查不連板：

```bash
cd /home/lab609/HELIX_Project_My_Develope
PYTHONPATH=scripts PYTHONDONTWRITEBYTECODE=1 python3 research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/candidate/run_live_batch.py check --proposal research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/proposal_001/PROPOSAL.json
```

**取得新的兩塊live授權之後**，先於原生Ubuntu同一operator session執行有限preflight。這會檢查現行授權、native host、專用NIC／route、port與board lock，仍不送板端命令：

```bash
PYTHONPATH=scripts PYTHONDONTWRITEBYTECODE=1 python3 research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/candidate/run_live_batch.py preflight-live --proposal research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/proposal_001/PROPOSAL.json --authorization research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/proposal_001/AUTHORIZATION_APPROVED_FOR_NEW_SESSION.json
```

授權仍有效且preflight通過後，執行唯一正式入口：

```bash
PYTHONPATH=scripts PYTHONDONTWRITEBYTECODE=1 python3 research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/candidate/run_live_batch.py execute-live --proposal research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/proposal_001/PROPOSAL.json --authorization research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/proposal_001/AUTHORIZATION_APPROVED_FOR_NEW_SESSION.json
```

Batch固定 `HELIX16QAM_TWO_CHUNK_001`；raw／PCAP由每個acquisition的RUN_BINDING取得，不能從campaign目錄猜選。預定批次root為 `results/operator_campaigns/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/HELIX16QAM_TWO_CHUNK_001`，兩個child roots由proposal列明。若namespace或consumed claim已存在，立即拒絕，不刪除／覆寫／retry。

上限：**2 acquisition processes、1個獨立persistent MATLAB process、4 TX reservations、4 triggerTX、2 triggerRX、0 retry**。Chunk0的本次transport、fresh CB6／TB CRC、原wire身分與DATA_READY全部通過後才進Chunk1；兩塊都通過才呼叫saved-live postprocess。無自動播放。

成功後該batch的 `LIVE_POSTPROCESS_HANDOFF.json`、`postprocess_receipts/POSTPROCESS_RESULT.json` 及其recovered descriptor是唯一資料交付入口。若僅後處理失敗，保留RF／decode證據與已消耗額度；任何另次Host後處理必須使用同一handoff與新的明確output／receipt目錄，不能重新execute-live補做。

本輪不建立上述有效授權，也不執行有效授權的preflight-live或execute-live。唯一無效授權拒絕測試已在任何Host/network/board preflight前停止，與真正live執行分開記錄。
