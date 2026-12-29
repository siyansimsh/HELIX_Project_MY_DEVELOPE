"""USB webcam (--webcam) loopback sessions on the demo_prep_007 V3 entry (OFFLINE_SHIM native; no board, no RF, no sudo),
with a headless 1920x1080 dashboard attached (webcam_browser.py) so the browser's onload reports (display_loads) exist.
Same common settings as joint_tuned_20261225_001/scripts/run_shim.py (its 007 J60/T60 are the comparison), except the
image source: --webcam DEVICE instead of --producer-jpeg fixtures, and --upload-period per scenario.

Usage: run_webcam.py DEVICE LABEL SCENARIO [SCENARIO ...]   DEVICE: test-pattern or /dev/videoN
       (12/29: DEVICE file-producer runs the 007 baseline of the same day instead: no --webcam, the 30 fixtures of
       demo_prep_002/mixed30_final with --producer-period 0.06, exactly the argv of joint_tuned_20261225_001 abn*)
Output: runs/<LABEL>_<SCENARIO>/ (session/, demo.log, browser/, PRE.json, POST.json); mode 'x'; ports/native checked.
UNPLUG scenarios (test-pattern only): the shim-only --webcam-test-presence file stands in for the device node; the
driver removes it UNPLUG_AT s after CAMERA_READY.json and creates it again REPLUG_AT s after, as pulling and
re-inserting the USB cable would remove and re-create /dev/videoN.
Added 12/29 (after wc3; the wc3 runs used the version without these): a real DEVICE is checked first with
webcam.access_problem() (reason and sudo fix printed, exit 2); the dashboard line of demo.py is echoed to the terminal;
the children run in their own sessions, so Ctrl-C in this terminal reaches this driver only, which sends one SIGINT to
demo.py (its CTRL_C stop: receipts are still written) and lets the browser finish.
"""
import json
import os
from pathlib import Path
import select
import signal
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
STOP = dict(asked=False)
OUT = HERE.parent
SUB = OUT.parents[1]
R = SUB / 'results'
PY = '/home/lab609/.venv/bin/python3'
ENTRY = R / 'demo_prep_007/demo.py'
DISK_MIB = 11142
COMMON = ['--ota', '--ota-demo', '--ota-geometry', 'loopback shim, no RF (USB webcam)', '--image', 'P3PDUA_A2',
          '--windows', '64', '--jpeg-tbs', '1', '--sense-every', '1', '--keep', '1000',
          '--disk-mib', str(DISK_MIB), '--port', '0']
SCENARIOS = {
    'J60': dict(schedule='joint', seconds=60, upload=1.0, shots=(20, 45)),
    'T60': dict(schedule='tdm', seconds=60, upload=1.0, shots=(20, 45)),
    # the 007 file producer's pace (it posted the next JPEG 0.06 s after the encoder took one)
    'J60F': dict(schedule='joint', seconds=60, upload=.06, shots=(20, 45)),
    'T60F': dict(schedule='tdm', seconds=60, upload=.06, shots=(20, 45)),
    'JUNPLUG': dict(schedule='joint', seconds=90, upload=1.0, unplug=(30, 50), shots=(20, 40, 70)),
    'TUNPLUG': dict(schedule='tdm', seconds=90, upload=1.0, unplug=(30, 50), shots=(20, 40, 70)),
    # added 12/29: in the shim a joint session spends its SENSE limit (= seconds) before the time limit, and the
    # fallback SENSE while the webcam is out is ~0.3 s apart, so JUNPLUG had no burst left at the replug. JUNPLUG2
    # unplugs early and briefly so bursts remain after the replug (recovery visible).
    'JUNPLUG2': dict(schedule='joint', seconds=120, upload=1.0, unplug=(10, 18), shots=(12, 20, 32)),
    # added 12/29 for --joint-image-wait (demo.py default 1.5 s with --webcam joint): a long joint session, and a
    # 20 s outage so the fallback SENSE spacing (~1.5 s expected) is visible.
    'J120': dict(schedule='joint', seconds=120, upload=1.0, shots=(30, 60, 100)),
    'JUNPLUG3': dict(schedule='joint', seconds=120, upload=1.0, unplug=(30, 50), shots=(25, 40, 60)),
}


def busy():
    udp = subprocess.run(['ss', '-H', '-uan'], capture_output=True, text=True, check=True).stdout.splitlines()
    tcp = subprocess.run(['ss', '-H', '-tan'], capture_output=True, text=True, check=True).stdout.splitlines()
    ports = [r.strip() for r in udp if any(c.rsplit(':', 1)[-1] in ('10000', '10001', '10002') for c in r.split()[3:5])]
    ports += [r.strip() for r in tcp if any(c.rsplit(':', 1)[-1] in ('8765', '18765', '8443') for c in r.split()[3:5])
              and 'LISTEN' in r]
    procs = subprocess.run(['ps', '-eo', 'pid,user,args'], capture_output=True, text=True, check=True).stdout.splitlines()
    return dict(ports=ports, natives=[p.strip() for p in procs if 'p3_continuous_session' in p and 'ps -eo' not in p])


