"""Loopback fault test only: demo_prep_007/demo.py main() with a session-end syncfs that fails (EIO).
Everything else is the entry unchanged; the result must be FAULT SESSION_END_SYNC_FAILED."""
import errno
import importlib.util
from pathlib import Path
import sys

R = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(R / 'demo_prep_007'))   # as when demo.py is run as a script
spec = importlib.util.spec_from_file_location('demo_prep_007_demo', R / 'demo_prep_007/demo.py')
d7 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(d7)


def failing_syncfs(root):
    return -1, errno.EIO


if __name__ == '__main__':
    result = d7.main(sys.argv[1:], sync_call=failing_syncfs)
    print(result['status'], result['end_reason'], flush=True)
    sys.exit(int(result['status'] == 'FAULT'))
