# OTA demo 當天一頁指令表（P3PDUA_A2）

本表只是把 [DEMO_DAY_CHEATSHEET.md](DEMO_DAY_CHEATSHEET.md) 照時間順序重新排版；指令都從該檔逐字複製，「來源」標的是該檔行號。兩者不一致時以 CHEATSHEET 為準。舊的 [DEMO_DAY_ONE_PAGE.md](DEMO_DAY_ONE_PAGE.md) 是 conducted／P3PDUA 版，已被本表取代，demo 當天不要開那份。

| 視窗 | 用途 |
|---|---|
| 終端 1 | `demo-day`，所有 yes/no 都在這裡答；結束前不要關 |
| 終端 2 | 唯讀檢查、收尾核對 |
| 主機瀏覽器 | dashboard（`http://127.0.0.1:8765`），投影 |
| 手機 | Tailscale 已連上，當相機 |

**授權題只收完整小寫 `yes`。** `y`、`Yes`、`ues` 都算拒絕，不能重答（續期題例外）。按 Enter 前先看一眼。

---

## 1. T−30　preflight（板子斷電、conducted）

**終端 2**（只看，不對任何程序採取動作）

```bash
cd /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC
ss -uan | grep -E ':1000[0-2]\b' && echo "STOP：UDP 1000x 被占用" || echo "UDP free"
ss -tln | grep -E ':(8765|18765)\b' && echo "STOP：demo 埠被占用" || echo "demo 埠 free"
ps -eo user,pid,etime,args | grep -E 'run_rf_stream|hw_server|uart_timestamp|tcpdump' | grep -v grep || echo "無相關程序"
ls results/p3_card_a2_ota_20261215_001/restore*.json 2>/dev/null && echo "STOP：A2 卡之後還原過，K1 要換" || echo "K1 ok"
find results -maxdepth 1 -name 'p3_card_*' -newer results/p3_card_a2_ota_20261215_001/put_K1.json | grep . && echo "STOP：A2 put 之後又寫過卡，K1 與 --image 要換" || echo "沒有更新的寫卡目錄"
```
來源：第 35–40 行。

```bash
tailscale serve status
```
來源：第 133 行。

- **預期**：`UDP free`、`demo 埠 free`、`無相關程序`、`K1 ok`、`沒有更新的寫卡目錄`；Serve 只有原本的 443，沒有 8443。
- **學弟的程序**：`ps` 列出 `m114064552` 的 `run_rf_stream` 等程序時，**不要動**，向他確認沒有在用板卡；他在用就停。
- **磁碟**：不用另外檢查。`demo-day` 啟動時會檢查 `results/` 的可用空間，要大於 4354 MiB＋1 GiB，不夠會直接拒絕啟動（第 64 行）。
- **8443**：正式的 `serve_check vacant` 由 `demo-day` 在換線之後自動執行；被占用時會印 `8443 occupied` 並在發射前結束。
- **接線**：conducted，**DAC → 10 dB → ADC**，不接天線；兩支 VERT2450 放在旁邊。UART logger、tcpdump 由 `demo-day` 自己啟動，手動開的要先停掉。
- **停下來**：任何一行印出 `STOP`；學弟在用板卡；Serve 已經有 8443。卡片換過時（最後兩行 STOP），K1 與 `--image` 都要換，不要退回 `results/p3_card_p3pdua_20261214_002`（第 44 行）。

## 2. T−25　啟動 demo-day，到換線提示為止

**終端 1** 【授權：sudo】

```bash
cd /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC
scripts/demo-day --mode ota --image P3PDUA_A2 \
  --k1 results/p3_card_a2_ota_20261215_001/put_K1.json \
  --ota-geometry "雙 VERT2450 直接接板約 13 cm、水平平放、彼此平行、指向遠離路由器" \
  --seconds 300 --upload-period 1.0 --keep 1000 --renewals 1
```
來源：第 53–57 行。

