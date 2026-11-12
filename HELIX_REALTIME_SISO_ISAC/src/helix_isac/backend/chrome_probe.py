"""Local Chrome QA via CDP in real time, without virtual-time or signal kills.

The small WebSocket client is restricted to the owned loopback DevTools port.
Protocol references: RFC6455; Chrome /json/protocol supplies the installed API.
"""
import base64
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import struct
import subprocess
import threading
import time
from urllib.request import urlopen
from urllib.parse import urlsplit
from ..processes import process_identity,publish_terminal
from ..storage import PROJECT,atomic_bytes,atomic_json,descriptor,load


class BrowserStopped(RuntimeError):
    pass


class LocalCDP:
    limit=8*1024*1024

    def __init__(self,port,path):
        if not 1024<port<=65535 or not path.startswith('/devtools/browser/') or len(path)>256 or '\r' in path or '\n' in path:
            raise ValueError('owned loopback browser endpoint required')
        self.socket=socket.create_connection(('127.0.0.1',port),timeout=5)
        self.buffer=bytearray();self.sequence=0;self.lock=threading.RLock()
        key=base64.b64encode(os.urandom(16)).decode()
        request=f'GET {path} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n'
        self.socket.sendall(request.encode())
        while b'\r\n\r\n' not in self.buffer:
            value=self.socket.recv(4096)
            if not value:raise EOFError('DevTools closed during upgrade')
            self.buffer.extend(value)
            if len(self.buffer)>8192:raise ValueError('DevTools handshake too large')
        header,tail=bytes(self.buffer).split(b'\r\n\r\n',1);self.buffer=bytearray(tail)
        lines=header.decode('ascii').split('\r\n')
        fields={k.lower():v.strip() for k,v in (line.split(':',1) for line in lines[1:])}
        expected=base64.b64encode(hashlib.sha1((key+'258EAFA5-E914-47DA-95CA-C5AB0DC85B11').encode()).digest()).decode()
        if lines[0].split()[1]!='101' or fields.get('sec-websocket-accept')!=expected:
            raise ValueError('DevTools WebSocket upgrade rejected')

    def read(self,count):
        while len(self.buffer)<count:
            value=self.socket.recv(min(65536,count-len(self.buffer)))
            if not value:raise EOFError('DevTools closed')
            self.buffer.extend(value)
        value=bytes(self.buffer[:count]);del self.buffer[:count];return value

    def send_frame(self,payload,opcode=1):
        if len(payload)>self.limit:raise ValueError('CDP message too large')
        length=len(payload);mask=os.urandom(4)
        header=bytes([0x80|opcode,0x80|min(length,126)]) if length<126 else \
            (bytes([0x80|opcode,0xfe])+struct.pack('!H',length) if length<65536 else bytes([0x80|opcode,0xff])+struct.pack('!Q',length))
        masked=bytes(value^mask[i%4] for i,value in enumerate(payload))
        self.socket.sendall(header+mask+masked)

    def receive(self):
        payload=bytearray();started=False
        while True:
            first,second=self.read(2);opcode=first&15
            if first&0x70 or second&0x80:raise ValueError('unexpected DevTools frame flags')
            length=second&127
            if length==126:length=struct.unpack('!H',self.read(2))[0]
            elif length==127:length=struct.unpack('!Q',self.read(8))[0]
            if length>self.limit or len(payload)+length>self.limit:raise ValueError('CDP response exceeds bound')
            part=self.read(length)
            if opcode==8:raise EOFError('DevTools close frame')
            if opcode in (9,10):
                if not first&0x80 or length>125:raise ValueError('invalid DevTools control frame')
                if opcode==9:self.send_frame(part,10)
                continue
            if opcode==1 and not started:started=True
            elif opcode!=0 or not started:raise ValueError('unexpected DevTools message opcode')
            payload.extend(part)
            if first&0x80:return json.loads(payload)

    def request(self,method,params=None,session=None,*,reply=True):
        with self.lock:
            self.sequence+=1;ident=self.sequence
            value=dict(id=ident,method=method,params=params or {})
            if session:value['sessionId']=session
            self.send_frame(json.dumps(value).encode())
            if not reply:return None
            deadline=time.monotonic()+10
            while time.monotonic()<deadline:
                response=self.receive()
                if response.get('id')==ident:
                    if 'error' in response:raise RuntimeError(str(response['error']))
                    return response.get('result',{})
            raise TimeoutError('DevTools response deadline')

    def close(self):self.socket.close()


