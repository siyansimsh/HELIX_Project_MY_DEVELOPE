import pickle,numpy as np,os
res=pickle.load(open('stats.pkl','rb'));SY=123776/14  # window pitch; symbols approx within the slot
allc={}
for d,o in res:
    if not o:continue
    pw=np.array([a[4] for a in o]);med=np.median(pw);B={}
    for a in o:B.setdefault(a[0],{})[a[1]]=(a[2],a[4]>med+1.5,a[4]-med)
    runs=[];
    for b,w in B.items():
        seq=[]  # absolute symbol index, only where ticks known
        for i in sorted(w):
            t=w[i][0]
            if t<0:continue
            for s in range(14):seq.append((t/SY+s,w[i][1][s]))
        cur=None
        for p,h in seq:
            if h:
                if cur and p-cur[1]<1.6:cur[1]=p
                else:
                    if cur:runs.append(cur)
                    cur=[p,p]
        if cur:runs.append(cur)
    L=np.array([(r[1]-r[0]+1) for r in runs])*SY/245.76e3 if runs else np.array([])
    # TB loss for first-N copies
    tot=len(B);line=[]
    for N in (1,2,3,4,8,16):
        bad=sum(1 for w in B.values() if all(w[i][1].any() for i in range(N) if i in w));line.append(f'{N}:{bad}')
    print(os.path.basename(d)[-24:],'events',len(L),'dur ms pct10/50/90/max',np.round(np.percentile(L,[10,50,90,100]),2) if len(L) else '','>=0.5ms',(L>=.5).sum(),'| bursts with no clean window in first N',line,'of',tot)
    ends=np.array([r[1]+1 for r,l in zip(runs,L) if l>=.45])*SY/245.76e3
    if len(ends)>8:
        best=[]
        for P in (0.5,1,2,2.5,5,10,20,40,80,160,102.4,100):
            best.append((round(float(abs(np.exp(2j*np.pi*ends/P).mean())),2),P))
        print('    long-event end phase coherence',best)
