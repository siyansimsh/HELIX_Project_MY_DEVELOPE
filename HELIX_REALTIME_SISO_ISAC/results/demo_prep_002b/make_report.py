"""Generate the review tables from the sealed measurements."""
import json
from pathlib import Path
from statistics import mean
D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def times(label):
    f=D/f'bench/{label}/session/worker_jobs.jsonl'
    if not f.exists():return None
    vals=[]
    for line in f.read_text().splitlines():
        row=json.loads(line);e={x['label']:int(x['monotonic_ns']) for x in row['trace']['events']}
        if row['ordinal']>=2:vals.append((e['job.end']-e['job.begin'])/1e6)
    return mean(vals) if vals else None
def system(root):
    rows=[json.loads(x) for x in (root/'SYSTEM.jsonl').read_text().splitlines()]
    a,b=rows[0],rows[-1];delta=[y-x for x,y in zip(a['cpu_jiffies'],b['cpu_jiffies'])]
    total=sum(delta[:8]); sec=(b['monotonic_ns']-a['monotonic_ns'])/1e9
    devs={d:(b['diskstats'][d][6]-v[6])*512/sec/1e6 for d,v in a['diskstats'].items() if d in b['diskstats']}
    return len(rows),100*(total-delta[3]-delta[4])/total,100*delta[4]/total,devs
