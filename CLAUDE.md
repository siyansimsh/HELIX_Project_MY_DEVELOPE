本 repo 目前的工作集中在 HELIX_REALTIME_SISO_ISAC，其餘資料夾是歷史或其他用途，需要時才查。

@HELIX_REALTIME_SISO_ISAC/CLAUDE.md

## 專案減重暫存區（2026-11-24）
- 位置：/home/lab609/.helix_trash/20261124/（約 54.5 GB，目錄唯讀，保留原路徑結構）。內容：子專案以外的 Vivado 可重建檔（.gen/.cache/.Xil/xsim.dir/ip_user_files/.jou）、9 個與現行檔逐 byte 相同的 BOOT.bin/bit 備份、32 個已壓縮為 .zst 的原始 csv/tsv 原檔。
- 預計清空日期：2026-12-08。清空前先 dry-run 與 resume-check，指令見 results/_cleanup_audit_20261124_project/RESULT_20261124.md。
- 還原：chmod -R u+w /home/lab609/.helix_trash/20261124 後執行 python3 -I results/_cleanup_audit_20261124_project/scripts/stage_restore.py --manifest results/_cleanup_audit_20261124_project/staging/manifest.tsv [--prefix 原路徑前綴] [--batch 批次]
- 舊 Vivado 專案若打不開或缺 .gen，先查 manifest 再還原，不要直接重新產生覆蓋。
- 已壓縮的資料：同目錄有 COMPRESSED.json（原檔名、SHA-256、解壓指令 zstd -d --long=31）。
- 子專案以外另有 30,095 個檔改成唯讀 hardlink（manifest：results/_cleanup_audit_20261124_project/dedup_apply_001/manifest.tsv），不得直接覆寫；還原用 DEDUP_ROOT=/home/lab609/HELIX_Project_My_Develope 搭配同目錄的 scripts/dedup_project/dedup_restore.py。
- 備份一律用 rsync -H。
- ~/Xilinx_2022.2_clean 是 WebPACK 版、不能用於 HELIX；tests/run_ldpc_3cb_lastin_timing_sim.sh 的 VIVADO_HOME 預設值指向它。在使用者確認學弟沒在用之前，不要刪除這份安裝，也不要修改這個腳本。
