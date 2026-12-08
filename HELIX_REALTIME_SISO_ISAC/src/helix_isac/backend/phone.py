"""Camera-only loopback backend for Tailscale Serve, owned by one V3 session."""
import base64
import hashlib
import hmac
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler
import io
import json
import secrets
import threading
import time
from urllib.parse import urlsplit

from PIL import Image
from .server import BoundedHTTPServer
from ..storage import PROJECT, atomic_bytes, atomic_json, load

MAX_JPEG = 2544
CAPACITY_ERRORS = {'COMM_QUOTA_EXHAUSTED', 'COMM_CAPACITY_COMMITTED', 'GRID_QUOTA_UNAVAILABLE',
                   'CAMERA_QUEUE_FULL', 'SESSION_STOPPED', 'SESSION_DEADLINE'}
HEADERS = ('Content-Type', 'X-Camera-Source', 'X-Frame-Id', 'X-Camera-Unix-Ns',
           'X-Camera-Performance-Ms')
STATIC = {'/': ('index.html','text/html; charset=utf-8'), '/phone.js': ('phone.js','text/javascript'),
          '/phone.css': ('phone.css','text/css')}


class PhoneCamera:
    def __init__(self, root, gate, origin, upstream, port):
        public = urlsplit(origin)
        if (public.scheme != 'https' or not public.hostname or public.username is not None
                or public.password is not None or origin != 'https://' + public.netloc
                or public.port in (None,443,8085)):
            raise ValueError('phone origin requires an HTTPS authority')
        local = urlsplit(upstream)
        if local.scheme != 'http' or local.hostname != '127.0.0.1' or not local.port:
            raise ValueError('camera ingress must be the session loopback service')
        if port in (443,8085) or not 0 <= port <= 65535:
            raise ValueError('choose a dedicated phone backend port')
        self.root, self.gate, self.origin = root, gate, origin
        self.upstream, self.upstream_port = upstream, local.port
        self.upstream_token = load(root/'ingress/CREDENTIALS.json')['camera']
        self.lock = threading.RLock()
        self.source = 'tdm-phone-' + secrets.token_hex(8)
        self.token = None
        self.last = None
        self.ever_ready = False
        self.code_path = root/'PHONE_PAIR_CODE'
        self.code = base64.b32encode(secrets.token_bytes(10)).decode()
        self.server = BoundedHTTPServer(('127.0.0.1',port), self.handler(public.netloc))
        self.thread = threading.Thread(target=self.server.serve_forever, name='phone-camera', daemon=True)

    def __enter__(self):
        try:
            printable = '-'.join(self.code[i:i+4] for i in range(0,len(self.code),4))
            atomic_bytes(self.code_path, (printable+'\n').encode(), mode=0o600)
            atomic_json(self.root/'PHONE_SERVICE.json',dict(origin=self.origin,listen='127.0.0.1',
                        port=self.server.server_port,session=load(self.root/'TDM_CONFIG.json')['run_id']))
            self.thread.start()
        except BaseException:
            self.code_path.unlink(missing_ok=True)
            self.server.server_close()
            raise
        return self

    def __exit__(self,*_):
        with self.lock:
            self.code = self.token = None
            self.code_path.unlink(missing_ok=True)
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def phase(self):
        if (self.root/'STOP_REQUEST.json').is_file():return 'SESSION_STOPPED'
        with self.gate.lock:
            deadline=getattr(self.gate,'deadline',None)
            if deadline is not None and time.monotonic_ns()>=deadline:return 'SESSION_DEADLINE'
            if any((self.root/p).is_file() for p in ('END.json','TDM_RECEIPT.json','p3_run/P3_SESSION_RECEIPT.json')):
                return 'SESSION_STOPPED'
            if self.gate.ready.is_set():
                self.ever_ready = True
                return 'READY'
        return 'SESSION_STOPPED' if self.ever_ready else 'WAITING'

    def taken(self):
        if self.last is None:
            return None
        path = self.root/'taken'/self.source/f"{self.last['id']:016d}.json"
        if not path.is_file():
            return None
        ack = load(path)
        if (ack['run_id'] != load(self.root/'TDM_CONFIG.json')['run_id']
                or ack['source_id'] != self.source or ack['camera_frame_id'] != self.last['id']
                or ack['jpeg_sha256'] != self.last['sha256']):
            raise ValueError('encoder take identity mismatch')
        return self.last

    def encoder_admitted(self, frame_path):
        frame = load(frame_path)
        if frame['source_id'] != self.source:
            return
        ack = dict(source_id=self.source,camera_frame_id=frame['camera_frame_id'],
                   jpeg_sha256=frame['jpeg_sha256'],taken_ns=time.monotonic_ns(),
                   run_id=load(self.root/'TDM_CONFIG.json')['run_id'])
        atomic_json(self.root/'taken'/self.source/f"{frame['camera_frame_id']:016d}.json",ack)

    def forward(self, data, headers):
        conn = HTTPConnection('127.0.0.1',self.upstream_port,timeout=8)
        try:
            h = {k:headers[k] for k in HEADERS}
            h.update(Authorization='Bearer '+self.upstream_token,Origin=self.upstream)
            conn.request('POST','/api/camera',data,h)
            resp = conn.getresponse()
            body = json.load(resp)
            if resp.status != 200:
                if body.get('error') in CAPACITY_ERRORS:
                    return 409, dict(error=body['error'])
                return resp.status, dict(error='V3 camera ingress rejected the frame')
            digest = hashlib.sha256(data).hexdigest()
            frame_id = int(headers['X-Frame-Id'])
            if (body.get('jpeg_sha256') != digest or body.get('camera_frame_id') != frame_id
                    or body.get('source_id') != self.source or body.get('state') != 'QUEUED_HOST_ONLY_RF_NOT_SENT'):
                raise ValueError('camera admission mismatch')
            self.last = dict(id=frame_id,sha256=digest)
            return 200, body
        finally:
            conn.close()

    def handler(self, authority):
        owner = self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*_):
                pass

            def reply(self, code, body, kind='application/json'):
                if not isinstance(body, bytes):
                    body = json.dumps(body,ensure_ascii=False).encode()
                self.send_response(code)
                for key,val in [('Content-Type',kind),('Content-Length',str(len(body))),('Cache-Control','no-store'),
                                ('Referrer-Policy','no-referrer'),('X-Content-Type-Options','nosniff'),
                                ('Permissions-Policy','camera=(self), microphone=()'),
                                ('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; media-src 'self' blob:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")]:
                    self.send_header(key,val)
                self.end_headers()
                try:self.wfile.write(body)
                except (BrokenPipeError,ConnectionResetError):pass

            def accepted_host(self):
                return self.headers.get('Host') in (authority,'127.0.0.1:'+str(self.server.server_port))

            def authorized(self):
                presented = self.headers.get('Authorization','').encode()
                return bool(owner.token and hmac.compare_digest(presented,('Bearer '+owner.token).encode()))

            def do_GET(self):
                if not self.accepted_host():
                    return self.reply(403,dict(error='host'))
                if self.path in STATIC:
                    name,kind = STATIC[self.path]
                    return self.reply(200,(PROJECT/'web/phone'/name).read_bytes(),kind)
                if self.path != '/api/camera-ready':
                    return self.reply(404,dict(error='route'))
                with owner.lock:
                    phase = owner.phase()
                    if phase in ('SESSION_STOPPED','SESSION_DEADLINE'):return self.reply(410,dict(error=phase))
                    if not self.authorized():return self.reply(401,dict(error='pairing required'))
                    try:taken = owner.taken()
                    except (OSError,ValueError):return self.reply(409,dict(error='encoder take mismatch'))
                    reason=owner.gate.upload_reason() if phase=='READY' else 'WAITING_FOR_READY'
                    if reason is None and owner.last and taken is None:reason='WAIT_TAKEN'
                    self.reply(200,dict(ready=phase=='READY',can_upload=reason is None,reason=reason,
                                        last=owner.last,taken=taken,source=owner.source))

            def read_body(self, limit):
                n=int(self.headers.get('Content-Length','-1'))
                if self.headers.get('Transfer-Encoding') or not 0<n<=limit:
                    raise ValueError('invalid length')
                data=self.rfile.read(n)
                if len(data)!=n:raise ValueError('incomplete body')
                return data

            def do_POST(self):
                if not self.accepted_host() or self.headers.get('Origin')!=owner.origin:
                    return self.reply(403,dict(error='origin'))
                if self.path not in ('/api/pair','/api/camera'):
                    return self.reply(404,dict(error='route'))
                try:
                    with owner.lock:
                        phase=owner.phase()
                        if phase in ('SESSION_STOPPED','SESSION_DEADLINE'):return self.reply(410,dict(error=phase))
                        if self.path=='/api/pair':
                            if self.headers.get('Content-Type')!='application/json':raise ValueError()
                            payload=json.loads(self.read_body(256))
                            raw=payload.get('code') if isinstance(payload,dict) else None
                            code=raw.replace('-','').strip().upper() if isinstance(raw,str) else ''
                            if not owner.code or not hmac.compare_digest(code.encode(),owner.code.encode()):
                                return self.reply(401,dict(error='invalid or used pairing code'))
                            owner.code_path.unlink()
                            owner.code=None
                            owner.token=secrets.token_urlsafe(32)
                            return self.reply(200,dict(token=owner.token,source=owner.source))
                        if not self.authorized():return self.reply(401,dict(error='pairing required'))
                        if phase!='READY':return self.reply(409,dict(error='WAITING_FOR_READY'))
                        reason=owner.gate.upload_reason()
                        if reason:return self.reply(409,dict(error=reason))
                        if owner.last and owner.taken() is None:
                            return self.reply(409,dict(error='WAIT_TAKEN'))
                        if (any(not self.headers.get(key) for key in HEADERS) or
                                self.headers['Content-Type']!='image/jpeg' or self.headers['X-Camera-Source']!=owner.source):
                            raise ValueError()
                        data=self.read_body(MAX_JPEG)
                        with Image.open(io.BytesIO(data)) as jpeg:
                            if jpeg.format!='JPEG' or jpeg.size!=(160,90):raise ValueError()
                            jpeg.verify()
                        status,body=owner.forward(data,self.headers)
                        self.reply(status,body)
                except (ValueError,OSError,KeyError) as error:
                    self.reply(400,dict(error='camera request failed',kind=type(error).__name__))
        return Handler
