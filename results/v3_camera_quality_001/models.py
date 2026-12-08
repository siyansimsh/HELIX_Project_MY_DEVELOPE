import json, hashlib
from pathlib import Path
import numpy as np
import struct, zlib
W=Path(__file__).resolve().parent
ROOT=Path('/home/lab609/HELIX_Project_My_Develope')
C=json.loads((W/'captures.json').read_text())
qjob=json.loads((ROOT/'HELIX_REALTIME_SISO_ISAC/results/tdm3_phone_role_20261208_150124/decoder/jobs/SLOT_00/JOB.json').read_text())
profiles={'Q':(qjob['public_dir'],qjob['phy']),'M':(str(W/'profile16'),json.loads((W/'profile16/phy_contract.json').read_text()))}
def read_indices():
    # MATLAB v5 compressed numeric matrix. The first saved variable is ind.
    buf=(W/'indices.mat').read_bytes(); typ,n=struct.unpack_from('<II',buf,128)
    assert typ==15
    buf=zlib.decompress(buf[136:136+n]);pos=8
    for name in ('flags','dimensions','name','values'):
        tag=struct.unpack_from('<I',buf,pos)[0]
        if tag>>16:
            typ,n=tag&65535,tag>>16; payload=buf[pos+4:pos+4+n]; pos+=8
        else:
            typ,n=struct.unpack_from('<II',buf,pos);payload=buf[pos+8:pos+8+n];pos+=8+((n+7)//8)*8
        if name=='name': assert payload==b'ind'
    dtypes={2:'u1',5:'<i4',6:'<u4',7:'<f4',9:'<f8',12:'<i8',13:'<u8'}
    result=np.frombuffer(payload,dtype=dtypes[typ]).astype(int)-1
    assert len(result)==21867
    return result
idx=read_indices()
def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def unpack(p,scale):
    words=np.fromfile(p,'<i2').reshape(-1,4).astype(float)
    return ((words[:,:2]+1j*words[:,2:]).ravel()/scale).reshape((1740,14),order='F')
def pack(z,p):
    r=z.ravel(order='F').reshape(-1,2)
    a=np.rint(np.column_stack([r.real,r.imag])*1024)
    np.clip(a,-32768,32767).astype('<i2').tofile(p)
    return int(np.count_nonzero((a>32767)|(a< -32768)))
def model(x,y):
    h=np.zeros_like(x); kernel=np.ones(9)
    for parity in range(2):
        train=np.arange(parity,14,2); test=np.arange(1-parity,14,2)
        phase=np.ones(len(train),complex)
        energy=np.convolve(np.sum(abs(x[:,train])**2,axis=1),kernel,'same')
        for _ in range(3):
            cross=np.sum(np.conj(x[:,train])*y[:,train]*np.conj(phase),axis=1)
            H=np.convolve(cross,kernel,'same')/np.maximum(energy,1e-12)
            ph=np.sum(np.conj(H[:,None]*x[:,train])*y[:,train],axis=0)
            phase=ph/np.maximum(abs(ph),1e-12)
        ph=np.sum(np.conj(H[:,None]*x[:,test])*y[:,test],axis=0)
        h[:,test]=H[:,None]*(ph/np.maximum(abs(ph),1e-12))
    return h,y-h*x
tests={}; stats=[]; nre=0
def add(group,mod,raw,expected,c,rep,loss,clips=0):
    g=tests.setdefault(group,{'mod':mod,'rows':[]})
    g['rows'].append({'path':str(raw),'expected':expected,'session':c['session'],'burst':c['burst'],'w':c['w'],'rep':rep,'extra_loss_db':loss,'clip_components':clips})
synt=W/'synth';synt.mkdir()
for i,c in enumerate(C):
    w=c['w']; b=i//2
    assert C[2*b]['burst']==C[2*b+1]['burst'] and C[2*b]['session']==C[2*b+1]['session'] and i%2==w
    x=unpack(c['tx'],16384);y=unpack(c['raw'],1024);h,e=model(x,y)
    dd=(h*x).ravel(order='F')[idx];ee=e.ravel(order='F')[idx]
    stats.append({'session':c['session'],'burst':c['burst'],'w':w,'crossfit_data_signal_to_residual_db':float(10*np.log10(np.mean(abs(dd)**2)/np.mean(abs(ee)**2)))})
    add(f'Qraw_w{w}','Q',c['raw'],c['tb_sha'],c,0,0)
    if w==1:
        for loss in (12,15,18,21):
            tag=f'Q_w1_loss{loss:02d}';p=synt/f'{tag}_{b:02d}.bin'
            clips=pack(10**(-loss/20)*h*x+e,p);add(tag,'Q',p,c['tb_sha'],c,0,loss,clips)
    for rep in range(4):
        num=32*rep+b
        x16=unpack(W/'wave16'/f'Waveform_{num}.bin',16384)
        tbsha=sha(W/f'random_{num:03d}.tb')
        for loss in ([0,6,9,12,15,18] if rep==0 and w==1 else [0]):
            tag=f'M_w{w}_loss{loss:02d}';p=synt/f'{tag}_{num:03d}.bin'
            clips=pack(10**(-loss/20)*h*x16+e,p);add(tag,'M',p,tbsha,c,rep,loss,clips)
for tag,g in tests.items():
    folder=W/tag;folder.mkdir();out=folder/'out';out.mkdir();pd,phy=profiles[g['mod']]
    inputs=[{'index':i,'attempt_id':f'{tag}_{i:03d}','path':r['path'],'sha256':sha(r['path'])} for i,r in enumerate(g['rows'])]
    j={'contract':'HELIX_HOST_JOB_V1','operation':'decode','public_dir':pd,'phy':phy,'inputs':inputs,'output':str(out)}
    (folder/'job.json').write_text(json.dumps(j))
order=['Qraw_w0','Qraw_w1','M_w1_loss00','M_w0_loss00','M_w1_loss06','M_w1_loss09','M_w1_loss12','M_w1_loss15','M_w1_loss18','Q_w1_loss12','Q_w1_loss15','Q_w1_loss18','Q_w1_loss21']
(W/'order.json').write_text(json.dumps(order));(W/'tests.json').write_text(json.dumps(tests));(W/'hstats.json').write_text(json.dumps(stats));print([(g,len(tests[g]['rows'])) for g in order])
