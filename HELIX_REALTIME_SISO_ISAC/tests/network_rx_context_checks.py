"""Explicit localhost check using the complete full-RX worker and saved RTL bytes.

Not discovered by the default test_*.py suite. Run explicitly after the current
managed job is terminal. Original packet arrival spacing and RF are unqualified.
"""
from dataclasses import asdict
from contextlib import nullcontext
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from helix_isac.storage import PROJECT,REPO,atomic_bytes,checked,load
from helix_isac.transport.rxm1 import Packet


class FullRxContextSocketTests(unittest.TestCase):
    def test_whole_worker_preserves_exact_context_for_all23_saved_grids(self):
        scripts=Path(os.environ.get('HELIX_RX_CONTEXT_SCRIPT_ROOT',str(PROJECT/'scripts')))
        source=PROJECT/'results/full_rx_path_003/CROSS_LANGUAGE.json'
        reference=load(source);expected={}
        for window in reference['windows']:
            for pin in window['datagrams']:
                packet=Packet.decode(checked(pin).read_bytes());c=packet.context
                key=(window['phase'],c.nonce,c.epoch,c.sequence)
                if key in expected:self.assertEqual(expected[key],c)
                expected[key]=c
        self.assertEqual(len(expected),23)
        retained=os.environ.get('HELIX_RX_CONTEXT_CHECK_OUTPUT_ROOT')
        if retained:self.assertFalse(Path(retained).exists(),'fresh retained output root required')
        with (nullcontext(retained)if retained else tempfile.TemporaryDirectory())as name:
            root=Path(name);atomic_bytes(root/'CROSS_LANGUAGE.json',source.read_bytes())
            env=dict(os.environ,PYTHONPATH=os.pathsep.join([str(PROJECT/'src'),str(REPO)]),
                     PYTHONDONTWRITEBYTECODE='1')
            result=subprocess.run([sys.executable,str(scripts/'full-rx-socket-worker'),str(root)],
                cwd=REPO,env=env,capture_output=True,text=True,timeout=60)
            self.assertEqual(result.returncode,0,result.stdout+'\n'+result.stderr)
            qa=load(root/'SOCKET_QA.json');self.assertEqual(qa['status'],'PASS')
            self.assertEqual(qa['complete_grids'],23);observed=set()
            for case in qa['cases']:
                ack=load(checked(case['ack']))
                self.assertEqual(ack['receipts'],[row['receipt']for row in case['events']])
                for item in case['events']:
                    event=load(checked(item['receipt']));binding=event['binding']
                    key=(case['phase'],binding['nonce'],binding['epoch'],event['sequence'])
                    self.assertEqual(event['context'],asdict(expected[key]))
                    self.assertEqual(event['received_mask'],0xfff)
                    self.assertEqual(event['raw'],item['raw']);checked(event['raw'])
                    observed.add(key)
            self.assertEqual(observed,set(expected))
            for name in ['physical_transport_qualified','rf_time_qualified','phase_coherence_qualified']:
                self.assertFalse(qa[name])


if __name__=='__main__':unittest.main()
