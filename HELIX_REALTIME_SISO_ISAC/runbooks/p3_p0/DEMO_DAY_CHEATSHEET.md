# OTA live demo 當天指令表

照順序做。標【授權】的動作，每次都要由當班操作者當場決定；前一次的同意不沿用。
細節與判讀見 [OTA_DEMO.md](OTA_DEMO.md)，gate 判準見 [BOOT_GATE.md](BOOT_GATE.md)。

> **授權題只接受完整的小寫 `yes`，打錯沒有重打的機會。** `y`、`Yes`、`ues` 都算拒絕：S4 四題、A2 TRACK 題與換線題會立刻結束本場；OTA 九題會記為 no，問完後結束本場。以上都不會發 RF。**續期題例外**：只接受 `yes`／`no`，其他輸入會要求重打。按 Enter 前先看一眼。OTA 九題打錯時的備援見 F 節「授權題打錯字」。

**固定設定**

| 項目 | 值 |
|---|---|
| 卡／K1 | **P3PDUA_A2**（`9a90142c…`），`results/p3_card_a2_ota_20261215_001/put_K1.json`。12/15 D0 換成 A2 後沒有換回。舊的 P3PDUA K1 `results/p3_card_p3pdua_20261214_002` 已有 restore 收據，**已失效，不可再引用** |
| 幾何 | 雙 VERT2450 直接接板、相距約 13 cm、水平平放、彼此平行、指向遠離路由器；不用延長線、外接衰減 0 dB、無放大器。12/15 同一次開機的 A/B：水平時路由器干擾比垂直低約 7 dB，受干擾窗的比例不變（約 4–5%），直達訊號不變（[LAB_20261215](../../docs/LAB_20261215_SUMMARY.md) §3） |
| 每段 RF 上限 | 300 秒、300 SENSE（各 64 grids）、300 COMM（各 2 grids），合計 19,800 grids |
| QMC 增益 | **×1.0**（12/14 QMC A/B：×2 只把訊號和雜訊一起放大，SNR 沒有變好） |

> **不加任何 QMC 參數。** `demo-day` 沒有 `--qmc-gain` 選項，預設就是 ×1.0。

## A. 開始前（板子斷電）

