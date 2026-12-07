"""Read and authenticate the four specified archived runs. No hardware interfaces."""
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent
SUB = RESULTS.parent
sys.path[:0] = [str(SUB / 'src'), str(SUB.parent)]
from helix_isac.capture.p3.packed_grid import Packed
from helix_isac.sensing import p3p_replay as rd

CLOCK = 245760000
STEP = 123776
SIZE = 97440
BOOT_SHA = 'af817d3bc61ef75b37d3619ee2a5a03fe25e57a03d37dee6b33bc57b272ef4cb'
BOOT1 = RESULTS / 'p3_lab_20261207_P3PDUA_boot1'
TDM = ('tdm23_20261207_230634', 'tdm23_20261207_230824')


def read(path):
    return json.loads(path.read_bytes())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(path):
    return sha(path.read_bytes())


def checked(pin):
    path = Path(pin['path'])
    if path.stat().st_size != int(pin['size_bytes']) or digest(path) != pin['sha256']:
        raise ValueError(f'input SHA/length mismatch: {path}')
    return path


def rel(path):
    return str(path.relative_to(SUB))


@dataclass
class Burst:
    session: str
    boot: str
    run_id: str
    number: int
    role: str
    tx: Path
    receipt: Path
    rows: list
    samples: list
    manifest: list
    saved_map: Path | None

    @property
    def key(self):
        return (self.session, self.number)


def manifest_rows(label, boot, run, number, role, folder, tx, rows, samples, receipt, packed):
    refs = []
    internal_ticks = []
    seqs = []
    for i, (row, sample) in enumerate(zip(rows, samples, strict=True)):
        stamp = row['stamp']
        assert row['capture']['complete'] == 'true' and row['pairing'].startswith('ORDERED_CANDIDATE')
        assert int(row['ordinal']) == i and int(stamp['lost']) == 0 and int(stamp['tick_hz']) == CLOCK
        assert row['tx_waveform']['sha256'] == tx['sha256'] and Path(row['tx_waveform']['path']) == Path(tx['path'])
        assert len(sample) == int(row['raw']['size_bytes']) == SIZE and sha(sample) == row['raw']['sha256']
        tick, seq = int(stamp['tick']), int(stamp['seq'])
        internal_ticks.append(tick)
        seqs.append(seq)
        loc = folder / 'raw/iq.bin' if packed else Path(row['raw']['path'])
        ref = folder / 'Grid.index.json' if packed else folder / f'Grid_{i}.json'
        refs.append(dict(session=label, boot=boot, run_id=run, burst=number, role=role, w=i,
                         seq=seq, tick=tick, lost=0, pairing=row['pairing'], tx_path=rel(Path(tx['path'])),
                         tx_sha=tx['sha256'], raw_path=rel(loc), offset=i*SIZE if packed else 0,
                         length=SIZE, raw_sha=row['raw']['sha256'], index_path=rel(ref), index_sha=digest(ref),
                         receipt_path=rel(receipt), receipt_sha=digest(receipt)))
    assert np.all(np.diff(internal_ticks) == STEP) and np.all(np.diff(seqs) == 1)
    return refs


