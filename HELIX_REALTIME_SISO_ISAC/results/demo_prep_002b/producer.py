"""Post-authorization localhost file producer. --wait-taken preserves each source frame."""
import argparse
import hashlib
import json
from pathlib import Path
import time
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

def read(p):return json.loads(p.read_bytes())

def send(root,files,wait_taken=True,interval=1.0):
    ready=root/'CAMERA_READY.json'
    service=root/'ingress/SERVICE.json'
    while not service.exists():
        if (root/'STOP_REQUEST.json').exists() or (root/'TDM_RECEIPT.json').exists():return 0
        time.sleep(.05)
    url=read(service)['origin']
    if urlsplit(url).hostname not in ('localhost','127.0.0.1','::1'):raise ValueError('localhost ingress required')
    token=read(root/'ingress/CREDENTIALS.json')['camera']
    def post(i,data,source):
        headers={'Authorization':'Bearer '+token,'Origin':url,'Content-Type':'image/jpeg','X-Camera-Source':source,
                 'X-Frame-Id':str(i),'X-Camera-Unix-Ns':str(time.time_ns()),'X-Camera-Performance-Ms':str(time.monotonic_ns()/1e6)}
        with urlopen(Request(url+'/api/camera',data=data,headers=headers),timeout=5) as response:
            return json.load(response)
    if not ready.exists():
        preview=post(0,files[0].read_bytes(),'tdm-file-preview')
        if preview['state']!='PREVIEW_ONLY':raise RuntimeError('preview entered production ingress')
    while not ready.exists():
        if (root/'STOP_REQUEST.json').exists() or (root/'TDM_RECEIPT.json').exists():return 0
        time.sleep(.05)
    cfg=read(ready)
    def active():
        deadline=read(root/'LEASE.json')['deadline_ns'] if cfg.get('renewable') else cfg['deadline_ns']
        return (time.monotonic_ns()<deadline and not (root/'STOP_REQUEST.json').exists()
                and not (root/'TDM_RECEIPT.json').exists() and not (root/'END.json').exists())
    sent=0
    for i,path in enumerate(files,1):
        if not active():break
        data=path.read_bytes()
        while active():
            try:
                receipt=post(i,data,'tdm-file-producer')
                break
            except HTTPError as exc:
                with exc:
                    if not cfg.get('renewable') or exc.code!=429:raise
                    reason=json.load(exc).get('error')
                    if reason not in ('COMM_QUOTA_EXHAUSTED','COMM_CAPACITY_COMMITTED','GRID_QUOTA_UNAVAILABLE',
                                      'CAMERA_QUEUE_FULL','SESSION_DEADLINE','SESSION_STOPPED'):raise
                time.sleep(.1)
        else:break
        if receipt.get('jpeg_sha256')!=hashlib.sha256(data).hexdigest():raise ValueError('camera admission')
        sent+=1
        if wait_taken:
            ack=root/'taken'/f'{i:06d}.json'
            while active() and not ack.exists():time.sleep(.02)
            if not ack.is_file():break
            row=read(ack)
            if row['run_id']!=cfg['run_id'] or row['source_id']!='tdm-file-producer' or row['jpeg_sha256']!=hashlib.sha256(data).hexdigest():
                raise ValueError('encoder take identity')
        end=time.monotonic()+max(.055,interval)
        while active() and time.monotonic()<end:time.sleep(max(0,min(.02,end-time.monotonic())))
    return sent
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('session',type=Path);p.add_argument('jpeg',type=Path,nargs='+')
    p.add_argument('--wait-taken',action='store_true');p.add_argument('--interval',type=float,default=1)
    a=p.parse_args();print('submitted',send(a.session,a.jpeg,a.wait_taken,a.interval))
