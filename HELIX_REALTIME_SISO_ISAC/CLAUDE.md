# HELIX_REALTIME_SISO_ISAC — Claude Code 工作規則

## 專案目標
Real-Time SISO ISAC：連續 RF 串流＋即時影像＋即時 Range–Doppler，具 Checkpoint／Handoff／Pause／Resume。
完整規格：docs/TASK.md。
固定主線：exact 4.900 GHz、BW_LOW、30 kHz SCS、1740 subcarriers、QPSK 490/1024、TX7.2x → RX7.2x → Host。
PFS／mailbox 順序已於 2026-11-24 以 XSim 驗證通過；CDC 首級與 reset 跨時脈的約束收斂已完成。
目前主目標（2026-12-02 起，選項 B）：回到 P3 基線加最小改動。現階段是 P0（只改 Host）：實體 P3 adapter、持續 session、
camera→RF→decoder→Dashboard 串接、saved RF replay 離線驗證，以及 conducted 上板 runbook。
依據：results/rebaseline_eval_001/REPORT.md；P3 協定依據：results/p3_init_contract_001/INIT_CONTRACT.md。
OTA live demo 入口（2026-12-11）：scripts/demo-day --mode ota／ota-offline，--ota-geometry 必填；手冊 runbooks/p3_p0/OTA_DEMO.md。
joint V1（2026-12-23）：入口 scripts/demo-day-joint --schedule joint|tdm，已開放 --mode conducted 與 --mode ota（另有零 RF 的 offline／ota-offline）；實作在 results/demo_prep_005（native_joint2），結果見 results/joint_v1_board_entry_20261223_001/REPORT.md。每次上板仍需使用者當場授權。
demo-day-joint 選項（2026-12-24／25，預設行為皆與未加旗標時相同，詳見該腳本 docstring 與 docs/DECISIONS.md）：
- --gate-profile standard|weak-atten：conducted boot gate 門檻；預設 standard＝原門檻。weak-atten 僅為 10 dB 衰減器劣化的暫時措施，統計與 standard 分開。
- --sequence joint,tdm,...（僅 ota／ota-offline）：一次開機、一次 gate，依序跑多場獨立 V3 session；每場各自授權與 SUMMARY，FAULT 即停後續場次。
- --deferred-sync：Python 端只對授權／續期／STOP／lease 即時 fsync，場次結束一次 syncfs，並寫 DURABILITY.json；SUMMARY 標明寫入模式，結果與嚴格寫入分開統計。
- Serve 只檢查與清理我們自己的 8443（results/serve_scope_20261224_001）；其他埠或路徑變動只記錄不停場；絕不使用 tailscale serve reset。demo-day 本體與 serve_check.py 不改。
- --webcam <裝置>（2026-12-28／29，需搭配 --tuned，joint 與 tdm 皆可）：影像來源改為接在 Host 的 USB webcam（camera_source＝USB_WEBCAM），不啟動也不檢查手機頁面、配對、QR 與 Tailscale Serve 8443。
  實作在 results/demo_prep_007（webcam.py；webcam_probe.py 可先確認裝置並存一張 160×90 JPEG），結果見 results/webcam_20261228_001/REPORT.md。
  webcam 中斷時依既有規則退回固定網格 SENSE，接回後自動恢復。目前只用測試圖樣在 loopback 驗證，真的 webcam 與實板仍是 UNKNOWN。
  joint 沒有新影像時先等 --joint-image-wait（預設 1.5 s，0–5，0＝原本的立即備援；2026-12-29），逾時才送備援 SENSE，結果見同一份 REPORT 第 12 節。
- 開場前（RF 授權之前）若 STOP_ALL.json 的 boot_id 不屬於目前開機就停下並印出改名指令，不自動改名。主機重開機後的檢查（MTU 9000、STOP_ALL、先跑 60 秒 loopback）見 runbooks/p3_p0/DEMO_DAY_A2_OTA.md 第 7 節。

## 路線與範圍守則（2026-12-02，使用者同意）
- P3 基線：BOOT 867e2b05（e81 FSBL／PMUFW＋P3 TX 預載 PL aeba6f5a＋app 75bc63fc），來源 research/HELIX_P3_INTEGRATED_BUILD_20261110_001。
  P0 不改 BOOT、不改 PL、不改韌體、不寫 SD；上板一律用原卡（867e2b05，12/01 restore 已逐檔核對 12/12）。
