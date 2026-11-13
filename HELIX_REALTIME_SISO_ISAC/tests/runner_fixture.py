"""Managed-owner Host-only lifecycle fixture; no DUT/board/RF stimulus."""
import time
started_ns=time.monotonic_ns()
import argparse
import fcntl
import os
from pathlib import Path
import subprocess
import sys
project=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(project/'src'),str(project.parent)]
from helix_isac.runner import admit,requested_stop
from helix_isac.storage import PROJECT,REPO,descriptor,atomic_json
from helix_isac.processes import process_identity,publish_terminal
from helix_isac.cli import save_current
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True)
p.add_argument('--mode',choices=['normal','standby','tool','abrupt','failure'],default='normal')
a=p.parse_args();root=a.root.resolve();owner=admit(root,Path(__file__),started_ns=started_ns)
if a.mode=='standby':owner.standby()
names=['tests/runner_fixture.py','tests/runner_tool_fixture.py','src/helix_isac/runner.py','src/helix_isac/processes.py','src/helix_isac/cli.py']
owner.archive({str((PROJECT/n).relative_to(REPO)):descriptor(PROJECT/n)['sha256'] for n in names})
if a.mode=='abrupt':os._exit(7)
failure=None;stopped=False;interrupted=False
try:
 if a.mode=='failure':raise ValueError('constructed Host fixture failure')
 if a.mode=='tool':
  owner.progress('HOST_TOOL');stage=root/'tool';stage.mkdir()
  argv=[sys.executable,str(PROJECT/'tests/runner_tool_fixture.py'),str(stage)]
  atomic_json(stage/'COMMAND.json',dict(argv=argv,source=descriptor(PROJECT/'tests/runner_tool_fixture.py')))
  with (PROJECT/'state/runtime/.operation.lock').open('a') as lock:
   fcntl.flock(lock,fcntl.LOCK_EX)
   if requested_stop(root,owner.epoch):raise InterruptedError('stop before Host tool admission')
   child=subprocess.Popen(argv)
   registry=PROJECT/f'state/runtime/PROCESS_RUNNER_TOOL_{child.pid}_{owner.epoch}.json'
   record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(stage),kind='HOST_TEST_TOOL',hardware_accessed=False)
   atomic_json(stage/'PROCESS.json',record);atomic_json(registry,record)
  code=child.wait();publish_terminal(record,registry,returncode=code)
  if code:raise RuntimeError('Host test tool failed')
  stopped=requested_stop(root,owner.epoch)
except Exception as error:
 failure=f'{type(error).__name__}: {error}';stopped=requested_stop(root,owner.epoch);interrupted=isinstance(error,InterruptedError)
finally:
 status='FAILED' if failure and not interrupted else ('STOPPED_BY_REQUEST' if stopped else 'PASS')
 atomic_json(root/'FIXTURE_RECEIPT.json',dict(status=status,failure=failure,owned_processes_after=owner.others(),hardware_accessed=False,rf_operations=0))
 owner.finish(status,failure);save_current('ACTIVE')
if failure and not interrupted:raise SystemExit(1)
