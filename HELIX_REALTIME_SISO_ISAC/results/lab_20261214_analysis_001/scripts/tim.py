import json,collections,glob,numpy as np
S={'1209 boot1':'tdm3_phone_day_p3_lab_20261209_P3PDUA_boot1_1796814906699787335','1209 boot2':'tdm3_phone_day_p3_lab_20261209_P3PDUA_boot2_1796815572549795194','1210 A2':'tdm3_phone_day_p3_lab_20261210_P3PDUA_A2_boot1_1796900310746324879','1214 OTA BOOT02':'tdm3_ota_demo_p3_lab_20261214_P3PDUA_boot2_1797259094404322939'}
T={}
for n,d in S.items():
    r='results/'+d;c=json.load(open(r+'/TDM_CONFIG.json'));t=json.load(open(r+'/TIMING.json'))
    L=[json.loads(l) for l in open(r+'/HOST_TIMES.jsonl')]
    sp=collections.defaultdict(list);fs=collections.defaultdict(list)
    for j in L:
        if 'end_ns' not in j: continue
        if j['cycle']<3:continue
        e=(j['end_ns']-j['start_ns'])/1e6
        (sp if j['kind']=='span' else fs if j['kind']=='python_fsync' else collections.defaultdict(list))[j['phase']].append(e)
    nc=len(sp['cycle']);T[n]={k:sum(v)/nc for k,v in sp.items()};T[n]['_n']=nc;T[n]['_fsync all']=sum(sum(v) for v in fs.values())/nc
    allf=np.concatenate([v for v in fs.values()]);T[n]['_fsync med ms']=np.median(allf);T[n]['_fsync n/cycle']=len(allf)/nc
    ns=[]
    for l in open(r+'/native_sync.tsv'):
        a=l.split('\t')
        if len(a)==4:ns.append((int(a[1])-int(a[0]))/1e6)
    T[n]['_native fsync/cycle']=sum(ns)/nc;T[n]['_native fsync med']=np.median(ns)
    la=[float(json.loads(l)['loadavg'][0]) for l in open(r+'/SYSTEM.jsonl')];T[n]['_loadavg']=np.median(la)
    E=[json.load(open(f)) for f in sorted(glob.glob(r+'/events/*.json'))];sz=[e['frame']['size_bytes'] for e in E if e.get('role')=='COMM' and e.get('frame')]
    print(n,{k:c.get(k) for k in('sense_every','camera_profile')},c['limits'],'cycle mean',t['cycle_s'],'jpeg int',t['jpeg_interval_s'],'age',round(float(np.mean(t['jpeg_ingress_to_publication_s'])),3),'med jpeg B',np.median(sz))
K=sorted({k for v in T.values() for k in v},key=lambda k:-T['1214 OTA BOOT02'].get(k,0))
print('%-34s'%'ms per cycle',*['%16s'%n for n in T])
for k in K:print('%-34s'%k,*['%16.1f'%T[n].get(k,0) for n in T])
# interval with and without DEGRADED COMM
r='results/'+S['1214 OTA BOOT02'];E=[e for e in json.load(open(r+'/PUBLICATIONS.json'))['events'] if e['role']=='COMM'];c=np.diff([e['published_ns'] for e in E])/1e9
ok=[c[i] for i in range(1,len(c)) if E[i]['state']=='COMPLETE' and E[i+1]['state']=='COMPLETE'];print('BOOT02 COMM->COMM all',len(c),c[1:].mean(),'both complete',len(ok),np.mean(ok),np.percentile(ok,95))
