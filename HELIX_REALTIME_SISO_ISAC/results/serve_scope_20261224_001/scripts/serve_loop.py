"""Zero-RF loopback of the 8443-only Serve handling of scripts/demo-day-joint (--mode ota-offline).

Uses the 12/24 pty driver gate_profile_weak_atten_20261224_001/scripts/day_seq.py unchanged (loaded by file); only its
output directory and scenario table are replaced. A second thread plays "another user of the same Serve": it edits
the offline Serve state (phone_serve/local-state.json of the new boot directory, written atomically) while V3 runs.
  OTHER    --sequence joint,tdm --deferred-sync, 60 s each, yes before session 2. 20 s after Serve 8443 is added, a
           443 handler /hls/ appears (as at the end of 12/24 BOOT11); 10 s after session 2's Serve check, a 443
           handler /dcic/ appears (as before BOOT10 run 3). Expected: both sessions run, OTHER_CHANGES_*.json and
           terminal/SUMMARY lines, Serve RESTORED, the final state = before + both handlers (only 8443 removed).
  SINGLE   --schedule joint, 60 s; /hls/ appears 20 s after 8443 is added. Expected as OTHER (non-sequence SUMMARY).
  OURS     --sequence joint,tdm, 60 s, yes before session 2. 20 s after 8443 is added, our 8443 handler's backend is
           changed. Expected: session 2's Serve check stops the boot before its V3 starts, RESTORE_CONFLICT, the
           changed 8443 is left as it is, and the manual command is the 8443-only one.
Usage: serve_loop.py LABEL...   Output: runs/<LABEL>/{PRE,POST,INJECT}.json, demo.log, SHA256SUMS_CHECK.txt, boot, sessions/
"""
import importlib.util
import json
import os
from pathlib import Path
import sys
import threading
import time

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
R = OUT.parent
DRIVER = R / 'gate_profile_weak_atten_20261224_001/scripts/day_seq.py'
spec = importlib.util.spec_from_file_location('day_seq', DRIVER)
ds = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ds)
ds.OUT = OUT
ds.SCENARIOS = {
    'OTHER': dict(args=['--sequence', 'joint,tdm', '--deferred-sync', '--seconds', '60'], plan=['yes']),
    'SINGLE': dict(args=['--schedule', 'joint', '--seconds', '60'], plan=[]),
    'OURS': dict(args=['--sequence', 'joint,tdm', '--seconds', '60'], plan=['yes']),
}
_check = importlib.util.spec_from_file_location('serve_check', R / 'v3_phone_https_001/serve_check.py')
SC = importlib.util.module_from_spec(_check)
_check.loader.exec_module(SC)
MASK = '<tailnet-host>'


def edit(state_path, change):
    s = json.loads(state_path.read_text())
    if change in ('/hls/', '/dcic/'):
        s.setdefault('Web', {}).setdefault(SC.HOST + ':443', {'Handlers': {}})['Handlers'][change] = {'Proxy': 'http://127.0.0.1:9'}
    elif change == 'OURS_BACKEND':
        s['Web'][SC.HOST + ':8443']['Handlers']['/']['Proxy'] = 'http://127.0.0.1:9'
    tmp = state_path.with_name('.local-state.inject')
    tmp.write_text(json.dumps(s))
    os.replace(tmp, state_path)


def injector(label, began, record, stop):
    plan = {'OTHER': [('added', 20, '/hls/'), ('run02_added', 10, '/dcic/')],
            'SINGLE': [('added', 20, '/hls/')],
            'OURS': [('added', 20, 'OURS_BACKEND')]}[label]
    known = {p for p in R.glob('demo_day_shim_*')}
    boot = None
    while boot is None and not stop.is_set():
        new = [p for p in R.glob('demo_day_shim_*') if p not in known and p.stat().st_mtime > began - 5]
        boot = max(new, key=lambda p: p.stat().st_mtime) if new else None
        time.sleep(.2)
    if boot is None:
        return
    record['boot'] = boot.name
    setup = boot / 'phone_serve'
    for after, delay, change in plan:
        while not (setup / f'{after}.json').is_file():
            if stop.is_set():
                record.setdefault('skipped', []).append(change)
                return
            time.sleep(.2)
        time.sleep(delay)
        if (setup / 'pre_remove.json').exists() or stop.is_set():
            record.setdefault('skipped', []).append(change)
            continue
        edit(setup / 'local-state.json', change)
        record.setdefault('injected', []).append(dict(change=change, after=after, delay_s=delay,
                                                      t_s=round(time.time() - began, 3)))


def run(label):
    record, stop = dict(label=label), threading.Event()
    began = time.time()
    t = threading.Thread(target=injector, args=(label, began, record, stop), daemon=True)
    t.start()
    try:
        base = ds.run(label)
    finally:
        stop.set()
        t.join(5)
    text = json.dumps(record, indent=2, ensure_ascii=False).replace(SC.HOST, MASK)
    with open(base / 'INJECT.json', 'x') as f:
        f.write(text)
    print(label, 'inject', text, flush=True)


if __name__ == '__main__':
    for label in sys.argv[1:]:
        print(label, 'start', time.strftime('%H:%M:%S'), flush=True)
        run(label)
