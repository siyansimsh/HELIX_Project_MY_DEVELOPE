"""Joint V1 tuned (demo_prep_007): the demo_prep_005 classes plus window re-decode after a w1 CRC failure.

demo_prep_005/joint.py is loaded unchanged (module name `joint`); every class here subclasses it.

Re-decode (results/joint_redecode_20261224_001, validated offline on the 41 w1 CRC failures of 12/24):
  * only when the live decode of receive ordinal 1 (w1) fails CRC and the burst has at least one other window;
  * candidates = every other received window of the same burst (file positions != 1 of raw/iq.bin);
  * score = DM-RS SNR from the received grid only: h = y / d on the 580 public DM-RS REs (symbol 2,
    DMRS_PUBLIC.json, from nrPDSCHDMRS); adjacent subcarrier pairs (k, k+1) see the same channel, so
    noise = mean |h_k - h_k+1|^2 / 2, signal = mean |h|^2 - noise, SNR = signal / noise;
  * at most MAX_RETRIES (3) more decodes, in descending SNR order, stopping at the first CRC pass.
    No data RE, no transmitted grid, no expected TB or JPEG is read to choose a window;
  * every attempt goes through the same rolling MATLAB decoder, the same source revalidation (bind_joint, then
    the selected row's capture/stamp checks), the same CRC, the same TB SHA-256 check against the encoding
    receipt (a CRC pass with a different TB raises, as for w1), the same JPEG check and its own decoder proof.
Event fields: crc (final, after re-decode), crc_w1 (w1 only), decode_window (file position that gave the final
verdict), redecode (selection with scores, attempts with crc / tb sha / decode ms / proof, extra ms).
The consecutive-CRC-failure stop of demo_prep_003 reads event['crc'], i.e. the final result; its limit (5) is unchanged.

Concurrency (parallel = True, the default; demo.py --serial-products sets False = the 005 order): for a JOINT burst,
the RD map (rd_product: same compute() call, files and checks) and the sensing7 computation run on one worker thread
while this thread runs the decode (and any re-decode). The event is published once, after both have finished;
a failure on either side is raised after both have stopped. Phase labels follow the caller (context copied).
"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import contextvars
import dataclasses
import hashlib
import json
from pathlib import Path
import time

import numpy as np

import joint as j5
from joint import SCHEMA, JointRadio, JointDecoder, JointProducts
from controller import load, descriptor, atomic_json, atomic_bytes
from packed import Packed, cached_window
from proof import seal
import sensing7

HERE = Path(__file__).resolve().parent
DMRS = HERE / 'DMRS_PUBLIC.json'
DMRS_SHA256 = '41096a7f8628ab14126988b5ef3a1a82393427cd70c16a28a5bc4e0595c6937d'
MAX_RETRIES = 3
N, G = 1740, 97440
now = time.monotonic_ns


def dmrs_reference():
    data = DMRS.read_bytes()
    if hashlib.sha256(data).hexdigest() != DMRS_SHA256:
        raise ValueError('DMRS_PUBLIC.json differs from the pinned file')
    p = json.loads(data)
    sc, sy = np.array(p['subcarrier0']), np.array(p['symbol0'])
    if not (np.all(sc[0::2] + 1 == sc[1::2]) and np.all(sy == 2)):
        raise ValueError('DM-RS pairs')
    return sc, sy, np.array(p['re']) + 1j * np.array(p['im'])


def dmrs_snr(raw, sc, sy, ref):
    """Per-window DM-RS SNR (dB) of a packed iq.bin (same arithmetic as joint_redecode select_windows.py)."""
    a = np.frombuffer(raw[:len(raw) // G * G], '<i2').reshape(-1, 4).astype('f8') / 1024
    y = (a[:, :2] + 1j * a[:, 2:]).reshape(-1, 14, N)
    h = y[:, sy, sc] / ref
    d = h[:, 0::2] - h[:, 1::2]
    noise = (abs(d) ** 2).mean(1) / 2
    signal = np.maximum((abs(h) ** 2).mean(1) - noise, 1e-12)
    return 10 * np.log10(signal / np.maximum(noise, 1e-15))


def select_windows(raw, reference, exclude=1, limit=MAX_RETRIES):
    """[(file position, SNR dB)] of up to `limit` windows other than `exclude`, by descending DM-RS SNR."""
    snr = dmrs_snr(raw, *reference)
    order = [int(k) for k in np.argsort(-snr, kind='stable') if k != exclude][:limit]
    return [(k, round(float(snr[k]), 3)) for k in order], snr


def bind_joint7(config, index, cache=None):
    """bind_joint with the receive ordinal named by decode_inputs/<index>.json grid_ordinal (default 1).
    All of bind_joint's identity checks run first (they include w1's own capture check); the selected row must
    also be a complete capture with no lost stamp."""
    root = Path(config).parent
    if cache is None:
        cache = root / 'decoder/w1_cache'
    entry = load(root / 'decode_inputs' / f'{index:04d}.json')
    k = int(entry.get('grid_ordinal', 1))
    source, upstream = j5.bind_joint(config, index, cache)
    if k == 1:
        return source, upstream
    folder = root / 'p3_run' / f"Burst_{entry['burst']}"
    pack = Packed(folder, receipt_path=folder / 'BURST.json')
    if not (0 <= k < len(pack.rows)):
        raise ValueError('re-decode ordinal outside the received windows')
    row = pack.rows[k]
    if row['capture']['complete'] != 'true' or ('stamp' in row and int(row['stamp']['lost'])):
        raise ValueError('re-decode receive ordinal capture')
    run_id, burst = source.capture_id.rsplit('_B', 1)[0], int(entry['burst'])
    bound = dataclasses.replace(source, capture_id=f'{run_id}_B{burst}_G{k}', raw=cached_window(pack, k, cache))
    return bound, dict(upstream, grid_ordinal=k)


def install_archive_dispatch7():
    """As joint.install_archive_dispatch, with bind_joint7 (grid_ordinal aware) for JOINT bursts."""
    from helix_isac.capture.p3 import tdm_grid
    current = tdm_grid.bind
    if getattr(current, 'tuned_dispatch', False):
        return current
    original = getattr(current, 'original', current)

    def bind(config, index):
        root = Path(config).parent
        entry = root / 'decode_inputs' / f'{index:04d}.json'
        if entry.is_file() and load(root / f"JOB_{load(entry)['burst']}.json").get('role') == 'JOINT':
            return bind_joint7(Path(config), index)
        return original(config, index)
    bind.joint_dispatch = True
    bind.tuned_dispatch = True
    bind.original = original
    tdm_grid.bind = bind
    return bind


class JointDecoder7(JointDecoder):
    def __init__(self, *args, **kw):
        install_archive_dispatch7()
        super().__init__(*args, **kw)

    def bind_source(self, index, source):
        root = Path(self.config).parent
        entry = load(root / 'decode_inputs' / f'{index:04d}.json')
        if load(root / f"JOB_{entry['burst']}.json")['role'] != 'JOINT':
            return super(JointDecoder, self).bind_source(index, source)
        with self.timing.phase('decoder.source_revalidate'):
            bound, upstream = bind_joint7(self.config, index, self.root / 'w1_cache')
            if bound != source:
                raise ValueError('decoder source identity')
            return upstream


NATIVE_DURABILITY = 'P3_NATIVE_DURABILITY_V1'
NATIVE_MODES = ('STRICT', 'SESSION_END')


class JointRadio7(JointRadio):
    """JointRadio.__init__ (demo_prep_005/joint.py) with one addition: when cfg has 'durability', the native config
    gets durability.mode (STRICT or SESSION_END) and the build receipt must be the tuned native
    (build_native_tuned.py: durability.schema P3_NATIVE_DURABILITY_V1). Every other line and check is 005's."""
    def __init__(self, root, cfg, deadline, auth, board):
        import os
        import subprocess
        v23 = j5.v23
        self.root, self.index = root, 0
        path = v23.v2.make_native_config(root, cfg, deadline, auth)
        c = load(path)
        c.update(schema='P3_DEMO_NATIVE_V3', extension_seconds=cfg['extension_seconds'])
        if cfg['mode'] == 'PHYSICAL_OTA': c['boot_gate'] = cfg['boot_gate']
        if cfg.get('ota_demo'): c['ota_demo'] = cfg['ota_demo']
        if cfg.get('joint'): c['joint'] = dict(schema=SCHEMA)
        if cfg.get('shim_authorization'):
            if cfg['mode'] != 'OFFLINE_SHIM' or auth: raise ValueError('shim authorization is loopback only')
            c['authorization'] = cfg['shim_authorization']
        if cfg.get('durability'):
            if cfg['durability'].get('mode') not in NATIVE_MODES: raise ValueError('native durability mode')
            c['durability'] = dict(mode=cfg['durability']['mode'])
        atomic_json(path, c)
        self.sha = descriptor(path)['sha256']
        release = load(j5.checked(cfg['build']))
        if release.get('continuous_abi') != 3 or release['status'] != 'PASS':
            raise ValueError('requires V3 native')
        if cfg['mode'] != 'OFFLINE_SHIM' and cfg['mode'] not in release.get('physical_modes', ()):
            raise ValueError('physical mode not in the build receipt')
        if (cfg['mode'] == 'PHYSICAL_OTA') != (cfg.get('rf_setup') == 'VERT2450_OTA') and cfg['mode'] != 'OFFLINE_SHIM':
            raise ValueError('RF setup and physical mode differ')
        if cfg.get('ota_demo') and (release.get('ota_demo', {}).get('schema') != cfg['ota_demo']['schema'] or
                                    cfg.get('rf_setup') not in j5.RF_SETUPS):
            raise ValueError('OTA demo native build receipt required')
        if release.get('variant') != j5.VARIANT or release.get('joint', {}).get('schema') != SCHEMA:
            raise ValueError('Joint V1 native build receipt required')
        if cfg.get('durability') and release.get('durability', {}).get('schema') != NATIVE_DURABILITY:
            raise ValueError('tuned native build receipt required for durability.mode')
        if bool(board) != (cfg['mode'] == 'OFFLINE_SHIM'): raise ValueError('native mode')
        env = dict(os.environ, HELIX_TDM_SYNC_TRACE=str(root / 'native_sync.tsv'))
        if board: env.update(LD_PRELOAD=str(j5.checked(release['shim'])), HELIX_P3_OFFLINE_SHIM_MAP=board.shim_map)
        self.log = (root / 'native.log').open('x')
        try:
            self.proc = subprocess.Popen([j5.checked(release['binary']), '--offline-shim' if board else '--physical', path],
                                         cwd=v23.SUB, env=env, stdout=self.log, stderr=subprocess.STDOUT,
                                         start_new_session=True)
        except BaseException:
            self.log.close(); raise


