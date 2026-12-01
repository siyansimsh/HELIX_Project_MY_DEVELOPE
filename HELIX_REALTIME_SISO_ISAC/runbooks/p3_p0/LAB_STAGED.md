# P3 分層上板清單

同一組 P0 Host 單框流程、測試波形、接線與 build 貫穿前三層。每次只改表中一個變數。先核對前段收據，再向操作者取得下一段當次授權。寫入候選、還原原卡各自需要 SD 寫入授權；每個 S1、S2、N3 各自需要 RF 授權。N=100 僅有離線模擬收據。

| 順序 | 變數與進入條件 | 通過條件 | 停止條件 |
|---|---|---|---|
| 1. 原卡 P3＋P0 Host | 原卡 BOOT `867e2b05…`，原卡身分與交接連續，直接冷開機 | S1 PER_GRID：1/1 raw、1/1 CRC／預期 TB SHA。再做 S2 SESSION_ONCE：30/30 raw、前 12/12 CRC／預期 TB SHA；保存 grid rate 與交易拆解。 | 卡別不明、開機／連線異常、任一筆不符，停在原卡。 |
| 2. P31 | 第 1 層 S1、S2 均過；寫入 P31、K1、卸載、冷開機。增加 DMA／GIC 韌體變數。 | 相同 S1、S2 判準；UART 無持續 DMA error，命令連續可回覆。與第 1 層比較每框延遲。 | K1、卸載或開機失敗、timeout、CRC／TB 不符或異常中斷，保留本層資料。 |
| 3. P3P N=0 | 第 2 層均過並已還原原卡；寫 P3P、K1、卸載、冷開機。增加 PL 變數。 | S1、S2 均用預設 N=0。Host 檢查 requested／applied=0，沿用舊 OFDM／UPS 設定讀回、Guard key 寫／讀及單框完成計數。比對同一批已知 TB。 | 任何舊位址讀寫、N 回讀、Guard、raw 或 TB 異常即停；WNS +0.004 ns 是離線 timing 結果。 |
| 4. P3P N=3＋RD 初測 | 第 3 層 S1、S2 通過並取得明確 N=3 授權；保持同次 P3P 開機。 | 一次上傳、一次 commit、三次 release／start／complete、DONE32 差值 3，3 個完整 raw，seq 連續、tick 遞增、lost=0、末端 FIFO 空、N 回復 0。離線輸出 REPLAY range／警告。 | 漏窗、額外窗、資料不完整、DONE32 或清理異常都停；不重送、不升 N。三窗不足以形成預設 32 窗 RD，Doppler 留空是預期結果。 |

## 共用準備

在子專案開 Bash。操作者確認板卡專用、SFP 已接、DAC → TX 端 10 dB → ADC conducted，無天線或放大器。每個映像各開 UART、pcap，保存完整冷開機與各段時間。下列預檢於現場執行。

```bash
set -euo pipefail
PY=/home/lab609/.venv/bin/python3
B=results/p3p_burst_build_002
M=/mnt/sd
LAB=$(mktemp -d results/p3_lab_XXXXXXXX)
ps -eo user,pid,etime,comm | rg 'm114064552|vivado|hw_server|xsct' || true
ip -br addr show enp2s0
cat /sys/class/net/enp2s0/mtu
ls -l /dev/serial/by-id
ss -uanp | rg ':1000[012]\b' || true
findmnt --mountpoint "$M" || true
sha256sum "$B/p3_continuous_session"
```

Host binary 應為 `b02f922ef851e523a1ff57de66f7e682e2edf8b99db3f3646972041617c8909a`。確認 enp2s0 為 192.168.5.1/24、MTU 9000，10000–10002 可用，無他人占用板卡或記錄裝置。身分不明就停。以 `IMAGE=P0`、`P31` 或 `P3P` 選本層；每層僅執行一次下列設定，候選要先做下一節的寫卡流程。

```bash
IMAGE=P0
L="$LAB/$IMAGE"
mkdir -- "$L"
K1=()
if [[ $IMAGE != P0 ]]; then K1=(--card-readback "$L/put_K1.json"); fi
```

在兩個獨立終端分別啟動既有 UART 與 pcap 指令，將 `L`、`PY` 設為相同值，`TTY` 設為已核對的本板 PS UART by-id。等 UART logger 與 tcpdump 均已就緒，冷開機並記錄本次唯一的 `BOOTSESSION`；例如 `P3P_LAB_BOOT03`。確認正常的 DAC 初始化、無持續 DMA error、carrier=1。命令服務異常即停。

