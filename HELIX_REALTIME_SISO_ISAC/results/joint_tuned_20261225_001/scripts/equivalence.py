"""Old vs tuned on the saved 12/24 joint sessions (real RF, read only): RD arrays and decoder input.

Old = what demo_prep_005 produced live on 12/24 (maps/JOINT_NNNN/original_dB.npy + POLARITY.json, decoder/w1_cache),
with the default 20-thread OpenBLAS. Tuned = demo_prep_007's path: OPENBLAS_NUM_THREADS=1 (set here before numpy,
as demo_prep_007/demo.py does) and compute() on a worker thread, called exactly as JointProducts7.rd_product calls it;
decoder input = joint7.bind_joint7 for every decode_inputs entry (w1; no grid_ordinal in 12/24 sessions), cached
into a scratch folder. Nothing is written in the sessions. MATLAB is not run: the decoder's archive re-check would
write into the session's own w1_cache.

Usage: equivalence.py OUT_JSON SCRATCH SESSION_ROOT [SESSION_ROOT ...]   (OUT_JSON written with mode 'x')
"""
import os
os.environ['OPENBLAS_NUM_THREADS'] = '1'
from concurrent.futures import ThreadPoolExecutor  # noqa: E402
import dataclasses  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
from pathlib import Path  # noqa: E402
import sys  # noqa: E402

import numpy as np  # noqa: E402

R = Path(__file__).resolve().parents[2]
sys.path.insert(1, str(R / 'demo_prep_007'))
sys.path.insert(2, str(R / 'demo_prep_005'))
import base  # noqa: E402,F401  (sets the demo_prep_005 import paths)
import joint as j5  # noqa: E402
import joint7  # noqa: E402
from packed import Packed  # noqa: E402

AFTER_COMPUTE = {'burst_receipt', 'joint_reference'}   # added by rd_product after compute()


def flat(d, prefix=''):
    out = {}
    if isinstance(d, dict):
        for k, v in d.items():
            out.update(flat(v, f'{prefix}.{k}' if prefix else k))
    elif isinstance(d, list):
        for i, v in enumerate(d):
            out.update(flat(v, f'{prefix}[{i}]'))
    else:
        out[prefix] = d
    return out


def meta_diff(live, new):
    a = {k: v for k, v in flat({k: v for k, v in live.items() if k not in AFTER_COMPUTE}).items()
         if not k.startswith(('original.array', 'corrected.array'))}
    b = {k: v for k, v in flat(json.loads(json.dumps(new, default=float))).items()}
    diffs = {}
    for k in sorted(set(a) | set(b)):
        x, y = a.get(k), b.get(k)
        if x == y:
            continue
        if isinstance(x, (int, float)) and isinstance(y, (int, float)) and x != 0:
            diffs[k] = abs(x - y) / abs(x)
        else:
            diffs[k] = 'DIFFERENT'
    return diffs


def session(root, scratch, pool):
    settings = json.loads((root / 'TDM_CONFIG.json').read_text())
    rd = dict(bursts=0, arrays_identical=0, arrays_different=[], meta_identical=0, meta_keys={}, skipped=0)
    for out in sorted((root / 'maps').glob('JOINT_*')):
        idx = int(out.name.split('_')[1])
        folder = root / 'p3_run' / f'Burst_{idx}'
        b = json.loads((folder / 'BURST.json').read_text())
        live_meta = json.loads((out / 'POLARITY.json').read_text())
        live = np.load(out / 'original_dB.npy', allow_pickle=False) if (out / 'original_dB.npy').is_file() else None
        original, corrected, meta = pool.submit(
            j5.compute, folder, int(b['replay_copies']), settings['polarity_enabled'], conducted=True,
            packed=Packed(folder), measure_signs=False).result()  # demo.py: products.measure_signs=False
        rd['bursts'] += 1
        same = corrected is None and ((original is None and live is None) or (
            original is not None and live is not None and original.dtype == live.dtype
            and original.shape == live.shape and original.tobytes() == live.tobytes()))
        rd['no_map'] = rd.get('no_map', 0) + int(live is None and original is None)
        rd['arrays_identical' if same else 'arrays_different'] += 1 if same else [idx]
        d = meta_diff(live_meta, meta)
        if not d:
            rd['meta_identical'] += 1
        for k, v in d.items():
            key = k.split('[')[0] + ('[]' + k.split(']', 1)[1] if '[' in k else '')
            e = rd['meta_keys'].setdefault(key, dict(bursts=0, max_rel=0.0))
            e['bursts'] += 1
            e['max_rel'] = v if v == 'DIFFERENT' or e['max_rel'] == 'DIFFERENT' else max(e['max_rel'], v)
    dec = dict(entries=0, identical_to_bind_joint=0, identical_to_live_cache=0, live_cache_missing=0, different=[])
    config = root / 'TDM_CONFIG.json'
    cache5, cache7 = scratch / root.name / 'old', scratch / root.name / 'tuned'
    cache5.mkdir(parents=True), cache7.mkdir(parents=True)
    for entry in sorted((root / 'decode_inputs').glob('*.json')):
        index = int(entry.stem)
        s5, _ = j5.bind_joint(config, index, cache5)
        s7, _ = joint7.bind_joint7(config, index, cache7)
        dec['entries'] += 1
        # raw is a descriptor of the cached window; the two caches differ only in folder.
        strip = lambda s: (dataclasses.replace(s, raw=dict(s.raw, path=None)), s.raw)
        (a5, raw5), (a7, raw7) = strip(s5), strip(s7)
        same = a5 == a7 and hashlib.sha256(Path(raw7['path']).read_bytes()).hexdigest() == raw7['sha256'] == raw5['sha256']
        if same:
            dec['identical_to_bind_joint'] += 1
        else:
            dec['different'].append(index)
        live = root / 'decoder/w1_cache' / (raw7['sha256'] + '.bin')
        if live.is_file():
            dec['identical_to_live_cache'] += int(hashlib.sha256(live.read_bytes()).hexdigest() == raw7['sha256'])
        else:
            dec['live_cache_missing'] += 1
    return dict(session=str(root), rd=rd, decoder_input=dec)


def main(argv):
    out, scratch, roots = Path(argv[0]), Path(argv[1]), [Path(p) for p in argv[2:]]
    with ThreadPoolExecutor(max_workers=1) as pool:
        rows = [session(r.resolve(strict=True), scratch, pool) for r in roots]
    record = dict(schema='JOINT_TUNED_EQUIVALENCE_V1', openblas_num_threads=os.environ['OPENBLAS_NUM_THREADS'],
                  compute='joint.compute on a worker thread, arguments as JointProducts7.rd_product',
                  decoder='joint7.bind_joint7 vs joint.bind_joint (and the live decoder/w1_cache when kept)',
                  matlab_run=False, sessions=rows)
    with out.open('x') as f:
        json.dump(record, f, indent=1)
    for r in rows:
        print(Path(r['session']).name[-30:], json.dumps(r['rd'])[:400], json.dumps(r['decoder_input']))


if __name__ == '__main__':
    main(sys.argv[1:])