> 主機螢幕錄影會造成同步寫入變慢（12/15 A2 兩場對照：3.51 s vs 2.50 s，見 [LAB_20261215_SUMMARY §8.6](../../docs/LAB_20261215_SUMMARY.md#86-a2-boot02無螢幕錄影)）；**demo 時不要在主機上錄影**，需要影片請用手機拍。

| 視窗 | 用途 |
|---|---|
| 終端 1 | 跑 `demo-day`，所有 yes/no 都在這裡回答；結束前不要關 |
| 終端 2 | 唯讀檢查、收尾核對 |
| 主機瀏覽器 | dashboard，投影給老師看 |
| 手機 | 連上 Tailscale（與主機同一個 tailnet），當相機 |

UART logger 和 tcpdump 由 `demo-day` 自己啟動。之前手動開的記錄器要先停掉。

**1. 終端 2：檢查**（只看，不對任何程序採取動作）

```bash
cd /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC
ss -uan | grep -E ':1000[0-2]\b' && echo "STOP：UDP 1000x 被占用" || echo "UDP free"
ss -tln | grep -E ':(8765|18765)\b' && echo "STOP：demo 埠被占用" || echo "demo 埠 free"
ps -eo user,pid,etime,args | grep -E 'run_rf_stream|hw_server|uart_timestamp|tcpdump' | grep -v grep || echo "無相關程序"
ls results/p3_card_a2_ota_20261215_001/restore*.json 2>/dev/null && echo "STOP：A2 卡之後還原過，K1 要換" || echo "K1 ok"
find results -maxdepth 1 -name 'p3_card_*' -newer results/p3_card_a2_ota_20261215_001/put_K1.json | grep . && echo "STOP：A2 put 之後又寫過卡，K1 與 --image 要換" || echo "沒有更新的寫卡目錄"
```

- 向學弟確認他沒有在用板卡。
- 最後兩行任一印出 STOP，表示卡片換過：步驟 2 的 `--k1` 改成最後一次 put 的 `put_K1.json`，`--image` 改成那份 K1 的 `image`（P3PDUA 時去掉 `--image`）。不要退回 `results/p3_card_p3pdua_20261214_002`。

接線確認為 conducted：**DAC → 10 dB → ADC**，不接天線。兩支 VERT2450 放在旁邊。

## B. 上電與 gate

**2. 終端 1：啟動** 【授權：sudo。用於記錄器與 Tailscale 8443】

```bash
cd /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC
scripts/demo-day --mode ota --image P3PDUA_A2 \
  --k1 results/p3_card_a2_ota_20261215_001/put_K1.json \
  --ota-geometry "雙 VERT2450 直接接板約 13 cm、水平平放、彼此平行、指向遠離路由器" \
  --seconds 300 --upload-period 1.0 --keep 1000 --renewals 1
```

終端會印出 `L=`、`R=`、`BOOTSESSION=`，把 L 記下來。

- `--keep 1000`：保留整場的 JPEG（還有 TB、IQ、decode proof），事後可以做完整重播。不加的話，只保留最後 8 張。
- `--renewals 1`：讓磁碟上限涵蓋一次續期（4354 MiB）。不加時上限是 2048 MiB，估計約 400 秒就會以 `DISK_LIMIT` 停場，等於續期沒有用。
- 啟動時，`results/` 的可用空間要大於上限再加 1 GiB，不夠會直接拒絕啟動。
- 卡上是 A2，所以步驟 4 與 5 之間多一題 TRACK（G 節 4½），步驟 9 多核對 TRACK 一行（G 節）。`--k1` 寫完整路徑，不依賴 G 節的變數。

**3. 上電** 【授權：冷開機】
看到「UART、tcpdump 已就緒，可以上電。」才上電，並在 120 秒內完成開機，否則本場逾時結束。

**4. 回答 S4 四題** 【授權：RF，conducted，一次 16 grids、最多 60 秒】
逐題核對後輸入 `yes`：獨占與 K1、接線、在場可斷電、RF 額度。任何一題不是 `yes`，本場立即結束。四題連同 S4 本身要在 6 分鐘內完成（demo-day 的 S4 上限 360 秒），不要停在這裡等觀眾。

## C. 換線與 OTA 授權

**可以提前做到換線提示，停在那裡等。** 換線提示沒有逾時；出現時 conducted gate 已 PASS、RF 已停、RX 已關。所以可以在觀眾到場前先完成步驟 1–4，停在這一題，板子保持供電即可。手機要等換線答 `yes`、dashboard 啟動之後才能配對；300 秒從 OTA 九題答完才開始算。

**5. 換線** 【授權：接線切換】
等終端印出「conducted gate PASS，RF 已停。現在換線…」才動手：

1. 板子**保持供電**，不換卡。
2. 拆下同軸線與 10 dB 衰減器。
3. DAC、ADC 各直接接一支 VERT2450，相距約 13 cm，水平平放、彼此平行、指向遠離路由器。**每個 SMA 接頭用手鎖緊到底，輕拉確認不會鬆動。** 12/15 BOOT01 重接天線後直達訊號弱了 5–8 dB、FAULT；m1 重新鎖緊後是當天最強的一場。
4. 人員與金屬物離開天線。
5. 在終端 1 輸入 `yes`。輸入其他內容會結束本場。

**6. 先接好手機，再回答 RF 授權。** 300 秒從最後一題答完開始算，所以手機先準備好。

1. 主機瀏覽器開 `http://127.0.0.1:8765`。
2. 手機掃 dashboard 上的 QR；或開 `https://eecslab609.tail367d1b.ts.net:8443/`，輸入畫面上的六位碼。
3. 按「開始送圖」，允許相機。此時顯示「等待本場 READY」是正常的。

**7. 回答 OTA 九題** 【授權：RF，OTA，300 秒、最多 19,800 grids】
依序為：獨占、UART logger、tcpdump、UDP 埠、在場可停、K1、天線幾何、RF 額度、續期條件。任何一題不是 `yes`，就不會發射，九題問完後本場結束；打錯的那一題不能重答。若 gate 已 PASS、只是打錯字，見 F 節「授權題打錯字」。

## D. 展示中

- 主頁四格：接收影像、Range–Doppler、Doppler 瀑布圖、等化星座。
- RD 保持預設的「MTI＋amp_mean」。只用 MTI 時，沒有人也會在 ±31 Hz 出現亮線。
- 走動展示：離天線 1.2–1.5 m 以外來回走，看 ±31 Hz。
- 紅列是空 burst，灰列是窗數不完整；零星出現時場次會繼續。
- 狀態出現 `DEGRADED`／`CRC_GAP_HOLD`：這一筆影像沒通過 CRC，畫面**停在上一張通過的影像**，場次會繼續。零星出現屬正常，12/14 實測約 5%（外來脈衝干擾）；12/15 m1 為 0/110。本場第一張之前就失敗時，影像區會是空的，等下一張即可。
- **連續 5 筆** CRC 失敗才自動停場，見 F 節。中間只要有一筆通過就重新計數。

**8. 續期** 【授權：每次再加 300 秒、最多 19,800 grids】
剩 60 秒時，終端 1 會印「續期提示」。看到提示後才輸入 `yes` 或 `no`，提前輸入的內容會被丟掉。看到「續期 N 已生效」才算成功。答 `no` 或不回答，會在原期限正常結束。
續期次數超過步驟 2 的 `--renewals`，會在磁碟上限用完時以 `DISK_LIMIT` 正常停場（不是 FAULT）。

**立即停止：** dashboard「停止本場」或終端 1 按 Ctrl-C。沒有反應就直接斷電。

## E. 結束、關機、還原

**9. 正常結束。** 按 dashboard「停止本場」，或讓時間到。手機的「停止送圖」只會關相機，不會停 RF。
等終端 1 印出摘要，核對：

| 項目 | 應為 |
|---|---|
| 第一段 | `gate PASS · COMPLETE` |
| 終因 | `DASHBOARD_STOP`、`CTRL_C` 或 `SECONDS_LIMIT` |
| COMM CRC | 記下失敗筆數、比例、連續最大值；連續最大應小於 5 |
| RX enabled after | `False` |
| Serve | `RESTORED` |
| 「清理未完成」 | 沒有出現 |

**10. 板卡斷電。** RX 不是 `False` 或狀態不明時，也是先斷電。

**11. 拆天線，接回 DAC → 10 dB → ADC。** 【授權：接線切換】 板子維持斷電。

**12. 終端 2：核對收據**（L 換成步驟 2 印出的路徑）

```bash
L=/貼上步驟2印出的L
cd "$L" && sha256sum --quiet -c SHA256SUMS.txt && echo "SHA ok"
tailscale serve status
```

Serve 應該只剩原本的 443，沒有 8443。443 是學弟的網站，不要動。

SD 卡留在板上，維持 P3PDUA_A2，不必還原。要換回 P3PDUA，照 G 節「收尾：換回 P3PDUA」；要還原成原卡 867e2b05，照 [A2_ONBOARD.md](A2_ONBOARD.md)「還原原卡」。兩者都另行【授權：換卡／寫 SD】，之後本表的固定設定、步驟 1、步驟 2 都要跟著改。

## F. 常見失敗

重跑都要從步驟 1 開始：斷電、接回 conducted、重新冷開機。gate 只接受剛開機的板子，不能在同一次開機內重跑 `demo-day`。新場會自動使用新目錄，冷開機、RF、換線都要重新【授權】。唯一的例外是下面的「授權題打錯字」。

### gate FAIL

終端印出「品質 FAIL，請斷電並依手冊冷卻後以新場重開。」

1. 斷電，保留 L。接線還是 conducted，檢查接頭與 10 dB 衰減器。
2. 從斷電起等**至少 5 分鐘**，記下實際時間。
3. 從步驟 1 重跑【授權】。含第一次最多 3 次，第 3 次仍 FAIL 就停止。

如果是 `PROCEDURE_STOP`、記錄器退出或 UART 逾時，這不是品質問題。先看 `$L/SUMMARY.md` 查明原因，不要直接重開。

### CONSECUTIVE_EMPTY_BURSTS

連續 10 個 burst 完全沒收到窗，場次自動正常結束，RF 已停。多半是直達路徑變弱，接收端失去同步。

1. 核對摘要的 RX 為 `False`，然後斷電。
2. 檢查天線：有沒有鎖緊、是否仍為 13 cm 且水平平放、彼此平行、指向遠離路由器、有沒有接到延長線。
3. 清空天線周圍。12/10 的同類失敗發生在人太靠近天線、金屬鍋靠近 RX、距離拉到 0.5 m 以上時。
4. 從步驟 1 重跑【授權】。不要在現場調高 `--empty-burst-limit`。

若終因是 `NO_IQ_OR_WINDOWS` 之類的 FAULT，處理方式相同，但要另外記錄。

### CONSECUTIVE_CRC_FAILURES

連續 5 筆影像 TB 沒通過 CRC，場次自動正常結束，RF 已停。失敗的 TB 都沒有顯示出來。多半是干擾持續存在，或鏈路變差。

1. 核對摘要的 RX 為 `False`，然後斷電。
2. 看摘要的「COMM CRC」一行：失敗集中在最後幾筆，代表狀況突然變差；從頭就多，代表環境本來就差。
3. 檢查天線（鎖緊、13 cm、水平平放、彼此平行、指向遠離路由器）並清空周圍。
4. 降低路由器 2.4 GHz 的干擾（12/14 的干擾來源推論是 ch6 的 Wi-Fi beacon）：
   - 首選：確認兩支天線是水平平放、彼此平行、指向遠離路由器。12/15 A/B：水平時干擾低約 7 dB，但受干擾窗的比例不變，所以只能減輕、不能消除；同樣是水平，擺位與接頭不同也會差數 dB。若現場改了擺法，步驟 2 的 `--ota-geometry` 要寫實際擺法。
   - 次選：關閉路由器的 2.4 GHz，或改用 5 GHz ch36–48。需要實驗室同意。
   - 不要只換到 2.4 GHz 的 ch8–13，干擾仍會落在訊號頻帶內。
5. 從步驟 1 重跑【授權】。

這個容忍只在 `--mode ota`／`ota-offline` 有效。conducted 仍是一次 CRC 失敗就 `FAULT CRC_FAILURE`，請照 FAULT 處理，不要當成干擾略過。

### 授權題打錯字：同一次開機改用 demo.py（偏離手冊）

`demo-day` 不能重答，也不能沿用這次開機。若只是 OTA 九題打錯字，可以不斷電，直接用 `demo.py` 跑同一場 demo（12/15 BOOT04 m1 這樣跑過，300 秒、CRC 0/110）。這是**偏離手冊**的做法，每一步都要當場【授權】。

**適用條件，全部成立才能用：**
- 本次開機 gate PASS，終端 1 的 `demo-day` 已經結束；
- 結束原因是授權未成立（`initial authorization declined or incomplete`），本次開機的 V3 **沒有發過 RF**；
- 板子沒斷電，天線換好後沒有再動過；
- A2 卡：`$L/A2_TRACK_ON_set.json` 存在、verdict 為 `PASS`（TRACK 已是 ON）。TRACK 題本身打錯字時 TRACK 仍是 OFF，不能用備援。

不符合任何一項，就照 F 節開頭重新冷開機。

以下在 `/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC` 執行。`L`、`BOOTSESSION` 用步驟 2 印出的值；`T` 是這次開機的第幾場備援（m1、m2…），檔名都帶 `T`，避免蓋到 demo-day 的檔。

**(0) 終端 2：檢查**（只看）
```bash
L=/貼上步驟2印出的L; BOOTSESSION=貼上步驟2印出的BOOTSESSION; T=m1
PY=/home/lab609/.venv/bin/python3; CK=results/v3_phone_https_001/serve_check.py
R=results/${BOOTSESSION}_ota_demo_$T
ss -uan | grep -E ':1000[0-2]\b' && echo "STOP：UDP 1000x 被占用" || echo "UDP free"
ss -tln | grep -E ':(8765|18765)\b' && echo "STOP：demo 埠被占用" || echo "demo 埠 free"
ps -eo user,pid,args | grep -E 'demo-day|demo.py|uart_timestamp|tcpdump' | grep -v grep || echo "無相關程序"
ls -d "$R" 2>/dev/null && echo "STOP：R 已存在，T 換下一個" || echo "R ok"
```
終端 3、4、1 開啟後，也要先執行第一行的變數設定。

**(1) 終端 3：UART** 【授權：sudo】
```bash
sudo -u lab609 -g dialout /home/lab609/.venv/bin/python3 -IB \
  results/lab_readiness_20261129_001/kit/uart_timestamp.py log \
  --dev /dev/serial/by-id/usb-Xilinx_ZCU208_582512176741-if01-port0 \
  --out "$L/uart_$T.tsv"
```

**(2) 終端 4：tcpdump** 【授權：sudo】
```bash
( set -C; sudo tcpdump -p -ni enp2s0 -s 0 -U -w - 'host 192.168.5.128 or ether host 02:00:00:00:00:00' > "$L/session_$T.pcap" )
```

**(3) 終端 1：加上 Serve 8443** 【授權：sudo、Tailscale Serve】
```bash
mkdir -p "$L/phone_serve"
tailscale serve status --json > "$L/phone_serve/${T}_before.json" && $PY $CK vacant "$L/phone_serve/${T}_before.json"
sudo tailscale serve --bg --https=8443 http://127.0.0.1:18765
tailscale serve status --json > "$L/phone_serve/${T}_added.json" && $PY $CK added "$L/phone_serve/${T}_before.json" "$L/phone_serve/${T}_added.json"
```
兩次核對都要印出 `PASS`。第一次就失敗，表示 8443 已被占用：停在這裡，不要加 Serve。

**(4) 終端 1：demo** 【授權：RF，OTA，300 秒、最多 19,800 grids；九題；續期每次另外授權】
手機照步驟 6 先接好，再回答九題。`--ota-geometry` 寫實際擺法。
```bash
$PY -B results/demo_prep_003/demo.py "$R" \
  --boot-dir "$L" --ota --ota-demo --image P3PDUA_A2 --keep 1000 --disk-mib 4354 \
  --ota-geometry "雙 VERT2450 直接接板約 13 cm、水平平放、彼此平行、指向遠離路由器" \
  --windows 64 --empty-burst-limit 10 --seconds 300 --extend 300 --sense-every 1 \
  --upload-period 1.0 --jpeg-tbs 1 \
  --phone-origin https://eecslab609.tail367d1b.ts.net:8443 --phone-port 18765 --port 8765 \
  --evidence-log "$L/uart_$T.tsv" --evidence-log "$L/session_$T.pcap"
```
九題一樣只接受小寫 `yes`，這裡打錯也沒有重答。`--image P3PDUA_A2` 要和卡一致（P3PDUA 卡時去掉；少了它，demo.py 會因 gate 映像不符拒絕啟動）。`--keep 1000 --disk-mib 4354` 與步驟 2 的 `--keep 1000 --renewals 1` 相同；不加時只留最後 8 張、上限 2048 MiB，續期後約 400 秒就會 `DISK_LIMIT`。

**(5) 終端 1：確認 RX 已關，再移除 Serve** 【授權：sudo】
```bash
$PY -c 'import json,sys;d=json.load(open(sys.argv[1]));print({k:d.get(k) for k in ("status","end_reason","rx_enabled_after","cleanup_error","first_error")})' "$R/p3_run/P3_SESSION_RECEIPT.json"
$PY -B runbooks/p3_p0/a2_track.py read --expect on --k 2 --output "$L/A2_TRACK_ON_post_$T.json"   # A2 卡，RX 已關之後
tailscale serve status --json > "$L/phone_serve/${T}_pre_remove.json" && $PY $CK added "$L/phone_serve/${T}_before.json" "$L/phone_serve/${T}_pre_remove.json" && sudo tailscale serve --bg --https=8443 http://127.0.0.1:18765 off
tailscale serve status --json > "$L/phone_serve/${T}_restored.json" && $PY $CK restored "$L/phone_serve/${T}_before.json" "$L/phone_serve/${T}_restored.json"
```
- `rx_enabled_after` 要是 `false`，最後一行要印出 `PASS restored`。不是 `false` 或不確定時，先斷電。
- 移除前的 `added` 核對失敗，表示 Serve 被別人改過：**不要**執行 `off`，先與對方核對差異。

**(6) 收尾**：板卡斷電，再到終端 3、4 按 Ctrl-C，把 tcpdump 印出的 captured／received／dropped 三個數字抄進 `$L/pcap_$T.txt`。

**和 demo-day 的差別**：沒有 RECORDERS 綁定；開機目錄裡 demo-day 寫的 SUMMARY.md 和 SHA256SUMS.txt 不涵蓋這一場，摘要與雜湊要事後離線補上（12/15 的做法見 [lab_20261215_analysis_001](../../results/lab_20261215_analysis_001/REPORT.md)）。手機配對、dashboard、OTA 九題、續期、CRC 與空 burst 的規則都在 demo.py 裡，和 demo-day 相同。

### 手機連不上

影像中斷不影響感測；RD 與瀑布圖會繼續，可以先展示感測。

| 現象 | 處理 |
|---|---|
| 網頁打不開 | 確認手機的 Tailscale 已連線，網址含 `https` 和 `:8443` |
| 終端顯示 `8443 occupied` | 本場會在 OTA 發射前結束。找出是誰在用並協調，不要自行移除 |
| 備用碼錯誤或已鎖定 | 錯 5 次會鎖住，改掃 QR |
| 停在「等待本場 READY」 | 步驟 7 還沒答完，答完後會自動開始 |
| 「需要 HTTPS 和相機權限」或相機被拒 | 在手機瀏覽器設定允許相機，在**同一個分頁**重新整理，再按「開始送圖」 |
| 鎖屏或切換 App 後停止 | 回到同一個分頁，再按「開始送圖」 |
| 分頁關掉了，或想換手機 | 配對碼每場只能用一次，本場無法重新配對；繼續展示感測，或重開新場【授權】 |

### 摘要出現「清理未完成」或 `RESTORE_CONFLICT`

先確認板卡已斷電，再照摘要列出的指令逐項核對。`RESTORE_CONFLICT` 表示 Tailscale 設定被別人改過，要先與對方核對差異，再決定是否清理。

## G. A2 卡（P3PDUA_A2）

用 A2 卡跑 demo，和 P3PDUA 的差別有五處：D0 換卡、步驟 2 的指令、步驟 4 和 5 之間多一題 TRACK、步驟 9 多核對一行、收尾換回 P3PDUA。

> **目前狀態（12/15 晚間之後）**：D0 已於 12/15 完成，卡上是 A2，K1 為 `results/p3_card_a2_ota_20261215_001/put_K1.json`；A–F 的固定設定、步驟 1、步驟 2 與 F 節備援都已改成 A2。**不要再跑 D0**（`CB` 已有 restore 收據，D0 第一段會印 STOP）。本節的 4½、步驟 9（A2）照用；D0、步驟 1／2（A2）與備援（A2）保留作為下次從 P3PDUA 換卡的範本。

**A2 demo-day 於 12/15 實板首次通過**（300 s，CRC 失敗 0/83，DEGRADED 0，TRACK pre/set/post PASS）。見 [實板收據](../../results/p3_lab_20261215_P3PDUA_A2_boot1/SUMMARY.md)與[離線預演](../../results/a2_track_demo_day_001/REPORT.md)。12/14 的 A2 OTA 是照 [A2_ONBOARD.md](A2_ONBOARD.md) 手動跑的。

**變數**（只在換卡時用。每個新終端先貼一次。`DAY` 填 D0 換卡那天的日期，整晚固定，過了午夜也不改；`CB` 是當時卡上 P3PDUA 的寫卡目錄，要改成最後一次 put P3PDUA 的目錄。12/15 的值是 `DAY=20261215`，`C=results/p3_card_a2_ota_20261215_001`）

```bash
cd /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC
PY=/home/lab609/.venv/bin/python3; M=/mnt/sd; DAY=YYYYMMDD
CB=results/p3_card_p3pdua_20261214_002
C=results/p3_card_a2_ota_${DAY}_001
CR=results/p3_card_p3pdua_${DAY}_002
```

**D0. 換成 A2 卡**（板子斷電）【授權：sudo、寫 SD】

```bash
sha256sum results/rx_tracking_a2_impl_001/route_001/BOOT_P3PDUA_A2.bin results/p3pduA_agc_fix_001/BOOT_P3PDUA.bin
# 必須依序是 9a90142c…9334、af817d3b…f4cb
ls "$CB"/restore*.json 2>/dev/null && echo "STOP：$CB 已有 restore 收據" || echo ok
mkdir -- "$C" && echo ok || echo "STOP：$C 已存在"
```
```bash
sudo mount -o "rw,uid=$(id -u),gid=$(id -g)" UUID=15FA-1B2F "$M" && findmnt --mountpoint "$M" -o SOURCE,UUID,FSTYPE,OPTIONS
# 必須看到 UUID 15FA-1B2F、vfat、rw
```
```bash
"$PY" -B runbooks/p3_p0/card.py restore P3PDUA "$M" "$CB"        # 應印出 restore: verified 12 files, BOOT 867e2b05…
"$PY" -B runbooks/p3_p0/card.py check-restore P3PDUA "$M" "$CB"  # 應印出 K1 PASS 867e2b05…
"$PY" -B runbooks/p3_p0/card.py put P3PDUA_A2 "$M" "$C"          # 應印出 put: verified 12 files, BOOT 9a90142c…
"$PY" -B runbooks/p3_p0/card.py check-put P3PDUA_A2 "$M" "$C"    # 應印出 K1 PASS 9a90142c…
```
```bash
sudo umount "$M"; findmnt --mountpoint "$M" && echo "STOP：仍在掛載" || echo unmounted
cat "$C/put_K1.json"   # status=PASS、method=O_DIRECT、image=P3PDUA_A2、verified_files=12、boot_sha256=9a90142c…
```
任何一步不符就停在那裡，保留 `CB`、`C` 和終端輸出。卡插回板子，板子維持斷電，接 conducted。

**步驟 1**：最後一行改成檢查 `C`：`ls "$C"/restore*.json 2>/dev/null && echo "STOP：A2 卡已還原過" || echo "K1 ok"`。

**步驟 2（A2）** 【授權：sudo】

```bash
scripts/demo-day --mode ota --image P3PDUA_A2 \
  --k1 "$C/put_K1.json" \
  --ota-geometry "雙 VERT2450 直接接板約 13 cm、水平平放、彼此平行、指向遠離路由器" \
  --seconds 300 --upload-period 1.0 --keep 1000 --renewals 1
```

BOOTSESSION 會是 `P3PDUA_A2_<日期>_BOOT<NN>`，L 是 `results/p3_lab_<日期>_P3PDUA_A2_boot<N>`。

**4½. A2 TRACK 題** 【授權：寫 PL 暫存器 TRACK_CFG，不發 RF】
S4 四題答完、gate PASS 後，終端會先印這一題，之後才是換線題：

```
conducted gate PASS，RF 已停。A2 TRACK 將設為 ON（寫 PL 暫存器、不發 RF）？(yes/no)
```

- 輸入 `yes` 後，終端應印出「A2 TRACK ON（K=2）已設定並讀回，追蹤器 SEARCH。」，接著出現換線題。
- 這一題和換線題一樣不能重答。答其他內容會在換線前結束本場；任一步失敗也會以 `A2_TRACK: …` 結束。兩種情況都照 F 節開頭：斷電、重新冷開機。TRACK 只能在剛開機時設定。
- 要提前完成 gate 等觀眾的話，先答完這一題，停在換線題等。

**步驟 9（A2）**：摘要多一行，核對：

| 項目 | 應為 |
|---|---|
| `A2 TRACK · 授權` | `yes` |
| pre／set | `PASS（OFF K=2，DISABLED）`／`PASS（ON K=2，SEARCH）` |
| post | `PASS（ON K=2，…）`。若是 `FAIL` 或 `SKIPPED`，照抄下來；這不影響 demo 的結果，但這一場不能當成 TRACK ON 的證據 |
| `Δ misses、losses、early、late` | 照抄，只報告，不是判準 |

`SHA256SUMS.txt` 會一併納入 `A2_TRACK_*.json`，步驟 12 的核對方式不變。

**F 節「授權題打錯字」的備援（A2）**（12/15 起已併入 F 節的指令；以下保留作對照）：只有 `$L/A2_TRACK_ON_set.json` 存在、verdict 為 `PASS`，才能使用，表示 TRACK 已經是 ON。指令有兩處要改：
- 步驟 (4) 的 demo.py 加上 `--image P3PDUA_A2`；
- 步驟 (5) 確認 RX 已關後，先讀回 TRACK，再移除 Serve：
  ```bash
  $PY -B runbooks/p3_p0/a2_track.py read --expect on --k 2 --output "$L/A2_TRACK_ON_post_$T.json"
  ```
- TRACK 題本身打錯字時，TRACK 還是 OFF，不能用備援，要重新冷開機。

**收尾：換回 P3PDUA**（步驟 10、11 之後，板子斷電）【授權：sudo、寫 SD】

```bash
sha256sum results/p3pduA_agc_fix_001/BOOT_P3PDUA.bin     # 必須是 af817d3b…f4cb
mkdir -- "$CR" && echo ok || echo "STOP：$CR 已存在"
sudo mount -o "rw,uid=$(id -u),gid=$(id -g)" UUID=15FA-1B2F "$M" && findmnt --mountpoint "$M" -o SOURCE,UUID,FSTYPE,OPTIONS
```
```bash
"$PY" -B runbooks/p3_p0/card.py restore P3PDUA_A2 "$M" "$C"        # 應印出 restore: verified 12 files, BOOT 867e2b05…
"$PY" -B runbooks/p3_p0/card.py check-restore P3PDUA_A2 "$M" "$C"  # 應印出 K1 PASS 867e2b05…
"$PY" -B runbooks/p3_p0/card.py put P3PDUA "$M" "$CR"              # 應印出 put: verified 12 files, BOOT af817d3b…
"$PY" -B runbooks/p3_p0/card.py check-put P3PDUA "$M" "$CR"        # 應印出 K1 PASS af817d3b…
```
```bash
sudo umount "$M"; findmnt --mountpoint "$M" && echo "STOP：仍在掛載" || echo unmounted
cat "$C/restore_K1.json" "$CR/put_K1.json"
```

換回之後，P3PDUA 的 K1 是 `$CR/put_K1.json`，**本表的固定設定、步驟 1、步驟 2 與 F 節備援都要跟著改**（去掉 `--image P3PDUA_A2`，K1 換成 `$CR/put_K1.json`）。12/15 決定今晚不換回，卡上維持 A2。
