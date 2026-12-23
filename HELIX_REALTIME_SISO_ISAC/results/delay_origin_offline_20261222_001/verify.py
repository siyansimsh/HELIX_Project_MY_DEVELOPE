"""Check the emitted tables and source hashes. Does not estimate a channel."""
import gate as g
from gate import csv,P,sys,DIR,OTA,np,os
from collections import Counter,defaultdict
assert len(sys.argv)==2 and P(sys.argv[1]).name==sys.argv[1]
p=DIR/sys.argv[1]
def rows(n):return list(csv.DictReader((p/n).open(),delimiter='\t'))
def key(r):return r['group'],int(r['burst'])
sources=(p/'inputs.sha256').read_text().splitlines()
for line in sources:
    h,rel=line.split('  ',1)
    g.get(g.H.parent/rel,h)
B={key(r):r for r in rows('bursts.tsv')};W=defaultdict(list)
for r in rows('windows.tsv'):W[key(r)].append(r)
assert len(B)==426 and B.keys()==W.keys()
assert sum(len(v) for v in W.values())==23674
assert sum(int(b['unopened']) for b in B.values())==22
assert all(a['match']=='True' for a in rows('gate.tsv')) and len(rows('gate.tsv'))==64
pin={(r['group'],r['burst'],r['w']):r for r in rows('gate.tsv')}
for r in rows('comm.tsv'):
    t=pin[r['group'],r['burst'],r['w']]
    assert int(t['delta'])==int(r['delta_i'])
odd=[];dd=[];changes=Counter()
for k,w in W.items():
    a=B[k];n=len(w)
    assert n==int(a['used']) and n+int(a['unopened'])==int(a['requested'])
    assert int(a['even_n'])+int(a['odd_n'])==n
    assert all((r['split']=='odd')==(int(r['relative_slot'])%2==1) for r in w)
    med=np.median([float(r['peak_f']) for r in w])
    assert med==float(a['median_window'])
    for r in w:
        assert abs(float(r['peak_f'])-med-float(r['within']))<1e-10
        if r['peak_i']!=a['peak_i']:changes[k]+=1
        if r['split']=='odd':
            odd.append(r)
            assert abs(float(r['integer'])+int(a['origin_i'])-float(r['raw']))<1e-7
            dd.append(abs(float(r['fractional'])+float(a['origin_f'])-float(r['raw'])))
        else:assert not (r['integer'] or r['fractional'] or r['raw'])
    if k[1]>1:
        ref=B[k[0],k[1]-1]
        assert float(a['peak_f'])-float(ref['peak_f'])==float(a['delta_f'])
        assert int(a['peak_i'])-int(ref['peak_i'])==int(a['delta_i'])
assert len(odd)==11835 and max(dd)<.00007
T=rows('target_power.tsv')
assert len(T)==1380
maps=np.load(p/'rd.npz')
for s,n in zip(OTA,[113,116,116]):
    for subset in ['odd','full']:
        both=[]
        for method in ['integer','fractional']:
            v=[r for r in T if r['group']==s and r['subset']==subset and r['method']==method]
            assert len(v)==n and len(set(map(key,v)))==n and all(len(W[key(r)])==64 for r in v)
            a=maps[f'{s}_{subset}_{method}']
            m=len(a)//2
            assert abs(a[m+np.array([-2,-1,1,2]),12].sum()/np.mean([float(r['zero']) for r in v])-1)<1e-12
            both.append([float(r['all_range']) for r in v])
        assert np.max(abs(np.array(both[0])/both[1]-1))<1e-11
print('PASS sources',len(sources),'bursts',len(B),'windows',sum(map(len,W.values())),'test',len(odd),'max shift closure',max(dd))
print('integer changes',changes)
print('nice',os.nice(0),'current threads',len(os.listdir('/proc/self/task')))

