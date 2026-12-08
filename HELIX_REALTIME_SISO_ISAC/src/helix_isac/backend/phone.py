"""Camera-only loopback backend for Tailscale Serve, owned by one V3 session."""
import base64
import re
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
from .pair_qr import png
from .server import BoundedHTTPServer
from ..storage import PROJECT, atomic_json, load

CAPACITY_ERRORS = {'COMM_QUOTA_EXHAUSTED', 'COMM_CAPACITY_COMMITTED', 'GRID_QUOTA_UNAVAILABLE',
                   'camera ingress limited to 20 fps', 'CAMERA_QUEUE_FULL', 'SESSION_STOPPED', 'SESSION_DEADLINE'}
HEADERS = ('Content-Type', 'X-Camera-Source', 'X-Frame-Id', 'X-Camera-Unix-Ns',
           'X-Camera-Performance-Ms')
STATIC = {'/': ('index.html','text/html; charset=utf-8'), '/phone.js': ('phone.js','text/javascript'),
          '/phone.css': ('phone.css','text/css')}


class PhoneServer(BoundedHTTPServer):
    # Rebind the same loopback port after closed HTTPS-proxy connections enter TIME_WAIT.
    allow_reuse_address = True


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
        self.profile = gate.profile
        self.upstream, self.upstream_port = upstream, local.port
        self.upstream_token = load(root/'ingress/CREDENTIALS.json')['camera']
        self.lock = threading.RLock()
        self.source = 'tdm-phone-' + secrets.token_hex(8)
        self.token = None
        self.last = None
        self.ever_ready = False
        self.code = secrets.token_urlsafe(24)
        self.pin = f'{secrets.randbelow(1000000):06}'
        self.pin_failures = 0
        self.qr = base64.b64encode(png(origin + '/#pair=' + self.code)).decode('ascii')
        self.takes = (0, None)
        self.server = PhoneServer(('127.0.0.1',port), self.handler(public.netloc))
        self.thread = threading.Thread(target=self.server.serve_forever, name='phone-camera', daemon=True)

    def __enter__(self):
        try:
            atomic_json(self.root/'PHONE_SERVICE.json',dict(origin=self.origin,listen='127.0.0.1',
                        port=self.server.server_port,session=load(self.root/'TDM_CONFIG.json')['run_id']))
            self.thread.start()
        except BaseException:
            self.server.server_close()
            raise
        return self

    def __exit__(self,*_):
        with self.lock:
            self.code = self.pin = self.qr = self.token = None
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

    def pairing_display(self):
        with self.lock:
            if not self.code or self.phase() in ('SESSION_STOPPED', 'SESSION_DEADLINE'):
                return None
            return dict(qr=self.qr, pin=self.pin if self.pin_failures < 5 else None, origin=self.origin)

    def exchange(self, payload):
        if not self.code:
            return 401, dict(error='配對碼已使用')
        method = payload.get('method', 'pin')
        value = payload.get('code')
        if not isinstance(value, str) or not value.isascii():
            return 400, dict(error='配對資料格式錯誤')
        if method == 'pin':
            if self.pin_failures >= 5:
                return 429, dict(error='備用碼已鎖定，請掃 QR')
            if not re.fullmatch(r'[0-9]{6}', value) or not hmac.compare_digest(value, self.pin):
                self.pin_failures += 1
                return (429 if self.pin_failures == 5 else 401), dict(error='備用碼錯誤或已鎖定')
        elif method != 'qr' or not hmac.compare_digest(value, self.code):
            return 401, dict(error='配對碼無效')
        self.code = self.pin = self.qr = None
        self.token = secrets.token_urlsafe(32)
        return 200, dict(token=self.token, source=self.source)

    def encoder_admitted(self, frame_path):
        frame = load(frame_path)
        if frame['source_id'] != self.source:
            return
        ack = dict(source_id=self.source,camera_frame_id=frame['camera_frame_id'],
                   jpeg_sha256=frame['jpeg_sha256'],taken_ns=time.monotonic_ns(),
                   run_id=load(self.root/'TDM_CONFIG.json')['run_id'])
        atomic_json(self.root/'taken'/self.source/f"{frame['camera_frame_id']:016d}.json",ack)
        self.takes = (self.takes[0] + 1, dict(id=frame['camera_frame_id'], sha256=frame['jpeg_sha256']))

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
                return resp.status, dict(error='V3 camera ingress rejected the frame (HTTP '+str(resp.status)+')')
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
                    count, taken = owner.takes
                    reason = owner.gate.upload_reason() if phase == 'READY' else 'WAITING_FOR_READY'
                    self.reply(200, dict(ready=phase=='READY', can_upload=reason is None, reason=reason,
                                         last=owner.last, taken=taken, taken_count=count,
                                         upload_period_s=owner.gate.upload_period_s, source=owner.source,
                                         camera_profile=owner.profile))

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
                            if not isinstance(payload,dict):raise ValueError()
                            return self.reply(*owner.exchange(payload))
                        if not self.authorized():return self.reply(401,dict(error='pairing required'))
                        if phase!='READY':return self.reply(409,dict(error='WAITING_FOR_READY'))
                        reason=owner.gate.upload_reason()
                        if reason:return self.reply(409,dict(error=reason))
                        if (any(not self.headers.get(key) for key in HEADERS) or
                                self.headers['Content-Type']!='image/jpeg' or self.headers['X-Camera-Source']!=owner.source):
                            raise ValueError()
                        data=self.read_body(owner.profile['max_bytes'])
                        with Image.open(io.BytesIO(data)) as jpeg:
                            if jpeg.format!='JPEG' or jpeg.size not in (
                                    (160,90),(owner.profile['width'],owner.profile['height'])):raise ValueError()
                            jpeg.verify()
                        status,body=owner.forward(data,self.headers)
                        self.reply(status,body)
                except (ValueError,OSError,KeyError) as error:
                    self.reply(400,dict(error='camera request failed',kind=type(error).__name__))
        return Handler
