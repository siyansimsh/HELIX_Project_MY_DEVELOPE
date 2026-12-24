"""Screenshots of the demo_prep_007 dashboard (viewer7: tuned strip + sensing panels) on saved 12/24 sessions.

The session is only read: as in replay_video_20261224_001/scripts/replay_record.py (Redirect, point_latest, Cdp, listing
loaded from that file), LATEST.json / display_loads / TDM_RECEIPT.json / STOP_REQUEST.json resolve into WORK/overlay,
and the sensing products come from offline_sensing.py's motion directory (viewer7 motion_dir). The page is the live
view at the chosen event (LATEST = that event, viewer clock = its publication time). #pairing, #lease, #rf-usage and #stop
are hidden and a banner says "Replay of recorded session, 2026-12-24 (sensing recomputed offline)". The page text is
checked for the tailnet suffix, URLs and pairing words; the session listing is compared before and after.
Usage: screenshot_sensing.py WORK OUT LABEL=SESSION_ROOT=MOTION_DIR=T1,T2 ...   (T = segment-clock seconds)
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
                  '--mute-audio', '--window-size=1920,1700', 'about:blank'], log)
    target = cdp.send('Target.createTarget', dict(url='about:blank'))['targetId']
    s = cdp.send('Target.attachToTarget', dict(targetId=target, flatten=True))['sessionId']
    cdp.send('Page.enable', session=s)
    cdp.send('Emulation.setDeviceMetricsOverride', dict(width=1920, height=1700, deviceScaleFactor=1, mobile=False), s)
    shots = []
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
            for t in [float(x) for x in times.split(',')]:
                vt = t0 + int(t * 1e9)
                number = max(k for p, k in pubs if p <= vt)
                rr.point_latest(overlay, session, number)
                clock['t'] = vt
                cdp.send('Page.navigate', dict(url=url), s)
                time.sleep(4.0)
                js = ("(()=>{const st=document.createElement('style');st.textContent=" + json.dumps(CSS) +
                      ";document.head.appendChild(st);const b=document.createElement('div');b.id='replay-banner';b.textContent=" +
                      json.dumps(BANNER) + ";document.body.prepend(b);document.body.style.zoom='0.8';return 1})()")
                cdp.send('Runtime.evaluate', dict(expression=js), s)
                time.sleep(2.0)
                text = cdp.send('Runtime.evaluate', dict(expression='document.body.innerText', returnByValue=True), s)['result']['value']
                bad = [w for w in rr.FORBIDDEN if w in text]
                if bad:
                    raise SystemExit(f'forbidden text on page: {bad}')
                shot = cdp.send('Page.captureScreenshot', dict(format='png', captureBeyondViewport=False), s)
                path = out / f'{label}_t{int(t):03d}_event{number:04d}.png'
                path.open('xb').write(base64.b64decode(shot['data']))
                motion_row = json.load(open(R / motion / f'{number:04d}.json')) if (R / motion / f'{number:04d}.json').is_file() else None
                shots.append(dict(label=label, t_s=t, event=number, png=str(path), q_db=motion_row and motion_row.get('q_db'),
                                  flags=motion_row and motion_row.get('flags'), forbidden_found=bad))
                print(path.name, flush=True)
            http.shutdown()
            http.server_close()
            after = rr.listing(session)
            if after != before:
                raise SystemExit(f'{label}: session listing changed')
            shots.append(dict(label=label, session=str(session), source_read_only=True, files=len(before)))
    finally:
        cdp.proc.terminate()
        log.close()
    (out / 'SHOTS.json').open('x').write(json.dumps(dict(banner=BANNER, hidden=CSS, shots=shots), indent=1, ensure_ascii=False))


if __name__ == '__main__':
    main(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:])
