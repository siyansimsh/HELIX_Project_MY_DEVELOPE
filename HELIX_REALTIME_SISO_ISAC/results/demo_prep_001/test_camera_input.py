"""Close the viewer, then feed one U2 JPEG via HTTP while the finite shim session is alive."""
import argparse
from pathlib import Path
import os
import subprocess
import sys
import threading
import time
from urllib.request import Request,urlopen
from dashboard import HERE, serve
from polarity import atomic_json, descriptor, load


def verify(root):
    stage=root/'tdm'
    root.mkdir(parents=True,exist_ok=False)
    with (root/'session.log').open('x') as log:
        proc=subprocess.Popen([sys.executable,'-B',HERE/'tdm.py',stage,'--cycles','2','--camera-wait','20'],
                              env=dict(os.environ,OPENBLAS_NUM_THREADS='1'),stdout=log,stderr=subprocess.STDOUT)
        try:
            until=time.monotonic()+90
            while not (stage/'ingress/SERVICE.json').exists():
                if proc.poll() is not None or time.monotonic()>=until:
                    raise RuntimeError('camera ingress failed to start')
                time.sleep(.1)
            with serve(stage,0) as viewer:
                t=threading.Thread(target=viewer.serve_forever)
                t.start()
                try:
                    with urlopen(f'http://127.0.0.1:{viewer.server_port}/api/state') as res:
                        assert res.status==200
                finally:
                    viewer.shutdown()
                    t.join()
            jpeg=HERE/'decode_boot02_002/frames/frame_101.jpg'
            origin=load(stage/'ingress/SERVICE.json')['origin']
            token=load(stage/'ingress/CREDENTIALS.json')['camera']
            req=Request(origin+'/api/camera',data=jpeg.read_bytes(),headers={
                'Authorization':'Bearer '+token,'Origin':origin,'Content-Type':'image/jpeg',
                'X-Camera-Source':'offline-http','X-Frame-Id':'1','X-Camera-Unix-Ns':str(time.time_ns()),
                'X-Camera-Performance-Ms':'1.0'})
            with urlopen(req,timeout=5) as response:
                assert response.status==200
            assert proc.wait(timeout=120)==0
        finally:
            if proc.poll() is None:
                (stage/'STOP_REQUEST.json').touch()
                proc.wait(timeout=135)
    r=load(stage/'TDM_RECEIPT.json')
    e=[load(Path(x['path'])) for x in r['events']]
    assert [x['state'] for x in e]==['COMPLETE','COMPLETE','COMPLETE','NO_INPUT_HOLD','COMPLETE']
    assert e[-1]['frame']['sha256']==descriptor(jpeg)['sha256']
    atomic_json(root/'VERIFIED.json',dict(status='PASS',scope='LOCALHOST | HTTP JPEG',viewer_closed_before_ingress=True,
                jpeg=descriptor(jpeg)['sha256'],rx_jpeg=e[-1]['frame'],events=[x['name'] for x in e],tdm=descriptor(stage/'TDM_RECEIPT.json')))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    verify(p.parse_args().output.resolve())
