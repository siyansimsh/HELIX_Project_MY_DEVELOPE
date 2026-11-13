"""Pinned actual envelope exports/native dispatch and scoped synthesis evidence."""
import struct
import unittest
from pathlib import Path
from helix_isac.storage import PROJECT, load, checked


class ControlEnvelopeEvidenceTests(unittest.TestCase):
    def test_six_complete_rtl_envelopes_preserve_exact_peer_and_payload(self):
        root=PROJECT/'results/control_envelope_001'
        receipt=load(root/'CONTROL_ENVELOPE_RECEIPT.json')
        self.assertEqual(receipt['status'],'PASS')
        self.assertEqual(len(receipt['commands']),5)
        for command in receipt['commands']:
            self.assertEqual(command['returncode'],0)
            self.assertEqual(load(checked(command['process']))['process_identity'],
                             load(checked(command['terminal']))['process_identity'])
        qa=load(checked(receipt['oracle']))
        self.assertEqual((qa['emitted_envelopes'],qa['emitted_bytes'],qa['c_cases']),(6,576,22))
        self.assertFalse(qa['payload_or_peer_filled_from_reference'])
        for pin in qa['products']:
            wire=checked(pin).read_bytes()
            self.assertEqual(len(wire),96)
            self.assertEqual(struct.unpack('<4sHH',wire[:8]),(b'HRE1',1,1))
            self.assertEqual(struct.unpack('<IHHII',wire[16:32]),(0xc0000201,42000,10000,64,0))
            self.assertEqual(wire[32:36],b'HRC1')

    def test_timeout_and_rejection_preserve_prefix_and_never_execute_twice(self):
        root=PROJECT/'results/control_envelope_001'
        receipt=load(root/'CONTROL_ENVELOPE_RECEIPT.json')
        sim=next(row for row in receipt['commands'] if row['name']=='simulate')
        output=checked(sim['stdout']).read_text()
        self.assertEqual(sum(line.startswith('PASS envelope_') for line in output.splitlines()),14)
        self.assertIn('PASS envelope_no_last_timeout',output)
        qa=load(checked(receipt['oracle']))
        cases={row['name']:row for row in qa['cases']}
        for name in ['duplicate_dma_envelope_never_reexecutes','failed_explicit_peer_send_poison',
                     'max64_exhaustion_without_wrap']:
            self.assertEqual(cases[name]['backend_calls'],1)
        for name in ['actual_length_64','actual_length_95','actual_length_97','peer_ip','peer_port','local_port',
                     'bad_sequence_0','bad_sequence_2','bad_sequence_4294967296','invalid_hrc_payload']:
            self.assertEqual(cases[name]['backend_calls'],0)
        self.assertFalse(receipt['firmware_integrated'])
        self.assertFalse(receipt['physical_peer_or_25ms_qualified'])

    def test_synthesized_current_rtl_has_no_blackboxes_and_no_physical_claim(self):
        root=PROJECT/'results/control_envelope_synth_001'
        receipt=load(root/'CONTROL_ENVELOPE_RECEIPT.json')
        qa=load(checked(receipt['oracle']))
        self.assertEqual(receipt['status'],'PASS')
        self.assertTrue(receipt['synthesis_only'])
        self.assertEqual((qa['lut'],qa['registers'],qa['blackboxes']),(427,1020,0))
        self.assertFalse(qa['place_route_performed'])
        checked(qa['dcp'])
        for pin in receipt['compile_inputs']:
            path=checked(pin)
            if path.name=='control_udp_envelope.sv':
                self.assertEqual(path.read_bytes(),(PROJECT/'src/helix_isac/transport/rtl'/path.name).read_bytes())
