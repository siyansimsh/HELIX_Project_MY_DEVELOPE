"""Finite localhost V3 tests using the real MATLAB workers and the released native/shim."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import csv
import errno
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch
from urllib.request import urlopen

import numpy as np

HERE = Path(__file__).resolve().parent
V3 = HERE.parent/'demo_prep_003'
sys.path.insert(0, str(V3))
import demo
from controller import atomic_json, descriptor, load
from producer import send
from helix_isac.capture.p3 import emulator

BASE = '3c2fc83b65b452c7f1a27dee56210563f7578126'
CASES = ('legacy', 'fixed', 'fixed_off', 'timeout', 'stop', 'deadline', 'worker_exit', 'future', 'slot',
         'config_sha', 'exit_sha', 'accepted_count', 'exit_count', 'missing_exit', 'malformed', 'foreign_enoent', 'eio', 'eintr', 'fsync', 'duplicate')


def historical_encoder(folder):
    for name in ('encoder.py', 'ring_worker.m'):
        source = 'HELIX_REALTIME_SISO_ISAC/results/demo_prep_003/' + name
        (folder/name).write_bytes(subprocess.check_output(['git', 'show', BASE+':'+source], cwd=V3))
    spec = importlib.util.spec_from_file_location('historical_ring', folder/'encoder.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Encoder


def sign_injection():
    """Alter synthetic IQ at creation, before the emulator hashes and transmits it."""
    sense = demo.v23.rd.historical_tx().read_bytes()
    counts = {'SENSE':0, 'COMM':0}
    identity = emulator.identity_rx
    def receive(payload):
        raw = identity(payload)
        role = 'SENSE' if payload == sense else 'COMM'
        ordinal = counts[role] % (16 if role=='SENSE' else 2)
        counts[role] += 1
        if ordinal != 0 and not (role=='SENSE' and ordinal==2):
            return raw
        words = np.frombuffer(raw, dtype='<i2').copy()
        if ordinal == 0:
            words *= -1
        else:
            length = len(words)//14
            words[10*length:11*length] *= -1
        return words.tobytes()
    return receive


def until(predicate, label, seconds=100):
    deadline = time.monotonic()+seconds
    while not predicate():
        if time.monotonic() >= deadline:
            raise TimeoutError(label)
        time.sleep(.01)


def exercise(root, case):
    legacy = case == 'legacy'
    fixed = case in ('fixed', 'fixed_off')
    rollover = legacy or fixed
    generation = 7 if rollover else 2 if case=='duplicate' else 0
    count = 10 if fixed else generation+1
    enc = root/'encoder'
    gen = enc/f'generation_{generation:08d}'
    target = enc/'RELEASE_1.json' if legacy else gen/'WORKER_RELEASE.json'
    real_open = Path.open
    hits = []
    fixtures = sorted((HERE.parent/'demo_prep_002/mixed30_final/fixtures').glob('*.jpg'))[:count]
    checked_status = {}

    def publisher_ready():
        try:
            with real_open(target, 'rb') as stream:
                return json.load(stream)['generation'] == generation
        except FileNotFoundError:
            return False

    def opened(path, *args, **kwargs):
        if path==gen/'WORKER_EXIT.json' and hits:
            if case=='missing_exit':
                raise FileNotFoundError(errno.ENOENT, 'missing exit proof', str(path))
            if case=='exit_count':
                return real_open(gen/'TEST_EXIT.json','rb')
        if path != target or not (gen/'END_INPUT.json').exists():
            return real_open(path, *args, **kwargs)
        if rollover:
            if not hits:
                # At the old reader's open call is_file() has already returned True.
                # Wait for MATLAB's actual publication, then bracket the OS open by
                # two renames. The missing lookup is guaranteed, independent of sleeps.
                until(publisher_ready, 'MATLAB release', 20)
                parked = target.with_suffix('.test-hidden')
                target.rename(parked)
                try:
                    return real_open(path, *args, **kwargs)
                except FileNotFoundError as exc:
                    hits.append(dict(kind='WITHDRAW_AT_OPEN', errno=exc.errno, filename=path.name))
                    raise
                finally:
                    parked.rename(target)
            if fixed and len(hits) == 1:
                hits.append(dict(kind='OLDEST_SLOT_RECORD', generation=5))
                return real_open(enc/'generation_00000005/WORKER_RELEASE.json', 'rb')
            return real_open(path, *args, **kwargs)
        if case in ('fsync','duplicate'):
            return real_open(path, *args, **kwargs)
        if not hits:
            until(publisher_ready, 'MATLAB release', 20)
            hits.append(dict(kind=case))
        if case in ('timeout', 'stop', 'deadline', 'worker_exit'):
            if case == 'stop':
                demo.request_stop(root, 'TEST_STOP')
            if case == 'worker_exit' and not (enc/'END.json').exists():
                atomic_json(enc/'END.json', dict(reason='test normal worker exit before release observed'))
            raise FileNotFoundError(errno.ENOENT, 'test withheld release', str(target))
        if case == 'foreign_enoent':
            raise FileNotFoundError(errno.ENOENT, 'unrelated path', str(gen/'OTHER.json'))
        if case == 'missing_exit':
            return real_open(path,*args,**kwargs)
        if case == 'eintr':
            raise InterruptedError(errno.EINTR,'unexpected release interruption',str(path))
        if case == 'eio':
            raise OSError(errno.EIO, 'injected release I/O error', str(target))
        invalid = gen/'TEST_RECORD.json'
        if case == 'malformed':
            invalid.write_bytes(b'{')
        else:
            with real_open(target, 'rb') as stream:
                record = json.load(stream)
            changes = dict(future=('generation', generation+1), slot=('slot', 1),
                           config_sha=('config_sha256', '0'*64), exit_sha=('exit_sha256', '1'*64),
                           accepted_count=('accepted_count', 0))
            if case=='exit_count':
                with real_open(gen/'WORKER_EXIT.json','rb') as stream:
                    exited=json.load(stream)
                fake=gen/'TEST_EXIT.json'
                atomic_json(fake,dict(exited,accepted_count=2))
                record['exit_sha256']=descriptor(fake)['sha256']
            else:
                key, record_value = changes[case]
                record[key] = record_value
            atomic_json(invalid, record)
        return real_open(invalid, 'rb')

    def feed(*_):
        # Different real JPEGs traverse the normal localhost ingress.
        sent = send(root, fixtures, wait_taken=True, interval=.07)
        if fixed:
            until(lambda: (root/'TDM_RECEIPT.json').exists() or
                  (root/'frames'/f'{count:06d}.jpg').exists(), 'last JPEG')
            demo.request_stop(root, 'TEST_COMPLETE')
        return sent

    def dashboard():
        until(lambda: (root/'DASHBOARD.json').exists(), 'dashboard')
        with urlopen(load(root/'DASHBOARD.json')['origin'], timeout=5) as response:
            text = response.read().decode()
        expected = '開啟' if case == 'fixed' else '關閉'
        assert f'RD 極性校正：{expected}</p>' in text
        checked_status['dashboard'] = expected

    with tempfile.TemporaryDirectory(prefix='v3-release-legacy-') as tmp, ExitStack() as stack:
        if legacy:
            stack.enter_context(patch.object(demo, 'Encoder', historical_encoder(Path(tmp))))
        else:
            original = demo.Encoder
            class TestEncoder(original):
                def publish(self,frame):
                    super().publish(frame)
                    if case=='duplicate' and self.generation==generation:
                        old=enc/'generation_00000000/WORKER_RELEASE.json'
                        atomic_json(target,load(old))
                        hits.append(dict(kind='preexisting_generation_marker',preserved=descriptor(target)['sha256']))

                def release(self, gen, timeout=120):
                    return super().release(gen, .5 if case == 'timeout' else timeout)
            stack.enter_context(patch.object(demo, 'Encoder', TestEncoder))
        if fixed:
            stack.enter_context(patch.object(emulator, 'identity_rx', sign_injection()))
        if case == 'fsync':
            timing = demo.v23.Telemetry
            class FaultSync(timing):
                def __init__(self, folder):
                    super().__init__(folder)
                    saved = self.fsync
                    def sync(fd):
                        if os.readlink(f'/proc/self/fd/{fd}') == str(gen/'RING_RELEASE.json'):
                            hits.append(dict(kind='group_fsync', errno=errno.EIO))
                            raise OSError(errno.EIO, 'group release fsync')
                        return saved(fd)
                    self.fsync = sync
            stack.enter_context(patch.object(demo.v23, 'Telemetry', FaultSync))
        stack.enter_context(patch.object(Path, 'open', opened))
        stack.enter_context(patch.object(demo, 'send', feed))
        pool = stack.enter_context(ThreadPoolExecutor(1))
        dashboard_test = pool.submit(dashboard)
        args = [str(root), '--seconds', '20' if case=='deadline' else '120', '--port', '0',
                '--keep', '1', '--fixture', str(fixtures[0])]
        if fixed:
            args.extend(['--drop-seq', '12'])
        if case=='fixed':
            args.append('--polarity-correct')
        result = demo.run(demo.parser().parse_args(args))
        dashboard_test.result()
    assert hits and result['mode']=='OFFLINE_SHIM', (case, hits, result['end_reason'])
    em = load(root/'P3_EMULATOR_RECEIPT.json')
    native = load(root/'p3_run/P3_SESSION_RECEIPT.json')
    assert em['rf_operations']==0 and not em['hardware_accessed'] and not em['rx_enabled_after']
    assert native['hardware_accessed']=='false' and native['rx_enabled_after']=='false' and not native['cleanup_error']
    with (root/'RF_RESERVATIONS.tsv').open() as stream:
        ledger = list(csv.DictReader(stream, delimiter='\t'))
    comm = [r for r in ledger if r['role']=='COMM']
    stats = result['polarity_bursts']
    assert [(r['burst'],r['role'],r['windows']) for r in stats] == [
        (int(r['burst']),r['role'],int(r['copies'])) for r in ledger]
    assert all(r['positive']+r['negative']+r['undetermined']==r['windows'] for r in stats)
    events = [load(p) for p in sorted((root/'events').glob('*.json'))]
    complete = [e for e in events if e.get('delivery')=='FRAME_COMPLETE']
    expected_frames = count if fixed else generation
    assert len(comm)==len(complete)==result['jpeg_frames']==expected_frames, (case,result['end_reason'],len(comm))
    frame_evidence = []
    for i,(event, charge) in enumerate(zip(complete,comm),1):
        release = enc/f'generation_{i-1:08d}'
        admitted = load(release/'CONTROLLER_EVENTS.json')['events'][0]
        assert admitted['frame_id']==event['frame_id']==i and event['crc']
        assert load(root/f"JOB_{charge['burst']}.json")['encoded']==descriptor(enc/f'ENCODE_JOB_{i-1:08d}.json')
        digest = descriptor(fixtures[i-1])['sha256']
        assert digest==event['frame']['sha256']==load(root/'taken'/f'{i:06d}.json')['jpeg_sha256']
        if not legacy:
            handoff = load(release/'WORKER_RELEASE.json')
            assert handoff==load(release/'RING_RELEASE.json')
            assert (handoff['generation'],handoff['slot'],handoff['accepted_count'])==(i-1,(i-1)%2,1)
            assert handoff['config_sha256']==descriptor(release/'WORKER_CONFIG.json')['sha256']
            assert handoff['exit_sha256']==descriptor(release/'WORKER_EXIT.json')['sha256']
        frame_evidence.append(dict(frame=i,generation=i-1,burst=int(charge['burst']),jpeg_sha256=digest,crc=True))
    audit = {} if legacy else load(gen/'RELEASE_WAIT.json')
    if legacy:
        assert 'FileNotFoundError' in result['first_error'] and str(target) in result['first_error']
        assert 'record=load(path)' in result['traceback']
        assert publisher_ready() and not (gen/'RING_RELEASE.json').exists()
    elif fixed:
        assert result['end_reason']=='TEST_COMPLETE' and audit['status']=='VERIFIED'
        assert audit['missing_retries']>=1 and audit['stale_retries']==1 and audit['errno']==errno.ENOENT
        assert audit['last_stale_generation']==5 and 'FileNotFoundError' in audit['first_missing_traceback']
        assert any(r['quality']=='UNPAIRED_OR_INSUFFICIENT_IQ' and r['undetermined']==16 for r in stats)
        mixed = [r for r in stats if r['negative'] and r['undetermined']]
        assert mixed and all(r['signed_mask'][:3]==[-1,1,0] for r in mixed)
        assert all((r['positive'],r['negative'],r['undetermined'])==(14,1,1) for r in mixed)
        assert all(r['quality']==('MAP' if case=='fixed' else 'ORIGINAL') for r in mixed)
        assert all(r['signed_mask']==[-1,1] for r in stats if r['role']=='COMM')
        assert bool(list(root.glob('maps/*/corrected_dB.npy')))==(case=='fixed') and result['retired_payloads']>0
    elif case == 'fsync':
        assert 'group release fsync' in result['first_error'] and result['status']=='FAULT'
    else:
        assert audit['status']=='FAILED' and audit['traceback']
        assert not (gen/'RING_RELEASE.json').exists() and not (enc/f'ENCODE_JOB_{generation:08d}.json').exists()
        error = {'timeout':'TimeoutError','stop':'InterruptedError','deadline':'InterruptedError',
                 'worker_exit':'RuntimeError','malformed':'JSONDecodeError','foreign_enoent':'FileNotFoundError',
                 'eio':'OSError','eintr':'InterruptedError','missing_exit':'FileNotFoundError','duplicate':'RuntimeError'}.get(case,'ValueError')
        assert audit['error']==error, (case,audit)
        if case in ('stop','deadline'):
            assert result['end_reason']==('TEST_STOP' if case=='stop' else 'SECONDS_LIMIT'), result
        else:
            assert result['status']=='FAULT' and 'Traceback' in result['traceback']
        if case=='duplicate':
            assert descriptor(target)['sha256']==hits[0]['preserved'] and audit['last_stale_generation']==0
            assert 'generation release already published' in (enc/'matlab.log').read_text()
        if case=='timeout':
            assert .5 <= (audit['end_ns']-audit['start_ns'])/1e9 < 2 and audit['missing_retries']>1
        if case in ('foreign_enoent','eio','future','slot','config_sha','exit_sha','accepted_count','exit_count','missing_exit','eintr','malformed'):
            assert audit['retries']==0
    report = dict(case=case,status='PASS',scope='OFFLINE_SHIM',terminal=descriptor(root/'TDM_RECEIPT.json'),
                  native=descriptor(root/'p3_run/P3_SESSION_RECEIPT.json'),emulator=descriptor(root/'P3_EMULATOR_RECEIPT.json'),
                  hardware_accessed=False,rf_operations=0,rx_enabled_after=False,cleanup_error='',
                  outcome=result['status'],reason=result['end_reason'],injected=hits,**checked_status,
                  reservations=len(ledger),comm=len(comm),frames=frame_evidence,
                  polarity=dict(enabled=result['polarity_enabled'],bursts=len(stats),negative=sum(r['negative'] for r in stats),
                                undetermined=sum(r['undetermined'] for r in stats)),
                  wait={k:audit.get(k) for k in ('status','error','errno','failure_errno','missing_retries','stale_retries','last_stale_generation')})
    if legacy: report['encoder_source_commit']=BASE
    atomic_json(root/'TEST_VERIFIED.json',report)
    print('PASS',case,result['status'],len(comm),'COMM',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('case',choices=CASES)
    options=parser.parse_args()
    exercise(options.output.resolve(),options.case)