def render():
    r=read(D/'REVIEW.json'); b=r['bench']
    old,new=b['combined'],b['candidate']; buf=[]
    put=buf.append
    put('# Conducted demo V2.1｜Host 效能與離線驗收\n')
    put(f"30 個不同 JPEG、30 張 RD、60 個 burst、540 個窗，在相同 CPU 配置及模擬完整封包寫入下，V2 暖態平均 **{old['cycle_s_mean']:.3f} s**、p95 **{old['cycle_s_p95']:.3f} s**；V2.1 為 **{new['cycle_s_mean']:.3f} s**、**{new['cycle_s_p95']:.3f} s**。平均縮短 {100*r['mean_reduction']:.1f}%，p95 縮短 {100*r['p95_reduction']:.1f}%。[版本差異](DIFF.md)。此速率屬 localhost；12/07 的實機 V2 是 4.717 s，V2.1 實機更新率仍待量測。[機器收據](REVIEW.json) · [上板步驟](RUNBOOK.md)\n")
    put('## 先定位｜相同 V2 shim 的對照\n')
    put('30 張場直接使用已知 JPEG 檔作為 shim 來源；最終版另走真正的本機 HTTP producer 驗證三張 JPEG 的預覽、READY、取件與解碼。[HTTP 完整場](camera_gate_final/VERIFIED.json)。效能對照使用相同 MATLAB encoder／decoder、小 JPEG、每個通訊 TB 播放兩窗 與 16 窗／感測 burst。各場依序執行、同一儲存卷 與固定四個 CPU（16–19）；OPENBLAS 與 OMP 設 1。用第 2 次 JPEG 發布到最後的相鄰區間，不含授權、worker 暖機與 teardown。CPU 壓力為相同 CPU 集合上兩個各約 70% duty 的計算程序，代表可重現的壓力點。12/07 沒有歷史 CPU 或 I/O 取樣可把它等同當時其他使用者的實際負載。本次未操作其他使用者的程序。前導試跑的 MATLAB 未在受限環境內啟動，該場沒有產品，所有統計皆使用已完成的 localhost 場。\n')
    put('封包等量寫入依保存 pcap 中一對真實交易的原封包記錄，依相對時間，以每包一次 unbuffered write 寫入同一卷。每輪是 204 個感測及 36 個通訊資料包記錄，包括上傳及回傳。主要組以 burst 目錄建立對齊；涵蓋資料包寫入量與突發形狀。未模擬 kernel capture、控制小包或 tcpdump CPU 開銷。對照組的背景磁碟寫回與主機負載仍然可變。\n')
    put('| V2 負載 | 暖態樣本 | 平均／p95 秒 | SENSE raw 同步 ms | COMM 產品 ms | SENSE＋COMM 發布 ms | 保留的最後兩筆 MATLAB job ms |\n|---|---:|---:|---:|---:|---:|---:|')
    for key,label in [('idle','無額外負載'),('io','只有封包寫入'),('cpu','只有 CPU'),('combined','完整 pcap 等量寫入＋CPU'),('header','128-byte 等量寫入＋CPU')]:
        a=b[key];m=a['mean_ms'];j='／'.join(f'{x:.0f}' for x in a['last_two_worker_job_ms'])
        put(f"| {label} | {a['n']} | {a['cycle_s_mean']:.3f}／{a['cycle_s_p95']:.3f} | {m['sense_raw_sync_ms']:.0f} | {m['comm_product_ms']:.0f} | {m['comm_publish_ms']+m['sense_publish_ms']:.0f} | {j} |")
    put('\n獨立 instrumented V2 沿用原生 main 物件，只於連結時量每次 fsync。下表的 Grid 是各 Grid 描述檔 fsync 合計，不含目錄同步；發布是兩次產品結束到 LATEST 發布間隔之和。第四、五列補足 I/O／CPU 時的直接 Grid 量測。MATLAB job 僅使用 worker 自己的 job.begin/end 時鐘；其餘 Host 階段屬 CLOCK_MONOTONIC。\n')
    put('| fsync 邊界／負載 | 暖態平均／p95 秒 | 整場秒 | SENSE Grid fsync ms | COMM 產品 ms | 兩次發布 ms |\n|---|---:|---:|---:|---:|---:|')
    for key,label in [('file','逐檔'),('burst','同一 burst 歸組'),('session_clean','session 結尾'),('io_trace','逐檔＋完整封包'),('cpu_trace','逐檔＋CPU')]:
        a=b[key];m=a['mean_ms'];put(f"| {label} | {a['cycle_s_mean']:.3f}／{a['cycle_s_p95']:.3f} | {a['wall_s']:.1f} | {m.get('sense_grid_file_sync_ms',0):.1f} | {m['comm_product_ms']:.1f} | {m['sense_publish_ms']+m['comm_publish_ms']:.1f} |")
    for k in ('io_trace','cpu_trace','burst','session_clean'):
        if 'warm_worker_mean_ms' in b[k]:
            put(f"\n{k} 的逐 job MATLAB 本體平均 {b[k]['warm_worker_mean_ms']:.1f} ms（暖態 {b[k]['warm_worker_n']} 筆）。")
    put('\n歸組與 session 結尾組仍將所有 dirty fd 做真正 fsync，僅改 raw／Grid 的 barrier 位置；每檔 ms 在延後組依檔案身分歸回原 burst，可能實際發生於結尾。IPC、STOP、授權與解碼收據的同步保持有效。session-only 只在專用離線診斷二進位測試。首輪 session 條件的名稱意外觸發了封包寫入模擬；保留原收據，表格改用確認沒有額外子程序的 session_clean。\n')
    put('| 固定兩容器的額外隔離實驗 | 週期內 storage ms | 結尾補同步 ms／四輪 | 含尾端 ms／輪 |\n|---|---:|---:|---:|')
    for k,g in r['layout'].items():put(f"| {k} | {g['warm_storage_ms']:.1f} | {g['finish_ms']:.1f} | {g['inclusive_ms']:.1f} |")
    put('\n以上固定布局重播相同的 shim IQ 與描述內容，三種策略輪換順序，每種 12 輪；file 在每窗寫完兩個檔就同步，burst 在整個 burst 結尾同步兩檔，session 收尾才同步。這項只量儲存，不含 FFT 或 MATLAB。[逐次 barrier](LAYOUT.json) · [完整場統計](BENCHMARKS.json)\n')
    put('## 歸因與實作優先順序\n')
    put('1. **先處理持久化。** 即使沒有額外競爭，今天同機 V2 也已超過 12/07 的 4.717 秒；單獨加 pcap 寫入或 CPU 都沒有穩定重現由 1 秒變 4.7 秒的變化。歷史實機的 SENSE 回傳約 8 ms、raw 同步 541 ms、驗空至 disableRX 約 504 ms。直接 barrier 量測與固定布局對照支持優先減少同步次數。歷史最後一段是 Grid 持久化路徑的上界。\n2. **COMM 產品與工作程序交接仍需分開看。** 12/07 的 COMM 產品為 1.634 s，保存的最後兩個 MATLAB job 為 130–136 ms。本次 CPU 單因子與 worker 資料沒有顯示足以單獨解釋數秒的延遲。下一場可以用逐 job 的 compute、prepare、commit、ack、fsync 精確拆分。\n3. **發布為次要但可直接量測的成本。** V2 本來就只寫一次完整 event；另一筆是需同步的小型 JSON 描述。V2.1 改為原子切換相對 symlink，省去這個描述檔的 fsync。系統負載受其他程序、磁碟韌體和快取狀態影響；當晚缺少系統資料，無法事後唯一證明 tcpdump、某個 GUI 或實體儲存裝置是歷史 3.710 s 差額的原因。[12/07 原始拆解](../demo_onboard_20261207/REPORT.md)\n')
    put('## V2.1 差異與量測範圍\n')
    put('- **資料與配對。** Native 每份到達即 append 到 burst 的 raw/iq.bin。核對實收、sent、terminal、資料長度、二次 SHA、stamp 序列、lost、額外窗及 DONE32；先同步容器與目錄，再持久化 Grid.index.json（順序、offset、長度、SHA、TX 身分、seq/tick/lost），最後原子發布 BURST.json。故障或期限中止可留 raw，沒有已發布收據的檔案不交給產品層。\n- **讀取。** Packed reader 核對容器、索引與每個 slice；RD、dashboard 與舊工具共用驗證邊界。MATLAB 只需一個 w1 檔，從容器重建可重新產生的 SHA 命名快取。既有科學 reader 可在 RAM 檔案系統暫時展開原樣，或用 packed.py 顯式匯出。原 V2 入口、binary、授權、校驗及產品保留；共用 binder 新增明確格式才選用的讀取分支。[native 差異](native.patch) · [相容 reader](../../src/helix_isac/capture/p3/packed_grid.py)\n- **計時與發布。** 每輪、每次 native handoff、來源驗證、slot prepare／commit／ack、worker 原始分段、產品、event／LATEST 都有計時。Python 與 native 的 fsync 各記開始、結束和路徑，native 包含 rc；ACK 的資料與目錄同步可用檔名和階段對照；MATLAB 提供其程序內部計算時鐘。SYSTEM.jsonl 以約 1 Hz 保存 CPU jiffies、loadavg 與主機磁碟累積 counters，可對照單調時間。整場收據釘選三個 trace。資料發布順序為事件持久化 → 替換 LATEST → 同步父目錄。\n- **相機。** 授權前可驗證預覽與暖機，預覽不佔兩格正式佇列。授權完成並建立 deadline 才發布 CAMERA_READY；首張等待消耗同一上限。producer 的 --wait-taken 依 run_id、source_id、相機 frame ID 和 JPEG SHA 等 encoder 取走才送下一張。瀏覽器送出一份預覽後，用 camera token 查詢 READY；等待時繼續本地顯示，不送正式 JPEG。HTTP 檔案 producer 則等同場的 READY 檔。[瀏覽器握手](browser_ready/VERIFIED.json)。[三張 HTTP 握手收據](camera_test/VERIFIED.json)\n')
    put('| 合併負載暖態每輪平均 ms | V2 | V2.1 |\n|---|---:|---:|')
    for k,title in [('sense_capture_ms','SENSE 擷取'),('sense_raw_sync_ms','其中 raw 同步'),('comm_capture_ms','COMM 擷取'),('comm_product_ms','COMM 產品'),('sense_product_ms','RD 產品'),('sense_publish_ms','SENSE 發布'),('comm_publish_ms','COMM 發布')]:
        put(f"| {title} | {old['mean_ms'][k]:.1f} | {new['mean_ms'][k]:.1f} |")
    put(f"\n每輪各產生一張 JPEG 和一張 RD，這組暖態相當於每秒 {1/new['cycle_s_mean']:.3f} 張 JPEG 與 {1/new['cycle_s_mean']:.3f} 張 RD。V2.1 的 COMM 產品仍需 {new['mean_ms']['comm_product_ms']/1000:.3f} s；RD 產品增加 {(new['mean_ms']['sense_product_ms']-old['mean_ms']['sense_product_ms']):.0f} ms，包含相容格式展開與驗證。目前的離線資料無法把增加量唯一歸因於格式轉換。\n")
    comm=[row for row in read(D/'PERF_BREAKDOWN.json')['rows']
          if row.get('role')=='COMM' and row['cycle']>=3]
    def stage(name):return mean(row['spans_ms'][name] for row in comm)
    put(f"COMM 暖態的 {len(comm)} 筆逐 job 記錄中，decoder slot 準備及發布平均 {stage('decoder.slot_prepare_publish'):.0f} ms、等待／驗證／確認 {stage('decoder.wait_validate_ack'):.0f} ms，MATLAB 內部 job 平均 {mean(row['worker_job_ms'] for row in comm):.0f} ms。ACK 檔同步平均 {mean(row['ack_fsync_ms'] for row in comm):.0f} ms。這些範圍有重疊；下一次效能工作應先檢視 decoder slot 交接與 ACK 的磁碟等待。[逐 job／burst](PERF_BREAKDOWN.json)\n")
    count,cpu,io,dev=system(D/'bench/candidate/session')
    put(f"\nV2.1 此場系統樣本 {count} 筆。全機 CPU busy 約 {cpu:.1f}%，iowait {io:.1f}%；磁碟寫量為全機累積，包含其他工作，父裝置與分割區不可相加。nvme0n1 的平均寫入 {dev.get('nvme0n1',0):.2f} MB/s。[逐次同步與系統 trace 身分](bench/candidate/session/TDM_RECEIPT.json)\n")
    if 'aligned_old' in b:
        x,y=b['aligned_old'],b['aligned_packed']
        put(f"補做反序測量，先跑 V2.1 再跑 V2，鏡像寫入改跟隨第一份 raw 的建立；兩組都使用完整資料包及相同 CPU 負載。V2.1 平均／p95 為 {y['cycle_s_mean']:.3f}／{y['cycle_s_p95']:.3f} s，V2 為 {x['cycle_s_mean']:.3f}／{x['cycle_s_p95']:.3f} s，各 {x['n']} 個暖態間隔。\n")
    put('另在 SENSE 與 COMM 注入一筆多餘 stamp，均在 index／BURST 發布前停止；有效 PARTIAL 的 15 筆仍可讀回，STOP 能關閉 RX。[故障收據](fault_checks/VERIFIED.json) · [逐階段計時](PERF_BREAKDOWN.json) · [相機取件次序](camera_test/ORDER_CHECK.json)\n')
    put('## 保存實機資料的重播\n')
    put('| 來源 | 感測 burst | RD .npy 逐 byte 相同 | 極性完整判定相同 | 解碼 JPEG 逐 byte 相同 |\n|---|---:|---:|---:|---:|')
    for k,g in r['archive'].items():put(f"| {k} | {g['sense']} | {g['identical_rd_arrays']} | {g['identical_polarity']} | {g['identical_jpeg']} |")
    put('\n原始與已存在的校正圖都重算；同時比較每窗分類、遮罩和同一 checker 的完整判定。BOOT02 的一張 JPEG 以同一已核對 w1 重跑原有限 MATLAB decoder；12/07 的 32 張以重新展開的 w1、原 encoder／native 身分重跑 rolling MATLAB。BOOT03 的兩筆來源沒有已發布 JPEG。場 (c) 的未配對第 49 筆保留在原始實機證據，不列為可重播的 RD。這些結果是保存實機 IQ 的離線重播。\n')
    put('## Pcap 與下次上板\n')
    x=r['snaplen'];put(f"將 12/07 原檔同一批 {x['frames']:,} 個 frame 以 snaplen 128 計，classic pcap 空間由 {x['original_bytes']:,} 降到 {x['header_only_bytes']:,} bytes（減少 {100*x['reduction_fraction']:.2f}%）。典型乙太網／IPv4／UDP header、port、原長、到達時序與短控制 payload 仍在；長封包被截斷後，無法重組完整上傳 waveform 或 RX IQ，也無法用 PCAP 再次獨立證明每份 raw 逐 byte 相符。Header 組的週期沒有顯示相稱的增益。建議第一次 V2.1 身分和效能驗收仍保存完整 pcap；日後一般展示是否接受較低證據強度由操作者決定。原 runbook 的 pcap 參數未改。[容量計算](SNAPLEN.json)\n")
    put('下次依 [V2.1 上板步驟](RUNBOOK.md) 先做新授權的兩張短場，再以新授權決定 30 張長場。保存系統 trace、完整 pcap 與 UART，照相同發布邊界計算 warm mean／p95。\n')
    return '\n'.join(buf).replace('；','。')
if __name__=='__main__':(D/'REPORT.md').write_text(render())
