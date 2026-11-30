# 本目錄的清單與 probe 已被取代

日期：2026-11-30。使用者決定。本目錄原檔都不修改。

## 被取代的檔案（11/30 lab 不要用）

| 檔案 | sha256 |
|---|---|
| `LAB_CHECKLIST_20261130_COMBINED.md` | `35d7f11b5b05320affeaf52070ebe8d0a3711a7195589a1bbcaa31ba9dab7af1` |
| `lab/a1_probe.py` | `098387d3b2be17987057e51693c96f91600731e278266ca603083008f74b08b6` |

取代者：Host 候選 001，2026-11-30 由使用者凍結。

- 根目錄：`results/lab_readiness_20261129_001/`（`READINESS.json`、`KIT.sha256`、`validation_002/RESULT.json`）
- 操作清單：`runbooks/lab_nov30/QUICK_START.md`、`runbooks/lab_nov30/COMBINED.md`
- 工具：`lab/nov30/probe.py`

## 原因：`wd-arm` 送出的命令不會被執行

`a1_probe.py` 的 `send()` 送出的是 `text + '\n'`（第 80 行），所以 `wd-arm` 送的是 `wdArm\n`。

舊命令解析器以 `strtok(strLocal, " ")` 取命令名稱，只用空格切開。沒有參數時，取到的名稱會是 `wdArm\n`，對不到任何命令，板子把它當成未定義命令，**watchdog 不會武裝**。不帶參數的命令必須以 SDK 格式送出：名稱、空格、換行（`wdArm \n`）。

- 帶參數的命令（`wdStat <i>`、`wdPauseTest <ms>`、`readReg <addr>`、`triggerRX …`）不受影響。
- 但同一份清單的 S1.7 之後各步都以武裝成功為前提，所以整份清單一起作廢。

這個問題由 Codex 在 Host 候選 001 的 parser 測試中發現（`tests/lab_nov30/parser_checks.py`，以實際 C parser 驗證）。

## 仍然有效的檔案

`boot/BOOT_A1.bin`（sha256 `c51b5ad57ed574485648854ace60d9d824907614fc2f45a44a8d59a6d000a868`）和 `boot/BOOT_A1_MANIFEST.json` 仍是 Stage 1 的 A1 映像。Codex kit 直接引用這個路徑（`lab/nov30/images.py`、`runbooks/lab_nov30/COMBINED.md`），不要移動或改名。
