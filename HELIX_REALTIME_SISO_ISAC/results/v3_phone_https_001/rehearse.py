"""A real V3 loopback session behind a localhost TLS reverse proxy and desktop Chrome."""
import argparse
import base64
import csv
from contextlib import ExitStack
import hashlib
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import signal
import ssl
import subprocess
import sys
import tempfile
import threading
import time
from PIL import Image

D=Path(__file__).resolve().parent
V3=D.parent/'demo_prep_003'
def read(path):return json.loads(path.read_bytes())
def put(path,value):path.write_text(json.dumps(value,indent=2)+'\n')
def run(label,late=False):
    dest=D/label;dest.mkdir()
    root=dest/'session'
    preflight=dest/'READY_TEST.jpg'
    with Image.open(D.parent/'demo_prep_002/mixed30_final/fixtures/000.jpg') as fixture:
        fixture.resize((160,90)).save(preflight,format='JPEG',quality=40)
    assert preflight.stat().st_size<=2544
    traffic=[]
    class Proxy(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def forward(self):
            port_file=root/'PHONE_SERVICE.json'
            conn=None
            try:
                conn=HTTPConnection('127.0.0.1',read(port_file)['port'],timeout=12)
                data=self.rfile.read(int(self.headers.get('Content-Length',0)))
                headers={k:v for k,v in self.headers.items() if k.lower() not in ('connection','accept-encoding')}
                conn.request(self.command,self.path,data,headers)
                answer=conn.getresponse()
                content=answer.read()
                self.send_response(answer.status)
                for k,v in answer.getheaders():
                    if k.lower() not in ('server','date','connection'):self.send_header(k,v)
                self.end_headers();self.wfile.write(content)
                traffic.append((self.command,self.path,answer.status))
            except (OSError,ValueError,KeyError):
                self.send_error(503)
            finally:
                if conn:conn.close()
        do_GET=do_POST=forward

    with tempfile.TemporaryDirectory(prefix='helix-phone-tls-') as tmp,ExitStack() as stack:
        tmp=Path(tmp);cert=tmp/'cert.pem';key=tmp/'key.pem';profile=tmp/'chrome'
        subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-sha256','-nodes','-days','1',
                        '-subj','/CN=localhost','-addext','subjectAltName=DNS:localhost,IP:127.0.0.1',
                        '-keyout',key,'-out',cert],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        pub=subprocess.check_output(['openssl','x509','-in',cert,'-pubkey','-noout'])
        der=subprocess.check_output(['openssl','pkey','-pubin','-outform','DER'],input=pub)
        spki=base64.b64encode(hashlib.sha256(der).digest()).decode()
        proxy=stack.enter_context(ThreadingHTTPServer(('127.0.0.1',0),Proxy))
        context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(cert,key);proxy.socket=context.wrap_socket(proxy.socket,server_side=True)
        thread=threading.Thread(target=proxy.serve_forever,daemon=True);thread.start()
        stack.callback(proxy.shutdown)
        origin=f'https://127.0.0.1:{proxy.server_port}'
        chrome=['google-chrome','--headless=new','--disable-gpu','--no-first-run','--disable-background-networking',
                '--disable-component-update','--disable-sync','--disable-extensions','--remote-debugging-port=0',
                '--use-fake-ui-for-media-stream','--use-fake-device-for-media-stream',
                '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1, EXCLUDE localhost',
                '--ignore-certificate-errors-spki-list='+spki,'--user-data-dir='+str(profile),'about:blank']
        gui=subprocess.Popen(chrome,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        def stop_gui():
            gui.terminate();gui.wait(timeout=15)
        stack.callback(stop_gui)
        log=stack.enter_context((dest/'session.log').open('x'))
        seconds=120 if late else 180
        native=subprocess.Popen([sys.executable,'-B',V3/'demo.py',root,'--seconds',str(seconds),'--extend','120',
                       '--port','0','--upload-period','3','--phone-origin',origin,'--phone-port','0'],
                       stdin=subprocess.PIPE if late else subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT)
        def stop_native():
            if native.poll() is None:
                native.send_signal(signal.SIGINT);native.wait(timeout=60)
        stack.callback(stop_native)
        browser=subprocess.Popen(['node',D/'browser.js',profile,origin,root,dest,*(['late'] if late else [])],stdout=log,stderr=subprocess.STDOUT)
        renewed=False
        try:
            end=time.monotonic()+250
            while native.poll() is None:
                if time.monotonic()>=end or browser.poll() not in (None,0):raise RuntimeError('inspect '+str(log.name))
                if late and not renewed and (root/'frames/000001.jpg').is_file() and read(root/'LEASE.json')['state']=='RENEWAL_DUE':
                    native.stdin.write(b'yes\n');native.stdin.flush();renewed=True
                restored=not late or (renewed and read(root/'LEASE.json')['number']==1 and
                                      int(read(root/'USAGE.json')['used']['sensing_bursts'])>seconds)
                if restored and (dest/'PAGE_DONE.json').is_file() and (root/'frames').is_dir() and len(list((root/'frames').glob('*.jpg')))>=4:
                    events=[read(path) for path in (root/'events').glob('*.json')]
                    sense_published=sum(e['role']=='SENSE' and e['state']=='COMPLETE' for e in events)
                    if sum(e.get('delivery')=='FRAME_COMPLETE' for e in events)>=4 and (not late or sense_published>seconds):
                        native.send_signal(signal.SIGINT);break
                time.sleep(.08)
            assert native.wait(timeout=65)==browser.wait(timeout=30)==0
        finally:
            if browser.poll() is None:browser.terminate();browser.wait(timeout=8)
    term=read(root/'TDM_RECEIPT.json')
    assert term['end_reason']=='CTRL_C' and term['status']=='STOPPED' and term['rx_enabled_after']=='false'
    assert term['jpeg_frames']==4 and term['rd_maps']>=4 and term['degraded']==0
    assert not (root/'PHONE_PAIR_CODE').exists() and not read(root/'P3_EMULATOR_RECEIPT.json')['hardware_accessed']
    cfg=read(root/'TDM_CONFIG.json');ready=read(root/'CAMERA_READY.json')
    captures=sorted((root/'ingress').glob('**/tdm-phone-*/*/FRAME.json'))
    events=sorted((read(p) for p in (root/'events').glob('*.json') if read(p).get('role')=='COMM'),key=lambda e:e['frame_id'])
    assert len(captures)==len(events)==4
    last=ready['deadline_ns']-seconds*1_000_000_000
    assert all(read(p)['host_received_monotonic_ns']>=ready['issued_ns'] if 'issued_ns' in ready else
               read(p)['host_received_monotonic_ns']>=last for p in captures)
    frames=[]
    for path,event in zip(captures,events):
        rec=read(path); frame_id=rec['camera_frame_id']
        ack=read(root/'taken'/rec['source_id']/f'{frame_id:016d}.json')
        jpeg=Path(rec['jpeg']['path'])
        assert rec['size_bytes']<=2544 and Image.open(jpeg).size==(160,90)
        digest=hashlib.sha256(jpeg.read_bytes()).hexdigest()
        assert event['crc'] and digest==rec['jpeg_sha256']==ack['jpeg_sha256']==event['frame']['sha256']
        assert ack['source_id']==rec['source_id'] and ack['run_id']==cfg['run_id'] and ack['camera_frame_id']==frame_id
        assert last<=rec['host_received_monotonic_ns']<=ack['taken_ns']
        frames.append(dict(id=frame_id,sha256=digest,bytes=rec['size_bytes'],arrival_ns=rec['host_received_monotonic_ns'],taken_ns=ack['taken_ns']))
        last=ack['taken_ns']
    schedule={}
    if late:
        notes=[json.loads(line) for line in (root/'ROLE_SCHEDULER.jsonl').read_text().splitlines()]
        exhausted=next(n for n in notes if n['phase']=='SENSE' and n['reason']=='SENSE_QUOTA_EXHAUSTED')
        assert exhausted['remaining_sense']==0 and exhausted['remaining_comm']==seconds
        grant=read(root/'authorizations/renew_1.json')
        ack=read(root/'authorizations/accepted_1.json')
        assert int(ack['deadline_ns'])==grant['deadline_ns']
        assert ack['grant']['sha256']==hashlib.sha256((root/'authorizations/renew_1.json').read_bytes()).hexdigest()
        assert exhausted['monotonic_ns']<=frames[0]['arrival_ns']<=frames[0]['taken_ns']<grant['confirmed_ns']
        with (root/'RF_RESERVATIONS.tsv').open() as stream:
            rows=list(csv.DictReader(stream,delimiter='\t'))
        assert [r['role'] for r in rows[:seconds+1]]==['SENSE']*seconds+['COMM']
        assert int(rows[seconds]['deadline_ns'])==ready['deadline_ns']
        resumed=next(r for r in rows if r['role']=='SENSE' and int(r['senses'])==seconds+1)
        assert int(resumed['deadline_ns'])==grant['deadline_ns']
        assert term['rd_maps']>seconds and term['degraded']==0
        assert int(term['usage']['limits']['communication_tbs'])==2*seconds
        schedule=dict(initial_seconds=seconds,sense_exhausted=exhausted,first_comm_burst=seconds+1,
                      first_comm_deadline_ns=ready['deadline_ns'],yes_ns=grant['confirmed_ns'],
                      renewed_deadline_ns=grant['deadline_ns'],first_resumed_sense_burst=int(resumed['burst']),
                      final_limits=term['usage']['limits'])
    assert all('?' not in path for _,path,_ in traffic)
    # Only the camera UI's method, route and status are recorded.
    put(dest/'HTTP.json',traffic)
    put(dest/'VERIFIED.json',dict(status='PASS',scope='LOCALHOST_HTTPS_DESKTOP_CHROME_FAKE_CAMERA_ACTUAL_V3_MATLAB',
        frontend=read(dest/'BROWSER.json'),images=frames,rd=term['rd_maps'],jpeg_crc=term['jpeg_frames'],
        application=cfg['run_id'],end=term['end_reason'],rf=0,spki_pinned=True,
        evidence=str(root/'TDM_RECEIPT.json'),schedule=schedule,http_routes=sorted({p for _,p,_ in traffic})))

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('label');ap.add_argument('--late',action='store_true')
    args=ap.parse_args();run(args.label,args.late)
