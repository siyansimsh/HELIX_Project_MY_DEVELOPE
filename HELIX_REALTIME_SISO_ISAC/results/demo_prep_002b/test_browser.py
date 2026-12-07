"""Exercise the actual served preview hook against a loopback camera before and after READY."""
import json
from pathlib import Path
import selectors
import subprocess
import sys
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from controller import CameraGate, v2
from camera_web import install_ready_endpoint


def test(root):
    root.mkdir(parents=True, exist_ok=False)
    service = v2.DashboardService(root / 'ingress', mode=v2.P3_SESSION, session_id='CAMERA_READY_LOCAL_TEST')
    service.pipeline.camera.connect_p3('OFFLINE_SHIM')
    gate = CameraGate(service.pipeline.camera)
    service.pipeline.camera = gate
    install_ready_endpoint(service, gate)
    service.start()
    proc = None
    try:
        origin = service.origin
        token = service.credentials['camera']
        jpeg = (Path(__file__).parent.parent / 'demo_prep_002/mixed30_final/fixtures/000.jpg').read_bytes()
        def post(index):
            request = Request(origin + '/api/camera', data=jpeg, headers={
                'Origin': origin, 'Authorization': 'Bearer ' + token, 'Content-Type': 'image/jpeg',
                'X-Camera-Source': 'browser-test', 'X-Frame-Id': str(index),
                'X-Camera-Unix-Ns': str(time.time_ns()), 'X-Camera-Performance-Ms': str(time.monotonic_ns()/1e6)})
            with urlopen(request, timeout=4) as response:
                return json.load(response)
        try:
            urlopen(origin + '/api/camera-ready', timeout=4)
            raise AssertionError('unauthenticated READY observation')
        except HTTPError as error:
            assert error.code == 401
        with urlopen(origin + '/app.js', timeout=4) as response:
            script = response.read().decode()
        assert script.count('await waitForCameraReady(result);') == 1
        helper = Path(__file__).with_name('camera_ready.js').read_text()
        assert script.startswith(helper)
        preview = post(1)
        assert preview['state'] == 'PREVIEW_ONLY' and not gate.status()['pending']
        probe = """
let stream = true;
const element = {checked:true};
const $ = () => element;
async function api(route, role) {
  if (role !== 'camera') throw Error('camera authorization');
  const body = await new Promise((resolve, reject) => {
    require('http').get(process.env.CAMERA_TEST_ORIGIN+route,
      {headers:{Authorization:'Bearer '+process.env.CAMERA_TEST_TOKEN}}, rsp => {
        let data = ''; rsp.on('data', chunk => data += chunk);
        rsp.on('end', () => rsp.statusCode === 200 ? resolve(JSON.parse(data)) : reject(Error('camera status')));
    }).on('error', reject);
  });
  if (!body.ready) console.log('WAITING');
  return {json:async () => body};
}
waitForCameraReady({state:'PREVIEW_ONLY'}).then(() => console.log('READY'));
"""
        import os
        proc = subprocess.Popen(['node', '-e', helper + probe], stdout=subprocess.PIPE, text=True,
                                env=dict(os.environ, CAMERA_TEST_ORIGIN=origin, CAMERA_TEST_TOKEN=token))
        with selectors.DefaultSelector() as sel:
            sel.register(proc.stdout, selectors.EVENT_READ)
            assert sel.select(10) and proc.stdout.readline().strip() == 'WAITING'
        issued = time.monotonic_ns()
        gate.activate(root / 'CAMERA_READY.json', dict(issued_ns=issued, deadline_ns=issued+10_000_000_000))
        stdout, _ = proc.communicate(timeout=8)
        assert proc.returncode == 0 and 'READY' in stdout.splitlines()
        source = post(2)
        assert source['jpeg_sha256'] == preview['jpeg_sha256'] and gate.status()['pending'] == 1
        return dict(ready_endpoint_requires_camera_token=True, preview_queued=False, pre_ready_poll='WAITING',
                    post_ready_poll='READY', admitted_after_ready=1, scope='HTTP localhost and Node browser helper')
    finally:
        if proc is not None and proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=5)
        service.close()

if __name__ == '__main__':
    root = Path(sys.argv[1]).resolve()
    v2.atomic_json(root / 'VERIFIED.json', test(root))
