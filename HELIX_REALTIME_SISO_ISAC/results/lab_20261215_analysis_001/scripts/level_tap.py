# Per-window RX level, direct-tap power (matched filter, IFFT argmax) and DMRS SNR for saved OTA SENSE bursts; first 12 SENSE bursts, first 16 windows each. Offline, read only. usage: level_tap.py RUN_DIR...
import sys,json,glob,os
sys.path.insert(0,'/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/lab_20261214_analysis_001/scripts')
from comm import *
k,_=rd.pilots()
def burst(b,maxw=64):
    j=json.load(open(b));rows=j['rows'] or []
    if not rows or not os.path.exists(j['container']['path']):return None
    raw=open(j['container']['path'],'rb').read();out=[]
    for r in rows[:maxw]:
        x=g(open(r['tx_waveform']['path'],'rb').read(),16384);y=g(raw[int(r['raw']['offset']):][:97440],1024)
        H=np.sum(x.conj()*y,1)/np.sum(abs(x)**2,1);p=abs(np.fft.ifft(H))**2;t=int(p.argmax())
        out.append((10*np.log10(np.mean(abs(y)**2)),10*np.log10(p[t]),t,met(x,y,k)))
    return np.array(out)
for run in sys.argv[1:]:
    bs=sorted(glob.glob(run+'/p3_run/Burst_*/Grid.index.json'),key=lambda p:int(p.split('Burst_')[1].split('/')[0]))
    acc=[];nb=0
    for b in bs:
        w=json.load(open(b.replace('Grid.index','WINDOWS')))
        if w['role']!='SENSE':continue
        a=burst(b,16)
        if a is None:continue
        nb+=1;acc.append(a)
        if 'tdm3' in run:print('  burst',b.split('Burst_')[1].split('/')[0],'win',len(a),'rx %.2f dB  tap %.2f dB bins %s  dmrsSNR %.1f'%(np.median(a[:,0]),np.median(a[:,1]),sorted(set(a[:,2].astype(int))),np.nanmedian(a[:,3])))
        if nb>=12:break
    A=np.concatenate(acc);print(run.split('/')[-1][-34:],'bursts',nb,'win',len(A),'rx median %.2f dB  tap median %.2f dB (p10 %.2f p90 %.2f) bin %s  dmrsSNR %.1f'%(np.median(A[:,0]),np.median(A[:,1]),*np.percentile(A[:,1],[10,90]),np.bincount(A[:,2].astype(int)).argmax(),np.nanmedian(A[:,3])))
