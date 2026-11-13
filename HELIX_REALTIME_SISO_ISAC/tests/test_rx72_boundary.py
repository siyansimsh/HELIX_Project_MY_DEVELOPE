"""Actual reference FFT/wrapper exports, conservative fence and RXM1 packets."""
import struct
import unittest
import numpy as np
from helix_isac.storage import PROJECT, REPO, checked, load, sha256
from helix_isac.checkpoint import source_identity
from helix_isac.transport.rxm1 import Assembler, Packet
from helix_isac.transport.rx72_reference import REFERENCE_INPUTS
from tools.helix_live_monitor.python.helix_monitor.canonical import CanonicalReaders


class Rx72BoundaryEvidenceTests(unittest.TestCase):
    root = PROJECT/'results/rx72_boundary_004'

    def test_vendor_run_has_25_scenarios_and_matching_tool_terminal_identities(self):
        r = load(self.root/'RX72_BOUNDARY_RECEIPT.json')
        self.assertEqual(r['status'], 'PASS')
        self.assertEqual([len(s['scenarios']) for s in r['simulations']], [16, 9])
        self.assertEqual(len(r['commands']), 6)
        self.assertEqual(len(r['compile_inputs']), 89)
        self.assertEqual(len(r['vendor_library_pins']), 40)
        for c in r['commands']:
            proc = load(checked(c['process'])); terminal = load(checked(c['terminal']))
            self.assertEqual(proc['process_identity'], terminal['process_identity'])
            self.assertTrue(terminal['observed_terminal']); self.assertEqual(terminal['returncode'], 0)
            for key in ['command', 'stdout', 'stderr']: checked(c[key])
        for tool in r['tools'].values():
            for pin in tool.values(): checked(pin)
        for pin in r['compile_inputs']+r['simulation_kernels']+r['vendor_library_pins']+r['traces']: checked(pin)

    def test_reference_export_and_288_packet_payloads_are_identical(self):
        r = load(self.root/'CROSS_LANGUAGE.json')
        self.assertEqual((r['counts']['input_beats'], r['counts']['reference_beats']), (368640, 292320))
        self.assertEqual((len(r['grids']), len(r['datagrams'])), (24, 288))
        refs = [line.split() for line in (self.root/'work/REFERENCE_EVENTS.hex').read_text().splitlines()]
        for i, grid in enumerate(r['grids']):
            rows = refs[i*12180:(i+1)*12180]
            self.assertEqual([(int(x[2]), int(x[3]), int(x[5]), int(x[6])) for x in rows],
                [(j%870+1, j//870+1, int(j==12179), int(j==0)) for j in range(12180)])
            raw = checked(grid['raw']).read_bytes()
            self.assertEqual(raw, b''.join(int(x[4], 16).to_bytes(8, 'little') for x in rows))
            packets = [Packet.decode(checked(p).read_bytes()) for p in r['datagrams'][i*12:(i+1)*12]]
            self.assertEqual(raw, b''.join(p.payload for p in packets))
            self.assertEqual([p.index for p in packets], list(range(12)))
            self.assertTrue(all((p.context.epoch, p.context.sequence)==(i//3+1, i%3+1) for p in packets))

    def test_persistent_host_owner_reorders_three_actual_grids_per_phase(self):
        r = load(self.root/'CROSS_LANGUAGE.json')
        for phase in range(8):
            owner = Assembler(0x123456789abcdef0, phase+1, first_sequence=1, window=4)
            events = []
            for now, pin in enumerate(reversed(r['datagrams'][phase*36:(phase+1)*36])):
                events += owner.expire(now)
                events += owner.feed(checked(pin).read_bytes(), now)
            self.assertEqual([e.sequence for e in events], [1, 2, 3])
            self.assertTrue(all(e.status=='COMPLETE' for e in events))
            self.assertEqual([e.raw for e in events], [checked(g['raw']).read_bytes() for g in r['grids'][phase*3:(phase+1)*3]])
            self.assertEqual(owner.counts['complete_grids'], 3)
            self.assertEqual(owner.retained_bytes, 0)
            self.assertLessEqual(owner.peak_retained_bytes, 4*97440)

    def test_canonical_iq_order_and_real_marker_bits_are_preserved(self):
        r = load(self.root/'CROSS_LANGUAGE.json'); reader = CanonicalReaders()
        for grid in r['grids']:
            path = checked(grid['raw']); raw = path.read_bytes()
            q = np.array(list(struct.iter_unpack('<hhhh', raw)), dtype=np.int32)
            wanted = q[:, :2].reshape(-1)+1j*q[:, 2:].reshape(-1)
            actual = reader.complex_samples(path, 97440)
            self.assertTrue(np.array_equal(actual, wanted))
            self.assertEqual(actual.reshape(14, 1740).shape, (14, 1740))
            self.assertEqual(tuple(q[0, :2]&1), (1, 1))
            self.assertFalse(np.any(q[1:, :2]&1))

    def test_fault_fence_aborts_same_edge_bad_final_word(self):
        faults = load(self.root/'work/FAULTS.json')
        self.assertEqual(faults['faults'], [64, 2, 4, 8, 16, 32, 32, 64, 128, 256, 512, 16, 256, 1, 0, 1])
        self.assertEqual((faults['producer_faults'], faults['producer_aborted_sequence'], faults['complete_grids']), (128, 1, 0))
        self.assertGreater(load(self.root/'work/COUNTS.json')['stalls'], 0)

    def test_reference_and_executed_tap_sources_are_pinned_on_resume(self):
        r = load(self.root/'RX72_BOUNDARY_RECEIPT.json')
        binding = load(checked(r['reference_binding'])); self.assertEqual(len(binding['files']), 97)
        current = source_identity()
        for name, digest in REFERENCE_INPUTS.items(): self.assertEqual(current[name], digest)
        for row in binding['files']:
            self.assertEqual(checked(row['original']).read_bytes(), checked(row['archive']).read_bytes())
        archive = load(checked(r['sources']))
        for name in ['transport/rtl/rx72_grid_tap.sv', 'tests/rtl/rx72_boundary_tb.sv', 'tests/rtl/rx72_tap_fault_tb.sv', 'scripts/test-rx72-boundary']:
            row = next(x for x in archive['files'] if x['original']['path'].endswith(name))
            self.assertEqual(checked(row['original']).read_bytes(), checked(row['archive']).read_bytes())
        self.assertEqual(sum(p['path'].endswith('.vhd') for p in r['compile_inputs']), 81)
        self.assertFalse(any(p['path'].endswith('ofdm_fifo_models.vhd') for p in r['compile_inputs']))

    def test_model_substitution_is_explicit_and_not_rf_qualification(self):
        for name, vendor in [('rx72_boundary_002', False), ('rx72_boundary_004', True)]:
            r = load(PROJECT/'results'/name/'RX72_BOUNDARY_RECEIPT.json')
            self.assertEqual(r['status'], 'PASS'); self.assertEqual(r['vendor_fifo_model'], vendor)
            for key in ['actual_deployed_source_integrated', 'full_cdc_qualified', 'routed_timing_qualified',
                        'physical_transport_qualified', 'rf_time_qualified', 'phase_coherence_qualified', 'hardware_accessed', 'rf_operations']:
                self.assertFalse(r[key])
            oracle = load(checked(r['oracle']))
            for grid in oracle['grids']:
                self.assertEqual(grid['new_acquisitions'], 0); self.assertFalse(grid['crc_evaluated'])
                self.assertIsNone(grid['timing_assertions']['rf_ticks'])
                self.assertFalse(grid['timing_assertions']['physical_time_qualified'])
                self.assertFalse(grid['timing_assertions']['phase_coherence_qualified'])
        self.assertNotEqual(sha256(PROJECT/'results/rx72_boundary_002/decoded/GRID_00.bin'), sha256(self.root/'decoded/GRID_00.bin'))

    def test_failed_attempts_are_preserved_and_guarded_generation_is_separate(self):
        first = load(PROJECT/'results/rx72_boundary_001/RX72_BOUNDARY_RECEIPT.json')
        self.assertEqual(first['status'], 'FAILED'); self.assertEqual(len(first['commands']), 1)
        self.assertNotEqual(first['commands'][0]['returncode'], 0)
        preflight = load(PROJECT/'results/rx72_boundary_003/RX72_BOUNDARY_RECEIPT.json')
        self.assertEqual(preflight['status'], 'FAILED'); self.assertEqual(preflight['commands'], [])
        gen = load(PROJECT/'results/rx72_vendor_fifos_002/VENDOR_FIFO_RECEIPT.json')
        self.assertEqual(gen['status'], 'PASS'); self.assertTrue(gen['import_ip_used']); self.assertTrue(gen['generation_root_guard'])
        self.assertEqual(gen['returncode'], 0)
        for pin in gen['simulation_sources']:
            self.assertTrue(checked(pin).is_relative_to(PROJECT/'results/rx72_vendor_fifos_002'))
        params = checked(gen['parameters']).read_text()
        self.assertIn('FIFO_SYM_OFFSET 32 256 First_Word_Fall_Through', params)
        self.assertIn('FFT_SHIFT_FIFO 32 2048 First_Word_Fall_Through', params)

    def test_unintended_generated_paths_keep_unknown_preimages_and_post_hashes(self):
        root = PROJECT/'results/rx72_vendor_fifos_001'
        gen = load(root/'VENDOR_FIFO_RECEIPT.json')
        self.assertEqual(gen['status'], 'FAILED'); self.assertEqual(gen['returncode'], 0)
        deviation = load(root/'GENERATED_PATH_DEVIATION.json')
        self.assertEqual(deviation['pre_generation_file_identity'], 'UNKNOWN')
        self.assertTrue(deviation['cannot_prove_whether_existing_generated_files_were_overwritten'])
        self.assertFalse(deviation['deletion_or_rollback_performed'])
        self.assertEqual(len(deviation['files']), 14)
        self.assertEqual(sum(x['descriptor']['size_bytes'] for x in deviation['files']), 6219820)
        for row in deviation['files']:
            path = checked(row['descriptor'])
            self.assertTrue(path.is_relative_to(REPO)); self.assertFalse(path.is_relative_to(PROJECT))
        for row in deviation['original_reference_xci_verified_unchanged']:
            self.assertEqual(checked(row['original']).read_bytes(), checked(row['archive']).read_bytes())
