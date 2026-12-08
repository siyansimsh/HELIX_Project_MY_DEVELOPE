"""Compare the first 30 CRC-valid phone JPEG publications using their Host monotonic clocks."""
import argparse
import hashlib
import json
from pathlib import Path
from statistics import mean


def read(path):
    return json.loads(path.read_bytes())


def pin(path):
    return dict(name=path.name, sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def distribution(seconds):
    values=sorted(seconds)
    rank=.95*(len(values)-1)
    i=int(rank)
    p95=values[i]+(rank-i)*(values[min(i+1,len(values)-1)]-values[i])
    return dict(n=len(values),mean=mean(values),p95=p95,max=values[-1])


def measure(root):
    cfg=read(root/'TDM_CONFIG.json')
    term=read(root/'TDM_RECEIPT.json')
    radio=read(root/'P3_EMULATOR_RECEIPT.json')
    if (cfg['mode']!='OFFLINE_SHIM' or radio['hardware_accessed'] or radio['rf_operations'] or
            radio['rx_enabled_after'] or term['status']=='FAULT'):
        raise ValueError('expected a terminal, zero RF rehearsal')
    ingress={}
    for path in (root/'ingress').glob('**/tdm-phone-*/*/FRAME.json'):
        row=read(path)
        if row['frame_id'] in ingress:raise ValueError('duplicate wire frame ID')
        ingress[row['frame_id']]=row
    frames=[]
    replaced={int(path.stem.split('_')[-1]) for path in (root/'retired').glob('ingress_*.json')}
    ledger=root/'REPLACED.jsonl'
    if ledger.exists():
        for line in ledger.read_bytes().splitlines():
            entry=json.loads(line)
            fid=entry['frame_id']
            if fid in ingress or fid in replaced or entry['replaced_ns'] < entry['host_received_monotonic_ns']:
                raise ValueError('invalid replacement identity')
            spool=root/'ingress/camera'/entry['source_id']/f"{entry['camera_frame_id']:016d}"
            if spool.exists():
                raise ValueError('replaced JPEG has a spool')
            replaced.add(fid)
            ingress[fid]=entry
    last=term.get('pending_at_stop')
    if last:
        if last['frame_id'] in ingress:raise ValueError('pending frame already consumed')
        source, name=last['source_id'], f"{last['camera_frame_id']:016d}"
        if (root/'ingress/camera'/source/name).exists() or (root/'taken'/source/(name+'.json')).exists():
            raise ValueError('unclaimed tail has encoder evidence')
        ingress[last['frame_id']]=last
    if len(replaced)!=term.get('replaced_before_taken',0):raise ValueError('replacement census')
    for row in read(root/'PUBLICATIONS.json')['events']:
        if row['role']!='COMM':continue
        event=read(root/'events'/f"{row['number']:04d}.json")
        if event.get('delivery')!='FRAME_COMPLETE':continue
        fid=event['frame_id']
        rec=ingress[fid]
        camera=rec['camera_frame_id']
        ack=read(root/'taken'/rec['source_id']/f'{camera:016d}.json')
        if not (event['crc'] and fid not in replaced and ack['source_id']==rec['source_id'] and
                ack['run_id']==cfg['run_id'] and ack['camera_frame_id']==camera and
                ack['jpeg_sha256']==rec['jpeg_sha256']==event['frame']['sha256'] and
                rec['host_received_monotonic_ns']<=ack['taken_ns']<=row['published_ns']):
            raise ValueError(f'identity/clock mismatch for {fid}')
        frames.append(dict(wire_id=fid,camera_id=camera,sha256=ack['jpeg_sha256'],
                           ingress_ns=rec['host_received_monotonic_ns'],taken_ns=ack['taken_ns'],
                           published_ns=row['published_ns']))
    for fid in replaced:
        rec=ingress[fid]
        if (root/'taken'/rec['source_id']/f"{rec['camera_frame_id']:016d}.json").exists():
            raise ValueError('retired a taken frame')
    sample=frames[:30]
    if len(sample)!=30:raise ValueError('requires 30 completed JPEGs')
    intervals=[(b['published_ns']-a['published_ns'])/1e9 for a,b in zip(sample,sample[1:])]
    ages=[(f['taken_ns']-f['ingress_ns'])/1e9 for f in sample]
    total=[(f['published_ns']-f['ingress_ns'])/1e9 for f in sample]
    base=next((p for p in root.resolve().parents if p.name=='results'),root.resolve().parent)
    return dict(session=str(root.resolve().relative_to(base)),run_id=cfg['run_id'],evidence=[pin(root/n) for n in
                ('TDM_CONFIG.json','TDM_RECEIPT.json','P3_EMULATOR_RECEIPT.json','PUBLICATIONS.json')],
                all_ingress=len(ingress),all_taken=len(list((root/'taken').glob('*/*.json'))),
                all_replaced=len(replaced),replaced_wire_ids=sorted(replaced),all_published=len(frames),all_onload=len(list((root/'display_loads').glob('*.json'))),
                degraded=term['degraded'],retention=cfg['keep'],rf_operations=radio['rf_operations'],
                ingress_to_publication_s=distribution(total),ingress_to_taken_s=distribution(ages),publication_interval_s=distribution(intervals),
                warm_ingress_to_taken_s=distribution(ages[2:]),warm_publication_interval_s=distribution(intervals[1:]),
                first_30=sample)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('old',type=Path)
    parser.add_argument('new',type=Path)
    parser.add_argument('--historical',type=Path,help='optional full-stack baseline recorded before the change')
    args=parser.parse_args()
    report=dict(scope='LOCALHOST_HTTPS_CHROME_FAKE_CAMERA_OFFLINE_SHIM',old=measure(args.old),new=measure(args.new))
    if args.historical:report['historical']=measure(args.historical)
    print(json.dumps(report,indent=2))
