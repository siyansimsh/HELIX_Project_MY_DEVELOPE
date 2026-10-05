# 2026/10/06 單次 RX7.2x 收發與 Monitor 操作卡

**狀態：READY_FOR_OPERATOR_REVIEW_NOT_RF_VALIDATED**

本卡依 2026/10/05 的工作樹、來源與既有輸出準備。當前任務只完成離線 plan、Host wrapper 編譯/mock 與歷史 Monitor replay；本輪 RF TX = 0，沒有存取板卡。C 節的發射命令尚未取得本次授權，不得現在執行。

本操作只針對一筆 canonical payload：exact 4.900 GHz、BW_LOW、SCS 30 kHz、n_re=145、QPSK、490/1024、TX7.2x→RX7.2x，1 次 RX-disabled priming 加 1 次 measured TX，總 TX reservation 上限 2。它不涵蓋 RX6、RX7.3、MP4、其他 payload、cross-boot 或 Monitor-on-during-RF 的非侵入性結論。

## 1. 目前證據與停止點

工作目錄為 /home/lab609/HELIX_Project_My_Develope，分支 checkpoint/2026-10-01-helix-state，HEAD 8e5484cf10682ca6e7c1dd707179974561ea43f7。

- 共用 ./scripts/helix 可建立 Host plan 與封存 live capture；目前 plan 明確寫 live_ready=false。它要求新的 plan-bound authorization、session/BOOT metadata、UART/PCAP observers、eligibility record，以及經審查的 non-campaign-bound backend。
- Fresh016 原順序 A／pre-arm B 六筆歷史配對為 A=3/3、B=3/3，同一個 FRESH016_OPERATOR_ATTESTED_20260930 session、固定 payload；該 campaign 的 12 次 TX reservation 已用完。舊 runner 與 approval 不可重用。
- Fresh016 Monitor ON/OFF campaign 在 2026/09/30 停於 PRECHECK_STOP_OBSERVER_AUTH_REQUIRED；Run A、Run B 均未執行，TX=0。不能從此結果宣稱 Monitor 在 RF 收發期間不影響 acquisition。本卡安排 capture 和 decode 完成後才開 Monitor。
- ./scripts/helix profiles list 的描述字串提到 Monitor OFF/ON；以上述具體 campaign 報告為準，該字串不構成 Monitor ON/OFF PASS。
- 最新可定位的 operator-attested Fresh016 run session 是 2026/09/30。工作樹的 CURRENT_SESSION_EVIDENCE.json 把 reboot/power-cycle/SD/JTAG/PL continuity 留為 null；截至本卡準備時，10/06 的 ACTIVE_BOOT/session 尚未確認。不得假設仍是同一 session，也不得自動換 Fresh015 或 candidate BOOT。
- 既有 BOOT policy 以 session-level operator attestation 延續已核實的 BOOT；同 session 不要求重做 SD readback，也不使用 0xB000D030。共用 live broker 會比對 authorization 中的 session BOOT SHA 與 backend eligibility SHA；可以引用既有 deployment identity，不以此要求本次重新讀 SD。若此 gate 被解讀成必須現在重新 readback，停止並依 policy 解決，不繞過 gate。

## 2. 已封存的 plan 與 Host wrapper 身分

離線 plan：

- 路徑：results/manual_host/HELIX_20261006_ONE_SHOT_RX7P2X_PLAN_001/plan.json
- SHA-256：4706ec7611d0f5dd5109ce8e52101e7ff102f496b6d12d9072c8cef53bbfe6bd
- execution_authorized=false；planned TX reservations=2、actual=0。
- 計畫尺寸：97,440 bytes、1740×14 complex、LE int16 [I0,I1,Q0,Q1]、RX scale 1024；預期 12 datagrams：11×8192 + 7328。
- TBS 21,504 bits／2,688 bytes，3 CB。ssb_sync/runtime RX delay 欄位為 10392，保留原尺度。
- RF profile 4p9-hfb-4to5、HFB-4TO5。核對到的歷史 owner-attested conducted route 是 XM655 DAC01→ADC01、XM655 native DC block、attenuator ID lab609_fixed_20dB_dc8GHz_50ohm_reused_owner_attested（20 dB）。這是歷史路徑身分，不是對 10/06 現場接線的讀回。
- 計畫未記錄 TX analog output/dBm 設定；TX digital scale 16384 不是 RF power。20 dB attenuation 不能代替 output power/板卡 owner 的安全確認。

