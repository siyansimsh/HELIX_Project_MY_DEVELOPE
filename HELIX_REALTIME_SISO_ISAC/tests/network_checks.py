"""Opt-in loopback tests; these listeners never expose board controls."""
from pathlib import Path
import ssl
import tempfile
import threading
import unittest
import concurrent.futures
from unittest.mock import Mock
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from helix_isac.backend.pipeline import Pipeline
from helix_isac.backend.server import create_server, make_credentials
from helix_isac.storage import PROJECT
from helix_isac.backend.live_dashboard import DashboardService
from helix_isac.backend.pipeline import Event
from helix_isac.capture.replay import read_manifest
from unittest.mock import patch
from test_pipeline import jpeg_bytes


class NetworkTests(unittest.TestCase):
    def test_concurrent_display_callbacks_keep_their_own_request_identity(self):
        received=[];done=threading.Event();barrier=threading.Barrier(2)
        def observe(event):
            received.append(event)
            if len(received)==2:done.set()
        with patch('helix_isac.backend.live_dashboard.PROJECT',self.root):
            service=DashboardService(self.root/'results/concurrent',mode='SAVED_RF_REPLAY',on_display=observe)
        observation=read_manifest(PROJECT/'results/saved_004_manifest.json')[0]
        service.pipeline._communication(Event(observation,1));frame=service.pipeline.snapshot()['frame']
        handler=service.server.RequestHandlerClass;send=handler.send
        def held(handler_self,*args,**kwargs):
            result=send(handler_self,*args,**kwargs);barrier.wait(timeout=3);return result
        try:
            service.start()
            def report(client):
                value={k:frame[k] for k in ['frame_id','jpeg_sha256','raw_sha256','acquisition_id','frame_binding_sha256']}
                value.update(client_id=client,browser_performance_ms=1)
                request=Request(service.origin+'/api/display',data=__import__('json').dumps(value).encode(),headers={
                    'Authorization':'Bearer '+service.credentials['viewer'],'Origin':service.origin,'Content-Type':'application/json'})
                with urlopen(request,timeout=5) as response:response.read()
            with patch.object(handler,'send',held),concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                futures=[pool.submit(report,client) for client in ['CLIENT_A','CLIENT_B']]
                for future in futures:future.result(timeout=5)
                self.assertTrue(done.wait(3))
            self.assertEqual({e['client_id'] for e in received},{'CLIENT_A','CLIENT_B'})
            self.assertEqual(service.pipeline.display_count,2)
        finally:service.close()

    def test_client_disconnect_finishes_response_without_retry(self):
        handler=self.server.RequestHandlerClass.__new__(self.server.RequestHandlerClass)
        handler.send_response=Mock();handler.send_header=Mock();handler.end_headers=Mock()
        handler.wfile=Mock();handler.wfile.write.side_effect=BrokenPipeError('client closed')
        self.assertFalse(handler.send(b'body'))
        self.assertTrue(handler.close_connection)
        self.assertFalse(handler.response_sent)
        handler.send_response.assert_called_once_with(200)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.pipeline = Pipeline(self.root, 'NETWORK_HOST_ONLY')
        self.credentials = make_credentials(self.root)
        self.server = create_server(self.pipeline, '127.0.0.1', 0, self.credentials)
        self.port = self.server.server_address[1]
        self.base = f'http://127.0.0.1:{self.port}'
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown(); self.server.server_close(); self.thread.join(timeout=5)
        self.pipeline.stop()
        self.temp.cleanup()

    def request(self, path, role=None, *, data=None, extra=None):
        headers = dict(extra or {})
        if role:
            headers['Authorization'] = 'Bearer ' + self.credentials[role]
        if data is not None:
            headers.setdefault('Origin', self.base)
        return urlopen(Request(self.base+path, data=data, headers=headers), timeout=5)

    def test_public_page_and_private_status(self):
        with self.request('/') as response:
            self.assertIn(b'HELIX', response.read())
            self.assertIn("frame-ancestors 'none'", response.headers['Content-Security-Policy'])
        with self.assertRaises(HTTPError) as error:
            self.request('/api/status')
        self.assertEqual(error.exception.code, 401)
        with self.request('/api/status', 'viewer') as response:
            self.assertIn(b'SAVED_RF_REPLAY', response.read())

    def test_wrong_role_cannot_read_rx(self):
        with self.assertRaises(HTTPError) as error:
            self.request('/api/status', 'camera')
        self.assertEqual(error.exception.code, 401)

    def test_origin_rejected_before_upload(self):
        with self.assertRaises(HTTPError) as error:
            self.request('/api/camera', 'camera', data=jpeg_bytes(), extra={'Origin':'https://other.invalid'})
        self.assertEqual(error.exception.code, 403)
        self.assertEqual(self.pipeline.camera.accepted, 0)

    def test_dns_rebinding_host_rejected(self):
        with self.assertRaises(HTTPError) as error:
            self.request('/api/status', 'viewer', extra={'Host':'attacker.invalid:'+str(self.port)})
        self.assertEqual(error.exception.code, 403)

    def test_no_rf_route_exists(self):
        with self.assertRaises(HTTPError) as error:
            self.request('/api/rf/start', 'camera', data=b'{}')
        self.assertEqual(error.exception.code, 404)

    def test_camera_upload_keeps_rx_waiting(self):
        headers = {'Content-Type':'image/jpeg', 'X-Camera-Source':'NETWORK_CAM',
            'X-Frame-Id':'1','X-Camera-Unix-Ns':'12345','X-Camera-Performance-Ms':'55'}
        with self.request('/api/camera', 'camera', data=jpeg_bytes(), extra=headers) as response:
            self.assertIn(b'QUEUED_HOST_ONLY_RF_NOT_SENT', response.read())
        self.assertEqual(self.pipeline.snapshot()['video_status'], 'WAITING')
        with self.assertRaises(HTTPError) as error:
            self.request('/api/rx.jpg', 'viewer')
        self.assertEqual(error.exception.code, 404)

    def test_viewer_cannot_stop(self):
        with self.assertRaises(HTTPError) as error:
            self.request('/api/stop', 'viewer', data=b'{}')
        self.assertEqual(error.exception.code, 401)
        self.assertFalse(self.pipeline.stop_event.is_set())
        with self.request('/api/stop', 'control', data=b'{}') as response:
            self.assertIn(b'STOP_REQUESTED', response.read())
        self.assertTrue(self.pipeline.stop_event.is_set())

    def test_lan_http_binding_rejected(self):
        with self.assertRaisesRegex(ValueError, 'HTTPS'):
            create_server(self.pipeline, '0.0.0.0', 0, self.credentials)

    def test_trusted_https_round_trip(self):
        tls = PROJECT / 'state/tls/localhost_001'
        if not (tls/'ca.crt').exists():
            self.skipTest('run create-local-tls first')
        server = create_server(self.pipeline, '127.0.0.1', 0, self.credentials,
                               cert=tls/'server.crt', key=tls/'server.key')
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        url=f'https://127.0.0.1:{server.server_address[1]}/'
        try:
            context=ssl.create_default_context(cafile=str(tls/'ca.crt'))
            with urlopen(url,context=context,timeout=5) as response:
                self.assertEqual(response.status,200)
            with self.assertRaises(URLError):
                urlopen(url,timeout=5)  # untrusted local CA correctly fails
        finally:
            server.shutdown();server.server_close();thread.join(timeout=5)
