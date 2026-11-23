"""Validate complete four-state DAC clock captures without inventing idle data."""
from dataclasses import dataclass
from pathlib import Path

HEADER = 'HELIX_DAC_CLOCK_RLE_V1 width176 clocking_input_1step time_unit_ps1'
FIELDS = [('resetn', 1), ('ctrl_resetn', 1), ('observe_clock', 1),
          ('dac_valid', 1), ('dac_ready', 1), ('dac_keep', 8),
          ('dac_last', 1), ('dac_trigger', 1), ('starvation', 1),
          ('status_rf', 32), ('profile_version', 64), ('dac_data', 64)]


class CaptureError(ValueError):
    pass


@dataclass(frozen=True)
class Span:
    cycle: int
    count: int
    first_ps: int
    period_ps: int
    last_ps: int
    bits: str

    def fields(self):
        result, offset = {}, 0
        for name, width in FIELDS:
            result[name] = self.bits[offset:offset + width]
            offset += width
        return result


@dataclass(frozen=True)
class End:
    samples: int
    rows: int
    last_ps: int


def records(path):
    """Yield spans then a verified End; exhaustion without End is an error."""
    count = rows = last_ps = 0
    with Path(path).open() as stream:
        if stream.readline().rstrip('\n') != HEADER:
            raise CaptureError('header')
        for line in stream:
            words = line.split()
            if words and words[0] == 'END':
                if len(words) != 4 or any(not x.isdecimal() for x in words[1:]):
                    raise CaptureError('footer fields')
                end = End(*map(int, words[1:]))
                if (end.samples, end.rows, end.last_ps) != (count, rows, last_ps):
                    raise CaptureError('footer totals')
                if stream.read():
                    raise CaptureError('data after footer')
                yield end
                return
            if len(words) != 6 or any(not x.isdecimal() for x in words[:5]):
                raise CaptureError('span fields')
            cycle, length, first, period, last = map(int, words[:5])
            bits = words[5].lower()
            if len(bits) != 176 or set(bits) - set('01xz'):
                raise CaptureError('four-state width')
            if cycle != count + 1 or length < 1:
                raise CaptureError('cycle continuity')
            if (length == 1 and period != 0) or (length > 1 and period == 0):
                raise CaptureError('span period')
            if last != first + (length - 1) * period or (rows and first <= last_ps):
                raise CaptureError('edge times')
            yield Span(cycle, length, first, period, last, bits)
            count += length
            rows += 1
            last_ps = last
    raise CaptureError('missing normal footer')


def known(bits):
    return None if set(bits) - set('01') else int(bits, 2)


