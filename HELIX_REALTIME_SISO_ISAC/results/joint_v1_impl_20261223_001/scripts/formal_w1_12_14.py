"""Item C: the formal MATLAB rolling worker decodes receive ordinal 1 (w1) of every burst of the 12/14 A2 OTA
sessions a2_off_w64 / a2_walk_w64, compared row by row with joint_grid_feasibility_20261223_001/crc.tsv (w=1).

Read-only on the source sessions: each burst's pack is verified (Packed), w1 is copied once into
OUT/C_formal_w1/<scene>/replay_w1/<sha>.bin; the decoder works under OUT/C_formal_w1/<scene>/decoder.
The worker is the one the demo uses (demo_prep_002c FastDecoder -> RollingDecoderSession ->
helix_isac_stream_worker.m), unmodified (the demo's idle-deadline edit is not applied).
Source binding: a process-local tdm_grid.bind / bind_source returns the same DecodeSource for each decode
index (capture id <run>_B<n>_G1, raw = w1 pin); no expected TB is given to the decoder, the decoded TB SHA is
compared afterwards with frame101's TB (ONE_CHUNK_PACKAGE expected_tb). MATLAB start or license failure: BLOCKED.
Usage: formal_w1_12_14.py [OFF|WALK ...]
"""
import csv
import json
from pathlib import Path
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
R = OUT.parent
sys.path.insert(0, str(R / 'demo_prep_005'))
from base import v23  # noqa: E402
from controller import load, descriptor, atomic_json  # noqa: E402
from exchange import SessionTiming  # noqa: E402
from packed import Packed, cached_window  # noqa: E402
from helix_isac.communication.decoder_core import DecodeSource  # noqa: E402
from helix_isac.capture.contracts import P3_SESSION  # noqa: E402

SCENES = dict(OFF=R / 'P3PDUA_A2_20261214_OTA01_a2_off_w64', WALK=R / 'P3PDUA_A2_20261214_OTA01_a2_walk_w64')
CRC = R / 'joint_grid_feasibility_20261223_001/crc.tsv'
PKG = load(R.parents[1] / 'results/isac_p3_frame101_20261112_010/ONE_CHUNK_PACKAGE.json')
TB101 = PKG['expected_tb']['sha256']


def reference():
    with CRC.open() as s:
        return {(r['scene'], int(r['burst'])): r for r in csv.DictReader(s, delimiter='\t') if r['w'] == '1'}


