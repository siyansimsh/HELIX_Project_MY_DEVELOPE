# BOOT-B4 上板補充（Host 候選 001 kit B 段的補充與更正）

**撤回部署（2026-12-01）**　B4 的 DMA 緩衝區覆蓋程式碼，此映像不可上板。替代映像的審查門檻、寫卡與操作步驟見 [B4.1 現場清單](LAB_B41_KIT_SUPPLEMENT.md)。以下保留 B4 歷史記錄。

日期：2026-12-01。狀態：**已建置，未部署**（BUILT_NOT_DEPLOYED）。
本文件補充 `runbooks/lab_nov30/COMBINED.md` B 段，不修改原 kit。
契約依據：`docs/HW_SW_CONTRACT.md`；11/30 結果：`docs/LAB_20261130_SUMMARY.md`。

## 1. 映像

| 項目 | 值 |
|---|---|
| BOOT_B4.bin | `results/lab_20261130_001/boot/BOOT_B4.bin`，35,114,824 B，sha256 `c806b2f71a22281b2c258652f71dc7fb8399c7549285f4b9ed9a337e232036a7` |
| Manifest | 同目錄 `BOOT_B4_MANIFEST.json`；建置目錄 `/home/lab609/HELIX_fw/boot/b4_001` |
| PMUFW | c12ef52a…（與 B3 相同） |
| FSBL' | ad5fead1…（F1 只放開，不打脈衝；F1d 計時，與 B3 相同） |
| bitstream B | stage0b_final_c213540a，1e07dc07…（與 B3 相同） |
| app B4 | a471487048d5f459fed2ab33b4626cbbe0313cc1b363d1caac0b02e414b55e6f（以 B2d2_v2 為基礎；diff `firmware/b4/b4_vs_b2d2v2.diff`） |

和 BOOT_B3 逐段比對：分區 0（FSBL＋PMUFW）與分區 1（bitstream）的 sha 相同；只有分區 2（app，426,056 → 434,248 B）、
app 映像標頭的名稱字串與 checksum（0xa28–0xa78）、app 分區標頭的長度與 checksum（0x1201–0x123d）不同。
app 分區與 `objcopy -O binary` 的 B4 ELF 逐 byte 相同。

B4 app 相對 B2d2_v2 的變更：
1. LMK 完成後記時間點；init_done 之後等滿 20 ms（`B4_TARGET_WAIT_MS`，契約第 4 缺口 (a)）。
2. 讀 PFS1 CSR（0xB0030008／00C／200，pl_clk0 domain，不在 target_resetn 底下）。只要 st bit1、flt≠0 或 su bit4 任一成立，就印 FAIL 並跳過網路初始化，不碰 NET1，避免 CPU 卡死。
3. 讀 udp_ip，以及 NET1 identity 的 0x000–0x00C 與 0x02C。
4. 啟用 FPD ATB（HPM1，v8 `ps_fpd_atb`，第 4 缺口 (c)：在第一次 NET1 讀值正確之後才開）。
5. NET1 stage 0x40–0x58（nonce、本機與對端 IP、對端 MAC、port 10002／10000），commit 0x030。
6. LWE identity 讀取後 bind（nonce 與 NET1 相同）。
7. 每一筆 `sendUDPcmd` 都先在 LWE 登記（ticket、tx、value），再送 MM2S 4 byte，等到 DONE 後 retire。

**寫死的對端**：192.168.5.1、MAC 90:e2:ba:ed:09:e8、UDP 來源 port 10000（probe 的 control socket 就綁在 10000）。換 host 網卡要重建 app。

## 2. 上電前條件（新增）

- **SFP 線要接好，enp2s0 要 UP 而且有 carrier，然後才上電；整個 session 都不能拔線、不能 ifdown，也不能重設網卡。**
  原因：開機後 PFS1 tap 只要 armed，phy_rx_rst 一旦再出現（link 掉了，10G RX watchdog 在約 2 ms 內就會重置 GT RX），
  就會鎖住 rx_event → raw_fatal，run_udp_resetn 永久拉低，只能重新上電。
  B4 會在第一次 NET1 存取前印 `B4NET FAIL pfs1_tripped`，但如果 tap 從頭到尾沒有 armed（link 一直沒起來），
  NET1 讀取會一直停住，UART 只會停在 `B4NET pfs1 …` 這一行。
