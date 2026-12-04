# 同一張卡的 AGC Vref A/B

使用已取得 K1 的 P3PD、P3PDU 或 P3PDUA，外部 10 dB conducted、原 frame101、DSA 0 dB（raw 0x1B）、每輪 N=16。先完成當次冷開機程序與操作者授權。A/B 輪序 800 → 512 → 800，各輪分別存檔。保持同一個 BOOTSESSION。舊版 build 的原始碼、二進位及歷史收據留在原處。[建置與離線驗證](../../results/p3_session_ab_002/REPORT.md) · [判讀與停止條件](../../results/p3pd_snr_pss_model_001/AB.md)

以下在子專案根目錄設定。K1 指本次已確認仍在卡上的映像。每個 TAG 只用一次，R 可以包含底線及多層目錄。SUFFIX 為明確的實驗識別字，整個 run ID 只用 ASCII 英數、底線、連字號，最長 64 字元。

```bash
PY=/home/lab609/.venv/bin/python3
P="$PWD/results/p3_session_ab_002"
W="$PWD/results/p3_replay_test_003/inputs/frame101_Waveform_0.bin"
: "${R:?本次新的 results 證據目錄}" "${K1:?本次的 put_K1.json}" "${BOOTSESSION:?本次冷開機 ID}"
TAG=A1
SUFFIX=AGC01
G=0x80000320
RID=$("$PY" "$P/run_id.py" --session-id "$BOOTSESSION" --tag "$TAG" --suffix "$SUFFIX") || return 1 2>/dev/null || exit 1
"$PY" -B "$P/host/p3-session-ab" authorize --output "$R/${TAG}_AUTH.json" \
  --run-id "$RID" --session-id "$BOOTSESSION" --operator "$USER" --card-readback "$K1" \
  --max-seconds 60 --max-grids 16 --replay-copies 16 --adc2-dsa-db 0 --agc-word "$G"
```

授權完成且操作者決定開始這一輪，再執行一次下列指令。B1 設 G=0x80000200，A2 回 0x80000320，重新產生各輪 RID 與授權。

```bash
"$PY" -B "$P/host/p3-session-ab" run --run-dir "$R/$TAG" --build "$P/host" \
  --authorization "$R/${TAG}_AUTH.json" --run-id "$RID" --grids 16 --max-seconds 60 \
  --replay-copies 16 --waveform "$W"
```

記錄 ISR、DSA/AGC 原值／設定雙讀／還原雙讀、開窗、收回與配對、DONE32、lost、SNR/EVM。當輪停止及 cleanup 維持舊流程；STOP 使用該輪的 STOP_REQUEST.json 或 Ctrl-C。