| 順序 | 預期 | 停下來 |
|---|---|---|
| 啟動 | 印出 `L=`、`R=`、`BOOTSESSION=`，**把 L 抄下來** | 印出可用空間不足、K1 不符等錯誤而退出 |
| 上電【授權：冷開機】 | 看到「UART、tcpdump 已就緒，可以上電。」才上電，**120 秒內**完成開機 | 120 秒內沒開機，本場逾時結束 → 第 6 節「UART 逾時」 |
| S4 四題【授權：RF，conducted，16 grids、60 秒】 | 獨占與 K1、接線、在場可斷電、RF 額度，逐題 `yes`。**四題連同 S4 要在 360 秒內完成**，不要停在這裡等觀眾 | 任一題不是 `yes`：立即結束，沒有 RF；「品質 FAIL」→ 第 6 節 |
| TRACK 題【授權：寫 PL 暫存器，不發 RF】 | `conducted gate PASS，RF 已停。A2 TRACK 將設為 ON（寫 PL 暫存器、不發 RF）？(yes/no)` → 答 `yes` → 「A2 TRACK ON（K=2）已設定並讀回，追蹤器 SEARCH。」 | 不是 `yes` 或印出 `A2_TRACK: …`：本場結束 |
| 換線提示 | 「conducted gate PASS，RF 已停。現在換線…」。**沒有逾時，停在這裡等觀眾**，板子保持供電 | — |

## 3. T−20　換天線（停在換線提示時做）【授權：接線切換】

1. 板子**保持供電**，不換卡。
2. 拆下同軸線與 10 dB 衰減器。
3. DAC、ADC 各直接接一支 VERT2450，相距約 13 cm，水平平放、彼此平行、指向遠離路由器。**每個 SMA 用手鎖緊到底，輕拉確認不鬆。**
4. 人員與金屬物離開天線。
5. **主機上不要螢幕錄影**，需要影片用手機拍。

來源：第 80–83 行、第 21 行。還**不要**在終端 1 輸入 `yes`，等老師到場。

## 4. 老師到場

| 順序 | 動作 | 預期 | 停下來／打錯的後果 |
|---|---|---|---|
| 1 | 終端 1 換線題輸入 `yes` | dashboard 啟動 | 輸入其他內容：本場結束，要重新冷開機 |
| 2 | 主機瀏覽器開 `http://127.0.0.1:8765`；手機掃 dashboard 的 QR，或開 `https://eecslab609.tail367d1b.ts.net:8443/` 輸入六位碼；按「開始送圖」、允許相機 | 手機顯示「等待本場 READY」是正常的 | 終端出現 `8443 occupied`：發射前結束，找出誰在用並協調，不要自行移除 |
| 3 | OTA 九題【授權：RF，OTA，300 秒、最多 19,800 grids】：獨占、UART logger、tcpdump、UDP 埠、在場可停、K1、天線幾何、RF 額度、續期條件 | 九題答完才開始算 300 秒，手機開始送圖 | 任一題不是 `yes`：記為 no、不能重答，**九題問完後結束、不發 RF** → 第 6 節「OTA 九題打錯」 |
| 4 | 續期【授權：再加 300 秒】：剩 60 秒時終端 1 印「續期提示」，**看到提示才**輸入 `yes` 或 `no` | 「續期 N 已生效」 | 提前輸入會被丟掉；不是 `yes`／`no` 會要求**重打**；答 `no` 或不答就在原期限正常結束 |

來源：第 84、88–90、93、105–106 行。展示中：灰列＝窗數不完整、紅列＝空 burst；`DEGRADED`／`CRC_GAP_HOLD` 時畫面停在上一張，場次繼續（第 100–102 行）。

**立即停止**：dashboard「停止本場」或終端 1 按 Ctrl-C；沒反應就直接斷電（第 108 行）。手機「停止送圖」只關相機，不停 RF。

## 5. 收尾

等終端 1 印出摘要，核對（第 115–122、341–346 行）：

| 項目 | 應為 |
|---|---|
| 第一段 | `gate PASS · COMPLETE` |
| 終因 | `SECONDS_LIMIT`（或 `DASHBOARD_STOP`、`CTRL_C`） |
| COMM CRC | 抄下失敗筆數、比例、連續最大值；連續最大應小於 5 |
| RX enabled after | `False` |
| Serve | `RESTORED`（`demo-day` 已自動做 `serve_check restored`） |
| 「清理未完成」 | 沒有出現 |
| `A2 TRACK · 授權` | `yes` |
| pre／set | `PASS（OFF K=2，DISABLED）`／`PASS（ON K=2，SEARCH）` |
| post | `PASS（ON K=2，…）`；`FAIL`／`SKIPPED` 照抄，這場不能當 TRACK ON 的證據 |
| `Δ misses、losses、early、late` | 照抄，只報告 |

