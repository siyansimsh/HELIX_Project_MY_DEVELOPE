exec(open('src.py').read().split('# windows: miss')[0].split('for k,o in res.items()')[0])
def fit(x):
    best=(0,)
    for d in np.arange(-200,200,.5):
        P=102.4*(1+d*1e-6);z=np.exp(2j*np.pi*x/P).mean()
        if abs(z)>best[0]:best=(abs(z),d,P,np.angle(z)/(2*np.pi)*P%P)
    return best
E16=hits(res[B],4)
for lo,hi in((1.5,1.75),(1.0,1.2),(.75,.95)):
    x=np.array([e[1] for e in E16 if lo<e[1]-e[0]+.036<hi]);f=fit(x);print('dur',lo,hi,len(x),'C %.2f ppm %.1f ph %.2f'%f[:2]+(f[3],) if 0 else (len(x),round(f[0],2),f[1],round(f[3],2)));print('   ',np.sort(((x-f[3]+51.2)%f[2]-51.2)).round(1))
# combine with edge-truncated events: those touching burst boundaries
x=np.array([e[1] for e in E16 if 1.5<e[1]-e[0]+.036<1.75]);f=fit(x);P0,ph=f[2],f[3]
D=R+'results/'+B+'/p3_run/'
on=miss=tot=monitor=0;mi=0
occ=[]
for b,tick,A,O,ni,sg in res[B]:
    t=np.array(tick)
    if (t<0).any():continue
    a0,a1=t[0]/HZ*1e3,t[-1]/HZ*1e3+.5036
    n0=np.ceil((a0+1.7-ph)/P0);e=ph+n0*P0
    if e<a1:
        tot+=1;h=((A-O)>4);ts=(t[:,None]+np.arange(14)*SLOT/14)/HZ*1e3;sel=(ts>e-1.55)&(ts<e-.1);cov=h[sel];occ.append((b,round(float(e-a0),1),int(sel.sum()),round(float(cov.mean()),2) if sel.sum() else None))
print('predicted beacons fully inside SENSE bursts',tot,'detected(>50%% symbols)',sum(1 for o in occ if o[3] and o[3]>.5),occ)