- 在 lab 現場，依本文件與 Codex 的審查結論（`docs/codex/`）操作（使用者決定，2026-12-01）。
- 執行 probe 前，先用 `ss -uanp | grep -E ':1000[01]\b'` 確認 10000／10001 沒被占用（只看，不處理別人的程序）。
- **ping 不能當健康檢查**：這個 UDP stack 沒有 ICMP，11/30 的 B3 和原版對照組都 0 回覆。改用 ARP（`ip neigh`）。

## 3. 寫卡（操作者掛載／卸載；同 B3 流程）

```bash
source results/nov30_physical_<新 session>/session.sh    # 或依 COMBINED.md 第 0 節新開 session
checkcard && sha256sum "$M/BOOT.bin"                      # 記錄卡上現有映像
cp -- results/lab_20261130_001/boot/BOOT_B4.bin "$M/BOOT.bin" && sync
sha256sum "$M/BOOT.bin"                                    # 必須 = c806b2f7…36a7
```
其他 11 個檔案用 SD_BEFORE.sha256 核對。卸載交給操作者。

## 4. 預期 UART（依序）

前半段與 B3（`results/nov30_physical_Jr85Dj2x/B3/uart.tsv`）相同：

| 行 | 預期 | 不符時 |
|---|---|---|
| FSBL 標頭 | `Release 2022.2   Jul  4 2026  -  17:39:53` | FSBL 不是 FSBL'：停 |
| F1D | `F1D valid=F freq=99999001 data5_in=0 oen5_in=0`、`F1D done_to_iso=…`（B3 為 5551565） | 記錄 |
| PFS1C 0 main | `st=00000000 flt=00000000 su=53470100 … first_su4=none` | **su bit4=1 → F1 失效，停** |
| LMK | `Set config from ID on LMK      Pass` | 停 |
| ADC | `Tile 2 is active`、`ADC20 Status`、`DataPathClockStatus - 1` | 停 |
| DAC | `Tile 0 is active`、`error while resetting tile (DAC) 1`、`DAC deferred (owner gate)` | **預期內**（C6：watchdog 沒有武裝，DAC owner gate 關閉；B4 只做 RX） |
| GPIO 之後 | `su=53470101`（bit0 arm_low_seen），一直到 `PFS1C 11 init_done` | su 出現 bit4 → 記錄後停 |

B4 新增：

| 行 | 預期 | 不符時 |
|---|---|---|
| `B4NET wait_done lmk+<N>ms` | N ≥ 20（B3 時間軸約 1260） | — |
| `B4NET pfs1 st= flt= su=` | `00000000 00000000 53470101`（bit5 可為 1：0x53470121） | `B4NET FAIL pfs1_tripped` → 見第 6 節 |
| `B4NET net1 id= ver= st= flt= live=` | `3154454e 00010000 00000000 00000000 c0a80580` | 停在這行之前 → NET1 存取卡住（第 6 節） |
| `B4NET atb result= isr= est_us=` | `0 00000000 ≈1311` | result≠0 或 isr≠0 → FAIL atb，停 |
| `B4NET net1 bound st= flt= written=` | `00000003 00000000 0000007f` | 停 |
| `B4NET lwe id= ver= st= fatal=` | `3145574c 00010000 00000000 00000000` | 停 |
| `B4NET lwe bound st= fatal=` | `00000021 00000000` | 停 |
| `B4NET ready` | 出現 | — |
| `PFS1C 12 net_done` | st=0、flt=0、su=53470101 | 記錄 |
| 每一筆回覆 | 舊 app 的 `Address:<hex> Value:<dec>`，接著 `B4LWE ok n=<k> v=<hex>`，k 從 1 連續遞增 | `B4NET FAIL lwe_*` → 第 6 節 |

