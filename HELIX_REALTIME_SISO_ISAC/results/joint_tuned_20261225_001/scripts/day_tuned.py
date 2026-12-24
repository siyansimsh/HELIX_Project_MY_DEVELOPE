"""Zero-RF scripts/demo-day-joint --tuned (--mode ota-offline), driven by the 12/24 pty driver
gate_profile_weak_atten_20261224_001/scripts/day_seq.py loaded by file and unchanged (only OUT and the scenario table
are replaced): pairing through the local 8443 TLS proxy, phone JPEG, fixture producer, the session questions.
  DAY_TUNED  --sequence joint,tdm --tuned --gate-profile weak-atten, 60 s each, yes before session 2.
Usage: day_tuned.py LABEL   Output: runs/<LABEL>/{PRE,POST}.json, demo.log, boot, sessions/
"""
import importlib.util
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
R = HERE.parents[1]
spec = importlib.util.spec_from_file_location('day_seq', R / 'gate_profile_weak_atten_20261224_001/scripts/day_seq.py')
ds = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ds)
ds.OUT = HERE.parent
ds.SCENARIOS = {'DAY_TUNED': dict(args=['--sequence', 'joint,tdm', '--tuned', '--gate-profile', 'weak-atten',
                                        '--seconds', '60'], plan=['yes'])}

if __name__ == '__main__':
    for label in sys.argv[1:]:
        print(label, 'start', time.strftime('%H:%M:%S'), flush=True)
        ds.run(label)
        print(label, 'end', time.strftime('%H:%M:%S'), flush=True)
