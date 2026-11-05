# HELIX16QAM_TWO_CHUNK_002 — Operator command

此批次已獲操作者核准；有效期限至 **2026-10-19T14:52:45Z**。上限：2 acquisitions、1 persistent MATLAB worker、4 TX reservations、4 triggerTX、2 triggerRX、0 retry。candidate_004 的 proposal 與兩塊離線 layout 已通過檢查。

Codex 的 native-host preflight 停在 `sudo -n true`：Codex process 看不到本機 sudo credential cache。這次沒有消耗新 authorization，沒有建立 claim／batch output，也沒有板端命令或 RF。請在既有 Ubuntu 專案終端（不要在 Screen/UART 分頁）執行以下整段；密碼只在該終端輸入。Runner 本身以 `lab609` 執行，不要整段加 `sudo`。

```bash
cd /home/lab609/HELIX_Project_My_Develope
sudo -v
PYTHONPATH=scripts PYTHONDONTWRITEBYTECODE=1 python3 research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/acquisition_candidate_004/host/run_live_batch.py preflight-live --proposal research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/proposal_002/PROPOSAL.json --authorization research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/proposal_002/AUTHORIZATION_APPROVED_FOR_NEW_SESSION.json && PYTHONPATH=scripts PYTHONDONTWRITEBYTECODE=1 python3 research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/acquisition_candidate_004/host/run_live_batch.py execute-live --proposal research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/proposal_002/PROPOSAL.json --authorization research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/proposal_002/AUTHORIZATION_APPROVED_FOR_NEW_SESSION.json
```

If preflight fails, stop and report its exact message. Once `execute-live` starts, do not rerun it even if it returns an error; this batch is no-retry. The task report and MP4 output are published only by the batch after actual capture and validation.