`B4NET FAIL` 一律是 `B4NET FAIL <名稱> <值1> <值2>`。出現後網路初始化放棄（net_state=-1），之後的回覆都會印 `B4LWE skip`，不會送出。

## 5. B4 上板步驟（取代 kit B 段的 B3–B7；每一步都要當次授權）

```bash
ip -br link show enp2s0; ip -br addr show enp2s0            # LOWER_UP、192.168.5.1/24
runp B B3 read pfs1_id                                      # 0x31534650
ip neigh show 192.168.5.128 | tee "$L/B/neighbours.txt"     # 02:00:00:00:00:00 REACHABLE/STALE
runp B B4 read pfs1_id pfs1_version pfs1_status pfs1_faults pfs1_nonce_lo pfs1_nonce_hi pfs1_masks pfs1_words pfs1_startup
runp B B5a read udp_ip udp_gw udp_ifg udp_pkt rfdc_adc2_state rfdc_adc2_status
runp B B5b read rfdc_dac0_state rfdc_dac0_status            # 預期 Gate（DAC 被 owner gate 擋住）；記原值，不算失敗
```

- B4 表：version 0x10000，status、faults、nonce 兩半、masks 都是 0，words 14，startup 0x53470101 或 0x53470121。
  B4 app 不做 PFS1 bind，所以 status=0 是正確值。
- B5a：udp_ip 0xC0A80580、gw 0xC0A805FF、ifg 512、pkt 1024；adc2 state 低四位 15、status bit3=1。
- UART 的 `B4LWE ok n=` 必須等於目前為止的回覆總數（B3 的 1 筆、B4 的 9 筆、B5a 的 6 筆……）。
- RX（B61／B63）不在本補充的預設範圍內，要另外授權。XSim 已驗證：bind 之後 legacy RF 封包能送到 192.168.5.1:10001，
  而且與 LWE 回覆並行時兩者都正常。但上游 packetizer／stream_manager 沒有模擬，結果是 UNKNOWN。
- 禁止：wd-arm、任何 TX、對 0xB0020000–0xB0023FFF（HPM1）或 NET1 做 readReg（probe 的 REG 表已經擋掉）。
  RF 與網卡相關的停止條件見下一小節。

### 停止條件（2026-12-01 使用者追加，優先於其他步驟）

1. **NET1 bind 完成之前，禁止觸發任何 RF**（RX、TX、changeRXsplit、enableRX、triggerRX 都算）。UART 沒有出現 `B4NET ready` 就不准送 RF 命令。
   原因：legacy RF 的目的 IP 要靠一筆被接受的命令學到。bind 前觸發的 RF 會讓 ARP 打向 192.168.5.255，legacy UDP TX 卡住約 29 s（XSim rx8stall）。
   如果 bind 前已經誤觸 RF：停止，記錄 UART 與 pcap，冷開機重來，不要在同一次開機內等待或重試。
2. **session 期間不得拔插 SFP，也不得變動網卡**（ifdown／ifup、改 IP、NetworkManager 重新連線、重設網卡都算）。
   原因：C17。tap armed 之後 link 只要掉一次，就會永久 fault（run_udp_resetn 一直拉低），只能冷開機恢復。
   如果 link 中途掉了：停止，記 `ip -s link show enp2s0`、UART 與時間，冷開機才能繼續。
3. 不要讀 0xB0030204（Codex 的 ready CSR 草稿只存在於重建 C 的新映像）。在 B（c213540a）上讀這個位址會 SLVERR，並鎖住 PFS1 local fault。probe 的 REG 表本來就沒有這個位址，不要另外手動讀。

## 6. 判讀

