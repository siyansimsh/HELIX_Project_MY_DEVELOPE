"""Zero-RF scripts/demo-day-joint --tuned --webcam test-pattern (--mode ota-offline), driven by the 12/24 pty driver
gate_profile_weak_atten_20261224_001/scripts/day_seq.py loaded by file and unchanged. Replaced in that module only:
OUT, the scenario table, the --ota-geometry text, and its two per-session helpers, because with --webcam there is no
phone and no file producer (the webcam program in demo.py is the only image source):
  dc.send        -> no-op (no fixture JPEGs are posted)
  phone_session  -> records PHONE_NOT_USED (no pairing, no 8443 proxy request)
Every '(yes/no)' question gets yes; the "準備第 2 場" question gets yes.
  DAYWC_SEQ  --sequence joint,tdm --tuned --webcam test-pattern --gate-profile weak-atten, 60 s each.
Checks written to runs/<LABEL>/WEBCAM_DAY_CHECK.json: TCP 8443 before/after (must be empty), phone/QR/pairing/Serve
words in demo.log, camera_source and WEBCAM.json of each session.
Usage: day_webcam.py LABEL
"""
import importlib.util
import json
from pathlib import Path
import re
import sys
import time

HERE = Path(__file__).resolve().parent
R = HERE.parents[1]
spec = importlib.util.spec_from_file_location('day_seq', R / 'gate_profile_weak_atten_20261224_001/scripts/day_seq.py')
ds = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ds)
ds.OUT = HERE.parent
ds.COMMON = [x if not x.startswith('loopback shim') else 'loopback shim, no RF (demo-day-joint --webcam 12/29)'
             for x in ds.COMMON]
ds.dc.send = lambda *a, **k: 0
ds.phone_session = lambda root, previous, record: record.update(phone='PHONE_NOT_USED') or None
ds.SCENARIOS = {'DAYWC_SEQ': dict(args=['--sequence', 'joint,tdm', '--tuned', '--webcam', 'test-pattern',
                                        '--gate-profile', 'weak-atten', '--seconds', '60'], plan=['yes'])}
WORDS = ('手機', 'phone', 'Phone', 'QR', '配對', 'pairing', '8443', 'tailscale', 'Serve')


def check(base):
    post = json.loads((base / 'POST.json').read_text())
    pre = json.loads((base / 'PRE.json').read_text())
    log = (base / 'demo.log').read_text(errors='replace')
    words = {w: len(re.findall(re.escape(w), log)) for w in WORDS}
    lines = [ln.strip() for ln in log.splitlines() if any(w in ln for w in WORDS)]
    sessions = []
    for root in post['roots']:
        root = Path(root)
        cfg = json.loads((root / 'TDM_CONFIG.json').read_text()) if (root / 'TDM_CONFIG.json').is_file() else {}
        rec = json.loads((root / 'TDM_RECEIPT.json').read_text()) if (root / 'TDM_RECEIPT.json').is_file() else {}
        sessions.append(dict(root=str(root), camera_source=cfg.get('camera_source'), status=rec.get('status'),
                             end_reason=rec.get('end_reason'), webcam=rec.get('webcam'),
                             webcam_json=(root / 'WEBCAM.json').is_file(),
                             phone_service=(root / 'PHONE_SERVICE.json').is_file()))
    out = dict(port_8443_before=pre.get('port_8443'), port_8443_after=post.get('port_8443_after'), words=words,
               word_lines=lines[:40], sessions=sessions, rc=post.get('rc'))
    (base / 'WEBCAM_DAY_CHECK.json').open('x').write(json.dumps(out, indent=2, ensure_ascii=False) + '\n')
    return out


if __name__ == '__main__':
    for label in sys.argv[1:]:
        print(label, 'start', time.strftime('%H:%M:%S'), flush=True)
        base = ds.run(label)
        print(json.dumps(check(base), ensure_ascii=False)[:3000], flush=True)
        print(label, 'end', time.strftime('%H:%M:%S'), flush=True)
