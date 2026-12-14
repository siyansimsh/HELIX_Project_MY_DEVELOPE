src=open('fs4.py').read().split('# (1) carrier')[0].replace('fspec.pkl','fspec2.pkl').replace('>50','>20');exec(src)
def co(g0,x,e,lo,hi):
    k=np.arange(lo,hi);p=(np.fft.fft(g0*np.exp(2j*np.pi*x*t))/M)[(k-870)%M];y=e[k];T=abs(np.fft.fft(p*np.conj(y),2048));return T.max()/np.sqrt((abs(p)**2).sum()*(abs(y)**2).sum())
print('windows',len(W),collections.Counter(CL.values()),[k for k in CL if CL[k]!='A'])
print('INR dB of interfered symbols median/min/max',np.round(np.percentile([10*np.log10((abs(e)**2).mean()/N.mean()) for v in W.values() for s,e,N in v],[50,0,100]),1))
rows=[]
for key,v in W.items():
    p=np.maximum((abs(np.array([a[1] for a in v]))**2).mean(0)-v[0][2],0);T=p.sum();m=p[330:1060];c=np.cumsum(m)/m.sum();q=np.convolve(m,np.ones(21)/21,'same')
    ab=np.flatnonzero(q>q.max()/10)
    co_=np.mean([co(np.conj(td(e,330,1050)),-31.04,e,0,200) for s,e,N in v[:6]]);sq=np.mean([co(td(e,330,1050)**2,-15.2,e,0,200) for s,e,N in v[:6]])
    rows.append((CL[key],p[:200].sum()/T,p[330:1060].sum()/T,p[1060:].sum()/T,330+np.searchsorted(c,.05),330+np.searchsorted(c,.5),330+np.searchsorted(c,.95),330+ab[0],330+ab[-1],co_,sq,np.sort(p)[-1]/T))
for C in 'ABC':
    a=np.array([r[1:] for r in rows if r[0]==C])
    if len(a):print(C,len(a),'low share %.3f main %.3f high %.3f | main 5/50/95 k %d %d %d | -10dB span %d-%d | conj coh %.2f sq coh %.2f | strongest single sc share %.3f'%tuple(np.median(a,0)))
L=np.array([r[1] for r in rows if r[0]!='C']);print('low share range',L.min().round(3),L.max().round(3),'main>=',min(r[2] for r in rows if r[0]!='C'))
# exception windows: conj self-mirror scan over any shift
for key in [k for k in CL if CL[k]=='C']:
    v=W[key];sh=np.arange(-45,45,.04);r=np.zeros(len(sh))
    for s,e,N in v[:4]:
        z=np.conj(td(e,0,1740))
        for i,x in enumerate(sh):
            a=max(0,int((x-26.1)/.03)+870);b=min(1740,int((x+26.1)/.03)+870)
            if b-a>200:r[i]+=co(z,x,e,a,b)
    r/=len(v[:4]);o=np.argsort(r)[::-1][:6];print(key,len(v),'self mirror shifts',sh[o].round(2),r[o].round(2),'median',np.median(r).round(2))
import pickle;pickle.dump((dict(W),CL),open('W.pkl','wb'))
