"""Ideal OFDM stimulus from a pinned canonical grid; no original TX/RF model.

The numerical oracle never fits alignment, gain or phase to the observed FFT.
Stage comparisons distinguish the fixed-point core from wrapper/FIFO ordering.
"""
from pathlib import Path
import numpy as np

from ..storage import atomic_bytes, atomic_json, checked, descriptor, load
from ..communication.encoder_session import validate_encoded_job

NFFT, ACTIVE, SYMBOLS, GRID_SCALE, RX_SCALE = 2048, 1740, 14, 16384, 1024
FIRST_BIN = 154
CP_LENGTHS = (176,) + (144,) * 13


def unpack_grid(content):
    if len(content) != ACTIVE * SYMBOLS * 4:
        raise ValueError('NUMERIC_CANONICAL_GRID_LENGTH')
    words = np.frombuffer(content, dtype='<i2').reshape(-1, 4).astype(np.float64)
    samples = words[:, :2].reshape(-1) + 1j * words[:, 2:].reshape(-1)
    return samples.reshape((ACTIVE, SYMBOLS), order='F') / GRID_SCALE


def quantize(values):
    values = np.asarray(values)
    rounded = np.sign(values) * np.floor(np.abs(values) + .5)
    if not np.all(np.isfinite(rounded)) or np.max(np.abs(rounded)) > 32767:
        raise ValueError('NUMERIC_STIMULUS_CLIPPING_OR_NONFINITE')
    return rounded.astype(np.int64)


def pack_pairs(real, imag):
    real, imag = np.asarray(real), np.asarray(imag)
    if real.ndim != 1 or real.shape != imag.shape or len(real) % 2:
        raise ValueError('NUMERIC_SSR2_GEOMETRY')
    if np.any(real < -32768) or np.any(real > 32767) or np.any(imag < -32768) or np.any(imag > 32767):
        raise ValueError('NUMERIC_SSR2_RANGE')
    words = np.column_stack((real.reshape(-1, 2), imag.reshape(-1, 2)))
    return words.astype('<i2').tobytes()


def synthesize(grid):
    grid = np.asarray(grid)
    if grid.shape != (ACTIVE, SYMBOLS) or not np.all(np.isfinite(grid)):
        raise ValueError('NUMERIC_GRID_GEOMETRY')
    bins = np.zeros((NFFT, SYMBOLS), dtype=np.complex128)
    bins[FIRST_BIN:FIRST_BIN+ACTIVE] = grid
    # Unscaled FFT followed by wrapper >>5 gives 1024*grid at input gain32768.
    time_samples = np.fft.ifft(np.fft.ifftshift(bins, axes=0), axis=0) * (RX_SCALE * 32)
    re = quantize(time_samples.real) & ~1  # real LSB is the wrapper trigger channel
    im = quantize(time_samples.imag)
    slot_re = np.concatenate([np.r_[re[-cp:, s], re[:, s]] for s, cp in enumerate(CP_LENGTHS)])
    slot_im = np.concatenate([np.r_[im[-cp:, s], im[:, s]] for s, cp in enumerate(CP_LENGTHS)])
    slot_re[:2] |= 1  # marker is in the discarded portion of the first CP only
    return dict(slot=pack_pairs(slot_re, slot_im), core=pack_pairs(re.flatten(order='F'), im.flatten(order='F')),
                quantized_time=re+1j*im, target=grid)


def hex_words(content):
    return ''.join(f'{int.from_bytes(content[i:i+8], "little"):016x}\n' for i in range(0, len(content), 8)).encode()


def prepare(root, encoded_job):
    job = validate_encoded_job(encoded_job)
    if len(job['job']['waveforms']) != 1:
        raise ValueError('ONE_CANONICAL_TB_REQUIRED_FOR_NUMERIC_PROBE')
    wave = job['job']['waveforms'][0]
    worker = load(checked(job['worker_config']))
    profile = Path(worker['profile_dir'])
    q = load(profile/'phy_contract.json')
    if (q['active_subcarriers'], q['symbols_per_slot'], q['subcarrier_spacing_khz'], q['tx_scale'], q['rx_scale']) != (ACTIVE, SYMBOLS, 30, GRID_SCALE, RX_SCALE):
        raise ValueError('NUMERIC_PROFILE_MISMATCH')
    grid = unpack_grid(checked(wave).read_bytes())
    generated = synthesize(grid)
    work = root/'work'
    atomic_bytes(work/'SLOT_INPUT.hex', hex_words(generated['slot']))
    atomic_bytes(work/'CORE_INPUT.hex', hex_words(generated['core']))
    atomic_bytes(root/'input/SLOT_SSR2.bin', generated['slot'])
    atomic_bytes(root/'input/CORE_SSR2.bin', generated['core'])
    result = dict(schema='HELIX_FFT_NUMERIC_INPUT_V1', scope='IDEAL_OFDM_FROM_SAVED_CANONICAL_GRID_NOT_ORIGINAL_TX_OR_RF',
        encoded_job=descriptor(encoded_job), canonical_waveform=wave, frame=job['job']['frame'],
        profile_artifacts=worker['profile_artifacts'], slot=descriptor(root/'input/SLOT_SSR2.bin'),
        core=descriptor(root/'input/CORE_SSR2.bin'), slot_hex=descriptor(work/'SLOT_INPUT.hex'), core_hex=descriptor(work/'CORE_INPUT.hex'),
        nfft=NFFT, active=ACTIVE, symbols=SYMBOLS, fftshift_first_bin=FIRST_BIN, cp_lengths=list(CP_LENGTHS),
        input_gain=32768, wrapper_output_shift=5, expected_rx_scale=RX_SCALE, slot_samples=len(generated['slot'])//4,
        slot_ssr2_beats=len(generated['slot'])//8, core_ssr2_beats=len(generated['core'])//8,
        real_lsb_cleared=True, first_discarded_cp_pair_marker=True, canonical_encoder_rerun=False,
        hardware_accessed=False, rf_operations=0)
    atomic_json(root/'NUMERIC_INPUT_BINDING.json', result)
    return result


