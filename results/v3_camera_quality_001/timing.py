from pathlib import Path
import json
import numpy as np
R=Path('/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results')
W=Path(__file__).resolve().parent
def stat(xs):
 a=np.array(xs);return dict(n=len(a),mean=float(np.mean(a)),median=float(np.median(a)),p95=float(np.percentile(a,95)),min=float(min(a)),max=float(max(a)))
def dur(span):return (span['end_ns']-span['start_ns'])*1e-9
out={}
for name in ['tdm23_20261207_230824','tdm3_phone_role_20261208_150124']:
 d=R/name; rr=[json.loads(l) for l in (d/'HOST_TIMES.jsonl').open()]; spans={(r['burst'],r['phase']):r for r in rr if r['kind']=='span' and r['phase']=='COMM.native_handoff'}
 pubs=json.loads((d/'PUBLICATIONS.json').read_text())['events'];times=[];per=[];starts=[];natives=[];tails=[];enc=[];wait=[];decs=[];pair_extra=[];ws=[];fbytes=[]
 for p in pubs:
    if p['role']!='COMM':continue
    e=json.loads((d/'events'/f"{p['number']:04d}.json").read_text()); assert e['delivery']=='FRAME_COMPLETE' and e['crc'] and e['chunks']==1
    b=int(e['name'].split('_')[-1]);s=spans[b,'COMM.native_handoff']; st=s['start_ns'];pn=p['published_ns']
    if times: wait.append((pn-times[-1])*1e-9)
    times.append(pn)
    per.append((pn-st)*1e-9);natives.append(dur(s));tails.append((pn-s['end_ns'])*1e-9);starts.append(b)
    c=s['cycle']
    cs=[a for a in rr if a['kind']=='span' and a['burst']==b]
    # Host may perform retention + book-keeping after publication; end of current outer cycle is traceable.
    cycle=next(a for a in rr if a['kind']=='span' and a['phase']=='cycle' and a['cycle']==c)
    pair_extra.append((cycle['end_ns']-pn)*1e-9)
    decs.append(sum(dur(a) for a in cs if a['phase'] in ('decoder.source_verify','decoder.slot_prepare_publish','decoder.wait_validate_ack','decoder.worker_receipt','decoder.seal_generation')))
    event=next(a for a in rr if a['kind']=='worker_clock' and a['burst']==b)
    ev={z['label']:int(z['monotonic_ns']) for z in event['worker']['events']}
    ws.append((ev['job.end']-ev['job.begin'])*1e-9)
    fbytes.append(e['frame']['size_bytes'])
 enc=[json.loads(f.read_text()) for f in sorted((d/'encode_times').glob('*.json'))]
 assert all(f['tbs']==1 for f in enc)
 # Two initial publications excluded from warm service spans as in the V2.3 report; intervals ending in frame 3 onwards.
 vals=dict(warm_jpeg_publication_interval_s=stat(wait[1:]),warm_COMM_submit_start_to_publication_s=stat(per[2:]),warm_native_handoff_s=stat(natives[2:]),warm_post_handoff_to_pub_s=stat(tails[2:]),warm_pub_to_cycle_end_s=stat(pair_extra[2:]),warm_COMM_submit_to_cycle_end_s=stat((np.array(per)+np.array(pair_extra))[2:]),warm_decoder_steps_no_group_commit_s=stat(decs[2:]),warm_worker_job_s=stat(ws[2:]),warm_encode_single_frame_s=stat([dur(a) for a in enc[2:]]),jpeg_bytes=stat(fbytes),comm_bursts=starts,total_complete=len(times))
 out[name]=vals
 print(name,[(k,(v['n'],round(v['mean'],4),round(v['p95'],4))) for k,v in vals.items() if isinstance(v,dict)])
(W/'timing.json').write_text(json.dumps(out,indent=2))
