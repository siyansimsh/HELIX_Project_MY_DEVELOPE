# HELIX_BATCH_A_A02_RX8_FIRST_LIVE_001 — 執行前狀態

`WAITING_OPERATOR_STATE_CONFIRMATION`／`LIVE_NOT_EXECUTED`。

使用者已明確授權這一筆 A02，最多 1 process／2 TX reservations／2 triggerTX／1 triggerRX，無 retry。尚待使用者指定的開始前現場狀態確認，不是再次要求收發額度授權。

已核對既有 A02 runtime pins、binary／launcher SHA、source／fixture 與固定 profile；沒有重編、重做離線資格化或變更 sealed classifier。新 run ID 為 `A02_RX8_FIRST_LIVE_001`；預定 output 由原 reusable entry 的 integration namespace 綁定，詳 `receipts/IDENTITY_PRECHECK.json`。

Native Host 只讀確認：systemd、route `192.168.5.128 dev enp2s0 src 192.168.5.1`、link up／MTU 9000；未見 A01/A02 runner、tcpdump 或 HELIX ports 占用，共享 lock 未持有。原 root screen PID 970893（/dev/ttyUSB1 115200）仍存在。這些不等於當前 BOOT／實體 owner／RF 接線確認。PCAP sudo 需要在 operator Terminal 本機輸入密碼，runner 維持 lab609。

已向 operator 一次詢問：是否仍延續 10/14 約 23:40 指定 successor session（無 reboot／換 SD/BOOT／JTAG）、lab609 獨占、20 dB conducted 接線與專用網路未變、原 UART 仍記錄。尚未收到答案；不由經過時間推定成立。

`MANUAL_LIVE_COMMAND.sh` 已備妥，僅呼叫封存 `PENDING_LIVE_COMMAND.sh`，不改收發流程；等待確認後才產生新的逐 run `SESSION_AUTHORIZATION.json` 並以 operator Terminal 啟動一次。目前未啟動 Terminal acquisition。

本輪至此 live process／TX reservation／triggerTX／triggerRX／board commands 全為 0；沒有新 live output、claim、PCAP、raw、manifest 或 ledger，沒有要求或執行 cleanup。A01 保持原 PASS_ONCE；shared no-data 根因仍 UNKNOWN。

待現場確認後從這份準備承接；不得重新啟用 A01 額度、重建 run 名稱來 retry，或自行初始化／改接線補救。
