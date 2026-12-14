exec(open('src.py').read().split('# windows: miss')[0].split('for k,o in res.items()')[0])
ev=hits(res[B],4);x=np.array([e[1]+.036 for e in ev if 1.5<e[1]-e[0]+.036<1.75])
best=None
for d in np.arange(-60,60,.05):
    P=102.4*(1+d*1e-6);a=np.exp(2j*np.pi*x/P);c=np.median(np.angle(a*np.conj(a[0])))
    r=np.abs(np.angle(a*np.conj(a[0])*np.exp(-1j*c)))*P/2/np.pi;s=np.sort(r)[:15].mean()
    if best is None or s<best[0]:best=(s,d,P,((np.angle(a[0])+c)/2/np.pi*P)%P)
s,d,P0,ph=best;print('beacon end fit: ppm %.2f, inlier resid %.3f ms, n=%d'%(d,s,len(x)),np.sort((x-ph+51.2)%P0-51.2).round(2))
rel=lambda t:(t-ph+P0/2)%P0-P0/2
D=R+'results/'+B+'/p3_run/';n=det=par=0;miss_on=miss=slot_on=slots=0;und=[]
W={b:(tick,A,O) for b,tick,A,O,_,_ in res[B]}
for b in range(1,226):
    w=json.load(open(D+f'Burst_{b}/WINDOWS.json'))
    if w['role']!='SENSE' or not w['stamps']:continue
    t=[int(s['tick']) for s in w['stamps']];sl=[(y-t[0]+61888)//SLOT for y in t]
    for s in range(max(sl)+1):
        t0=(t[0]+s*SLOT)/HZ*1e3;r=rel(t0);on=(r+.5>-1.62) and r<0
        slots+=1;slot_on+=on
        if s not in sl:miss+=1;miss_on+=on
    if b in W and min(W[b][0])>=0:
        tk=np.array(W[b][0]);ts=(tk[:,None]+(np.arange(14)+.5)*SLOT/14)/HZ*1e3;h=(W[b][1]-W[b][2])>4;r=rel(ts);sel=(r>-1.5)&(r<-.12)
        if sel.sum()>=20:n+=1;v=h[sel].mean();det+=v>.5;(und.append((b,round(float(v),2))) if v<=.5 else None)
print('SENSE bursts containing a beacon',n,'beacon seen',det,'not seen',und)
print('slots on beacon %.2f%%; missing windows %d, on beacon %d (%.1f%%)'%(100*slot_on/slots,miss,miss_on,100*miss_on/max(miss,1)))
X=[]
for b in range(1,226):
    q=json.load(open(D+f'Burst_{b}/BURST.json'));w=json.load(open(D+f'Burst_{b}/WINDOWS.json'));f=sorted(glob.glob(D+f'Burst_{b}/transport/Packet_0_*.json'))
    tl=json.load(open(f[0]))['control_timeline'];X.append((b,q['role'],tl['tx_complete_ns'],int(w['stamps'][0]['tick']) if w['stamps'] else None,len(w['stamps'] or [])))
g=[a for a in X if a[1]=='SENSE' and a[4]==64]
h=np.array([a[2] for a in g],float);k=np.array([a[3]/HZ*1e9 for a in g]);f=lambda q:(q-h[0])+np.polyval(pf,q-h[0])+k[0]
pf=np.polyfit(h-h[0],k-k[0]-(h-h[0]),3);r=(k-np.array([f(q) for q in h]))/1e6;print('host->tick map resid ms sd %.3f max %.3f (grid phase %.3f)'%(r.std(),abs(r).max(),SLOT/HZ*1e3))
for b,role,tx,_,m in X:
    if role=='COMM' and m<2:
        p=rel(f(tx)/1e6);print('COMM',b,'stamps',m,'w0 start %.2f ms after beacon end -> '%p,'OVERLAP' if p<.4 and p+1.0>-1.62-.4 else 'no beacon')
c=[rel(f(a[2])/1e6) for a in X if a[1]=='COMM'];print('COMM bursts overlapping beacon',sum(1 for p in c if p<0 and p+1.0>-1.62),'of',len(c))
# any-hit rate / durations
H=sum(int(((a[2]-a[3])>4).any(1).sum()) for a in res[B]);T=sum(len(a[2]) for a in res[B]);print('hit windows',H,T,100*H/T)
