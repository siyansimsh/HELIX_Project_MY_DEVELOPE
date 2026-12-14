# Per-window hit statistics for saved OTA SENSE runs (read only)
from comm import *
import glob,os,pathlib,concurrent.futures as cf
T={}
def run(d):
    k,_=rd.pilots();out=[];xx=None
    for b in sorted(glob.glob(d+'/p3_run/Burst_*/Grid.index.json'),key=lambda p:int(p.split('Burst_')[1].split('/')[0])):
        j=json.load(open(b))
        rows=j['rows'] or []
        if not rows or not os.path.exists(j['container']['path']) or os.path.getsize(j['container']['path'])==0:continue
        if xx is None:xx=g(open(rows[0]['tx_waveform']['path'],'rb').read(),16384)
        raw=np.fromfile(j['container']['path'],'<i2').reshape(len(rows),-1,4)
        z=(raw[:,:,:2].reshape(len(rows),-1)+1j*raw[:,:,2:].reshape(len(rows),-1)).astype('c8')/1024
        Y=z.reshape(len(rows),14,1740)
        pw=10*np.log10((abs(Y)**2).mean(2)+1e-12)
        for i,r in enumerate(rows):
            h=Y[i,2,k]/xx[k,2];w=(k[1:-1]-k[:-2])/(k[2:]-k[:-2]);est=np.r_[h[1],(1-w)*h[:-2]+w*h[2:],h[-2]]
            n=np.mean(abs(h-est)**2/np.r_[2,1+(1-w)**2+w**2,2]);q=np.mean(abs(h)**2)/n-1
            out.append((int(b.split('Burst_')[1].split('/')[0]),i,int((r.get('stamp') or {}).get('tick',-1)),10*np.log10(max(q,1e-3)),pw[i]))
    return d,out
if __name__=='__main__':
    R0=R+'results/'
    ds=sys.argv[1:]
    with cf.ProcessPoolExecutor(6) as ex:
        res=list(ex.map(run,[R0+d for d in ds]))
    import pickle;pickle.dump(res,open('stats.pkl','wb'))
    for d,o in res:
        if not o:print(os.path.basename(d),'no IQ');continue
        snr=np.array([a[3] for a in o]);pw=np.array([a[4] for a in o]);w=np.array([a[1] for a in o]);med=np.median(pw)
        hit=(pw>med+1.5);bursts={a[0] for a in o}
        print(os.path.basename(d)[-24:],'bursts',len(bursts),'win',len(o),'pow med %.2f dB'%med,'snr med %.1f'%np.median(snr),
          'win any-sym hit %.2f%%'%(100*hit.any(1).mean()),'DMRS hit %.2f%%'%(100*hit[:,2].mean()),'snr<5 %.2f%%'%(100*(snr<5).mean()),
          'w1: n',(w==1).sum(),'hit',hit[w==1].any(1).sum(),'snr<5',(snr[w==1]<5).sum(),'| w0 hit',hit[w==0].any(1).sum(),'snr<5',(snr[w==0]<5).sum(),
          '| both w0w1 hit',sum(1 for b in bursts if all(any(a[0]==b and a[1]==i and (a[4]>med+1.5).any() for a in o) for i in (0,1))))
