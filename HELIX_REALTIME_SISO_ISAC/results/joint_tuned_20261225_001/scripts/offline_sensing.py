"""Run the demo_prep_007 sensing display (joint7.motion_record / sensing7) over saved 12/24 sessions, in event order,
exactly as the live JointProducts7 would (causal noise floor, same files). Sessions are only read.

Usage: offline_sensing.py OUT_DIR LABEL=SESSION_ROOT ...   writes OUT_DIR/<LABEL>/motion/ (mode 'x')
"""
import json
import sys
from pathlib import Path

R = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(R / 'demo_prep_007'))
sys.path.insert(1, str(R / 'demo_prep_005'))
import base  # noqa: E402,F401  (005 import order)
import joint7  # noqa: E402
import sensing7  # noqa: E402


def load(p):
    return json.loads(Path(p).read_text())


def run(out, label, root):
    root = Path(root).resolve()
    motion = out / label / 'motion'
    motion.mkdir(parents=True, exist_ok=False)
    settings = load(root / 'TDM_CONFIG.json')
    init = load(root / 'authorizations/initial.json')
    t0 = int(init['deadline_ns']) - int(init['seconds']) * 10**9
    floor = sensing7.NoiseFloor()
    n = 0
    for p in sorted((root / 'events').glob('*.json')):
        e = load(p)
        if e['role'] not in ('SENSE', 'JOINT') or not e.get('receipt'):
            continue
        wave = e['joint']['waveform'] if e['role'] == 'JOINT' else settings['waveform']
        joint7.motion_record(motion, e, e['number'], wave, floor, lambda ns: round((int(ns) - t0) / 1e9, 3),
                             bool(e.get('joint_fallback')))
        n += 1
    (out / label / 'SOURCE.json').open('x').write(json.dumps(dict(label=label, session=str(root), events=n), indent=1))
    print(label, n, flush=True)


if __name__ == '__main__':
    out = Path(sys.argv[1])
    for item in sys.argv[2:]:
        label, root = item.split('=', 1)
        run(out, label, R / root if not root.startswith('/') else root)
