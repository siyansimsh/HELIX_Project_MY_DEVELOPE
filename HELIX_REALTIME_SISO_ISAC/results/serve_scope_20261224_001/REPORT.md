# demo-day-joint：Serve 檢查只管我們自己的 8443（2026-12-24，離線與 loopback，不是實板）

## 背景

- 12/24 BOOT10 的第 3 場在 RF 前停止，原因是同一台主機的 Serve 多了別人加的 443 路徑。
- BOOT11 收尾時 443 又多了一條路徑，於是記為 RESTORE_CONFLICT，本場的 8443 沒有清掉。
- 這兩次我們的 8443 本身都沒有變。原本的檢查（results/v3_phone_https_001/serve_check.py）要求整份 Serve 設定與開場時完全相同，只要其他使用者改了任何埠或路徑就會停場。

## 改動

只改 scripts/demo-day-joint（SHA-256 a38297c72a60… 改為 aa3f650cea43…）。scripts/demo-day 與 serve_check.py 都沒有改，SHA 已由測試核對。

- **仍然檢查 8443：**
  - 開場前 8443 必須是空的，否則照舊記為 8443_OCCUPIED，不動別人的設定；
  - 加入之後，以及 --sequence 每場開始前，8443 必須正好是本場的設定（TCP 8443 HTTPS，加上 Web <host>:8443 的 / 指到 127.0.0.1:18765）；
  - 收尾移除後，8443 必須是空的。
  - 8443 與預期不符時照舊停場，記為 RESTORE_CONFLICT，而且不去動它。
- **其他埠或路徑只記錄，不停場、不擋收尾。**內容包括 443、其他 handler、其他埠的 Funnel 設定。
  - 每個快照若與開場不同，就寫 phone_serve/OTHER_CHANGES_<快照>.json：只記路徑與變動種類，不存值，tailnet 主機名稱一律遮蔽為 `<tailnet-host>`；
  - 終端機在出現新的變動組合時印一行；
  - SUMMARY 加一行「Serve 8443 以外變動 N 個快照（只記錄、未停場）」；
  - 這些檔案也列入 SHA256SUMS。
- **收尾只移除 8443：**8443 仍是本場的設定時，執行 `sudo -n tailscale serve --bg --https=8443 <backend> off`（demo-day 原本的指令）。
  - 不使用 `serve reset`；
  - 8443 已經不在時不做事；
  - 8443 是別的設定時記為 RESTORE_CONFLICT，不動它。
- **手動清理指令：**收尾失敗時印出的指令改用 `demo-day-joint --serve-port-check added|restored BEFORE CURRENT`，只比對 8443。
- **離線 shim：**移除時只刪 8443，不再把整份設定還原成開場快照（否則會連別人的變動一起還原），和實機上 `--https=8443 off` 的行為一致。

## 測試

- 單元測試 test_serve_scope.py：16／16 通過。
  - 涵蓋：8443 狀態判定（空、本場、其他，含巢狀與 Funnel）；其他變動照樣通過；原本的檢查遇到同樣情況會停（作為對照）；8443 不符仍會停；遮蔽；CLI；收尾的六種情況；手動指令。
  - 另檢查 demo-day 與 serve_check.py 的 SHA 不變，demo-day-joint 裡不出現 serve reset。
- 既有單元測試：demo_prep_006/test_deferred.py 18／18、demo_prep_004/test_deferred.py 24／24，都通過。
- loopback（--mode ota-offline，零 RF）由 scripts/serve_loop.py 執行，用 12/24 的 pty driver。另有一個執行緒在 V3 執行中修改離線 Serve 狀態，模擬同主機的其他使用者：

| 情境 | 注入 | 結果 |
|---|---|---|
| OTHER（--sequence joint,tdm --deferred-sync，各 60 s） | 8443 加入後 20 s 多一條 443 的 /hls/；第 2 場檢查後 10 s 再多一條 /dcic/ | rc 0，兩場都完成，Serve RESTORED；最後的設定＝開場設定加兩條 443 路徑（只移除 8443）；OTHER_CHANGES 4 個快照；SHA256SUMS 檢查 rc 0 |
| SINGLE（--schedule joint，60 s） | 8443 加入後 20 s 多一條 /hls/ | rc 0，Serve RESTORED，/hls/ 保留；OTHER_CHANGES 2 個快照；SHA 檢查 rc 0 |
| OURS（--sequence joint,tdm，60 s） | 8443 加入後 20 s 把本場 8443 的 backend 改掉 | 第 2 場在 V3 開始前被 8443 檢查擋下（STOPPED_IN_RUN_2，第 2 場目錄未建立）；RESTORE_CONFLICT；被改的 8443 保持原樣；rc 1，屬預期 |

- 每次執行前都確認 UDP 10000–10002、TCP 8443／8765／18765 沒有被占用，也沒有 native 在跑。執行後只剩本機的 TIME-WAIT 連線。
  - SINGLE 第一次就是被前一場留下的 TIME-WAIT 擋下：已刪除那個只有 PRE.json 的目錄，等連線清空後重跑。
- demo.log 與各場的 boot／session 目錄不進 git（runs/<情境>/boot、sessions/ 是指向它們的 symlink）。

## 限制

- 這是離線 shim 的驗證，沒有對真的 tailscale 執行任何指令。實機上的移除指令與 demo-day 相同，沒有改。
- BOOT11 結束時本場的 8443 是否還留在 Serve 上，仍需使用者手動確認。這次的改動不會去碰現有的 Serve。
