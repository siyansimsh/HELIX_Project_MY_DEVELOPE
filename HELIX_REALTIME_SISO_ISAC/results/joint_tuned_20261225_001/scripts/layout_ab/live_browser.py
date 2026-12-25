"""Keep a headless Chrome (1920x1080) on a loopback session's dashboard while it runs; measure the first screen and
take screenshots at given seconds after the page opened. Usage: live_browser.py DEMO_LOG OUTDIR T1,T2,... MAX_S"""
import base64
import importlib.util
import json
import re
import sys
import time
from pathlib import Path

R = Path('/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results')
_spec = importlib.util.spec_from_file_location('replay_record', R / 'replay_video_20261224_001/scripts/replay_record.py')
rr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rr)
_lspec = importlib.util.spec_from_file_location('screenshot_layout', R / 'joint_tuned_20261225_001/scripts/screenshot_layout.py')
sl = importlib.util.module_from_spec(_lspec)
_lspec.loader.exec_module(sl)

log_path, out, times, max_s = Path(sys.argv[1]), Path(sys.argv[2]), [float(x) for x in sys.argv[3].split(',')], float(sys.argv[4])
out.mkdir(parents=True, exist_ok=False)
t_start = time.time()
url = None
while url is None and time.time() - t_start < 120:
    if log_path.is_file():
        m = re.search(r'Dashboard (http://127\.0\.0\.1:\d+)', log_path.read_text(errors='replace'))
        url = m and m.group(1)
    time.sleep(0.5)
if not url:
    raise SystemExit('no dashboard URL')
log = open(out / 'chrome.log', 'x')
cdp = rr.Cdp([rr.CHROME, '--headless=new', '--remote-debugging-pipe', f'--user-data-dir={out / "chrome"}', '--no-first-run',
              '--no-default-browser-check', '--disable-extensions', '--hide-scrollbars', '--mute-audio',
              '--window-size=1920,1080', 'about:blank'], log)
target = cdp.send('Target.createTarget', dict(url='about:blank'))['targetId']
s = cdp.send('Target.attachToTarget', dict(targetId=target, flatten=True))['sessionId']
cdp.send('Page.enable', session=s)
cdp.send('Emulation.setDeviceMetricsOverride', dict(width=1920, height=1080, deviceScaleFactor=1, mobile=False), s)
cdp.send('Page.navigate', dict(url=url + '/'), s)
opened = time.time()
res = []
try:
    for t in times:
        time.sleep(max(0, opened + t - time.time()))
        if len(sys.argv) > 5 and sys.argv[5] == 'nomeasure':
            shot = cdp.send('Page.captureScreenshot', dict(format='png', captureBeyondViewport=False), s)
            p = out / f'live_t{int(t):03d}.png'
            p.open('xb').write(base64.b64decode(shot['data']))
            res.append(dict(t=t, png=str(p)))
            continue
        geo = sl.ev(cdp, s, sl.MEASURE)
        live_text = sl.ev(cdp, s, "[...['lease','rf-usage','pairing']].map(i=>{const e=document.getElementById(i);"
                                  "return [i, e.hidden, e.textContent.slice(0,80), Math.round(e.getBoundingClientRect().height)]})")
        shot = cdp.send('Page.captureScreenshot', dict(format='png', captureBeyondViewport=False), s)
        p = out / f'live_t{int(t):03d}.png'
        p.open('xb').write(base64.b64decode(shot['data']))
        res.append(dict(t=t, png=str(p), replay_view_as_is=geo['replay'], status=geo['status_line'], live=live_text,
                        canvases_ok=all(c['match'] for c in geo['canvases'])))
        print(json.dumps(res[-1], ensure_ascii=False), flush=True)
    time.sleep(max(0, t_start + max_s - time.time()))
finally:
    cdp.proc.terminate()
    log.close()
(out / 'LIVE.json').open('x').write(json.dumps(dict(url=url, shots=res), indent=1, ensure_ascii=False))
