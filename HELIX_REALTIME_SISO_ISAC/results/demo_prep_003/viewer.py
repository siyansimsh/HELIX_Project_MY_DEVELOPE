"""Loopback V3 dashboard, STOP control and per-frame live JPEG load receipts."""
import base64
import json
import threading
from urllib.parse import urlsplit,parse_qs
from base import D
from lease import request_stop,now
from controller import load,atomic_json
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

# OTA sessions (TDM_CONFIG rf_setup VERT2450_OTA, OTA demo and OTA runs alike): four main panels
# (received image, OTA Range-Doppler, direct-tap Doppler waterfall, equalized constellation); CFR
# magnitude/phase, the V1 RD heat map and the metric row move into a collapsed <details>. Every V1
# element id stays, so app.js is unchanged; ota.js draws the two new canvases from /api/ota.
OTA_BOARD='''<div class="board ota4"><article><h2>接收影像</h2>'''
OTA_RD='''<article id="ota-rd-panel"><h2>Range–Doppler</h2><div class="ota-ctl"><label>顯示 <select id="rdmode">
<option value="mti_amp">MTI＋amp_mean</option><option value="mti">MTI</option><option value="raw">原始</option></select></label>
<label><input type="checkbox" id="rdzoom" checked> 直達 tap ±8 bin · ±300 Hz</label></div>
<canvas id="otard" aria-label="每個 burst 自己的直達 tap 附近 Range–Doppler"></canvas><p id="otardinfo">等待感測 burst</p></article>
<article><h2>Doppler 瀑布圖 · 直達 tap</h2><canvas id="wf" aria-label="每個 SENSE burst 直達 tap 的 Doppler 剖面，最新在上"></canvas><p id="wfinfo">等待感測 burst</p></article>'''
OTA_CSS='''<style>.ota4{grid-template-columns:repeat(2,minmax(0,1fr))}.ota4 canvas,.ota4 .photo{height:clamp(220px,22vw,330px)}
.ota-ctl{display:flex;flex-wrap:wrap;align-items:center;gap:14px;margin:-4px 0 8px;font-size:.9rem}
.ota-ctl label{display:flex;align-items:center;gap:6px}.ota-ctl input[type=checkbox]{width:16px;height:16px;margin:0}#diag{margin-top:14px}
#diag summary{cursor:pointer;color:#aebdbf;padding:8px 0}#diag .plots canvas{height:200px}</style>'''


def ota_page(page):
    head=page.index('<div class="board">');tail=page.index('</main>')
    old=page[head:tail]
    image=old[old.index('<div class="photo">'):old.index('</article>')+len('</article>')]
    rd=old[old.index('<article><h2>Range–Doppler</h2>'):]
    rd=rd[:rd.index('</article>')+len('</article>')]
    iq=old[old.index('<article><h2>等化星座</h2>'):]
    iq=iq[:iq.index('</article>')+len('</article>')]
    mag=old[old.index('<article><h2>CFR 振幅</h2>'):]
    mag=mag[:mag.index('</article>')+len('</article>')]
    arg=old[old.index('<article><h2>CFR 相位</h2>'):]
    arg=arg[:arg.index('</article>')+len('</article>')]
    metrics='<section class="metrics" id="metrics"></section>'
    if page.count(metrics)!=1:raise ValueError('dashboard page layout')
    page=page.replace(metrics,'')
    head=page.index('<div class="board">');tail=page.index('</main>')
    new=(OTA_BOARD+image+OTA_RD+iq+'</div><details id="diag"><summary>診斷：CFR 振幅、CFR 相位、V1 RD 熱圖、指標（預設收起）</summary>'
         +metrics+'<div class="plots">'+mag+arg+rd.replace('<h2>Range–Doppler</h2>','<h2>V1 Range–Doppler（±36 bin）</h2>')+'</div></details>')
    page=page[:head]+new+page[tail:]
    return page.replace('</head>',OTA_CSS+'<script defer src="/ota.js"></script></head>')


