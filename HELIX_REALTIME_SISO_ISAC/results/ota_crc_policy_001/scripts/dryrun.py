"""scripts/demo-day --mode ota-offline end to end with recorded CRC failures (CRC_FAIL_COMM, see shim_child.py).

Runs ota_demo_001/scripts/dryrun_demo_day.py unchanged except that demo-day's DEMO points at shim_child.py;
demo-day itself (recorders, gate, swap, summary) is the working-tree file. Arguments are those of the dry run."""
import importlib.util
from importlib.machinery import SourceFileLoader
from pathlib import Path
import sys

P = Path(__file__).resolve().parents[3]
if sys.argv[1:2] == ['--demo-day']:
    sys.argv[1:2] = []
    loader = SourceFileLoader('demo_day', str(P/'scripts/demo-day'))
    day = importlib.util.module_from_spec(importlib.util.spec_from_loader('demo_day', loader))
    loader.exec_module(day)
    day.DEMO = Path(__file__).with_name('shim_child.py')
    sys.exit(day.main())
script = P/'results/ota_demo_001/scripts/dryrun_demo_day.py'
text = script.read_text()
old = "argv = [P/'scripts/demo-day', "
if text.count(old) != 1:
    raise ValueError('dry run source')
text = text.replace(old, f"argv = [{sys.executable!r}, '-B', {str(Path(__file__).resolve())!r}, '--demo-day', ")
exec(compile(text, str(script), 'exec'), dict(__name__='__main__', __file__=str(script)))
