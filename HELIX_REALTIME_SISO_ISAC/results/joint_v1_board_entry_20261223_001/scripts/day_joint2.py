"""One scripts/demo-day-joint run in a zero-RF mode, driven in a pty by the 12/17 driver
(deferred_sync_impl_20261217_001/scripts/day_compare.py run(), imported unchanged; OUT, ENTRIES and ARGS are set
here so it writes only under this directory). It answers yes to every (yes/no) question and the swap question and
never answers a renewal. Only offline modes: ota-offline (day_shim recorders, archived S4 score, loopback A2 TRACK
model, local TLS proxy, OFFLINE_SHIM native) and offline (the conducted rehearsal: same without swap and A2 TRACK;
V3's four questions are asked by demo.py's shim precheck). conducted / ota are refused here.
Usage: day_joint2.py LABEL SCHEDULE MODE [SECONDS]
Output: runs/<LABEL>/{PRE,POST}.json, demo.log, session -> V3 root, boot -> boot dir, SHA256SUMS_CHECK.txt.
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

label, schedule, mode = sys.argv[1:4]
seconds = sys.argv[4] if len(sys.argv) > 4 else '120'
if mode not in ('offline', 'ota-offline') or schedule not in ('joint', 'tdm'):
    raise SystemExit('day_joint2.py runs only offline / ota-offline')
dc.OUT = OUT
dc.ENTRIES = {schedule: [SUB / 'scripts/demo-day-joint', '--schedule', schedule]}
dc.ARGS = ['--mode', mode, '--image', 'P3PDUA_A2', '--k1', str(dc.K1), '--seconds', seconds, '--upload-period', '1.0',
           '--keep', '1000', '--renewals', '1', '--port', '0']
if mode == 'ota-offline':
    dc.ARGS += ['--ota-geometry', f'loopback shim, no RF (demo-day-joint {schedule})']
base = dc.run(label, schedule)
boot = base / 'boot'
if boot.exists():
    r = subprocess.run(['sha256sum', '--quiet', '-c', 'SHA256SUMS.txt'], cwd=boot.resolve(), capture_output=True, text=True)
    (base / 'SHA256SUMS_CHECK.txt').write_text(f'rc={r.returncode}\n{r.stdout}{r.stderr}')
    print(label, 'SHA256SUMS rc', r.returncode, flush=True)
