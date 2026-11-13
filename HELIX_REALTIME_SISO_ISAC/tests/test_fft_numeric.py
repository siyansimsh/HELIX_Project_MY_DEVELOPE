"""Declared ideal-OFDM geometry and actual stage/wire/DSP artifacts; no tools."""
from pathlib import Path
import unittest
import numpy as np

from helix_isac.storage import PROJECT, load, checked
from helix_isac.transport.fft_numeric import (
    ACTIVE, SYMBOLS, NFFT, FIRST_BIN, CP_LENGTHS, pack_pairs, unpack_grid,
    synthesize, quantize, error_metrics, hex_words,
)


def unpack_time(content):
    a = np.frombuffer(content, dtype='<i2').reshape(-1, 4)
    return a[:, :2].reshape(-1).astype(float)+1j*a[:, 2:].reshape(-1).astype(float)


class IdealOfdmContractTests(unittest.TestCase):
    def test_canonical_grid_uses_i0_i1_q0_q1_and_fortran_symbol_order(self):
        a = np.arange(ACTIVE*SYMBOLS).reshape((ACTIVE, SYMBOLS), order='F') % 101
        grid = a + 1j*(100-a)
        raw = pack_pairs(grid.real.flatten(order='F'), grid.imag.flatten(order='F'))
        np.testing.assert_array_equal(unpack_grid(raw)*16384, grid)
        np.testing.assert_array_equal(np.frombuffer(raw, dtype='<i2')[:4], [0, 1, 100, 99])

    def test_real_marker_is_only_in_discarded_first_cp_and_cp_is_periodic(self):
        rng = np.random.default_rng(812)
        grid = (rng.choice([-1, 1], (ACTIVE, SYMBOLS))+1j*rng.choice([-1, 1], (ACTIVE, SYMBOLS)))/np.sqrt(2)
        generated = synthesize(grid)
        time = unpack_time(generated['core']).reshape((NFFT, SYMBOLS), order='F')
        slot = unpack_time(generated['slot'])
        self.assertEqual(len(slot), 30720)
        offset = 0
        for symbol, cp in enumerate(CP_LENGTHS):
            np.testing.assert_array_equal(slot[offset+cp:offset+cp+NFFT], time[:, symbol])
            start = 2 if symbol == 0 else 0
            np.testing.assert_array_equal(slot[offset+start:offset+cp], time[-cp+start:, symbol])
            offset += cp+NFFT
        re = slot.real.astype(np.int64)
        np.testing.assert_array_equal(re[:2]&1, [1, 1])
        self.assertFalse(np.any(re[2:]&1))

    def test_declared_band_edges_and_dc_do_not_require_fitted_bin_shift(self):
        for active_bin in [0, 870, 1739]:
            with self.subTest(bin=active_bin):
                grid = np.zeros((ACTIVE, SYMBOLS), dtype=complex)
                grid[active_bin] = 1
                time = unpack_time(synthesize(grid)['core']).reshape((NFFT, SYMBOLS), order='F')
                output = np.fft.fftshift(np.fft.fft(time, axis=0), axes=0)
                self.assertTrue(np.all(np.argmax(abs(output), axis=0) == FIRST_BIN+active_bin))

    def test_quantizer_rounds_half_away_from_zero_and_refuses_clipping(self):
        np.testing.assert_array_equal(quantize([-.5, .5, -1.5, 1.5]), [-1, 1, -2, 2])
        for values in [[32768], [-32768], [np.nan], [np.inf]]:
            with self.assertRaises(ValueError):
                quantize(values)

    def test_bad_geometry_and_ssr2_range_are_rejected(self):
        for raw in [b'', b'\x00'*97439]:
            with self.assertRaises(ValueError):
                unpack_grid(raw)
        for re, im in [([1], [1]), ([1, 2], [1]), ([32768, 0], [0, 0])]:
            with self.assertRaises(ValueError):
                pack_pairs(re, im)
        with self.assertRaises(ValueError):
            synthesize(np.zeros((1740, 13)))

    def test_hex_and_error_metrics_preserve_bytes_without_alignment_or_gain_fit(self):
        raw = pack_pairs(np.array([-32768, 32767]), np.array([123, -456]))
        self.assertEqual(int(hex_words(raw).strip(), 16).to_bytes(8, 'little'), raw)
        expected = np.array([1+1j, 2-1j, -3+2j])
        self.assertAlmostEqual(error_metrics(1.1*expected, expected)['evm_rms'], .1)
        self.assertGreater(error_metrics(np.roll(expected, 1), expected)['evm_rms'], .1)