1. **板卡斷電。** RX 不是 `False` 或狀態不明，也是先斷電。
2. 拆天線，接回 DAC → 10 dB → ADC【授權：接線切換】，板子維持斷電。
3. **終端 2**：核對收據

```bash
L=/貼上步驟2印出的L
cd "$L" && sha256sum --quiet -c SHA256SUMS.txt && echo "SHA ok"
tailscale serve status
```
來源：第 131–133 行。

- **預期**：`SHA ok`；Serve 只剩原本的 443，沒有 8443。
- **禁止 `tailscale serve reset`**：443 是學弟的網站，不要動（第 136 行）。
- **停下來**：Serve 不是 `RESTORED`、摘要出現「清理未完成」或 `RESTORE_CONFLICT` → 確認已斷電，照摘要列出的指令逐項核對；`RESTORE_CONFLICT` 要先與對方核對差異（第 271 行）。
- SD 卡留在板上，維持 P3PDUA_A2（第 138 行）。

## 6. 失敗處理

重跑一律從第 1 節開始：斷電、接回 conducted、重新冷開機；不能在同一次開機內重跑 `demo-day`。冷開機、RF、換線都要重新【授權】（第 142 行）。唯一例外是「OTA 九題打錯」的備援。

| 狀況 | 處理 | 來源 |
|---|---|---|
| S4 四題、TRACK 題、換線題打錯 | 本場立即結束，沒有 RF。斷電、重新冷開機。TRACK 題打錯時 TRACK 仍是 OFF，**不能用備援** | 6、71、84、336 |
| OTA 九題打錯 | 九題問完後結束、沒發 RF。符合下方適用條件時，同一次開機改用備援 demo.py；否則重新冷開機 | 93、182–190 |
| gate FAIL（「品質 FAIL，請斷電並依手冊冷卻後以新場重開。」） | 斷電，保留 L，檢查 conducted 接頭與 10 dB；從斷電起等**至少 5 分鐘**並記下時間，從第 1 節重跑。**含第一次最多 3 次（重跑最多 2 次）**，第 3 次仍 FAIL 就停止 | 146–150 |
| UART 逾時、`PROCEDURE_STOP`、記錄器退出 | 不是品質問題。先看 `$L/SUMMARY.md` 查明原因，**不要直接重開** | 68、152 |
| `CONSECUTIVE_EMPTY_BURSTS`（連續 10 個空 burst） | 自動正常結束、RF 已停。核對 RX `False` 後斷電；檢查天線鎖緊、13 cm、水平平行、沒有延長線；清空周圍；從第 1 節重跑。**不要在現場調高 `--empty-burst-limit`** | 156–163 |
| `CONSECUTIVE_CRC_FAILURES`（連續 5 筆） | 自動正常結束、RF 已停。核對 RX `False` 後斷電；看摘要「COMM CRC」；檢查天線並清空周圍；降低路由器 2.4 GHz 干擾（首選確認水平平行，次選經實驗室同意關 2.4 GHz）；從第 1 節重跑 | 167–176 |
| 手機連不上 | 感測照常，先展示 RD 與瀑布圖；細項見 CHEATSHEET「手機連不上」表 | 255–267 |
| 全部失敗（首選） | 播投影片第 2 頁的影片 | 使用者指定，不是 CHEATSHEET 的指令 |
| 全部失敗（備用） | `xdg-open ~/下載/demo_ota_a2_20261215.mp4` | 使用者指定，不是 CHEATSHEET 的指令 |

### 備援：OTA 九題打錯時，同一次開機改用 demo.py（偏離手冊，每步【授權】）

**適用條件，全部成立才能用**（第 185–188 行）：

- 本次開機 gate PASS，終端 1 的 `demo-day` 已經結束；
- 結束原因是 `initial authorization declined or incomplete`，本次開機的 V3 **沒有發過 RF**；
- 板子沒斷電，天線換好後沒有再動過；
- `$L/A2_TRACK_ON_set.json` 存在且 verdict 為 `PASS`。