計畫綁定的主要來源：

| 產物 | SHA-256 |
|---|---|
| Catalog snapshot provenance/waveform_catalog.json | ef6b95b82f0c2ddb18f7f5193fcee04564bcba707336a4a6bffe01530443d892 |
| canonical TX waveform profile/canonical_waveform.bin | b16cfc06ad881b0ca3d8a4b3dcbd8dbd6c8c3afc1950669bb4297bd0e443e29b |
| canonical TB reference profile/canonical.tb | abb6c05f86e9dc5c8817f54997396c9ee68895d5f41e35ba34a5877f501c1e1b |
| SSB input provenance/ssb.txt | 2620454e33e4bc7fc84206564de696a17b197119245b6c4776cb0fe869f74175 |
| TX7.2x catalog text input provenance/tx_artifact.txt | fa1fe8b1c1e3e6bc07d2633f8b6cd1363eeb3fd481eee0bdce7bd1ce90c8c42c |

Host wrapper build：

- results/manual_host/HELIX_20261006_ONE_SHOT_RX7P2X_ADAPTER_001/BACKEND.json
- Backend descriptor SHA-256：8f3859aba904f70c18dfd119c8da7c32c46037503862e36bebb4fd7d00d75407
- Executable helix_operator_acquisition SHA-256：6fdfa19e3b22b148318d7c797131793c3c5836ddc0363ee59422355e21238b88
- Adapter source scripts/helix_host/acquisition/operator_adapter.cpp SHA-256：a561995c6f66c74f4c762e2dd14bf651039cb0abd739e6b88446dc1755b2b208
- 它以 SHA-pinned Fresh016 candidate 的既有 Hardware、Mock、barrier、acquire() 作核心；去除舊 runner main 後編譯新 plan-bound executable。既有 RX/UDP receiver 與 acquisition 順序未重寫。連結輸入及完整 pin 在 BACKEND.json。
- 六個 Host-only mock case PASS（barrier transition、stale-one、timeout、partial fragment、counter drop、priming TX error）；mock 的 hardware_accessed=false、TX reservations=0。這只證明編譯與 mock contract。
- Backend 自身標記 HOST_COMPILE_AND_MOCK_ONLY_NOT_RF_VALIDATED、reviewed_by=Host compilation and six mock cases; NOT live/RF approval。它不是 live eligibility/authorization。原 campaign binary 不曾被重跑。

解碼來源由 plan 固定：matlab/helix_host_backend.m、matlab/analyze_runner_split7_2x.m、matlab/p0_decode_rx7_2x.m、scripts/helix_p0_protocol.py；各檔案 SHA 在 plan 的 resolved.backend_identities。decoder 尚未對本次新 capture 執行。

Monitor 身分也以本工作樹檔案 SHA 鎖定；來源由 HEAD 追蹤，以下 SHA 明確記錄本次使用版本：

| Monitor source | SHA-256 |
|---|---|
| tools/helix_live_monitor/python/live_monitor.py | 68bf1461bb19aa7a0f3f60188da818f5bf376534689f2d99904b90257d9e8734 |
| tools/helix_live_monitor/python/helix_monitor/parser.py | 0095c196ebde0d0a3a9c94a315e077f9b74eb28b83a11b35334becfcb03d15f5 |
| tools/helix_live_monitor/python/helix_monitor/canonical.py | 03023178393c8520fc543b443c7891cfd8ace6ad098766656a3f04985e999cef |
| tools/helix_live_monitor/python/helix_monitor/gui.py | 416b46b4b363de5b3649c9f596236ac8f3e685b451871d7e20c4aed570eda620 |
| tools/helix_live_monitor/python/helix_monitor/qt_runtime.py | 1e3e7b019e580bde4765d8706fd0344cda987967763c35e06cf4b846096bbf77 |
| tools/helix_live_monitor/python/helix_monitor/sources.py | 0ff12f8e46a3b090aa923b0d2bb91c5d26995b7af758e4b30804df0ae8a1fe1c |
| tools/helix_live_monitor/python/helix_monitor/model.py | 69ee4c70f57fb6068d249a0f7eda9c163f650b3aed55f1f0f46626abb457de8b |
| tools/helix_live_monitor/python/helix_monitor/render_data.py | fbc43cc46ca928b7fa8f3380538d65a3d56e9eb0914ed053787fdb219bf605e1 |

