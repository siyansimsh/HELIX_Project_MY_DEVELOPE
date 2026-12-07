"""Validate retained and summarized bursts without a board, decoder rerun or file deletion."""
from collections import defaultdict
from pathlib import Path
import argparse
import hashlib
import zipfile

from base import D
from packed import Packed
from controller import load,descriptor,checked
from helix_isac.communication.encoder_session import validate_encoded_job
from helix_isac.storage import atomic_json


def verify(root):
    t=load(root/'TDM_RECEIPT.json')
    cfg=load(root/'TDM_CONFIG.json')
    events=[load(p) for p in sorted((root/'events').glob('*.json'),key=lambda p:int(p.stem))]
    sense=[e for e in events if e['role']=='SENSE']
    comm=[e for e in events if e['role']=='COMM']
    frames=list(dict.fromkeys(e['frame_id'] for e in comm))
    hot={e['name'] for e in sense[-cfg['keep']:] + [e for e in comm if e['frame_id'] in frames[-cfg['keep']:]]}
    old={}
    for path in (root/'retired').glob('*.json'):
        for pin in load(path)['payloads']:
            assert not Path(pin['path']).exists(),pin['path']
            old[pin['path']]=pin
    witness=load(root/'P3_EMULATOR_RECEIPT.json')['synthetic_window_witness']
    counts=defaultdict(int)
    for e in sense+comm:
        burst=checked(e['receipt']);census=load(checked(e['window_census']))
        b=load(burst);idx=load(burst.parent/'Grid.index.json')
        assert descriptor(burst.parent/'Grid.index.json')['sha256']==b['grid_index']['sha256']
        assert int(b['done32_after'])-int(b['done32_before'])==int(b['replay_copies'])
        assert int(b['lost_before'])==int(b['lost_after'])==0 and int(b['stamp_pops'])==int(census['stamp_count'])
        raw=burst.parent/'raw/iq.bin'
        if e['name'] in hot:
            pack=Packed(burst.parent)
            assert len(pack.rows)==int(census['raw_count'])
            if e['role']=='COMM' and e.get('crc'):
                job=load(checked(dict(b['job'],size_bytes=int(b['job']['size_bytes']))))
                validate_encoded_job(checked(job['encoded']))
                with zipfile.ZipFile(checked(e['decoder_proof'])) as z:assert z.testzip() is None
                checked(e['frame'])
            if e['role']=='SENSE' and e['state']=='COMPLETE':
                meta=load(checked(e['rd']))
                checked(meta['original']['array'])
            counts['hot_bursts']+=1
        else:
            assert old[str(raw)]['sha256']==idx['container']['sha256'] and not raw.exists()
            if 'decoder_proof' in e:
                archive=old[e['decoder_proof']['path']]
                assert archive['sha256']==e['decoder_proof']['sha256']
                assert all(name in archive['archived_receipts'] for name in ('REQUEST.json','COMMIT.json','ACK.json','DONE.json'))
            counts['summarized_bursts']+=1
        for row in idx['rows']:
            if int(census['missing_iq']):
                assert 'stamp' not in row and row['pairing']=='UNASSIGNED'
                counts['unassigned_raw']+=1
            else:
                stamp=row['stamp'];oracle=witness[str(int(stamp['seq']))]
                assert int(stamp['tick'])==oracle['tick'] and row['raw']['sha256']==oracle['raw_sha256']
                counts['paired_sha_tick_seq']+=1
    generations=sorted((root/'encoder').glob('generation_*'))
    for gen in generations:
        release=gen/'RING_RELEASE.json'
        if not release.is_file():continue  # A frame interrupted during cleanup has no release.
        n=int(gen.name.split('_')[-1]);req=load(gen/'RING_REQUEST.json');rel=load(release)
        assert req['generation']==rel['generation']==n and req['slot']==rel['slot']==n%2
        assert checked(req['config'])==gen/'WORKER_CONFIG.json' and rel['config_sha256']==req['config']['sha256']
        assert rel['exit_sha256']==descriptor(gen/'WORKER_EXIT.json')['sha256']
        counts['encoder_generations_released']+=1
    assert len(list((root/'encoder').glob('REQUEST_*.json')))==2 and len(list((root/'encoder').glob('RELEASE_*.json')))==2
    assert len(hot)==counts['hot_bursts'] and t['retired_payloads']==len(old)
    assert len(list((root/'authorizations').glob('*.json')))>=3
    assert len([e for e in sense+comm if e['state']=='DEGRADED'])==3
    return dict(status='PASS',scope='LOCALHOST_SHIM',terminal=descriptor(root/'TDM_RECEIPT.json'),
                keep=cfg['keep'],retired_payloads=len(old),counters=dict(counts))

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('root',type=Path)
    root=ap.parse_args().root.resolve()
    atomic_json(root/'RETENTION_VERIFY.json',verify(root))
