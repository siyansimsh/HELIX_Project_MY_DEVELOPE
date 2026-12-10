"""Qualify one cold boot with the standard interactive P3 S4, or score saved S4 evidence."""
import argparse
import csv
import getpass
import json
from pathlib import Path
import re
import socket
import subprocess
import sys
import time

import numpy as np

PROJECT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(PROJECT / 'src'), str(PROJECT.parent)]
from helix_isac.sensing.p3p_replay import grid, historical_tx, pilots, transmit_pilots, TX_101
from helix_isac.storage import checked, descriptor, load, sha256

RESULTS = PROJECT / 'results'
RUNBOOK = Path(__file__).resolve().parent
PROFILES = {'P3PDU': 'p3pdu_host_001', 'P3PDUA': 'p3pduA_agc_fix_001/host', 'P3PDUA_A2': 'a2_host_001/host'}
N = 16
LIMITS = dict(min_median_pilot_snr_db=23, max_evm_pct=10, max_abs_phase_deg=20)
REGISTERS = {
    'SSB_delay': 0xB0009000, 'SSB_mode_length': 0xB0009004, 'AGC_enable_vref': 0xB0016000,
    'DONE32': 0xB000C014, 'P3_STATUS': 0xB000C00C, 'RX_nonempty': 0xB0009010, 'RX_lost': 0xB0009024,
    'DAC0_IPSM': 0xB00C400C, 'ADC2_IPSM': 0xB00DC00C,
    'DAC0_tile_status': 0xB00C4228, 'ADC2_tile_status': 0xB00DC228,
    'DAC0_fifo_disable': 0xB00C4230, 'ADC2_fifo_disable': 0xB00DC230,
    'DAC0_fabric_ISR': 0xB00C6014, 'ADC20_fabric_ISR': 0xB00DE010,
    'ADC2_converter0_ISR': 0xB00DC208, 'ADC2_converter1_ISR': 0xB00DC210,
    'ADC2_DSA0': 0xB00DC244, 'ADC2_DSA1': 0xB00DC248,
}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def save(path, result):
    with path.open('x') as file:
        json.dump(result, file, indent=2, allow_nan=False)
        file.write('\n')


def snapshot(path):
    with path.open('x') as f, socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.settimeout(2)
        sock.bind(('192.168.5.1', 10000))
        sock.connect(('192.168.5.128', 10000))
        writer = csv.writer(f, delimiter='\t')
        writer.writerow(['pass', 'unix_ns', 'name', 'address', 'raw_hex'])
        for scan in (1, 2):
            values = {}
            for name, addr in REGISTERS.items():
                sock.send(f'readReg 0x{addr:08X}  \n\0'.encode())
                reply = sock.recv(65535)
                require(len(reply) == 4, f'{name}: expected one response word')
                values[name] = int.from_bytes(reply, 'little')
                writer.writerow([scan, time.time_ns(), name, hex(addr), f'0x{values[name]:08X}'])
                f.flush()
            for suffix in ('IPSM', 'tile_status'):
                for tile in ('DAC0', 'ADC2'):
                    require(values[f'{tile}_{suffix}'] & 15 == 15, f'{tile}_{suffix}')
            for name in ('DAC0_fifo_disable', 'ADC2_fifo_disable'):
                require(values[name] & 1 == 0, name)
            for name in ('DAC0_fabric_ISR', 'ADC20_fabric_ISR'):
                require(values[name] & 3 == 0, name)
            for name in ('ADC2_converter0_ISR', 'ADC2_converter1_ISR'):
                require(values[name] & 12 == 0, name)
            for name in ('ADC2_DSA0', 'ADC2_DSA1'):
                require(values[name] & 31 == 27, name)
            require(values['P3_STATUS'] == 0xD3000000 and
                    all(values[n] == 0 for n in ('DONE32', 'RX_lost', 'RX_nonempty')), 'expected fresh boot')