使用 tools/helix_live_monitor/.venv/bin/python：Python 3.10.12、NumPy 2.2.6、PyQtGraph 0.14.0、PyQt6 6.11.0。Fresh016 replay 由 manifest 自動建立 grid contract，沒有套 Fresh015 exact4900.example.json；GUI 命令固定 --fps 10 --history 8。

既定原順序 A 由 core 保持：既有 initialization/preflight → arm fragmentation barrier 並觀察 priming 前 bit 0 → RX-disabled priming → 等待有效 0→1 → enableRX → measured TX → receive() 內一次 triggerRX 再 collect。barrier 是 TX fragmentation completion，不是 RF idle；保留 core 原有 reset/re-arm，只不額外添加 trigger、固定 sleep 或改變 reset/re-arm 次序.

目前可核實的 timeout：barrier deadline 25,000 µs，poll backoff 100→最高 1,000 µs；本地 udp_socket receive timeout 預設 200,000 µs（每次阻塞 socket receive，不是整筆 run 的總期限）。本卡不改 timeout、不增加 retry。

## 3. A — 現場前純 Host 檢查（Terminal A）

這些命令不初始化 radio、不連板。若在 10/06 登入不同的 RDP/X11 session，須在那個 session 重新核對 DISPLAY 並先做歷史 replay：

~~~bash
cd /home/lab609/HELIX_Project_My_Develope
git rev-parse --short HEAD
sha256sum results/manual_host/HELIX_20261006_ONE_SHOT_RX7P2X_PLAN_001/plan.json
sha256sum results/manual_host/HELIX_20261006_ONE_SHOT_RX7P2X_ADAPTER_001/BACKEND.json
sha256sum results/manual_host/HELIX_20261006_ONE_SHOT_RX7P2X_ADAPTER_001/helix_operator_acquisition
./scripts/helix --help
./scripts/helix profiles list
test -x tools/helix_live_monitor/.venv/bin/python
tools/helix_live_monitor/.venv/bin/python tools/helix_live_monitor/python/live_monitor.py --help
printenv DISPLAY
printenv XDG_SESSION_TYPE
printenv QT_QPA_PLATFORM || printf 'unset\n'
~~~

本次準備環境回報 DISPLAY=:1、XDG_SESSION_TYPE=x11、QT_QPA_PLATFORM 未設定；實際 PyQt Monitor 在該 display 完成歷史 Fresh016 GUI replay 並保存 screenshot。啟動時有 IBus inotify_add_watch ... No space left on device 警告，但 Monitor 正常完成。這證明目前 X11/Qt/venv 可開 GUI，不保證 10/06 的 RDP session 一定相同；不修改使用者桌面、Qt 或 inotify 設定。若現場 GUI 無法啟動，標記 GUI failure，保留已完成 capture，不補發 RF。

Session/board 檢查不是以上 Host 命令：執行者須沿用當時有效的 operator-attested session，確認 ACTIVE_BOOT、boot time/session ID，以及其後沒有 reboot、power-cycle、換 SD/BOOT、JTAG 或 FPGA reprogram。這次不做 SD readback、MMIO identity probe、額外 zero-TX preflight、UART reader 或 tcpdump。若 session 終止、BOOT/profile 不同或 board owner 未交接，停在此處，先重新決定候選，不切換回 Fresh015。

## 4. B — Monitor 歷史 GUI replay（無 RF）

這筆是 Fresh016 2026/09/30 A 配對的歷史成功 capture。Monitor 僅讀該 run；畫面必須口頭標示 **HISTORICAL REPLAY**，不得拿來替代 10/06 capture：

~~~bash
cd /home/lab609/HELIX_Project_My_Develope
PYTHONDONTWRITEBYTECODE=1 tools/helix_live_monitor/.venv/bin/python tools/helix_live_monitor/python/live_monitor.py --replay results/operator_campaigns/helix_rx7p2x_prearm_paired_ab_001/run_01_A --fps 10 --history 8
~~~