- Host 協定以 11/11、11/12 的 P3 Host 實際行為為準（mp4_runner／campaign_a::acquire、P3 Guard、experiment_runner 的設定與讀回）。
  任何偏離（例如持續 session、每框讀狀態取代兩框上限、per-grid RX flush）都要寫明理由並可切換回原行為。
- B 線全部凍結，不刪不改：bitstream B（c213540a）、回退 5f290515、候選 B002、B4.x、A1.x、重建 B／C 計畫、TX native、
  相關收據與 docs。不再為 B 線開 Vivado／XSim 或上板，除非使用者另行決定恢復。B 線成果帶回 P3 線前逐項評估（REPORT 第 3 節）。
- P1（P3 RTL 最小改動：TX replay、完成計數加寬、RX 視窗計數）尚未授權；需使用者決定並另行授權 Vivado。
- RF session 一律有界：當次授權、最長秒數與最大 grid 數寫在 session 設定、明確 RF stop（停止 triggerTX、enableRX 0、關 socket）、
  全程收據（TX／RX／狀態／時間線）。conducted 配置沿用 P3（總外部衰減 10 dB），不接天線或放大器，除非另行授權。
- 上板前用 ss／ps 確認 UDP 10000–10002 未被占用、學弟的程序沒有在用板卡；只看不動。
- 歷史參考：bitstream B 的現行參考為 results/ps_board_113_integrated_rtl_rebuild_a_003/impl/work/final.dcp（c213540ad173…），
  回退 5f29051512e6…；B4.1 lab 總結 docs/LAB_20261201_B41_SUMMARY.md。以上僅供查閱。

## 新對話先讀（依序）
1. docs/CURRENT_STATUS.md：精簡狀態、前五 blockers、下一個安全動作
2. docs/TASK.md：任務規格與暫停／恢復程序
3. state/CHECKPOINT.json：status_summary、unresolved、do_not_rerun、board、consumed_claims
4. docs/HANDOFF_CURRENT.md：5000+ 行，追查特定實驗時用 grep 查
Timing 細節以 docs/RX_BOARD_TIMING_REVIEW.md 為準。
~/.codex/memories/MEMORY.md 是 Codex 的歷史規則與經驗，需要時用 grep 查，不必通讀。

## 唯讀安全指令（在 repo 根目錄執行）
PY=/home/lab609/.venv/bin/python3   # 系統 python3 與 repo .venv 都缺 numpy
$PY HELIX_REALTIME_SISO_ISAC/scripts/helix-isac resume-check
$PY HELIX_REALTIME_SISO_ISAC/scripts/helix-isac status
git status / log / diff / show / ls-files（唯讀）
ps / ss / lsof 只用來查看，不對任何程序採取動作

