#!/usr/bin/env python3
"""Record a replay of a saved joint session in the real dashboard, at the original speed (offline, no RF).

Usage: replay_record.py SESSION_ROOT WORK_DIR OUT_DIR --start S --end E [--width W --height H]

* SESSION_ROOT is only read. The dashboard (demo_prep_005/viewer.py, unchanged) is given the session path as
  a Path subclass (Redirect) whose children named in OWN resolve into WORK_DIR/overlay instead: LATEST.json
  (a symlink to the session's own events/NNNN.json, moved by the replay clock), display_loads/ (empty),
  TDM_RECEIPT.json and STOP_REQUEST.json (absent). Every other path, including the identity checks of the
  joint RD reference (folder == root/p3_run/Burst_N), is the session's own path, read and SHA-checked by the
  viewer. TDM_RECEIPT.json is absent so the page looks as during the session; the dashboard POSTs then write
  only into WORK_DIR/overlay. The lease and RF-usage lines (#lease, #rf-usage) would show the end-of-session
  LEASE.json / USAGE.json, and STOP has no meaning in a replay: these three elements are hidden by CSS.
* Clock: S and E are seconds on the segment clock of joint_v1_board_entry_20261223_001/scripts/segment_rd.py
  (t0 = authorizations/initial.json deadline_ns - seconds * 1e9, CLOCK_MONOTONIC). The replay clock is
  vt = t0 + S + (time since the recording started); LATEST.json points at the newest event with
  published_ns <= vt (PUBLICATIONS.json), and the viewer's now() returns vt (lease countdown, RD age).
* Browser: google-chrome --headless=new over --remote-debugging-pipe (CDP, no extra packages). A fixed banner
  "Replay of recorded session, 2026-12-24" is added to the page; the pairing section (#pairing) is hidden by
  CSS (with #lease, #rf-usage, #stop). The page text is checked for the tailnet domain suffix, URLs and pairing content before and after recording.
* Frames: Page.startScreencast (JPEG); each frame lasts until the next one (CDP timestamps); ffmpeg (libx264)
  writes OUT_DIR/<name>.mp4 at 30 fps, constant frame rate.
* Before and after: (path, size, mtime_ns) of every file under SESSION_ROOT must be unchanged.
Outputs with mode 'x': OUT_DIR/RECORD.json, OUT_DIR/<name>.mp4, OUT_DIR/stills/*.jpg."""
import argparse, base64, hashlib, json, os, subprocess, sys, threading, time, urllib.request
from pathlib import Path

R = Path(__file__).resolve().parents[2]
FFMPEG = Path('/home/lab609/HELIX_Project_My_Develope/tools/helix_mp4_file_demo/deps/ffmpeg/usr')
CHROME = '/usr/bin/google-chrome'
OWN = {'LATEST.json', 'display_loads', 'TDM_RECEIPT.json', 'STOP_REQUEST.json'}
BANNER = 'Replay of recorded session, 2026-12-24'
FORBIDDEN = ('.'.join(('ts', 'net')), 'https://', 'http://', 'tailscale', '配對碼')  # tailnet domain suffix first


def listing(root):
    out = []
    for dp, dn, fn in os.walk(root):
        for n in sorted(fn + [d for d in dn if os.path.islink(os.path.join(dp, d))]):
            p = os.path.join(dp, n)
            st = os.lstat(p)
            out.append((os.path.relpath(p, root), st.st_size, st.st_mtime_ns))
    return sorted(out)


def redirect_class(session, overlay):
    base = type(Path())

    class Redirect(base):
        def __truediv__(self, key):
            if key in OWN and Path(str(self)) == session:
                return Path(overlay) / key
            return base.__truediv__(self, key)
    return Redirect


def point_latest(overlay, session, number):
    tmp = overlay / '.LATEST.tmp'
    if tmp.is_symlink() or tmp.exists():
        tmp.unlink()
    os.symlink(session / 'events' / f'{number:04d}.json', tmp)
    os.replace(tmp, overlay / 'LATEST.json')


