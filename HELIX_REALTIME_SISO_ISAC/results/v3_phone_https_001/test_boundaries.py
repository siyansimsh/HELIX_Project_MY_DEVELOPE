"""Offline checks of the public camera interface and three-way Serve snapshot comparison."""
import argparse
from copy import deepcopy
from hashlib import sha256
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import io
from pathlib import Path
import sys
import tempfile
import threading
import time
from PIL import Image
from types import SimpleNamespace
from serve_check import vacant,verify,HOST,PORT,BACKEND

D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'src'))
from helix_isac.backend.phone import PhoneCamera
from helix_isac.storage import atomic_json,load

def verify_api():
    photo=io.BytesIO()
    with Image.open(D.parent/'demo_prep_002/mixed30_final/fixtures/000.jpg') as fixture:
        fixture.resize((160,90)).save(photo,format='JPEG',quality=40)
    good=photo.getvalue()
    assert len(good)<=2544
    origin='https://localhost:8443'
    class Ingress(BaseHTTPRequestHandler):
        def log_message(self,*a):pass
        def do_POST(self):
            assert self.path=='/api/camera'
            assert self.headers['Authorization']=='Bearer private-upstream'
            data=self.rfile.read(int(self.headers['Content-Length']))
            response=json.dumps(dict(jpeg_sha256=sha256(data).hexdigest(),camera_frame_id=int(self.headers['X-Frame-Id']),
                           source_id=self.headers['X-Camera-Source'],state='QUEUED_HOST_ONLY_RF_NOT_SENT')).encode()
            self.send_response(200);self.send_header('Content-Length',str(len(response)));self.end_headers();self.wfile.write(response)
    with tempfile.TemporaryDirectory() as tmp,ThreadingHTTPServer(('127.0.0.1',0),Ingress) as upstream:
        worker=threading.Thread(target=upstream.serve_forever,daemon=True);worker.start()
        results={}
        try:
            for n in range(2):
                root=Path(tmp)/str(n)
                atomic_json(root/'ingress/CREDENTIALS.json',dict(camera='private-upstream'))
                atomic_json(root/'TDM_CONFIG.json',dict(run_id=str(n)))
                gate=SimpleNamespace(lock=threading.Lock(),ready=threading.Event(),deadline=time.monotonic_ns()+int(60e9),
                                     upload_period_s=.5,upload_reason=lambda:None,
                                     profile=dict(jpeg_tbs=1,bytes_per_tb=2544,max_bytes=2544,width=160,height=90))
                with PhoneCamera(root,gate,origin,f'http://127.0.0.1:{upstream.server_port}',0) as phone:
                    def call(method,path,body=b'',**extra):
                        conn=HTTPConnection('127.0.0.1',phone.server.server_port,timeout=4)
                        try:
                            conn.request(method,path,body,{'Host':'localhost:8443','Origin':origin,**extra})
                            r=conn.getresponse();return r.status,json.load(r)
                        finally:conn.close()
                    if n:
                        results['prior_session_token']=call('GET','/api/camera-ready',Authorization=auth)[0]
                        continue
                    code=phone.pairing_display()['pin']
                    qr=phone.code
                    pair=json.dumps(dict(code=code)).encode()
                    state,creds=call('POST','/api/pair',pair,**{'Content-Type':'application/json'})
                    assert state==200 and phone.pairing_display() is None
                    reused=json.dumps(dict(method='qr',code=qr)).encode()
                    assert call('POST','/api/pair',reused,**{'Content-Type':'application/json'})[0]==401
                    auth='Bearer '+creds['token']
                    headers={'Content-Type':'image/jpeg','Authorization':auth,'X-Camera-Source':creds['source'],
                             'X-Frame-Id':'1','X-Camera-Unix-Ns':'10000000000','X-Camera-Performance-Ms':'3.1'}
                    results['before_ready']=call('POST','/api/camera',good,**headers)[0]
                    gate.ready.set()
                    for reason in ('COMM_QUOTA_EXHAUSTED','GRID_QUOTA_UNAVAILABLE','COMM_CAPACITY_COMMITTED'):
                        gate.upload_reason=lambda:reason
                        status,body=call('GET','/api/camera-ready',Authorization=auth)
                        assert status==200 and body['ready'] and not body['can_upload'] and body['reason']==reason
                        assert body['camera_profile']==gate.profile
                        assert call('POST','/api/camera',good,**headers)==(409,dict(error=reason))
                        assert phone.last is None
                    gate.upload_reason=lambda:None
                    results['quota_and_grid_rejections']=3
                    results['other_origin']=call('POST','/api/camera',good,Origin='https://other.example',**headers)[0]
                    results['oversize']=call('POST','/api/camera',bytes(2545),**headers)[0]
                    results['take_first']=call('POST','/api/camera',good,**headers)[0]
                    headers['X-Frame-Id']='2'
                    results['still_pending']=call('POST','/api/camera',good,**headers)[0]
                    ack_path=root/'FRAME.json'
                    atomic_json(ack_path,dict(source_id=creds['source'],camera_frame_id=1,jpeg_sha256=sha256(good).hexdigest()))
                    phone.encoder_admitted(ack_path)
                    headers['X-Frame-Id']='3'
                    results['after_ack']=call('POST','/api/camera',good,**headers)[0]
                    gate.deadline=time.monotonic_ns()-1
                    status,body=call('GET','/api/camera-ready',Authorization=auth)
                    assert body['error']=='SESSION_DEADLINE'
                    results['expired']=status
                    atomic_json(root/'STOP_REQUEST.json',dict(reason='test STOP'))
                    assert call('POST','/api/camera',good,**headers)==(410,dict(error='SESSION_STOPPED'))
        finally:upstream.shutdown();worker.join()
    assert results==dict(before_ready=409,quota_and_grid_rejections=3,other_origin=403,oversize=400,take_first=200,still_pending=200,
                         after_ack=200,expired=410,prior_session_token=401),results
    return results

def verify_serve(current):
    vacant(current)
    simulated=deepcopy(current)
    simulated['TCP'][PORT]={'HTTPS':True};simulated['Web'][HOST+':'+PORT]={'Handlers':{'/':{'Proxy':BACKEND}}}
    verify(current,simulated,'added');verify(current,current,'restored')
    conflict=deepcopy(simulated);conflict['Web'][HOST+':443']['Handlers'].pop('/')
    for check in (lambda:vacant(simulated),lambda:verify(current,conflict,'added')):
        try:check()
        except ValueError:pass
        else:raise AssertionError('unsafe snapshot accepted')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--serve-snapshot',type=Path,help='read an operator-saved Serve JSON snapshot')
    args=parser.parse_args()
    if args.output.exists():
        parser.error('choose a new output file')
    if args.serve_snapshot:
        current=load(args.serve_snapshot)
        source=dict(kind='SAVED_SERVE',sha256=sha256(args.serve_snapshot.read_bytes()).hexdigest())
    else:
        current={'TCP':{'443':{'HTTPS':True}},'Web':{
            HOST+':443':{'Handlers':{'/':{'Proxy':'http://127.0.0.1:8085'}}}}}
        source=dict(kind='SYNTHETIC_SERVE')
    checks=verify_api()
    verify_serve(current)
    atomic_json(args.output,dict(status='PASS',scope='LOOPBACK_HTTP_CONTRACT',http=checks,
                snapshot=source,serve=['new_port_free','only_added_8443','only_removed_8443',
                                      'existing_conflict_rejected','changed_443_rejected']))
