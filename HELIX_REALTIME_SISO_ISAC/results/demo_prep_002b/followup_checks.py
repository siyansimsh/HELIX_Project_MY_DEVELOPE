"""Reverse the short comparison order and align the writer to first IQ for sensitivity."""
import json
import subprocess
import sys
import time
from benchmark import HERE,run
def main():
    end=HERE/'replay_jpeg/c/EQUIVALENCE.json'
    while not end.exists():
        for p in [HERE/'bench/candidate/condition.json']:
            if p.is_file() and json.loads(p.read_text())['exit']:return
        time.sleep(2)
    subprocess.run([sys.executable,'-B',HERE/'fault_check.py',HERE/'fault_checks'],check=True)
    run('session_clean','sync','session',8)
    for name,version in [('aligned_packed','v21'),('aligned_old','v2')]:
        run(name,version,'alignediocpu',8)
    subprocess.run([sys.executable,'-B',HERE/'metrics.py'],check=True)
if __name__=='__main__':main()