def serve(root,port):
    server=viewer.serve(root,port)
    write_lock=threading.Lock()
    class Handler(server.RequestHandlerClass):
        def log_message(self,*args):
            pass

        def send_body(self,data,kind):
            self.send_response(200);self.send_header('Content-Type',kind)
            self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(data)))
            self.end_headers()
            try:self.wfile.write(data)
            except (ConnectionResetError,BrokenPipeError):pass

        def do_POST(self):
            host=self.headers.get('Host','')
            permitted={f'{name}:{server.server_port}' for name in ('localhost','127.0.0.1')}
            if self.path not in ('/api/stop','/api/jpeg-loaded'):return self.send_error(404)
            if host not in permitted or self.headers.get('Origin')!='http://'+host:
                return self.send_error(403)
            if (root/'TDM_RECEIPT.json').exists():return self.send_error(409,'session already closed')
            if self.path=='/api/jpeg-loaded':
                received=now()
                try:
                    n=int(self.headers.get('Content-Length','0'))
                    if not 0<n<=256 or self.headers.get('Content-Type')!='application/json':raise ValueError()
                    data=json.loads(self.rfile.read(n))
                    number=data['event']
                    if type(number)!=int or number<1:raise ValueError()
                    event=load(root/'events'/f'{number:04d}.json')
                    frame=event['frame']
                    fid=int(Path(frame['path']).stem)
                    if data['id']!=fid or data['sha256']!=frame['sha256']:raise ValueError()
                    with write_lock:
                        path=root/'display_loads'/f'{fid:08d}.json'
                        if not path.exists():
                            atomic_json(path,dict(frame_id=fid,sha256=frame['sha256'],onload_host_ns=received))
                except (OSError,TypeError,ValueError,KeyError):return self.send_error(400,'invalid frame')
                return self.send_body(b'{}','application/json')
            if self.headers.get('Content-Length','0')!='0':return self.send_error(400)
            request_stop(root,'DASHBOARD_STOP')
            self.send_body(b'{}','application/json')

        def do_GET(self):
            path=urlsplit(self.path).path
            if path=='/api/phone-pairing':
                if self.headers.get('Host') not in {f'{h}:{server.server_port}' for h in ('127.0.0.1','localhost')}:
                    return self.send_error(403)
                phone=getattr(server,'phone',None)
                data=phone.pairing_display() if phone else None
                return self.send_body(json.dumps(data).encode(),'application/json')
            if path=='/':
                config=root/'TDM_CONFIG.json'
                correction=('開啟' if load(config)['polarity_enabled'] else '關閉') if config.is_file() else '未知'
                page=(viewer.v2.V1/'web/index.html').read_text().replace('</nav>',
                    '<button id="stop" type="button">停止本場</button></nav><p role="status" id="lease"></p>'
                    f'<p id="polarity-status">RD 極性校正：{correction}</p>'
                    '<p id="sense-policy"></p><section id="pairing" hidden>'
                    '<img id="pair-qr" alt="手機配對 QR"><span id="pair-pin"></span></section>'
                    '<strong id="session-fault" role="alert" hidden></strong><p id="rf-usage"></p>')
                page=page.replace('</head>','<script defer src="/usage.js"></script><script defer src="/lease.js"></script></head>')
                if config.is_file() and load(config).get('rf_setup')=='VERT2450_OTA':page=ota_page(page)
                return self.send_body(page.encode(),'text/html; charset=utf-8')
            if path=='/ota.js':
                return self.send_body(Path(__file__).with_name('ota.js').read_bytes(),'text/javascript')
            if path=='/api/ota' and (root/'LATEST.json').exists():
                q=parse_qs(urlsplit(self.path).query)
                try:
                    if getattr(server,'ota_live',None) is None:
                        import ota_live
                        server.ota_live=ota_live.Live(root)
                    latest=load(root/'LATEST.json')['number']
                    upto=int(q['event'][0]) if 'event' in q else latest
                    if not 1<=upto<=latest:raise ValueError('event out of range')
                    data=server.ota_live.view(upto,q.get('mode',['mti_amp'])[0],q.get('zoom',['1'])[0]!='0')
                    return self.send_body(json.dumps(data,allow_nan=False).encode(),'application/json')
                except (OSError,ValueError,KeyError) as exc:
                    return self.send_error(400,str(exc))
            if path=='/lease.js':
                return self.send_body(Path(__file__).with_name('lease.js').read_bytes(),'text/javascript')
            if path=='/api/lease':
                rec=load(root/'LEASE.json') if (root/'LEASE.json').is_file() else {'state':'WAITING'}
                rec['sense_every']=load(root/'TDM_CONFIG.json').get('sense_every',1)
                latest=load(root/'LATEST.json') if (root/'LATEST.json').exists() else {}
                rd=latest.get('rd')
                rec['rd_age_s']=None
                if rd:
                    metadata=load(viewer.checked(rd))
                    burst=load(viewer.checked(metadata['burst_receipt']))
                    rec['rd_age_s']=max(0,(now()-int(burst['capture_end_ns']))/1e9)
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
                    corrected=q.get('map',['corrected'])[0]!='original'
                    ordinal=int(q['w'][0]) if 'w' in q else None
                    data=summary(root,event,corrected) if summarized else viewer.state(root,event['number'],ordinal,corrected)
                    if data.get('frame'):
                        data['frame']['id']=int(Path(frame['path']).stem)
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
