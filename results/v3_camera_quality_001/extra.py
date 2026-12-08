from pathlib import Path
W=Path(__file__).resolve().parent
exec((W/'models.py').read_text().split('tests={}; stats=[];',1)[0])
tests=json.loads((W/'tests.json').read_text()); tags=[]
for name,mod,loss in [('M_w1_extra03','M',3),('M_w1_extra045','M',4.5),('Q_w1_extra06','Q',6),('Q_w1_extra09','Q',9),('Bq1','Q',0),('Bm1','M',0),('Bq2','Q',0),('Bm2','M',0)]:
    pd,phy=profiles[mod];rows=[];ins=[]
    d=W/name;d.mkdir();o=d/'out';o.mkdir()
    for b,c in enumerate(C[1::2]):
        x=unpack(c['tx'],16384);y=unpack(c['raw'],1024);h,e=model(x,y);num=b
        if mod=='M': x=unpack(W/'wave16'/f'Waveform_{num}.bin',16384);expected=sha(W/f'random_{num:03d}.tb')
        else: expected=c['tb_sha']
        if loss==0: raw=Path(c['raw']) if mod=='Q' else W/'synth'/f'M_w1_loss00_{b:03d}.bin';clips=0
        else: raw=W/'synth'/f'{name}_{b:03d}.bin';clips=pack(10**(-loss/20)*h*x+e,raw)
        ins.append({'index':b,'attempt_id':f'{name}_{b:03d}','path':str(raw),'sha256':sha(raw)})
        rows.append({'path':str(raw),'expected':expected,'session':c['session'],'burst':c['burst'],'w':1,'rep':0,'extra_loss_db':loss,'clip_components':clips})
    j={'contract':'HELIX_HOST_JOB_V1','operation':'decode','public_dir':pd,'phy':phy,'inputs':ins,'output':str(o)}
    (d/'job.json').write_text(json.dumps(j));tests[name]={'mod':mod,'rows':rows};tags.append(name)
(W/'tests.json').write_text(json.dumps(tests));(W/'order_extra.json').write_text(json.dumps(tags))
bench=[]
for rep in range(7):
 for N in (1,2,4):
  for mod in ('Q','M'):
   name=f'enc_{mod}_{N}_{rep}';d=W/name;d.mkdir()
   pd=profiles['Q'][0] if mod=='Q' else profiles['M'][0]
   if mod=='Q': pd=str(ROOT/'HELIX_REALTIME_SISO_ISAC/results/camera_encode_001/plan/profile')
   ins=[dict(path=(C[2*(rep*4+i)]['tb'] if mod=='Q' else str(W/f'random_{(rep*4+i):03d}.tb'))) for i in range(N)]
   (d/'job.json').write_text(json.dumps(dict(contract='HELIX_HOST_JOB_V1',operation='prepare',output=str(d),profile_dir=pd,inputs=ins)))
   bench.append(dict(name=name,mod=mod,N=N,rep=rep))
(W/'enctests.json').write_text(json.dumps(bench))