def native_durability(root):
    """DURABILITY.json 'native' block: the native receipt's durability counts and the immediate fsync calls the
    native made (native_sync.tsv, the --wrap=fsync trace), grouped by file kind."""
    import csv
    import re
    receipt_path = root / 'p3_run' / 'P3_SESSION_RECEIPT.json'
    receipt = load(receipt_path) if receipt_path.is_file() else None
    counts, total = {}, 0
    trace = root / 'native_sync.tsv'
    if trace.is_file():
        with trace.open(newline='') as f:
            for row in csv.reader(f, delimiter='\t'):
                if len(row) < 4: continue
                rel = row[3][len(str(root)):] if row[3].startswith(str(root)) else row[3]
                kind = re.sub(r'\d+', 'N', rel) or '/'
                counts[kind] = counts.get(kind, 0) + 1
                total += 1
    d = (receipt or {}).get('durability')
    return dict(receipt=descriptor(receipt_path) if receipt else None,
                mode=d.get('mode') if d else 'UNKNOWN', deferred=d,
                immediate_fsync_calls=total if trace.is_file() else None, immediate_by_kind=counts)


class JointProducts7(JointProducts):
    """JointProducts with w1 re-decode. The RD part is JointProducts.publish_joint's, moved into rd_product()."""
    redecode = True
    parallel = True

    def __init__(self, *args):
        super().__init__(*args)
        self.sense_pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix='joint-rd')
        self.motion_pre = None
        self.dmrs = dmrs_reference()
        self.crc_w1 = dict(decoded=0, failures=0)
        self.redecode_log = []
        self.floor = sensing7.NoiseFloor()
        self.t0 = None
        (self.root / 'motion').mkdir(exist_ok=True)

    # ---- Sensing display (sensing7): q_b, static-removed RD, extra-noise flag ----
    def session_t(self, start_ns):
        if self.t0 is None:
            init = load(self.root / 'authorizations/initial.json')
            self.t0 = int(init['deadline_ns']) - int(init['seconds']) * 10**9
        return round((int(start_ns) - self.t0) / 1e9, 3)

    def sensing(self, event, number, fallback=False):
        """Display-only products for one SENSE / JOINT event: motion/NNNN.json (+ _static_removed_dB.npy)."""
        wave = event['joint']['waveform'] if event['role'] == 'JOINT' else self.settings['waveform']
        pre, self.motion_pre = self.motion_pre, None
        if pre is not None and pre[0] != event['receipt']['path']:
            raise ValueError('precomputed motion belongs to another burst')
        return motion_record(self.root / 'motion', event, number, wave, self.floor, self.session_t, fallback,
                             computed=pre[1] if pre else None)

    def event(self, event, began):
        if event['role'] in ('SENSE', 'JOINT') and event.get('receipt'):
            number = self.number + 1
            ann = self.annotation
            fallback = event['role'] == 'SENSE' and bool(ann and ann['hint'].get('fallback'))
            event['motion'] = self.sensing(event, number, fallback)
            if ann is not None:
                ann['stages']['motion_ms'] = event['motion']['compute_ms']
        return super().event(event, began)

    # ---- Range-Doppler (unchanged arithmetic and files) ----
    def rd_product(self, folder, receipt, b, census, n, ref, event):
        """Returns the event fields and whether a map was made. Same checks, compute() call and files as 005."""
        if int(census['missing_iq']) or int(b['drain_received']) < 2:
            score = Packed(folder)
            if int(census['missing_iq']) and any('stamp' in row for row in score.rows):
                raise ValueError('ambiguous stamp presented as paired')
            return dict(rd_state='DEGRADED', rd_delivery='RD_SKIPPED'), False
        with self.timing.phase('rd.verify_compute_save'), ExitStack() as sync:
            sync.enter_context(self.timing.batch('maps'))
            out = self.root / 'maps' / event['name']
            original, corrected, meta = j5.compute(folder, n, self.settings['polarity_enabled'], conducted=True,
                                                   packed=Packed(folder), measure_signs=self.measure_signs)
            if meta['tx_sha256'] != ref['waveform_sha256']:
                raise ValueError('RD reference identity')
            out.mkdir(parents=True, exist_ok=False)
            meta['burst_receipt'] = descriptor(receipt)
            meta['joint_reference'] = dict(waveform=ref['waveform'], job=ref['job'], encoded=ref['encoded'])
            for key, value in [('original', original), ('corrected', corrected)]:
                if value is None:
                    continue
                path = out / (key + '_dB.npy')
                with path.open('xb') as stream:
                    np.save(stream, value, allow_pickle=False)
                    stream.flush()
                    j5.os.fsync(stream.fileno())
                meta[key]['array'] = descriptor(path)
            atomic_json(out / 'POLARITY.json', meta)
            self.latest_rd = descriptor(out / 'POLARITY.json')
            j5.sync_path(self.root / 'maps')
        self.maps += 1
        return dict(rd_state='COMPLETE' if b['status'] == 'COMPLETE' and original is not None else 'DEGRADED',
                    rd_delivery='RD_MAP' if original is not None else meta['quality']), True

    # ---- Communication: one decode of one receive ordinal ----
    def decode_ordinal(self, idx, receipt_pin, k):
        """Publish one decode job for receive ordinal k of burst idx; returns (observation, proof, ms)."""
        t = now()
        index = self.decoder.submitted
        with ExitStack() as pending:
            group = pending.enter_context(self.timing.batch('decoder', 'decode_inputs', 'decode_proof', 'frames'))
            with self.timing.phase('decoder.source_verify'):
                entry = dict(receipt=receipt_pin, burst=idx)
                if k != 1:
                    entry['grid_ordinal'] = k
                atomic_json(self.root / 'decode_inputs' / f'{index:04d}.json', entry)
                source, _ = bind_joint7(self.config, index, self.decoder.root / 'w1_cache')
            with self.timing.phase('decoder.slot_prepare_publish'):
                self.decoder.publish(source)
            with self.timing.phase('decoder.wait_validate_ack'):
                obs = self.decoder.collect()
            worker = load(self.decoder.slot_root(index) / 'analysis/split7_2x/PERSISTENT_EVENTS.json')
            with self.timing.phase('decoder.worker_receipt'):
                self.timing.emit('worker_clock', worker=worker, ordinal=index)
            with self.timing.phase('decoder.seal_generation'):
                proof = seal(self.decoder, self.decoder.acknowledged - 1, self.root / 'decode_proof')
            group.sealed_scratch = (self.decoder.root / 'ipc', self.decoder.root / 'jobs')
        return obs, proof, (now() - t) / 1e6, index

    def communication(self, folder, receipt_pin, b, idx, txn, frame, ref, event):
        """w1 decode, then (w1 CRC failure only) up to MAX_RETRIES other windows by DM-RS SNR."""
        if int(b['drain_received']) < 2:
            event.update(comm_state='NO_W1', delivery='W1_MISSING_HOLD')
            self.failed_frames.add(frame)
            return
        obs, proof, ms, index = self.decode_ordinal(idx, receipt_pin, 1)
        attempts = [dict(tag='w1', position=1, decoder_ordinal=index, crc=bool(obs.crc_pass), tb_sha256=obs.tb_sha256,
                         decode_ms=round(ms, 3), proof=proof['path'] if isinstance(proof, dict) else proof)]
        self.crc_w1['decoded'] += 1
        self.crc_w1['failures'] += int(not obs.crc_pass)
        event['crc_w1'] = bool(obs.crc_pass)
        used = 1
        if not obs.crc_pass and self.redecode:
            t = now()
            raw = (folder / 'raw/iq.bin').read_bytes()
            picks, snr = select_windows(raw, self.dmrs)
            select_ms = (now() - t) / 1e6
            selection = dict(rule='DMRS_SNR_DESC_EXCLUDING_W1', max_retries=MAX_RETRIES, windows=int(len(snr)),
                             w1_dmrs_snr_db=round(float(snr[1]), 3) if len(snr) > 1 else None,
                             candidates=[dict(position=k, dmrs_snr_db=s) for k, s in picks], select_ms=round(select_ms, 3))
            for i, (k, _) in enumerate(picks):
                obs_k, proof_k, ms_k, index_k = self.decode_ordinal(idx, receipt_pin, k)
                attempts.append(dict(tag=f'r{i + 1}', position=k, decoder_ordinal=index_k, crc=bool(obs_k.crc_pass),
                                     tb_sha256=obs_k.tb_sha256, decode_ms=round(ms_k, 3),
                                     proof=proof_k['path'] if isinstance(proof_k, dict) else proof_k))
                obs, proof, used = obs_k, proof_k, k
                if obs_k.crc_pass:
                    break
            extra = (now() - t) / 1e6
            event['redecode'] = dict(selection=selection, attempts=attempts, recovered=bool(obs.crc_pass),
                                     extra_ms=round(extra, 3))
            self.redecode_log.append(dict(burst=idx, event=self.number + 1, recovered=bool(obs.crc_pass),
                                          position=used if obs.crc_pass else None, tries=len(attempts) - 1,
                                          extra_ms=round(extra, 3)))
        event.update(crc=bool(obs.crc_pass), rx_tb_sha=obs.tb_sha256, decode_window=used, decode_attempts=len(attempts))
        if obs.jpeg is not None:
            with self.timing.phase('jpeg.write_verify'):
                target = self.root / 'frames' / f'{obs.frame_id:06d}.jpg'
                atomic_bytes(target, obs.jpeg)
                self.latest_frame = descriptor(target)
                if self.latest_frame['sha256'] != txn['frame']['jpeg_sha256']:
                    raise ValueError('JPEG identity')
            event.update(delivery='FRAME_COMPLETE', comm_state='CRC_PASS')
            self.frames += 1
            self.image_source = dict(burst=idx, event=self.number + 1, role='JOINT', waveform_sha256=ref['waveform_sha256'],
                                     frame_id=obs.frame_id, jpeg_sha256=self.latest_frame['sha256'])
        elif not obs.crc_pass:
            self.failed_frames.add(frame)
            event.update(delivery='CRC_GAP_HOLD', comm_state='CRC_FAIL')
        else:
            event.update(delivery='ASSEMBLING', comm_state='ASSEMBLING')
        event['decoder_proof'] = proof

    def publish_joint(self, receipt, txn, b):
        began = now()
        stages = self.annotation['stages']
        folder = receipt.parent
        idx = int(b['burst'])
        n = int(b['replay_copies'])
        census = load(folder / 'WINDOWS.json')
        if census.get('empty_burst') in (True, 'true'):
            return super().publish_joint(receipt, txn, b)
        t0 = now()
        ref = j5.joint_reference(self.root, folder, candidate=txn['tx_waveform'])
        stages['identity_ms'] = (now() - t0) / 1e6
        frame = txn['frame']['frame_id']
        event = dict(role='JOINT', name=f'JOINT_{idx:04d}', aperture=n, state=b['status'], w0_ordinal=0,
                     receipt=descriptor(receipt), capture_end_ns=int(b['capture_end_ns']),
                     frame_id=frame, chunk=txn['chunk_index'], chunks=txn['total_chunks'], joint=ref)
        if self.parallel:
            cycle, burst = self.timing.cycle, self.timing.burst
            sense_event = dict(name=event['name'], role='JOINT', receipt=event['receipt'])

            def sense_side():
                self.timing.cycle, self.timing.burst = cycle, burst
                t1 = now()
                fields, _ = self.rd_product(folder, receipt, b, census, n, ref, sense_event)
                rd_ms = (now() - t1) / 1e6
                pre = motion_compute(sense_event, ref['waveform'], self.floor)
                return fields, rd_ms, pre

            future = self.sense_pool.submit(contextvars.copy_context().run, sense_side)
            t2 = now()
            try:
                self.communication(folder, event['receipt'], b, idx, txn, frame, ref, event)
            except BaseException:
                try:
                    future.result()
                except BaseException:
                    pass
                raise
            stages['decode_ms'] = (now() - t2) / 1e6
            fields, stages['rd_ms'], pre = future.result()
            stages['rd_decode_wall_ms'] = (now() - t2) / 1e6
            event.update(fields)
            self.motion_pre = (event['receipt']['path'], pre)
        else:
            t1 = now()
            fields, _ = self.rd_product(folder, receipt, b, census, n, ref, event)
            event.update(fields)
            stages['rd_ms'] = (now() - t1) / 1e6
            t2 = now()
            self.communication(folder, event['receipt'], b, idx, txn, frame, ref, event)
            stages['decode_ms'] = (now() - t2) / 1e6
        if 'redecode' in event:
            stages['redecode_extra_ms'] = event['redecode']['extra_ms']
        if event['rd_delivery'] == 'RD_MAP':
            self.rd_source = dict(burst=idx, event=self.number + 1, role='JOINT', waveform_sha256=ref['waveform_sha256'])
        event['state'] = 'COMPLETE' if (event['rd_state'], event['comm_state']) == ('COMPLETE', 'CRC_PASS') else 'DEGRADED'
        self.event(event, began)

    def crc_split(self):
        """w1-only and final (with re-decode) CRC counts of the JOINT bursts so far."""
        final = self.crc
        return dict(w1=dict(self.crc_w1), final=dict(decoded=final['decoded'], failures=final['failures'],
                                                     max_consecutive=final['max_consecutive']),
                    recovered=sum(r['recovered'] for r in self.redecode_log), redecoded=len(self.redecode_log),
                    max_retries=MAX_RETRIES, stop_rule='final result, consecutive limit unchanged')


