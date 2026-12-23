"""Validate read-only source references, clocks, data products and save exact file identities."""
from common import *
import collections
def read(f):return list(csv.DictReader((out/(f+'.tsv')).open(),delimiter='\t'))
def paths(s):return [t.split('  ',1) for t in (out/s).read_text().splitlines()]
for name in ['profile_inputs.sha256','clock_inputs.sha256']:
    for h,t in paths(name):
        if B/t==A/"SHA256SUMS.txt":
            identity(B/t,h);continue
        assert pins[B/t]==h
        archive(B/t)
refs=[]
def ref(kind,p,lines,fact):
    path=R/p;path=path.resolve()
    content=identity(path).decode().splitlines()
    for cut in lines.split(','):
        lo,hi=map(int,cut.split('-'))
        assert 1<=lo<=hi<=len(content)
    k=path.relative_to(B).as_posix()
    refs.append(dict(id=kind,path=k,lines=lines,sha256=used[k],evidence=fact))
ref('R1','../src/rtl/p3plus/stamp_from_trigger.sv','1-14','trigger_out 觸發時保留開窗邊緣的 previous_edge 並遞增 seq。')
ref('R2','../src/rtl/p3plus/telemetry.sv','15-19,31-34','RF 域以 window_open 記錄 stamp，FIFO 欄位為 seq_rf 與 stamp。')
ref('R3','../src/rtl/p3plus/SSB_TOP_v2_wrp.vhd','294-301','window_open 對應 SSB_syncOut。')
ref('R4','rx_tracking_a2_impl_001/overlay_sources/SSB_TOP_v2_wrp.vhd','277-290,399-409','A2 的 TX-valid 經同步，SSB_syncOut 接 window_open，syncIn 接 PSS 有效訊號。')
ref('R5','rx_tracking_a2_impl_001/overlay_sources/telemetry.sv','15-22,37-40','A2 使用相同開窗時間戳介面。')
ref('R6','../src/rtl/rx_tracking/a2_packet_sync.vhd','124-133,171-185,198-208','同步事件鎖存到有效資料，selected_open 選原候選或 tracked_open，發出 syncOut。')
ref('R7','../src/rtl/rx_tracking/a2_tracker.vhd','22-23,34-48,80-91','slot 123776、aperture 32。first candidate 鎖定相位，合格才在 aperture 發布，固定項無法單獨解釋跨 burst 變動。')
ref('T1','../src/rtl/rx_tracking/a2_tx_envelope.sv','1-12','TX-valid 電位經 xpm_cdc_single 進 RX，沒有輸出 TX 啟動時間。')
ref('T2','rx_tracking_a2_impl_001/route_001/tx_to_rx_cdc.rpt','20-26','tx_observer/envelope 由 clk_out1 跨至 clk_out2。')
ref('T3','../src/rtl/p3plus/p3_event_bridge.sv','2-13,55-79','TX bridge 的輸出包含完成計數與狀態，沒有 launch tick。')
ref('H1','../src/helix_isac/capture/p3/tdm_session.hpp','64-84','start_ns 取自 run_burst 前的 mono()，capture_end_ns 亦為主機時鐘。')
ref('H2','../src/helix_isac/capture/p3/drain.hpp','10-15','tx_start_ns 是 mono()，無法當成硬體有效首拍。')
ref('H3','../src/helix_isac/capture/p3/burst.hpp','45-55,65-79','保留 RX stamp.seq、tick、lost、tick_hz=245760000，配對為 ORDERED_CANDIDATE。')
ref('A1','delay_origin_offline_20261222_001/measure.py','53-86,88-110','001 的峰位、偶數窗原點、正號頻域對齊、共同靜態功率分母及四格定義。')
ref('A2','fullgrid_rd_20261207_001/analyze.py','48-65','001 既有 IQ 讀法及 full_profile，未改估計器。')
write('evidence.tsv',refs)
a=read('pairs');miss=read('exceptions')
assert [v for v in a if float(v['error'])>.05]==miss
for r in read('clock_summary'):
    if r['series'] in ['COMM','cable','OTA','adjacent']:
        assert sum(int(r['h'+str(j)]) for j in range(10))==int(r['n'])
assert len([t for t in miss if t['spacing_ticks']=='1'])==41
assert len(read('side_power'))==690
assert max(float(r['max_rel_error']) for r in read('map_check'))<1e-9
for r in read('asymmetry'):
    s=[t for t in read('side_power') if t['group']==r['scene'] and t['subset']==r['subset']]
    ratio=sum(float(t['pos'+r['offset']]) for t in s)/sum(float(t['neg'+r['offset']]) for t in s)
    assert abs(10*np.log10(ratio)-float(r['estimate']))<1e-9
for r in read('difference_peak'):
    a=[t for t in read('profiles') if t['subset']==r['subset']]
    peak=max(a,key=lambda t:float(t['walk_minus_off' if r['subtract']=='OFF' else 'walk_minus_r3']))
    assert abs(float(peak['bin'])-float(r['estimate']))<=1/256
seal('inputs.sha256')
print('PASS',len(miss),'flags, inputs, power and peak verification')