`L`、`BOOTSESSION` 填步驟 2 印出的值；`T` 是這次開機的第幾場備援（m1、m2…）。每個區塊最前面的設定行都要先填好。

**(0) 終端 2：檢查**（只看）

```bash
cd /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC
L=/貼上步驟2印出的L; BOOTSESSION=貼上步驟2印出的BOOTSESSION; T=m1
PY=/home/lab609/.venv/bin/python3; CK=results/v3_phone_https_001/serve_check.py
R=results/${BOOTSESSION}_ota_demo_$T
ss -uan | grep -E ':1000[0-2]\b' && echo "STOP：UDP 1000x 被占用" || echo "UDP free"
ss -tln | grep -E ':(8765|18765)\b' && echo "STOP：demo 埠被占用" || echo "demo 埠 free"
ps -eo user,pid,args | grep -E 'demo-day|demo.py|uart_timestamp|tcpdump' | grep -v grep || echo "無相關程序"
ls -d "$R" 2>/dev/null && echo "STOP：R 已存在，T 換下一個" || echo "R ok"
```
來源：第 35、196–202 行。任一行印出 `STOP` 就停。

**(1) 終端 3：UART** 【授權：sudo】

```bash
cd /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC
L=/貼上步驟2印出的L; BOOTSESSION=貼上步驟2印出的BOOTSESSION; T=m1
sudo -u lab609 -g dialout /home/lab609/.venv/bin/python3 -IB \
  results/lab_readiness_20261129_001/kit/uart_timestamp.py log \
  --dev /dev/serial/by-id/usb-Xilinx_ZCU208_582512176741-if01-port0 \
  --out "$L/uart_$T.tsv"
```
來源：第 35、196、208–211 行。

**(2) 終端 4：tcpdump** 【授權：sudo】

```bash
cd /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC
L=/貼上步驟2印出的L; BOOTSESSION=貼上步驟2印出的BOOTSESSION; T=m1
( set -C; sudo tcpdump -p -ni enp2s0 -s 0 -U -w - 'host 192.168.5.128 or ether host 02:00:00:00:00:00' > "$L/session_$T.pcap" )
```
來源：第 35、196、216 行。

**(3) 終端 1：加上 Serve 8443** 【授權：sudo、Tailscale Serve】

```bash
cd /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC
L=/貼上步驟2印出的L; BOOTSESSION=貼上步驟2印出的BOOTSESSION; T=m1
PY=/home/lab609/.venv/bin/python3; CK=results/v3_phone_https_001/serve_check.py
mkdir -p "$L/phone_serve"
tailscale serve status --json > "$L/phone_serve/${T}_before.json" && $PY $CK vacant "$L/phone_serve/${T}_before.json"
sudo tailscale serve --bg --https=8443 http://127.0.0.1:18765
tailscale serve status --json > "$L/phone_serve/${T}_added.json" && $PY $CK added "$L/phone_serve/${T}_before.json" "$L/phone_serve/${T}_added.json"
```
來源：第 35、196–197、221–224 行。兩次核對都要印 `PASS`；第一次（`vacant`）就失敗表示 8443 已被占用，停在這裡，不要加 Serve。

**(4) 終端 1：demo** 【授權：RF，OTA，300 秒、最多 19,800 grids；九題；續期每次另外授權】

手機照第 4 節先接好，再答九題（一樣只收小寫 `yes`，不能重答）。

```bash
cd /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC
L=/貼上步驟2印出的L; BOOTSESSION=貼上步驟2印出的BOOTSESSION; T=m1
PY=/home/lab609/.venv/bin/python3; CK=results/v3_phone_https_001/serve_check.py
R=results/${BOOTSESSION}_ota_demo_$T
$PY -B results/demo_prep_003/demo.py "$R" \
  --boot-dir "$L" --ota --ota-demo --image P3PDUA_A2 --keep 1000 --disk-mib 4354 \
  --ota-geometry "雙 VERT2450 直接接板約 13 cm、水平平放、彼此平行、指向遠離路由器" \
  --windows 64 --empty-burst-limit 10 --seconds 300 --extend 300 --sense-every 1 \
  --upload-period 1.0 --jpeg-tbs 1 \
  --phone-origin https://eecslab609.tail367d1b.ts.net:8443 --phone-port 18765 --port 8765 \
  --evidence-log "$L/uart_$T.tsv" --evidence-log "$L/session_$T.pcap"
```
來源：第 35、196–198、231–237 行。

