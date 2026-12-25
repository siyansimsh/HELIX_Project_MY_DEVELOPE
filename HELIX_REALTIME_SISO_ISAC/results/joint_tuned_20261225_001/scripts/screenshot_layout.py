"""Screenshots of the 12/25 demo_prep_007 dashboard layout on saved 12/24 sessions: 1920x1080 viewport, zoom 1, no scrolling.

Same replay mechanics as screenshot_sensing.py (session only read; LATEST.json etc. resolve into WORK/overlay; sensing
products from offline_sensing.py's motion directory; viewer clock = the chosen event's publication time; #pairing,
#lease, #rf-usage and #stop hidden; banner "Replay of recorded session, 2026-12-24 (sensing recomputed offline)").
For every shot the page geometry is measured and stored in LAYOUT.json:
  * replay view (as captured): bottoms of the status line, the image box, the RD canvas and their caption lines,
    and the document height;
  * live-like view: the banner removed and #lease / #rf-usage / #stop shown with one line of placeholder text each
    (as during a live session after pairing), measured again, then restored before the capture;
  * every canvas: backing-store pixels against the displayed size x devicePixelRatio;
  * the diagnostics <details> state (closed by default).
Then one extra full-page capture per label with the diagnostics opened (scrolling allowed there, marked "diag_open").
The page text is checked for the tailnet suffix, URLs and pairing words; the session listing is compared before/after.
Usage: screenshot_layout.py WORK OUT LABEL=SESSION_ROOT=MOTION_DIR=T1,T2 ...   (T = segment-clock seconds)
"""
import base64
import importlib.util
import json
import sys
import threading
import time
from pathlib import Path

R = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location('replay_record', R / 'replay_video_20261224_001/scripts/replay_record.py')
rr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rr)
BANNER = 'Replay of recorded session, 2026-12-24 (sensing recomputed offline)'
CSS = ('#pairing,#lease,#rf-usage,#stop{display:none!important}'
       '#replay-banner{position:sticky;top:0;z-index:99;background:#5a2d0c;color:#fff;padding:6px 12px;font-weight:bold}')
W, H = 1920, 1080
MEASURE = r"""(() => {
  const q = s => document.querySelector(s), b = e => e ? Math.round(e.getBoundingClientRect().bottom) : null;
  const geo = () => ({status: b(q('#tuned-status')), image: b(q('.board.tuned .photo')), image_info: b(q('#frameinfo')), rd: b(q('#otard')),
    rd_info: b(q('#otardinfo')), curve: b(q('#tuned-curve')), waterfall: b(q('#wf')), iq: b(q('#iq')),
    doc_height: document.documentElement.scrollHeight, scroll_y: window.scrollY, viewport: [innerWidth, innerHeight]});
  const replay = geo();
  const st = document.createElement('style'); st.id = 'live-like';
  st.textContent = '#replay-banner{display:none!important}#lease,#rf-usage{display:block!important}#stop{display:inline-block!important}';
  document.head.appendChild(st);
  const keep = ['lease', 'rf-usage'].map(id => [id, document.getElementById(id).textContent]);
  document.getElementById('lease').textContent = '租約有效 · 剩餘 212 s · 續期 0/1（版面量測用文字）';
  document.getElementById('rf-usage').textContent = 'RF 使用 88 s / 300 s · grid 1203 / 6000（版面量測用文字）';
  const live = geo();
  st.remove(); keep.forEach(([id, t]) => { document.getElementById(id).textContent = t; });
  const dpr = window.devicePixelRatio || 1;
  const canvases = [...document.querySelectorAll('canvas')].filter(c => c.clientWidth).map(c => ({id: c.id,
    backing: [c.width, c.height], css: [c.clientWidth, c.clientHeight],
    match: c.width === Math.round(c.clientWidth*dpr) && c.height === Math.round(c.clientHeight*dpr)}));
  const text = id => (document.getElementById(id) || {}).textContent || '';
  return {replay, live, dpr, canvases, diag_open: q('#diag').open,
    status_line: ['ts-source', 'ts-crc', 'ts-recovered', 'ts-streak'].map(text),
    curve_title: q('#tuned-curve-panel h2').textContent};
})()"""


def ev(cdp, s, expr):
    return cdp.send('Runtime.evaluate', dict(expression=expr, returnByValue=True), s)['result'].get('value')