def measure(path, x, k):
    y = grid(path, 1024)
    h = y[k, 2] / x[k, 2]
    # Leave out each pilot, interpolate its neighbors and account for estimator noise.
    w = (k[1:-1] - k[:-2]) / (k[2:] - k[:-2])
    interp = np.r_[h[1], (1-w)*h[:-2] + w*h[2:], h[-2]]
    noise = np.mean(abs(h-interp)**2 / np.r_[2, 1+(1-w)**2+w**2, 2])
    ratio = np.mean(abs(h)**2)/noise - 1 if noise > 0 else np.nan
    snr = float(10*np.log10(ratio)) if np.isfinite(ratio) and ratio > 0 else None
    # Same deskew, interpolation and 65-point Hann smoothing as the full-grid EVM reference.
    delay = round(-2048*np.angle(np.sum(h[1::2]*h[::2].conj())) / (2*np.pi))
    ramp = np.exp(-2j*np.pi*np.arange(len(x))*delay/2048)
    interp = np.interp(np.arange(len(x)), k, h/ramp[k])
    window = np.hanning(65)
    ce = ramp * np.convolve(np.pad(interp, 32, mode='edge'), window/window.sum(), 'valid')
    evm = None
    if np.all(abs(ce) > 0):
        evm = float(100*np.linalg.norm(y/ce[:, None] - x)/np.linalg.norm(x))
    sparse = np.zeros(len(x), complex)
    sparse[k] = h*np.hanning(len(x))[k]
    return dict(pilot_snr_db=snr, evm_pct=evm), np.fft.ifft(sparse)


def observed_windows(path, lost):
    """Use only control calls after triggerTX. Match read replies by the observer's send ID."""
    pops = 0
    triggered = False
    head_id = None
    head = None
    with path.open() as f:
        for row in csv.DictReader(f):
            if row['destination_port'] != '10000':
                continue
            payload = bytes.fromhex(row['prefix_hex'])
            if row['kind'] == '1' and row['requested'] == row['returned']:
                command = payload.rstrip(b' \n\0')
                if command == b'triggerTX 97440':
                    triggered = True
                if not triggered:
                    continue
                if command == b'writeReg 0xB0009020 1':
                    pops += 1
                    head = head_id = None
                elif command == b'readReg 0xB0009010':
                    head_id = row['send_call_id']
                    head = None
            elif (row['kind'] == '2' and row['related_control_send_id'] == head_id and
                    row['returned'] == '4' and len(payload) == 4):
                head = int.from_bytes(payload, 'little') & 1
    minimum = pops + int(head == 1)
    return dict(pop_commands=pops, last_fifo_nonempty=head, minimum=minimum,
                exact_at_read=minimum if triggered and head == 0 and lost == 0 else None)


