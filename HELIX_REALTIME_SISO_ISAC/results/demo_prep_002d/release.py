"""Produce the release manifest and performance report from verified receipts."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from analyze import D, descriptor, checked, load, atomic_json

def figure(trials):
    plt.rcParams['font.family']='Noto Sans CJK JP'
    plt.rcParams['axes.unicode_minus']=False
    fig,ax=plt.subplots(figsize=(8.8,4.6),layout='constrained')
    labels={'v22':'V2.2','overlap':'V2.3 重疊','stagger':'V2.3 延後編碼','stagger-sync':'V2.3 只延後同步'}
    cols=['#465a6a','#007764','#a14a1e','#654a98']
    for x,(sched,col) in enumerate(zip(labels,cols)):
        runs=[t for t in trials if t['schedule']==sched]
        for j,t in enumerate(runs):
            y=[r['seconds'] for r in t['cycles']]
            dx=(j-(len(runs)-1)/2)*.18
            ax.scatter(x+dx+np.linspace(-.045,.045,len(y)),y,color=col,alpha=.6,s=13)
            ax.plot([x+dx-.064,x+dx+.064],[np.mean(y)]*2,color=col,lw=2.8)
    ax.axhline(2,color='#7b3737',ls='--',lw=1.25,label='2 s 目標')
    ax.legend(frameon=False)
    ax.set_xticks(range(4),list(labels.values()));ax.set_ylabel('相鄰 JPEG 發布間隔（秒）')
    ax.set_title('localhost 暖態發布週期，每場 30 張 JPEG、28 個間隔',loc='left')
    ax.grid(axis='y',alpha=.18);ax.spines[['right','top']].set_visible(False)
    fig.savefig(D/'warm_cycles.png',dpi=150);plt.close(fig)

def release():
    perf=load(D/'PERFORMANCE.json'); arch=load(D/'ARCHIVE.json');faults=load(D/'FAULTS.json')
    tests=load(checked(faults['limits']));failure=load(D/'CHARGE_FAILURE.json')
    assert failure['status']=='PASS' and tests['status']=='PASS' and arch['status']=='PASS'
    refs=arch['groups'];counts={k:sum(x[k] for x in refs.values()) for k in ('windows','arrays','jpeg','sense')}
    assert counts==dict(windows=1552,arrays=97,jpeg=65,sense=94) and len(refs)==7
    trials=perf['trials'];pool=perf['pooled'];figure(trials)
    builds=load(D/'native/BUILD_RECEIPT.json');checked(builds['binary'])
    rebuild=load(D/'BUILD_REPRO.json')
    assert rebuild['status']=='PASS' and rebuild['second_binary_sha256']==builds['binary']['sha256']
    selected=__import__('demo').parser().get_default('encoder_schedule')
    selected_perf=pool[selected]['s'];baseline=pool['v22']['s']
    method={'overlap':'encoder 與 SENSE 同時開始','stagger':'完成 SENSE native 後才啟動 encoder',
            'stagger-sync':'encoder 先算，批次 fsync 等 SENSE native 結束','v22':'V2.2 對照'}
    p=[D/n for n in ['demo.py','comm_group.py','reservations.hpp','native.patch','build.py','BASE_SOURCES.json']]
    p+=[D.parents[1]/'src/helix_isac/capture/p3/packed_grid.py',D.parent/'demo_prep_002c/workers.py',
        D.parent/'demo_prep_002c/proof.py',D.parent/'demo_prep_002c/exchange.py']
    review=dict(version='2.3',status='OFFLINE_VERIFIED',physical_v23='UNMEASURED',
                default_encoder_schedule=selected,native=builds['binary'],build=descriptor(D/'native/BUILD_RECEIPT.json'),
                source_files=[descriptor(f) for f in p],performance=descriptor(D/'PERFORMANCE.json'),
                clean_rebuild=descriptor(D/'BUILD_REPRO.json'),cycle_plot=descriptor(D/'warm_cycles.png'),
                localhost={k:v['s'] for k,v in pool.items()},physical_archive_counts=counts,
                physical_replay=descriptor(D/'ARCHIVE.json'),fault_regression=descriptor(D/'FAULTS.json'),
                reserve_io_failure=descriptor(D/'CHARGE_FAILURE.json'),limits=tests['operator'],physical_operations=0)
    atomic_json(D/'REVIEW.json',review)
    lines=[]
    out=lines.append
    out('# V2.3 Host 效能與完整性驗收')
    out(f"以 localhost 的 {len(trials)} 場、每場 30 張 JPEG 比較。選用 **{method[selected]}**。其暖態 {selected_perf['n']} 輪合併平均 **{selected_perf['mean']:.3f} s**、線性 p95 **{selected_perf['p95']:.3f} s**、最大 **{selected_perf['maximum']:.3f} s**、逾 2 s **{selected_perf['over_2s']} 輪**。相同條件的 V2.2 平均 {baseline['mean']:.3f} s，改善 {(1-selected_perf['mean']/baseline['mean'])*100:.1f}%。12/07 的 V2.2 實板值是 2.085／2.301 s；V2.3 的實板分布待當次授權驗證。[逐輪資料](PERFORMANCE.json) · [實板對照](../demo_onboard_20261207_v22/REPORT.md)")
    out('## 改動與發布邊界')
    out(f"兩次在不同目錄編譯，native 執行檔逐 byte 相同，SHA-256 為 `{builds['binary']['sha256']}`。[建置收據](native/BUILD_RECEIPT.json) · [獨立目錄再建置](BUILD_REPRO.json)")
    out('1. 每批最多預建 32 個獨占 Burst/raw/transport 目錄，共用一次 p3_run 目錄同步。空目錄代表容量；只有已同步的預留才可觸發。RF_RESERVATIONS.tsv 在新場用 O_EXCL 建立並同步父目錄；之後每筆追加同一 fd，寫完整行並 fsync。記錄 job 與 waveform SHA、run/config、序號、角色、份數、累積各項用量及原 deadline。單次消費沒有退款或續跑；USAGE.json 保留原子替換的儀表板讀值，終態再次持久化。原本的 mode、K1、問卷、單一授權、STOP、deadline、DONE32、時戳、有限 replay 和清理仍走原入口。[native 差異](native.patch) · [預留實作](reservations.hpp)')
    out('2. COMM 收齊的每份 raw 立即寫入 iq.bin，通過 drain、stamp、DONE32 與 SHA 才產生私有 CAPTURE.ready.json 交給 decoder。消費者沿用兩次來源驗證、MATLAB CRC/TB/JPEG SHA、COMMIT/ACK 和 proof 封存。raw、index、capture、proof、對應目錄與持久的 decoder 輸出共用一次 batch barrier，按 inode 去重並等待全部 fsync 完成；作業系統仍須分別同步各檔與目錄。成功後用硬連結原子建立 BURST.json、同步 burst 目錄，然後發布 event/LATEST。已命名的 ready 或 zip 在 event 出現前只供工作流程使用。成對 PARTIAL 缺 decoder proof，仍先持久化完整可用 IQ，再發布 HOLD。錯誤／結束時 native 保存未發布 COMM 的 raw 和可用索引，最後一個 burst 若 native 先退出，可能有一次額外同步。主機突然掉電時尚未發布的當代 evidence 可能不全，持久化的授權預留仍已消費。兩個 receipt 名稱共享 inode，應唯讀留存。[COMM 提交](comm_group.py) · [相容 reader](../../src/helix_isac/capture/p3/packed_grid.py)')
    out('3. 原 V2.2 控制器、binary 和儀表板入口可繼續使用。V2.3 在新入口保留 V2.2 的單場流程與組件，以三種 encoder 排程做比較。已顯示的事件與下一個工作仍經同一順序；任一模式都會等 encoder 釋放後才送 COMM。[控制器](demo.py) · [建置與來源](native/BUILD_RECEIPT.json) · [回退與實驗流程](RUNBOOK.md)')
    out('## 同條件 30 張場')
    out('固定同組 30 張、HTTP preview→單場授權後 ready→wait-taken、1×16 SENSE＋1×2 COMM、使用真實 MATLAB workers，OPENBLAS=1、OMP/MKL 未額外設定、自然 affinity 0–19、同一檔案系統。每場以相同封包模板對齊各 burst 第一個 raw，寫 58,881,624 B，作為完整 pcap 的寫入負載。shim 只用 loopback。每場 JPEG 30/30 CRC、30 RD、DONE32=540、零 drop、GRID_LIMIT。暖態從已發布第 2 張起，到第 30 張，取 28 個相鄰間隔；p95 採線性插值。[比較入口](compare_host.py) · [計算與身分查核](analyze.py)')
    out('| 場次（執行順序） | 排程 | 平均 s | p95 s | 最大 s | >2 s / 28 |\n|---|---|---:|---:|---:|---:|\n'+'\n'.join(f"| [{t['label']}]({t['label']}/session/TDM_RECEIPT.json) | {method[t['schedule']]} | {t['s']['mean']:.3f} | {t['s']['p95']:.3f} | {t['s']['maximum']:.3f} | {t['s']['over_2s']} |" for t in trials))
    out('![暖態各次發布間隔。水平短線是該場均值。](warm_cycles.png)')
    out('| 排程（合併各場） | SENSE 交接 ms | COMM 交接 ms | encoder.join ms | encoder fsync 與 SENSE 交接重疊 ms | native 預留／layout ms¹ | native fsync 次／輪 | native fsync 時間聯集 ms／輪 | COMM 群組 ms |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|\n'+'\n'.join('| '+method[k]+' | '+' | '.join(f"{v['stage_means_ms'][key]:.1f}" for key in ('sense_ms','comm_ms','encoder_join_ms','sync_during_sense_ms','reservations_and_layout_ms','native_fsyncs','native_sync_ms','comm_group_ms'))+' |' for k,v in pool.items()))
    out('¹ 取兩角色的 native job_verify_end 到 start；V2.2 在 start 之後才建目錄，因此另在逐輪資料列 after_reserve_to_wave_check_ms。COMM 群組與其他 spans 有巢狀／跨執行緒重疊，各欄不可相加。V2.2 此群組欄的 0 代表該版無此事件。完整延後組與重疊組先做 A/B/B/A，再跑只延後同步／重疊／只延後同步；共享主機自然負載仍會變動。第一場 conditions 的舊 harness 選擇值填 21，該場實際 TDM_RECEIPT 與控制器是 V2.2，場末另以新版 harness 重測 V2.2。')
    out('| 合併暖態樣本 | n | 平均 s | p95 s | 最大 s | >2 s |\n|---|---:|---:|---:|---:|---:|\n'+'\n'.join(
        f"| {method[k]} | {v['s']['n']} | {v['s']['mean']:.3f} | {v['s']['p95']:.3f} | {v['s']['maximum']:.3f} | {v['s']['over_2s']} |"
        for k,v in pool.items()))
    overlap=pool['overlap']['stage_means_ms']
    delayed=pool['stagger-sync']['stage_means_ms']
    initial=pool['v22']['stage_means_ms']
    out(f"採用的重疊排程每輪 native fsync 從 {initial['native_fsyncs']:.1f} 減至 {overlap['native_fsyncs']:.1f} 次；"
        f"COMM.native_handoff 從 {initial['comm_ms']:.1f} 降至 {overlap['comm_ms']:.1f} ms。"
        f"COMM 與 proof 的群組提交平均 {overlap['comm_group_ms']:.1f} ms，已計入整輪發布間隔。")
    out(f"只延後同步，encoder fsync 與 SENSE.native_handoff 的平均交集從 {overlap['sync_during_sense_ms']:.1f} 降到 {delayed['sync_during_sense_ms']:.1f} ms；"
        f"SENSE 交接縮短 {overlap['sense_ms']-delayed['sense_ms']:.0f} ms，整輪平均卻從 {pool['overlap']['s']['mean']:.3f} 增至 {pool['stagger-sync']['s']['mean']:.3f} s。"
        f"兩組 encoder.join 的平均都低於 0.1 ms。把同步移出感測交接只改善局部時間，所以下一場預設採用「{method[selected]}」。"
        "A/B 在同一部共用主機做交錯重複量測，每場有自己的負載、swap、檔案系統快取及寫回時機；所列差值限於這次工作負載。")
    out('## 實機存檔的逐 byte 重播')
    out('| 場次 | 感測 burst／窗 | RD 完整 .npy | JPEG |\n|---|---:|---:|---:|\n'+'\n'.join(f"| [{name}]({Path(r['equivalence']['path']).relative_to(D)}) | {r['sense']}／{r['windows']} | {r['arrays']} | {r['jpeg']} |" for name,r in refs.items()))
    out('七組共 94 個感測 burst、1,552 窗、97 份原始及選用的校正 RD 陣列、65 張實際接收 JPEG。比對 .npy 檔頭及內容、整張 JPEG bytes、CRC/TB SHA、RD 數值和每窗／每符號極性。舊有限 S4 使用自己的來源身分，其餘 COMM 使用封存的實板 raw 重新解碼，並經 V2.3 聯合發布。路徑、時鐘及新一代 proof 有各自的身分。第一次整合遇到舊版摘要只含 path/SHA、沒有 size 的格式；保留該次重播，正式收據核對原始 SHA 並在新目錄完成。[總核對](ARCHIVE.json) · [獨立極性檢查](POLARITY_REPLAY.json) · [重播來源程式](replay_saved.py)')
    out('## 負例與下次上板')
    out('逐筆將預留 fsync 返回時間與 shim DRAIN_READY 的單調時鐘相比，核對 60 筆 job／份數／上傳 SHA、每場 30 個 decoder proof。單獨注入預留檔 fsync EIO，保守記帳 16、drain=0、上傳=0。SENSE 及 COMM 各注入開窗多於 IQ，均在原 burst 以 BURST_EXTRA_WINDOW_OR_LOSS 停止；成對 PARTIAL 依原規則持續。COMM 群組寫回失敗時不發布該 COMM，後續上傳為零。原七項授權逐項拒絕、角色／grid／秒數上限、STOP_REQUEST、native SIGINT、錯誤 TX SHA、proof 篡改均分別核對。此處為 shim 與檔案系統故障注入，未做實體斷電測試。[故障驗證](FAULTS.json) · [預留失敗](CHARGE_FAILURE.json) · [原授權與上限測試](fault_cases/limits/VERIFIED.json)')
    out('下次沿用同一開機的 K1、boot_gate PASS 與完整 pcap。先另授權 2 張，再另授權 30 張；逐筆查用量、raw/index/proof、發布週期及長尾。實測 0 輪逾 2 s 才構成該場的逐輪達標。原 V2.2 使用獨立目錄、入口與授權。[上板步驟](RUNBOOK.md) · [版本與 SHA](REVIEW.json)')
    (D/'REPORT.md').write_text('\n\n'.join(lines)+'\n')

if __name__=='__main__':
    release()
