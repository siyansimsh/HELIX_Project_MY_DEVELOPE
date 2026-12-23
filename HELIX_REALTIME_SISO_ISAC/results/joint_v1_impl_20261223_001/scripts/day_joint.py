"""One scripts/demo-day-joint --schedule joint --mode ota-offline run, driven in a pty by the 12/17 driver
(deferred_sync_impl_20261217_001/scripts/day_compare.py run(), imported unchanged; its OUT, ENTRIES and ARGS are
set here so it writes only under this directory). No board, no RF, no sudo, no tailscale: ota-offline uses the
day_shim recorders, the archived S4 score, the loopback A2 TRACK model, a local TLS proxy and the OFFLINE_SHIM native.
Usage: day_joint.py LABEL [SECONDS]   Output: runs/<LABEL>/{PRE,POST}.json, demo.log, session -> V3 root, boot -> boot dir.
"""
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
SUB = OUT.parents[1]
R = SUB / 'results'
sys.path.insert(0, str(R / 'deferred_sync_impl_20261217_001/scripts'))
import day_compare as dc  # noqa: E402

label = sys.argv[1]
seconds = sys.argv[2] if len(sys.argv) > 2 else '120'
dc.OUT = OUT
dc.ENTRIES = dict(joint=[SUB / 'scripts/demo-day-joint', '--schedule', 'joint'])
dc.ARGS = ['--mode', 'ota-offline', '--image', 'P3PDUA_A2', '--k1', str(dc.K1),
           '--ota-geometry', 'loopback shim, no RF (joint v1 demo-day-joint)', '--seconds', seconds, '--upload-period', '1.0',
           '--keep', '1000', '--renewals', '1', '--port', '0']
base = dc.run(label, 'joint')
boot = base / 'boot'
if boot.exists():
    r = subprocess.run(['sha256sum', '--quiet', '-c', 'SHA256SUMS.txt'], cwd=boot.resolve(), capture_output=True, text=True)
    (base / 'SHA256SUMS_CHECK.txt').write_text(f'rc={r.returncode}\n{r.stdout}{r.stderr}')
    print(label, 'SHA256SUMS rc', r.returncode, flush=True)
