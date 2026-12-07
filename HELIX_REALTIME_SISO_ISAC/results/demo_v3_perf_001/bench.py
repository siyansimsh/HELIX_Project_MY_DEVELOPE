"""Run one version at a time, using real JPEG ingress and MATLAB over the same loopback shim."""
import argparse
from functools import wraps
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import threading
import time

D = Path(__file__).resolve().parent
R = D.parent
V23 = R / 'demo_prep_002d'
V3 = R / 'demo_prep_003'
sys.path.append(str(R / 'demo_prep_002b'))
from producer import send

def read(path):
    return json.loads(path.read_bytes())

def write(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')

def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def child(root, version):
    folder = V23 if version == 'v23' else V3
    sys.path.insert(0, str(folder))
    spec = importlib.util.spec_from_file_location('bench_controller', folder / 'demo.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    trace = []
    def watch(owner, method, label):
        original = getattr(owner, method)
        @wraps(original)
        def recorded(*args, **kwargs):
            start = time.monotonic_ns()
            try:
                return original(*args, **kwargs)
            finally:
                trace.append([label, start, time.monotonic_ns()])
        setattr(owner, method, recorded)
    if version != 'v23':
        if version=='v3-sync-retire':
            # Controlled ablation. Keep the same accounting and journal/unlink order.
            from concurrent.futures import Future
            def submit_inline(pool, func, *args):
                f=Future()
                try:f.set_result(func(*args))
                except BaseException as err:f.set_exception(err)
                return f
            from storage import ThreadPoolExecutor
            class InlineRetire(ThreadPoolExecutor):
                submit=submit_inline
            sys.modules['storage'].ThreadPoolExecutor=InlineRetire
        watch(mod.Retention, 'admit', 'storage.admit')
        watch(mod, 'retain', 'retention.capture')
        watch(mod.Retention, 'retire', 'retention.retire')
        watch(mod.Retention, 'size', 'storage.census')
    args = ([str(root), '--cycles', '30', '--max-seconds', '600', '--camera-wait','120'] if version == 'v23'
            else [str(root), '--seconds', '600', '--port', '0'])
    result = mod.run(mod.parser().parse_args(args + ['--windows','16']))
    write(root.parent / 'probes.json', trace)
    if result['status'] not in ('COMPLETE','STOPPED'):
        raise RuntimeError(result.get('first_error',result.get('error')))

def host_snapshot(out):
    for argv in (['uptime'],['top','-b','-n','1','-w','135']):
        output = subprocess.check_output(argv, text=True)
        out.write('\n'.join(output.splitlines()[:17]) + '\n')
    out.flush()

def measure(label, version):
    base = D / label
    base.mkdir()
    root = base / 'session'
    fixtures = sorted((R/'demo_prep_002/mixed30_final/fixtures').glob('*.jpg'))
    assert len(fixtures)==30
    folder = V23 if version=='v23' else V3
    binaries = read(folder/('native' if version=='v23' else 'native_final')/'BUILD_RECEIPT.json')
    write(base/'condition.json', dict(fixtures=[fingerprint(p) for p in fixtures],
          shim=binaries['shim'], native=binaries['binary'], controller=fingerprint(folder/'demo.py'),
          source_hashes={p.name:fingerprint(p) for p in (folder/'demo.py',folder/'encoder.py',folder/'storage.py',folder/'capture.py',D.parents[1]/'src/helix_isac/communication/encoder_session.py') if p.is_file()},
          affinity=sorted(os.sched_getaffinity(0)), openblas=os.getenv('OPENBLAS_NUM_THREADS'),
          omp=os.getenv('OMP_NUM_THREADS'), mkl=os.getenv('MKL_NUM_THREADS'), keep=8 if version!='v23' else None,
          pcap_mirror=False, injected_load=False, producer='HTTP + wait_taken + .1s', version=version))
    errors=[]
    with (base/'process.log').open('x') as log, (base/'load.txt').open('x') as top:
        host_snapshot(top)
        with subprocess.Popen([sys.executable,'-B',__file__,str(root),version,'--child'],
                              stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT) as proc:
            def produce():
                try:
                    if send(root,fixtures,True,.1)!=30: raise RuntimeError('producer did not admit 30')
                except Exception as e:errors.append(str(e))
            feeding=threading.Thread(target=produce,daemon=True)
            feeding.start()
            limit=time.monotonic()+790
            next_top=time.monotonic()+15
            requested=False
            try:
                while proc.poll() is None:
                    if time.monotonic()>limit or errors:raise RuntimeError(str(errors) or 'benchmark timeout')
                    if time.monotonic()>=next_top:
                        host_snapshot(top);next_top=time.monotonic()+15
                    if version!='v23' and not requested and (root/'LATEST.json').exists():
                        e=read(root/'LATEST.json')
                        if e.get('frame_id')==30 and e.get('delivery')=='FRAME_COMPLETE':
                            proc.send_signal(signal.SIGINT);requested=True
                    time.sleep(.03)
            finally:
                if proc.poll() is None:
                    proc.send_signal(signal.SIGINT);proc.wait(timeout=65)
            feeding.join(5)
        host_snapshot(top)
    if proc.returncode or errors:raise RuntimeError((base, proc.returncode, errors))
    result=read(root/'TDM_RECEIPT.json')
    timeline=read(root/'PUBLICATIONS.json')['events']
    frames=[read(root/'events'/f"{e['number']:04d}.json") for e in timeline if e['role']=='COMM']
    assert len(frames)==result['jpeg_frames']==30 and result['rd_maps']>=30
    assert [e['frame']['sha256'] for e in frames]==[fingerprint(p) for p in fixtures]
    assert all(e.get('crc') and e['state']=='COMPLETE' for e in frames)
    assert read(root/'p3_run/P3_SESSION_RECEIPT.json')['hardware_accessed']=='false'
    write(base/'VERIFIED.json',dict(status='PASS',crc_sha_frames=len(frames),rd_maps=result['rd_maps'],
        terminal_sha=fingerprint(root/'TDM_RECEIPT.json'),cleanup=read(root/'p3_run/P3_SESSION_RECEIPT.json')['rx_enabled_after']))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('label');p.add_argument('version',choices=('v23','v3','v3-sync-retire'));p.add_argument('--child',action='store_true')
    a=p.parse_args()
    if a.child:child(Path(a.label),a.version)
    else:measure(a.label,a.version)