class Cdp:
    """Chrome DevTools Protocol over --remote-debugging-pipe (fd 3 commands in, fd 4 messages out)."""
    def __init__(self, args, log):
        to_r, self.to_w = os.pipe()
        self.from_r, from_w = os.pipe()

        def child():
            os.dup2(to_r, 3)
            os.dup2(from_w, 4)
        self.proc = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT, pass_fds=(3, 4), preexec_fn=child)
        os.close(to_r)
        os.close(from_w)
        self.n = 0
        self.lock = threading.Lock()
        self.replies, self.events, self.handlers = {}, [], {}
        self.cv = threading.Condition()
        threading.Thread(target=self.reader, daemon=True).start()

    def reader(self):
        buf = b''
        while True:
            chunk = os.read(self.from_r, 1 << 20)
            if not chunk:
                return
            buf += chunk
            while b'\0' in buf:
                msg, buf = buf.split(b'\0', 1)
                m = json.loads(msg)
                if 'id' in m:
                    with self.cv:
                        self.replies[m['id']] = m
                        self.cv.notify_all()
                else:
                    h = self.handlers.get(m.get('method'))
                    if h:
                        h(m)
                    with self.cv:
                        self.events.append(m.get('method'))
                        self.cv.notify_all()

    def send(self, method, params=None, session=None, wait=True, timeout=60):
        with self.lock:
            self.n += 1
            i = self.n
            m = dict(id=i, method=method, params=params or {})
            if session:
                m['sessionId'] = session
            os.write(self.to_w, json.dumps(m).encode() + b'\0')
        if not wait:
            return None
        end = time.monotonic() + timeout
        with self.cv:
            while i not in self.replies:
                if not self.cv.wait(max(0.0, end - time.monotonic())):
                    raise TimeoutError(method)
            r = self.replies.pop(i)
        if 'error' in r:
            raise RuntimeError(f'{method}: {r["error"]}')
        return r.get('result', {})

    def wait_event(self, method, timeout=60):
        end = time.monotonic() + timeout
        with self.cv:
            while method not in self.events:
                if not self.cv.wait(max(0.0, end - time.monotonic())):
                    raise TimeoutError(method)
            self.events.remove(method)


def page_text(cdp, s):
    js = ("JSON.stringify({text:document.body.innerText,html_len:document.documentElement.outerHTML.length,"
          "pairing_hidden:(()=>{const p=document.getElementById('pairing');return !p||p.hidden||"
          "getComputedStyle(p).display==='none'})(),"
          "qr_src:(document.getElementById('pair-qr')||{}).src||'',pin:(document.getElementById('pair-pin')||{}).textContent||''})")
    r = cdp.send('Runtime.evaluate', dict(expression=js, returnByValue=True), s)
    return json.loads(r['result']['value'])


