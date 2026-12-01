# BOOT-B4.1 現場清單

本版供下次獨占 ZCU208 的冷開機與逐筆唯讀控制驗證。先核對[獨立複審結論及條件](../results/codex_b4_review_002/REVIEW.md)，取得當次操作授權才開始。若審查尚待完成或判定不可上板，停在寫卡前。舊 B4 已撤回。[首次審查](../results/codex_b4_review_001/REVIEW.md)

| 身分 | SHA-256 |
|---|---|
| [BOOT_B41.bin](../results/lab_20261130_001/boot/BOOT_B41.bin)，35,114,824 bytes | `97083f926d833b6ddb7a535c61ee08c5ebc212f0e72654033b8d5da7a0b41f71` |
| [app ELF](../results/b41_codex_build_001/Release/HELIX_freertos_directrf.elf) | `a86447818d35b59d43aaae766bef3db0bae2c0e23feb23d5d56733365077c8ba` |
| [linker map](../results/b41_codex_build_001/Release/HELIX_freertos_directrf.map) | `65fbc0adb0ac98fb5213fc2c9a25b3e2c5a73ee17a5fa0edef8478da6bb55223` |

分區 0 為 F1 FSBL 與 PMUFW，分區 1 為重建 A 的 PL（DCP c213540a），分區 2 為 B4.1 app。各輸入、分區及來源雜湊見 [manifest](../results/lab_20261130_001/boot/BOOT_B41_MANIFEST.json)。舊 kit 的 `images.py B` 指向另一映像。

## 1　操作前與原卡

沿用 [COMBINED §0](../runbooks/lab_nov30/COMBINED.md) 的共用者、板號、SD 模式、負載與資源檢查。板卡斷電時接好 SFP，確認 enp2s0 行政狀態 UP，Host IP `192.168.5.1/24`、MAC `90:e2:ba:ed:09:e8`，記錄 MTU、路由、介面計數。用 `ss -uanp` 檢查 UDP 10000、10001、10002 均空閒。板卡上電後才檢查 carrier／LOWER_UP。禁止拔 SFP 或變更網卡設定。保留 UART、pcap（含原始 payload）、快照及 NOTES；先取得操作者允許抓包。以下命令起點為子專案根目錄，每個動作分開執行。

```bash
PY=/home/lab609/.venv/bin/python3
K="$PWD/results/lab_readiness_20261129_001/kit"
L=$(mktemp -d "$PWD/results/b41_physical_XXXXXXXX")
read -r -p '由 lsblk 核對的 FAT 卡掛載點：' M
read -r -p '核對該卡 UUID：' SD_UUID
read -r -p '核對 PS UART 完整路徑：' TTY
```

確認使用 11/30 已還原的原卡（UUID 15FA-1B2F），板卡仍斷電。檢查收據存放在 Host 本地檔案系統且空間足夠。獲准寫入後執行下列一行。程式要求實際掛載點、不同檔案系統（另以 lsblk 確認備份在 Host 磁碟）、vfat、UUID、原卡 12 檔名稱與完整 SHA、全卡複製並逐檔核對、候選完整 SHA、同卷暫存檔寫入與同步，全數成功才會取代 BOOT；讀回全卡核對其他 11 檔後才寫 put.json。任何命令失敗即停，保留現物與紀錄，勿手動補寫、重送或上電。put 之後先做下方 K1 的 O_DIRECT 讀回，通過才卸載；卸載須成功。[寫卡與還原程式](../runbooks/lab_nov30/b41_card.py)

```bash
"$PY" -IB runbooks/lab_nov30/b41_card.py put "$M" "$SD_UUID" "$L"
```

**K1（2026-12-01 追加，獨立複審條件）**：put 成功後、卸載前，用 O_DIRECT 繞過 page cache 再讀一次卡上的 BOOT.bin，完整 SHA 必須等於 `97083f92…`。b41_card.py 自己的讀回在同一次掛載中進行，可能來自快取，證明不了資料已寫進卡片。三段用 `&&` 串接：put 失敗或 SHA 不符就不執行 umount，此時停止、不得上電。[複審第 8 節](B41_REVIEW_CLAUDE_20261201.md)

