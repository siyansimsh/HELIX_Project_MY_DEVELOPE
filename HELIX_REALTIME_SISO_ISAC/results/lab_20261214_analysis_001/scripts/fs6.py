src=open('fs4.py').read().split('# (1) carrier')[0].replace('>50','>0');exec(src)
def co(g0,x,e,lo,hi):
    k=np.arange(lo,hi);p=(np.fft.fft(g0*np.exp(2j*np.pi*x*t))/M)[(k-870)%M];y=e[k];T=abs(np.fft.fft(p*np.conj(y),2048));return T.max()/np.sqrt((abs(p)**2).sum()*(abs(y)**2).sum())
g=np.arange(-27,27,.1)
for key in [('fan_off_w64',35,1),('fan_off_w64',20,1),('fan_off_w64_r2',118,1),('fan_on_w64',27,1),('fan_on_w64',41,1),('fan_on_w64',67,1)]:
    v=W[key];print(key,'INR/sym dB',np.array([10*np.log10((abs(e)**2).mean()/N.mean()) for s,e,N in v]).round(1),'dpow',np.array([x[4] for x in ev if x[:3]==key]).round(1))
    for s,e,N in sorted(v,key=lambda a:-(abs(a[1])**2).mean())[:3]:
        q=10*np.log10(np.maximum((abs(e.reshape(-1,60))**2).mean(1)/np.median(N),1e-3)).round(0)
        print('  s',s,q.astype(int))
v=W['fan_off_w64',20,1]
# per-window center via mirrored pair for main group: conj coherence at -31.04, all windows
ok=[];tot=0;shs=np.arange(-31.2,-30.87,.01);pk=[]
for key,v in W.items():
    v=[a for a in v if (abs(a[1])**2).mean()/a[2].mean()>20]
    if not v:continue
    r=np.mean([[co(np.conj(td(e,330,1050)),x,e,0,200) for x in shs] for s,e,N in v[:4]],0);pk.append((key,shs[r.argmax()],r.max()))
pk=[p for p in pk];a=np.array([p[2] for p in pk]);print('windows tested',len(pk),'coh>.5:',(a>.5).sum(),'median shift of those',np.median([p[1] for p in pk if p[2]>.5]),'min/max',np.min([p[1] for p in pk if p[2]>.5]),np.max([p[1] for p in pk if p[2]>.5]),'median coh',np.median(a).round(2));print([ (p[0],round(p[2],2)) for p in pk if p[2]<=.5])
# carrier per window, A class, all good symbols
d=collections.defaultdict(list)
for key,v in W.items():
    for s,e,N in v:
        if (abs(e)**2).mean()/N.mean()<20 or CL[key]=='B':continue
        z=td(e,330,1050)*np.exp(2j*np.pi*5.4*t);r=np.fft.ifft(np.fft.fft(z)*FT);aa=abs(r)**2
        p=np.bincount((t%1*104.4).astype(int),aa,105)[:104].argmax();idx=np.round((np.arange(33)+(p+.5)/104.4)*104.4).astype(int);idx=idx[idx<M-104];q=r[idx]**2;ff=np.arange(-.5,.5,.001);S=abs(np.exp(-2j*np.pi*ff[:,None]*(idx/104.4))@q)/abs(q).sum()
        if S.max()>.7:d[key].append(ff[S.argmax()]/2*1e3)
x=np.array([np.median(u) for u in d.values()]);print('windows with Barker carrier',len(x),'kHz re 4894.600:',np.percentile(x,[0,25,50,75,100]))
al=np.concatenate(list(d.values()));print('all syms hist',np.histogram(al,bins=[-500,-100,-40,-30,-27,-25,-20,-10,0,50,500]))
