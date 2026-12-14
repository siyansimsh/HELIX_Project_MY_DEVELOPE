import sys,json,numpy as np
R='/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/'
sys.path[:0]=[R+'results/demo_prep_001',R+'src',R[:-len('HELIX_REALTIME_SISO_ISAC/')]]
from polarity import channel_estimate,symbol_quality,rd
S=R+'results/tdm3_ota_demo_p3_lab_20261214_P3PDUA_boot1_1797250713199324403/'
def g(b,s):
    q=np.frombuffer(b,'<i2').reshape(-1,4);z=q[:,:2].ravel()+1j*q[:,2:].ravel();return z.reshape(1740,14,order='F')/s
def met(x,y,k,sym=2):
    h=y[k,sym]/x[k,sym];w=(k[1:-1]-k[:-2])/(k[2:]-k[:-2])
    est=np.r_[h[1],(1-w)*h[:-2]+w*h[2:],h[-2]]
    n=np.mean(abs(h-est)**2/np.r_[2,1+(1-w)**2+w**2,2]);r=np.mean(abs(h)**2)/n-1
    return 10*np.log10(r) if r>0 else float('nan')
if __name__=='__main__':
  np.set_printoptions(linewidth=200,precision=2,suppress=True)
  k,_=rd.pilots()
  for b in (1,2,3):
    d=json.load(open(S+f'p3_run/Burst_{b}/Grid.index.json'))
    raw=open(d['container']['path'],'rb').read()
    print('=== burst',b,'rows',len(d['rows']))
    for r in d['rows']:
        i=int(r['ordinal']);x=g(open(r['tx_waveform']['path'],'rb').read(),16384);y=g(raw[int(r['raw']['offset']):][:97440],1024)
        if b<3 and not(i<6 or i%12==0):continue
        snr=met(x,y,k);_,evm=symbol_quality(x,y,k)
        w=np.sum(abs(x)**2,1);H=np.sum(x.conj()*y,1)/w
        hp=np.zeros(1740,complex);hp[k]=y[k,2]/x[k,2]
        p=abs(np.fft.ifft(H))**2;t=p.argmax()
        hs=channel_estimate(k,y[k,2]/x[k,2])
        pw=10*np.log10(np.mean(abs(y)**2,0)+1e-12)
        coh=abs((x.conj()*y*np.conj(H)[:,None]).sum(0))/np.sqrt((abs(x*H[:,None])**2).sum(0)*(abs(y)**2).sum(0)+1e-30)
        st=r.get('stamp',{}).get('tick')
        print(f'w{i} tick {st} maxIQ {abs(y*1024).max():.0f} nz {np.mean(y!=0):.3f} dmrsSNR {snr:.2f} EVM {evm:.1f} tap {t} {10*np.log10(p[t]):.2f}dB peak/med {10*np.log10(p[t]/np.median(p)):.1f}')
        if b==3 or i<3: print('   pow/sym dB',pw);print('   coh/sym   ',coh)