| 現象 | 解讀 | 動作 |
|---|---|---|
| main 的 su bit4=1 | F1 沒有生效（FSBL 不對） | 停，核對 BOOT sha |
| `B4NET FAIL pfs1_tripped`（st bit1 或 su bit4） | fence 已 trip：最可能是 link 在 tap armed 之後掉過（raw rx_event），或 ATB 以外的 udp/rf/ps cause | 記 UART；檢查 enp2s0 link 計數；斷電重來 |
| UART 停在 `B4NET pfs1 …`，沒有 `net1 id` | NET1 讀取卡住：run_udp_resetn 沒放開（tap 沒 armed：link／96M3），A53 停在 AXI 讀 | 拍 LED、記 ip link，斷電；UNKNOWN |
| `FAIL net1_id`／`FAIL lwe_id` | identity 不符：bitstream 不是 c213540a | 停 |
| `FAIL atb` | FPD ATB 啟動失敗（boot_isr≠0 表示之前已有 ATB 事件） | 停 |
| `FAIL net1_commit`（st≠3） | NET1 拒絕 commit（tuple 不合法或已 bound） | 停 |
| `ready` 之後 B3 無回覆，UART 沒有 `Address` | 封包沒到 app：host 來源 port 不是 10000、host MAC／IP 和寫死的不同，或 DMA／IRQ（XSim 沒涵蓋） | 記 pcap，停 |
| UART 有 `Address`，沒有 `B4LWE ok` | 卡在 LWE 或 MM2S（`FAIL lwe_done st=…` 會列狀態） | 停 |
| UART 有 `B4LWE ok`，host 沒收到 | 封包有送出，但被 host 丟了（MAC／IP／port） | 記 pcap |

B3 與 B4 對照：B3（舊 app、NET1 未 bind）的板上結果是 ARP 有回、readReg 無回、su=0x53470101、st=0、flt=0。
XSim nobind 模式逐項重現了這組結果（ARP 回覆、readReg 被丟、沒有 cause），模型與板子一致。
B4 只多了 bind 和 LWE，在 XSim b4 模式中對同一個 pcap 封包有正確回覆。

## 7. 更正 kit B 段的錯誤前提

kit B 段（`COMBINED.md` 第 103–137 行）假設 **bitstream B 搭配舊 ELF 就能回覆 readReg**，這是錯的：

1. B 的 router（`sealed_control_frame_router`）在 NET1 `profile_ready=0` 時，會在第一個 beat 就丟掉 PS port（10000）的 UDP。
   舊 app 不會 bind NET1，所以命令到不了 app（C9）。
2. 就算命令到得了，舊 app 的 4 byte 回覆也沒有先在 LWE 登記。NET1 未就緒時送 MM2S 會鎖住 foreign_dma；LWE 未 bound 或沒有登記時出現回覆會產生 fault。兩者都會造成 udp_causes 並讓 fence trip（C10、C11；前者已在 XSim nobind 驗證）。
3. DAC0 在 watchdog 沒武裝時，會被 owner gate 擋住（C6），所以 B5 的「兩個 tile 都 running」和 G5 在 B 上做不到；B4 改為只檢查 ADC2。
4. 「B3 無回覆就停止還原」這條規則照舊，但無回覆的成因不是 S0-1 或 F2。
5. 另外：legacy RF 封包的目的 IP 是 legacy RX 最後一次學到的來源 IP。bind 之前的命令都被丟，所以 bind 之前觸發的 RF 一定送不到 host，
   還會把 legacy UDP TX 卡住約 29 秒（ARP 打向 192.168.5.255；XSim rx8stall）。

## 8. 只能上板才知道（UNKNOWN）

- GT／SFP link 與 phy_rx_rst 的實際行為；開機時 tap armed 的時間。
- AXI DMA S2MM／MM2S 與 IRQ 121／122 在 B 上的實際運作（XSim 只驗到 AXIS 介面）。
- 實板 ATB 的 est_us，以及 LWE DONE 的延遲（XSim 約 0.3 ms，其中包含 TB 的 HPM1 輪詢）。
- RX8 上游（packetizer_sid1、stream_manager_sid1、sid1_udp_aggregate）在 B 上的資料與 fault 行為。
- 以上任何 XSim PASS 都不等於實板資格。
