"""Audit all published shim events, verified generation contents, source order and STOP limits."""
import hashlib
import json
from pathlib import Path
import zipfile
import demo
from controller import checked,load,descriptor
from validate import verify
D=Path(__file__).resolve().parent

def digest(buf):return hashlib.sha256(buf).hexdigest()

def inspect_proof(path):
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None
        commit=json.loads(archive.read('COMMIT.json'))
        ack=json.loads(archive.read('ACK.json'))
        for key,pin in commit['payload_inventory'].items():
            buf=archive.read(key)
            assert len(buf)==pin['size_bytes'] and digest(buf)==pin['sha256']
        assert ack['ordinal']==commit['ordinal'] and ack['decision']=='ACCEPT'
        assert digest(archive.read('COMMIT.json'))==ack['commit']['sha256']
        assert digest(archive.read('REQUEST.json'))==commit['request_sha256']==ack['request_sha256']
        assert digest(archive.read('DONE.json'))==commit['done_sha256']==ack['done_sha256']
        assert json.loads(archive.read('DONE.json'))['status']=='JOB_DECODE_PASS'
        return commit

def validate(root):
    report=verify(root)
    publications=load(checked(load(root/'TDM_RECEIPT.json')['publications']))['events']
    last=''; proofs=[]
    for event in publications:
        if event['role']!='COMM':continue
        record=load(root/'events'/f"{event['number']:04d}.json")
        proof=checked(record['decoder_proof'])
        commit=inspect_proof(proof)
        assert commit['previous_commit_sha256']==last and commit['ordinal']==len(proofs)
        with zipfile.ZipFile(proof) as z:last=digest(z.read('COMMIT.json'))
        assert commit['result']['tb_sha256']==record['rx_tb_sha'] and commit['result']['crc_pass']
        assert commit['result']['jpeg_sha256']==record['frame']['sha256']
        proofs.append(dict(ordinal=commit['ordinal'],bytes=proof.stat().st_size,sha256=record['decoder_proof']['sha256']))
    assert report['jpeg']==report['maps']==len(proofs)==30 and report['seen_done32']==540
    ready=load(root/'CAMERA_READY.json')
    frames=sorted((root/'ingress').rglob('tdm-file-producer/*/FRAME.json'))
    taken=[load(p) for p in sorted((root/'taken').glob('*.json'))]
    assert len(frames)==len(taken)==30
    end=ready['issued_ns']
    for p,ack in zip(frames,taken):
        item=load(p)
        assert ack['jpeg_sha256']==item['jpeg_sha256'] and end<=item['host_received_monotonic_ns']<=ack['taken_ns']
        end=ack['taken_ns']
    assert load(root/'ingress/RECEIPT.json')['camera']['dropped_before_tx']==0
    return dict(verification=report,validated_decoder_proofs=proofs,camera=30)

if __name__=='__main__':
    (D/'CHECK.json').write_text(json.dumps(validate(D/'qualified/session'),indent=2)+'\n')
