"""Offline orchestration regressions. Never open a network socket or execute a physical runner."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from unittest.mock import MagicMock, patch

out = Path(__file__).resolve().parent
sys.path.insert(0, str(out.parents[1]/'runbooks/p3_p0'))
import boot_gate as g


class GateTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory(dir=g.RESULTS, prefix='tmp_bootgate_')
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.args = Namespace(boot_dir=self.root, session_id='OFFLINE_TEST')
        self.real = g.RESULTS/'p3_lab_20261203_P3PDU_boot8'
        shutil.copyfile(self.real/'put_K1.json', self.root/'put_K1.json')

    def test_refused_authorization_never_snapshots_or_runs(self):
        with patch.object(g.sys.stdin, 'isatty', return_value=True), patch.object(g, 'snapshot') as cold, \
             patch.object(g.subprocess, 'run', side_effect=subprocess.CalledProcessError(1, 'authorize')) as launch:
            result = g.live(self.args)
        self.assertEqual(result['verdict'], 'PROCEDURE_STOP')
        self.assertEqual(launch.call_count, 1)
        self.assertEqual(launch.call_args.args[0][2], 'authorize')
        self.assertNotIn('input', launch.call_args.kwargs)
        cold.assert_not_called()

    def test_cold_alarm_stops_before_transmit(self):
        with patch.object(g.sys.stdin, 'isatty', return_value=True), \
             patch.object(g, 'snapshot', side_effect=ValueError('ADC2_converter0_ISR')), \
             patch.object(g.subprocess, 'run') as launch:
            result = g.live(self.args)
        self.assertIn('ADC2_converter0_ISR', result['error'])
        self.assertEqual(launch.call_count, 1)

    def test_once_only_and_no_reuse(self):
        sequence = []
        def record(argv, **opts):
            sequence.append(argv[2])
            self.assertNotIn('input', opts)
            self.assertEqual(argv[argv.index('--replay-copies')+1], '16')
            return subprocess.CompletedProcess(argv, 0)
        measured = dict(session=self.args.session_id, image='P3PDU', verdict='PASS', error='')
        with patch.object(g.sys.stdin, 'isatty', return_value=True), \
             patch.object(g, 'snapshot', side_effect=lambda _: sequence.append('cold')), \
             patch.object(g.subprocess, 'run', side_effect=record), patch.object(g, 'score', return_value=measured):
            self.assertEqual(g.live(self.args)['verdict'], 'PASS')
            with self.assertRaises(FileExistsError):
                g.live(self.args)
        self.assertEqual(sequence, ['authorize','cold','run'])

    def test_cold_words_and_short_reply(self):
        with (self.real/'cold_csr.tsv').open() as f:
            values = [int(line.split()[-1],16).to_bytes(4,'little') for line in list(f)[1:]]
        sock = MagicMock()
        sock.recv.side_effect = values*2
        with patch.object(g.socket, 'socket') as factory:
            factory.return_value.__enter__.return_value = sock
            g.snapshot(self.root/'cold.tsv')
            words = [c.args[0] for c in sock.send.call_args_list]
            self.assertEqual(len(words),38)
            self.assertTrue(all(v.startswith(b'readReg ') for v in words))
            sock.recv.side_effect = [b'']
            with self.assertRaisesRegex(ValueError, 'response word'):
                g.snapshot(self.root/'bad.tsv')

    def test_cold_reference_alarm(self):
        with (self.real/'cold_csr.tsv').open() as f:
            vals = {row['name']:int(row['raw_hex'],16) for row in g.csv.DictReader(f,delimiter='\t')}
        vals['ADC2_converter0_ISR'] = 8
        with patch.object(g.socket, 'socket') as factory:
            factory.return_value.__enter__.return_value.recv.side_effect = [vals[n].to_bytes(4,'little') for n in g.REGISTERS]
            with self.assertRaisesRegex(ValueError, 'ADC2_converter0_ISR'):
                g.snapshot(self.root/'overrange.tsv')

    def test_noninteractive_live_rejected_before_socket(self):
        with patch.object(g.sys.stdin, 'isatty', return_value=False), patch.object(g.socket,'socket') as sock:
            with self.assertRaisesRegex(ValueError,'terminal'):
                g.live(self.args)
            sock.assert_not_called()


if __name__ == '__main__':
    unittest.main(verbosity=2)
