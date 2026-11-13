"""No tool launch. Binding failures must precede socket admission."""
from pathlib import Path
import unittest
from unittest.mock import patch

from helix_isac.storage import PROJECT, load, checked
from helix_isac.transport.register_rpc import Binding, Client, ControlError


class RegisterBindingChecks(unittest.TestCase):
    def reject(self, binding, reason):
        with patch('helix_isac.transport.register_rpc.socket.socket') as create:
            with self.assertRaisesRegex(ControlError, reason):
                Client(binding)
            create.assert_not_called()

    def test_physical_backend_rejected_before_io(self):
        self.reject(Binding(('127.0.0.1', 1000), 1, 2, 'LIVE_FPGA'), 'NOT_QUALIFIED')

    def test_nonliteral_or_nonloopback_peer_rejected(self):
        for host in ['localhost', '127.0.0.2', '192.168.5.128', '::1']:
            self.reject(Binding((host, 1000), 1, 2), 'LOOPBACK_REQUIRED')

    def test_peer_port_type_and_range_rejected(self):
        for port in [True, 0, -1, 65536, '1000']:
            self.reject(Binding(('127.0.0.1', port), 1, 2), 'LOOPBACK_REQUIRED')

    def test_lifetime_not_inferred_from_host_time_or_zero(self):
        for instance, session in [(0, 2), (1, 0), (-1, 2), (1, 1 << 64), (True, 2)]:
            self.reject(Binding(('127.0.0.1', 1000), instance, session), 'LIFETIME_REQUIRED')

    def test_portable_c_inputs_are_in_checkpoint_identity(self):
        from helix_isac.checkpoint import source_identity
        sources = source_identity()
        for suffix in ['c', 'h']:
            name = 'HELIX_REALTIME_SISO_ISAC/src/helix_isac/transport/native/register_rpc_service.' + suffix
            self.assertIn(name, sources)

    def test_send_exception_keeps_write_uncertainty_without_retry(self):
        with patch('helix_isac.transport.register_rpc.socket.socket') as create:
            sock = create.return_value
            sock.recvmsg.side_effect = BlockingIOError()
            sock.send.side_effect = InterruptedError('uncertain send boundary')
            client = Client(Binding(('127.0.0.1', 1000), 1, 2), clock=lambda: 100)
            with self.assertRaisesRegex(ControlError, 'uncertain send boundary'):
                client.exchange(1, 'W', 0, 42, 25100)
            self.assertTrue(client.attempt['send_attempted'])
            self.assertTrue(client.attempt['write_may_have_executed'])
            self.assertFalse(client.attempt['sent'])
            with self.assertRaises(ControlError):
                client.exchange(1, 'W', 0, 42, 25100)
            self.assertEqual(sock.send.call_count, 1)
            client.close()


class RegisterRpcEvidenceChecks(unittest.TestCase):
    def test_current_compiled_service_and_matching_command_terminals(self):
        root = PROJECT / 'results/register_rpc_003'
        receipt = load(root / 'REGISTER_RPC_RECEIPT.json')
        self.assertEqual(receipt['status'], 'PASS')
        self.assertEqual(len(receipt['commands']), 2)
        checked(receipt['binary'])
        for command in receipt['commands']:
            self.assertEqual(command['returncode'], 0)
            process = load(checked(command['process']))
            terminal = load(checked(command['terminal']))
            self.assertEqual(terminal['process_identity'], process['process_identity'])
            self.assertEqual(terminal['returncode'], 0)
        qa = load(checked(receipt['oracle']))
        self.assertEqual((qa['status'], qa['tests_run'], qa['failures'], qa['errors']), ('PASS', 24, [], []))
        self.assertEqual([row['outcome'] for row in qa['owner_outcomes']],
                         ['COMPLETED_CONFIGURE_AND_VERIFY', 'COMPLETED_OPEN_AND_PREPARE'])
        self.assertFalse(receipt['production_25ms_transport_qualified'])

    def test_first_failure_and_uncertain_write_evidence_not_relabelled(self):
        first = load(PROJECT / 'results/register_rpc_001/REGISTER_RPC_QA.json')
        self.assertEqual(first['status'], 'FAILED')
        self.assertEqual(len(first['errors']), 2)
        lost = load(PROJECT / 'results/register_rpc_003/observed/test_lost_write_ack_observes_effect_once_and_never_retries.json')
        self.assertEqual(len(lost['servers'][0]['backend_calls']), 1)
        self.assertEqual(len(lost['servers'][0]['requests']), 1)
        attempt = lost['clients'][0]['attempt']
        self.assertTrue(attempt['write_may_have_executed'])
        self.assertEqual(attempt['error'], 'RPC_DEADLINE')
        self.assertFalse(attempt['response_received'])


if __name__ == '__main__':
    unittest.main()
