import json,glob,collections,numpy as np
S={'1209 boot1':'tdm3_phone_day_p3_lab_20261209_P3PDUA_boot1_1796814906699787335','1209 boot2':'tdm3_phone_day_p3_lab_20261209_P3PDUA_boot2_1796815572549795194','1210 A2':'tdm3_phone_day_p3_lab_20261210_P3PDUA_A2_boot1_1796900310746324879','1214 BOOT02':'tdm3_ota_demo_p3_lab_20261214_P3PDUA_boot2_1797259094404322939'}
out={}
for n,d in S.items():
    r='results/'+d
    sp=[];fs=[]
    for l in open(r+'/HOST_TIMES.jsonl'):
        j=json.loads(l)
        if 'end_ns' in j:(sp if j['kind']=='span' else fs).append(j)
    for l in open(r+'/native_sync.tsv'):
        a=l.rstrip().split('\t')
        if len(a)==4:fs.append(dict(start_ns=int(a[0]),end_ns=int(a[1]),native=1))
    cyc={j['cycle']:(j['start_ns'],j['end_ns']) for j in sp if j['phase']=='cycle' and j['cycle']>=3}
    # exclusive chain: priority attribution over each cycle's wall time
    pri=['SENSE.native_handoff','COMM.native_handoff','rd.verify_compute_save','encoder.wait_verify_ack','encoder.overlapped_handoff','decoder.wait_validate_ack','decoder.slot_prepare_publish','comm.verify_group_commit','ipc.group_commit','event.persist','latest.rename_and_sync','encoder.join']
    acc=collections.Counter();tot=0;io=0
    by=collections.defaultdict(list)
    for j in sp: by[j['cycle']].append(j)
    fa=np.array(sorted((f['start_ns'],f['end_ns']) for f in fs))
    for c,(a,b) in cyc.items():
        t=np.arange(a,b,1_000_000);lab=np.full(len(t),'unattributed',dtype=object)
        for p in reversed(pri):
            for j in by[c]:
                if j['phase']==p:lab[(t>=j['start_ns'])&(t<j['end_ns'])]=p
        acc.update(lab.tolist());tot+=len(t)
        m=np.zeros(len(t),bool)
        for s,e in fa[(fa[:,1]>a)&(fa[:,0]<b)]:m|=(t>=s)&(t<e)
        io+=m.sum()
    N=len(cyc);out[n]=dict(cycles=N,cycle_ms=tot/N,any_fsync_active_ms=io/N,wall_ms={k:v/N for k,v in acc.items()})
    if 'BOOT02' in n or 'A2' in n:
        full=[];short=[]
        for j in sp:
            if j['phase']=='SENSE.native_handoff' and j['cycle']>=3:
                w=glob.glob(r+f"/p3_run/Burst_{j['burst']}/WINDOWS.json")
                if not w:continue
                w=json.load(open(w[0]));(full if len(w['stamps'] or [])==int(w['requested'])==int(w['raw_count']) else short).append((j['end_ns']-j['start_ns'])/1e6)
        out[n]['sense_native_complete_ms']=[len(full),float(np.mean(full)),float(np.median(full))];out[n]['sense_native_short_ms']=[len(short),float(np.mean(short)) if short else None,float(np.median(short)) if short else None]
        rd=[(j['end_ns']-j['start_ns'])/1e6 for j in sp if j['phase']=='rd.verify_compute_save' and j['cycle']>=3];out[n]['rd_ms']=[len(rd),float(np.mean(rd)),float(np.median(rd))]
json.dump(out,open('/tmp/claude-1000/s/939475947365/scratchpad/crit.json','w'),indent=1)
K=sorted({k for v in out.values() for k in v['wall_ms']},key=lambda k:-out['1214 BOOT02']['wall_ms'].get(k,0))
for k in ['cycles','cycle_ms','any_fsync_active_ms']:print('%-32s'%k,*['%12.0f'%v[k] for v in out.values()])
for k in K:print('%-32s'%k,*['%12.0f'%v['wall_ms'].get(k,0) for v in out.values()])
for n in out:print(n,{k:v for k,v in out[n].items() if 'sense' in k or k=='rd_ms'})