不帶 --contract：該 manifest 已含實際 RX7.2x contract；exact4900.example.json 是 Fresh015 名稱/protocol contract，不能拿來強套 Fresh016。此次 replay 在新 derived output tools/helix_live_monitor/output/20261005T050908_082496Z/ 開出真實 X11 Qt GUI，狀態 complete、0 parser error，保存了 314,843-byte screenshot。相同 run 的 headless parser 收到 97,440 bytes、12 datagrams、1740×14、raw SHA 3a3caf28543fe0ed902c2e1be1f463f53c2641fd9c2e543a5a3d417e9bbeed48、3 CB/TB CRC PASS、BER 0、payload integrity PASS。

Fresh015 五筆歷史 campaign 的唯讀 headless replay 也在 tools/helix_live_monitor/output/20261005T050414_429433Z/ 完成 5 snapshots、0 malformed/timeout。它只作舊資料相容性證據，不是本次 BOOT/session 的資格證明。

## 5. C — 單次現場 acquisition（會連板、會 RF 發射）

**當前 STOP：** plan 仍 execution_authorized=false，authorization.json 不存在，session/owner/現場輸出設定也待確認。只有使用者另行明確授權「現在執行這個單次 demo」，並完成第 9 節全部確認後，才可考慮下列唯一啟動命令。不要把它包進自動化 prepare/help 腳本：

~~~bash
cd /home/lab609/HELIX_Project_My_Develope
./scripts/helix run --plan results/manual_host/HELIX_20261006_ONE_SHOT_RX7P2X_PLAN_001/plan.json --execute-live --authorization results/manual_host/HELIX_20261006_ONE_SHOT_RX7P2X_PLAN_001/authorization.json --output results/manual_host/HELIX_20261006_ONE_SHOT_RX7P2X_LIVE_001
~~~

authorization.json 必須依 HELIX_OPERATOR_AUTHORIZATION_V1 綁定上述 plan SHA、目前 session、2 TX reservations、backend、eligibility、UART/PCAP observers；目前尚未建立。live broker 通過 Host gates 後才啟動 backend。backend 的 existing preflight/init 會建立 HELIX control/data/metadata sockets 並初始化既有 radio 路徑；之後才執行 priming 與 measured TX。這是會碰板且會發射 RF 的命令。

輸出目錄必須保持不存在；已有同名目錄就停，不覆寫、不換成舊 campaign 目錄。預期 run root 為 results/manual_host/HELIX_20261006_ONE_SHOT_RX7P2X_LIVE_001/run。任何 gate failure、barrier timeout、receive/transport failure、CRC failure 或程序中斷都到此停止；approval/budget 不補回、不 retry、不 replacement、不額外 diagnostic TX。

## 6. D — capture 完成後 decode 與顯示

新 shared-CLI live archive 不會自動產生 RX7.2x decoder analysis。capture runner 成功退出後，檢查新的 RUN_DIR；若沒有既存 analysis/split7_2x/ANALYSIS_RECEIPT.json，只執行一次：

~~~bash
cd /home/lab609/HELIX_Project_My_Develope
./scripts/helix decode --run results/manual_host/HELIX_20261006_ONE_SHOT_RX7P2X_LIVE_001/run
~~~

decode 只讀本次 raw grid、建立 analysis/split7_2x/，不碰 radio。若 receipt/summary 已存在，先核對 run_manifest_sha256、plan SHA 與 Packet_0 raw SHA，不重跑、不覆寫。以 terminal 報告為 CRC/EVM 的正式來源。

確認本次 provenance 與 capture 時刻：

~~~bash
python3 -c 'import json; from pathlib import Path; r=Path("results/manual_host/HELIX_20261006_ONE_SHOT_RX7P2X_LIVE_001/run"); m=json.loads((r/"manifest.json").read_text()); s=json.loads((r/"provenance/source_manifest.json").read_text()); print("run",r); print("provenance",m.get("provenance_kind")); print("runner start/finish",s.get("started_local"),s.get("finished_local")); print("TX reservations",m.get("actual_tx_reservations")); print("capture",m.get("capture"))'
~~~

decoder 完成後才開 Monitor，固定讀這個唯一 RUN_DIR；不使用 follow-latest，也不在 acquisition 期間開 watcher：

