import pickle,numpy as np,collections
np.set_printoptions(linewidth=200,precision=3,suppress=True)
ev=pickle.load(open('fspec.pkl','rb'));fr=(np.arange(1740)-870)*.03
W=collections.defaultdict(list)
for t,b,i,s,dp,e,N,c in ev:
    if (abs(e)**2).mean()/N.mean()>50:W[t,b,i].append((s,e.astype('c16'),N))
def cl(v):
    p=np.maximum((abs(np.array([a[1] for a in v]))**2).mean(0)-v[0][2],0);c=np.cumsum(p)/p.sum();m=np.searchsorted(c,.5);q=np.searchsorted(c,.95)
    return 'A' if 690<m<725 and q<900 else 'B' if 640<m<690 else 'C'
CL={k:cl(v) for k,v in W.items()}
M=3480;fs=104.4;n=np.arange(M);t=n/fs   # us, 2x oversampled
def td(E,lo,hi):
    Z=np.zeros(M,complex);k=np.arange(lo,hi);Z[(k-870)%M]=E[k];return np.fft.ifft(Z)*M
bk=np.array([1,-1,1,1,-1,1,1,1,-1,-1,-1.])
tpl=np.where(t<1,bk[np.minimum((t*11).astype(int),10)],0);FT=np.conj(np.fft.fft(tpl))
def bark(z,f0):
    a=abs(np.fft.ifft(np.fft.fft(z*np.exp(-2j*np.pi*f0*t))*FT))**2
    F=np.bincount((t%1*104.4).astype(int),a,105)[:104];return F.max()/F.mean()
# (1) carrier from DSSS: squared despread bits => fine CFO; scan first
g=np.arange(-27,27,.1);acc=np.zeros(len(g));c=0;fine=[]
for k,v in W.items():
    if CL[k]!='A':continue
    for s,e,N in v[:3]:
        z=td(e,330,1050);acc+=[bark(z,x) for x in g];c+=1
acc/=c;o=np.argsort(acc)[::-1][:8];print('Barker scan 0.1 MHz',c,'syms: f0',g[o],'ratio',acc[o],'median',np.median(acc))
# fine carrier: despread -> symbol-rate samples r_m, DBPSK so r^2 has tone at 2*df
for lab,cs in (('A',['A']),):
    est=[]
    for k,v in W.items():
        if CL[k] not in cs:continue
        for s,e,N in v:
            z=td(e,330,1050)*np.exp(2j*np.pi*5.4*t);r=np.fft.ifft(np.fft.fft(z)*FT);a=abs(r)**2
            ph=np.bincount((t%1*104.4).astype(int),a,105)[:104].argmax();idx=np.round((np.arange(33)+(ph+.5)/104.4)*104.4).astype(int);idx=idx[idx<M-104]
            q=r[idx]**2;ff=np.arange(-.5,.5,.001);S=abs(np.exp(-2j*np.pi*ff[:,None]*(idx/104.4))@q)/abs(q).sum()
            est.append((k,s,ff[S.argmax()]/2*1e3,S.max()))
    d=np.array([x[2] for x in est]);w=np.array([x[3] for x in est]);ok=w>.7
    print('fine carrier rel 4894.600 MHz (kHz; mod 500): n',len(d),'good',ok.sum(),'median %.1f IQR %s'%(np.median(d[ok]),np.percentile(d[ok],[25,75])),'line strength median %.2f'%np.median(w))
# (2) low lobe == main^2 ?
def coh(m,e,sh,lo=0,hi=200):
    z=td(m,330,1050)**2*np.exp(2j*np.pi*sh*t);P=np.fft.fft(z)/M;k=np.arange(lo,hi);P=P[(k-870)%M];y=e[k]
    X=P*np.conj(y);T=abs(np.fft.fft(X,4096));return T.max()/np.sqrt((abs(P)**2).sum()*(abs(y)**2).sum()),T.argmax()
for C in 'AB':
    same=[];cross=[];dl=[]
    for k,v in W.items():
        if CL[k]!=C:continue
        for j,(s,e,N) in enumerate(v):
            a,b=coh(e,e,-15.2);same.append(a);dl.append(b)
            if len(v)>1:cross.append(coh(v[(j+1)%len(v)][1],e,-15.2)[0])
    print(C,'coherence low lobe vs (main)^2 at shift -15.2: same symbol median %.3f [10-90%% %s]; other symbol (control) %.3f [90%% %.3f]'%(np.median(same),np.percentile(same,[10,90]).round(2),np.median(cross),np.percentile(cross,90)),'delay bins',collections.Counter(dl).most_common(4))
    sh=np.arange(-17.2,-13.19,.03);r=[]
    for x in sh:
        r.append(np.median([coh(e,e,x)[0] for k,v in W.items() if CL[k]==C for s,e,N in v[:2]]))
    r=np.array(r);print('   shift scan peak %.2f MHz coh %.3f, off-peak median %.3f'%(sh[r.argmax()],r.max(),np.median(r)))
# (3) energy share & OBW pooled
for C in 'ABC':
    fr2=[]
    for k,v in W.items():
        if CL[k]!=C:continue
        p=np.maximum((abs(np.array([a[1] for a in v]))**2).mean(0)-v[0][2],0);fr2.append([p[:100].sum()/p.sum(),p[:270].sum()/p.sum(),p[330:1060].sum()/p.sum(),p[1060:].sum()/p.sum()])
    print(C,len(fr2),'share k<100, k<270, 330-1060, >1060',np.median(fr2,0))
# levels
for key in list(W)[:3]:
    pass
