"""Headless Chrome (1920x1080) on a webcam loopback session's dashboard (live mode) while it runs. Every second: the
status line texts, whether the outage notice is shown, and a phone-wording check (text and alt/title/aria-label
attributes of the whole page); screenshots at the given seconds after the page opened.
Usage: webcam_browser.py DEMO_LOG OUTDIR T1,T2,... MAX_S   (OUTDIR created with exist_ok=False)"""
import base64
import importlib.util
import json
import re
import sys
import time
from pathlib import Path

R = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location('replay_record', R / 'replay_video_20261224_001/scripts/replay_record.py')
rr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rr)

PROBE = r"""(() => {
  const t = id => { const e = document.getElementById(id); return e ? e.textContent : null; };
  const o = document.getElementById('webcam-outage');
  const attrs = [...document.querySelectorAll('[alt],[title],[aria-label]')]
    .map(e => [e.getAttribute('alt'), e.getAttribute('title'), e.getAttribute('aria-label')].join(' ')).join(' ');
  const all = document.body.innerText + ' ' + attrs + ' ' + document.title;
  const f = document.getElementById('frame');
  return {camera: t('ts-camera'), latency: t('ts-webcam-latency'), source: t('ts-source'),
          outage_shown: o ? !o.hidden : null, outage: o && !o.hidden ? o.textContent : null,
          phone_words: (all.match(/手機|phone/gi) || []).length,
          frame: f ? (f.dataset.identity || null) : null,
          status_bottom: Math.round(document.getElementById('tuned-status').getBoundingClientRect().bottom)};
})()"""


def ev(cdp, s, expr):
    return cdp.send('Runtime.evaluate', dict(expression=expr, returnByValue=True), s)['result'].get('value')


def main():
    log_path, out = Path(sys.argv[1]), Path(sys.argv[2])
    times, max_s = [float(x) for x in sys.argv[3].split(',')], float(sys.argv[4])
    out.mkdir(parents=True, exist_ok=False)
    t0 = time.time()
    url = None
    while url is None and time.time() - t0 < 150:
        if log_path.is_file():
            m = re.search(r'Dashboard (http://127\.0\.0\.1:\d+)', log_path.read_text(errors='replace'))
            url = m and m.group(1)
        time.sleep(.5)
    if not url:
        raise SystemExit('no dashboard URL')
    log = open(out / 'chrome.log', 'x')
    cdp = rr.Cdp([rr.CHROME, '--headless=new', '--remote-debugging-pipe', f'--user-data-dir={out / "chrome"}',
                  '--no-first-run', '--no-default-browser-check', '--disable-extensions', '--hide-scrollbars',
                  '--mute-audio', '--window-size=1920,1080', 'about:blank'], log)
    target = cdp.send('Target.createTarget', dict(url='about:blank'))['targetId']
    s = cdp.send('Target.attachToTarget', dict(targetId=target, flatten=True))['sessionId']
    cdp.send('Page.enable', session=s)
    cdp.send('Emulation.setDeviceMetricsOverride', dict(width=1920, height=1080, deviceScaleFactor=1, mobile=False), s)
    cdp.send('Page.navigate', dict(url=url + '/'), s)
    opened = time.time()
    samples, shots, pending = [], [], sorted(times)
    try:
        while time.time() - opened < max_s:
            try:
                row = ev(cdp, s, PROBE)
            except Exception as exc:      # page gone (session closed) or not yet loaded
                row = dict(error=str(exc)[:120])
            row = dict(row or {}, t=round(time.time() - opened, 2), monotonic_ns=time.monotonic_ns())
            samples.append(row)
            if pending and time.time() - opened >= pending[0]:
                t = pending.pop(0)
                shot = cdp.send('Page.captureScreenshot', dict(format='png', captureBeyondViewport=False), s)
                p = out / f'live_t{int(t):03d}.png'
                p.open('xb').write(base64.b64decode(shot['data']))
                shots.append(dict(t=t, png=p.name, probe=row))
                print(json.dumps(shots[-1], ensure_ascii=False), flush=True)
            time.sleep(1)
    finally:
        cdp.proc.terminate()
        log.close()
        (out / 'LIVE.json').open('x').write(json.dumps(dict(url=url, shots=shots, samples=samples), indent=1,
                                                       ensure_ascii=False))


if __name__ == '__main__':
    main()
