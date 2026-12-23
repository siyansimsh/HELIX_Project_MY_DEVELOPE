from pathlib import Path as P
import json,csv,hashlib,numpy as np
assert P.cwd().name=='joint_grid_feasibility_20261223_001'
def rows(p):return list(csv.DictReader(open(p),delimiter='\t'))
def sha(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
pins={}
def check(p,h=None):
 p=P(p);digest=sha(p)
 if h:assert digest==h,p
 pins[p]=digest
 return p
def pin(d):return check(d['path'],d['sha256'])
def read(p):return json.loads(check(p).read_bytes())
q=read('../../../results/isac_p3_frame101_20261112_010/ONE_CHUNK_PACKAGE.json')
tb=q['expected_tb']['sha256'];wave=q['measured_waveform']['sha256']
pin(q['expected_tb']);pin(q['jpeg'])
assert sha('../p3_replay_test_003/inputs/frame101_Waveform_0.bin')==wave
for native in ['../ota_demo_001/native_a2','../a2_host_001/ota']:
 b=read(P(native)/'BUILD_RECEIPT.json')
 for item in b['effective_sources']+[b['binary']]:pin(item)
 print(native,len(b['effective_sources']),b['binary']['sha256'])
check('../../firmware/p3pd/drain.c',read('../../firmware/p3pd/BOOT_MANIFEST.json')['hashes']['drain.c'])
a=rows('crc.tsv');assert len(a)==len({(r['scene'],r['burst'],r['w']) for r in a})==15343
assert all(int(r['crc_pass'])==int(r['match'])==(r['decoded_sha256']==tb)==(not any(int(r[x]) for x in ['tb','cb0','cb1','cb2'])) for r in a)
bursts=rows('bursts.tsv')
with open('by_window.tsv','w') as f:
 t=csv.writer(f,delimiter='\t',lineterminator='\n');t.writerow(['scene','ordinal','seen','pass','failed','percent','RD_seen','RD_pass','RD_percent'])
 for s in ('OFF','WALK'):
  run=P('..')/('P3PDUA_A2_20261214_OTA01_a2_'+s.lower()+'_w64')
  cfg=read(run/'TDM_CONFIG.json')
  assert pin(cfg['build']).resolve()==P('../a2_host_001/ota/BUILD_RECEIPT.json').resolve()
  assert cfg['image']=='P3PDUA_A2' and cfg['waveform']['sha256']==wave
  rf=rows(check(run/'RF_RESERVATIONS.tsv'))
  bs=[b for b in bursts if b['scene']==s]
  assert {r['burst'] for r in rf if r['role']=='SENSE'}=={b['burst'] for b in bs} and len(bs)==120
  for b in bs:
   i=b['burst'];r=next(u for u in rf if u['burst']==i)
   assert r['run_id']==cfg['run_id'] and int(r['copies'])==64 and r['wave_sha256']==wave
   check(run/f'JOB_{i}.json',r['job_sha256'])
  print(s,'no RD',[(b['burst'],b['unopened']) for b in bs if b['rd']=='0'])
  print('upload ms',np.percentile([float(b['upload_ms']) for b in bs],[50,95,100]))
  for w in range(64):
   m=[r for r in a if r['scene']==s and int(r['w'])==w];n=len(m);ok=sum(int(r['crc_pass']) for r in m)
   z=[r for r in m if int(r['rd'])];k=sum(int(r['crc_pass']) for r in z)
   t.writerow([s,w,n,ok,n-ok,100*ok/n,len(z),k,100*k/len(z)])
with open('BINDINGS.sha256','w') as f:
 for p,h in pins.items():print(h,'',p,file=f)
for r in rows('crc_summary.tsv'):
 m=[u for u in a if u['scene']==r['scene'] and (r['subset']=='all' or int(u['rd']))]
 assert [len(m),sum(int(u['crc_pass']) for u in m)]==[int(r['windows']),int(r['pass'])]
print('all matched',sum(int(r['match']) for r in a),len(a))

