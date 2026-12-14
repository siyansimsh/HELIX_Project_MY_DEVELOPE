import io,contextlib
src=open('fs4.py').read().split('# (1) carrier')[0];exec(src)
rng=np.random.default_rng(1)
A=[(k,s,e,N) for k,v in W.items() if CL[k]=='A' for s,e,N in v];B_=[(k,s,e,N) for k,v in W.items() if CL[k]=='B' for s,e,N in v]
def sub(p,y):
    X=p*np.conj(y);T=abs(np.fft.fft(X,2048));return T.max()/np.sqrt((abs(p)**2).sum()*(abs(y)**2).sum())
def gen(e,kind):
    z=td(e,330,1050)
    return dict(sq=z**2,lin=z,conj=np.conj(z))[kind]
def scan(L,kind,shs,lo=0,hi=200,inj=None):
    out=np.zeros(len(shs));k=np.arange(lo,hi)
    for K,s,e,N in L:
        g0=gen(e,kind);y=e[k] if inj is None else inj(e)[k]
        for i,x in enumerate(shs):out[i]+=sub((np.fft.fft(g0*np.exp(2j*np.pi*x*t))/M)[(k-870)%M],y)
    return out/len(L)
pick=lambda L,n:[L[i] for i in np.linspace(0,len(L)-1,min(n,len(L))).astype(int)]
# synthetic validation of the HD2 detector: replace low lobe with a true square at -26.0+noise
def inj(e):
    P=np.fft.fft(gen(e,'sq')*np.exp(-2j*np.pi*15.2*t))/M;y=np.zeros(1740,complex);k=np.arange(200);p=P[(k-870)%M];p*=np.sqrt((abs(e[:200])**2).mean()/(abs(p)**2).mean())
    y[:200]=p+rng.normal(size=(200,2))@[1,1j]*np.sqrt((abs(e[200:350])**2).mean()/2);return y
sv=np.arange(-15.5,-14.89,.03);r=scan(pick(A,20),'sq',sv,inj=inj);print('SYNTH HD2 check: peak shift %.2f coh %.2f, off %.2f'%(sv[r.argmax()],r.max(),np.median(r)))
for nm,L in (('A',pick(A,40)),('B',pick(B_,16))):
    for kind,lo,hi in (('sq',-21,-9),('lin',-34,-8),('conj',-40,-14)):
        sv=np.arange(lo,hi,.03);r=scan(L,kind,sv);o=np.argsort(r)[::-1][:5];print(nm,kind,'best shifts',sv[o].round(2),'coh',r[o].round(3),'median %.3f sd %.3f'%(np.median(r),r.std()))
# Barker scan of low lobe
g=np.arange(-40,-9,.1)
def bk2(e,lo,hi):
    z=td(e,lo,hi);return np.array([bark(z,x) for x in g])
a=np.mean([bk2(e,0,130) for K,s,e,N in pick(A,40)],0);o=np.argsort(a)[::-1][:8];print('low-lobe Barker',g[o].round(1),a[o].round(2),'median',np.median(a).round(2))
# periodic-1us test (squared DSSS has no data modulation): autocorrelation at 1 us lag, main vs low
for nm,lo,hi in (('main',330,1050),('low',0,130)):
    q=[]
    for K,s,e,N in pick(A,200):
        z=td(e,lo,hi);q.append((z[104:]*np.conj(z[:-104])).sum()/np.sqrt((abs(z[104:])**2).sum()*(abs(z[:-104])**2).sum()))
    q=np.array(q);print(nm,'1us autocorr |.| median %.2f 10-90 %s; circ mean phase %.2f |mean| %.2f'%(np.median(abs(q)),np.percentile(abs(q),[10,90]).round(2),np.angle(q.mean()),abs(q.mean())))
# synthetic validation of fine carrier
est=[]
for df in (-.026,.04,-.1,.13):
    for _ in range(20):
        ph=rng.random();bits=np.cumsum(rng.integers(0,2,40))%2*2-1;tt=t+ph;m=np.floor(tt).astype(int);c=np.minimum(((tt%1)*11).astype(int),10)
        z=bits[m]*bk[c]*np.exp(2j*np.pi*(-5.4+df)*t);E=(np.fft.fft(z)/M)[(np.arange(1740)-870)%M]
        z=td(E,330,1050)*np.exp(2j*np.pi*5.4*t);r=np.fft.ifft(np.fft.fft(z)*FT);a=abs(r)**2
        p=np.bincount((t%1*104.4).astype(int),a,105)[:104].argmax();idx=np.round((np.arange(33)+(p+.5)/104.4)*104.4).astype(int);idx=idx[idx<M-104]
        q=r[idx]**2;ff=np.arange(-.5,.5,.001);S=abs(np.exp(-2j*np.pi*ff[:,None]*(idx/104.4))@q);est.append((df,ff[S.argmax()]/2))
est=np.array(est)
for df in np.unique(est[:,0]):print('SYNTH carrier true %+.0f kHz -> median %+.1f sd %.1f'%(df*1e3,np.median(est[est[:,0]==df,1])*1e3,est[est[:,0]==df,1].std()*1e3))