~~~bash
cd /home/lab609/HELIX_Project_My_Develope
PYTHONDONTWRITEBYTECODE=1 tools/helix_live_monitor/.venv/bin/python tools/helix_live_monitor/python/live_monitor.py --replay results/manual_host/HELIX_20261006_ONE_SHOT_RX7P2X_LIVE_001/run --fps 10 --history 8
~~~

GUI 的 viewer banner 會寫 OFFLINE REPLAY，因為它在收發和 decode 後讀保存檔；該字樣是顯示模式。新 live archive 的 manifest 才是 capture provenance（NEW_LIVE_CAPTURE）與 runner start/finish 的依據。Monitor 的 observed_utc 是讀檔時間，不是 RF capture 時間；source path 顯示本次唯一 run。Frozen Monitor 沒有把 capture wall-clock/provenance 改成即時 RF 欄位的介面，所以在 terminal 留下 manifest 時刻與模式，不偽造 GUI 欄位。

## 7. E — 成功畫面與解說

現場核對以下項目：

1. GUI source 是唯一 RUN_DIR、Packet 0，banner lifecycle 是 COMPLETE；manifest 顯示 NEW_LIVE_CAPTURE。
2. RX bytes = 97,440、raw SHA 有值；transport receipt 若列 datagram count，應為 12，片長為 11×8192 + 7328。缺欄位留 N/A，不能用預期值代替實測值。
3. Grid 為 1740×14；看 raw frequency-grid magnitude 與 raw constellation。
4. Host DM-RS CFR magnitude/phase 與 equalized PDSCH constellation 必須來自同一 Packet_0 raw SHA 綁定的 channel MAT。這是 Host 從 DMRS 估出的通道，不是 FPGA metadata side-info。
5. Terminal decoder 應列出 3 CB、TB CRC、DMRS/EVM stage。新 shared analysis summary 在 Monitor 的 CRC/BER/EVM scalar 區目前會留 N/A；不要將舊固定 decoder或上一筆數字帶入。live archive 不附獨立 post-decode reference，故 BER 與 payload bit-exact 比對留 N/A，除非本次資料真的附有匹配 reference 並通過 hash 關聯。

共享 CLI 歷史 archive 的 Monitor schema 相容性檢查輸出在 tools/helix_live_monitor/output/20261005T051133_595887Z/；其來源明確標為 HOST-ONLY FIXTURE / NOT RF。它顯示 raw/CFR/equalized 可讀，CRC/BER/EVM scalar 留 N/A。這只是 schema 檢查，不是本次 capture 或 RF evidence。

本 decoder 的 EVM stage 若顯示 MMSE+PTRS equalized PDSCH, decision-directed RMS，只能照此名稱報告，不叫 known-TX EVM。若 terminal 沒列明 stage，EVM 留 N/A.

對指導教授可說：「這張網格是本次保存的 RX7.2x 頻域資料；CFR 是 Host 由 DM-RS 估的每子載波通道。右下星座是同一包經均衡後的 PDSCH 點，畫面是封包完成後的檢視，不是連續 ADC 示波器。」只有 CRC/decoder 符合時才說 PHY decode PASS；GUI 失敗不等於 RF 失敗，漂亮星座也不能取代 CRC。

## 8. F — 停止與保存

若要用 PID 管理 Monitor，以下背景命令要取代第 6 節的前景啟動命令；同一個 RUN_DIR 只啟動一個 viewer。保留自己的 PID：

~~~bash
PYTHONDONTWRITEBYTECODE=1 tools/helix_live_monitor/.venv/bin/python tools/helix_live_monitor/python/live_monitor.py --replay results/manual_host/HELIX_20261006_ONE_SHOT_RX7P2X_LIVE_001/run --fps 10 --history 8 &
HELIX_MONITOR_PID=$!
printf 'HELIX Monitor PID=%s\n' "$HELIX_MONITOR_PID"
~~~

結束時先關閉這個 Monitor 視窗，再在同一個 Terminal B 執行 wait "$HELIX_MONITOR_PID"。若視窗沒有退出，只對此變數 PID 發 TERM 後 wait；禁止 killall、模糊 pkill，不停止既有 UART 或其他工作。保留 live root、原始 capture、transport、decoder、Monitor output 與 log；不清理 evidence。

