"""Regress STOP while decoding, a missing SENSE window and rejection of damaged worker evidence."""
from pathlib import Path
from types import SimpleNamespace
import json
import os
import subprocess
import sys
import tempfile
import time
import demo
from controller import descriptor, load, atomic_json
from proof import seal

D=Path(__file__).resolve().parent


def run(label, stop):
    root=D/'fault_cases'/label
    paths=sorted((D.parent/'demo_prep_002/mixed30_final/fixtures').glob('*.jpg'))[:3]
    args=[sys.executable,'-B',D/'demo.py',root,'--cycles','3','--max-seconds','100']
    if not stop:args.extend(['--miss-slot','8'])
    for p in paths:args.extend(['--jpeg',p])
    log=D/'fault_cases'/f'{label}.log'
    with log.open('x') as out:
        proc=subprocess.Popen(args,stdout=out,stderr=subprocess.STDOUT)
        try:
            if stop:
                end=time.monotonic()+90
                while not (root/'p3_run/Burst_2/BURST.json').exists():
                    if proc.poll() is not None or time.monotonic()>end:raise ValueError('missing COMM handoff')
                    time.sleep(.002)
                (root/'STOP_REQUEST.json').touch()
            rc=proc.wait(timeout=140)
        finally:
            if proc.poll() is None:
                (root/'STOP_REQUEST.json').touch();proc.wait(timeout=70)
    t=load(root/'TDM_RECEIPT.json');native=load(root/'p3_run/P3_SESSION_RECEIPT.json')
    assert rc==0 and native['rx_enabled_after']=='false' and not native['cleanup_error']
    if stop:assert t['end_reason']=='OPERATOR_STOP' and len(load(root/'P3_EMULATOR_RECEIPT.json')['tx'])==2
    else:
        assert t['partial_bursts']==1 and t['rd_maps']==t['jpeg_frames']==3
        first=load(root/'p3_run/Burst_1/BURST.json')
        assert first['status']=='PARTIAL' and int(first['drain_received'])==15
    return dict(end=t['end_reason'],rd=t['rd_maps'],jpeg=t['jpeg_frames'],partial=t['partial_bursts'],rx_closed=True,
                native_pin=descriptor(root/'p3_run/P3_SESSION_RECEIPT.json'))


def corrupt():
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder);slot=root/'slot';slot.mkdir()
        payload=slot/'staged';payload.write_bytes(b'expected')
        req=root/'REQUEST.json';req.write_text('{}')
        done=slot/'DONE.json';done.write_text('{}')
        commit=slot/'COMMIT.json'
        atomic_json(commit,dict(ordinal=0,done_sha256=descriptor(done)['sha256'],payload_inventory={'staged':descriptor(payload)}))
        ack=slot/'ACK.json';atomic_json(ack,dict(commit=descriptor(commit),request_sha256=descriptor(req)['sha256']))
        fake=SimpleNamespace(slot_count=2,slot_state={0:dict(commit=descriptor(commit),request=descriptor(req),done=descriptor(done))},
                             ack_path=lambda _:ack,slot_root=lambda _:slot)
        payload.write_bytes(b'corrupt!')
        try:seal(fake,0,root/'proofs')
        except ValueError as ex:
            assert not (root/'proofs/0000.zip').exists()
            return str(ex)
        raise AssertionError('changed worker payload was accepted')

if __name__=='__main__':
    out=D/'fault_cases'
    out.mkdir(exist_ok=False)
    atomic_json(out/'CHECK.json',dict(corruption=corrupt(),partial=run('partial',False),stop=run('stop',True)))
