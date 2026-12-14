# Weak-interference search: subtract the burst's own mean window, look for in-band excess residual (read only)
from comm import *
import glob,os,concurrent.futures as cf,pickle
def run(d):
    out=[]
    for b in sorted(glob.glob(R+'results/'+d+'/p3_run/Burst_*/Grid.index.json'),key=lambda p:int(p.split('Burst_')[1].split('/')[0])):
        j=json.load(open(b));rows=j['rows'] or [];w=json.load(open(b.replace('Grid.index','WINDOWS')))
        if w['role']!='SENSE' or len(rows)<16 or not os.path.exists(j['container']['path']):continue
        raw=np.fromfile(j['container']['path'],'<i2').reshape(len(rows),-1,4)
        Y=((raw[:,:,:2].reshape(len(rows),-1)+1j*raw[:,:,2:].reshape(len(rows),-1)).astype('c8')/1024).reshape(len(rows),14,1740)
        T=np.median(Y.real,0)+1j*np.median(Y.imag,0)
        c=(Y*T.conj()).sum((1,2),keepdims=True)/(abs(T)**2).sum();E=Y-c*T
        p=abs(E)**2;ni=np.median(p[:,:,541:796].mean(2));no=np.median(p[:,:,1100:1360].mean(2))
        A=p[:,:,541:796].mean(2)/ni;O=p[:,:,1100:1360].mean(2)/no
        tick=[int((r.get('stamp') or {}).get('tick',-1)) for r in rows]
        out.append((int(b.split('Burst_')[1].split('/')[0]),tick,10*np.log10(A).astype('f4'),10*np.log10(O).astype('f4'),10*np.log10(ni),10*np.log10((abs(T)**2).mean())))
    return d,out
if __name__=='__main__':
    B='tdm3_ota_demo_p3_lab_20261214_P3PDUA_boot2_1797259094404322939'
    ds=[B]+['P3PDUA_20261214_QMC01_'+s for s in 'qmc1_w64 qmc1_w64_r2 qmc2_w64 fan_off_w64 fan_on_w64 fan_on_g1_w64 fan_off_w64_r2 fan_on_w64_r2'.split()]+['P3PDUA_A2_20261214_OTA01_'+s for s in('a2_off_w64','a2_walk_w64','a2_off_w64_r3')]
    with cf.ProcessPoolExecutor(5) as ex:res=list(ex.map(run,ds))
    pickle.dump(res,open('weak.pkl','wb'))
    for d,o in res:
        A=np.concatenate([a[2] for a in o]);O=np.concatenate([a[3] for a in o]);D=A-O
        print(d[-24:],'win',len(A),'noise %.1f sig %.1f'%(np.median([a[4] for a in o]),np.median([a[5] for a in o])),'in-band excess dB: p99 %.1f p99.9 %.1f max %.1f'%tuple(np.percentile(D,[99,99.9,100])),'win any sym >3/6/10/15dB %',[round(100*(D>x).any(1).mean(),2) for x in(3,6,10,15)],'median excess of >10dB syms %.1f'%(np.median(A[D>10]) if (D>10).any() else float('nan')))
