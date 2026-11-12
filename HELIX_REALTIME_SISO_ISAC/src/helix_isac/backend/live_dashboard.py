"""Validated observation fanout to an independent local HTTP Dashboard."""
from pathlib import Path
import threading
from .pipeline import Pipeline
from .server import create_server,make_credentials
from ..storage import PROJECT,atomic_json,descriptor


class DashboardService:
    def __init__(self,root,*,mode,on_display=None,hold_renderer=False,bind='127.0.0.1',port=0,
                 cert=None,key=None,allowed_hosts=None,session_id='HOST_STREAM_DASHBOARD',stale_s=1):
        self.root=Path(root).resolve()
        if not self.root.is_relative_to((PROJECT/'results').resolve()):raise ValueError('subproject Dashboard root required')
        self.root.mkdir(parents=True,exist_ok=False)
        self.pipeline=Pipeline(self.root,session_id,mode=mode,stale_s=stale_s)
        self.credentials=make_credentials(self.root)
        self.server=create_server(self.pipeline,bind,port,self.credentials,cert=cert,key=key,allowed_hosts=allowed_hosts)
        host='127.0.0.1' if bind in ('0.0.0.0','localhost') else bind
        self.origin=f'{"https" if cert else "http"}://{host}:{self.server.server_address[1]}'
        self.paired=threading.Event();self.renderer_release=threading.Event();self.thread=None
        self.closed=False;self.observer_errors=[]
        if not hold_renderer:self.renderer_release.set()
        else:
            original=self.pipeline._communication
            def held(event):
                while not self.renderer_release.wait(.05):
                    if self.pipeline.stop_event.is_set():return
                original(event)
            self.pipeline._communication=held
        Base=self.server.RequestHandlerClass;service=self
        class Handler(Base):
            def send(self,body,kind='application/json',code=200):
                self.response_code=code;return super().send(body,kind,code)
            def do_GET(self):
                super().do_GET()
                if self.path=='/api/status' and getattr(self,'response_code',None)==200 and self.response_sent:service.paired.set()
            def do_POST(self):
                super().do_POST()
                if self.path=='/api/display' and getattr(self,'response_code',None)==200 and self.response_sent and getattr(self,'display_event',None):
                    event=self.display_event
                    if on_display:
                        try:on_display(dict(event))
                        except Exception as error:service.observer_errors.append(f'{type(error).__name__}: {error}')
        self.server.RequestHandlerClass=Handler

    def start(self):
        self.pipeline.start()
        self.thread=threading.Thread(target=self.server.serve_forever,name='isac-stream-http',daemon=True)
        self.thread.start()
        atomic_json(self.root/'SERVICE.json',dict(status='READY',origin=self.origin,
            listen_bind=self.server.server_address[0],mode=self.pipeline.mode,source='validated observations only',hardware_accessed=False))
        return self

    def submit(self,observation):
        # Only bounded in-memory put operations; no HTTP, image-onload or disk wait.
        self.pipeline.ingest(observation)

    def close(self):
        if self.closed:return
        self.renderer_release.set()
        if self.thread and self.thread.is_alive():self.server.shutdown()
        self.server.server_close()
        if self.thread:self.thread.join(timeout=5)
        terminal=self.pipeline.stop()
        atomic_json(self.root/'SERVICE_CLOSE.json',dict(status=terminal,http_thread_alive=bool(self.thread and self.thread.is_alive()),
            observer_errors=self.observer_errors,pipeline_receipt=descriptor(self.root/'RECEIPT.json'),hardware_accessed=False))
        self.closed=True
