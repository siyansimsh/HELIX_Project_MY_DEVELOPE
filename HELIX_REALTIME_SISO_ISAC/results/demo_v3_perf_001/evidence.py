"""Independent checks for a normal 30-cycle run, including payloads retired after K."""
import json
import sys
from pathlib import Path
import zipfile

D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'demo_prep_003'))
from base import v23
from controller import checked,load,descriptor
from helix_isac.communication.encoder_session import validate_encoded_job

def verify(root):
    cfg=load(root/'TDM_CONFIG.json')
    events=[load(p) for p in sorted((root/'events').glob('*.json'))]
    keep=cfg['keep']
    witness=load(root/'P3_EMULATOR_RECEIPT.json')['synthetic_window_witness']
    retired={}
    for file in (root/'retired').glob('*.json'):
        for pin in load(file)['payloads']:
            assert not Path(pin['path']).exists()
            retired[pin['path']]=pin
    def matches(pin):
        pin=dict(pin,size_bytes=int(pin['size_bytes']))
        if Path(pin['path']).is_file():return checked(pin)
        cached=retired[pin['path']]
        assert cached['sha256']==pin['sha256'] and cached['size_bytes']==pin['size_bytes']
    counts=dict(stamps_raw=0,rd=0,jpeg_crc=0,generations=0,retired_sha=len(retired))
    previous=0
    for event in events:
        role=event['role']
        if role not in ('SENSE','COMM'):continue
        rec=load(checked(event['receipt']))
        num=int(rec['burst'])
        assert role==rec['role'] and rec['status']=='COMPLETE' and int(rec['lost_after'])==0
        n=16 if role=='SENSE' else 2
        assert int(rec['done32_before'])==previous and int(rec['done32_after'])==previous+n
        previous+=n
        census=load(checked(event['window_census']))
        folder=Path(event['receipt']['path']).parent
        rows=load(folder/'Grid.index.json')
        assert int(census['stamp_count'])==int(census['raw_count'])==len(rows['rows'])==n
        matches(rows['container'])
        for row in rows['rows']:
            s=row['stamp'];observed=witness[str(int(s['seq']))]
            assert observed['tick']==int(s['tick']) and observed['raw_sha256']==row['raw']['sha256']
            counts['stamps_raw']+=1
        if role=='SENSE':
            meta=load(checked(event['rd']))
            matches(meta['original']['array'])
            counts['rd']+=1
        else:
            assert event['crc'] is True and event['delivery']=='FRAME_COMPLETE'
            matches(event['frame']);p=matches(event['decoder_proof'])
            if p:
                with zipfile.ZipFile(p) as archive:assert archive.testzip() is None
            else:
                assert {'REQUEST.json','COMMIT.json','DONE.json','ACK.json'}<=retired[event['decoder_proof']['path']]['archived_receipts'].keys()
            counts['jpeg_crc']+=1
    for gen in sorted((root/'encoder').glob('generation_*/RING_RELEASE.json')):
        rel=load(gen);req=load(gen.parent/'RING_REQUEST.json')
        number=rel['generation']
        assert number==req['generation'] and rel['slot']==number%2==req['slot']
        assert req['config']['sha256']==rel['config_sha256']==descriptor(gen.parent/'WORKER_CONFIG.json')['sha256']
        assert rel['exit_sha256']==descriptor(gen.parent/'WORKER_EXIT.json')['sha256']
        if number>=30-keep:validate_encoded_job(root/'encoder'/f'ENCODE_JOB_{number:08d}.json')
        counts['generations']+=1
    assert counts['generations']==counts['jpeg_crc']==30
    assert counts['stamps_raw']==previous and counts['rd']>=30
    term=load(root/'TDM_RECEIPT.json')
    assert term['retired_payloads']==len(retired) and term['rx_enabled_after']=='false'
    return dict(status='PASS',checks=counts,root=str(root))

if __name__=='__main__':
    p=Path(sys.argv[1]).resolve()
    (p.parent/'EVIDENCE.json').write_text(json.dumps(verify(p),indent=2)+'\n')