```bash
sudo -u lab609 -g dialout "$PY" -IB results/lab_readiness_20261129_001/kit/uart_timestamp.py log --dev "$TTY" --out "$L/uart.tsv"
```

```bash
( set -C; sudo tcpdump -p -ni enp2s0 -s 0 -U -w - 'host 192.168.5.128 or ether host 02:00:00:00:00:00' > "$L/session.pcap" )
```

## 候選映像的 K1 及還原

第 1 層使用原卡。P31、P3P 每次都從已核對的原卡與斷電板卡開始；每次寫入或還原前單獨取得授權。首次 mount 前目視核對裝置和 UUID 15FA-1B2F，已有不明掛載就停。P31 SHA 為 `41b34a93bce5edd433c085d367941c85281ee94ecb96266bc422f224b48ce2fc`，P3P SHA 為 `2d278e68ba8a82dd01f54ae84b0ceb178e89efa79e43052d7a128e61ddae0294`。

```bash
sudo mount -o "rw,uid=$(id -u),gid=$(id -g)" UUID=15FA-1B2F "$M"
findmnt --mountpoint "$M" -o SOURCE,UUID,FSTYPE,OPTIONS
"$PY" -B runbooks/p3_p0/card.py put "$IMAGE" "$M" "$L"
"$PY" -B runbooks/p3_p0/card.py check-put "$IMAGE" "$M" "$L"
sudo umount "$M"
if findmnt --mountpoint "$M"; then exit 1; fi
```

確認 12 檔及 `put_K1.json` 中 O_DIRECT SHA；卸載成功才移卡。每層結束後，先保存 session、UART、pcap 與 tcpdump captured/received/dropped，斷電再取卡。P31 → P3P 也須先用 P31 的 `L` 還原，再換新的 P3P 目錄。還原段如下。

```bash
sudo mount -o "rw,uid=$(id -u),gid=$(id -g)" UUID=15FA-1B2F "$M"
"$PY" -B runbooks/p3_p0/card.py restore "$IMAGE" "$M" "$L"
"$PY" -B runbooks/p3_p0/card.py check-restore "$IMAGE" "$M" "$L"
sudo umount "$M"
if findmnt --mountpoint "$M"; then exit 1; fi
```

`restore_K1.json` 須含 12 檔、O_DIRECT 及原 BOOT SHA `867e2b05b92118efc8bca96a351a74ff835b2c5ee69c0ad373a0cfb6fec29a28`。任何一步錯誤即停止，保存原備份、掛載狀態與當時記錄。

## S1、S2 操作

下列函式一次只做一段。先設定本次冷開機的 `BOOTSESSION`。得到 S1 當次授權後執行 `ordinary S1`；讀完 S1 驗收後，再取得 S2 授權執行 `ordinary S2`。S1 以及 S2 各有一次額外的單框 priming，實際 TX 次數應為 2、31。N3 的授權則沒有 priming。

```bash
ordinary() (
  set -euo pipefail
  local stage="$1" n policy
  case "$stage" in
    S1) n=1; policy=PER_GRID ;;
    S2) n=30; policy=SESSION_ONCE ;;
    *) return 2 ;;
  esac
  local rid="${IMAGE}_${BOOTSESSION}_${stage}"
  "$PY" scripts/p3-session authorize --output "$L/${stage}_AUTH.json" --run-id "$rid" \
    --operator "$USER" --session-id "$BOOTSESSION" --max-seconds 60 --max-grids "$n" "${K1[@]}"
  "$PY" scripts/p3-session run --run-dir "$L/$stage" --build "$B" --authorization "$L/${stage}_AUTH.json" \
    --run-id "$rid" --grids "$n" --max-seconds 60 --priming "$policy"
  "$PY" scripts/p3-session decode --run-dir "$L/$stage" --output "$L/${stage}_decode" --limit 12
  "$PY" scripts/p3-session metrics --run-dir "$L/$stage" --output "$L/${stage}_metrics.json" --decode "$L/${stage}_decode"
  "$PY" - "$L" "$stage" "$n" <<'PY'
import json, sys
from pathlib import Path
lab,stage,n=Path(sys.argv[1]),sys.argv[2],int(sys.argv[3])
def read(path): return json.loads(path.read_text())
s=read(lab/stage/'p3_run/P3_SESSION_RECEIPT.json')
jobs=read(lab/(stage+'_decode')/'DECODE_RECEIPT.json')['completed_jobs']
if not (s['status']=='COMPLETE' and s['rx_enabled_after']=='false' and int(s['completed_grids'])==n
        and int(s['trigger_tx_calls'])==n+1 and int(s['trigger_rx_calls'])==n and len(jobs)==min(n,12)
        and all(j['crc_pass'] and j['frame_state']=='VERIFIED_P3_TEST_TB' for j in jobs)):
    raise SystemExit('STOP: native, CRC or expected test TB did not qualify')
print(stage,'PASS',n,'grids;',len(jobs),'CRC and expected TB SHA matches')
PY
)
```

