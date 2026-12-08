"""Join Host age, native and product stages by CRC-valid JPEG identity (no timestamp pairing)."""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent/'demo_day_001'))
from compare import distribution, measure, read


def analyze(root):
    report = measure(root)
    cfg = read(root/'TDM_CONFIG.json')
    boot = root.parent/root.name.removeprefix('tdm3_phone_day_').rsplit('_',1)[0]
    test = read(boot/'OFFLINE_VERIFIED.json')
    if (test['run']!=root.name or test['status']!='PASS' or test['answers']!=8 or test['frames_requested']!=30 or
            cfg['sense_every']!=1 or cfg['camera_profile']['jpeg_tbs']!=1 or
            hashlib.sha256((boot/'SUMMARY.md').read_bytes()).hexdigest()!=test['summary_sha256']):
        raise ValueError('unexpected benchmark configuration')
    report.update(scenario=test['scenario'],sense_every=cfg['sense_every'],upload_period_s=cfg['upload_period_s'],
                  jpeg_tbs=cfg['camera_profile']['jpeg_tbs'],boot=boot.name,
                  rehearsal_sha256=hashlib.sha256((boot/'OFFLINE_VERIFIED.json').read_bytes()).hexdigest())
    frames = report.pop('first_30')
    clock = read(root/'INGRESS_PROFILE.json')
    submitted = {r['wire_id']:r for r in clock if r['operation']=='submit'}
    encoded = {r['frame_id']:r for r in (read(f) for f in (root/'encode_times').glob('*.json'))}
    products = {r['frame_id']:r for r in (read(f) for f in (root/'events').glob('*.json'))
                if r.get('delivery')=='FRAME_COMPLETE'}
    ingress = {r['frame_id']:r for r in (read(f) for f in (root/'ingress/camera').glob('*/*/FRAME.json'))}
    for e in products.values():
        src = ingress[e['frame_id']]
        if not (src['schema']=='HELIX_CAMERA_FRAME_V1' and e['chunks']==1 and e['crc'] is True and
                e['rx_tb_sha']==src['transport_blocks'][0]['sha256'] and
                e['frame']['sha256']==src['jpeg_sha256']==src['jpeg']['sha256']):
            raise ValueError('published TB or JPEG proof mismatch')
    split = collections.defaultdict(list)
    for f in frames:
        fid = f['wire_id']
        event = products[fid]
        burst = read(Path(event['receipt']['path']))
        if int(burst['burst'])!=int(event['name'].split('_')[-1]):
            raise ValueError('COMM burst identity')
        arrival = submitted[fid]['start_ns']
        points = [arrival, f['taken_ns'], encoded[fid]['end_ns'], int(burst['job_verify_start_ns']),
                  int(burst['capture_end_ns']), event['product_start_ns'], event['product_end_ns'], f['published_ns']]
        if points != sorted(points):
            raise ValueError(f'nonmonotonic split {fid}: {points}')
        for key, a, b in zip(('ingress_to_taken','taken_to_encoder_verified','wait_for_comm','comm',
                              'capture_to_product','decode_and_product','publish'),points,points[1:]):
            split[key].append((b-a)/1e9)
        split['total_age'].append((points[-1]-points[0])/1e9)
        f['ingress_entry_ns'] = arrival
    profile = {}
    for label, rows in [('submit',[r for r in clock if r['operation']=='submit']),
                        ('claim',[r for r in clock if r['operation']=='take_pending'])]:
        profile[label] = dict(calls=len(rows),wall_s=sum(r['end_ns']-r['start_ns'] for r in rows)/1e9)
        for key in ('disk_admit','sha_constructor','file_hash_and_read','payload_write','frame_receipt_write',
                    'payload_retire','replacement_ledger'):
            profile[label][key+'_s']=sum(r.get(key,0) for r in rows)/1e9
            profile[label][key+'_calls']=sum(r.get(key+'_calls',0) for r in rows)
    sync = [r for r in map(json.loads,(root/'HOST_TIMES.jsonl').read_text().splitlines())
            if r['kind']=='python_fsync' and Path(r['path']).is_relative_to(root.resolve()/'ingress/camera')]
    profile['spool_fsync'] = dict(calls=len(sync),thread_seconds=sum(r['end_ns']-r['start_ns'] for r in sync)/1e9)
    dec = collections.defaultdict(list)
    bursts = {int(products[f['wire_id']]['name'].split('_')[-1]) for f in frames}
    for row in map(json.loads,(root/'HOST_TIMES.jsonl').read_text().splitlines()):
        if row['kind']=='span' and row['burst'] in bursts and row['phase'] in (
                'decoder.source_verify','decoder.slot_prepare_publish','decoder.wait_validate_ack','jpeg.write_verify',
                'decoder.seal_generation','event.persist','latest.rename_and_sync'):
            dec[row['phase']].append((row['end_ns']-row['start_ns'])/1e9)
    report.update(common_clock_stages_s={k:distribution(v) for k,v in split.items()},
                  decoder_spans_s={k:distribution(v) for k,v in dec.items()},
                  ingress_work_full_session=profile,first_30=frames,verified_tb_and_jpeg=len(products))
    report['evidence'].extend(dict(name=n,sha256=hashlib.sha256((root/n).read_bytes()).hexdigest())
                              for n in ('INGRESS_PROFILE.json','HOST_TIMES.jsonl'))
    return report


def select(runs):
    history = Path(__file__).resolve().parent.parent/'demo_day_001/LATENCY.json'
    archived = read(history)
    reference = runs['fixed_wait']
    historical = {}
    for name in ('old','new'):
        past = archived[name]
        historical[name] = dict(run_id=past['run_id'],
            age_s=distribution([(f['published_ns']-f['ingress_ns'])/1e9 for f in past['first_30']]),
            interval_s=past['publication_interval_s'])
    limits = {k:1.05*min(reference['publication_interval_s'][k],historical['old']['interval_s'][k])
              for k in ('mean','p95')}
    for label, trial in runs.items():
        policy=label.split('_')[1]
        expected=.5 if policy=='wait' else float(policy)
        if trial['scenario']!=('old-camera' if policy=='wait' else 'normal') or trial['upload_period_s']!=expected:
            raise ValueError('benchmark label mismatch: '+label)
    choices = []
    for period in (.5,1.0,1.5):
        trial = runs['fixed_'+str(period)]
        age = trial['common_clock_stages_s']['total_age']
        trial['eligible'] = all(trial['publication_interval_s'][k] <= limits[k] and
            age[k] < reference['common_clock_stages_s']['total_age'][k] for k in ('mean','p95'))
        if trial['eligible']:
            choices.append((age['mean'],period))
    return dict(scope='OFFLINE_SHIM',historical=historical,historical_input_sha256=hashlib.sha256(history.read_bytes()).hexdigest(),
                maximum_interval_s=limits,recommended_period_s=min(choices)[1] if choices else None,runs=runs)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', nargs=2, action='append', required=True, metavar=('LABEL','SESSION'))
    p.add_argument('--sweep', action='store_true',help='apply the age and 5% interval criteria to the full matrix')
    a=p.parse_args()
    runs={label:analyze(Path(root)) for label,root in a.run}
    print(json.dumps(select(runs) if a.sweep else runs,indent=2))
