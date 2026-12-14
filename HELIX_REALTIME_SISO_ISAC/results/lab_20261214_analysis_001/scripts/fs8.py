src=open('fspecb.py').read().split('ev=[]')[0];exec(src)
for t,b in (('fan_off_w64',35),('fan_on_w64',27),('fan_on_w64',41),('fan_on_w64',67)):
    d='P3PDUA_20261214_QMC01_'+t;_,Y=loadb(d,b);pw=10*np.log10((abs(Y)**2).mean(2));print(t,b,'burst pw pct0/10/50',np.percentile(pw,[0,10,50]).round(2),'w1',pw[1].round(1))
    for nb in (b+1,b-1,b+2,b-2,b+3,b-3):
        try:_,Z=loadb(d,nb)
        except Exception:continue
        p2=10*np.log10((abs(Z)**2).mean(2))
        if np.percentile(p2,50)-np.percentile(p2,1)<.6:break
    T=np.median(Z.real,0)+1j*np.median(Z.imag,0);c2=(p2<np.median(p2)+.4).all(1);N=(abs(Z[c2]-T)**2).mean((0,1))
    e=[]
    for s in range(14):
        ok=abs(T[s])>.3*np.median(abs(T[s]));q=Y[1,s,ok]/T[s,ok];c=np.median(q.real)+1j*np.median(q.imag);e.append(Y[1,s]-c*T[s])
    e=np.array(e);inr=10*np.log10((abs(e)**2).mean(1)/N.mean());hit=inr>10;p=np.maximum((abs(e[hit])**2).mean(0)-N,0);m=p[330:1060];c=np.cumsum(m)/m.sum()
    print('  ref burst',nb,'INR',inr.round(1),'| low share %.3f main %.3f high %.3f 5/50/95'%(p[:200].sum()/p.sum(),m.sum()/p.sum(),p[1060:].sum()/p.sum()),[330+int(np.searchsorted(c,v)) for v in(.05,.5,.95)])