每次使用新 run ID／目錄。預設三份波形循環對應歷史 MP4 測試 chunks 0、1、2；decoder 對通過 CRC 的 TB 逐筆比對正確的 chunk index 與 SHA。這個 RF 基準沒有 JPEG 顯示要求。各層保留 raw、Guard 狀態、逐框時間、離線解碼與 metrics，並列比較 grid/s 與每個 stage 的 median／p95／max。輸出 fault、unknown、timeout、partial、CRC／SHA 錯誤或 RX 關閉失敗，停在當層。需要中止可在另一終端 `touch "$L/$stage/STOP_REQUEST.json"`；記錄結束狀態，不自動重試。

## P3P 的 N=3 與 RD 初測

同一張 P3P、N=0 的 S1 和 S2 均通過後，另取 **一次上傳、三次播放** 的當次授權。若中途重啟或換卡，重新確認 session。先核對 `IMAGE=P3P`、兩個 N=0 收據、K1 與 Host build。只在此段執行：

```bash
[[ $IMAGE == P3P ]]
RID="P3P_${BOOTSESSION}_N3"
"$PY" scripts/p3-session authorize --output "$L/N3_AUTH.json" --run-id "$RID" --session-id "$BOOTSESSION" \
  --operator "$USER" --max-seconds 60 --max-grids 3 --replay-copies 3 --card-readback "$L/put_K1.json"
"$PY" scripts/p3-session run --run-dir "$L/N3" --build "$B" --authorization "$L/N3_AUTH.json" \
  --run-id "$RID" --grids 3 --max-seconds 60 --replay-copies 3
"$PY" - "$L/N3/p3_run/P3_SESSION_RECEIPT.json" <<'PY'
import json, sys
with open(sys.argv[1]) as stream:
    r = json.load(stream)
s = r['stats']
if not (r['status'] == 'COMPLETE' and not r['cleanup_error'] and r['rx_enabled_after'] == 'false'
        and int(r['trigger_tx_calls']) == 1 and int(r['trigger_rx_calls']) == 3
        and int(r['primings']) == 0 and int(r['completed_grids']) == int(r['replay_copies']) == 3
        and (int(s['done32_after']) - int(s['done32_before'])) % 2**32 == 3
        and int(s['lost_before']) == int(s['lost_after']) == 0):
    raise SystemExit('STOP: retain the burst receipt and all partial evidence')
PY
"$PY" scripts/p3p-rd --session "$L/N3" --output "$L/N3_rd"
```

保存 `N3/p3_run/{P3_SESSION_RECEIPT,Grid_0,Grid_1,Grid_2}.json`、三份 raw、UART、pcap、`N3_rd/{RD.json,range.npz}`。記下三個 seq/tick 與兩個差值、lost、requested/applied 及 DONE32 驗收結果。RF 開窗 tick 只代表該窗；P3P IQ 封包沒有同事件標籤，實體配對須保留候選身分。若起始 lost 已大於 0，記錄該 epoch 並停止本次 burst。三窗的驗收是 range 與 RF 開窗間隔。已 commit 的 burst 會播放到 N，Host stop 只停止後續動作；緊急時由現場操作者斷電。

離線預演以先前保留的 33-grid shim session 前 12 筆進入正式 MATLAB decoder，一次初始化，12/12 通過 CRC 並符合預期 TB SHA。原卡、P31 與 P3P 的現場結果各自填寫。[離線解碼收據](../../results/p3_lab_decode_001/DECODE_RECEIPT.json)。

[Host replay 證據](../../docs/P3P_FINITE_REPLAY.md) · [RD 判定與收據](../../docs/P3P_OFFLINE_RD.md) · [camera 預算](../../docs/P3_CAMERA_GOODPUT.md)。
