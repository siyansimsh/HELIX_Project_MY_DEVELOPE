"""Build the scoped review from independent trial witnesses; include every tuning run."""
from pathlib import Path
import json
import statistics
from analyze import D, run, pin
import numpy as np

labels=['baseline23','baseline3','encoder_batch','grouped3','bracket23','anchor3','sync_retire3','release3','parallel3']
def make(final='parallel3'):
    trials={label:run(D/label) for label in labels}
    (D/'METRICS.json').write_text(json.dumps(trials,indent=2)+'\n')
    for label in labels:
        raw=(D/label/'load.txt').read_text().splitlines()
        (D/label/'uptime_top.txt').write_text('\n'.join(line.rstrip() for line in raw).rstrip()+'\n')
    baseline=trials['baseline23']
    candidate=trials[final]
    def periods(r):return [c['elapsed_s'] for c in r['cycles']]
    controls=periods(baseline)+periods(trials['bracket23'])
    before=trials['baseline3']['warm']['mean']
    assert all(x['scopes']['fixtures']==baseline['scopes']['fixtures'] and
               x['scopes']['shim']==baseline['scopes']['shim'] and x['scopes']['openblas']=='1' and
               x['scopes']['affinity']==baseline['scopes']['affinity'] and x['verified']['crc_sha_frames']==30
               for x in trials.values())
    failures=json.loads((D/'FAILURE_TEST.json').read_bytes())
    proof=json.loads((D/final/'EVIDENCE.json').read_bytes())
    assert failures['status']==proof['status']=='PASS'
    def product_hashes(label):
        root=D/label/'session'
        events=[json.loads(p.read_bytes()) for p in sorted((root/'events').glob('*.json'))]
        jpeg=[e['frame']['sha256'] for e in events if e.get('delivery')=='FRAME_COMPLETE']
        arrays=[json.loads(Path(e['rd']['path']).read_bytes())['original']['array']['sha256'] for e in events if e['role']=='SENSE']
        return jpeg,arrays[:30]
    assert product_hashes(final)==product_hashes('baseline23')
    diff={k:100*(candidate['warm'][k]/baseline['warm'][k]-1) for k in ('mean','p95')}
    pooled={'mean':statistics.mean(controls),'p95':float(np.percentile(controls,95)),'n':len(controls)}
    review=dict(status='PASS' if diff['mean']<=10 else 'ABOVE_TARGET',scope='LOCALHOST_SHIM_ACTUAL_MATLAB',
        final=final,hardware_accessed=False,criteria='warm adjacent JPEG mean <= 1.10 x first V2.3 control',
        baseline_pooled=pooled,delta_percent_vs_first=diff,
        delta_percent_vs_pooled={k:100*(candidate['warm'][k]/pooled[k]-1) for k in ('mean','p95')},
        speedup_percent_vs_v3=100*(1-candidate['warm']['mean']/before),metrics=pin(D/'METRICS.json'),
        trials={k:dict(warm=r['warm'],system=r['system'],terminal=r['terminal'],load_raw=pin(D/k/'load.txt'),uptime_top=pin(D/k/'uptime_top.txt')) for k,r in trials.items()},
        evidence=proof,product_sha_matches_v23={'jpeg':30,'rd_arrays':30},failures=failures,shim=baseline['scopes']['shim'],native=candidate['scopes']['native'])
    (D/'REVIEW.json').write_text(json.dumps(review,indent=2)+'\n')
    kw=dict(保留搬移='retention.retire',磁碟容量盤點='storage.census',時戳清冊檔案同步='census.file_sync',
            預留與目錄建立='reservations.and_layout',SENSE提交到RD發布='sense.submit_to_rd_event',
            SENSE原生交接='SENSE.native_handoff',encoder完整交接='encoder.overlapped_handoff',
            encoder準備='encoder.slot_prepare_admit',等encoder完成='encoder.join',COMM原生交接='COMM.native_handoff',
            decoder準備='decoder.slot_prepare_publish',decoder等待與驗證='decoder.wait_validate_ack',
            COMM證據群組提交='comm.verify_group_commit',Python同步聯集='python.sync',native同步聯集='native.sync')
    stages='\n'.join(f"| {name} | "+' | '.join(f"{trials[k]['stages'][phase]['ms_per_cycle']:.0f}" if phase in trials[k]['stages'] else '—' for k in ('baseline23','baseline3',final))+' |' for name,phase in kw.items())
    runs='\n'.join(f"| [{k}]({k}/VERIFIED.json) | {r['warm']['mean']:.3f} | {r['warm']['p95']:.3f} | {r['warm']['max']:.3f} | {r['warm']['over2']} | {r['system']['busy_pct']:.1f}% | {r['system']['iowait_pct']:.1f}% |" for k,r in trials.items())
    report=f"""# V3 與 V2.3 的相鄰 JPEG 發布效能

同主機、同一 localhost shim，每場 30 張，SENSE N=16、COMM N=2。原 V3 暖態平均 **{before:.3f} s**，修正後 **{candidate['warm']['mean']:.3f} s**，與首場 V2.3 的差距 **{diff['mean']:+.1f}%**。p95 為 {candidate['warm']['p95']:.3f} s，與首場相差 {diff['p95']:+.1f}%。兩場 V2.3 合併 56 個間隔，平均 {pooled['mean']:.3f} s。實機 1.823 s 是 12/07 BOOT04 的外部對照。V3 的實板更新率待量測。[判定與 SHA](REVIEW.json) · [逐輪數據](METRICS.json)

## 計時邊界與主機條件

每場依相同順序將 30 個 `mixed30_final/fixtures/*.jpg` 送進 HTTP 相機入口，等待 encoder 取走，使用實際 MATLAB 與相同 native shim。前兩個 JPEG 只暖機，從第 2 張發布至第 30 張得 28 段，p95 用線性插值。V3 的第 30 個完整 JPEG 發布後由測試程式要求 Ctrl-C。V2.3 正常用完 540-grid 上限。固定 OPENBLAS=1、自然 CPU affinity、同一檔案系統，關閉額外壓力產生器與 pcap 鏡像。開始前確認無其他 HELIX 驗收程序，所有計時場依序執行。共享主機上的桌面與既有服務持續運作。每場的 `load.txt` 有 uptime 與 top，`session/SYSTEM.jsonl` 有 1 Hz CPU／磁碟觀察。[比較入口](bench.py) · [V2.3 主機快照](baseline23/uptime_top.txt) · [修正後主機快照]({final}/uptime_top.txt)

| 執行順序／場次 | 平均 s | p95 s | 最大 s | >2 s / 28 | CPU busy | I/O wait |
|---|---:|---:|---:|---:|---:|---:|
{runs}

baseline23 與 bracket23 是相同的 V2.3。baseline3 使用原 V3。encoder_batch 合併 encoder 同步並加速目錄計費。grouped3 再合併 RD 同步，並讓上一筆留存與新一筆擷取重疊。anchor3 再加入已同步的 encoder 父目錄。sync_retire3 是相同來源將淘汰改為同步的對照。release3 於開場先同步 maps 和 retired 的目錄入口，並於發布前把 maps 父目錄納入同步。parallel3 將 V3 單批的同步工作執行緒上限從 8 增為 32，讓同一代的 fd 能同時向檔案系統提交 fsync。所有成功返回後才交出工作。5.547 s／8.003 s 來自較早的長場，當時有其他驗收、K=3 且有缺 IQ 和相機中斷注入。該報告已排除中斷區間後才得出 5.547 s。舊長場 636 筆 SYSTEM 的平均 load1 為 13.68、CPU busy 28.0%、磁碟寫入等待 16.77 ms。新基線 V3 分別為 10.39、21.9%、14.46 ms。移除並行驗收後，原 V3 仍明顯較慢。跨場資料不足以獨立估出 host 負載的秒數。[原場收據](../demo_prep_003/REVIEW.json)

## 每輪時間拆解

單位 ms／暖態 JPEG 間隔。每列取其單調時間區間聯集後除以 28。encoder 與 SENSE、留存與下一筆擷取重疊。各列亦包含巢狀計時。保留搬移實際執行雜湊、保存 journal、移除已過 K 的舊檔。RD 批次的 fsync 計在 ipc.group_commit。SENSE 提交到 RD 發布包括這道屏障。完整逐輪值及 fsync 呼叫總和與聯集均留存。[計算方式](analyze.py)

| 區段 | V2.3 | 原 V3 | 修正 V3 |
|---|---:|---:|---:|
{stages}

原 V3 每張建立獨立 generation，範例單輪在 prepare／collect 各出現 22／16 次未合併的 Python fsync。每次重新建立 PayloadWriter 也逐層同步已經落盤的 session 祖先目錄，包括 `results/`。占用磁碟期間，SENSE 產物與 event 的同步也變慢。時戳清冊本身有成本，decoder 等待約 0.2 s，各版接近。本次 600 秒授權在測量區間均未進入最後 60 秒，native 的續期檢查在該區間只比較時鐘，無 grant 檔 I/O。[原始與修正主機 spans](METRICS.json) · [續期判斷](../demo_prep_003/lease.inc)

## 保存與驗證

encoder 的資料、設定、DONE、ACK、release 和目錄分組同步。所有持久化完成後才可提交 COMM。建立 encoder 時先落盤完整祖先路徑，每個新 generation 再確認父目錄 dev/inode，落盤新目錄及父目錄。RD 陣列和 metadata 在 event 發布前完成群組同步。磁碟計費仍逐次走訪檔案、去除相同 inode，並納入外部證據增量。留存先將摘要落盤，再移除失效 payload。前一筆退休作業在下一次發布／重用 decoder cache 前完成，收場也等待結束。工作失敗後保留證據。[V3 主控](../demo_prep_003/demo.py) · [留存](../demo_prep_003/storage.py)

修正場保存 30 JPEG 的 CRC 與來源 SHA、30 RD、540 筆 raw SHA／seq／tick 與 shim 獨立 witness、30 代 encoder release，另查核 220 個已淘汰 payload 的 SHA 與舊 proof 內的收據。30 個 RD 陣列及 30 張 JPEG 的 SHA 都與本次 V2.3 對照相同。原生主機 binary 維持 `103d0ded…`。故意使 encoder 的 RING_RELEASE 同步失敗，COMM 預留筆數為零。使退休摘要同步失敗，舊 IQ 仍在且 SHA 相符。全部收尾均關閉 RX。早期測試的 fsync 替身殘留到下一案例，該輪保存在 fault_retired，最終兩例採各案例恢復原 fsync 後的收據。[資料身分查核]({final}/EVIDENCE.json) · [同步失敗實驗](FAILURE_TEST.json)
"""
    (D/'REPORT.md').write_text(report)
if __name__=='__main__':make()