```bash
test -f "$L/put.json" &&
  dd if="$M/BOOT.bin" iflag=direct bs=1M status=none | sha256sum | tee "$L/boot_odirect.sha256" |
  grep -qx '97083f926d833b6ddb7a535c61ee08c5ebc212f0e72654033b8d5da7a0b41f71  -' &&
  umount "$M"
```

插回 SD。另開終端，填同一 L、K、PY、TTY，用下列 logger 記下冷開機全程。獨立終端在獲准後啟動抓包，等 listening 才開始讀取。收工時記 tcpdump captured／received／dropped；若 capture 掉包，封包缺失原因留 UNKNOWN。

```bash
"$PY" -IB "$K/uart_timestamp.py" log --dev "$TTY" --out "$L/uart.tsv"
```

```bash
( set -C; sudo tcpdump -p -ni enp2s0 -s 0 -U -w - 'host 192.168.5.128 or ether host 02:00:00:00:00:00' > "$L/control.pcap" )
```

## 2　第一筆前逐項核對

| 冷啟 UART／介面 | 必須看到的內容 |
|---|---|
| FSBL、F1D、PFS1C 0 main | FSBL Release 2022.2、F1D valid=F、freq=99999001、DATA5/OEN5 起值及三段時間存檔；main st/flt/atb=0、su=53470100、first_su4=none，無 captured bank。 |
| B41 app | rx=c4400、tx=c4440、ssb=84400（十六進位）。 |
| 時脈、RFDC | LMK Pass，ADC tile 2 active、ADC20 DataPathClockStatus=1。DAC tile 0 active，owner gate 導致 DAC reset deferred 為本階段預期，其他初始化錯誤停止。GPIO 之後 startup 在 53470101／53470121，無 emergency。 |
| B41IRQ setup_ok | 121、122 的 cfg 均為 0 或 1（level）、en=1，prio 分別 a0／00；68 en=1。保存 cfg、priority 與啟動 tick。 |
| B4NET | wait_done lmk+ 至少 20 ms；pfs1 st/flt=0，su 合格。NET1 id/ver=3154454e/00010000、初始 st/flt=0、live=c0a80580；ATB result/isr=0，留 est_us；NET1 bound st/flt/written=3/0/7f。 |
| LWE、net_done、task | id/ver=3145574c/00010000，初始 st/fatal=0/0；bound st/fatal=21/0（hex）；B4NET ready，然後完整 **PFS1C 12 net_done**：st/flt/atb=0、su=53470101 或 53470121、first_su4=none、無 bank，繼而 B41 tick=… command task start。 |
| 上電後 Host | carrier=1、路由經 enp2s0、peer 192.168.5.128。若有 ARP 紀錄，peer MAC 須 02:00:00:00:00:00；ARP 只驗證鏈路的一部分。 |

禁止讀 `0xB0030204`（目前 PL 會 SLVERR 並鎖 fault），禁止透過 Host 直接探 HPM1／NET1、寫 CSR、wd-arm、RF RX、任何 TX。介面掉線或重訓立即停止；此映像 C17 可能已經鎖住。UART 卡在 NET1／HPM1 存取、任何 FAIL／STOP／setup_fail／B4LWE skip、錯誤 bank、ATB 事件均停；記錄最後一行與時間，保留 UNKNOWN。

## 3　逐筆控制讀取

只有本節 18 個固定位址項目。引數是表中序號，每次只讀一筆，保留獨立目錄；先完成該筆的 UART＋pcap＋數值比對，獲准才輸入下一筆。**禁止迴圈、批次貼上與 timeout 後重送**。下例只做 B3 的第 1 筆。[受限讀取工具](../runbooks/lab_nov30/b41_read.py)