class ActualOfdmEvidenceTests(unittest.TestCase):
    numeric = PROJECT/'results/fft_numeric_001'
    actual = PROJECT/'results/ofdm_host_001'
    analysis = PROJECT/'results/ofdm_host_analysis_001'

    def test_core_and_wrapper_checks_are_distinct_and_not_bit_exact_core_claim(self):
        q = load(self.numeric/'FFT_NUMERIC_QA.json')
        self.assertEqual(q['status'], 'PASS_NUMERICAL_CHECKS')
        self.assertTrue(all(q['checks'].values()))
        self.assertFalse(q['bit_exact_fixed_point_core_proven'])
        self.assertGreater(q['core_math']['different'], 0)
        self.assertLess(q['core_math']['evm_rms'], .001)
        for key in ['wrapper_input', 'fftshift_exact', 'cropped_export_exact']:
            self.assertEqual(q[key]['different'], 0)
        self.assertLess(q['canonical_grid']['evm_rms'], .01)
        self.assertFalse(q['oracle_has_fitted_alignment_gain_or_phase'])

    def test_full_path_received_raw_matches_same_run_tap_wire_and_numeric_probe(self):
        q = load(self.analysis/'OFDM_FULL_PATH_ANALYSIS.json')
        self.assertEqual(q['status'], 'PASS_IDEAL_OFDM_SAME_BATCH_FFT_MAC_HOST_CB_TB_JPEG')
        self.assertEqual((q['wire_frames'], q['ethernet_fcs_passed'], q['rxm1_packets'], q['actual_banks']), (12, 12, 12, 3))
        raw = checked(q['received_raw']).read_bytes()
        self.assertEqual(raw, checked(q['same_run_tap']).read_bytes())
        self.assertEqual(raw, checked(q['observed_numeric_raw']).read_bytes())
        self.assertTrue(q['stop_after_final_term'])

    def test_fresh_decoder_uses_received_raw_and_same_decoded_tb_and_jpeg(self):
        q = load(self.analysis/'OFDM_DECODE_QA.json')
        self.assertEqual(q['status'], 'PASS_IDEAL_OFDM_FULL_PATH_CB_TB_JPEG')
        self.assertEqual((q['crc_evaluated_tbs'], q['code_blocks_passed'], q['complete_frames']), (1, 3, 1))
        self.assertEqual(checked(q['decoded_tb']).read_bytes(), checked(q['expected_tb']).read_bytes())
        self.assertEqual(checked(q['decoded_jpeg']).read_bytes(), checked(q['expected_jpeg']).read_bytes())
        self.assertEqual(q['jpeg_dimensions'], [160, 90])
        job = load(checked(q['decoder_job']))
        self.assertEqual(set(job), {'contract', 'operation', 'public_dir', 'phy', 'inputs', 'output'})
        self.assertEqual(job['inputs'][0]['sha256'], q['received_raw']['sha256'])
        self.assertFalse(load(checked(q['decoder_summary']))['reference_payload_used_for_decoding'])

    def test_method_failure_and_zero_new_execution_saved_analysis_are_retained(self):
        original = load(self.actual/'OFDM_HOST_RECEIPT.json')
        self.assertEqual(original['status'], 'FAILED')
        self.assertEqual(original['failure'], "AttributeError: 'FrameAssembler' object has no attribute 'accept'")
        saved = load(self.analysis/'OFDM_SAVED_ANALYSIS_RECEIPT.json')
        self.assertEqual(saved['status'], 'PASS')
        for key in ['new_simulations', 'new_decoder_invocations', 'new_crc_evaluations']:
            self.assertEqual(saved[key], 0)
        self.assertEqual(saved['consumed_prior_crc_evaluated_tbs'], 1)
        self.assertFalse(saved['source_receipt_modified'])
        for root, name in [(self.numeric, 'FFT_NUMERIC_RECEIPT.json'), (self.actual, 'OFDM_HOST_RECEIPT.json')]:
            receipt = load(root/name)
            for command in receipt['commands']:
                self.assertEqual(command['returncode'], 0)
                self.assertEqual(load(checked(command['process']))['process_identity'], load(checked(command['terminal']))['process_identity'])
        for key in ['original_tx_rtl_simulated', 'new_camera_acquisition', 'browser_display_tested', 'physical_transport_qualified', 'hardware_accessed']:
            self.assertFalse(load(self.analysis/'OFDM_DECODE_QA.json')[key])
