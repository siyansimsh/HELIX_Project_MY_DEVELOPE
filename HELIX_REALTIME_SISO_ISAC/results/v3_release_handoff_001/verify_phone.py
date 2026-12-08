"""Read-only verification of a completed phone retest; RF scope comes from the receipts."""
import argparse
import csv
import hashlib
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_bytes())


def verified(path, pin):
    data = path.read_bytes()
    assert (str(path),len(data),hashlib.sha256(data).hexdigest()) == (
        pin['path'],int(pin['size_bytes']),pin['sha256']), path
    return json.loads(data)


def verify(root, minimum, mode, correction):
    config, term = read(root/'TDM_CONFIG.json'), read(root/'TDM_RECEIPT.json')
    native = verified(root/'p3_run/P3_SESSION_RECEIPT.json',term['native'])
    assert config['mode']==native['mode']==term['mode']==mode
    assert term['run_id']==config['run_id']==native['run_id']
    assert native['rx_enabled_after']==term['rx_enabled_after']=='false' and not native['cleanup_error']
    assert term['status'] in ('STOPPED','COMPLETE') and not native['first_error'] and not term.get('first_error')
    assert config['polarity_enabled'] is correction and term['polarity_enabled'] is correction
    if mode=='OFFLINE_SHIM':
        emulator = read(root/'P3_EMULATOR_RECEIPT.json')
        assert not emulator['hardware_accessed'] and emulator['rf_operations']==0 and not emulator['rx_enabled_after']
        assert native['hardware_accessed']=='false'
    else:
        gate = verified(Path(config['boot_gate']['path']),config['boot_gate'])
        assert gate['verdict']=='PASS' and gate['boot_sha256']==native['boot_sha256_pinned']
        assert gate['session']==config['session_id'] and native['hardware_accessed']=='true'

    events = [read(p) for p in sorted((root/'events').glob('*.json'))]
    ledger = list(csv.DictReader((root/'RF_RESERVATIONS.tsv').read_text().splitlines(),delimiter='\t'))
    charges = {int(row['burst']):row for row in ledger}
    per_burst = term['polarity_bursts']
    assert len(per_burst)==len(ledger)==int(native['tx_reservations'])
    by_name = {e['name']:e for e in events if e['role'] in ('COMM','SENSE')}
    assert len(by_name)==len(per_burst)
    for row, reservation in zip(per_burst,ledger):
        burst, role, n = int(reservation['burst']), reservation['role'], int(reservation['copies'])
        assert (row['burst'],row['role'],row['windows'])==(burst,role,n)
        event = by_name[f'{role}_{burst:04d}']
        assert event['polarity']==row and event['polarity_enabled'] is correction
        signs = row['signed_mask'] or [0]*n
        assert len(signs)==n and set(signs)<=set((-1,0,1))
        assert [row[k] for k in ('positive','negative','undetermined')]==[signs.count(s) for s in (1,-1,0)]
        if role=='SENSE' and event['state']=='COMPLETE':
            meta = verified(root/'maps'/event['name']/'POLARITY.json',event['rd'])
            assert meta['correction_enabled'] is correction and meta.get('signed_mask')==row['signed_mask']
            assert 'original' in meta and ('corrected' in meta)==(correction and meta['quality']=='MAP')

    captures = list(root.glob('ingress/camera/tdm-phone-*/*/FRAME.json'))
    enc = root/'encoder'
    jobs = sorted(enc.glob('ENCODE_JOB_*.json'))
    deliveries = [e for e in events if e.get('delivery')=='FRAME_COMPLETE']
    assert len(captures)==len(jobs)==len(deliveries)==term['jpeg_frames']>=minimum
    assert len(list(root.glob('taken/tdm-phone-*/*.json')))==len(captures)
    assert len(jobs)==read(enc/'END.json')['generations']
    assert len(jobs)==len(list(enc.glob('generation_*')))
    sources = set(captures)
    retired = {p['path']:p for journal in (root/'retired').glob('*.json') for p in read(journal)['payloads']}
    received = set()
    for generation,job in enumerate(jobs):
        folder = enc/f'generation_{generation:08d}'
        assert job==enc/f'ENCODE_JOB_{generation:08d}.json'
        req = read(folder/'RING_REQUEST.json')
        rel = read(folder/'WORKER_RELEASE.json')
        assert read(folder/'RING_RELEASE.json')==rel
        assert (req['generation'],req['slot'])==(rel['generation'],rel['slot'])==(generation,generation%2)
        verified(folder/'WORKER_CONFIG.json',req['config'])
        exited = (folder/'WORKER_EXIT.json').read_bytes()
        assert req['config']['sha256']==rel['config_sha256'] and rel['exit_sha256']==hashlib.sha256(exited).hexdigest()
        assert json.loads(exited)['status']=='COMPLETE' and rel['accepted_count']==json.loads(exited)['accepted_count']==1
        audit = read(folder/'RELEASE_WAIT.json')
        assert audit['status']=='VERIFIED' and audit['observed_generation']==generation
        tx = read(job)['job']['frame']
        frame_path = Path(tx['receipt']['path'])
        assert frame_path in sources
        sources.remove(frame_path)
        frame = verified(frame_path,tx['receipt'])
        ack = read(root/'taken'/tx['source_id']/f"{frame['camera_frame_id']:016d}.json")
        assert ack['run_id']==config['run_id'] and ack['source_id']==tx['source_id']==frame['source_id']
        assert ack['camera_frame_id']==frame['camera_frame_id'] and frame['frame_id']==tx['frame_id']
        assert frame['frame_id'] not in received
        received.add(frame['frame_id'])
        chunks = sorted((e for e in events if e['role']=='COMM' and e['frame_id']==tx['frame_id']),key=lambda e:e['chunk'])
        assert [e['chunk'] for e in chunks]==list(range(len(frame['transport_blocks'])))
        assert all(e['crc'] is True for e in chunks)
        for e in chunks:
            burst=e['polarity']['burst']
            job_bytes=(root/f'JOB_{burst}.json').read_bytes()
            assert charges[burst]['job_sha256']==hashlib.sha256(job_bytes).hexdigest()
            binding = json.loads(job_bytes)
            verified(job,binding['encoded'])
            assert binding['chunk']==e['chunk']
        last = chunks[-1]
        assert last['delivery']=='FRAME_COMPLETE'
        assert ack['jpeg_sha256']==tx['jpeg_sha256']==frame['jpeg_sha256']==last['frame']['sha256']
        jpeg_path=Path(last['frame']['path'])
        if jpeg_path.is_file():
            assert hashlib.sha256(jpeg_path.read_bytes()).hexdigest()==last['frame']['sha256']
        else:
            assert last['frame']==retired[str(jpeg_path)]
    assert not sources and len(received)==len(captures)
    return dict(status='PASS',scope=mode,run_id=config['run_id'],jpeg=len(jobs),comm=len([r for r in ledger if r['role']=='COMM']),
                polarity_enabled=correction,polarity_bursts=len(per_burst),end=term['end_reason'],
                rx_enabled_after=False,cleanup_error='',rf_operations=0 if mode=='OFFLINE_SHIM' else None)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('session',type=Path)
    parser.add_argument('--minimum',type=int,default=10)
    parser.add_argument('--mode',choices=['OFFLINE_SHIM','PHYSICAL_CONDUCTED'],default='OFFLINE_SHIM')
    parser.add_argument('--polarity-correct',action='store_true')
    args=parser.parse_args()
    print(json.dumps(verify(args.session.resolve(),args.minimum,args.mode,args.polarity_correct),indent=2))
