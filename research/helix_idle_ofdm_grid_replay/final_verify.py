#!/usr/bin/env python3
"""Independent final grid serialization/count and closed-process checks."""
import argparse
import csv
import hashlib
import itertools
import json
from pathlib import Path
import struct

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1048576), b''):
            h.update(block)
    return h.hexdigest()


def source_checks(arm):
    checks = json.loads((arm / 'manifest/source_pins.json').read_text())
    return len(checks), all(sha(Path(p['source'])) == sha(Path(p['copy'])) == p['sha256']
                            for p in checks)


def signed16(value):
    return value - 65536 if value & 32768 else value


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--analysis', type=Path, required=True)
    ap.add_argument('--run', type=Path, required=True)
    args = ap.parse_args()
    args.analysis = args.analysis.resolve()
    args.run = args.run.resolve()
    analysis = json.loads(args.analysis.read_text())
    process = json.loads((args.run / 'process_summary.json').read_text())
    assert set(process) == {'raw_idle', 'zero_idle'}
    assert all(p['returncode'] == 0 and p['completed'] and len(p['kernels']) == 1 for p in process.values())
    assert len({p['kernels'][0]['pid'] for p in process.values()}) == 2
    result = {'analysis_path': str(args.analysis.relative_to(ROOT)),
              'analysis_sha256': sha(args.analysis), 'closed_processes': process, 'arms': {}}
    for name in process:
        arm = args.run / name
        parsed = analysis['arms'][name]
        first = parsed['frames'][0]
        assert parsed['qualified_unknown_rows'] == 0
        for frame in parsed['frames']:
            assert all(v['pass'] if isinstance(v, dict) else v for v in frame['checks'].values())
        mapping = parsed['source_mapping']
        assert mapping['first_frame_source_mapping']['pass'] and mapping['second_frame_source_mapping']['pass']
        assert mapping['source_strobe_mismatch_count'] == mapping['fifo_error_count'] == 0
        assert mapping['actual_cp_fifo_write_history']['mismatches'] == 0
        assert not mapping['changed_input_words_selected_into_fft']
        assert parsed['shift_fifo']['mismatches'] == 0
        assert first['grid']['complete_14_symbol_contract']
        assert first['grid']['bytes'] == 97440 and first['grid']['tlast_indices'] == [12179]
        assert first['stage_counts']['prefft'] == first['stage_counts']['fft'] == 14336
        assert analysis['allclock'][name]['source_replay_fields_exact']
        pin_count, pins_pass = source_checks(arm)
        assert pins_pass
        packet, grids, current, grid_cycles, grid_lasts = [], [], bytearray(), [], []
        clock_rows = 0
        with (arm / 'trace/all_clock.csv').open() as f:
            for r in csv.DictReader(f):
                n = int(r['cycle'])
                assert n == clock_rows and int(r['time_ps']) == 2034 + 4069 * n
                clock_rows += 1
                if r['input_valid'] == '1' and n < 254410:
                    packet.append((n, r['input_i'], r['input_q']))
                assert r['grid_valid_i'] == r['grid_valid_q']
                assert r['grid_last_i'] == r['grid_last_q']
                if r['grid_valid_i'] == '1':
                    i, q = int(r['grid_i'], 16), int(r['grid_q'], 16)
                    # Explicit lane extraction independent of the analyzer's uint32 packing.
                    current.extend(struct.pack('<hhhh', signed16(i & 65535), signed16(i >> 16),
                                               signed16(q & 65535), signed16(q >> 16)))
                    grid_cycles.append(n)
                    if r['grid_last_i'] == '1':
                        grid_lasts.append(n)
                        grids.append(bytes(current))
                        current.clear()
        assert clock_rows == 346030 and len(packet) == 15474
        assert len(grids) == 1 and len(grids[0]) == 97440
        assert grids[0] == (args.analysis.parent / name / 'first_grid.bin').read_bytes()
        assert bytes(current) == (args.analysis.parent / name / 'second_grid_observed_partial.bin').read_bytes()
        result['arms'][name] = dict(rows=clock_rows, pins_checked=pin_count,
            source_pins_pass=pins_pass, complete_grid_bytes=len(grids[0]),
            complete_grid_sha256=hashlib.sha256(grids[0]).hexdigest(),
            first_grid_start_cycle=grid_cycles[0], grid_tlast_cycles=grid_lasts,
            partial_second_grid_bytes=len(current), packet_words=len(packet),
            checks_pass=True)
        result.setdefault('_packets', {})[name] = packet
    raw, zero = [result['_packets'][n] for n in ('raw_idle', 'zero_idle')]
    differing = [i for i, (a, b) in enumerate(itertools.zip_longest(raw, zero)) if a != b]
    assert differing == list(range(15466, 15474))
    del result['_packets']
    result['input_first_frame_different_word_indices'] = differing
    assert analysis['ab_grid_bytes']['0']['byte_exact_equal']
    assert analysis['ab_grid_bytes']['1']['byte_exact_equal']
    for stage, row in analysis['ab_allclock']['stages'].items():
        assert row['valid_cadence_difference_rows'] == 0
        assert row['qualified_difference_rows'] == (8 if stage == 'input' else 0)
    assert all(v == 0 for v in analysis['ab_allclock']['allclock_control_difference_rows'].values())
    prior_attempt = json.loads((args.run.parent / 'grid_001/process_summary.json').read_text())
    assert all(p['returncode'] == 1 and not p['completed'] and not p['kernels'] for p in prior_attempt.values())
    result['retained_setup_failure_no_dut_execution'] = True
    result['candidate_only_not_live_acceptance'] = True
    result['pass'] = True
    with (HERE / 'FINAL_CHECKS.json').open('x') as f:
        json.dump(result, f, indent=2)
        f.write('\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