## 不能碰（除非使用者當次明確授權）
- Vivado／XSim／DCP 開檔（P3 DCP 額度為 0）、BOOT、bitstream、部署、接線、任何新 RF
- do_not_rerun：11-11 的 47-chunk campaigns、11-12 的 single JPEG campaigns；p3_campaign 保持 STOP
- 已消耗的 RECEIVE_CLAIM.json：results/isac_single_conducted_ready_20261112_00{2,3,4}
- 歷史收據（含 FAILED）：不覆寫、不刪除；更正一律另存新檔
- 自動產生的 docs/CURRENT_STATUS.md、HANDOFF_CURRENT.md、PROGRESS.md：不手改，不執行 recover-docs
- 只有使用者明確授權時，才能推送 feature/realtime-siso-isac 這個分支（2026-12-15 由 feature/20261113-realtime-siso-isac 改名，亦為 GitHub default branch）；禁止 --all、--mirror 和 refs/codex/*
- 改寫歷史；禁用 git add -A／git add .（工作樹含 TB 級資料，只能白名單 add）
- 共用 MATLAB worker 原檔、.lic 與 license 設定
- 他人程序（例如 m114064552 的 run_rf_stream.py）及其埠、檔案
- 11/11、11/12 已成功的實驗、收據與 bitstream
- 暫存檔只能放在 session scratchpad（/tmp/claude-*）；repo 內不得建立暫存檔
- 已授權的 Vivado／XSim 執行中，只要需要計畫外的網表修改（例如 IP 邊界補埠、接常數、改接負載），或同一個步驟連續失敗 3 次，就先停下來回報；不要自行改流程後重試

## 證據原則（沿用 Codex 慣例）
- Host／XSim／OOC／DCP 的 PASS 不等於實板或 RF 資格；未觀察者保持 UNKNOWN
- 新輸出寫入 results/ 的新目錄，不覆寫既有 root
- 不以 git HEAD、同名檔或相近時間戳推斷部署身分或配對交易
- 0xB000D030 永久不得作為 BOOT 身分判斷
- Vivado license 錯誤歸類為 BLOCKED，不算設計 FAIL
- 一律以繁體中文回覆

## 範圍
repo 根目錄其他資料夾（HELIX、HELIX_2022_license_run*、fpga、arm_baremetal_app、experiments、research 等）
屬於歷史或其他用途，需要時才查。

## 共用環境
- 這台主機與 ZCU208 與學弟（帳號 m114064552）共用。他會跑自己的通訊系統（例如 run_rf_stream.py --wireless）
  並使用 Vivado。除唯讀檢視（ps／ss）外，不得動他的程序、埠與檔案。
- 啟動 Vivado／XSim 前，先用 ps 確認有沒有其他人的 Vivado 在跑，並把結果告訴使用者；
  遇到 license 錯誤歸類為 BLOCKED，不重試、不改 license 設定。
- 板卡專網 enp2s0（主機 192.168.5.1、板卡 192.168.5.128）平常是 NO-CARRIER，只有使用者在 lab 開板時才會連線。
  本子專案第一次上板是 2026-11-30（docs/LAB_20261130_SUMMARY.md）；上板前先核對該總結列出的三個 HW/SW 契約缺口。

## 已知問題
- state/CHECKPOINT.json 的 status_summary 只能用 `helix-isac checkpoint --status-summary <JSON>` 更新（2026-11-24 新增），
  不手動修改；目前內容來源為 docs/status_summary/STATUS_SUMMARY_20261130_LAB.json。timing 細節以 docs/RX_BOARD_TIMING_REVIEW.md
  文末「RTL 完整重建（rtl_rebuild_004）」與「升格紀錄」為準。
- Host 測試（scripts/test，2026-12-29 實測 1131 項）：1 failure、10 errors，共 11 項，皆為既有問題、與現行程式無關；測試與釘選都沒改。
  - test_runner 2 項：歷史 gate 釘選的是更早的 cli.py SHA，列在 unresolved。
  - 歷史證據測試 9 項：系統執行檔 SHA 與釘選不符（/usr/bin/python3.10 6 項、x86_64-linux-gnu-g++-11 2 項、cc1plus 1 項）。
    原因是系統自動升級（dpkg.log：python3.10 於 12/08，gcc／g++-11 於 12/13、12/15）。詳見 results/webcam_20261228_001/REPORT.md。
- results/（約 1 TB）與 state/generations/（約 19 GB）被 .gitignore 排除、沒有 git 備份，由使用者自行備份，不要動。

## results/ 去重（2026-11-24）
- 子專案以外的減重暫存區（/home/lab609/.helix_trash/20261124/）說明見根目錄 CLAUDE.md；其中 58 個被 Host 測試收據引用的檔案已於 2026-11-24 還原。
- results/ 內 Vivado 生成的 IP 函式庫與生成檔（*_rfs.*、*.gen/、.ip_user_files、.cache/ip、IP 輸出產物）已有 182,928 個重複副本改成唯讀 hardlink（6,814 個代表 inode，釋放約 413 GB）。這些檔案共用 inode：不得直接覆寫、chmod +w 或就地編輯，否則會同時改到所有副本。需要修改時，先刪除該路徑再寫新檔，或用還原腳本解除該目錄的連結。
- xsim.dir/、DCP、bitstream、收據（json/md/tsv/txt）未去重；依賴鏈、blockers 相關目錄與當日修改的目錄也被排除（清單見 results/_cleanup_audit_20261124/exclusion_inputs/）。
- 備份 results/ 一律用 rsync -H；不加 -H 時每個連結會展開成獨立檔案，備份體積不會縮小。
- Manifest：results/_cleanup_audit_20261124/dedup_apply_002/manifest.tsv（雜湊見同層 MANIFESTS.sha256）
- 還原：python3 -I -B results/_cleanup_audit_20261124/scripts/dedup_restore.py --manifest <上述 manifest> --out results/_cleanup_audit_20261124/restore_<NNN> [--prefix 頂層目錄,...]，說明見同目錄的 DEDUP_RESULT.md。

## 維護
工作告一段落時提議更新本檔，經使用者確認後才寫入。
每完成一個工作單元，都要同步更新 docs（EXPERIMENT_INDEX、相關的 review 文件、DECISIONS；手動文件只追加，舊數字加註「已被 X 取代」），再提出 commit 白名單。
