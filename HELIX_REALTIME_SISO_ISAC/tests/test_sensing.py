from dataclasses import replace
import unittest
import numpy as np
from helix_isac.sensing.range_doppler import CoherentSample, compute


def scene(*, sparse=False):
    n, m, delay_bin, doppler_bin, dt = 120, 32, 7, 4, .001
    sub = np.array([k for k in range(n) if k % 6 in (0, 1)]) if sparse else np.arange(n)
    samples = [CoherentSample(
        np.exp(-2j*np.pi*sub*delay_bin/n) * np.exp(2j*np.pi*doppler_bin*i/m),
        sub, f'SYNTH_{i}', f'{i:064x}', i, i*1000, 1_000_000, 'SYNTH_CLOCK', 'SYNTH_EPOCH', 'SYNTHETIC')
        for i in range(m)]
    q = dict(schema='HELIX_PHASE_QUALIFICATION_V1', qualified=True, source_kind='SYNTHETIC',
             clock_id='SYNTH_CLOCK', phase_epoch='SYNTH_EPOCH', rf_time_observed=True,
             sync_cfo_cpe_nco_reviewed=True,
             inputs=[dict(acquisition_id=s.acquisition_id, raw_sha256=s.raw_sha256) for s in samples])
    return samples, q


class SensingTests(unittest.TestCase):
    def test_known_delay_doppler_and_units(self):
        samples, q = scene()
        result = compute(samples, q, clutter=False, grid_size=120)
        rd = np.array(result['power_db_relative'])
        r, d = np.unravel_index(np.argmax(rd), rd.shape)
        self.assertEqual(r, 7)
        self.assertAlmostEqual(result['delay_s'][r], 7/(120*30000))
        self.assertAlmostEqual(result['doppler_hz'][d], 125)
        self.assertAlmostEqual(result['doppler_bin_hz'], 31.25)
        self.assertAlmostEqual(result['observation_aperture_s'], .031)
        self.assertAlmostEqual(rd[r,d], 0, places=10)
        self.assertEqual(result['status'], 'SYNTHETIC')

    def test_actual_type2_pattern_uses_coordinates_and_psf(self):
        samples, q = scene(sparse=True)
        result = compute(samples, q, clutter=False, grid_size=120)
        rd = np.array(result['power_db_relative'])
        r, d = np.unravel_index(np.argmax(rd), rd.shape)
        self.assertEqual(r, 7)
        self.assertAlmostEqual(result['doppler_hz'][d], 125)
        self.assertEqual(len(result['sparse_mask_psf']), 120)
        self.assertGreater(result['sparse_mask_psf'][20], .5)  # grating lobes retained

    def test_host_time_cannot_replace_rf_ticks(self):
        samples, q = scene()
        samples[10] = replace(samples[10], rf_ticks=None)
        self.assertEqual(compute(samples,q)['status'], 'UNQUALIFIED')

    def test_phase_epoch_discontinuity_rejected(self):
        samples, q = scene()
        samples[10] = replace(samples[10], phase_epoch='NEW_EPOCH')
        self.assertEqual(compute(samples,q)['status'], 'UNQUALIFIED')

    def test_grid_gap_rejected(self):
        samples, q = scene()
        samples[10] = replace(samples[10], sequence=11)
        self.assertEqual(compute(samples,q)['status'], 'UNQUALIFIED')

    def test_nonuniform_rf_time_rejected(self):
        samples, q = scene()
        samples[10] = replace(samples[10], rf_ticks=samples[10].rf_ticks+1)
        self.assertEqual(compute(samples,q)['status'], 'UNQUALIFIED')

    def test_counter_wrap_cannot_become_uniform_by_uint_overflow(self):
        samples,q=scene()
        samples=[replace(s,rf_ticks=(2**64-16000+i*1000) % 2**64) for i,s in enumerate(samples)]
        self.assertEqual(compute(samples,q)['status'],'UNQUALIFIED')

    def test_missing_qualification_and_short_window(self):
        samples, q = scene()
        self.assertEqual(compute(samples,None)['status'], 'UNQUALIFIED')
        self.assertEqual(compute(samples[:1],q)['status'], 'UNQUALIFIED')

    def test_synthetic_qualification_cannot_validate_live(self):
        samples, q = scene()
        samples = [replace(s, source_kind='LIVE_OTA') for s in samples]
        self.assertEqual(compute(samples,q)['status'], 'UNQUALIFIED')

    def test_static_clutter_subtraction(self):
        samples,q = scene()
        samples=[replace(s,cfr=np.ones_like(s.cfr)) for s in samples]
        result=compute(samples,q,clutter=True,grid_size=120)
        self.assertLess(np.max(result['power_db_relative']), -200)
