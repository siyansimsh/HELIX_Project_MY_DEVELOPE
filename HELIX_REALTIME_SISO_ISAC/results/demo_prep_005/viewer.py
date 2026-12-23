"""demo_prep_003/viewer.py (loaded unchanged) plus the Joint V1 status strip and the relative range axis.

Display and records only:
  * /api/joint?event=N: which burst the shown image and the shown RD come from, each one's waveform
    SHA, rd_state / comm_state, and the JOINT / fallback SENSE counts up to event N;
  * both RD plots (OTA panel, ota.js; V1 heat map, app.js) label range relative to the burst's direct
    path (0), AXIS_LABEL. The served scripts are the 003 / 001 files with fixed text replacements,
    each checked to match exactly once; the source SHA-256 is pinned below;
  * a conducted session (rf_setup CONDUCTED_10DB, dashboard OTA_PANELS) gets the same OTA panels as OTA;
  * --schedule joint wording: lease.js says what one burst carries, the waterfall and the RD panel say
    "burst" (JOINT and fallback SENSE rows) instead of "SENSE burst". tdm keeps the 003 wording.
"""
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit,parse_qs

from base import load_003,R
from controller import load
from joint import AXIS_LABEL,RANGE_M

V3=load_003('viewer')
HERE=Path(__file__).resolve().parent
OTA_JS=R/'demo_prep_003/ota.js'
APP_JS=R/'demo_prep_001/web/app.js'
LEASE_JS=R/'demo_prep_003/lease.js'
PINS={OTA_JS:'b26d37b6ab5779d17b04053e2f5f6cacc3a56b8a2e5389a28646edb93631be95',
      APP_JS:'6c0211a14326a84baa6b7e7792ea71b46e933f4537064b0c9c1241067ff4540f',
      LEASE_JS:'db479b1098a4eaa1f3e92d79ad655d7ad5074b31c7067b279d90d2af571c3e73'}
LABEL_JS=json.dumps(AXIS_LABEL,ensure_ascii=False)

OTA_EDITS=[
    ("c.fillText(m.range_offsets[0]+' bin', l, h-8); c.fillText('tap '+m.tap, x0-18, h-8); c.fillText('+'+m.range_offsets[1], r-30, h-8);",
     "const ax = v.range_axis, mm = k => (k > 0 ? '+' : k < 0 ? '−' : '')+Math.abs(k*ax.bin_m).toFixed(1)+' m';\n"
     "    c.fillText(mm(m.range_offsets[0]), l, h-8); c.fillText('0', x0-4, h-8); c.fillText(mm(m.range_offsets[1]), r-52, h-8);"),
    ("'burst '+m.burst, mode,",
     "(m.role === 'JOINT' ? 'JOINT burst ' : m.fallback ? 'SENSE（備援）burst ' : 'SENSE burst ')+m.burst+' · 波形 '+String(m.waveform_sha256).slice(0, 8), mode,"),
    ("'tap '+m.tap+'（'+m.tap_m.toFixed(1)+' m）',",
     "'距離：'+v.range_axis.label, '直達路徑原始格位 '+m.direct_raw_bin,"),
    # Waterfall and empty RD panel: a joint session's rows are JOINT and fallback SENSE bursts.
    ("c.fillText('尚無完整 aperture 的 SENSE burst', l, (t+b)/2);",
     "c.fillText(window.JOINT_SCHEDULE ? '尚無完整 aperture 的 burst' : '尚無完整 aperture 的 SENSE burst', l, (t+b)/2);"),
    ("' 個 SENSE burst · '+mode+",
     "(window.JOINT_SCHEDULE ? ' 個 burst（JOINT 與備援 SENSE）· ' : ' 個 SENSE burst · ')+mode+"),
]
LEASE_EDITS=[
    ("document.getElementById('sense-policy').textContent='每 '+lease.sense_every+' 張 JPEG 配 1 個 SENSE · RD 年齡 '+",
     "document.getElementById('sense-policy').textContent=(window.JOINT_SCHEDULE ? 'joint：每個 burst 送 1 張 JPEG，'+"
     "'同一個 TB 重播 '+window.JOINT_REPLAYS+' 次，影像與 RD 來自同一個 burst；沒有新 JPEG 時改發 frame101 SENSE' : "
     "'每 '+lease.sense_every+' 張 JPEG 配 1 個 SENSE')+' · RD 年齡 '+"),
]
APP_EDITS=[
    ("c.fillText('−36',l,h-6);c.fillText('0',(l+r)/2,h-6);c.fillText('+36 bin',r-50,h-6);",
     "const st=36*m.range_step_m;c.fillText('−'+st.toFixed(1)+' m',l,h-6);c.fillText('0',(l+r)/2,h-6);c.fillText('+'+st.toFixed(1)+' m',r-62,h-6);"),
    ("m.db?'峰值 bin '+m.range_bin+' · '+fmt(m.doppler_hz)+' Hz · ±'+fmt(36*m.range_step_m)+' m · −50 到 0 dB':m.quality,",
     "m.db?'距離：'+JOINT_RANGE_LABEL+' · 0 = 峰值格（直達路徑），原始格位 '+m.range_bin+' · '+fmt(m.doppler_hz)+' Hz · −50 到 0 dB':m.quality,"),
]
PAGE_EDITS=[
    ('直達 tap ±8 bin · ±300 Hz','直達路徑 ±8 格 · ±300 Hz'),
]
JOINT_PAGE_EDITS=[
    ('每個 SENSE burst 直達 tap 的 Doppler 剖面','每個 burst（JOINT 與備援 SENSE）直達路徑的 Doppler 剖面'),
]
JOINT_STRIP=('<section id="joint-strip" aria-live="polite"><strong id="joint-same">等待 burst</strong>'
             '<span id="joint-image"></span><span id="joint-rd"></span><span id="joint-state"></span>'
             '<span id="joint-counts"></span></section>')