def score(stage):
    run = stage / 'p3_run'
    receipt_path = run / 'P3_SESSION_RECEIPT.json'
    r = load(receipt_path)
    config = stage / 'P3_SESSION_CONFIG.json'
    c = load(config)
    claim = load(run / 'AUTHORIZATION_CLAIM.json')
    auth = load(checked(c['authorization']))
    k1 = load(checked(auth['card_readback']))
    require(r['config_sha256'] == claim['config_sha256'] == sha256(config) and
            claim['authorization_sha256'] == c['authorization']['sha256'] and
            r['run_id'] == c['run_id'] == auth['run_id'] == claim['run_id'] and
            auth['session_id'] == claim['session_id'], 'config/authorization/claim identity')
    require(auth['rf_authorized'] is True and auth['rf_environment'] == 'CONDUCTED' and
            auth['total_attenuation_db'] == 10 and auth['antenna_or_amplifier_connected'] is False and
            c['mode'] == r['mode'] == 'PHYSICAL_CONDUCTED' and c['burst_drain'] is True and
            int(r['replay_copies']) == c['replay_copies'] == c['max_grids'] ==
            auth['replay_copies'] == auth['max_grids'] == N and auth.get('rd_bursts', 0) == 0,
            'not a conducted single S4 N=16')
    require(k1['status'] == 'PASS' and k1['method'] == 'O_DIRECT' and k1['verified_files'] == 12 and
            k1['action'] == 'put' and k1['uuid'] == '15FA-1B2F' and
            load(RUNBOOK/'images.json')[k1['image']]['sha256'] == k1['boot_sha256'] ==
            r['boot_sha256_pinned'] == auth['boot_sha256'], 'K1 / session BOOT mismatch')
    tx = historical_tx()
    require(len(c['input']['waveforms']) == 1 and sha256(checked(c['input']['waveforms'][0])) == TX_101,
            'frame101 waveform identity')
    k, mat = pilots()
    transmit_pilots(tx, k, mat)
    x = grid(tx, 16384)
    rows, taps, reasons = [], {}, []
    paired = 0
    previous = None
    rawdir = run / 'engine/raw'
    files = sorted(rawdir.glob('Packet_*.bin'), key=lambda f: int(f.stem.split('_')[-1]))
    for file in files:
        i = int(file.stem.split('_')[-1])
        require(file.stat().st_size == 97440, f'w{i} invalid raw length')
        metrics, taps[i] = measure(file, x, k)
        row = dict(w=i, raw_sha256=sha256(file), stamp=None, tap_phase_vs_w1_deg=None, **metrics)
        descriptor_file = run / f'Grid_{i}.json'
        if descriptor_file.exists():
            g = load(descriptor_file)
            require(int(g['ordinal']) == i and g['tx_waveform']['sha256'] == TX_101 and
                    int(g['raw']['size_bytes']) == 97440 and row['raw_sha256'] == g['raw']['sha256'] and
                    g['capture']['complete'] == 'true', f'w{i} grid descriptor mismatch')
            stamp = {key: int(g['stamp'][key]) for key in ('tick', 'lost', 'seq', 'tick_hz')}
            row['stamp'] = stamp
            if stamp['lost'] or stamp['tick_hz'] != 245760000 or previous and (
                    (stamp['seq']-previous['seq']) % 2**32 != 1 or
                    (stamp['tick']-previous['tick']) % 2**64 != 123776):
                reasons.append(f'stamp w{i}')
            previous = stamp
            paired += 1
        rows.append(row)
    tap_bin = None
    if 1 in taps:
        tap_bin = int(np.argmax(np.median([abs(v)**2 for i, v in taps.items() if i > 0], axis=0)))
        ref = taps[1][tap_bin]
        for row in rows:
            val = taps[row['w']][tap_bin]
            if abs(ref) and abs(val):
                row['tap_phase_vs_w1_deg'] = float(np.angle(val*ref.conj(), deg=True))
    stats = r['stats']
    openings = observed_windows(run/'LOW_TIME_OBSERVER.csv', int(stats.get('lost_after', -1)))
    counts = {k: int(r[k]) for k in ('completed_grids','drain_sent','drain_received','drain_raw_grids')}
    if (r['status'] != 'COMPLETE' or r['first_error'] or r['cleanup_error'] or
            r['rx_enabled_after'] != 'false' or r['drain_status_valid'] != 'true' or
            r['drain_timeout'] != 'false' or int(r['drain_status']) != 0xD4D00010 or
            any(v != N for v in counts.values()) or paired != N or openings['exact_at_read'] != N or
            len(list(run.glob('Grid_*.json'))) != N or [row['w'] for row in rows] != list(range(N)) or
            int(stats.get('lost_after', -1)) != 0 or int(stats.get('lost_before', -1)) != 0 or
            ('stamp_pops' in stats and int(stats['stamp_pops']) != N) or
            int(stats.get('stale_stamps_drained', -1)) != 0 or
            (int(stats.get('done32_after', -1))-int(stats.get('done32_before', -1))) % 2**32 != N):
        reasons.append('S4 transport')
    steady = [row for row in rows if 1 <= row['w'] < N]
    snrs = [row['pilot_snr_db'] for row in steady if row['pilot_snr_db'] is not None]
    median = float(np.median(snrs)) if snrs else None
    evm_bad = [r['w'] for r in steady if r['evm_pct'] is None or r['evm_pct'] > LIMITS['max_evm_pct']]
    phase_bad = [r['w'] for r in steady if r['tap_phase_vs_w1_deg'] is None or
                 abs(r['tap_phase_vs_w1_deg']) > LIMITS['max_abs_phase_deg']]
    if len(snrs) != 15 or median < LIMITS['min_median_pilot_snr_db']:
        reasons.append('steady pilot SNR or coverage')
    if evm_bad:
        reasons.append('EVM')
    if phase_bad:
        reasons.append('tap phase')
    return dict(verdict='FAIL' if reasons else 'PASS', reasons=reasons, session=claim['session_id'],
                image=k1['image'], boot_sha256=k1['boot_sha256'], run_id=r['run_id'],
                receipt=descriptor(receipt_path), openings=openings, session_status=r['status'], error=r['first_error'],
                drain_status=r['drain_status'], counts=counts, raw_count=len(files), paired=paired,
                limits=LIMITS, steady_snr_median_db=median, snr_denominator=len(snrs), tap_bin=tap_bin,
                evm_bad=evm_bad, phase_bad=phase_bad, windows=rows)


