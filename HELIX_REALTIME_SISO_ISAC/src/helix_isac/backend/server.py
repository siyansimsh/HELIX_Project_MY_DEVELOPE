"""Authenticated local/LAN HTTPS dashboard. It exposes no RF control route."""
from __future__ import annotations
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets
import socket
import ssl
import threading
from urllib.parse import urlsplit
from ..storage import PROJECT, atomic_json


class BoundedHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False

    def __init__(self, address, handler):
        self.slots = threading.BoundedSemaphore(16)
        super().__init__(address, handler)

    def process_request(self, request, address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, address)
        except BaseException:
            self.slots.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            request.settimeout(5)
            if isinstance(request,ssl.SSLSocket):
                try:request.do_handshake()
                except (ssl.SSLError,TimeoutError,ConnectionError):
                    self.shutdown_request(request);return
            super().process_request_thread(request, client_address)
        finally:
            self.slots.release()


def create_server(pipeline, bind, port, credentials, *, cert=None, key=None, allowed_hosts=None):
    if bool(cert)!=bool(key):raise ValueError('HTTPS certificate and key must be provided together')
    if bind not in ('127.0.0.1', 'localhost') and not (cert and key):
        raise ValueError('LAN binding requires HTTPS certificate and key')
    hosts = set(allowed_hosts or []) | {'127.0.0.1', 'localhost', socket.gethostname()}
    if bind != '0.0.0.0':
        hosts.add(bind)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass  # no tokens, URLs or camera bytes in access logs

        def send(self, body, kind='application/json', code=200):
            self.response_sent = False
            try:
                self.send_response(code)
                self.send_header('Content-Type', kind)
                self.send_header('Content-Length', str(len(body)))
                self.send_header('Cache-Control', 'no-store')
                self.send_header('X-Content-Type-Options', 'nosniff')
                self.send_header('Referrer-Policy', 'no-referrer')
                self.send_header('Permissions-Policy', 'camera=(self), microphone=()')
                self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' blob:; media-src 'self' blob:; connect-src 'self'; frame-ancestors 'none'")
                self.end_headers()
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError, TimeoutError):
                self.close_connection = True
                return False
            self.response_sent = True
            return True

        def answer(self, data, code=200):
            self.send(json.dumps(data, ensure_ascii=False, allow_nan=False).encode(), code=code)

        def valid_host(self):
            authority = self.headers.get('Host', '')
            try:
                parsed = urlsplit('//' + authority)
                valid = parsed.hostname in hosts and parsed.port == self.server.server_address[1]
            except ValueError:
                valid = False
            if not valid:
                self.answer(dict(error='host rejected'), 403)
            return valid

        def auth(self, role):
            expected = credentials[role]
            ok = hmac.compare_digest(self.headers.get('Authorization', '').encode('utf-8'),
                                     ('Bearer ' + expected).encode('utf-8'))
            if not ok:
                self.answer(dict(error='pairing token required'), 401)
            return ok

        def do_GET(self):
            if not self.valid_host():
                return
            route = urlsplit(self.path).path
            static = {'/': ('index.html', 'text/html; charset=utf-8'),
                      '/app.js': ('app.js', 'text/javascript'), '/style.css': ('style.css', 'text/css')}
            if route in static:
                filename, kind = static[route]
                self.send((PROJECT / 'web' / filename).read_bytes(), kind)
                return
            if route == '/api/status' and self.auth('viewer'):
                self.answer(pipeline.snapshot())
            elif route == '/api/sensing/rd' and self.auth('viewer'):
                result = pipeline.range_doppler(urlsplit(self.path).query)
                if result is None:
                    self.answer(dict(error='sensing window expired or changed'), 409)
                else:
                    self.answer(result)
            elif route == '/api/rx.jpg' and self.auth('viewer'):
                with pipeline.lock:
                    data, frame = pipeline.frame_bytes, pipeline.frame
                if not data:
                    self.answer(dict(error='no received frame'), 404)
                elif urlsplit(self.path).query != frame['jpeg_sha256']:
                    self.answer(dict(error='received frame identity changed'), 409)
                else:
                    self.send(data, 'image/jpeg')
            elif route not in ('/api/status', '/api/rx.jpg', '/api/sensing/rd'):
                self.answer(dict(error='not found'), 404)

        def do_POST(self):
            if not self.valid_host():
                return
            route = urlsplit(self.path).path
            scheme = 'https' if cert else 'http'
            if self.headers.get('Origin') != scheme + '://' + self.headers.get('Host', ''):
                self.answer(dict(error='same origin required'), 403)
                return
            roles = {'/api/camera': 'camera', '/api/display': 'viewer', '/api/stop': 'control'}
            if route not in roles:
                self.answer(dict(error='not found'), 404)
                return
            if not self.auth(roles[route]):
                return
            if route == '/api/stop' and self.client_address[0] != '127.0.0.1':
                self.answer(dict(error='local operator only'), 403)
                return
            try:
                if pipeline.stop_event.is_set():
                    self.answer(dict(error='session stopping'), 409)
                    return
                if self.headers.get('Transfer-Encoding'):
                    raise ValueError('chunked request unsupported')
                length = int(self.headers.get('Content-Length', '-1'))
                limit = 512 * 1024 if route == '/api/camera' else 4096
                if not 0 <= length <= limit:
                    raise ValueError('request length outside bounds')
                body = self.rfile.read(length)
                if len(body) != length:
                    raise ValueError('truncated request')
                if route == '/api/camera':
                    if self.headers.get('Content-Type') != 'image/jpeg':
                        raise ValueError('camera upload must be image/jpeg')
                    result = pipeline.camera.submit(body,
                        source_id=self.headers.get('X-Camera-Source', ''),
                        frame_id=int(self.headers.get('X-Frame-Id', '-1')),
                        camera_unix_ns=int(self.headers.get('X-Camera-Unix-Ns', '0')),
                        camera_performance_ms=float(self.headers.get('X-Camera-Performance-Ms', '-1')))
                    pipeline.record('CAMERA_INGRESS_HOST_ONLY', source_id=result['source_id'],
                                    frame_id=result['frame_id'], jpeg_sha256=result['jpeg_sha256'])
                elif route == '/api/display':
                    self.display_event=pipeline.browser_display(json.loads(body))
                    result = dict(accepted=True)
                else:
                    pipeline.stop_event.set()
                    result = dict(status='STOP_REQUESTED')
                self.answer(result)
            except OverflowError as exc:
                self.answer(dict(error=str(exc)), 429)
            except (ValueError, KeyError, OSError) as exc:
                self.answer(dict(error=str(exc)), 400)

    server = BoundedHTTPServer((bind, port), Handler)
    if cert and key:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        context.load_cert_chain(cert, key)
        server.socket = context.wrap_socket(server.socket, server_side=True,do_handshake_on_connect=False)
    return server


def make_credentials(root: Path):
    credentials = {role: secrets.token_urlsafe(32) for role in ('viewer', 'camera', 'control')}
    atomic_json(root / 'CREDENTIALS.json', credentials)
    return credentials