def run(device, label, name):
    s = SCENARIOS[name]
    base = OUT / 'runs' / f'{label}_{name}'
    base.mkdir(parents=True, exist_ok=False)
    root = base / 'session'
    pre = dict(entry=str(ENTRY), device=device, label=label, scenario=name, settings=s, busy=busy(),
               started_unix=time.time(), openblas_env=os.environ.get('OPENBLAS_NUM_THREADS'))
    if pre['busy']['ports'] or pre['busy']['natives']:
        (base / 'PRE.json').open('x').write(json.dumps(pre, indent=2, ensure_ascii=False))
        raise SystemExit(f'STOP: ports or native busy before {label}_{name}')
    argv = [PY, '-B', str(ENTRY), str(root), '--schedule', s['schedule'], '--seconds', str(s['seconds']),
            '--extend', '300', '--upload-period', str(s['upload']), *COMMON, '--webcam', device]
    if device == 'file-producer':
        argv = argv[:-2] + ['--producer-period', '0.06']
        for f in sorted((R / 'demo_prep_002/mixed30_final/fixtures').glob('*.jpg')):
            argv += ['--producer-jpeg', str(f)]
    presence = None
    if s.get('unplug'):
        if device != 'test-pattern':
            raise SystemExit('UNPLUG scenarios use the test pattern (pull the real cable by hand instead)')
        presence = base / 'DEVICE_PRESENT'
        presence.open('x').close()
        argv += ['--webcam-test-presence', str(presence)]
    pre['argv'] = argv
    (base / 'PRE.json').open('x').write(json.dumps(pre, indent=2, ensure_ascii=False))
    env = dict(os.environ)
    for k in ('LD_PRELOAD', 'PYTHONPATH'):
        env.pop(k, None)
    log_path = base / 'demo.log'
    log = log_path.open('xb')
    browser = subprocess.Popen([PY, '-B', str(HERE / 'webcam_browser.py'), str(log_path), str(base / 'browser'),
                                ','.join(map(str, s['shots'])), str(s['seconds'] + 60)],
                               stdout=(base / 'browser.out').open('xb'), stderr=subprocess.STDOUT, start_new_session=True)
    began = time.monotonic()
    proc = subprocess.Popen(argv, cwd=str(SUB), env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, start_new_session=True)
    timeline, ready_at, done, text, shown = [], None, set(), b'', False
    while proc.poll() is None and time.monotonic() - began < s['seconds'] + 700:
        if select.select([proc.stdout], [], [], .1)[0]:
            chunk = os.read(proc.stdout.fileno(), 4096)
            log.write(chunk)
            log.flush()
            if not shown:
                text += chunk
                for line in text.decode(errors='replace').splitlines():
                    if line.startswith('Dashboard http'):
                        print(f'{label}_{name}:', line.split('  ')[0], '（本機瀏覽器開啟；Ctrl-C 提前結束）', flush=True)
                        shown = True
        if STOP['asked'] and 'ctrl_c' not in done:
            done.add('ctrl_c')
            proc.send_signal(signal.SIGINT)
            timeline.append((round(time.monotonic() - began, 3), time.monotonic_ns(), 'Ctrl-C: SIGINT to demo.py'))
        if ready_at is None and (root / 'CAMERA_READY.json').is_file():
            ready_at = time.monotonic()
            timeline.append((round(ready_at - began, 3), time.monotonic_ns(), 'CAMERA_READY seen'))
        if presence is not None and ready_at is not None:
            off, on = s['unplug']
            if 'off' not in done and time.monotonic() - ready_at >= off:
                presence.unlink()
                done.add('off')
                timeline.append((round(time.monotonic() - began, 3), time.monotonic_ns(), 'UNPLUG (presence removed)'))
            if 'on' not in done and time.monotonic() - ready_at >= on:
                presence.open('x').close()
                done.add('on')
                timeline.append((round(time.monotonic() - began, 3), time.monotonic_ns(), 'REPLUG (presence created)'))
    if proc.poll() is None:
        proc.send_signal(signal.SIGINT)
        timeline.append((round(time.monotonic() - began, 3), time.monotonic_ns(), 'driver timeout, SIGINT'))
    rest = proc.communicate(timeout=240)[0]
    log.write(rest)
    log.close()
    try:
        browser.wait(timeout=120)
    except subprocess.TimeoutExpired:
        browser.terminate()
        timeline.append((round(time.monotonic() - began, 3), time.monotonic_ns(), 'browser terminated'))
    gst = subprocess.run(['pgrep', '-f', 'gst-launch-1.0 -q (videotestsrc|v4l2src)'], capture_output=True, text=True).stdout.split()
    post = dict(rc=proc.returncode, wall_s=time.monotonic() - began, timeline=timeline, busy_after=busy(),
                browser_rc=browser.returncode, gst_left_running=gst)
    (base / 'POST.json').open('x').write(json.dumps(post, indent=2, ensure_ascii=False))
    return base


def ctrl_c(*_):
    STOP['asked'] = True
    print('Ctrl-C：通知 demo.py 停場（CTRL_C），等它寫完收據…', flush=True)


if __name__ == '__main__':
    device, label = sys.argv[1], sys.argv[2]
    if device not in ('test-pattern', 'file-producer'):
        sys.path.insert(0, str(R / 'demo_prep_007'))
        import webcam
        problem = webcam.access_problem(device)
        if problem:
            print(f'[{problem[0]}]\n{problem[1]}', file=sys.stderr)
            raise SystemExit(2)
    signal.signal(signal.SIGINT, ctrl_c)
    for name in sys.argv[3:]:
        if STOP['asked']:
            print(label, name, 'skipped after Ctrl-C', flush=True)
            continue
        print(label, name, 'start', time.strftime('%H:%M:%S'), flush=True)
        b = run(device, label, name)
        try:
            r = json.loads((b / 'session/TDM_RECEIPT.json').read_text())
            print(label, name, r['status'], r['end_reason'], json.dumps(r.get('webcam'), ensure_ascii=False),
                  time.strftime('%H:%M:%S'), flush=True)
        except OSError as exc:
            print(label, name, 'NO RECEIPT', exc, flush=True)
