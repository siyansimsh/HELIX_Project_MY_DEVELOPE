# 11/30 操作入口 · Host 凍結候選 001

**第一個指令只校驗 Host kit。** 先在 Bash 執行以下初始化，逐行確認成功。候選由使用者審查及決定凍結。現場共用時段、SD、上電、各階段及 ARM、破壞性 pause 均依當次授權。S1.10 此版跳過。

```bash
cd /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC
R="$PWD/results/lab_readiness_20261129_001"
K="$R/kit"
PY=/home/lab609/.venv/bin/python3
(cd "$R" && sha256sum -c KIT.sha256)
"$PY" -IB "$K/images.py" A
"$PY" -IB "$K/images.py" B
"$PY" -IB "$K/images.py" A1
```

kit 每項 OK。A、B 任一缺失或不符，停止該映像與依賴流程；只有 A1 不符時可完成 A／B 並還原 SD。三份都符合才有資格考慮 G8。三個結果要獨立記錄。

**依序開啟同一 kit 的 [完整操作清單](COMBINED.md)。** 它包含實際 SD 檢查與還原指令、UART 設定、逐步預期值及停止條件。以下是快速查找表。

|順序|操作員決定與輸出|
|---|---|
|0、1|現場確認同意、板卡／埠空閒、RF 終端、Host 路由與 SD 身分；建立全新 `$L`；備份全卡並驗 SHA。|
|A|開 UART → BOOT-A 冷啟 → 僅觀察 readReg、鏈路與 UART → 斷電。|
|B|換 BOOT-B → 冷啟／時脈／RFDC → PFS1 → RX8 65536 B → RX7.2x 97440 B 觀察 → 收尾 readback。|
|G1–G9|逐項記錄值與證據。任一缺漏就還卡。全數成立、另獲 Stage 1 授權才換 A1。|
|S1.4–6|開機、DMA／PFS1／owner → `three-rx` 共三筆。|
|S1.7–9|另確認 ARM → 單次 `wd-arm --authorize-arm` → `heartbeat` → `stress`。回覆不明即保留現場、停止。|
|S1.10|填「TX 未做／Q3 BLOCKED」。|
|S1.11–12|經另行授權，60 ms 單次，檢查結果才考慮 150 ms 單次；收 UART、分析、斷電。|
|R|比對原卡備份，還原並核對完整 SD 清單，卸載、歸還。|

每筆 probe 在 `$L/{A,B,A1}/步驟/` 保存 `wire.jsonl` 與 `result.json`。擷取子目錄另有原始 bytes 與 receipt。預期異常只有 A 的限定觀察、B 的 RX7.2x 完全無資料且控制正常、最後一次破壞性測試。不要把 shell 非零一律改判 PASS。
