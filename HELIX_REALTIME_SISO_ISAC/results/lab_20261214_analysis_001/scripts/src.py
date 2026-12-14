import pickle,numpy as np,json,glob,sys
from comm import R
res=dict(pickle.load(open('weak.pkl','rb')));HZ=245.76e6;SLOT=123776
B=[k for k in res if 'boot2' in k][0]
def hits(o,th):
    ev=[]
    for b,tick,A,O,ni,sg in o:
        t=np.array(tick)
        if (t<0).any():continue
        h=((A-O)>th)
        ts=(t[:,None]+np.arange(14)*SLOT/14).ravel()/HZ*1e3;hh=h.ravel()
        cur=None
        for x,y in zip(ts,hh):
            if y:
                if cur and x-cur[1]<.09:cur[1]=x
                else:
                    cur=[x,x,b];ev.append(cur)
    return ev
for k,o in res.items():
    ev=hits(o,4 if k==B else 8);L=np.array([e[1]-e[0]+.036 for e in ev]);E=np.array([e[1] for e in ev])
    lo=L>.6;P=np.arange(20,200,.005);x=E[lo&(L<1.75)]
    if len(x)<6:print(k[-22:],len(ev));continue
    C=np.array([abs(np.exp(2j*np.pi*x/p).mean()) for p in P])
    c1=abs(np.exp(2j*np.pi*x/102.4).mean());print(k[-22:],'events',len(ev),'long',lo.sum(),'dur ms p50/max %.2f %.2f'%(np.median(L),L.max()),'best P %.3f C %.2f'%(P[C.argmax()],C.max()),'C(102.4) %.2f'%c1)
    if k==B:
        # sharpen: allow ppm drift
        best=max(((abs(np.exp(2j*np.pi*x/(102.4*(1+d*1e-6))).mean()),d) for d in np.arange(-60,60,.25)));P0=102.4*(1+best[1]*1e-6);ph=np.angle(np.exp(2j*np.pi*x/P0).mean())/(2*np.pi)*P0%P0
        print('   refined C %.2f ppm %.1f  end phase %.2f'%(best[0],best[1],ph));print('   phases',np.sort(np.round((E[lo]-ph+51.2)%P0-51.2,1)))
        H=ev;PH=(P0,ph)
# windows: miss vs interference, BOOT02
D=R+'results/'+B+'/p3_run/'
P0,ph=PH;miss=[];allw=[]
for b in range(1,226):
    w=json.load(open(D+f'Burst_{b}/WINDOWS.json'))
    if w['role']!='SENSE' or not w['stamps']:continue
    t=[int(s['tick']) for s in w['stamps']];sl=[(x-t[0]+61888)//SLOT for x in t]
    n=max(sl)+1
    for s in range(n):
        tm=(t[0]+s*SLOT)/HZ*1e3;p=(tm-ph+P0/2)%P0-P0/2   # 0 = beacon end; beacon occupies [-1.62,0]
        on=(p<0.1) and (p+0.5036>-1.75)
        allw.append(on)
        if s not in sl:miss.append(on)
print('all slots',len(allw),'in predicted beacon %.2f%%'%(100*np.mean(allw)),'| missing (interior)',len(miss),'in beacon %.2f%%'%(100*np.mean(miss)))
# adjacent residual at gaps
o=res[B];adj=[];non=[]
for b,tick,A,O,ni,sg in o:
    t=np.array(tick)
    if (t<0).any():continue
    h=((A-O)>4).any(1);g=np.round(np.diff(t)/SLOT)>1
    a=np.zeros(len(t),bool);a[:-1]|=g;a[1:]|=g;adj+=list(h[a]);non+=list(h[~a])
print('windows next to gaps: hit %.1f%% of %d; others %.1f%% of %d'%(100*np.mean(adj),len(adj),100*np.mean(non),len(non)))
# host->tick mapping for empties
X=[]
for b in range(1,226):
    q=json.load(open(D+f'Burst_{b}/BURST.json'));w=json.load(open(D+f'Burst_{b}/WINDOWS.json'))
    # tx complete in host ns: capture from transport
    f=glob.glob(D+f'Burst_{b}/transport/*.json')
    if not f:print('no transport',b);continue
    f.sort(key=lambda s:int(s.split('Packet_')[1].split('_')[0]) if 'Packet_' in s else 0)
    d=json.load(open(f[0]));tl=d.get('control_timeline') or d
    X.append((b,q['role'],tl.get('tx_complete_ns'),int(w['stamps'][0]['tick']) if w['stamps'] else None,len(w['stamps']) if w['stamps'] else 0))
g=[(a[2],a[3]/HZ*1e9,a[0]) for a in X if a[2] and a[3] and a[4]>=2 and a[1]=='SENSE' and a[4]==64]
print(len(X),X[:2],len(g))
h=np.array([x[0] for x in g],float);k=np.array([x[1] for x in g]);h0=h[0];pf=np.polyfit(h-h0,k-k[0]-(h-h0),1);r=k-k[0]-(h-h0)-np.polyval(pf,h-h0);print('host->tick residual ms p5/50/95',np.percentile(r/1e6,[5,50,95]).round(3))
for b,role,tx,_,n in X:
    if n==0 or (role=='COMM' and b in(85,91,111,131,141,167,173,187)):
        if not tx:continue
        tt=(tx-h0)+np.polyval(pf,tx-h0)+k[0];p=(tt/1e6-ph+P0/2)%P0-P0/2;print('burst',b,role,'stamps',n,'window0 start relative to beacon end %.1f ms -> %s'%(p,'IN beacon' if p<.3 and p+1.0>-1.9 else 'outside'))
