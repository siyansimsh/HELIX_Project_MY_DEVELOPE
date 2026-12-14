# BOOT02 / QMC01 / A2 OTA per-window level + interference residual (read only)
from comm import *
import glob,os,pickle,concurrent.futures as cf
def run(a):
    d,step=a
    k,_=rd.pilots();out=[];xx=None
    for b in sorted(glob.glob(R+'results/'+d+'/p3_run/Burst_*/Grid.index.json'),key=lambda p:int(p.split('Burst_')[1].split('/')[0])):
        n=int(b.split('Burst_')[1].split('/')[0]);j=json.load(open(b));w=json.load(open(b.replace('Grid.index','WINDOWS')))
        rows=j['rows'] or [];role=w['role']
        if not rows or not os.path.exists(j['container']['path']):
            out.append((n,role,None,w['stamps'] or [],None,None));continue
        x=g(open(rows[0]['tx_waveform']['path'],'rb').read(),16384).T
        raw=np.fromfile(j['container']['path'],'<i2').reshape(len(rows),-1,4)
        Y=((raw[:,:,:2].reshape(len(rows),-1)+1j*raw[:,:,2:].reshape(len(rows),-1)).astype('c8')/1024).reshape(len(rows),14,1740)
        pw=10*np.log10((abs(Y)**2).mean(2)+1e-12)
        # robust per-window wideband level and SNR by neighbour-pilot difference on DMRS
        h=Y[:,2,k]/x[2,k];v=(k[1:-1]-k[:-2])/(k[2:]-k[:-2]);est=(1-v)*h[:,:-2]+v*h[:,2:];nse=np.mean(abs(h[:,1:-1]-est)**2/(1+(1-v)**2+v**2),1);snr=10*np.log10(np.maximum(np.mean(abs(h)**2,1)/nse-1,1e-3))
        # out-of-image band (k>1100) vs image band (k 541-795) excess: matched-filter residual
        H=(x.conj()[None]*Y).sum(1)/(abs(x)**2).sum(0)
        ok=abs(x)>.3
        inb=10*np.log10((abs(Y[:,:,560:790])**2).mean(2)/(abs(Y[:,:,1100:1360])**2).mean(2))
        out.append((n,role,[int((r.get('stamp') or {}).get('tick',-1)) for r in rows],w['stamps'] or [],pw.astype('f4'),np.c_[snr,inb].astype('f4')))
    return d,out
if __name__=='__main__':
    B='tdm3_ota_demo_p3_lab_20261214_P3PDUA_boot2_1797259094404322939'
    ds=[B]+['P3PDUA_20261214_QMC01_'+s for s in 'qmc1_w64 qmc1_w64_r2 qmc2_w64 fan_off_w64 fan_on_w64 fan_on_g1_w64 fan_off_w64_r2 fan_on_w64_r2'.split()]+['P3PDUA_A2_20261214_OTA01_'+s for s in('a2_off_w64','a2_walk_w64','a2_off_w64_r3')]
    with cf.ProcessPoolExecutor(6) as ex:res=list(ex.map(run,[(d,1) for d in ds]))
    pickle.dump(res,open('stats2.pkl','wb'))
    for d,o in res:
        P=np.concatenate([a[4] for a in o if a[4] is not None and a[1]=='SENSE']);S=np.concatenate([a[5][:,0] for a in o if a[4] is not None and a[1]=='SENSE'])
        I=np.concatenate([a[5][:,1:] for a in o if a[4] is not None and a[1]=='SENSE']);im=np.median(I)
        hit=(I>im+4);bm=np.array([np.median(a[4]) for a in o if a[4] is not None and a[1]=='SENSE'])
        print(d[-26:],'SENSE',len(bm),'win',len(P),'level med %.2f, burst p5/p50/p95 %s'%(np.median(P),np.percentile(bm,[0,5,50,95,100]).round(1)),'SNR med %.1f p5 %.1f'%(np.median(S),np.percentile(S,5)),'win hit(in-band excess) %.2f%%'%(100*hit.any(1).mean()),'DMRS sym hit %.2f%%'%(100*hit[:,2].mean()))