只在關窗後 process 還存在時，於同一個 Terminal B 執行：

~~~bash
if kill -0 "$HELIX_MONITOR_PID" 2>/dev/null; then
    kill -TERM "$HELIX_MONITOR_PID"
fi
wait "$HELIX_MONITOR_PID"
~~~

一次性結果分類：

- NO DATA：0 bytes；停止，不 retry。
- PARTIAL：長度/hash/fragment 不完整；保存並停止。
- TRANSPORT COMPLETE / CRC FAIL：收滿不等於解碼成功；保留並停止。
- Decode PASS / GUI FAIL：保留本次 PASS 證據，不補 TX，不把 GUI 問題算作 RF fail。
- Monitor 或 MATLAB 問題不得觸發第二次 RF。

## 9. 待一次集中確認（目前不可開始 live）

以下資訊必須在同一則確認中補齊；確認本身不等於立即執行，仍須另有明確「現在執行這個單次 demo」指令。

1. **候選與 session：** 是否只考慮 Fresh016 candidate BOOT SHA f5c8bf29f4a6fca1ff97df0749da73aa54e5aba9dd183696e3fc65271b416887 與本節 exact4900/BW_LOW profile？提供當前 operator-attested session ID、boot time，以及 session 開始後 reboot/power-cycle/換 SD/BOOT/JTAG/PL reprogram 是否都為 No。若 ACTIVE_BOOT 或 profile 不同，列出現況，先停下來共同決定；不自動切換 BOOT。
2. **板卡交接與接線：** 當前唯一 board owner 是誰、既有控制 client 是否已交接？現場是否仍是 owner-attested DAC01→ADC01 conducted route、XM655 native DC block、同一個 20 dB attenuator？提供實際 TX output/power 設定；目前 manifest/profile 未記錄 dBm，不能由 20 dB 或 digital scale 推算安全輸出。
3. **工具身分與 eligibility：** 同意使用本卡所列 plan SHA 4706ec…fe6bd、backend descriptor SHA 8f3859…75407、binary SHA 6fdfa1…38b88 嗎？提供這個新 backend 可引用的 current qualified eligibility evidence/approved gate revision。mock PASS 不可代替 live eligibility；已用完的歷史 campaign budget 不可借用。
4. **唯一預算：** 確認 1 RX-disabled priming + 1 measured、總 TX reservation 上限 2、恰好一個 measured TB、只用原順序 A，任何錯誤不 retry、不 replacement、不追加 diagnostic TX。
5. **Timeout 與停止條件：** 確認沿用 barrier 25 ms 與 UDP receive 200 ms per blocking receive 預設，及第 8 節的停止分類；不放寬 timeout、不以固定 sleep 代替 barrier。
6. **Observer/GUI：** 提供當前 UART owner/session 與既有 observer handoff；由該授權 observer 提供需要的 UART/PCAP evidence，不由本卡另開 reader。確認現場 RDP/X11 可開既有 venv Qt Monitor。若 GUI 不可用，保留 capture/decoder 結果，不再 RF。

尚未完成的是 eligibility/authorization、current session continuity、board-owner handoff、現場 TX output setpoint 與 live execution。若這些仍缺，保持 READY_FOR_OPERATOR_REVIEW_NOT_RF_VALIDATED，不執行 C 節。

## 10. 本輪變更與檢查記錄

本輪新建的主要文件是本 runbook。另建立兩個隔離的 results/manual_host/ 離線準備目錄（plan、wrapper binary、BACKEND/mock receipt）及 Monitor 的四個新 derived-output 目錄。沒有修改 Monitor、decoder source、正式 capture、RTL、FW、RFDC、Vivado、XDC、BOOT 或網路設定；沒有安裝套件、開 observer、跑全專案 tests/XSim、停止既有 process、git stage/commit。

實際檢查：./scripts/helix --help、profiles list、exact 1+1 plan；wrapper compile 與 6 個 Host-only mock；Fresh015 五筆與 Fresh016 單筆 Monitor headless replay；Fresh016 單筆以目前 X11 Qt GUI replay；shared CLI 既有 offline archive 的 Monitor parser 相容性 replay。所有 RF TX reservations = 0；本輪完全未存取板卡。