```bash
"$PY" -IB runbooks/lab_nov30/b41_read.py --live "$L" 1
```

| 步驟與累計 | 依次讀取與判定 |
|---|---|
| B3，1 | PFS1 ID=31534650（hex）。 |
| B4，2–10 | ID、version、status、faults、nonce lo、nonce hi、masks、words、startup。依序為 31534650、10000、0、0、0、0、0、14（十進位）、53470101／53470121。 |
| B5a，11–16 | udp_ip=c0a80580、udp_gw=c0a805ff、ifg=512、pkt=1024、ADC2 state 低四位=f、status bit3=1。 |
| B5b，可跳過，17–18 | 各讀一次 DAC0 state（0xB00C400C）、status（0xB00C4228），只觀察原值，兩筆各自仍須成功回覆。跳過整段記 SKIPPED，累計維持 16。 |

每筆在 NOTES 記 Host 時間、命令／序號、UART Address/Value、B4LWE ok n/v/tick、B41 IOC tx/rx/tick、pcap 兩端 MAC/IP/port 與小端 4-byte、read_NN/result.json。要求 peer 192.168.5.128:10000 回到 192.168.5.1:10000、值四方相符，LWE n、兩個累計 IOC 各從 1 逐筆遞增。從 command task start 到第一筆，以及每兩筆之間，人工留開間隔（至少 100 ms），確認 tick 在跨筆收發持續前進；單看 en 或同一筆的兩行無法驗證 tick。遇第一個 timeout、錯值、計數不合、tick 在間隔內不動、重複封包或來源錯誤就停。保留兩側介面計數、UART、pcap 及首個異常時間。無 Address 也可能卡在 MMIO 讀取；有 LWE ok 而 Host 無回覆仍待定位。現場控制讀取通過只涵蓋這次冷啟、這組控制交易。

## 4　停止與還原

停止自己的 UART／抓包，記錄統計，板卡斷電，取出同一張 SD；核對掛載點、UUID 與原 session。還原另需當次授權，使用已驗證的備份。任何錯誤即停止並保留卡片現況；12 檔讀回與原始 manifest 全數吻合、正常卸載後才交還。紀錄 restore.json、時間與交接人。B5b 或 B5a 結束後都進本節；本清單止於控制驗證。

```bash
"$PY" -IB runbooks/lab_nov30/b41_card.py restore "$M" "$SD_UUID" "$L" && umount "$M"
```

## 現場更正（2026-12-01 lab，只追加；上文不改）

本次上板（[總結](LAB_20261201_B41_SUMMARY.md)）實際照下列方式執行，操作者決定並記入 NOTES：

- **卸載要用 sudo**：第 1 節 K1 與第 4 節的 `umount "$M"`，現場改為 `sudo umount "$M"`。SD 由操作者以 sudo 掛載，`/etc/fstab` 沒有 `/mnt/sd`，lab609 無法卸載。照原文執行會讓「卸載須成功」誤判為 STOP。
- **掛載指令**：`sudo mount -t vfat -o uid=1000,gid=1000 /dev/sda1 /mnt/sd`，掛載後 lab609 可寫。
- **UART logger**：lab609 不在 dialout 群組，ttyUSB 是 root:dialout 660，所以 logger 以 `sudo -u lab609 -g dialout "$PY" -IB "$K/uart_timestamp.py" log …` 執行（與 11/30 相同）。
- **FAT dirty 訊息**：卡片經板上開機、斷電後，再掛載時 kernel 會報「Volume was not properly unmounted」，這是已知狀況。內容完整性由 put 的 12 檔檢查、全卡備份、讀回比對與 K1 把關。
- **§4 的讀回**：restore 的讀回與 put 相同，是在同一次掛載中讀取，可能來自 page cache。本次沒有做 O_DIRECT 讀回；若要與 K1 對稱，可在 restore 後、卸載前，比照 K1 以 `dd iflag=direct` 核對 `867e2b05…`。
