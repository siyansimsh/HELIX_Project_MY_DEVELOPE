# HELIX_MP4_FRESH_DECODE_MANUAL_HOST_RECOVERY_001

**MP4_RF_APPLICATION_BRIDGE_HOST_READY**  
**LIVE_NOT_EXECUTED**

兩塊不同 MP4 chunks 已各完成一次 **fresh MATLAB Host decode**，CB／TB CRC、decoded TB 與 chunk identity 全部通過。本次新 decoded outputs 經既有 HLXAPPV1 assembler 重組為 **4,193 bytes**，SHA-256 與輸入檔完全相符：

`e49d34e7953c3408549fc6c6ce914048c2a6d558da47513d32ba78d2e09d33e4`

本輪 acquisition processes／TX reservations／triggerTX／triggerRX／board commands 均 **0**。未連接 ZCU208、未啟用實板額度，未重建 application 或 binary，未修改 waveform、BOOT、RTL、ARM firmware、decoder math、其他 Functional Split。原二塊 live 計畫仍未授權。

## MATLAB 與來源

操作者已登入的 Ubuntu native 環境，帳號 `lab609`、PID 1=`systemd`。使用 `/usr/local/MATLAB/R2025b/bin/matlab`：**25.2.0.3150157 (R2025b) Update 4／5G Toolbox 25.2**。既有固定 PHY 的 `nrDLSCHInfo(21504,490/1024)` 確認 C=3／K=7744，接著實際執行原 decoder。沒有嘗試 sandbox MATLAB，沒有跳過 backend hash gate。

- [MATLAB 環境](attempts/native_logged_in_001/MATLAB_ENVIRONMENT.json)、[Host 環境](attempts/native_logged_in_001/HOST_ENVIRONMENT.json)
- [環境命令／exit](attempts/native_logged_in_001/matlab_environment_command.json)、[fresh 執行 stdout](attempts/native_logged_in_001/fresh_decode.stdout)、[stderr](attempts/native_logged_in_001/fresh_decode.stderr)
- [輸入來源 receipt](INPUT_RECEIPT.json)、[執行前 107 個 pinned files](PROTECTED_INPUTS.json)

固定 backend SHA 保持 `7b717c8a8dc474398f18216d26f04e529a5fe3cb1d55cd7452d7c9278e014e30`。acquisition binary SHA 保持 `1b7bb41448c772178719aa1126bbfbea66d9f0eef104f84c5aab2769fb17fcd6`；沒有重編。

## 本次 fresh 結果

| Chunk | 新 MATLAB PID／exit | CB CRC | TB CRC | Payload bytes | Chunk identity |
|---|---|---|---|---|---|
| 0 | 1009590／0 | 3/3 | PASS，remainder 0 | 2624 | PASS |
| 1 | 1010264／0 | 3/3 | PASS，remainder 0 | 1569 | PASS |

每塊 raw 97,440 bytes、decoded TB 2,688 bytes。兩個 raw SHA 不同；兩個 TB SHA 各自對應該 chunk 的準備資料，沒有套用固定 golden TB。

| Chunk | Raw SHA-256 | 本次 decoded TB SHA-256 |
|---|---|---|
| 0 | `167c5fa49feac714d298315d1fcde73e35d5813ff07c5b24d262cae36004c05b` | `9d1bec41eb6a191d35e9eb625c554aefb835859745bf3be53df07dd61ad376b0` |
| 1 | `2138613dc76add6c2e3c4032810aa6b689b1d6cb9b651abd8c4dfc8e37ba564a` | `3cfc0b4740fc81afcfb9ade43a0fe5644056478b78af31e5684a6cf6ef8a1c74` |

使用原封存兩個 synthetic RX raw；沒有使用舊 decoder receipts 或 decoded TB 作為本次 decoder 輸入。每個 receiver workdir 只有 raw／public PHY／PTRS，沒有 TX TB／TX model，`reference_used_for_decoding=false`。兩個獨立新 MATLAB PID、job、exit、backend outputs、summary 與 decoded TB 均保存於：