def main(scenes):
    ref = reference()
    rows_out = []
    status = {}
    for scene in scenes:
        root = SCENES[scene]
        cfg = root / 'TDM_CONFIG.json'
        settings = load(cfg)
        dest = OUT / 'C_formal_w1' / scene
        dest.mkdir(parents=True, exist_ok=False)
        cache = dest / 'replay_w1'
        bursts = sorted(int(p.name[6:]) for p in (root / 'p3_run').glob('Burst_*') if (p / 'BURST.json').is_file())
        sources, pins = [], []
        for n in bursts:
            folder = root / 'p3_run' / f'Burst_{n}'
            b = load(folder / 'BURST.json')
            if b['role'] != 'SENSE' or b['run_id'] != settings['run_id']:
                raise ValueError(f'{scene} B{n} identity')
            pack = Packed(folder)
            if len(pack.rows) < 2:
                rows_out.append(dict(scene=scene, burst=n, w1_present=False))
                continue
            raw = cached_window(pack, 1, cache)
            sources.append((n, DecodeSource(f"{settings['run_id']}_B{n}_G1", P3_SESSION, raw, None, None, None, 0)))
            pins.append(dict(tdm_decode_index=len(pins), upstream_grid_receipt=descriptor(folder / 'Grid.index.json'),
                             grid_ordinal=1))
        atomic_json(dest / 'SOURCES.json', dict(scene=scene, session=str(root), config=descriptor(cfg),
                    sources=[dict(burst=n, capture_id=s.capture_id, raw=s.raw) for n, s in sources]))
        by_index = {i: (s, pins[i]) for i, (_, s) in enumerate(sources)}
        from helix_isac.capture.p3 import tdm_grid
        original = tdm_grid.bind

        def bind(config, index):
            if Path(config) != cfg:
                return original(config, index)
            return by_index[index]
        tdm_grid.bind = bind

        class W1Decoder(v23.FastDecoder):
            def bind_source(self, index, source):
                expected, proof = by_index[index]
                if source != expected:
                    raise ValueError('saved RX identity differs')
                return proof
        began = time.monotonic()
        try:
            with SessionTiming(dest) as timer:
                dec = W1Decoder(cfg, dest / 'decoder', timer)
                try:
                    dec.start()
                    for i, (n, source) in enumerate(sources):
                        with timer.batch('decoder'):
                            dec.publish(source)
                            obs = dec.collect()
                        r = ref.get((scene, n))
                        formal = bool(obs.crc_pass)
                        rows_out.append(dict(scene=scene, burst=n, w1_present=True, raw_sha256=source.raw['sha256'],
                                             formal_crc=formal, formal_tb_sha256=obs.tb_sha256,
                                             formal_tb_is_frame101=obs.tb_sha256 == TB101 if formal else None,
                                             ref_raw_sha256=r and r['raw_sha256'], ref_crc=r and r['crc_pass'] == '1',
                                             same_raw=bool(r) and r['raw_sha256'] == source.raw['sha256'],
                                             agree=bool(r) and (r['crc_pass'] == '1') == formal))
                    dec.finish()
                finally:
                    dec.close()
            status[scene] = dict(status='COMPLETE', seconds=time.monotonic() - began, decoded=len(sources))
        except Exception as exc:
            text = f'{type(exc).__name__}: {exc}'
            blocked = any(k in (text + traceback.format_exc()).lower() for k in ('license', 'licence', 'matlab exited'))
            status[scene] = dict(status='BLOCKED' if blocked else 'FAULT', error=text, traceback=traceback.format_exc(),
                                 decoded=sum(1 for r in rows_out if r['scene'] == scene and 'formal_crc' in r))
        finally:
            tdm_grid.bind = original
    keys = ['scene', 'burst', 'w1_present', 'raw_sha256', 'ref_raw_sha256', 'same_raw', 'formal_crc', 'ref_crc', 'agree',
            'formal_tb_is_frame101', 'formal_tb_sha256']
    with (OUT / 'C_formal_w1' / 'w1_compare.tsv').open('x') as s:
        w = csv.DictWriter(s, keys, delimiter='\t', extrasaction='ignore')
        w.writeheader()
        for r in rows_out:
            w.writerow(r)
    summary = {}
    for scene in scenes:
        rs = [r for r in rows_out if r['scene'] == scene and 'formal_crc' in r]
        summary[scene] = dict(status[scene], bursts=len([r for r in rows_out if r['scene'] == scene]),
                              decoded=len(rs), same_raw=sum(r['same_raw'] for r in rs),
                              formal_pass=sum(r['formal_crc'] for r in rs), ref_pass=sum(bool(r['ref_crc']) for r in rs),
                              agree=sum(r['agree'] for r in rs),
                              formal_pass_not_frame101=sum(1 for r in rs if r['formal_crc'] and not r['formal_tb_is_frame101']),
                              disagree=[dict(burst=r['burst'], formal=r['formal_crc'], reference=r['ref_crc'])
                                        for r in rs if not r['agree']])
        summary[scene].pop('traceback', None) if summary[scene]['status'] == 'COMPLETE' else None
    atomic_json(OUT / 'C_formal_w1' / 'SUMMARY.json', dict(reference=descriptor(CRC), frame101_tb=TB101, scenes=summary))
    print(json.dumps({k: {x: v[x] for x in ('status', 'decoded', 'formal_pass', 'ref_pass', 'agree')} for k, v in summary.items()}))


if __name__ == '__main__':
    main(sys.argv[1:] or ['OFF', 'WALK'])
