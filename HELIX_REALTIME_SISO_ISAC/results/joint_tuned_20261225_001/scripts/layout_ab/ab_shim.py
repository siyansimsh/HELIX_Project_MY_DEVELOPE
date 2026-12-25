"""run_shim.py with one more entry: 007old = demo_prep_007 at git HEAD (old frontend), in the scratchpad."""
import importlib.util, json, sys, time
from pathlib import Path
RS = Path('/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/joint_tuned_20261225_001/scripts/run_shim.py')
spec = importlib.util.spec_from_file_location('run_shim', RS); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
m.ENTRIES['007old'] = Path('/tmp/claude-1000/s/993947541101/scratchpad/p8/ab/demo_prep_007/demo.py')
entry, label = sys.argv[1], sys.argv[2]
for name in sys.argv[3:]:
    print(label, name, 'start', time.strftime('%H:%M:%S'), flush=True)
    b = m.run(entry, label, name)
    r = json.loads((b / 'session/TDM_RECEIPT.json').read_text())
    print(label, name, r['status'], r['end_reason'], r.get('joint'), time.strftime('%H:%M:%S'), flush=True)