- [Chunk 0 新 decode](../HELIX_MP4_RF_APPLICATION_BRIDGE_001/offline_checks/fresh_decode_native_logged_in_001/FRESH_CHUNK_ZERO/host_decode/analysis/split7_2x/summary.json)
- [Chunk 1 新 decode](../HELIX_MP4_RF_APPLICATION_BRIDGE_001/offline_checks/fresh_decode_native_logged_in_001/FRESH_CHUNK_ONE/host_decode/analysis/split7_2x/summary.json)
- [本輪完整驗證與所有 evidence hashes](RECOVERY_VALIDATION.json)

## 重組與真實失敗紀錄

首次在同一 Python process 內執行既有 Chrome media validator 時，`subprocess.Popen` 回報 `OSError: [Errno 9] Bad file descriptor`。此時兩塊 fresh decode／CRC 已完成，原 assembler 也產生正確 bytes，但 atomic assembly **沒有發布成功檔案**。原 [wrapper failure receipt](attempts/native_logged_in_001/RECOVERY_RESULT.json) 與 `.partial/FAILED.json` 保留，未改寫為 PASS。

承接相同 fresh decoded TB、manifest 與 analysis，改用**原有 `scripts/helix app assemble` 在獨立 native process**完成收尾，exit 0。沒有重跑兩塊 decoder，沒有從 TX reference 補資料，沒有更改 application／media implementation。[CLI command／result receipt](attempts/native_logged_in_001/ASSEMBLE_CLI_RECEIPT.json) 保存實際來源與 stdout/stderr。這是本次成功的 Host 操作方式；沒有宣稱原單一 process 的 Chrome FD 問題已被修復。

- [已發布 recovered.mp4](../HELIX_MP4_RF_APPLICATION_BRIDGE_001/offline_checks/fresh_decode_native_logged_in_001/received_application/application/assembly_20261014T202155_154376/recovered.mp4)
- [FILE_RECEIPT](../HELIX_MP4_RF_APPLICATION_BRIDGE_001/offline_checks/fresh_decode_native_logged_in_001/received_application/application/assembly_20261014T202155_154376/FILE_RECEIPT.json)：2 unique chunks／4,193 bytes／原 SHA 一致。
- 原有 media validator：Chrome 自動 video decode 到結束，12 frames／160×96；1 presentation drop。音訊 NOT_TESTED，人工播放 NOT_RUN。未把 media 結果當成 RF 驗證。

## 操作紀錄與狀態交接

本次先執行（僅 native Host，無 sudo）：

```bash
cd /home/lab609/HELIX_Project_My_Develope
bash research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_FRESH_DECODE_MANUAL_HOST_RECOVERY_001/MANUAL_HOST_COMMAND.sh native_logged_in_001
```

兩塊新 decode 已完成後，使用既有獨立 assembler 收尾的實際命令：

```bash
fresh_run=research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/offline_checks/fresh_decode_native_logged_in_001/received_application
PYTHONDONTWRITEBYTECODE=1 scripts/helix app assemble \
  --run "$fresh_run" --analysis "$fresh_run/analysis/received_chunks"
```

以上輸出已存在，**本輪完成後停止，不需再執行**。`MANUAL_HOST_COMMAND.sh` 與 MATLAB／decoder logs 均留存供 operator 審閱。

Bridge 的 `OFFLINE_READINESS.json` 現為 `OFFLINE_READY`／fresh=true，引用本輪完整驗證；runtime pins 同步綁定新證據。原 BLOCKED readiness／runtime pins／build receipt／report／checksums 保存於 [before/](before/)，沒有把歷史失敗改標成成功。只更新 readiness 與 provenance metadata，binary／framework／decoder sources 不變。

下一步可以提出既定兩塊資料的 RF 驗證，但 **本輪沒有授權或啟用它**。上限沿用 2 acquisition processes／4 TX reservations／4 triggerTX／2 triggerRX，無 retry、第一筆失敗即停止；實際 BOOT/session／ownership／conducted 接線與網路仍須下一階段確認。A01／A02 舊結果及 shared no-data UNKNOWN 不變。
