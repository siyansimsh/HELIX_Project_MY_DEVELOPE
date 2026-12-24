"""Zero-RF loopback of scripts/demo-day-joint --sequence joint,tdm --deferred-sync (ota-offline, weak-atten).

Uses the 12/24 pty driver gate_profile_weak_atten_20261224_001/scripts/day_seq.py unchanged (loaded by file); only its
output directory and scenario table are replaced here. Scenario:
  DSEQ  --sequence joint,tdm --gate-profile weak-atten --deferred-sync, 60 s each, answer yes before session 2;
        30 fixture JPEGs through the file producer and the phone via 8443 (one JPEG per second after pairing).
Usage: day_seq_deferred.py DSEQ     Output: runs/DSEQ/{PRE,POST}.json, demo.log, SHA256SUMS_CHECK.txt, boot, sessions/
"""
import importlib.util
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
DRIVER = HERE.parents[1] / 'gate_profile_weak_atten_20261224_001/scripts/day_seq.py'
spec = importlib.util.spec_from_file_location('day_seq', DRIVER)
ds = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ds)
ds.OUT = HERE.parent
ds.SCENARIOS = {'DSEQ': dict(args=['--sequence', 'joint,tdm', '--gate-profile', 'weak-atten', '--deferred-sync',
                                   '--seconds', '60'], plan=['yes'])}
# DSEQ (first run) stopped in the merged SHA256SUMS: Path.relative_to on the session roots' DURABILITY.json, which are
# outside the boot directory (ValueError, no SHA256SUMS.txt). Fixed with os.path.relpath; DSEQ_r is the rerun.
ds.SCENARIOS['DSEQ_r'] = ds.SCENARIOS['DSEQ']
if __name__ == '__main__':
    for label in sys.argv[1:]:
        ds.run(label)