def check_text(state):
    low = state['text'].lower()
    bad = [w for w in FORBIDDEN if w.lower() in low]
    return dict(forbidden_found=bad, pairing_hidden=state['pairing_hidden'], qr_src_empty=not state['qr_src'],
                pin_empty=not state['pin'].strip(), banner_present=BANNER in state['text'])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('session', type=Path)
    ap.add_argument('work', type=Path)
    ap.add_argument('out', type=Path)
    ap.add_argument('--start', type=float, required=True)
    ap.add_argument('--end', type=float, required=True)
    ap.add_argument('--width', type=int, default=1600)
    ap.add_argument('--height', type=int, default=1000)
    ap.add_argument('--name', default='replay_boot11_joint')
    ap.add_argument('--preroll', type=float, default=20.0)
    ap.add_argument('--zoom', type=float, default=1.0)
    a = ap.parse_args()
    session = a.session.resolve()
    before = listing(session)
    a.work.mkdir(parents=True, exist_ok=False)
    a.out.mkdir(parents=True, exist_ok=False)
    (a.out / 'stills').mkdir()
    overlay = a.work / 'overlay'
    overlay.mkdir()
    (overlay / 'display_loads').mkdir()
    root = redirect_class(session, overlay)(session)
    assert root / 'LATEST.json' == overlay / 'LATEST.json' and root / 'p3_run' == session / 'p3_run'

    init = json.load(open(session / 'authorizations' / 'initial.json'))
    t0 = int(init['deadline_ns']) - int(init['seconds']) * 10 ** 9
    pubs = json.load(open(session / 'PUBLICATIONS.json'))
    events = sorted((int(e['published_ns']), int(e['number'])) for e in pubs['events'])
    v_start, v_end = t0 + int(a.start * 1e9), t0 + int(a.end * 1e9)

    def newest(vt):
        n = None
        for t, k in events:
            if t <= vt:
                n = k
        return n

    first = newest(v_start)
    if first is None:
        raise SystemExit('no event before --start')
    point_latest(overlay, session, first)

    clock = dict(base=None)

    def vnow():
        if clock['base'] is None:
            return v_start
        return v_start + (time.monotonic_ns() - clock['base'])

    sys.path.insert(0, str(R / 'demo_prep_005'))
    import base  # noqa: F401  demo_prep_005 import order (002d/002c/002b, then 003)
    import viewer
    v3 = sys.modules['p3_demo003_viewer']
    v3.now = vnow
    http = viewer.serve(root, 0)
    threading.Thread(target=http.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{http.server_port}/'

    # Warm the per-burst caches up to the last event of the recording, so the replay does not wait on
    # first-time computation that the live session had spread over its own run.
    last = newest(v_end)
    warm0 = time.monotonic()
    for n in range(1, last + 1):
        for q in (f'api/state?event={n}', f'api/ota?event={n}&mode=mti_amp&zoom=1', f'api/joint?event={n}'):
            try:
                urllib.request.urlopen(url + q, timeout=120).read()
            except Exception:
                pass
    warm_s = time.monotonic() - warm0

    log = open(a.work / 'chrome.log', 'x')
    cdp = Cdp([CHROME, '--headless=new', '--remote-debugging-pipe', f'--user-data-dir={a.work / "chrome"}',
               '--no-first-run', '--no-default-browser-check', '--disable-extensions', '--hide-scrollbars',
               '--disable-background-timer-throttling', '--disable-renderer-backgrounding',
               '--disable-backgrounding-occluded-windows', '--mute-audio', f'--window-size={a.width},{a.height}',
               'about:blank'], log)
    frames = []
    frames_dir = a.work / 'frames'
    frames_dir.mkdir()
    rec = dict(on=False)

    def on_frame(m):
        p = m['params']
        cdp.send('Page.screencastFrameAck', dict(sessionId=p['sessionId']), m.get('sessionId'), wait=False)
        if rec['on']:
            k = len(frames)
            path = frames_dir / f'{k:06d}.jpg'
            path.write_bytes(base64.b64decode(p['data']))
            frames.append((time.monotonic_ns(), p['metadata'].get('timestamp'), path))
    cdp.handlers['Page.screencastFrame'] = on_frame
    try:
        targets = cdp.send('Target.getTargets')['targetInfos']
        tid = [t for t in targets if t['type'] == 'page'][0]['targetId']
        s = cdp.send('Target.attachToTarget', dict(targetId=tid, flatten=True))['sessionId']
        cdp.send('Emulation.setDeviceMetricsOverride', dict(width=a.width, height=a.height, deviceScaleFactor=1,
                                                             mobile=False), s)
        cdp.send('Page.enable', {}, s)
        cdp.send('Runtime.enable', {}, s)
        css = ('#pairing,#lease,#rf-usage,#stop{display:none!important}'
               f'html{{zoom:{a.zoom}}}'
               '#replay-banner{position:fixed;top:10px;left:50%;transform:translateX(-50%);z-index:99999;'
               'background:rgba(180,30,30,.92);color:#fff;font:600 22px/1.2 sans-serif;padding:8px 18px;'
               'border-radius:6px;box-shadow:0 2px 8px rgba(0,0,0,.4);pointer-events:none}')
        inject = (f"(()=>{{const st=document.createElement('style');st.textContent={json.dumps(css)};"
                  f"document.head.appendChild(st);const d=document.createElement('div');d.id='replay-banner';"
                  f"d.textContent={json.dumps(BANNER)};document.body.appendChild(d);return true}})()")
        cdp.send('Page.addScriptToEvaluateOnNewDocument',
                 dict(source=f"addEventListener('DOMContentLoaded',()=>{inject});"), s)
        cdp.send('Page.navigate', dict(url=url), s)
        cdp.wait_event('Page.loadEventFired', timeout=120)
        time.sleep(a.preroll)
        pre = check_text(page_text(cdp, s))
        if pre['forbidden_found'] or not (pre['pairing_hidden'] and pre['qr_src_empty'] and pre['pin_empty']
                                           and pre['banner_present']):
            raise SystemExit(f'page check failed before recording: {pre}')
        cdp.send('Page.startScreencast', dict(format='jpeg', quality=92, maxWidth=a.width, maxHeight=a.height,
                                              everyNthFrame=1), s)
        time.sleep(1.0)
        rec['on'] = True
        clock['base'] = time.monotonic_ns()
        switches = []
        shown = first
        while True:
            vt = vnow()
            if vt >= v_end:
                break
            n = newest(vt)
            if n != shown:
                point_latest(overlay, session, n)
                switches.append(dict(event=n, replay_s=round((vt - v_start) / 1e9, 3)))
                shown = n
            time.sleep(0.01)
        stop_ns = time.monotonic_ns()
        rec['on'] = False
        cdp.send('Page.stopScreencast', {}, s)
        post = check_text(page_text(cdp, s))
        shot = cdp.send('Page.captureScreenshot', dict(format='jpeg', quality=92), s)
        (a.work / 'final.jpg').write_bytes(base64.b64decode(shot['data']))
    finally:
        try:
            cdp.send('Browser.close', wait=False)
        except Exception:
            pass
        try:
            cdp.proc.wait(20)
        except subprocess.TimeoutExpired:
            cdp.proc.kill()
        log.close()
        http.shutdown()
        http.server_close()

    if not frames:
        raise SystemExit('no frames')
    # Concat list: each frame lasts until the next one; the last until the end of the recording.
    lst = a.work / 'frames.txt'
    with open(lst, 'x') as f:
        times = [t for t, _, _ in frames] + [stop_ns]
        for (t, _, p), nxt in zip(frames, times[1:]):
            f.write(f"file '{p}'\nduration {(nxt - t) / 1e9:.6f}\n")
        f.write(f"file '{frames[-1][2]}'\n")
    mp4 = a.out / f'{a.name}.mp4'
    env = dict(os.environ, LD_LIBRARY_PATH=str(FFMPEG / 'lib/x86_64-linux-gnu'))
    lead = (frames[0][0] - clock['base']) / 1e9
    vf = f'tpad=start_duration={lead:.3f}:start_mode=clone,fps=30,scale=trunc(iw/2)*2:trunc(ih/2)*2,format=yuv420p'
    subprocess.run([str(FFMPEG / 'bin/ffmpeg'), '-hide_banner', '-loglevel', 'error', '-n', '-f', 'concat',
                    '-safe', '0', '-i', str(lst), '-vf', vf, '-c:v', 'libx264', '-preset', 'medium', '-crf', '20',
                    '-movflags', '+faststart', str(mp4)], check=True, env=env)
    probe = subprocess.run([str(FFMPEG / 'bin/ffprobe'), '-v', 'error', '-show_entries',
                            'format=duration:stream=width,height,r_frame_rate,codec_name', '-of', 'json', str(mp4)],
                           check=True, env=env, capture_output=True, text=True)
    for k in (0, len(frames) // 3, 2 * len(frames) // 3, len(frames) - 1):
        (a.out / 'stills' / f'frame_{k:06d}.jpg').write_bytes(frames[k][2].read_bytes())
    after = listing(session)
    record = dict(schema='REPLAY_RECORD_V1', session=str(session), source_read_only=before == after,
                  source_files=len(before), segment_clock_t0_ns=t0, start_s=a.start, end_s=a.end,
                  first_event=first, last_event=newest(v_end), switches=switches, warm_seconds=round(warm_s, 1),
                  frames=len(frames), first_frame_lead_s=round(lead, 3),
                  recorded_seconds=round((stop_ns - clock['base']) / 1e9, 3), banner=BANNER,
                  page_check_before=pre, page_check_after=post, viewport=[a.width, a.height], zoom=a.zoom,
                  display_loads_written=len(list((overlay / 'display_loads').iterdir())),
                  overlay_files=sorted(x.name for x in overlay.iterdir()),
                  mp4=dict(path=str(mp4), size_bytes=mp4.stat().st_size,
                           sha256=hashlib.sha256(mp4.read_bytes()).hexdigest(), probe=json.loads(probe.stdout)),
                  tools=dict(chrome=subprocess.run([CHROME, '--version'], capture_output=True, text=True).stdout.strip(),
                             ffmpeg=str(FFMPEG / 'bin/ffmpeg')))
    with open(a.out / 'RECORD.json', 'x') as f:
        json.dump(record, f, indent=1, ensure_ascii=False)
    print(json.dumps({k: record[k] for k in ('source_read_only', 'frames', 'recorded_seconds', 'first_event',
                                              'last_event', 'page_check_before', 'page_check_after')}, ensure_ascii=False))
    print(mp4, record['mp4']['probe'])
    if before != after:
        raise SystemExit('SOURCE CHANGED')


if __name__ == '__main__':
    main()