class ChromeProbe:
    def __init__(self,root,*,admission_started_ns=None,width=1500,height=1900,certificate=None,fake_camera=False):
        self.root=Path(root).resolve()
        if not self.root.is_relative_to((PROJECT/'results').resolve()):raise ValueError('subproject browser root required')
        self.root.mkdir(parents=True,exist_ok=False)
        self.epoch=admission_started_ns or time.monotonic_ns()
        self.width,self.height=width,height
        self.process=self.cdp=self.record=self.registry=None
        self.lock=threading.RLock();self.done=threading.Event();self.watch=None
        self.session=None;self.error=None;self.out=self.err=None
        self.certificate=Path(certificate).resolve(strict=True) if certificate else None
        self.fake_camera=fake_camera

    def start(self):
        command=[shutil.which('google-chrome') or '/opt/google/chrome/chrome','--headless=new','--no-sandbox',
            '--disable-gpu','--disable-dev-shm-usage','--disable-background-networking','--disable-component-update',
            '--no-first-run','--remote-debugging-address=127.0.0.1','--remote-debugging-port=0',
            '--user-data-dir='+str(self.root/'profile'),f'--window-size={self.width},{self.height}','about:blank']
        if self.certificate:
            public=subprocess.run(['openssl','x509','-in',str(self.certificate),'-pubkey','-noout'],check=True,capture_output=True).stdout
            der=subprocess.run(['openssl','pkey','-pubin','-outform','DER'],input=public,check=True,capture_output=True).stdout
            command.insert(-1,'--ignore-certificate-errors-spki-list='+base64.b64encode(hashlib.sha256(der).digest()).decode())
        if self.fake_camera:command[-1:-1]=['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream']
        atomic_json(self.root/'COMMAND.json',dict(argv=command,virtual_time=False,fake_camera=self.fake_camera,
            qa_certificate_leaf=descriptor(self.certificate) if self.certificate else None,
            trust_scope='fresh QA profile / allowlisted leaf SPKI only; no system or device trust installation' if self.certificate else None))
        self.out=(self.root/'chrome.stdout').open('xb');self.err=(self.root/'chrome.stderr').open('xb')
        with (PROJECT/'state/runtime/.operation.lock').open('a') as operation:
            fcntl.flock(operation,fcntl.LOCK_EX)
            marker=PROJECT/'state/runtime/STOP_ALL.json'
            if marker.exists() and load(marker).get('requested_host_monotonic_ns',0)>=self.epoch:
                raise BrowserStopped('operator stop prevents browser admission')
            self.process=subprocess.Popen(command,stdout=self.out,stderr=self.err)
            self.record=dict(pid=self.process.pid,process_identity=process_identity(self.process.pid),
                root=str(self.root),kind='BROWSER_TEST',hardware_accessed=False)
            self.registry=PROJECT/f'state/runtime/PROCESS_BROWSER_{self.process.pid}.json'
            atomic_json(self.registry,self.record);atomic_json(self.root/'PROCESS.json',self.record)
        try:
            deadline=time.monotonic()+10
            active=self.root/'profile/DevToolsActivePort'
            while not active.exists():
                if self.process.poll() is not None:raise RuntimeError('Chrome exited before DevTools ready')
                if time.monotonic()>=deadline:raise TimeoutError('Chrome DevTools startup deadline')
                time.sleep(.02)
            port,path=active.read_text().splitlines()[:2]
            with urlopen(f'http://127.0.0.1:{int(port)}/json/protocol',timeout=5) as response:
                protocol=json.load(response)
            atomic_json(self.root/'PROTOCOL_CAPABILITIES.json',dict(domains=[d['domain'] for d in protocol['domains']]))
            self.cdp=LocalCDP(int(port),path)
            atomic_json(self.root/'VERSION.json',self.command('Browser.getVersion'))
            self.watch=threading.Thread(target=self._watch,name='isac-chrome-stop',daemon=True);self.watch.start()
            if (self.root/'STOP_REQUEST.json').exists():raise BrowserStopped('browser stop requested during startup')
            return self
        except BaseException:
            self.close();raise

    def _watch(self):
        while not self.done.wait(.05):
            if (self.root/'STOP_REQUEST.json').exists():
                try:self.close()
                except Exception as error:self.error=str(error)
                return

    def open(self,url):
        parsed=urlsplit(url)
        if parsed.scheme not in ('http','https') or (parsed.scheme=='https' and getattr(self,'certificate',None) is None) or parsed.hostname!='127.0.0.1' or parsed.username is not None or \
           parsed.password is not None or parsed.port is None or not 1024<parsed.port<=65535:
            raise ValueError('probe only opens owned loopback site')
        with self.lock:
            target=self.command('Target.createTarget',dict(url='about:blank'))['targetId']
            self.session=self.command('Target.attachToTarget',dict(targetId=target,flatten=True))['sessionId']
            self.command('Page.navigate',dict(url=url),self.session)
        deadline=time.monotonic()+10
        while not self.evaluate('document.readyState === "complete" && !!document.getElementById("pair")'):
            if time.monotonic()>=deadline:raise TimeoutError('Dashboard document ready deadline')
            time.sleep(.03)

    def command(self,method,params=None,session=None):
        with self.lock:
            if self.done.is_set() or (self.root/'STOP_REQUEST.json').exists():raise BrowserStopped('browser stopped')
            try:return self.cdp.request(method,params,session)
            except (OSError,EOFError):
                if (self.root/'STOP_REQUEST.json').exists():raise BrowserStopped('browser stop during command')
                raise

    def evaluate(self,expression):
        value=self.command('Runtime.evaluate',dict(expression=expression,returnByValue=True,awaitPromise=True),self.session)
        if value.get('exceptionDetails'):raise RuntimeError('browser evaluation failed: '+str(value['exceptionDetails']))
        return value.get('result',{}).get('value')

    def screenshot(self,path):
        with self.lock:
            value=self.command('Page.captureScreenshot',dict(format='png',captureBeyondViewport=True),self.session)
        atomic_bytes(path,base64.b64decode(value['data']))

    def close(self):
        with self.lock:
            if self.done.is_set():return
            try:
                if self.process is not None and self.process.poll() is None:
                    if self.cdp is None:raise RuntimeError('live Chrome has no confirmed DevTools channel')
                    self.cdp.request('Browser.close',reply=False)
                    self.process.wait(timeout=10)
                if self.process is not None and self.process.poll() is not None:
                    publish_terminal(self.record,self.registry,returncode=self.process.returncode)
                if self.cdp:self.cdp.close()
                self.done.set()
            finally:
                for stream in [self.out,self.err]:
                    if stream is not None:stream.close()