**(5) 終端 1：確認 RX 已關，讀回 TRACK，再移除 Serve** 【授權：sudo】

```bash
cd /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC
L=/貼上步驟2印出的L; BOOTSESSION=貼上步驟2印出的BOOTSESSION; T=m1
PY=/home/lab609/.venv/bin/python3; CK=results/v3_phone_https_001/serve_check.py
R=results/${BOOTSESSION}_ota_demo_$T
$PY -c 'import json,sys;d=json.load(open(sys.argv[1]));print({k:d.get(k) for k in ("status","end_reason","rx_enabled_after","cleanup_error","first_error")})' "$R/p3_run/P3_SESSION_RECEIPT.json"
$PY -B runbooks/p3_p0/a2_track.py read --expect on --k 2 --output "$L/A2_TRACK_ON_post_$T.json"   # A2 卡，RX 已關之後
tailscale serve status --json > "$L/phone_serve/${T}_pre_remove.json" && $PY $CK added "$L/phone_serve/${T}_before.json" "$L/phone_serve/${T}_pre_remove.json" && sudo tailscale serve --bg --https=8443 http://127.0.0.1:18765 off
tailscale serve status --json > "$L/phone_serve/${T}_restored.json" && $PY $CK restored "$L/phone_serve/${T}_before.json" "$L/phone_serve/${T}_restored.json"
```
來源：第 35、196–198、243–246 行。

- **預期**：`rx_enabled_after` 為 `false`，最後一行印 `PASS restored`。
- **停下來**：`rx_enabled_after` 不是 `false` 或不確定 → 先斷電。移除前的 `added` 核對失敗表示 Serve 被別人改過 → **不要**執行 `off`，先與對方核對（第 248–249 行）。

**(6) 收尾**：板卡斷電，再到終端 3、4 按 Ctrl-C，把 tcpdump 印出的 captured／received／dropped 三個數字抄進 `$L/pcap_$T.txt`（第 251 行）。備援場的摘要與雜湊要事後離線補上（第 253 行）。

---

## 7. 主機重開機後（開板之前、步驟 1 之前做；2026-12-29 追加）

12/28 14:09 主機重開機後遇到兩件事，詳見 [results/webcam_20261228_001/REPORT.md](../../results/webcam_20261228_001/REPORT.md)：

- **MTU**：enp2s0 回到 1500。NetworkManager 的設定是 9000，但網卡沒連線（板子沒開）時不會套用。native 需要 ≥ 8220，否則會以 `RX route MTU cannot carry 8192-byte UDP payload` 拒絕啟動，loopback 也一樣。
- **STOP_ALL**：`state/runtime/STOP_ALL.json` 是 11/18 舊開機留下的。它記錄的時鐘值大於新開機的時鐘，decoder 一啟動就停（`DecoderStopped`）。

**終端 2**（只看）

```bash
cd /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC
uptime -s; cat /proc/sys/kernel/random/boot_id
cat /sys/class/net/enp2s0/mtu                    # 要 9000
sysctl net.core.rmem_max net.core.wmem_max       # 都要 134217728（/etc/sysctl.d/99-helix-network.conf，開機自動套用）
```

MTU 不是 9000 時【授權：sudo】：

```bash
sudo ip link set dev enp2s0 mtu 9000 && cat /sys/class/net/enp2s0/mtu
```

**STOP_ALL**（只看，不會改名）：

```bash
/home/lab609/.venv/bin/python3 -c '
import json, pathlib
p = pathlib.Path("state/runtime/STOP_ALL.json"); b = open("/proc/sys/kernel/random/boot_id").read().strip()
if not p.exists(): print("STOP_ALL 不存在：OK")
else:
    o = (json.loads(p.read_text()).get("requester_identity") or {}).get("boot_id")
    print("STOP_ALL 屬於本次開機：這是真的停場要求，先查是誰發的，不要移走" if o == b
          else "STOP_ALL 是別次開機（%s）留下的，改名另存：mv -n %s %s.stale_boot_%s" % (o, p, p, (o or "unknown")[:8]))'
```

