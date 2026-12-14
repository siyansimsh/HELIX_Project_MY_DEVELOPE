exec(open('src.py').read().split('# windows: miss')[0].split('for k,o in res.items()')[0])
import collections
ev=hits(res[B],4);x=np.array([e[1] for e in ev if e[1]-e[0]>.55]);bb=[e[2] for e in ev if e[1]-e[0]>.55]
for lab,xx in (('BOOT02',x),('A2 r3',np.array([e[1] for e in hits(res['P3PDUA_A2_20261214_OTA01_a2_off_w64_r3'],8) if .55<e[1]-e[0]<1.8]))):
    P=np.arange(10,210,.0005);C=np.array([abs(np.exp(2j*np.pi*xx/p).mean()) for p in P]);o=np.argsort(C)[::-1];top=[]
    for i in o:
        if all(abs(P[i]-q[0])>.05 for q in top):top.append((round(P[i],4),round(C[i],2)))
        if len(top)>7:break
    print(lab,len(xx),'top periods',top,'noise max~%.2f'%np.sqrt(np.log(1e5)/len(xx)))
dur=collections.Counter(np.round([e[1]-e[0]+.036 for e in ev],1));print('durations',sorted(dur.items()))
print('intra-burst pairs (ms):',[round(b[1]-a[1],2) for a,b in zip(ev,ev[1:]) if a[2]==b[2]][:40])
# same-source: spectrum shape, Barker, mirror
exec(open('fs4.py').read().split('# (1) carrier')[0].split("ev=pickle.load")[0])
M=3480;fs=104.4;n=np.arange(M);t=n/fs
def td(E,lo,hi):
    Z=np.zeros(M,complex);k=np.arange(lo,hi);Z[(k-870)%M]=E[k];return np.fft.ifft(Z)*M
bk=np.array([1,-1,1,1,-1,1,1,1,-1,-1,-1.]);tpl=np.where(t<1,bk[np.minimum((t*11).astype(int),10)],0);FT=np.conj(np.fft.fft(tpl))
def bark(z,f0):
    a=abs(np.fft.ifft(np.fft.fft(z*np.exp(-2j*np.pi*f0*t))*FT))**2;F=np.bincount((t%1*104.4).astype(int),a,105)[:104];return F.max()/F.mean()
def co(g0,s,e,lo,hi):
    k=np.arange(lo,hi);p=(np.fft.fft(g0*np.exp(2j*np.pi*s*t))/M)[(k-870)%M];y=e[k];T=abs(np.fft.fft(p*np.conj(y),2048));return T.max()/np.sqrt((abs(p)**2).sum()*(abs(y)**2).sum())
Es=[];N=[]
for b,tick,A,O,ni,sg in res[B]:
    h=np.argwhere((A-O)>5)
    if not len(h):continue
    j=json.load(open(R+f'results/{B}/p3_run/Burst_{b}/Grid.index.json'));nr=len(j['rows']);raw=np.fromfile(j['container']['path'],'<i2').reshape(nr,-1,4)
    Y=((raw[:,:,:2].reshape(nr,-1)+1j*raw[:,:,2:].reshape(nr,-1)).astype('c8')/1024).reshape(nr,14,1740);T=np.median(Y.real,0)+1j*np.median(Y.imag,0)
    c=(Y*T.conj()).sum((1,2),keepdims=True)/(abs(T)**2).sum();E=Y-c*T;N.append((abs(E)**2)[((A-O)<1.5).all(1)].mean((0,1)))
    Es+=[E[w,s] for w,s in h]
Es=np.array(Es);N=np.mean(N,0);print('hit symbols',len(Es));p=(abs(Es)**2).mean(0)/N
print('INR dB per 60 sc',10*np.log10(p.reshape(-1,60).mean(1)).round(1))
pp=np.maximum(p[:1060]-1,0);c=np.cumsum(pp)/pp.sum();print('k 5/50/95',[int(np.searchsorted(c,v)) for v in(.05,.5,.95)])
g=np.arange(-12,1,.1);a=np.mean([[bark(td(e,330,1050),x) for x in g] for e in Es[::max(1,len(Es)//60)]],0);print('Barker best f0 %.1f ratio %.2f median %.2f'%(g[a.argmax()],a.max(),np.median(a)))
rs=[(s,np.mean([co(np.conj(td(e,330,1050)),s,e,0,200) for e in Es[::max(1,len(Es)//60)]])) for s in(-31.04,-30.0,-29.0,-33.0)];print('mirror coh at shifts',[(s,round(float(v),2)) for s,v in rs])
pickle.dump((p,N),open('b2spec.pkl','wb'))