def tdm_bursts(path):
    config = path / 'TDM_CONFIG.json'
    cfg = read(config)
    term = read(path / 'TDM_RECEIPT.json')
    assert checked(term['config']) == config and term['status'] == 'COMPLETE' and term['partial_bursts'] == 0
    native_cfg = path / 'P3_SESSION_CONFIG.json'
    cfg_sha = digest(native_cfg)
    run = cfg['run_id']
    boot = cfg['session_id']
    gate = read(checked(cfg['boot_gate']))
    assert gate['session'] == boot == 'P3PDUA_20261207_BOOT04'
    assert gate['boot_sha256'] == cfg['boot_sha256'] == BOOT_SHA
    native = read(checked(term['native']))
    assert native['config_sha256'] == cfg_sha and native['run_id'] == run
    assert native['status'] == 'COMPLETE' and native['hardware_accessed'] == 'true'
    assert cfg['mode'] == native['mode'] == 'PHYSICAL_CONDUCTED'
    previous_seq = previous_tick = None
    for n in range(1, term['events'] + 1):
        event = read(path / 'events' / f'{n:04d}.json')
        receipt = checked(event['receipt'])
        folder = path / 'p3_run' / f'Burst_{n}'
        assert receipt == folder / 'BURST.json'
        b = read(receipt)
        job = read(checked(b['job']))
        role = job['role']
        assert b['role'] == role == event['role'] and int(b['burst']) == job['index'] == n
        assert b['run_id'] == run and job['config_sha256'] == b['config_sha256'] == cfg_sha
        tx = job['waveform']
        tx_path = checked(tx)
        if role == 'SENSE':
            assert tx == cfg['waveform'] and tx['sha256'] == rd.TX_101
            meta = read(checked(event['rd']))
            assert checked(meta['burst_receipt']) == receipt and not meta['correction_enabled']
            saved = checked(meta['original']['array'])
            copies = 16
        else:
            enc = read(checked(job['encoded']))
            assert role == 'COMM' and enc['status'] == 'PASS' and event['crc'] is True
            assert enc['job']['waveforms'][job['chunk']] == tx
            saved, copies = None, 2
        assert b['status'] == 'COMPLETE' and copies == int(b['replay_copies']) == int(b['drain_sent']) == int(b['drain_received'])
        assert int(b['done32_after']) - int(b['done32_before']) == copies
        pack = Packed(folder)
        samples = [pack.window(i) for i in range(copies)]
        refs = manifest_rows(path.name, boot, run, n, role, folder, tx, pack.rows, samples, receipt, True)
        if previous_seq is not None:
            assert refs[0]['seq'] == previous_seq + 1 and refs[0]['tick'] > previous_tick
        previous_seq, previous_tick = refs[-1]['seq'], refs[-1]['tick']
        yield Burst(path.name, boot, run, n, role, tx_path, receipt, pack.rows, samples, refs, saved)


def standalone(label, path, copies):
    config = path / 'P3_SESSION_CONFIG.json'
    cfg = read(config)
    folder = path / 'p3_run'
    receipt = folder / 'P3_SESSION_RECEIPT.json'
    b = read(receipt)
    auth = read(checked(cfg['authorization']))
    boot = 'P3PDUA_20261207_BOOT01'
    assert auth['boot_sha256'] == b['boot_sha256_pinned'] == BOOT_SHA and boot in cfg['run_id']
    assert auth['rf_environment'] == 'CONDUCTED' and int(auth['total_attenuation_db']) == 10
    assert b['config_sha256'] == digest(config) and cfg['run_id'] == b['run_id']
    assert b['status'] == 'COMPLETE' and b['mode'] == 'PHYSICAL_CONDUCTED' and b['hardware_accessed'] == 'true'
    assert copies == int(b['replay_copies']) == int(b['completed_grids']) == int(b['drain_received']) == int(b['drain_sent'])
    tx, = cfg['input']['waveforms']
    tx_path = checked(tx)
    assert tx['sha256'] == rd.TX_101
    rows = [read(folder / f'Grid_{i}.json') for i in range(copies)]
    samples = [checked(row['raw']).read_bytes() for row in rows]
    refs = manifest_rows(label, boot, cfg['run_id'], 1, 'SENSE', folder, tx, rows, samples, receipt, False)
    polarity = read(BOOT1 / f'{path.name}_polarity.json')
    assert polarity['waveform_sha256'] == tx['sha256']
    assert [(r['seq'], r['tick'], r['raw_sha']) for r in refs] == [
        (v['seq'], v['tick'], v['raw_sha256']) for v in polarity['windows']]
    return Burst(label, boot, cfg['run_id'], 1, 'SENSE', tx_path, receipt, rows, samples, refs, None)


def archives():
    yield standalone('BOOT01_S4', BOOT1 / 'BOOT_GATE/S4', 16)
    yield standalone('BOOT01_S5', BOOT1 / 'S5', 64)
    for name in TDM:
        yield from tdm_bursts(RESULTS / name)