- `demo-day-joint` 開場前（任何授權問題之前）會自己做這個檢查。遇到別次開機的 STOP_ALL 會停下來，並印出同一行 `mv -n` 指令，不會自動改名。原版 `demo-day` 不做這個檢查，只能靠這一步。
- 只有確認是別次開機留下的，才用 `mv -n` 改名另存；不要刪除。

**60 秒 loopback**（不發 RF、不開板；終端 1）

```bash
cd /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC
/home/lab609/.venv/bin/python3 -B results/webcam_20261228_001/scripts/run_webcam.py test-pattern reboot_$(date +%m%d_%H%M) J60
```

- 用 GStreamer 測試圖樣當影像，走 joint loopback 60 秒，同時會用到 native shim、MATLAB encoder／decoder 與 dashboard。webcam 已接上時，可把 `test-pattern` 換成 `/dev/video0`。結果放在 `results/webcam_20261228_001/runs/reboot_<時間>_J60/`。
- **預期**：約 2 分鐘後印出 `STOPPED SECONDS_LIMIT`。
- **停下來，不要開板**：印出 `FAULT`（例如 MTU、`DecoderStopped`、`MATLAB encoder exited`），或 `STOP: ports or native busy`。12/28 出現過一次 MATLAB 啟動時崩潰（`malloc(): unaligned tcache chunk detected`），原因未查明：先回報並保留收據，不要改啟動方式。
- 都通過後，再從步驟 1 開始。

## 8. USB webcam 上板（`--webcam`，joint 先等新影像；2026-12-29 追加）

影像來源改用接在 Host 的 USB webcam 時，不啟動手機頁面、QR 與 Tailscale Serve 8443。細節與測試結果見 [results/webcam_20261228_001/REPORT.md](../../results/webcam_20261228_001/REPORT.md) 第 9、12 節。

**開板前**（不發 RF）：先完成第 7 節，再確認 webcam 抓得到：

```bash
cd /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC
/home/lab609/.venv/bin/python3 -B results/demo_prep_007/webcam_probe.py /dev/video0
```

- 成功時會印出 `FRAME_160x90.jpg` 的路徑，打開看畫面。
- 印出 `[DEVICE_NO_PERMISSION]` 時，照它印出的 sudo 指令自己修；印出 `[DEVICE_MISSING]` 時，檢查 USB 線與 `ls /dev/video*`。

**上板**（需當場授權；每一題都由操作者輸入 yes）：

```bash
scripts/demo-day-joint --mode ota --sequence joint,tdm --tuned --webcam /dev/video0 --joint-image-wait 1.5 --gate-profile weak-atten --image P3PDUA_A2 --k1 results/p3_card_a2_ota_20261215_001/put_K1.json --ota-geometry "雙 VERT2450 直接接板約 13 cm、水平平放、彼此平行、指向遠離路由器" --seconds 300 --upload-period 1.0 --keep 1000 --renewals 1
```

- `--joint-image-wait 1.5`：joint 沒有新影像時最多等 1.5 s，新圖一到就送 JOINT，逾時才送一個固定網格的備援 SENSE。不寫時預設也是 1.5 s；`0` 會回到 12/28 的立即備援。tdm 場不受影響。
- 開場訊息應出現「影像來源 USB webcam（/dev/video0，接在 Host）」與「joint 等新影像最多 1.5 秒」。卡片仍需是 A2，K1 與 `--image` 依 CHEATSHEET 核對。

**joint 場的預期**（loopback 數字；實板 burst 較慢，實際節奏要看當天）：

- 第一張圖出來之後，狀態行大多顯示「影像與 RD 來自同一個 burst（N）」，影像約每 1 秒一張。
- 授權用量的「感測 burst」會隨秒數成長，不會在場次中途用完。
- 拔掉 webcam：畫面顯示紅色中斷提示，RD 繼續由備援 SENSE 更新，約 1.8 s 一個（1.5 s 等待加上 burst 本身）；接回後約 1 s 恢復，場次不會停。

**停下來回報**：出現 `FAULT`；狀態行長時間停在「影像 burst X · RD burst Y」，而 webcam 並沒有中斷；或感測 burst 在場次中途就用完。
