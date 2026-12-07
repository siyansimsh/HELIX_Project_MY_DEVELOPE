"""V2.1 camera ingress. After one preview the browser waits for the session deadline."""
from pathlib import Path
import time
from urllib.parse import urlsplit


def install_ready_endpoint(service, gate):
    from helix_isac.storage import PROJECT

    base = service.server.RequestHandlerClass
    source = (PROJECT / 'web/app.js').read_text()
    marker = "      const result=await response.json();\n      $('cameraStatus').textContent="
    if source.count(marker) != 1:
        raise ValueError('camera capture response hook changed')
    helper = Path(__file__).with_name('camera_ready.js').read_text()
    modified = source.replace(marker, "      const result=await response.json();\n"
                              "      await waitForCameraReady(result);\n"
                              "      $('cameraStatus').textContent=result.state==='PREVIEW_ONLY'"
                              "?'預覽完成，等待正式影像':")
    script = (helper + '\n' + modified).encode()

    class Handler(base):
        def do_GET(self):
            route = urlsplit(self.path).path
            if route not in ('/app.js', '/api/camera-ready'):
                return super().do_GET()
            if not self.valid_host():
                return
            if route == '/app.js':
                return self.send(script, 'text/javascript')
            if self.auth('camera'):
                self.answer({'ready': gate.ready.is_set() and time.monotonic_ns() < gate.deadline})

    service.server.RequestHandlerClass = Handler
