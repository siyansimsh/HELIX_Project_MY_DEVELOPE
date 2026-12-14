from comm import *
import os,collections,pickle
R0=R+'results/';DEMO='tdm3_ota_demo_p3_lab_20261214_P3PDUA_boot1_1797250713199324403'
L=[l.rstrip('\n').split('\t') for l in open('dec/list.tsv')];O=[l.split('\t') for l in open('dec/out.tsv')]
bad=collections.defaultdict(list)
for l,o in zip(L,O):
    if o[1]=='0' and (l[0]=='DEMO' or l[2]=='1'):bad[l[0],int(l[1])].append(int(l[2]))
def loadb(d,b):
    j=json.load(open(f'{R0}{d}/p3_run/Burst_{b}/Grid.index.json'));rows=j['rows'];raw=np.fromfile(j['container']['path'],'<i2').reshape(len(rows),-1,4)
    z=(raw[:,:,:2].reshape(len(rows),-1)+1j*raw[:,:,2:].reshape(len(rows),-1)).astype('c16')/1024
    return rows,z.reshape(len(rows),14,1740)
ev=[]
k,_=rd.pilots()
for (t,b),ws in bad.items():
    d=DEMO if t=='DEMO' else 'P3PDUA_20261214_QMC01_'+t
    rows,Y=loadb(d,b);n=len(rows);pw=10*np.log10((abs(Y)**2).mean(2))
    if n>10:
        med=np.percentile(pw,10);clean=(pw<med+.5).all(1)
        # neighbours of hits excluded too
        T=Y[clean].mean(0);ref='template %d'%clean.sum()
        N=(abs(Y[clean]-T)**2).mean((0,1))*clean.sum()/(clean.sum()-1)
        for i in ws:
            for s in range(14):
                # complex gain robust to interference
                ok=abs(T[s])>.3*np.median(abs(T[s]));q=Y[i,s,ok]/T[s,ok];c=np.median(q.real)+1j*np.median(q.imag)
                e=Y[i,s]-(c if .7<abs(c)<1.3 else 1)*T[s]
                ev.append((t,b,i,s,pw[i,s]-med,e.astype('c8'),N.astype('f4'),c))
    else:
        x=g(open(rows[0]['tx_waveform']['path'],'rb').read(),16384).T
        xs,ys=x[4:],Y[1,4:];H=(xs.conj()*ys).sum(0)/(abs(xs)**2).sum(0);h=np.hanning(33);Hs=np.convolve(np.pad(H,16,mode='edge'),h/h.sum(),'valid')
        N=(abs(ys-xs*Hs)**2).mean(0);med=np.median(pw[1,4:])
        for i in ws:
            for s in range(14):
                m=x[s]*Hs;q=Y[i,s]/np.where(abs(x[s])>.3,m,np.nan);c=np.nanmedian(q.real)+1j*np.nanmedian(q.imag)
                ev.append((t,b,i,s,pw[i,s]-med,(Y[i,s]-(c if .7<abs(c)<1.3 else 1)*m).astype('c8'),N.astype('f4'),c))
pickle.dump(ev,open('fspec2.pkl','wb'));print(len(bad),len(ev),sum(len(v) for v in bad.values()))
