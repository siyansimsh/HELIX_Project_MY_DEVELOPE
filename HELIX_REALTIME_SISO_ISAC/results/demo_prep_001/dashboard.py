"""Loopback-only, read-only dashboard of published P3 TDM events."""
import argparse
import base64
import json
from functools import lru_cache
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import numpy as np

from polarity import SUB, channel_estimate, checked, load, rd, symbol_quality

HERE = Path(__file__).resolve().parent


@lru_cache(maxsize=128)
def window_metrics(grid_path, row_sha):
    row = load(grid_path)
    raw = checked(dict(row['raw'],size_bytes=97440),root=grid_path.parent,size=97440)
    tx = checked(dict(row['tx_waveform'],size_bytes=97440),size=97440)
    x, y = rd.grid(tx,16384), rd.grid(raw,1024)
    k,_ = rd.pilots()
    h = y[k,2]/x[k,2]
    channel = channel_estimate(k,h)
    valid = abs(channel)>0
    z = np.zeros_like(y)
    np.divide(y,channel[:,None],out=z,where=valid[:,None])
    keep = (abs(x)>.3) & valid[:,None]
    cloud = z[keep].ravel()[::max(1,keep.sum()//480)][:480]
    # Leave-one-pilot-out residual, including interpolation noise in the two neighbours.
    w = (k[1:-1]-k[:-2])/(k[2:]-k[:-2])
    est = np.r_[h[1],(1-w)*h[:-2]+w*h[2:],h[-2]]
    noise = np.mean(abs(h-est)**2 / np.r_[2,1+(1-w)**2+w**2,2])
    ratio = float(np.mean(abs(h)**2)/noise-1) if noise>0 else 0.
    _,evm = symbol_quality(x,y,k)
    return dict(raw_sha256=row['raw']['sha256'],seq=int(row['stamp']['seq']),lost=int(row['stamp']['lost']),
                snr_db=float(10*np.log10(ratio)) if ratio>0 else None,evm_pct=evm,
                zero_residual=bool(noise==0),iq=np.round(np.c_[cloud.real,cloud.imag],4).tolist(),
                k=k.tolist(),cfr_db=np.round(20*np.log10(np.maximum(abs(h),1e-10)),3).tolist(),
                cfr_deg=np.round(np.angle(h,deg=True),2).tolist())


@lru_cache(maxsize=8)
def map_view(path, sha, use_corrected):
    m=load(path)
    choice='corrected' if use_corrected and m.get('corrected') else 'original'
    out=dict(choice=choice,correction_enabled=m['correction_enabled'],mask=m.get('signed_mask'),
             missing=m['missing_slots'],received=len(m['windows']),n=m['aperture'],quality=m['quality'])
    if choice not in m:
        return out
    item=m[choice]
    arr=np.load(checked(item['array'],root=path.parent),allow_pickle=False)
    if arr.shape!=(m['aperture'],rd.NSC):
        raise ValueError('invalid RD shape')
    middle=rd.NSC//2
    out.update(range_bin=item['peak_range_bin'],doppler_hz=item['peak_doppler_hz'],
               range_step_m=rd.C/(2*rd.NSC*rd.SCS),hz=np.fft.fftshift(np.fft.fftfreq(len(arr),m['step_ticks']/m['tick_hz'])).tolist(),
               db=np.round(arr[:,middle-36:middle+37],2).tolist())
    return out


def view(root, event, requested_window, corrected):
    latest=root/'LATEST.json'
    if not latest.is_file():
        return dict(status='WAITING',total=0)
    last=load(checked(load(latest),root=root))
    total=last['number']
    if event is not None and not 1<=event<=total:
        raise ValueError('event out of range')
    e=last if event in (None,total) else load(root/'events'/f'{event:04d}.json')
    gate=load(checked(e['boot_gate'])) if e.get('boot_gate') else {}
    out=dict(status=e['state'],name=e['name'],event=e['number'],total=total,scope=e['scope'],
             delivery=e.get('delivery'),gate=gate.get('verdict','N/A'),image=gate.get('image','SHIM' if e['scope']=='OFFLINE_SHIM' else 'UNKNOWN'),
             elapsed_s=e['elapsed_s'],polarity_enabled=e['polarity_enabled'],rf=None,rd=None,frame=None)
    if e.get('frame'):
        f=checked(e['frame'])
        out['frame']=dict(sha256=e['frame']['sha256'],url='data:image/jpeg;base64,'+base64.b64encode(f.read_bytes()).decode('ascii'))
    if e.get('rd'):
        p=checked(e['rd'])
        out['rd']=dict(map_view(p,e['rd']['sha256'],corrected))
        out['rd']['source_burst']=p.parent.name
    if e.get('receipt'):
        p=checked(e['receipt'])
        r=load(p)
        stats=r.get('stats',r)
        n=int(stats['drain_received'])
        i=min(1,n-1) if requested_window is None else requested_window
        if not 0<=i<n:
            raise ValueError('window out of range')
        g=p.parent/f'Grid_{i}.json'
        rf=window_metrics(g,load(g)['raw']['sha256'])
        native_ms=(int(r['capture_end_ns'])-int(r['start_ns']))/1e6 if 'capture_end_ns' in r else float(r['session_seconds'])*1000
        out['rf']=dict(rf,ordinal=i,count=n,aperture=e['aperture'],done32=int(stats['done32_after']),
                       burst_ms=native_ms,
                       upload_ms=float(stats['upload_ms']) if 'upload_ms' in stats else None,
                       drain_ms=float(stats['drain_receive_save_terminal_ms']) if 'drain_receive_save_terminal_ms' in stats else None)
    return out


def serve(root,port):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            u=urlsplit(self.path)
            try:
                if u.path in ('/','/app.js','/style.css','/base.css'):
                    static={'/':('index.html','text/html'),'/app.js':('app.js','text/javascript'),
                            '/style.css':('style.css','text/css'),'/base.css':(SUB/'web/style.css','text/css')}
                    name,kind=static[u.path]
                    data=(HERE/'web'/name).read_bytes()
                elif u.path=='/api/state':
                    q=parse_qs(u.query)
                    def integer(key):
                        return int(q[key][0]) if key in q else None
                    data=json.dumps(view(root,integer('event'),integer('w'),q.get('map',['corrected'])[0]!='original'),
                                    allow_nan=False,separators=(',',':')).encode()
                    kind='application/json'
                else:
                    self.send_error(HTTPStatus.NOT_FOUND)
                    return
            except (ValueError,KeyError,OSError) as exc:
                self.send_error(HTTPStatus.BAD_REQUEST,str(exc))
                return
            self.send_response(200)
            self.send_header('Content-Type',kind+'; charset=utf-8')
            self.send_header('Content-Length',str(len(data)))
            self.send_header('Cache-Control','no-store')
            self.end_headers()
            try:
                self.wfile.write(data)
            except (BrokenPipeError,ConnectionResetError):
                pass
        def log_message(self,*_):
            pass
    return ThreadingHTTPServer(('127.0.0.1',port),Handler)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path,help='TDM or replay event directory')
    p.add_argument('--port',type=int,default=8765)
    a=p.parse_args()
    with serve(a.root.resolve(),a.port) as server:
        print(f'http://127.0.0.1:{server.server_port}  •  {a.root}',flush=True)
        server.serve_forever()