def signed_words(values, bits):
    values = np.asarray(values, dtype=np.int64)
    return (values + (1 << (bits-1))) % (1 << bits) - (1 << (bits-1))


def read_complex_pairs(path, bits, *, columns=(1, 2)):
    rows = [line.split() for line in path.read_text().splitlines()]
    real = [int(r[columns[0]], 16) for r in rows]
    imag = [int(r[columns[1]], 16) for r in rows]
    mask = (1 << bits)-1
    def expand(words):
        return signed_words(np.column_stack((np.array(words, dtype=np.int64)&mask,
                    np.array(words, dtype=np.int64)>>bits)).reshape(-1), bits)
    return expand(real) + 1j*expand(imag)


def error_metrics(actual, expected):
    actual, expected = np.asarray(actual), np.asarray(expected)
    if actual.shape != expected.shape:
        raise ValueError('NUMERIC_COMPARISON_GEOMETRY')
    error = actual-expected
    return dict(samples=int(actual.size), different=int(np.count_nonzero(error)),
        rms_error=float(np.sqrt(np.mean(np.abs(error)**2))), max_error=float(np.max(np.abs(error))),
        evm_rms=float(np.sqrt(np.mean(np.abs(error)**2)/np.mean(np.abs(expected)**2))))


def analyze(root):
    binding = load(root/'NUMERIC_INPUT_BINDING.json')
    grid = unpack_grid(checked(binding['canonical_waveform']).read_bytes())
    generated = synthesize(grid)
    expected_time = generated['quantized_time']
    work = root/'work'
    core = read_complex_pairs(work/'CORE_OUTPUT.hex', 27).reshape((NFFT, SYMBOLS), order='F')
    actual_input = read_complex_pairs(work/'WRAP_FFT_INPUT.hex', 16).reshape((NFFT, SYMBOLS), order='F')
    actual_core = read_complex_pairs(work/'WRAP_FFT_OUTPUT.hex', 27).reshape((NFFT, SYMBOLS), order='F')
    shifted = read_complex_pairs(work/'SHIFT_OUTPUT.hex', 16).reshape((NFFT, SYMBOLS), order='F')
    output = read_complex_pairs(work/'GRID_OUTPUT.hex', 16).reshape((ACTIVE, SYMBOLS), order='F')
    target_core = np.fft.fft(expected_time, axis=0)
    core_math = error_metrics(core, target_core)
    wrapper_input = error_metrics(actual_input, expected_time)
    wrapper_core_math = error_metrics(actual_core, np.fft.fft(actual_input, axis=0))
    # Exact stage oracle uses the observed core result, not a fitted FFT model.
    sliced = signed_words(np.floor(actual_core.real/32).astype(np.int64), 16) + 1j*signed_words(np.floor(actual_core.imag/32).astype(np.int64), 16)
    expected_shift = np.fft.fftshift(sliced, axes=0)
    shift_exact = error_metrics(shifted, expected_shift)
    expected_export = expected_shift[FIRST_BIN:FIRST_BIN+ACTIVE].copy()
    re = expected_export.real.astype(np.int64) & ~1
    re[:2, 0] |= 1
    expected_export = re + 1j*expected_export.imag
    export_exact = error_metrics(output, expected_export)
    canonical = error_metrics(output/RX_SCALE, grid)
    checks = dict(core_math_evm_below_0_001=core_math['evm_rms']<.001,
        wrapper_fft_input_exact=wrapper_input['different']==0,
        wrapper_core_math_evm_below_0_001=wrapper_core_math['evm_rms']<.001,
        fftshift_and_fifo_exact=shift_exact['different']==0,
        cropped_marker_export_exact=export_exact['different']==0,
        canonical_grid_evm_below_0_01=canonical['evm_rms']<.01)
    raw = pack_pairs(output.real.flatten(order='F'), output.imag.flatten(order='F'))
    atomic_bytes(root/'observed/RX_GRID.bin', raw)
    result = dict(schema='HELIX_FFT_NUMERIC_QA_V1', status='PASS_NUMERICAL_CHECKS' if all(checks.values()) else 'NUMERICAL_MISMATCH',
        checks=checks, core_math=core_math, wrapper_input=wrapper_input, wrapper_core_math=wrapper_core_math,
        fftshift_exact=shift_exact, cropped_export_exact=export_exact, canonical_grid=canonical,
        observed_raw=descriptor(root/'observed/RX_GRID.bin'), input_binding=descriptor(root/'NUMERIC_INPUT_BINDING.json'),
        traces=[descriptor(work/n) for n in ['CORE_OUTPUT.hex','WRAP_FFT_INPUT.hex','WRAP_FFT_OUTPUT.hex','SHIFT_OUTPUT.hex','GRID_OUTPUT.hex','NUMERIC_COUNTS.json']],
        oracle_has_fitted_alignment_gain_or_phase=False, bit_exact_fixed_point_core_proven=False,
        numerical_thresholds='Declared before simulation: core relative RMS<0.001; canonical grid relative RMS<0.01; wrapper/FIFO stages exact.',
        original_tx_rtl_simulated=False, rf_acquisition=False, cb_tb_crc_evaluated=False,
        hardware_accessed=False, physical_transport_qualified=False, rf_operations=0)
    atomic_json(root/'FFT_NUMERIC_QA.json', result)
    return result
