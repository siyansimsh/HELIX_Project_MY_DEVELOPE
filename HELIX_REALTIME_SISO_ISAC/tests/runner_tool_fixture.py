"""Cooperative bounded Python child; never a compiler, NIC or hardware test."""
from pathlib import Path
import sys,time
root=Path(sys.argv[1]);(root/'READY').write_text('HOST_TEST_TOOL\n')
deadline=time.monotonic()+60
while not (root/'STOP_REQUEST.json').exists() and not (root.parent/'STOP_REQUEST.json').exists() and not (root/'CONTINUE').exists():
 if time.monotonic()>=deadline:raise SystemExit(2)
 time.sleep(.01)
