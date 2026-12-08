"""The viewer reads products. Its only mutation is creation of the session STOP marker."""
import base64
import json
from urllib.parse import urlsplit,parse_qs
from base import D
from lease import request_stop,now
from controller import load
import importlib.util
from pathlib import Path

base=Path(__file__).resolve().parents[1]/'demo_prep_002b/viewer.py'
spec=importlib.util.spec_from_file_location('v23_dashboard',base)
viewer=importlib.util.module_from_spec(spec)
spec.loader.exec_module(viewer)

def summary(root,event,corrected):
    total=load(root/'LATEST.json')['number']
    gate=load(viewer.checked(event['boot_gate'])) if event.get('boot_gate') else {}
    data=dict(status=event['state'],name=event['name'],event=event['number'],total=total,
              scope=event['scope'],image=gate.get('image','SHIM'),gate=gate.get('verdict','N/A'),
              elapsed_s=event['elapsed_s'],polarity_enabled=event['polarity_enabled'],
              delivery=event.get('delivery','已保存摘要'),rf=None,frame=None,rd=None)
    pin=event.get('frame')
    if pin and Path(pin['path']).is_file():
        jpeg=viewer.checked(pin).read_bytes()
        data['frame']=dict(sha256=pin['sha256'],url='data:image/jpeg;base64,'+base64.b64encode(jpeg).decode())
    pin=event.get('rd')
    if pin:
        folder=Path(pin['path']).parent
        if (folder/'original_dB.npy').is_file():
            data['rd']=dict(viewer.map_view(viewer.checked(pin),pin['sha256'],corrected),source_burst=folder.name)
    return data

def serve(root,port):
    server=viewer.serve(root,port)
    class Handler(server.RequestHandlerClass):
        def send_body(self,data,kind):
            self.send_response(200);self.send_header('Content-Type',kind)
            self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(data)))
            self.end_headers()
            try:self.wfile.write(data)
            except (ConnectionResetError,BrokenPipeError):pass

        def do_POST(self):
            host=self.headers.get('Host','')
            permitted={f'{name}:{server.server_port}' for name in ('localhost','127.0.0.1')}
            if self.path!='/api/stop':return self.send_error(404)
            if host not in permitted or self.headers.get('Origin')!='http://'+host or self.headers.get('Content-Length','0')!='0':
                return self.send_error(403)
            if (root/'TDM_RECEIPT.json').exists():return self.send_error(409,'session already closed')
            request_stop(root,'DASHBOARD_STOP')
            self.send_body(b'{}','application/json')

        def do_GET(self):
            path=urlsplit(self.path).path
            if path=='/':
                config=root/'TDM_CONFIG.json'
                correction=('開啟' if load(config)['polarity_enabled'] else '關閉') if config.is_file() else '未知'
                page=(viewer.v2.V1/'web/index.html').read_text().replace('</nav>',
                    '<button id="stop" type="button">停止本場</button></nav><p role="status" id="lease"></p>'
                    f'<p id="polarity-status">RD 極性校正：{correction}</p>'
                    '<strong id="session-fault" role="alert" hidden></strong><p id="rf-usage"></p>')
                page=page.replace('</head>','<script defer src="/usage.js"></script><script defer src="/lease.js"></script></head>')
                return self.send_body(page.encode(),'text/html; charset=utf-8')
            if path=='/lease.js':
                return self.send_body(Path(__file__).with_name('lease.js').read_bytes(),'text/javascript')
            if path=='/api/lease':
                rec=load(root/'LEASE.json') if (root/'LEASE.json').is_file() else {'state':'WAITING'}
                rec['remaining_seconds']=max(0,(rec.get('deadline_ns',now())-now())/1e9)
                if (root/'TDM_RECEIPT.json').exists():rec['terminal']=load(root/'TDM_RECEIPT.json')['end_reason']
                return self.send_body(json.dumps(rec).encode(),'application/json')
            if path=='/api/state' and (root/'LATEST.json').exists():
                q=parse_qs(urlsplit(self.path).query)
                try:
                    path=root/'LATEST.json'
                    if 'event' in q:
                        number=int(q['event'][0])
                        if number<1 or number>load(path)['number']:raise ValueError('event out of range')
                        path=root/'events'/f'{number:04d}.json'
                    event=load(path)
                    raw=event.get('receipt')
                    rd=event.get('rd')
                    frame=event.get('frame')
                    summarized=(event['state']=='DEGRADED' or
                                (raw and not (Path(raw['path']).parent/'raw/iq.bin').is_file()) or
                                (rd and not (Path(rd['path']).parent/'original_dB.npy').is_file()) or
                                (frame and not Path(frame['path']).is_file()))
                    if summarized:
                        data=summary(root,event,q.get('map',['corrected'])[0]!='original')
                        return self.send_body(json.dumps(data,allow_nan=False).encode(),'application/json')
                except (OSError,ValueError,KeyError) as exc:
                    return self.send_error(400,str(exc))
            return super().do_GET()
    server.RequestHandlerClass=Handler
    return server


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('session',type=Path);p.add_argument('--port',type=int,default=8765)
    args=p.parse_args()
    with serve(args.session.resolve(),args.port) as http:http.serve_forever()
