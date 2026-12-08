"""Exercise V3 camera ingress, native loopback, MATLAB CRC and exact JPEG reconstruction."""
import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from PIL import Image

RESULTS = Path(__file__).resolve().parents[1]
V3 = RESULTS / 'demo_prep_003'
sys.path.insert(0, str(V3))
from demo import Camera, Retention, RoleBudget, jpeg_capture_profile
from helix_isac.communication.camera import CameraIngress
from helix_isac.storage import atomic_json, checked, descriptor, load


def picture(size, length):
    # A legal JPEG comment lets the same image test the two sides of an exact TB boundary.
    with Image.open(RESULTS/'demo_prep_002/mixed30_final/fixtures/000.jpg') as src:
        photo = src.convert('RGB').resize(size)
    output = io.BytesIO()
    photo.save(output, format='JPEG', quality=14)
    image = output.getvalue()
    padding = length - len(image)
    assert padding >= 4
    return image[:2] + b'\xff\xfe' + (padding-2).to_bytes(2,'big') + bytes(padding-4) + image[2:]


def limits_check(root, count):
    root.mkdir()
    profile = jpeg_capture_profile(count)
    limits = dict(sensing_bursts=3, communication_tbs=3, total_grids=54,
                  sensing_copies=16, communication_copies=2, seconds=90)
    deadline = time.monotonic_ns() + 90_000_000_000
    atomic_json(root/'LEASE.json', dict(number=0, authorized_seconds=90, deadline_ns=deadline))
    store = Retention(root, 2, 128*1024**2)
    budget = RoleBudget(root, limits)
    gate = Camera(CameraIngress(root/'ingress'), store, root, budget, profile)
    gate.activate(root/'CAMERA_READY.json', dict(deadline_ns=deadline))
    outcomes = []
    def attempt(length, reason=None):
        data = picture((160,90), length)
        old = gate.camera.latest
        try:
            result = gate.submit(data, source_id='test-file', frame_id=gate.camera.accepted+1,
                                 camera_unix_ns=time.time_ns(), camera_performance_ms=1)
        except (ValueError,OverflowError) as exc:
            assert reason and str(exc)==reason, (length, exc, reason)
            assert old==gate.camera.latest
        else:
            assert reason is None and result['jpeg_sha256']==hashlib.sha256(data).hexdigest()
            assert gate.queued_tbs()==(length+2543)//2544
        outcomes.append(dict(bytes=length, result=reason or 'ADMITTED', accepted=gate.camera.accepted))
    try:
        attempt(2544)
        attempt(profile['max_bytes']+1, 'JPEG exceeds session byte limit')
        if count==2:
            def usage(comm, grids):
                atomic_json(root/'USAGE.json',dict(limits=limits, deadline_ns=deadline, terminal='false',
                           used=dict(sensing_bursts=0, communication_tbs=comm, total_grids=grids)))
            usage(2,4)
            attempt(2545,'COMM_QUOTA_EXHAUSTED')
            time.sleep(.055)
            attempt(2544)
            usage(0,51)
            attempt(2545,'GRID_QUOTA_UNAVAILABLE')
            usage(0,0)
            time.sleep(.055)
            attempt(2545)
            time.sleep(.055)
            attempt(5088)
        frame = load(gate.take_pending())
        assert len(frame['transport_blocks'])==count==budget.encoding_tbs
        assert budget.issued=={'SENSE':0,'COMM':0}
        return dict(profile=profile, attempts=outcomes, protected_tbs=budget.encoding_tbs,
                    protected_grids=budget.encoding_tbs*budget.copies['COMM'])
    finally:
        store.close()


def http(url, path, *, data=None, headers=None):
    req = Request(url+path, data=data, headers=headers or {})
    try:
        result = urlopen(req, timeout=8)
    except HTTPError as exc:
        result = exc
    with result:
        return result.status, json.load(result)


def wait_for(proc, read, timeout=120):
    end = time.monotonic()+timeout
    while time.monotonic()<end and proc.poll() is None:
        value = read()
        if value:
            return value
        time.sleep(.08)
    raise RuntimeError(f'wait expired or native supervisor exited ({proc.poll()})')