def analyze(root):
    import sys
    root = Path(root).resolve(strict=True)
    project = root.parents[1]
    sys.path[:0] = [str(project / 'src'), str(project.parent)]
    from helix_isac.checkpoint import source_identity
    from helix_isac.storage import atomic_json, checked, descriptor, load

    assert root.name == 'rx_context_combined_007' and not (root / 'DAC_CLOCK_QA.json').exists()
    inp = load(root / 'INPUT.json')
    source = source_identity()
    assert source == inp['source_sha256']
    assert (root / 'work/MODEL_DONE').read_bytes() == b'CLEAN_FINAL\n'
    assert not any((root / 'work' / n).exists() for n in (
        'MODEL_FAILED', 'MODEL_TIME_BOUND.json', 'DAC_CLOCK_WITNESS_FAILED.txt'))
    original_qa = load(root / 'QA.json')
    assert original_qa['status'] == 'PASS_SAME_HSC_HFS_HMS_FULL_SDK_TX_GUARDED_CONTEXT_RX_COEXISTENCE_MODEL'
    pins = {n: descriptor(root / 'work' / n) for n in (
        'DAC_CLOCK_RLE.tsv', 'DAC_CLOCK_BOUNDARY.json', 'TX_DAC.tsv')}
    boundary = load(checked(pins['DAC_CLOCK_BOUNDARY.json']))
    assert boundary['finished'] == 1 and boundary['failed'] == 0
    accepted = reset_samples = epoch_samples = invalid_samples = unknown_samples = 0
    invalid_unknown_samples = gaps = startup_invalid = trailing_invalid = 0
    unknown_fields = {name: 0 for name, _ in FIELDS}
    previous = previous_fields = footer = None
    first_valid = last_valid = None
    examples = []
    with checked(pins['TX_DAC.tsv']).open() as reference:
        for row in records(checked(pins['DAC_CLOCK_RLE.tsv'])):
            if isinstance(row, End):
                footer = row
                continue
            fields = row.fields()
            for name, value in fields.items():
                if known(value) is None:
                    unknown_fields[name] += row.count
            has_unknown = bool(set(row.bits) - set('01'))
            unknown_samples += row.count * has_unknown
            reset_samples += row.count * (fields['resetn'] == '0')
            in_epoch = fields['observe_clock'] == '1'
            epoch_samples += row.count * in_epoch
            if in_epoch and row.count > 1:
                assert row.period_ps == 4069, 'clock period inside observed epoch'
            if previous is not None:
                delta = row.first_ps - previous.last_ps
                if delta != 4069:
                    gaps += 1
                    if len(examples) < 12:
                        examples.append(dict(before_ps=previous.last_ps, after_ps=row.first_ps,
                            delta_ps=delta, before_observe=previous_fields['observe_clock'], after_observe=fields['observe_clock']))
                if in_epoch and previous_fields['observe_clock'] == '1':
                    assert delta == 4069, 'clock gap inside observed epoch'
            take = fields['resetn'] == '1' and fields['dac_valid'] == '1'
            if take:
                assert fields['dac_ready'] == '1' and in_epoch
                expected = [known(fields[n]) for n in ('dac_data', 'dac_keep', 'dac_last', 'dac_trigger')]
                assert None not in expected, 'unknown accepted DAC fields'
                for n in range(row.count):
                    line = reference.readline().split()
                    assert len(line) == 5, 'accepted DAC reference ended early'
                    actual = [int(v, 16) for v in line[:4]]
                    cycle, now_ps = row.cycle + n, row.first_ps + n * row.period_ps
                    assert actual == expected and int(line[4]) == cycle, 'pre-edge DAC value/cycle mismatch'
                    if first_valid is None:
                        first_valid = dict(cycle=cycle, ps=now_ps)
                    if last_valid is not None:
                        assert cycle == last_valid['cycle'] + 1 and now_ps == last_valid['ps'] + 4069
                    last_valid = dict(cycle=cycle, ps=now_ps)
                    accepted += 1
                trailing_invalid = 0
            elif fields['dac_valid'] == '0':
                invalid_samples += row.count
                invalid_unknown_samples += row.count * has_unknown
                if first_valid is None:
                    startup_invalid += row.count
                else:
                    trailing_invalid += row.count
            previous, previous_fields = row, fields
        assert not reference.read(), 'extra accepted DAC reference data'
    assert footer is not None
    assert footer.samples == boundary['rf_posedges'] == boundary['dsp_posedges']
    assert footer.last_ps == boundary['last_rf_posedge_ps']
    assert accepted == original_qa['counts']['tx_dac_words'] == 247552
    assert reset_samples > 0 and startup_invalid > 0 and trailing_invalid > 0
    assert invalid_samples > 0 and epoch_samples > accepted
    for pin in pins.values():
        checked(pin)
    assert source_identity() == source
    atomic_json(root / 'DAC_CLOCK_QA.json', dict(
        status='PASS_COMPLETE_PREEDGE_DAC_CLOCK_CAPTURE_SAME_FINITE_MODEL_ONLY',
        method=descriptor(Path(__file__)), observed_files=pins, source_count=len(source),
        total_clock_samples=footer.samples, rle_rows=footer.rows, last_ps=footer.last_ps,
        accepted_dac_words=accepted, first_valid=first_valid, last_valid=last_valid,
        reset_samples=reset_samples, observed_epoch_samples=epoch_samples,
        invalid_samples=invalid_samples, startup_invalid_samples=startup_invalid,
        trailing_invalid_samples=trailing_invalid, unknown_any_samples=unknown_samples,
        invalid_unknown_samples=invalid_unknown_samples, unknown_samples_by_field=unknown_fields,
        clock_gap_count=gaps, clock_gap_examples=examples,
        reference_valid_trace_values_and_all_cycle_ordinals_exact=True,
        independent_rf_and_dsp_edge_counts_equal=True, binary_four_state_idle_data_preserved=True,
        missing_edges_or_unknown_values_never_filled=True, physical_rfdc_invalid_policy_qualified=False,
        full_adc_agc_cfo_pss_qualified=False, indefinite_or_rf_streaming_qualified=False,
        hardware_accessed=False, rf_operations=0))
    return load(root / 'DAC_CLOCK_QA.json')


if __name__ == '__main__':
    import sys
    assert len(sys.argv) == 2
    result = analyze(Path(sys.argv[1]))
    print(result['status'], result['total_clock_samples'], result['accepted_dac_words'])
