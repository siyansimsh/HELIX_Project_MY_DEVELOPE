"""Group the fsync traces of one V3 session by call site (REPORT.md section A ids). Read-only.

Python: HOST_TIMES.jsonl kind=python_fsync (path, phase, start/end; group_commit marks Batch.finish).
Native: native_sync.tsv (start, end, rc, path) written by the -Wl,--wrap=fsync trace.
Usage: classify_trace.py <session root> [--out JSON]"""
import argparse
import collections
import json
import re
from pathlib import Path


def py_site(rel, phase):
    if rel.startswith(('encoder', 'taken', 'encode_times')):
        return 'P1_encoder_group'
    if rel.startswith('ingress/camera/'):
        return 'P2_camera_ingress'
    if rel.startswith(('p3_run/Burst_', 'decode_proof', 'frames', 'decode_inputs', 'decoder/.STREAM_STATE')) or rel == 'decoder':
        return 'P3_comm_group'
    if rel.startswith('maps'):
        return 'P4_maps_group'
    if rel.startswith('events') or (rel == '' and phase == 'latest.rename_and_sync'):
        return 'P5_event_latest'
    if re.fullmatch(r'\.JOB_\d+\.json\.\w+', rel) or (rel == '' and phase.endswith('.native_handoff')):
        return 'P6_native_job'
    if rel == '..' or (rel == '' and phase == 'decoder.slot_prepare_publish'):
        return 'P7_decoder_slot_chain'
    if rel.startswith('display_loads'):
        return 'P8_display_loads'
    if rel.startswith(('.LEASE', 'authorizations', '.STOP_REQUEST', 'STOP_REQUEST')):
        return 'P9_lease_stop'
    return 'other_startup_or_end'


def native_site(rel):
    name = rel.rsplit('/', 1)[-1]
    if name == 'RF_RESERVATIONS.tsv':
        return 'N1_rf_reservations'
    if name == 'WINDOWS.json':
        return 'N2_windows'
    if rel.endswith('raw/iq.bin') or rel.endswith('/raw'):
        return 'N3_sense_iq'
    if name == 'Grid.index.json':
        return 'N4_sense_index'
    if name == 'BURST.tmp':
        return 'N5_sense_burst'
    if re.fullmatch(r'p3_run/Burst_\d+', rel):
        return 'N6_burst_dir'
    if rel == 'p3_run':
        return 'N7_prepare_dirs'
    if name.startswith('USAGE'):
        return 'N8_usage'
    if 'accepted_' in name:
        return 'N9_lease_accept'
    return 'N10_N11_auth_receipt_other'


def rel_of(path, root):
    path = path.replace(' (deleted)', '')
    if path == str(root.parent):
        return '..'
    if path == str(root):
        return ''
    return path[len(str(root)) + 1:] if path.startswith(str(root) + '/') else path


def classify(root):
    root = root.resolve()
    sites = collections.defaultdict(lambda: dict(calls=0, sum_ms=0.0, max_ms=0.0, group_commit=0))
    for line in open(root / 'HOST_TIMES.jsonl'):
        r = json.loads(line)
        if r.get('kind') != 'python_fsync':
            continue
        s = sites[py_site(rel_of(r['path'], root), r.get('phase', ''))]
        ms = (r['end_ns'] - r['start_ns']) / 1e6
        s['calls'] += 1; s['sum_ms'] += ms; s['max_ms'] = max(s['max_ms'], ms); s['group_commit'] += bool(r.get('group_commit'))
    for line in open(root / 'native_sync.tsv'):
        a, b, rc, p = line.rstrip('\n').split('\t', 3)
        s = sites[native_site(rel_of(p, root))]
        ms = (int(b) - int(a)) / 1e6
        s['calls'] += 1; s['sum_ms'] += ms; s['max_ms'] = max(s['max_ms'], ms)
    t = json.loads((root / 'TDM_RECEIPT.json').read_text())
    return dict(session=str(root), jpeg_frames=t.get('jpeg_frames'), rd_maps=t.get('rd_maps'),
                sites={k: sites[k] for k in sorted(sites)})


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path); p.add_argument('--out', type=Path)
    a = p.parse_args()
    result = classify(a.root)
    text = json.dumps(result, indent=1)
    if a.out:
        a.out.write_text(text + '\n')
    for k, v in result['sites'].items():
        print(f"{k:28s} {v['calls']:7d} {v['sum_ms']/1000:9.1f} s  avg {v['sum_ms']/max(v['calls'],1):7.1f} ms  max {v['max_ms']:7.1f} ms  gc {v['group_commit']}")