def shim(root):
    origin = 'https://localhost:18443'
    cmd = [sys.executable, '-B', V3/'demo.py', root, '--port', '0', '--phone-port','0',
           '--phone-origin', origin, '--seconds','160','--keep','12','--jpeg-tbs','2']
    with root.with_suffix('.log').open('x') as log, subprocess.Popen(
            cmd, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
            env=dict(os.environ,OPENBLAS_NUM_THREADS='1')) as proc:
        try:
            wait_for(proc, (root/'CAMERA_READY.json').is_file)
            dashboard = load(root/'DASHBOARD.json')['origin']
            backend = 'http://127.0.0.1:'+str(load(root/'PHONE_SERVICE.json')['port'])
            pairing = http(dashboard,'/api/phone-pairing')[1]
            status,creds = http(backend,'/api/pair',data=json.dumps(dict(code=pairing['pin'])).encode(),
                                headers={'Origin':origin,'Content-Type':'application/json'})
            assert status==200
            headers = {'Authorization':'Bearer '+creds['token'],'Origin':origin,'Content-Type':'image/jpeg',
                       'X-Camera-Source':creds['source'],'X-Camera-Performance-Ms':'1'}
            status,ready = http(backend,'/api/camera-ready',headers=headers)
            assert status==200 and ready['ready'] and ready['camera_profile']==jpeg_capture_profile(2)
            def upload(i, size, length):
                data = picture(size,length)
                h = dict(headers, **{'X-Frame-Id':str(i),'X-Camera-Unix-Ns':str(time.time_ns())})
                return data, http(backend,'/api/camera',data=data,headers=h)
            _,(large_status,_) = upload(1,(224,126),5089)
            _,(size_status,_) = upload(1,(320,180),5088)
            assert large_status==400 and size_status==400
            submitted=[]
            for i,(size,length) in enumerate([((160,90),2544),((224,126),5088),((224,126),2540)],1):
                data,(stat,ack) = upload(i,size,length)
                assert stat==200 and ack['camera_frame_id']==i
                frame_id=ack['frame_id']
                pub=root/'frames'/f'{frame_id:06d}.jpg'
                wait_for(proc,pub.is_file)
                assert pub.read_bytes()==data
                submitted.append(dict(id=frame_id, bytes=length, dimensions=list(size), jpeg=descriptor(pub)))
            # Wait for the matching event to reach disk before requesting a normal operator STOP.
            def images():
                return len([p for p in (root/'events').glob('*.json')
                            if load(p).get('delivery')=='FRAME_COMPLETE'])==len(submitted)
            wait_for(proc,images)
            assert http(dashboard,'/api/stop',data=b'',headers={'Origin':dashboard})[0]==200
            proc.wait(timeout=70)
        finally:
            if proc.poll() is None:
                proc.send_signal(signal.SIGINT)
                proc.wait(timeout=90)
    receipt=load(root/'TDM_RECEIPT.json')
    assert proc.returncode==0 and receipt['end_reason']=='DASHBOARD_STOP' and receipt['rx_enabled_after']=='false'
    assert receipt['mode']=='OFFLINE_SHIM' and not load(root/'P3_EMULATOR_RECEIPT.json')['hardware_accessed']
    events=[load(e) for e in sorted((root/'events').glob('*.json'))]
    with (root/'RF_RESERVATIONS.tsv').open() as f:
        ledger=list(csv.DictReader(f,delimiter='\t'))
    charges=[r for r in ledger if r['role']=='COMM']
    assert len(charges)==4 and all(int(r['copies'])==2 for r in charges)
    for frame in submitted:
        comm=[e for e in events if e.get('frame_id')==frame['id'] and e['role']=='COMM']
        expected=(frame['bytes']+2543)//2544
        assert len(comm)==expected
        proofs=[]
        for i,e in enumerate(comm):
            assert e['crc'] and e['chunk']==i and e['chunks']==expected
            assert e['delivery']==('FRAME_COMPLETE' if i==expected-1 else 'ASSEMBLING')
            assert e['state']=='COMPLETE'
            checked(e['decoder_proof'])
            b=load(checked(e['receipt']))
            number=int(b['burst'])
            job=load(root/f'JOB_{number}.json')
            source=load(checked(job['encoded']))['job']
            camera=load(checked(source['frame']['receipt']))
            tb=camera['transport_blocks'][i]
            assert tb['sha256']==e['rx_tb_sha'] and checked(tb).is_file()
            assert camera['jpeg_sha256']==frame['jpeg']['sha256']
            row=ledger[number-1]
            assert row['wave_sha256']==source['waveforms'][i]['sha256']==job['waveform']['sha256']
            assert int(b['done32_after'])-int(b['done32_before'])==2
            proofs.append(dict(ordinal=i, burst=number, delivery=e['delivery'], crc=True,
                               tb_sha256=e['rx_tb_sha'], wave_sha256=row['wave_sha256'],
                               receipt=e['receipt'], decoder_proof=e['decoder_proof']))
        frame['fragments']=proofs
    return dict(status='PASS',scope='OFFLINE_SHIM_LOOPBACK_PHONE_HTTP_NATIVE_MATLAB',session=str(root),
                settings=ready['camera_profile'],host=descriptor(V3/'native_final/p3_continuous_session'),
                frames=submitted, jpeg_frames=receipt['jpeg_frames'], charged_comm_tbs=len(charges),
                charged_comm_grids=sum(int(r['copies']) for r in charges),
                oversize_http=large_status, wrong_dimensions_http=size_status, terminal=descriptor(root/'TDM_RECEIPT.json'),
                rf_operations=load(root/'P3_EMULATOR_RECEIPT.json')['rf_operations'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['limits','shim'])
    parser.add_argument('directory',type=Path)
    args=parser.parse_args()
    out=args.directory.resolve()
    if not out.is_relative_to(RESULTS) or out==RESULTS:
        parser.error('choose a new directory under results/')
    out.mkdir(exist_ok=False)
    if args.mode=='limits':
        result=dict(status='PASS',scope='OFFLINE_HOST_ADMISSION',
                    cases=[limits_check(out/f'cap_{n}',n) for n in (1,2)])
    else:
        result=shim(out/'session')
    atomic_json(out/'REVIEW.json',result)
    print(out/'REVIEW.json')
