"""Finish the three-policy experiment after the existing V2 load matrix releases the host."""
import time
from benchmark import HERE,run
from pathlib import Path
import json
while not (HERE/'bench/header/condition.json').exists():
    if any(json.loads(p.read_text())['exit'] for p in (HERE/'bench').glob('*/condition.json') if p.parent.name!='pilot'):
        break
    time.sleep(2)
for label,load in [('file','file'),('burst','burst'),('session','session'),('io_trace','fileio'),('cpu_trace','filecpu')]:
    run(label,'sync',load,8)
