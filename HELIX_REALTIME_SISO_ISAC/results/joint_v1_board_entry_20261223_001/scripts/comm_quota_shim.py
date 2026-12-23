"""Loopback test only: results/demo_prep_005/demo.py (loaded unchanged from its file) with the initial COMM quota
set to HELIX_TEST_COMM_TBS instead of --seconds. Used by run_loopback.py Q_COMM3: in loopback a COMM TB takes
more than 1 s, so with the authorized quota (COMM = seconds) the COMM quota cannot run out before the deadline
(Q_COMM 30/40, Q_COMM2 37/40). Only OFFLINE_SHIM: refuses --boot-dir. demo.py is not modified."""
import importlib.util
import os
from pathlib import Path
import sys

D = Path(__file__).resolve().parents[2] / 'demo_prep_005'
COMM = int(os.environ['HELIX_TEST_COMM_TBS'])
if '--boot-dir' in sys.argv or not 1 <= COMM <= 1000:
    raise SystemExit('comm_quota_shim.py: OFFLINE_SHIM only (no --boot-dir), 1 <= HELIX_TEST_COMM_TBS <= 1000')
sys.path.insert(0, str(D))
spec = importlib.util.spec_from_file_location('demo005_comm_quota', D / 'demo.py')
demo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(demo)
original = demo.v23.limits
demo.v23.limits = lambda sense, comm, windows, grids, seconds: original(sense, COMM, windows, grids, seconds)
result = demo.run(demo.parser().parse_args())
print(result['status'], result['end_reason'], flush=True)
sys.exit(int(result['status'] == 'FAULT'))
