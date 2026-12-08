"""Local stand-ins for demo-day capture and Serve. Never opens a board device."""
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import base64
import hashlib
import signal
import ssl
import struct
import subprocess
import sys
import tempfile
import time


def record(kind):
    signal.signal(signal.SIGINT, lambda *_: sys.exit(0))
    if kind == 'uart':
        path=Path(sys.argv[2])
        with path.open('x',buffering=1) as out:
            out.write('t_first_byte_s\tt_newline_s\twall\ttext\n')
            while not (path.parent/'SHIM_POWER_ON').exists():time.sleep(.02)
            for msg in ('DAC00 Status','SD Driver initialized successfully'):
                out.write(f'{time.monotonic()}\t{time.monotonic()}\tshim\t{msg}\n')
    else:
        sys.stdout.buffer.write(struct.pack('<IHHIIII',0xa1b2c3d4,2,4,0,0,262144,1))
        sys.stdout.buffer.flush()
        print('listening on enp2s0 (OFFLINE_SHIM)',file=sys.stderr,flush=True)
    while True:signal.pause()


def local_proxy(setup):
    class Proxy(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def forward(self):
            connection=HTTPConnection('127.0.0.1',18765,timeout=8)
            try:
                body=self.rfile.read(int(self.headers.get('Content-Length',0)))
                connection.request(self.command,self.path,body,dict(self.headers))
                response=connection.getresponse()
                self.send_response(response.status)
                for key,value in response.getheaders():
                    if key.lower() not in ('date','server','connection'):self.send_header(key,value)
                self.end_headers()
                self.wfile.write(response.read())
            except OSError:pass
            finally:connection.close()
        do_GET=do_POST=forward
    with tempfile.TemporaryDirectory() as tmp:
        cert=Path(tmp)/'cert.pem'
        key=Path(tmp)/'key.pem'
        subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1',
                        '-subj','/CN=localhost','-addext','subjectAltName=DNS:localhost',
                        '-keyout',key,'-out',cert],check=True,stderr=subprocess.DEVNULL)
        pem=subprocess.check_output(['openssl','x509','-in',cert,'-pubkey','-noout'])
        der=subprocess.check_output(['openssl','pkey','-pubin','-outform','DER'],input=pem)
        tls=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        tls.load_cert_chain(cert,key)
        with ThreadingHTTPServer(('127.0.0.1',8443),Proxy) as server:
            server.socket=tls.wrap_socket(server.socket,server_side=True)
            (setup/'LOCAL_TLS_SPKI').write_text(base64.b64encode(hashlib.sha256(der).digest()).decode())
            server.serve_forever()


if __name__=='__main__':
    if sys.argv[1]=='proxy':local_proxy(Path(sys.argv[2]))
    else:record(sys.argv[1])