def motion_compute(event, wave, floor):
    """The sensing7 computation of one SENSE / JOINT burst: (BURST.json, summary, crop, ms). No file is written."""
    t = now()
    folder = Path(event['receipt']['path']).parent
    b = load(folder / 'BURST.json')
    if event.get('rd_state') == 'EMPTY' or event.get('delivery') == 'EMPTY_BURST':
        summary, crop = dict(q_db=None, flags=['EMPTY'], reason='EMPTY_BURST'), None
    else:
        summary, crop = sensing7.product(folder, wave['path'], wave['sha256'], floor, b['status'])
    return b, summary, crop, (now() - t) / 1e6


def motion_record(out_dir, event, number, wave, floor, session_t, fallback=False, computed=None):
    """sensing7 products of one SENSE / JOINT event, written to out_dir/NNNN.json (+ NNNN_static_removed_dB.npy).
    Used live by JointProducts7 and offline (joint_tuned_20261225_001) on saved sessions. Returns the event summary.
    computed: motion_compute()'s result when it already ran (on the RD worker); compute_ms then adds its time."""
    t = now()
    b, summary, crop, before_ms = computed or motion_compute(event, wave, floor)
    if computed is None:
        before_ms = 0.0
    summary.update(schema='P3_TUNED_MOTION_V1', event=number, name=event['name'], role=event['role'],
                   burst=int(b['burst']), t_s=session_t(b['start_ns']), fallback=fallback,
                   definition='sensing7.py / segment_rd.py q_b')
    summary.pop('q', None)
    if crop is not None:
        path = Path(out_dir) / f'{number:04d}_static_removed_dB.npy'
        with path.open('xb') as stream:
            np.save(stream, crop, allow_pickle=False)
            stream.flush()
            j5.os.fsync(stream.fileno())
        summary['static_removed'] = descriptor(path)
    summary['compute_ms'] = round(before_ms + (now() - t) / 1e6, 3)
    atomic_json(Path(out_dir) / f'{number:04d}.json', summary)
    return {k: summary[k] for k in ('q_db', 'flags', 't_s', 'compute_ms') if k in summary}


class JointBoard7(j5.JointBoard):
    """Loopback only: JointBoard plus corrupt_all = burst ordinals whose every window IQ (after the emulator's seq
    word) becomes deterministic noise, so w1 and every re-decode candidate fail CRC."""
    def __init__(self, root, drop=(), extra_at=None, fault_at=None, empty=(), corrupt_w1=(), drop_windows=(),
                 drop_from=(), corrupt_all=()):
        self.corrupt_all = set(corrupt_all)
        super().__init__(root, drop, extra_at, fault_at, empty, corrupt_w1, drop_windows, drop_from)

    def incoming(self, item):
        ordinal, raw = item
        if ordinal in self.corrupt_all:
            k = self.received.get(ordinal, 0)
            out = super().incoming(item)
            if out is None:
                return None
            noise = np.random.default_rng([ordinal, k]).integers(-2000, 2000, (len(raw) - 4) // 2, dtype=np.int16)
            self.injected.append(dict(seq=None, burst=ordinal, window=k, kind='CORRUPT_EVERY_WINDOW'))
            return (ordinal, raw[:4] + noise.astype('<i2').tobytes())
        return super().incoming(item)