JOINT_CSS=('<style>#joint-strip{display:flex;flex-wrap:wrap;gap:6px 18px;align-items:center;margin:0 0 10px;'
           'padding:8px 12px;border:1px solid #33464d;border-radius:6px;font-size:.9rem}'
           '#joint-same.same{color:#7fd8bd}#joint-same.split{color:#e8b56a}</style>')


def edited(path,edits,prefix=''):
    data=path.read_bytes()
    if hashlib.sha256(data).hexdigest()!=PINS[path]:raise ValueError(f'{path.name} changed; review the display edits')
    text=data.decode()
    for old,new in edits:
        if text.count(old)!=1:raise ValueError(f'{path.name}: display edit anchor')
        text=text.replace(old,new)
    return (prefix+text).encode()


def schedule_js(root):
    cfg=load(root/'TDM_CONFIG.json') if (root/'TDM_CONFIG.json').is_file() else {}
    joint=bool(cfg.get('joint'))
    return (f'window.JOINT_SCHEDULE={json.dumps(joint)};window.JOINT_REPLAYS='
            f'{json.dumps((cfg.get("joint") or {}).get("replays"))};\n')


def page_edit(page,cfg=None):
    cfg=cfg or {}
    if cfg.get('dashboard')=='OTA_PANELS' and 'class="board ota4"' not in page:page=V3.ota_page(page)
    for old,new in PAGE_EDITS+(JOINT_PAGE_EDITS if cfg.get('joint') else []):
        if old in page:page=page.replace(old,new)
    for anchor in ('<div class="board ota4">','<div class="board">'):
        if page.count(anchor)==1:
            page=page.replace(anchor,JOINT_STRIP+anchor)
            break
    else:raise ValueError('dashboard board anchor')
    return page.replace('</head>',JOINT_CSS+'<script defer src="/joint.js"></script></head>')


class Progress:
    """Counts per event, cached (events never change once written)."""
    def __init__(self,root):
        self.root=root
        self.rows={}

    def upto(self,n):
        for k in range(1,n+1):
            if k not in self.rows:
                e=load(self.root/'events'/f'{k:04d}.json')
                self.rows[k]=(e['role'],bool(e.get('joint_fallback')),e.get('rd_state'),e.get('comm_state'))
        rows=[self.rows[k] for k in range(1,n+1)]
        joint=sum(r[0]=='JOINT' for r in rows)
        fallback=sum(r[0]=='SENSE' and r[1] for r in rows)
        return dict(joint=joint,fallback_sense=fallback,sense=sum(r[0]=='SENSE' and not r[1] for r in rows),
                    comm=sum(r[0]=='COMM' for r in rows),
                    fallback_share=fallback/(joint+fallback) if joint+fallback else None,
                    joint_crc_pass=sum(r[0]=='JOINT' and r[3]=='CRC_PASS' for r in rows),
                    joint_rd_complete=sum(r[0]=='JOINT' and r[2]=='COMPLETE' for r in rows))


def joint_state(root,progress,number):
    e=load(root/'events'/f'{number:04d}.json')
    cfg=load(root/'TDM_CONFIG.json')
    return dict(event=number,role=e['role'],name=e['name'],state=e['state'],rd_state=e.get('rd_state'),
                comm_state=e.get('comm_state'),delivery=e.get('delivery'),schedule=cfg.get('schedule','tdm'),
                image_source=e.get('image_source'),rd_source=e.get('rd_source'),same_burst=e.get('same_burst'),
                fallback=e.get('joint_fallback'),direct_path=e.get('direct_path'),
                waveform_sha256=(e.get('joint') or {}).get('waveform_sha256'),
                crc_policy=e.get('crc_policy'),counts=progress.upto(number),
                range_axis=dict(label=AXIS_LABEL,bin_m=RANGE_M,zero='DIRECT_PATH',alignment='INTEGER_BIN'))


def serve(root,port):
    server=V3.serve(root,port)
    progress=Progress(root)
    class Handler(server.RequestHandlerClass):
        def send_body(self,data,kind):
            if kind.startswith('text/html') and urlsplit(self.path).path=='/':
                cfg=load(root/'TDM_CONFIG.json') if (root/'TDM_CONFIG.json').is_file() else {}
                data=page_edit(data.decode(),cfg).encode()
            return super().send_body(data,kind)

        def do_GET(self):
            path=urlsplit(self.path).path
            try:
                if path=='/ota.js':
                    return self.send_body(edited(OTA_JS,OTA_EDITS,schedule_js(root)),'text/javascript')
                if path=='/lease.js':
                    return self.send_body(edited(LEASE_JS,LEASE_EDITS,schedule_js(root)),'text/javascript')
                if path=='/app.js':
                    return self.send_body(edited(APP_JS,APP_EDITS,f'const JOINT_RANGE_LABEL={LABEL_JS};\n'),'text/javascript')
                if path=='/joint.js':
                    return self.send_body(HERE.joinpath('joint.js').read_bytes(),'text/javascript')
                if path=='/api/joint':
                    if not (root/'LATEST.json').exists():
                        return self.send_body(b'{"status":"WAITING"}','application/json')
                    q=parse_qs(urlsplit(self.path).query)
                    latest=load(root/'LATEST.json')['number']
                    n=int(q['event'][0]) if 'event' in q else latest
                    if not 1<=n<=latest:raise ValueError('event out of range')
                    return self.send_body(json.dumps(joint_state(root,progress,n),allow_nan=False).encode(),'application/json')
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
