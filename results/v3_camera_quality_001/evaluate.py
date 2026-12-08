from pathlib import Path
import json,hashlib,csv,math
import numpy as np
W=Path(__file__).resolve().parent
def read(f):return json.loads(Path(f).read_text())
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def distr(x):return dict(zip(('min','median','max'),map(float,np.percentile(x,[0,50,100]))))
T=read(W/'tests.json');observed=[];groups={};index=read(W/'captures.json')
ref={(x['session'],x['burst'],x['w']):x for x in index}
for name in read(W/'order.json')+read(W/'order_extra.json'):
 test=T[name];rs=test['rows'];d=W/name;j=read(d/'job.json');s=read(d/'out/backend_summary.json')
 assert not s['reference_payload_used_for_decoding'] and len(rs)==len(j['inputs'])==len(s['packets'])
 errors=crc_gaps=matches=wrong_pass=clipped=0
 for i,(x,raw,p) in enumerate(zip(rs,j['inputs'],s['packets'])):
    original=ref[x['session'],x['burst'],x['w']]
    assert p['packet_index']==i and p['attempt_id']==raw['attempt_id'] and p['raw_sha256']==raw['sha256']==sha(x['path']) and p['status']=='decoded'
    tb=p['decoded_tb'];assert sha(d/'out'/tb['path'])==tb['sha256']
    passed=p['crc_pass'] and p['nr_tb_crc_pass'] and not any(p['code_block_crc_errors'])
    eq=tb['sha256']==x['expected']; bad=not passed
    crc_gaps+=bad;matches+=eq;wrong_pass+=(passed and not eq);clipped+=x['clip_components']
    assert p['crc_pass']==passed and passed==eq and len(p['code_block_crc_errors'])==(6 if test['mod']=='M' else 3)
    observed.append(dict(test=name,session=x['session'],burst=x['burst'],window=x['w'],payload_rep=x['rep'],extra_loss_db=x['extra_loss_db'],observed_qpsk_rx_sha256=original['raw_sha'],observed_qpsk_tx_sha256=original['tx_sha'],tested_rx_sha256=raw['sha256'],nr_tb_crc_pass=int(p['nr_tb_crc_pass']),cb_crc_pass=sum(k==0 for k in p['code_block_crc_errors']),cb_count=len(p['code_block_crc_errors']),tb_sha_match=int(eq),expected_tb_sha256=x['expected'],decoded_tb_sha256=tb['sha256'],decoder_evm_percent=p['evm_rms_percent']))
 groups[name]=dict(n=len(rs),crc_failed=crc_gaps,bler=crc_gaps/len(rs),sha_exact=matches,undetected_corrupt=wrong_pass,decoder_errors=errors,requantizer_clipped_components=clipped,
                  decoder_evm_percent=distr([p['evm_rms_percent'] for p in s['packets']]),elapsed_s=float((d/'elapsed.txt').read_text()))
with (W/'outcomes.tsv').open('w') as f:
 w=csv.DictWriter(f,delimiter='\t',fieldnames=list(observed[0]));w.writeheader();w.writerows(observed)
bench={m:float(np.mean([groups[f'B{m}{i}']['elapsed_s']/32 for i in (1,2)])) for m in ('q','m')};delta=bench['m']-bench['q']
enc={}
for m in ('Q','M'):
 enc[m]={str(n):float(np.mean([float((W/f'enc_{m}_{n}_{rep}'/'elapsed.txt').read_text()) for rep in range(1,7)])) for n in (1,2,4)}
tim=read(W/'timing.json'); rows=[]
for mod in ('Q','M'):
 for n in (1,2,4):
  for pair in ([False,True] if n>1 else [False]):
   t={}
   for session,s in tim.items():
    cam=s['warm_jpeg_publication_interval_s']['mean'];comm=s['warm_COMM_submit_to_cycle_end_s']['mean'];handoff=s['warm_native_handoff_s']['mean']
    t[session]=cam+(n-1)*comm+(n*delta if mod=='M' else 0)-(n//2*handoff if pair else 0)
   rows.append(dict(mod=mod,tbs=n,distinct_per_pair=pair,jpeg_limit_bytes=n*(5235 if mod=='M' else 2544),model_seconds=t,additional_encoder_compute_if_fully_exposed_s=enc[mod][str(n)]-enc['Q']['1']))
hs=read(W/'hstats.json')
summary={'scope':'OFFLINE_HOST. 2026-12-07 BOOT04 QPSK conducted IQ; synthetic 16QAM, no new RF. Benchmark repetitions excluded from BLER denominators.','matlab':read(W/'phy.json'),'decoder_sha256':'7b717c8a8dc474398f18216d26f04e529a5fe3cb1d55cd7452d7c9278e014e30','profile_tx_sha256':'e61af91483f6f7fb68c735c7ef9066c0b17c111c6e249420096179ce75cf07a0','decoder_source_comparison':read(W/'decoder_equivalence.json'),'groups':groups,'windows':len(index),'distinct_recorded_bursts':len({(a['session'],a['burst']) for a in index}),'distinct_generated_16qam_tbs':128,'payload_numpy_seed':20261207,'channel_estimate':'Per original received window. Opposite OFDM-symbol parity training, nine neighboring active subcarriers, 3 repeated channel and symbol-CPE fits. Held symbols use one full-band phase each. Residual at original RE retained as an additive complex field.','stress_model':'R=10^(-extra_loss_db/20)*H*Xnew+E. Same residual, frozen receiver gain and timing. No new RF or synchronization attempts.','w1_crossfit_signal_to_residual_db':distr([a['crossfit_data_signal_to_residual_db'] for a in hs if a['w']==1]),'per_tb_benchmark_seconds':bench,'per_tb_extra_16QAM_seconds':delta,'matlab_encoder_batch_mean_seconds':enc,'timings':tim,'timing_model':'Mean successful JPEG publish interval + (N-1) * mean warm COMM handoff-start to cycle-end + N * matched additional 16QAM decoder time. Pair architecture scenario subtracts one full native handoff for each paired second TB at unchanged first-handoff cost; second payload transfer/replay implementation unmeasured. Encoder overlapped, extra CPU separately listed. No retransmission.','estimated_scenarios':rows,'sensing':read(W/'sensing.json'),'capture_list_sha256':sha(W/'captures.json'),'per_packet_tsv_sha256':sha(W/'outcomes.tsv')}
(W/'SUMMARY.json').write_text(json.dumps(summary,indent=2)+'\n')
for row in rows:print(row['mod'],row['tbs'],row['distinct_per_pair'],[round(v,3) for v in row['model_seconds'].values()])
print('matched baseline seconds per TB',bench,'delta',delta,'checks',len(observed))
