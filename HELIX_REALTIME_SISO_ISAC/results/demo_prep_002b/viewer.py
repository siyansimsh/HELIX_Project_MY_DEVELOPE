"""Serve the existing dashboard assets with V2.1's indexed grid and latest-event pointer."""
import argparse
import base64
import importlib.util
import json
from pathlib import Path
import sys
from functools import lru_cache
from urllib.parse import parse_qs,urlsplit

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'demo_prep_002'
spec=importlib.util.spec_from_file_location('tdm_v2_view',OLD/'viewer.py')
v2=importlib.util.module_from_spec(spec);spec.loader.exec_module(v2)
from dashboard import map_view,window_metrics,checked,load
from packed import legacy_view

@lru_cache(maxsize=64)
def rf_window(receipt,pin,index):
    # The view is private to this HTTP request; selected statistics are cached by receipt hash.
    with legacy_view(receipt.parent) as folder:
        grid=folder/f'Grid_{index}.json'
        return window_metrics(grid,load(grid)['raw']['sha256'])

def state(root,index,ordinal,corrected):
    latest=root/'LATEST.json'
    if not latest.exists():return dict(status='WAITING',total=0)
    target=latest.resolve(strict=True)
    if latest.is_symlink():
        if target.parent!=(root/'events').resolve():raise ValueError('latest event outside session')
        last=load(target)
        if target.name!=f"{last['number']:04d}.json":raise ValueError('latest event identity')
    else:
        from dashboard import view
        return view(root,index,ordinal,corrected)
    number=last['number']
    if index is not None and not 1<=index<=number:raise ValueError('event out of range')
    event=last if index in (None,number) else load(root/'events'/f'{index:04d}.json')
    gate=load(checked(event['boot_gate'])) if event.get('boot_gate') else {}
    out=dict(status=event['state'],name=event['name'],event=event['number'],total=number,scope=event['scope'],
             delivery=event.get('delivery'),gate=gate.get('verdict','N/A'),image=gate.get('image','SHIM'),
             elapsed_s=event['elapsed_s'],polarity_enabled=event['polarity_enabled'],rf=None,rd=None,frame=None)
    if event.get('frame'):
        data=checked(event['frame']).read_bytes()
        out['frame']=dict(sha256=event['frame']['sha256'],url='data:image/jpeg;base64,'+base64.b64encode(data).decode())
    if event.get('rd'):
        path=checked(event['rd'])
        out['rd']=dict(map_view(path,event['rd']['sha256'],corrected),source_burst=path.parent.name)
    if event.get('receipt'):
        p=checked(event['receipt']);b=load(p);count=int(b['drain_received'])
        i=min(1,count-1) if ordinal is None else ordinal
        if not 0<=i<count:raise ValueError('window out of range')
        out['rf']=dict(rf_window(p,event['receipt']['sha256'],i),ordinal=i,count=count,aperture=event['aperture'],
                       done32=int(b['done32_after']),burst_ms=(int(b['capture_end_ns'])-int(b['start_ns']))/1e6,
                       upload_ms=float(b['upload_ms']),drain_ms=float(b['drain_receive_save_terminal_ms']))
    return out

def serve(root,port):
    server=v2.serve(root,port)
    class Handler(server.RequestHandlerClass):
        def do_GET(self):
            u=urlsplit(self.path)
            if u.path!='/api/state':return super().do_GET()
            q=parse_qs(u.query)
            try:
                args=[int(q[k][0]) if k in q else None for k in ('event','w')]
                data=json.dumps(state(root,*args,q.get('map',['corrected'])[0]!='original'),allow_nan=False).encode()
            except (OSError,KeyError,ValueError) as error:
                return self.send_error(400,str(error))
            self.send_response(200);self.send_header('Content-Type','application/json')
            self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(data)))
            self.end_headers()
            try:self.wfile.write(data)
            except (BrokenPipeError,ConnectionResetError):pass
    server.RequestHandlerClass=Handler
    return server

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('session',type=Path);p.add_argument('--port',type=int,default=8765)
    a=p.parse_args()
    with serve(a.session.resolve(),a.port) as http:
        print(f'http://127.0.0.1:{http.server_port}',flush=True);http.serve_forever()
