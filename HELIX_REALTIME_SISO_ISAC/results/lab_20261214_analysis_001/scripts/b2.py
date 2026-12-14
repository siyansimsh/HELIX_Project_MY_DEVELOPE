import pickle,numpy as np
np.set_printoptions(linewidth=200,precision=1,suppress=True)
res=dict(pickle.load(open('stats2.pkl','rb')))
for d,o in res.items():
    s=[a for a in o if a[1]=='SENSE' and a[4] is not None]
    lev=np.array([np.median(a[4]) for a in s]);miss=np.array([64-len(a[3]) for a in s])
    ex=np.concatenate([a[5][:,1:].ravel() for a in s]);ex-=np.median(ex);pk=np.concatenate([(a[4]-np.median(a[4])).ravel() for a in s])
    q=np.argsort(lev);h=len(q)//3
    sn=np.array([np.median(a[5][:,0]) for a in s])
    print(d[-24:],'miss %d (%.2f%%)'%(miss.sum(),100*miss.sum()/64/len(s)),'excess p99.9 %.1f max %.1f; pow excess max %.1f'%(np.percentile(ex,99.9),ex.max(),pk.max()),'| miss rate by level tercile low/mid/high',[round(100*miss[q[a:b]].mean()/64,2) for a,b in((0,h),(h,2*h),(2*h,len(q)))],'corr(level,miss>0) %.2f'%np.corrcoef(lev,miss>0)[0,1])
B=[k for k in res if 'boot2' in k][0];o=res[B]
print('burst: level, snr, stamps, level range inside burst')
for a in o:
    if a[1]=='SENSE':
        if a[4] is None:print(a[0],'noIQ',len(a[3]));continue
        w=np.median(a[4],1);f='' if len(a[3])==64 else '  <<< missing %d'%(64-len(a[3]))
        print(a[0],'lev %.2f [%.2f..%.2f] snr %.1f'%(np.median(w),w.min(),w.max(),np.median(a[5][:,0])),'' if not f else f,end=' | ' if a[0]%3 else '\n')
