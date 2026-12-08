"""Loopback fault injection of the historical over-quota SENSE ordinal; native is unmodified."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from threading import Event
import time
from unittest.mock import patch
from urllib.request import Request, urlopen

import demo
from base import R
from controller import atomic_json, descriptor, load
from producer import send


def dashboard_stop(root):
    origin = load(root/'DASHBOARD.json')['origin']
    with urlopen(Request(origin+'/api/stop',data=b'',headers={'Origin':origin}),timeout=4) as response:
        assert response.status==200


def hold_comm_receipt(root):
    """Delay Host observation of the first real COMM receipt and inspect preparation of SENSE."""
    received, planned, release = Event(), Event(), Event()
    observed = {}

    class DelayedReceipt(demo.Radio):
        def poll_receipt(self,path):
            if path.name=='CAPTURE.ready.json' and path.exists() and not release.is_set():
                received.set()
                return False
            return super().poll_receipt(path)

        def prepare_job(self,index,role,wave,**binding):
            job=super().prepare_job(index,role,wave,**binding)
            if role=='SENSE' and index==self.index+2:
                observed.update(index=index,prepared_ns=time.monotonic_ns())
                planned.set()
            return job

    def operator():
        try:
            assert send(root,[R/'demo_prep_002/mixed30_final/fixtures/000.jpg'],interval=.06)==1
            assert received.wait(25) and planned.wait(5)
            index=observed['index']
            assert not (root/f'JOB_{index}.json').exists()
            observed['release_ns']=time.monotonic_ns()
        finally:release.set()
        for _ in range(500):
            if (root/'p3_run'/f'Burst_{index}'/'BURST.json').exists():break
            time.sleep(.05)
        assert load(root/f'JOB_{index}.json')['role']=='SENSE'
        assert load(root/'p3_run'/f'Burst_{index}'/'BURST.json')['role']=='SENSE'
        dashboard_stop(root)

    args=demo.parser().parse_args([str(root),'--port','0','--seconds','60'])
    with patch.object(demo,'Radio',DelayedReceipt),ThreadPoolExecutor(1) as pool:
        action=pool.submit(operator)
        result=demo.run(args)
        action.result()
    assert observed['prepared_ns']<observed['release_ns']
    assert result['end_reason']=='DASHBOARD_STOP' and result['jpeg_frames']==1 and result['rx_enabled_after']=='false'
    assert not load(root/'P3_EMULATOR_RECEIPT.json')['hardware_accessed']
    atomic_json(root/'VERIFIED.json',dict(scope='OFFLINE_SHIM_HOLD_COMM_RECEIPT',status='PASS',rf=0,
                next_sense=observed,terminal=descriptor(root/'TDM_RECEIPT.json')))


def run(root):
    seconds = 45

    class InjectExtraSense(demo.RoleBudget):
        def reason(self, state, role, count=1, protected_tbs=0):
            reason = super().reason(state, role, count, protected_tbs)
            if role=='SENSE' and reason=='SENSE_QUOTA_EXHAUSTED' and self.issued[role]==seconds:
                return None  # Only the old Host's decision to send one extra JOB is injected.
            return reason

    def operator():
        log = root/'ROLE_SCHEDULER.jsonl'
        until = time.monotonic()+110
        while time.monotonic()<until:
            if log.exists():
                notes = log.read_text().splitlines()
                if any('"native_wait_SENSE"' in n for n in notes):break
            if (root/'TDM_RECEIPT.json').exists():raise AssertionError('session ended before quota wait')
            time.sleep(.02)
        else:raise TimeoutError('quota wait')
        fixture = R/'demo_prep_002/mixed30_final/fixtures/000.jpg'
        assert send(root,[fixture])==1
        taken = load(root/'taken/000001.json')
        assert taken['jpeg_sha256']==descriptor(fixture)['sha256']
        dashboard_stop(root)
        return taken['taken_ns']

    args = demo.parser().parse_args([str(root),'--port','0','--seconds',str(seconds)])
    with patch.object(demo,'RoleBudget',InjectExtraSense),ThreadPoolExecutor(1) as pool:
        action = pool.submit(operator)
        result = demo.run(args)
        taken_ns = action.result()
    notes = [json.loads(line) for line in (root/'ROLE_SCHEDULER.jsonl').read_text().splitlines()]
    wait = next(n for n in notes if n['phase']=='native_wait_SENSE')
    stop_ns = load(root/'STOP_REQUEST.json')['monotonic_ns']
    assert wait['index']==seconds+1 and wait['reason']=='SENSE_QUOTA_EXHAUSTED'
    assert wait['monotonic_ns']<taken_ns<stop_ns<wait['deadline_ns']
    assert load(root/f'JOB_{seconds+1}.json')['role']=='SENSE'
    assert len((root/'RF_RESERVATIONS.tsv').read_text().splitlines())==seconds+1  # includes column header
    assert result['end_reason']=='DASHBOARD_STOP' and result['rx_enabled_after']=='false'
    assert not load(root/'P3_EMULATOR_RECEIPT.json')['hardware_accessed']
    atomic_json(root/'VERIFIED.json',dict(scope='OFFLINE_SHIM_INJECT_ONE_OVER_QUOTA_SENSE',status='PASS',
                wait=wait, taken_ns=taken_ns, stop_ns=stop_ns, end=result['end_reason'], rf=0,
                terminal=descriptor(root/'TDM_RECEIPT.json')))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--hold-comm-receipt',action='store_true')
    args=parser.parse_args()
    (hold_comm_receipt if args.hold_comm_receipt else run)(args.output.resolve())