def main(work, out, items):
    work.mkdir(parents=True, exist_ok=False)
    out.mkdir(parents=True, exist_ok=False)
    sys.path.insert(0, str(R / 'demo_prep_007'))
    sys.path.insert(1, str(R / 'demo_prep_005'))
    import base  # noqa: F401
    import viewer7
    v3 = sys.modules['p3_demo003_viewer']
    clock = dict(t=None)
    v3.now = lambda: clock['t']
    log = open(work / 'chrome.log', 'x')
    cdp = rr.Cdp([rr.CHROME, '--headless=new', '--remote-debugging-pipe', f'--user-data-dir={work / "chrome"}',
                  '--no-first-run', '--no-default-browser-check', '--disable-extensions', '--hide-scrollbars',
                  '--mute-audio', f'--window-size={W},{H}', 'about:blank'], log)
    target = cdp.send('Target.createTarget', dict(url='about:blank'))['targetId']
    s = cdp.send('Target.attachToTarget', dict(targetId=target, flatten=True))['sessionId']
    cdp.send('Page.enable', session=s)
    cdp.send('Emulation.setDeviceMetricsOverride', dict(width=W, height=H, deviceScaleFactor=1, mobile=False), s)
    shots, failures = [], []
    try:
        for item in items:
            label, root, motion, times = item.split('=')
            session = (R / root).resolve()
            before = rr.listing(session)
            overlay = work / label / 'overlay'
            (overlay / 'display_loads').mkdir(parents=True)
            proot = rr.redirect_class(session, overlay)(session)
            init = json.load(open(session / 'authorizations/initial.json'))
            t0 = int(init['deadline_ns']) - int(init['seconds']) * 10**9
            pubs = sorted((int(e['published_ns']), int(e['number'])) for e in
                          json.load(open(session / 'PUBLICATIONS.json'))['events'])
            http = viewer7.serve(proot, 0, motion_dir=(R / motion).resolve())
            threading.Thread(target=http.serve_forever, daemon=True).start()
            url = f'http://127.0.0.1:{http.server_port}/'
            ts = [float(x) for x in times.split(',')]
            for i, t in enumerate(ts):
                vt = t0 + int(t * 1e9)
                number = max(k for p, k in pubs if p <= vt)
                rr.point_latest(overlay, session, number)
                clock['t'] = vt
                cdp.send('Page.navigate', dict(url=url), s)
                time.sleep(4.0)
                ev(cdp, s, "(()=>{const st=document.createElement('style');st.textContent=" + json.dumps(CSS) +
                   ";document.head.appendChild(st);const b=document.createElement('div');b.id='replay-banner';b.textContent=" +
                   json.dumps(BANNER) + ";document.body.prepend(b);window.dispatchEvent(new Event('resize'));return 1})()")
                time.sleep(2.0)
                text = ev(cdp, s, 'document.body.innerText')
                bad = [w for w in rr.FORBIDDEN if w in text]
                if bad:
                    raise SystemExit(f'forbidden text on page: {bad}')
                geo = ev(cdp, s, MEASURE)
                time.sleep(0.5)
                for view in ('replay', 'live'):
                    g = geo[view]
                    if g['scroll_y'] != 0 or max(g['status'], g['image'], g['image_info'], g['rd'], g['rd_info']) > H:
                        failures.append(f'{label} t{t}: first screen ({view}) {g}')
                if geo['diag_open']:
                    failures.append(f'{label} t{t}: diagnostics open')
                failures += [f'{label} t{t}: canvas {c}' for c in geo['canvases'] if not c['match']]
                shot = cdp.send('Page.captureScreenshot', dict(format='png', captureBeyondViewport=False), s)
                path = out / f'{label}_t{int(t):03d}_event{number:04d}.png'
                path.open('xb').write(base64.b64decode(shot['data']))
                mpath = R / motion / f'{number:04d}.json'
                motion_row = json.load(open(mpath)) if mpath.is_file() else None
                shots.append(dict(label=label, t_s=t, event=number, png=str(path), viewport=[W, H], zoom=1, scrolled=False,
                                  layout=geo, q_db=motion_row and motion_row.get('q_db'),
                                  flags=motion_row and motion_row.get('flags'), forbidden_found=bad))
                print(path.name, json.dumps(geo['replay']), json.dumps(geo['live']), flush=True)
                if i == len(ts) - 1:
                    # Supplementary: diagnostics opened, whole page (scrolling allowed for this one only).
                    ev(cdp, s, "document.getElementById('diag').open=true")
                    time.sleep(1.5)
                    h = ev(cdp, s, 'document.documentElement.scrollHeight')
                    diag = ev(cdp, s, "(()=>{const c=document.getElementById('tuned-map');return {map:[c.width,c.height,"
                                      "c.clientWidth,c.clientHeight],title:document.getElementById('tuned-map-title').textContent,"
                                      "definition:document.getElementById('tuned-definition').textContent.slice(0,40)}})()")
                    shot = cdp.send('Page.captureScreenshot', dict(format='png', captureBeyondViewport=True,
                                                                   clip=dict(x=0, y=0, width=W, height=h, scale=1)), s)
                    path = out / f'{label}_t{int(t):03d}_event{number:04d}_diag_open.png'
                    path.open('xb').write(base64.b64decode(shot['data']))
                    shots.append(dict(label=label, t_s=t, event=number, png=str(path), supplementary='diagnostics opened, '
                                      'full page', page_height=h, diag=diag))
                    print(path.name, json.dumps(diag, ensure_ascii=False), flush=True)
            http.shutdown()
            http.server_close()
            after = rr.listing(session)
            if after != before:
                raise SystemExit(f'{label}: session listing changed')
            shots.append(dict(label=label, session=str(session), source_read_only=True, files=len(before)))
    finally:
        cdp.proc.terminate()
        log.close()
    (out / 'LAYOUT.json').open('x').write(json.dumps(dict(banner=BANNER, hidden=CSS, viewport=[W, H], failures=failures,
                                                          shots=shots), indent=1, ensure_ascii=False))
    if failures:
        raise SystemExit('layout failures:\n' + '\n'.join(failures))


if __name__ == '__main__':
    main(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:])