def live(args):
    boot = args.boot_dir.resolve(strict=True)
    require(boot.is_relative_to(RESULTS) and re.fullmatch(r'[A-Za-z0-9_-]{1,48}', args.session_id),
            'boot directory or session ID')
    require(sys.stdin.isatty(), 'interactive terminal required for original RF authorization')
    k1_path = boot/'put_K1.json'
    image = load(k1_path)['image']
    require(image in PROFILES and image in load(RUNBOOK/'images.json'), 'image not released for S4')
    build = RESULTS / PROFILES[image]
    build_receipt = load(build/'BUILD_RECEIPT.json')
    binary = checked(build_receipt['binary'])
    require(binary == (build/'p3_continuous_session').resolve() and build_receipt['status'] == 'PASS'
            and build_receipt.get('drain_abi') == 1, 'S4 host binary')
    if image == 'P3PDU':
        require(sha256(binary) == '30a645a9c353723de8b9180fbc878b6a44c6baafd4d855abd57a4089cedce68c',
                'P3PDU host SHA')
    else:
        host_check = load(build.parent/'host_tests/HOST.json')
        require(host_check['status'] == 'PASS' and checked(host_check['build']) == (build/'BUILD_RECEIPT.json').resolve(),
                'P3PDUA host qualification pending or mismatched')
    wave = historical_tx()
    require(sha256(wave) == TX_101, 'TX waveform SHA')
    out = boot/'BOOT_GATE'
    out.mkdir()
    receipt = dict(session=args.session_id, image=image, host=descriptor(binary), verdict='PROCEDURE_STOP')
    entry = [sys.executable, str(PROJECT/'scripts/p3-session')]
    rid = f'{args.session_id}_BOOT_GATE_S4'
    auth = out/'S4_AUTH.json'
    try:
        subprocess.run(entry + ['authorize','--run-id',rid,'--session-id',args.session_id,'--operator',getpass.getuser(),
                       '--card-readback',str(k1_path),'--output',str(auth),'--max-seconds','60',
                       '--max-grids','16','--replay-copies','16'] + (['--day-recorders',str(args.day_recorders)] if args.day_recorders else []), check=True)
        snapshot(out/'cold_csr.tsv')
        ret = subprocess.run(entry + ['run','--run-id',rid,'--authorization',str(auth),'--run-dir',str(out/'S4'),
                             '--build',str(build),'--waveform',str(wave),'--grids','16','--max-seconds','60',
                             '--replay-copies','16'])
        measured = score(out/'S4')
        require(measured['session'] == args.session_id and measured['image'] == image, 'unexpected session')
        receipt.update(measured, host_returncode=ret.returncode)
        if (ret.returncode and receipt['verdict'] == 'PASS') or 'STOP_REQUEST' in measured['error']:
            receipt.update(verdict='PROCEDURE_STOP', error='host exited unsuccessfully')
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError, KeyboardInterrupt) as exc:
        receipt.update(verdict='PROCEDURE_STOP', error=f'{type(exc).__name__}: {exc}')
    save(out/'BOOT_GATE.json', receipt)
    return receipt


def main():
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest='command', required=True)
    live_parser = commands.add_parser('run')
    live_parser.add_argument('--boot-dir', type=Path, required=True)
    live_parser.add_argument('--session-id', required=True)
    live_parser.add_argument('--day-recorders',type=Path)
    offline = commands.add_parser('score')
    offline.add_argument('stage', type=Path)
    offline.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    if args.command == 'run':
        r = live(args)
    else:
        r = score(args.stage.resolve())
        save(args.output, r)
    print(r['verdict'], r.get('reasons', r.get('error', '')), flush=True)
    return {'PASS': 0, 'FAIL': 1, 'PROCEDURE_STOP': 2}[r['verdict']]


if __name__ == '__main__':
    sys.exit(main())
