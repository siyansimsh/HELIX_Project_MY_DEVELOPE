"""Rebuild the P3 TX grids from Git inputs and verify the archived PAPR results."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))
from tools.helix_isac_demo.framing import pack_frame_tbs
from tools.helix_isac_demo.offline_smoke import fixture_jpeg

SESSION = REPO / 'HELIX_REALTIME_SISO_ISAC/results/tdm23_20261207_230824'
FRAME101_NS = 1794427844181460189
FRAME101_TB = '2bcfa391537bee1b2f134e82f058b9224ed7e27ce92463dc543f570f9bd2c3a3'
FRAME101_JPEG = 'c440320f9b610aa20030bb48ca14a9e4590556e34130b940f7268b5f33f3f1e8'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_json(path):
    return json.loads(path.read_bytes())


def verify(actual, expected, label):
    if actual != expected:
        raise ValueError(f'{label} mismatch: {actual} != {expected}')


def build_inputs(work):
    zero = bytes(2688)
    (work / '00.tb').write_bytes(zero)
    jpeg = fixture_jpeg()
    verify(sha(jpeg), FRAME101_JPEG, 'frame101 JPEG')
    tb, = pack_frame_tbs(101, FRAME101_NS, jpeg)
    verify(sha(tb), FRAME101_TB, 'frame101 TB')
    (work / '01.tb').write_bytes(tb)
    frame101_wave = read_json(SESSION / 'TDM_CONFIG.json')['waveform']['sha256']
    rows = [dict(case='zero', tb_sha256=sha(zero)),
            dict(case='frame101', frame_id=101, jpeg_sha256=sha(jpeg),
                 tb_sha256=sha(tb), grid_sha256=frame101_wave)]
    # Same RGB resize, circular shift and JPEG quality as demo_prep_002/exercise.py.
    with Image.open(io.BytesIO(jpeg)) as source:
        base = source.convert('RGB').resize((144, 80))
    for i in range(30):
        job = read_json(SESSION / 'encoder' / f'ENCODE_JOB_{i:03}.json')['job']
        frame_path = SESSION / 'ingress/camera/tdm-file-producer' / f'{i+1:016}' / 'FRAME.json'
        verify(sha(frame_path.read_bytes()), job['frame']['receipt']['sha256'], frame_path)
        frame = read_json(frame_path)
        verify((job['ordinal'], frame['frame_id'], job['frame']['frame_id']), (i, i+1, i+1), frame_path)
        buf = io.BytesIO()
        ImageChops.offset(base, 3*i, i).save(buf, 'JPEG', quality=40)
        image = buf.getvalue()
        verify(sha(image), frame['jpeg_sha256'], frame_path)
        block, = pack_frame_tbs(frame['frame_id'], frame['camera_unix_ns'], image)
        verify(sha(block), frame['transport_blocks'][0]['sha256'], frame_path)
        (work / f'{i+2:02}.tb').write_bytes(block)
        wave, = job['waveforms']
        rows.append(dict(case='jpeg', frame_id=i+1, jpeg_sha256=sha(image),
                         tb_sha256=sha(block), grid_sha256=wave['sha256']))
    return rows


def measure(content):
    verify(len(content), 97440, 'TX grid bytes')
    words = np.frombuffer(content, dtype='<i2').reshape(-1, 4)
    grid = (words[:, :2] + 1j * words[:, 2:]).reshape(14, 1740)
    papr = {}
    for factor in (1, 4):
        nfft = 2048 * factor
        bins = np.zeros((14, nfft), dtype=complex)
        bins[:, nfft//2-870:nfft//2+870] = grid
        time = np.fft.ifft(np.fft.ifftshift(bins, axes=1), axis=1)
        power = np.abs(time)**2
        papr[f'x{factor}'] = round(float(10 * np.log10(power.max() / power.mean())), 8)
    return papr


def reproduce(work):
    rows = build_inputs(work)
    prefs = work / 'prefs'
    prefs.mkdir()
    env = dict(os.environ, MATLAB_PREFDIR=str(prefs), TMPDIR=str(work),
               HELIX_PAPR_SCRIPT=str(HERE))
    subprocess.run(['matlab', '-sd', str(work), '-batch',
                    "addpath(getenv('HELIX_PAPR_SCRIPT')); prepare_grids"], cwd=work, env=env, check=True)
    for i, row in enumerate(rows):
        data = (work / 'grids' / f'Waveform_{i}.bin').read_bytes()
        if 'grid_sha256' in row:
            verify(sha(data), row['grid_sha256'], f'TX grid {i}')
        row.update(grid_sha256=sha(data), papr_db=measure(data))
    control = (work / 'grids/zero_unscrambled.bin').read_bytes()
    samples = [row['papr_db'] for row in rows if row['case'] == 'jpeg']
    summary = {}
    for key in ('x1', 'x4'):
        values = [s[key] for s in samples]
        summary[key] = dict(min=min(values), median=round(float(np.median(values)), 8), max=max(values))
    rows.append(dict(case='zero_without_scrambling', tb_sha256=rows[0]['tb_sha256'],
                     grid_sha256=sha(control), papr_db=measure(control)))
    return dict(session=SESSION.name, scrambling=read_json(work/'scrambling.json'),
                symbols=14, active_subcarriers=1740, nfft=2048, oversampling=[1, 4],
                cyclic_prefix_included=False, jpeg_count=len(samples), jpeg_summary_db=summary, cases=rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, help='write a new result instead of verifying NUMBERS.json')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='helix_papr_') as temp:
        result = reproduce(Path(temp))
    if args.output:
        with args.output.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(result, indent=2) + '\n')
    else:
        verify(result, read_json(HERE/'NUMBERS.json'), 'PAPR reproduction')
        print('PASS: 31 historical grid hashes, 2 zero-TB cases and all PAPR values')
