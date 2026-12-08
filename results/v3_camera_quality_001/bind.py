from pathlib import Path
import csv, json, hashlib
import numpy as np
R=Path('/home/lab609/HELIX_Project_My_Develope'); P=R/'HELIX_REALTIME_SISO_ISAC'; W=Path(__file__).resolve().parent
def h(b):return hashlib.sha256(b).hexdigest()
def pin(p):
    path=Path(p['path']); b=path.read_bytes();assert h(b)==p['sha256'] and len(b)==int(p['size_bytes']);return path
def put(name,data):(W/name).write_text(json.dumps(data,indent=2)+'\n')
rows=[r for r in csv.DictReader((P/'results/fullgrid_rd_20261207_001/products/INPUTS.tsv').open(),delimiter='\t') if r['role']=='COMM']
assert len(rows)==64
obs=[]
for k,r in enumerate(rows):
    idx=P/r['index_path'];br=P/r['receipt_path'];assert h(idx.read_bytes())==r['index_sha'] and h(br.read_bytes())==r['receipt_sha']
    js=json.loads(idx.read_bytes());b=json.loads(br.read_bytes());assert b['run_id']==r['run_id'] and b['role']=='COMM'
    j=json.loads(pin(b['job']).read_bytes());e=json.loads(pin(j['encoded']).read_bytes());f=json.loads(pin(e['job']['frame']['receipt']).read_bytes())
    session=P/'results'/r['session']
    ledger=list(csv.DictReader((session/'RF_RESERVATIONS.tsv').open(),delimiter='\t'))
    match=[row for row in ledger if row['run_id']==b['run_id'] and int(row['burst'])==int(r['burst'])]
    assert len(match)==1 and b['mode']=='PHYSICAL_CONDUCTED'
    order=match[0]; assert order['role']==j['role']==b['role']=='COMM'
    assert order['wave_sha256']==r['tx_sha'] and order['job_sha256']==b['job']['sha256']
    assert order['config_sha256']==j['config_sha256']==b['config_sha256']==h((session/'P3_SESSION_CONFIG.json').read_bytes())
    assert pin(b['grid_index'])==idx and e['job']['waveforms'][int(j['chunk'])]==j['waveform']
    assert b['status']=='COMPLETE' and int(b['replay_copies'])==int(order['copies'])==int(b['drain_received'])==2
    assert int(b['done32_after'])-int(b['done32_before'])==2 and int(b['lost_before'])==int(b['lost_after'])==0
    assert (int(js['rows'][1]['stamp']['seq'])-int(js['rows'][0]['stamp']['seq']))%(2**32)==1
    assert int(js['rows'][1]['stamp']['tick'])-int(js['rows'][0]['stamp']['tick'])==123776
    qtb=pin(f['transport_blocks'][int(j['chunk'])]);tx=pin(j['waveform']);assert tx==P/r['tx_path'] and j['waveform']['sha256']==r['tx_sha']
    win=js['rows'][int(r['w'])];assert win['tx_waveform']['sha256']==r['tx_sha'] and win['raw']['sha256']==r['raw_sha'] and int(win['raw']['offset'])==int(r['offset'])
    assert int(win['stamp']['seq'])==int(r['seq']) and int(win['stamp']['tick'])==int(r['tick']) and int(win['stamp']['lost'])==0
    assert int(win['ordinal'])==int(r['w']) and win['capture']['complete']=='true'
    blob=pin(js['container']).read_bytes();lo=int(r['offset']); piece=blob[lo:lo+int(r['length'])];assert h(piece)==r['raw_sha'] and len(piece)==97440
    raw=W/f'QPSK_rx_{k:02d}.bin';raw.write_bytes(piece)
    obs.append(dict(session=r['session'],burst=int(r['burst']),w=int(r['w']),raw=str(raw),tx=str(tx),raw_sha=r['raw_sha'],tx_sha=r['tx_sha'],tb=str(qtb),tb_sha=h(qtb.read_bytes()),seq=int(r['seq']),tick=int(r['tick']),receipt_sha=r['receipt_sha'],job_sha=b['job']['sha256'],index_sha=r['index_sha'],offset=lo,pairing=win['pairing']))
assert sum(x['w']==1 for x in obs)==32
put('captures.json',obs)
for name in ('profile16','wave16','prefs'): (W/name).mkdir(exist_ok=True)
gold=R/'matlab/TX_data/16QAM/N_RE_145_RATE_490'
put('resolve.json',dict(contract='HELIX_HOST_JOB_V1',operation='resolve',template_mat=str(gold/'slotFR2_CH1.mat'),public_source_mat=str(gold/'slotFR2_CH1.mat'),golden_grid_text=str(gold/'slotFR2_CH1_7.2x_TX1.txt'),modulation='16QAM',n_re=145,scs=30,rate=490,tx_split='SPLIT7_2x',rx_split='SPLIT7_2x',output=str(W/'profile16')))
rng=np.random.default_rng(20261207); inputs=[]
for k in range(128):
    f=W/f'random_{k:03d}.tb'; f.write_bytes(rng.integers(0,256,5379,dtype=np.uint8).tobytes()); inputs.append(dict(path=str(f)))
put('prepare16.json',dict(contract='HELIX_HOST_JOB_V1',operation='prepare',profile_dir=str(W/'profile16'),output=str(W/'wave16'),inputs=inputs))
print('Bound',len(rows),'COMM windows, distinct waveforms',len(set(v['tx_sha'] for v in obs)), 'to native indices and TB SHA-256')
